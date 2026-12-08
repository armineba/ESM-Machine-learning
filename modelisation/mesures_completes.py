"""RMSE et R² ajusté de chaque modèle, puits par puits et pour le regroupement entier, dans chacune des notes.

    python modelisation/mesures_completes.py        # quelques secondes ; ne réapprend rien

Lit les prédictions déjà écrites par entrainer.py et marche_stricte.py, et metriques.csv pour l'apprentissage.

Notes (colonne jeu) : train, val, test, avant (marche avant, réglages vus une fois), stricte (marche avant stricte).
Périmètres (colonne puits) : chaque puits, puis deux lignes pour le regroupement entier :
    tous         toutes les journées réunies : c'est le « global » habituel, un puits qui a plus de journées y pèse plus ;
    tous_egal    chaque puits pèse autant : moyenne des erreurs absolues moyennes des puits, et racine de la moyenne
                 de leurs erreurs quadratiques moyennes. C'est la convention des erreurs affichées ailleurs.
Pour A et C, un seul puits : les trois lignes sont identiques.
Sur la ligne « tous » du test, de la marche avant et de la marche stricte : ecart_rmse_huber = RMSE du modèle moins
RMSE de Huber, avec son intervalle à 95 % (fenêtres entières retirées au sort). Positif : le modèle fait pire que Huber.

RMSE = racine de la moyenne des erreurs au carré, en psi. Elle pèse plus lourd les grosses erreurs : RMSE ≥ erreur
absolue moyenne, et l'écart entre les deux dit si quelques journées très mal prédites dominent.

R² ajusté = 1 − (1 − R²) (n − 1) / (n − p − 1), avec n le nombre de journées notées et p le nombre de colonnes données
au modèle : les entrées physiques, plus les indicateurs ajoutés par la préparation (valeur manquante, puits-installation).
Il est fait pour l'apprentissage, où ajouter une colonne fait monter le R² mécaniquement. Sur des journées jamais vues
(test, marche avant), le R² est déjà une mesure honnête et la correction n'est qu'une convention : elle ne change le
chiffre que là où il y a peu de journées (W02 : 40 journées de test). Les deux repères n'ont aucune colonne : pas de R² ajusté.
"""
import os
import numpy as np, pandas as pd
from commun import GROUPES, SORTIE, Preparation, charger
from zoo import CATALOGUE, ORDRE, famille, nom

INFOS = ['Well', 'Date', 'jeu', 'installation', 'fenetre', 'jours_frontiere', 'WHP_psig']


def r2_ajuste(r2, n, p):
    """Sans objet s'il n'y a pas assez de journées pour le nombre de colonnes."""
    return np.nan if (p is None or n - p - 1 <= 0 or not np.isfinite(r2)) else 1 - (1 - r2) * (n - 1) / (n - p - 1)


def mesurer(y, pred, p):
    e = np.asarray(pred, float) - np.asarray(y, float); n = len(e); sst = float(((y - y.mean()) ** 2).sum())
    r2 = 1 - float((e ** 2).sum()) / sst if sst > 0 else np.nan
    return dict(n=n, mae=float(np.abs(e).mean()), rmse=float(np.sqrt((e ** 2).mean())), biais=float(e.mean()), r2=r2, r2_ajuste=r2_ajuste(r2, n, p))


def lignes(g, ident, jeu, d, pred, p):
    """Chaque puits, puis le regroupement : toutes journées réunies, et chaque puits pesant autant."""
    y = d.WHP_psig.to_numpy(float); pred = np.asarray(pred, float); out, par = [], []
    for w in GROUPES[g]['puits']:
        m = (d.Well == w).to_numpy()
        if m.sum() < 2:
            continue
        par.append(mesurer(y[m], pred[m], p)); out.append(dict(puits=w, **par[-1]))
    out.append(dict(puits='tous', **mesurer(y, pred, p)))
    out.append(dict(puits='tous_egal', n=len(y), mae=float(np.mean([x['mae'] for x in par])), rmse=float(np.sqrt(np.mean([x['rmse'] ** 2 for x in par]))),
                    biais=float(np.mean([x['biais'] for x in par])), r2=np.nan, r2_ajuste=np.nan))
    return [dict(groupe=g, modele=ident, nom=nom(ident), famille=famille(ident), jeu=jeu, p=p, **l) for l in out]


def ecart_a_huber(d, ident, reps=2000, graine=0):
    """RMSE du modèle moins RMSE de Huber, toutes journées réunies, avec son intervalle à 95 % : on retire au sort
    des fenêtres entières de 200 jours, puits par puits. Positif : le modèle fait pire que Huber."""
    rng = np.random.default_rng(graine); y = d.WHP_psig.to_numpy(float); tot, obs = None, np.zeros(3)
    a2, h2 = (d[ident].to_numpy(float) - y) ** 2, (d['huber'].to_numpy(float) - y) ** 2
    for w in d.Well.unique():
        m = (d.Well == w).to_numpy(); f = d.fenetre.to_numpy()[m]; fen = np.unique(f)
        A = np.array([[a2[m][f == v].sum(), h2[m][f == v].sum(), (f == v).sum()] for v in fen]); B = A[rng.integers(0, len(fen), (reps, len(fen)))].sum(axis=1)
        tot = B if tot is None else tot + B; obs = obs + A.sum(axis=0)
    t = np.sqrt(tot[:, 0] / tot[:, 2]) - np.sqrt(tot[:, 1] / tot[:, 2])
    return dict(ecart_rmse_huber=float(np.sqrt(obs[0] / obs[2]) - np.sqrt(obs[1] / obs[2])), ecart_bas=float(np.quantile(t, .025)), ecart_haut=float(np.quantile(t, .975)))


def colonnes_du_modele(k):
    """Nombre de colonnes que reçoit le modèle de chaque regroupement, compté sur l'apprentissage."""
    return {g: Preparation(c['entrees'], c['cible']).fit(k[(k.groupe == g) & (k.jeu == 'train')]).X(k[(k.groupe == g) & (k.jeu == 'train')]).shape[1] for g, c in GROUPES.items()}


def main():
    k = charger(); P = colonnes_du_modele(k); m = pd.read_csv(os.path.join(SORTIE, 'metriques.csv')); tout, gaps = [], []
    for g, c in GROUPES.items():
        O = pd.read_csv(os.path.join(SORTIE, f'predictions_{g}.csv')); S = pd.read_csv(os.path.join(SORTIE, f'marche_stricte_predictions_{g}.csv'))
        idents = [i for i in ORDRE if i in O.columns]
        # les deux repères n'ont pas de réglages : leur marche avant est déjà stricte, sur les mêmes journées
        av = O[O.jeu == 'avant'].merge(S[['Well', 'Date']], on=['Well', 'Date']); assert len(av) == len(S) == (O.jeu == 'avant').sum()
        for i in idents:
            p = P[g] if i in CATALOGUE else None
            for jeu in ('val', 'test', 'avant'):
                d = O[O.jeu == jeu]; tout += lignes(g, i, jeu, d, d[i], p)
            src = S if i in S.columns else av
            tout += lignes(g, i, 'stricte', src, src[i], p)
            if i != 'huber':
                for jeu, dd in (('test', O[O.jeu == 'test']), ('avant', O[O.jeu == 'avant']), ('stricte', S.assign(**{i: src[i].to_numpy()}) if i not in S.columns else S)):
                    gaps.append(dict(groupe=g, modele=i, jeu=jeu, puits='tous', **ecart_a_huber(dd, i)))
            # apprentissage : les prédictions ne sont pas gardées, on reprend metriques.csv (R² arrondi au millième)
            tr = m[(m.groupe == g) & (m.modele == i) & (m.jeu == 'train')].set_index('puits')
            par = [tr.loc[w] for w in c['puits']]
            for w in list(c['puits']) + ['tous']:
                r = tr.loc[w]
                tout.append(dict(groupe=g, modele=i, nom=nom(i), famille=famille(i), jeu='train', p=p, puits=w, n=int(r.n), mae=float(r.mae_jours), rmse=float(r.rmse),
                                 biais=float(r.biais), r2=float(r.r2), r2_ajuste=r2_ajuste(float(r.r2), int(r.n), p)))
            tout.append(dict(groupe=g, modele=i, nom=nom(i), famille=famille(i), jeu='train', p=p, puits='tous_egal', n=int(tr.loc['tous'].n), mae=float(np.mean([x.mae_jours for x in par])),
                             rmse=float(np.sqrt(np.mean([x.rmse ** 2 for x in par]))), biais=float(np.mean([x.biais for x in par])), r2=np.nan, r2_ajuste=np.nan))
    d = pd.DataFrame(tout).merge(pd.DataFrame(gaps), on=['groupe', 'modele', 'jeu', 'puits'], how='left')
    d[['mae', 'rmse', 'biais', 'ecart_rmse_huber', 'ecart_bas', 'ecart_haut']] = d[['mae', 'rmse', 'biais', 'ecart_rmse_huber', 'ecart_bas', 'ecart_haut']].round(3); d[['r2', 'r2_ajuste']] = d[['r2', 'r2_ajuste']].round(6)
    d.to_csv(os.path.join(SORTIE, 'mesures_completes.csv'), index=False)
    print(f'mesures_completes.csv : {len(d)} lignes ; colonnes par modèle : {P}')
    h = d[(d.modele == 'huber') & d.jeu.isin(['test', 'stricte'])]
    print(h[['groupe', 'jeu', 'puits', 'n', 'mae', 'rmse', 'r2', 'r2_ajuste']].to_string(index=False))


if __name__ == '__main__':
    main()
