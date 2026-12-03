"""Ce que chaque modèle fait de ses variables, et ce que lui apporte la quantité de données.

    python modelisation/variables.py        # quatre à six minutes

Relit les réglages retenus (resultats/reglages.csv), réapprend chaque modèle sur l'apprentissage, puis mesure :
    importance.csv      hausse de l'erreur de test quand on mélange une variable (20 tirages, mélange à l'intérieur de chaque puits)
    dependance.csv      effet moyen d'une variable sur la WHP prédite, les autres laissées telles quelles (15 valeurs entre ses 5e et 95e centiles)
    apprentissage.csv   erreur de validation et de test selon la part des journées d'apprentissage utilisée (3 tirages par part)
    correlations.csv    corrélation de Spearman entre entrées, et avec la cible physique, après retrait du niveau de chaque unité
    redondance.csv      facteur d'inflation de la variance de chaque entrée (à quel point les autres la prédisent)
"""
import json, os, warnings
import numpy as np, pandas as pd
from joblib import Parallel, delayed
from commun import GROUPES, SORTIE, Preparation, charger, macro, vers_whp
from zoo import CATALOGUE, fabriquer

warnings.filterwarnings('ignore')
PARTS = [0.1, 0.2, 0.35, 0.5, 0.75, 1.0]


def erreur(g, m, prep, d):
    return macro(np.abs(vers_whp(g, d, m.predict(prep.X(d)) + prep.niveau_de(d)) - d.WHP_psig.to_numpy()), d.Well)


def un_modele(g, ident, reglages, tr, va, te):
    c = GROUPES[g]; rng = np.random.default_rng(0)
    prep = Preparation(c['entrees'], c['cible']).fit(tr); Xtr = prep.X(tr)
    m = fabriquer(ident, Xtr.columns, reglages).fit(Xtr, prep.y(tr))
    Xte, niv = prep.X(te), prep.niveau_de(te); whp = te.WHP_psig.to_numpy()
    ref = macro(np.abs(vers_whp(g, te, m.predict(Xte) + niv) - whp), te.Well)
    imp, dep, app = [], [], []
    for v in c['entrees']:
        liees = [x for x in (v, 'vide_' + v) if x in Xte.columns]; hausses = []
        for _ in range(20):
            Xp = Xte.copy()
            for w in te.Well.unique():
                i = np.flatnonzero((te.Well == w).to_numpy()); Xp.iloc[i, [Xp.columns.get_loc(x) for x in liees]] = Xte.iloc[rng.permutation(i)][liees].to_numpy()
            hausses.append(macro(np.abs(vers_whp(g, te, m.predict(Xp) + niv) - whp), te.Well) - ref)
        imp.append(dict(groupe=g, modele=ident, variable=v, hausse_mae=np.mean(hausses), ecart_type=np.std(hausses), mae_reference=ref))
        base = Xte.sample(min(400, len(Xte)), random_state=0); grille = np.quantile(tr[v].dropna(), np.linspace(.05, .95, 15))
        moy = []
        for x in grille:
            Xg = base.copy(); Xg[v] = x
            if 'vide_' + v in Xg.columns:
                Xg['vide_' + v] = 0.0
            moy.append(c['signe'] * m.predict(Xg).mean())
        centre = float(np.median(moy))
        dep += [dict(groupe=g, modele=ident, variable=v, x=float(x), effet_whp=float(e - centre)) for x, e in zip(grille, moy)]
    for part in PARTS:
        for graine in range(1 if part == 1.0 else 3):
            sous = tr if part == 1.0 else tr.groupby('Well', group_keys=False).sample(frac=part, random_state=graine)
            try:
                pp = Preparation(c['entrees'], c['cible']).fit(sous); Xs = pp.X(sous)
                ms = fabriquer(ident, Xs.columns, reglages).fit(Xs, pp.y(sous))
                app.append(dict(groupe=g, modele=ident, part=part, journees=len(sous), tirage=graine, mae_val=erreur(g, ms, pp, va), mae_test=erreur(g, ms, pp, te)))
            except Exception:
                pass
    return imp, dep, app


def main():
    k = charger(); reg = pd.read_csv(os.path.join(SORTIE, 'reglages.csv'))
    taches, cor, vif = [], [], []
    for g, c in GROUPES.items():
        kg = k[k.groupe == g]; tr, va, te = (kg[kg.jeu == j] for j in ('train', 'val', 'test'))
        for _, r in reg[(reg.groupe == g) & reg.modele.isin(list(CATALOGUE))].iterrows():
            rg = json.loads(r.reglages)
            if 'hidden_layer_sizes' in rg:
                rg['hidden_layer_sizes'] = tuple(rg['hidden_layer_sizes'])
            taches.append(delayed(un_modele)(g, r.modele, rg, tr, va, te))
        # corrélations et redondance, sur l'apprentissage, après retrait du niveau de chaque unité (ce que voient les modèles)
        z = tr[c['entrees'] + [c['cible']]].copy(); z = z - z.groupby(tr.unite).transform('median')
        rho = z.corr(method='spearman')
        cor += [dict(groupe=g, a=a, b=b, rho=float(rho.loc[a, b])) for a in rho.index for b in rho.columns]
        for jeu_vars, lib in ((c['entrees'], 'toutes les entrées'), ([v for v in c['entrees'] if v != 'dP_ligne'], 'sans dP_ligne')):
            zz = z[jeu_vars].fillna(0.0); zz = (zz - zz.mean()) / zz.std()
            for v in jeu_vars:
                A = np.column_stack([np.ones(len(zz)), zz.drop(columns=v).to_numpy()]); y = zz[v].to_numpy()
                b, *_ = np.linalg.lstsq(A, y, rcond=None); r2 = 1 - ((y - A @ b) ** 2).sum() / (y ** 2).sum()
                vif.append(dict(groupe=g, jeu_de_variables=lib, variable=v, r2_par_les_autres=min(r2, 1.0), vif=float(min(1 / max(1 - r2, 1e-6), 9999))))
    res = Parallel(n_jobs=2)(taches)
    for nomf, lignes in (('importance', sum((r[0] for r in res), [])), ('dependance', sum((r[1] for r in res), [])), ('apprentissage', sum((r[2] for r in res), [])),
                         ('correlations', cor), ('redondance', vif)):
        d = pd.DataFrame(lignes)
        for col in d.columns:
            if d[col].dtype == float:
                d[col] = d[col].round(4)
        d.to_csv(os.path.join(SORTIE, nomf + '.csv'), index=False); print(nomf, len(d))


if __name__ == '__main__':
    main()
