"""Comparer les modèles sous d'autres angles que l'erreur moyenne.

    python modelisation/comparaisons.py      # deux à trois minutes sur 2 cœurs

    fenetres      erreur de chaque modèle fenêtre par fenêtre : où et quand chacun décroche
    rangs         dix critères par modèle (précision, tenue, surapprentissage, régularité, intervalles, coût) et leur rang
    essais        l'erreur de validation de chaque réglage essayé : ce que coûte un mauvais réglage
    robustesse    modèles réappris tels quels, puis capteurs bruités ou en panne sur le test (5 tirages par niveau de bruit)
                  niveau x = écart-type de x psi sur les pressions, de x % de leur dispersion sur les autres capteurs
    eloignement   pour chaque journée évaluée, sa distance au domaine d'apprentissage (1 = aussi entourée qu'une journée apprise)
    paires        les modèles deux à deux : qui gagne, de combien (intervalle à 95 %), sur quelle part des journées,
                  et si leurs erreurs tombent les mêmes jours (corrélation des résidus)

Sorties, dans modelisation/resultats/ : fenetres.csv, rangs.csv, essais.csv, robustesse.csv, eloignement.csv, paires.csv
"""
import json, os, time, warnings
from itertools import combinations
import numpy as np, pandas as pd
from joblib import Parallel, delayed
from sklearn.neighbors import NearestNeighbors
from commun import GROUPES, SORTIE, Preparation, charger, macro, plis_marche_avant, vers_whp
from zoo import CATALOGUE, ORDRE, continues, fabriquer, nom, sans_redondance

warnings.filterwarnings('ignore')
MODELES = list(CATALOGUE)
CAPTEURS = {'A': ['FLP_psig', 'Pi_psia', 'BSW', 'Choke', 'Freq', 'Rate'], 'B': ['FLP_psig', 'Pd_psia', 'Pi_psia', 'BSW', 'Choke'],
            'C': ['FLP_psig', 'Pd_psia', 'Pi_psia', 'BSW', 'Choke', 'Freq', 'Rate']}
PRESSIONS = ('FLP_psig', 'Pd_psia', 'Pi_psia')
NIVEAUX = (1, 2, 5, 10); RNG = np.random.default_rng(0)
lire = lambda f: pd.read_csv(os.path.join(SORTIE, f + '.csv'))


def fenetres():
    lignes = []
    for g in GROUPES:
        P = pd.read_csv(os.path.join(SORTIE, f'predictions_{g}.csv'), parse_dates=['Date']); P = P[P.jeu != 'val']
        for (jeu, w, f), d in P.groupby(['jeu', 'Well', 'fenetre']):
            for m in ORDRE:
                e = d[m] - d.WHP_psig
                lignes.append(dict(groupe=g, modele=m, jeu=jeu, puits=w, fenetre=int(f), debut=d.Date.min().date(), journees=len(d), mae=e.abs().mean(), biais=e.mean()))
    return pd.DataFrame(lignes)


def rangs(fen):
    M = lire('metriques'); M = M[M.puits == 'tous'].pivot_table(index=['groupe', 'modele'], columns='jeu', values=['mae', 'p90', 'biais'])
    R = lire('residus'); C = lire('couverture'); T = lire('reglages').set_index(['groupe', 'modele'])
    lignes = []
    for g in GROUPES:
        tous = 'tous' if len(GROUPES[g]['puits']) > 1 else GROUPES[g]['puits'][0]
        for m in MODELES:
            x = M.loc[(g, m)]
            c = C[(C.groupe == g) & (C.modele == m) & (C.jeu == 'avant') & (C.niveau == 90)]
            r = R[(R.groupe == g) & (R.modele == m) & (R.jeu == 'test') & (R.puits == tous)]
            f = fen[(fen.groupe == g) & (fen.modele == m) & (fen.jeu == 'avant')]
            v = [('Erreur en régime connu', 'psi', x[('mae', 'test')]), ('Erreur en régime à venir', 'psi', x[('mae', 'avant')]),
                 ('Pire journée sur dix (test)', 'psi', x[('p90', 'test')]), ('Biais, en valeur absolue', 'psi', abs(x[('biais', 'test')])),
                 ('Surapprentissage : test moins apprentissage', 'psi', x[('mae', 'test')] - x[('mae', 'train')]),
                 ('Perte en régime à venir', 'psi', x[('mae', 'avant')] - x[('mae', 'test')]),
                 ('Irrégularité entre fenêtres', 'psi', f.mae.std()),
                 ('Intervalle à 90 % : points manquants', 'points', max(0.0, 90 - float((c.couverture * c.n).sum() / c.n.sum())) if len(c) else np.nan),
                 ('Mémoire des résidus', 'corrélation', float(r.rho1.iloc[0]) if len(r) else np.nan),
                 ('Temps d’apprentissage', 's', float(T.loc[(g, m), 'temps_fit_s']))]
            lignes += [dict(groupe=g, modele=m, nom=nom(m), ordre=i, critere=c_, unite=u, valeur=val) for i, (c_, u, val) in enumerate(v)]
    d = pd.DataFrame(lignes)
    d['rang'] = d.groupby(['groupe', 'critere']).valeur.rank(method='min')
    moy = d.groupby(['groupe', 'modele', 'nom'], as_index=False).rang.mean().rename(columns={'rang': 'valeur'})
    moy['ordre'] = 10; moy['critere'] = 'Rang moyen'; moy['unite'] = 'rang'; moy['rang'] = moy.groupby('groupe').valeur.rank(method='min')
    return pd.concat([d, moy], ignore_index=True)


def essais():
    lignes = []
    for r in lire('reglages').itertuples():
        e = [x for x in json.loads(r.detail_essais) if x.get('mae_val') is not None]
        for x in e:
            lignes.append(dict(groupe=r.groupe, modele=r.modele, nom=r.nom, reglages=x['reglages'].strip('{}').replace('"', ''), mae_val=x['mae_val'],
                               temps_s=x.get('temps_s'), retenu='oui' if json.loads(x['reglages']) == json.loads(r.reglages) else 'non', essais=len(e)))
    return pd.DataFrame(lignes)


def derivees(d):
    d = d.copy(); d['Pi_FLP'] = d.Pi_psia - d.FLP_psig
    if 'Pd_psia' in d and d.Pd_psia.notna().any():
        d['dP_ligne'] = d.Pd_psia - d.FLP_psig; d['DPp'] = d.Pd_psia - d.Pi_psia
    return d


def robustesse_un(g, ident, r, tr, te):
    c = GROUPES[g]; prep = Preparation(c['entrees'], c['cible']).fit(tr); X = prep.X(tr)
    r = {k: tuple(v) if isinstance(v, list) else v for k, v in r.items()}
    m = fabriquer(ident, X.columns, r).fit(X, prep.y(tr)); y = te.WHP_psig.to_numpy(); rng = np.random.default_rng(0)
    err = lambda d: macro(np.abs(vers_whp(g, d, m.predict(prep.X(d)) + prep.niveau_de(d)) - y), d.Well)
    sd = tr.groupby('Well')[CAPTEURS[g]].std(); med = tr.groupby('unite')[CAPTEURS[g]].median()

    def bruite(capteurs, x):
        d = te.copy()
        for s in capteurs:
            ech = x if s in PRESSIONS else x / 100 * d.Well.map(sd[s]).to_numpy()
            d[s] = d[s] + rng.normal(0, 1, len(d)) * ech
        return derivees(d)

    net = err(te); lignes = [dict(epreuve='net', capteur='tous', niveau=0, mae=net)]
    for x in NIVEAUX:
        lignes.append(dict(epreuve='bruit', capteur='tous', niveau=x, mae=np.mean([err(bruite(CAPTEURS[g], x)) for _ in range(5)])))
    for s in CAPTEURS[g]:
        lignes.append(dict(epreuve='bruit_capteur', capteur=s, niveau=5, mae=np.mean([err(bruite([s], 5)) for _ in range(5)])))
        d = te.copy(); d[s] = d.unite.map(med[s]).to_numpy()
        lignes.append(dict(epreuve='panne', capteur=s, niveau=0, mae=err(derivees(d))))
    return [dict(groupe=g, modele=ident, nom=nom(ident), **l, hausse=l['mae'] - net) for l in lignes]


def eloignement(k):
    """Distance moyenne aux 5 journées d'apprentissage les plus proches, entrées réduites, rapportée à ce qu'elle vaut
    d'ordinaire entre journées d'apprentissage."""
    def distances(g, tr, te):
        c = GROUPES[g]; prep = Preparation(c['entrees'], c['cible'], indicateurs=False).fit(tr)
        cols = continues(sans_redondance(c['entrees'])); A, B = prep.X(tr)[cols].to_numpy(float), prep.X(te)[cols].to_numpy(float)
        mu, s = A.mean(0), A.std(0) + 1e-9; A, B = (A - mu) / s, (B - mu) / s
        nn = NearestNeighbors(n_neighbors=min(6, len(A))).fit(A)
        return nn.kneighbors(B, min(5, len(A)))[0].mean(1) / max(np.median(nn.kneighbors(A)[0][:, 1:].mean(1)), 1e-9)
    blocs = []
    for g in GROUPES:
        kg = k[k.groupe == g]; tr = kg[kg.jeu == 'train']
        for j in ('val', 'test'):
            te = kg[kg.jeu == j]; blocs.append(pd.DataFrame(dict(groupe=g, Well=te.Well, Date=te.Date, jeu=j, eloignement=distances(g, tr, te))))
        for w, f, itr, ite in plis_marche_avant(kg):
            te = kg.loc[ite]; blocs.append(pd.DataFrame(dict(groupe=g, Well=te.Well, Date=te.Date, jeu='avant', eloignement=distances(g, kg.loc[itr], te))))
    return pd.concat(blocs, ignore_index=True)


def ecart(P, a, b, reps=400):
    """P : les journées d'un jeu (Well, fenetre). a, b : erreurs absolues de deux modèles. Rend l'erreur de a (chaque puits
    pèse autant), l'écart a − b et son intervalle à 95 % (fenêtres entières retirées au sort, puits par puits)."""
    obs, boots = [], []
    for w, i in P.groupby('Well').indices.items():
        fen, inv = np.unique(P.fenetre.to_numpy()[i], return_inverse=True); d = a[i] - b[i]
        obs.append((a[i].mean(), d.mean())); S, N = np.bincount(inv, d), np.bincount(inv)
        t = RNG.integers(0, len(fen), (reps, len(fen))); boots.append(S[t].sum(1) / N[t].sum(1))
    bt = np.mean(boots, axis=0)
    return float(np.mean([o[0] for o in obs])), float(np.mean([o[1] for o in obs])), float(np.quantile(bt, .025)), float(np.quantile(bt, .975))


def paires():
    lignes = []
    for g in GROUPES:
        P = pd.read_csv(os.path.join(SORTIE, f'predictions_{g}.csv'), parse_dates=['Date'])
        for jeu in ('test', 'avant'):
            D = P[P.jeu == jeu].reset_index(drop=True); y = D.WHP_psig.to_numpy(); A = {m: np.abs(D[m].to_numpy() - y) for m in MODELES}
            centre = lambda m: (D[m] - D.WHP_psig) - (D[m] - D.WHP_psig).groupby(D.Well).transform('mean')
            C = pd.DataFrame({m: centre(m) for m in MODELES}).corr()
            for a, b in combinations(MODELES, 2):
                ma, ec, bas, haut = ecart(D, A[a], A[b])
                lignes.append(dict(groupe=g, jeu=jeu, a=a, b=b, mae_a=ma, mae_b=macro(A[b], D.Well), ecart=ec, ecart_bas=bas, ecart_haut=haut,
                                   lecture='a gagne' if haut < 0 else 'b gagne' if bas > 0 else 'non départagés',
                                   part_a=100 * float((A[a] < A[b]).mean()), correlation=float(C.loc[a, b])))
    return pd.DataFrame(lignes)


def main():
    t0 = time.time(); k = charger(); sorties = {}
    sorties['fenetres'] = fenetres(); sorties['rangs'] = rangs(sorties['fenetres']); sorties['essais'] = essais(); sorties['paires'] = paires()
    sorties['eloignement'] = eloignement(k); print(f'éloignement fait · {time.time() - t0:.0f} s', flush=True)
    R = {(r.groupe, r.modele): json.loads(r.reglages) for r in lire('reglages').itertuples()}
    taches = [(g, m, R[(g, m)], k[(k.groupe == g) & (k.jeu == 'train')], k[(k.groupe == g) & (k.jeu == 'test')]) for g in GROUPES for m in MODELES]
    sorties['robustesse'] = pd.DataFrame([l for ls in Parallel(n_jobs=2)(delayed(robustesse_un)(*t) for t in taches) for l in ls])
    for f, d in sorties.items():
        d[d.select_dtypes('float').columns] = d.select_dtypes('float').round(3)
        d.to_csv(os.path.join(SORTIE, f + '.csv'), index=False)
    print(f'terminé · {time.time() - t0:.0f} s')
    r = sorties['robustesse']
    print(r[r.epreuve.isin(['net', 'bruit'])].pivot_table(index=['groupe', 'modele'], columns='niveau', values='mae', sort=False).round(1).to_string())
    print(r[r.epreuve == 'panne'].pivot_table(index=['groupe', 'modele'], columns='capteur', values='hausse', sort=False).round(0).to_string())
    print(sorties['rangs'][sorties['rangs'].critere == 'Rang moyen'].sort_values(['groupe', 'rang'])[['groupe', 'nom', 'valeur']].to_string())


if __name__ == '__main__':
    main()
