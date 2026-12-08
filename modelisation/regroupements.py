"""Les regroupements ont-ils du sens ? RMSE de chaque puits et du tout, selon la façon de regrouper les puits.

    python modelisation/regroupements.py        # quelques minutes sur 2 cœurs

Même épreuve que « regroupement » dans preuves.py (mêmes journées, mêmes entrées), avec en plus la RMSE, le R² et
le modèle retenu lui-même. Trois modèles de référence, identiques pour chaque façon de regrouper :
    rigide   régression ridge, réglages fixes ;
    souple   boosting par histogrammes, réglages fixes ;
    huber    le modèle retenu ; ses réglages sont rechoisis sur la validation pour chaque ensemble de puits (grille de zoo.py).
Deux périmètres :
    W02 à W05   cible Pd − WHP, entrées du modèle B : les 15 façons de regrouper ces quatre puits ;
    W01         cible WHP − FLP (la seule possible sans Pd), entrées du modèle A : W01 seul, ou appris avec les quatre autres.
Deux notes : le test du découpage glissant, et la marche avant (réglages vus une fois).

Sorties, dans modelisation/resultats/ :
    regroupements.csv            une ligne par façon de regrouper, modèle de référence, note et puits
                                 (puits = tous : toutes journées réunies ; tous_egal : chaque puits pèse autant).
                                 ecart_rmse = RMSE de cette façon de regrouper moins celle du regroupement retenu,
                                 avec son intervalle à 95 % (fenêtres entières retirées au sort) : positif = fait pire.
    regroupements_reglages.csv   réglages de Huber retenus pour chaque ensemble de puits
"""
import itertools, json, os, time, warnings
import numpy as np, pandas as pd
from joblib import Parallel, delayed
from commun import GROUPES, SORTIE, Preparation, macro, plis_marche_avant
from preuves import CIBLES, sonde, table_etendue
from zoo import fabriquer, reglages_possibles

warnings.filterwarnings('ignore')
QUATRE = ['W02', 'W03', 'W04', 'W05']; CINQ = ['W01'] + QUATRE
SONDES = ('rigide', 'souple', 'huber')


def erreurs(T, puits, entrees, cible, genre):
    """Un modèle pour la liste `puits`. Rend prédit − mesuré sur la WHP, par journée gardée : colonnes test et avant."""
    warnings.filterwarnings('ignore')
    col, retour, signe = CIBLES[cible]
    K = T[(T.code == '') & T.Well.isin(puits)].copy(); K['unite'] = K.Well + '-' + K.installation.astype(str); K = K[K[col].notna()]

    def ecart(tr, te, r):
        prep = Preparation(entrees, col).fit(tr); X = prep.X(tr)
        m = fabriquer('huber', X.columns, r) if genre == 'huber' else sonde(genre, X.columns)
        p = m.fit(X, prep.y(tr)).predict(prep.X(te)) + prep.niveau_de(te)
        return te[retour].to_numpy() + signe * p - te.WHP_psig.to_numpy()

    tr, va, te = (K[K.jeu == j] for j in ('train', 'val', 'test')); r, note = None, np.inf
    if genre == 'huber':                                    # comme entrainer.py : erreur absolue moyenne de validation, chaque puits pesant autant
        for x in reglages_possibles('huber'):
            n = macro(np.abs(ecart(tr, va, x)), va.Well)
            if n < note - 1e-9:
                r, note = x, n
    out = pd.DataFrame(index=K.index, columns=['test', 'avant'], dtype=float)
    out.loc[te.index, 'test'] = ecart(tr, te, r)
    for w, f, itr, ite in plis_marche_avant(K):
        out.loc[ite, 'avant'] = ecart(K.loc[itr], K.loc[ite], r)
    return out, r


def resume(T, e, puits):
    """Par puits, puis toutes journées réunies (tous), puis chaque puits pesant autant (tous_egal)."""
    lignes = []
    for jeu in ('test', 'avant'):
        x = e[jeu].dropna(); x = x[T.loc[x.index, 'Well'].isin(puits)]
        if len(x) == 0:
            continue
        w = T.loc[x.index, 'Well'].to_numpy(); y = T.loc[x.index, 'WHP_psig'].to_numpy(float); v = x.to_numpy(float); par = []

        def un(m):
            sst = float(((y[m] - y[m].mean()) ** 2).sum())
            return dict(n=int(m.sum()), mae=float(np.abs(v[m]).mean()), rmse=float(np.sqrt((v[m] ** 2).mean())), r2=1 - float((v[m] ** 2).sum()) / sst)
        for p in puits:
            par.append(un(w == p)); lignes.append(dict(jeu=jeu, puits=p, **par[-1]))
        if len(puits) > 1:
            lignes.append(dict(jeu=jeu, puits='tous', **un(np.ones(len(v), bool))))
            lignes.append(dict(jeu=jeu, puits='tous_egal', n=len(v), mae=float(np.mean([a['mae'] for a in par])), rmse=float(np.sqrt(np.mean([a['rmse'] ** 2 for a in par]))), r2=np.nan))
    return lignes


def ecarts(T, e, e_ref, puits, reps=2000, graine=0):
    """Écart de RMSE à la référence (positif = fait pire), par puits et toutes journées réunies, avec son intervalle
    à 95 % : on retire au sort des fenêtres entières de 200 jours, puits par puits, comme dans preuves.py."""
    rng = np.random.default_rng(graine); lignes = []
    for jeu in ('test', 'avant'):
        x = pd.concat([e[jeu], e_ref[jeu]], axis=1, keys=['a', 'r']).dropna(); x = x[T.loc[x.index, 'Well'].isin(puits)]
        if len(x) == 0:
            continue
        info = T.loc[x.index, ['Well', 'fenetre']]; tot = None; obs = np.zeros(3); mse_b, mse_o = [], []       # par puits : erreur quadratique moyenne (option, référence)
        for p in puits:
            m = (info.Well == p).to_numpy(); f = info.fenetre.to_numpy()[m]; fen = np.unique(f)
            A = np.array([[(x.a.to_numpy()[m][f == v] ** 2).sum(), (x.r.to_numpy()[m][f == v] ** 2).sum(), (f == v).sum()] for v in fen])
            t = rng.integers(0, len(fen), (reps, len(fen))); B = A[t].sum(axis=1)                    # reps x 3 : somme des carrés (option, référence), journées
            d = np.sqrt(B[:, 0] / B[:, 2]) - np.sqrt(B[:, 1] / B[:, 2]); o = A.sum(axis=0)
            lignes.append(dict(jeu=jeu, puits=p, ecart_rmse=float(np.sqrt(o[0] / o[2]) - np.sqrt(o[1] / o[2])), ecart_bas=float(np.quantile(d, .025)), ecart_haut=float(np.quantile(d, .975)), fenetres=len(fen)))
            tot = B if tot is None else tot + B; obs = obs + o; mse_b.append(B[:, :2] / B[:, 2:]); mse_o.append(o[:2] / o[2])
        if len(puits) > 1:
            d = np.sqrt(tot[:, 0] / tot[:, 2]) - np.sqrt(tot[:, 1] / tot[:, 2])
            lignes.append(dict(jeu=jeu, puits='tous', ecart_rmse=float(np.sqrt(obs[0] / obs[2]) - np.sqrt(obs[1] / obs[2])), ecart_bas=float(np.quantile(d, .025)), ecart_haut=float(np.quantile(d, .975)), fenetres=np.nan))
            mb, mo = np.mean(mse_b, axis=0), np.mean(mse_o, axis=0); d = np.sqrt(mb[:, 0]) - np.sqrt(mb[:, 1])                    # chaque puits pesant autant
            lignes.append(dict(jeu=jeu, puits='tous_egal', ecart_rmse=float(np.sqrt(mo[0]) - np.sqrt(mo[1])), ecart_bas=float(np.quantile(d, .025)), ecart_haut=float(np.quantile(d, .975)), fenetres=np.nan))
    return lignes


def partitions(elts):
    if len(elts) == 1:
        yield [elts]; return
    premier, reste = elts[0], elts[1:]
    for part in partitions(reste):
        for i in range(len(part)):
            yield part[:i] + [[premier] + part[i]] + part[i + 1:]
        yield [[premier]] + part


def main():
    t0 = time.time(); T = table_etendue()
    ent_b, ent_a = GROUPES['B']['entrees'], GROUPES['A']['entrees']
    sous = [list(s) for n in range(1, 5) for s in itertools.combinations(QUATRE, n)]
    taches = [('colonne', '+'.join(S), S, ent_b, s) for s in SONDES for S in sous] + [('duse', '+'.join(S), S, ent_a, s) for s in SONDES for S in (['W01'], CINQ)]
    res = Parallel(n_jobs=2)(delayed(erreurs)(T, S, ent, cib, s) for cib, lib, S, ent, s in taches)
    par = {(cib, lib, s): r for (cib, lib, S, ent, s), r in zip(taches, res)}
    print(f'{len(taches)} modèles appris · {time.time() - t0:.0f} s', flush=True)
    lignes, gaps = [], []
    for s in SONDES:
        e_ref = pd.concat([par[('colonne', b, s)][0] for b in ('W02+W03+W05', 'W04')])          # le regroupement retenu
        for part in partitions(QUATRE):
            blocs = sorted(['+'.join(sorted(b)) for b in part]); lib = ' | '.join(blocs)
            e = pd.concat([par[('colonne', b, s)][0] for b in blocs]); cle = dict(perimetre='W02 à W05', partition=lib, modeles=len(blocs), retenu=lib == 'W02+W03+W05 | W04', sonde=s)
            lignes += [dict(**cle, **l) for l in resume(T, e, QUATRE)]; gaps += [dict(**cle, **l) for l in ecarts(T, e, e_ref, QUATRE)]
        for lib, ret in (('W01', True), ('+'.join(CINQ), False)):
            cle = dict(perimetre='W01', partition=lib, modeles=1, retenu=ret, sonde=s)
            lignes += [dict(**cle, **l) for l in resume(T, par[('duse', lib, s)][0], ['W01'])]; gaps += [dict(**cle, **l) for l in ecarts(T, par[('duse', lib, s)][0], par[('duse', 'W01', s)][0], ['W01'])]
    d = pd.DataFrame(lignes).merge(pd.DataFrame(gaps), on=['perimetre', 'partition', 'modeles', 'retenu', 'sonde', 'jeu', 'puits'], how='left')
    d[['mae', 'rmse', 'ecart_rmse', 'ecart_bas', 'ecart_haut']] = d[['mae', 'rmse', 'ecart_rmse', 'ecart_bas', 'ecart_haut']].round(3); d['r2'] = d.r2.round(6)
    d.to_csv(os.path.join(SORTIE, 'regroupements.csv'), index=False)
    rg = pd.DataFrame([dict(cible=cib, puits=lib, reglages=json.dumps(r).strip('{}').replace('"', '')) for (cib, lib, s), (e, r) in par.items() if s == 'huber'])
    rg.to_csv(os.path.join(SORTIE, 'regroupements_reglages.csv'), index=False)
    print(f'regroupements.csv : {len(d)} lignes · {time.time() - t0:.0f} s')
    cles = ['W02 | W03 | W04 | W05', 'W02+W03+W05 | W04', 'W02+W03+W04+W05']
    v = d[d.partition.isin(cles) & (d.sonde == 'huber')].pivot_table(index=['jeu', 'partition'], columns='puits', values='rmse', sort=False)
    print(v.round(1).to_string()); print(d[d.perimetre == 'W01'].to_string(index=False))


if __name__ == '__main__':
    main()
