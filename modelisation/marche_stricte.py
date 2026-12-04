"""Marche avant stricte : rien de ce qui sert à prédire une fenêtre n'a vu une journée postérieure à son début.

    python modelisation/marche_stricte.py        # dix à vingt minutes sur 2 cœurs

Dans la marche avant d'entrainer.py, le modèle est réappris sur le passé seul, mais ses réglages ont été choisis une
fois pour toutes sur la validation du découpage glissant, qui couvre tout l'historique : ils ont donc « vu » la suite.
Ici, à chaque tour et pour chacun des quinze modèles :
    1. les réglages sont rechoisis sur les seules journées antérieures à la fenêtre (apprentissage -> validation du passé) ;
    2. le modèle est réappris sur tout le passé avec ces réglages ;
    3. les trois modèles moyennés sont les trois meilleurs sur la validation du passé.
Tant que le passé compte moins de 20 journées de validation, on prend le premier réglage de chaque grille et la
moyenne des quinze modèles.

Sorties, dans modelisation/resultats/ : marche_stricte.csv (comparaison avec la marche avant ordinaire),
marche_stricte_reglages.csv (réglages et modèles retenus à chaque tour), marche_stricte_predictions_<A|B|C>.csv
"""
import json, os, time, warnings
import numpy as np, pandas as pd
from joblib import Parallel, delayed
from commun import GROUPES, SORTIE, Preparation, charger, macro, plis_marche_avant, vers_whp
from zoo import CATALOGUE, fabriquer, nom, reglages_possibles

warnings.filterwarnings('ignore')
MODELES = list(CATALOGUE)


def tour(g, w, f, passe, te):
    warnings.filterwarnings('ignore')
    c = GROUPES[g]; tr, va = passe[passe.jeu == 'train'], passe[passe.jeu == 'val']; possible = len(va) >= 20 and len(tr) >= 60
    if possible:
        prep = Preparation(c['entrees'], c['cible']).fit(tr); Xtr, ytr, Xva = prep.X(tr), prep.y(tr), prep.X(va); yva = va.WHP_psig.to_numpy()
    pp = Preparation(c['entrees'], c['cible']).fit(passe); XP, yP, Xte = pp.X(passe), pp.y(passe), pp.X(te)
    out = pd.DataFrame(dict(Well=te.Well.to_numpy(), Date=te.Date.to_numpy(), fenetre=f, WHP_psig=te.WHP_psig.to_numpy())); val, choix = {}, {}
    for ident in MODELES:
        grille = reglages_possibles(ident); meilleur = (np.inf, grille[0])
        if possible:
            for r in grille:
                try:
                    err = macro(np.abs(vers_whp(g, va, fabriquer(ident, Xtr.columns, r).fit(Xtr, ytr).predict(Xva) + prep.niveau_de(va)) - yva), va.Well)
                except Exception:
                    continue
                if err < meilleur[0] - 1e-9:
                    meilleur = (err, r)
        val[ident], choix[ident] = meilleur
        out[ident] = vers_whp(g, te, fabriquer(ident, XP.columns, choix[ident]).fit(XP, yP).predict(Xte) + pp.niveau_de(te))
    top = sorted(val, key=val.get)[:3] if possible else MODELES
    out['top3'] = out[top].mean(axis=1)
    meta = [dict(groupe=g, puits=w, fenetre=int(f), debut=te.Date.min().date(), journees_passees=len(passe), regle_sur_le_passe='oui' if possible else 'non', modele=m,
                 reglages=json.dumps(choix[m], default=str).strip('{}').replace('"', ''), mae_val_passe=None if not np.isfinite(val[m]) else round(val[m], 2), dans_la_moyenne='oui' if m in top else 'non') for m in MODELES]
    return out, meta


def r2(p, y):
    return 1 - float(((p - y) ** 2).sum()) / float(((y - y.mean()) ** 2).sum())


def main():
    t0 = time.time(); k = charger(); lignes, metas = [], []
    for g in ('B', 'A', 'C'):
        kg = k[k.groupe == g]
        res = Parallel(n_jobs=2)(delayed(tour)(g, w, f, kg.loc[itr], kg.loc[ite]) for w, f, itr, ite in plis_marche_avant(kg))
        S = pd.concat([r[0] for r in res], ignore_index=True); metas += [m for r in res for m in r[1]]
        S.round(2).to_csv(os.path.join(SORTIE, f'marche_stricte_predictions_{g}.csv'), index=False)
        O = pd.read_csv(os.path.join(SORTIE, f'predictions_{g}.csv'), parse_dates=['Date']); O = O[O.jeu == 'avant'].merge(S[['Well', 'Date']], on=['Well', 'Date'])
        V = pd.read_csv(os.path.join(SORTIE, f'predictions_{g}.csv')); V = V[V.jeu == 'val']
        top_ord = sorted(MODELES, key=lambda m: macro(np.abs(V[m] - V.WHP_psig).to_numpy(), V.Well))[:3]
        yS, yO = S.WHP_psig.to_numpy(), O.WHP_psig.to_numpy()
        for m in MODELES + ['top3']:
            ps = S[m].to_numpy(); po = O[top_ord].mean(axis=1).to_numpy() if m == 'top3' else O[m].to_numpy()
            lignes.append(dict(groupe=g, modele=m, nom='Moyenne des 3 meilleurs' if m == 'top3' else nom(m), journees=len(S),
                               mae_ordinaire=macro(np.abs(po - yO), O.Well), mae_stricte=macro(np.abs(ps - yS), S.Well), r2_ordinaire=r2(po, yO), r2_stricte=r2(ps, yS)))
        d = pd.DataFrame(lignes); d['ecart'] = d.mae_stricte - d.mae_ordinaire
        d[d.select_dtypes('float').columns] = d.select_dtypes('float').round(3); d.to_csv(os.path.join(SORTIE, 'marche_stricte.csv'), index=False)
        pd.DataFrame(metas).to_csv(os.path.join(SORTIE, 'marche_stricte_reglages.csv'), index=False)
        print(f'{g} fait · {time.time() - t0:.0f} s', flush=True)
        print(d[d.groupe == g][['nom', 'mae_ordinaire', 'mae_stricte', 'ecart', 'r2_ordinaire', 'r2_stricte']].round(2).to_string(index=False), flush=True)


if __name__ == '__main__':
    main()
