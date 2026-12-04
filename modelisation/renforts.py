"""Renforcer un modèle par un autre : assemblages, duos, hybrides sur les résidus, mémoire du résidu récent.

    python modelisation/renforts.py            # cinq à dix minutes sur 2 cœurs
    python modelisation/renforts.py --rapide   # sans les hybrides (aucun réapprentissage)

Tout ce qui se choisit (membres, poids, coefficient de mémoire) se choisit sur la VALIDATION ; la mesure se fait sur le
test du découpage glissant et en marche avant, où rien n'est réglé. La référence est le modèle seul qu'on aurait retenu
honnêtement : le meilleur sur la validation. Un écart négatif = le renfort fait MIEUX que cette référence.

    assemblages   moyenne et médiane des quinze modèles de base (le mélange, déjà un assemblage, est laissé de côté), moyenne des 3 ou 5 meilleurs, poids en 1/erreur², empilement
                  (poids positifs de somme 1, moindres carrés sur la validation), meilleur duo et son dosage
    bornes        le meilleur modèle seul connu après coup, et l'oracle qui choisirait chaque jour le bon modèle
    hybrides      un modèle linéaire, puis un modèle souple appris sur les résidus qu'il laisse sur l'apprentissage (3 x 3
                  combinaisons). Variante essayée puis écartée : des résidus hors pli, fenêtre par fenêtre ; ils contiennent
                  des décalages de niveau que les entrées n'expliquent pas, et le correcteur apprend alors du bruit.
    paires        pour chaque paire de modèles : qui gagne, de combien, résidus corrélés ou non, gain de leur moyenne
    memoire       corriger la prédiction par le résidu mesuré h jours plus tôt (suppose que la WHP de ce jour-là est connue)

Sorties, dans modelisation/resultats/ : renforts.csv, poids_empilement.csv, paires.csv, memoire.csv
Les R² sont calculés sur la WHP, toutes les journées du jeu réunies.
"""
import json, os, sys, time, warnings
from itertools import combinations
import numpy as np, pandas as pd
from joblib import Parallel, delayed
from scipy.optimize import nnls
from commun import GROUPES, SORTIE, Preparation, charger, macro, plis_marche_avant, vers_whp
from zoo import CATALOGUE, fabriquer, nom

warnings.filterwarnings('ignore')
RAPIDE = '--rapide' in sys.argv
RNG = np.random.default_rng(0)
MODELES = list(CATALOGUE)
BASES, CORRECTEURS = ['ridge', 'huber', 'splines'], ['hgb', 'knn', 'foret']
RETARDS = [1, 2, 3, 5, 7]


def ecart(P, a, b=None, reps=1000):
    """P : les journées d'un jeu (Well, fenetre), index 0..n-1. a, b : erreurs absolues. Rend l'erreur de a (chaque puits
    pèse autant), l'écart a − b et son intervalle à 95 % (fenêtres entières retirées au sort, puits par puits)."""
    obs, boots = [], []
    for w, i in P.groupby('Well').indices.items():
        fen, inv = np.unique(P.fenetre.to_numpy()[i], return_inverse=True)
        d = a[i] - b[i] if b is not None else np.zeros(len(i))
        obs.append((a[i].mean(), d.mean()))
        S, N = np.bincount(inv, d), np.bincount(inv)
        t = RNG.integers(0, len(fen), (reps, len(fen))); boots.append(S[t].sum(1) / N[t].sum(1))
    bt = np.mean(boots, axis=0)
    return float(np.mean([o[0] for o in obs])), float(np.mean([o[1] for o in obs])), float(np.quantile(bt, .025)), float(np.quantile(bt, .975))


def lecture(bas, haut):
    return 'fait mieux' if haut < 0 else 'fait moins bien' if bas > 0 else 'écart non établi'


def poids_convexes(E, w):
    """Poids positifs de somme 1 qui minimisent le carré du résidu de la moyenne pondérée. E : résidus des modèles sur la
    validation, w : poids des journées. Puisque la somme vaut 1, le résidu du mélange est le mélange des résidus."""
    s = np.sqrt(w)[:, None]; K = 1e3 * float(np.abs(E * s).mean())
    p, _ = nnls(np.vstack([E * s, K * np.ones((1, E.shape[1]))]), np.r_[np.zeros(len(E)), K])
    return p / p.sum()


def assemblages(V, y):
    """Les recettes, apprises sur la validation V (journées x modèles, WHP prédite) et la WHP mesurée y."""
    w = (1 / V.groupby(V.Well).Well.transform('size')).to_numpy()
    M = V[MODELES].to_numpy(); E = M - y[:, None]
    mae = pd.Series({m: macro(np.abs(E[:, i]), V.Well) for i, m in enumerate(MODELES)}).sort_values()
    egaux = lambda membres: {m: 1 / len(membres) for m in membres}
    duo = min(((macro(np.abs(a * E[:, i] + (1 - a) * E[:, j]), V.Well), MODELES[i], MODELES[j], a)
               for i, j in combinations(range(len(MODELES)), 2) for a in np.arange(.1, .95, .1)), key=lambda t: t[0])
    inv = 1 / mae ** 2
    pc = poids_convexes(E, w)
    return mae, {
        'reference': ('Meilleur modèle seul sur la validation', 'référence', {mae.index[0]: 1.0}),
        'moyenne': ('Moyenne des quinze modèles de base', 'assemblage', egaux(MODELES)),
        'mediane': ('Médiane des quinze modèles de base', 'assemblage', None),
        'top3': ('Moyenne des 3 meilleurs', 'assemblage', egaux(list(mae.index[:3]))),
        'top5': ('Moyenne des 5 meilleurs', 'assemblage', egaux(list(mae.index[:5]))),
        'inverse': ('Poids en 1/erreur²', 'assemblage', dict(inv / inv.sum())),
        'empilement': ('Empilement à poids positifs', 'assemblage', {m: float(p) for m, p in zip(MODELES, pc) if p > 1e-4}),
        'duo': ('Meilleur duo', 'assemblage', {duo[1]: float(duo[3]), duo[2]: float(1 - duo[3])}),
    }


def hybride(g, base, corr, R, tr, tes):
    """Le modèle `base`, puis `corr` appris sur les résidus que `base` laisse sur l'apprentissage. Rend la WHP prédite de chaque jeu de `tes`."""
    c = GROUPES[g]; prep = Preparation(c['entrees'], c['cible']).fit(tr); X, y = prep.X(tr), prep.y(tr)
    mb = fabriquer(base, X.columns, R[base]).fit(X, y)
    mc = fabriquer(corr, X.columns, R[corr]).fit(X, y - mb.predict(X))
    return [vers_whp(g, te, mb.predict(prep.X(te)) + mc.predict(prep.X(te)) + prep.niveau_de(te)) for te in tes]


def lancer_hybride(g, base, corr, R, kg):
    tr, va, te = (kg[kg.jeu == j] for j in ('train', 'val', 'test'))
    pva, pte = hybride(g, base, corr, R, tr, [va, te])
    blocs = [pd.DataFrame(dict(Well=va.Well, Date=va.Date, jeu='val', p=pva)), pd.DataFrame(dict(Well=te.Well, Date=te.Date, jeu='test', p=pte))]
    for w, f, itr, ite in plis_marche_avant(kg):
        d = kg.loc[ite]
        blocs.append(pd.DataFrame(dict(Well=d.Well, Date=d.Date, jeu='avant', p=hybride(g, base, corr, R, kg.loc[itr], [d])[0])))
    return f'{base}+{corr}', pd.concat(blocs, ignore_index=True)


def memoire(P, e, h):
    """Le résidu mesuré h jours plus tôt, même puits, même jeu, même fenêtre (donc lui aussi hors apprentissage)."""
    a = P[['Well', 'jeu', 'fenetre', 'Date']].copy(); a['e'] = e
    b = a.rename(columns={'e': 'avant'}); b['Date'] = b.Date + pd.Timedelta(days=h)
    return a.merge(b, on=['Well', 'jeu', 'fenetre', 'Date'], how='left').avant.to_numpy()


def main():
    t0 = time.time(); k = charger()
    R = {(r.groupe, r.modele): json.loads(r.reglages) for r in pd.read_csv(os.path.join(SORTIE, 'reglages.csv')).itertuples()}
    renforts, poids, paires, mem = [], [], [], []
    for g in GROUPES:
        P = pd.read_csv(os.path.join(SORTIE, f'predictions_{g}.csv'), parse_dates=['Date'])
        hyb = {}
        if not RAPIDE:
            Rg = {m: R[(g, m)] for m in BASES + CORRECTEURS}; kg = k[k.groupe == g]
            for cle, d in Parallel(n_jobs=2)(delayed(lancer_hybride)(g, b, c, Rg, kg) for b in BASES for c in CORRECTEURS):
                P = P.merge(d.rename(columns={'p': cle}), on=['Well', 'Date', 'jeu'], how='left'); hyb[cle] = cle
            print(f'{g} hybrides faits · {time.time() - t0:.0f} s', flush=True)
        V = P[P.jeu == 'val'].reset_index(drop=True); mae_val, recettes = assemblages(V, V.WHP_psig.to_numpy())
        for m, (lib, _, pds) in recettes.items():
            for mo, p in (pds or {}).items():
                poids.append(dict(groupe=g, renfort=m, nom=lib, modele=mo, nom_modele=nom(mo), poids=round(p, 4), mae_val_modele=round(mae_val[mo], 3)))
        ref = recettes['reference'][2]; ref = next(iter(ref))
        for jeu in ('val', 'test', 'avant'):
            D = P[P.jeu == jeu].reset_index(drop=True); y = D.WHP_psig.to_numpy(); M = D[MODELES].to_numpy()
            A = {m: np.abs(D[m].to_numpy() - y) for m in MODELES + list(hyb)}
            cand = {m: (lib, typ, np.abs((np.median(M, axis=1) if pds is None else sum(p * D[mo].to_numpy() for mo, p in pds.items())) - y),
                        '' if pds is None else ' + '.join(f'{round(100 * p)} % {nom(mo)}' for mo, p in sorted(pds.items(), key=lambda t: -t[1])[:4]))
                    for m, (lib, typ, pds) in recettes.items()}
            for h in hyb:
                b, c = h.split('+'); cand[h] = (f'{nom(b)} + {nom(c)}', 'hybride', A[h], f'{nom(c)} appris sur les résidus de {nom(b)}')
            apres = min(MODELES, key=lambda m: macro(A[m], D.Well))
            cand['apres_coup'] = ('Meilleur modèle seul, connu après coup', 'borne', A[apres], nom(apres))
            cand['oracle'] = ('Oracle : le bon modèle chaque jour', 'borne', np.min([A[m] for m in MODELES], axis=0), 'inatteignable')
            for m, (lib, typ, a, detail) in cand.items():
                for w in list(GROUPES[g]['puits']) + (['tous'] if len(GROUPES[g]['puits']) > 1 else []) if jeu != 'val' else ['tous' if len(GROUPES[g]['puits']) > 1 else GROUPES[g]['puits'][0]]:
                    Dw = D if w == 'tous' else D[D.Well == w]; iw = Dw.index.to_numpy(); Dw = Dw.reset_index(drop=True)
                    mae, ec, bas, haut = ecart(Dw, a[iw], A[ref][iw])
                    renforts.append(dict(groupe=g, renfort=m, nom=lib, type=typ, detail=detail, jeu=jeu, puits=w, n=len(Dw), mae=mae, r2=1 - float((a[iw] ** 2).sum() / ((y[iw] - y[iw].mean()) ** 2).sum()),
                                         ecart=ec, ecart_bas=bas, ecart_haut=haut, lecture='référence' if m == 'reference' else lecture(bas, haut)))
            if jeu == 'val':
                continue
            # paires : qui gagne, de combien, et ce que vaut leur moyenne
            centre = lambda m: (D[m] - D.WHP_psig) - (D[m] - D.WHP_psig).groupby(D.Well).transform('mean')
            C = pd.DataFrame({m: centre(m) for m in MODELES}).corr()
            for a, b in combinations(MODELES, 2):
                ma, ec, bas, haut = ecart(D, A[a], A[b], reps=400); mb = macro(A[b], D.Well)
                duo = macro(np.abs((D[a].to_numpy() + D[b].to_numpy()) / 2 - y), D.Well)
                paires.append(dict(groupe=g, jeu=jeu, a=a, b=b, mae_a=ma, mae_b=mb, ecart=ec, ecart_bas=bas, ecart_haut=haut,
                                   lecture='a gagne' if haut < 0 else 'b gagne' if bas > 0 else 'non départagés',
                                   part_a=100 * float((A[a] < A[b]).mean()), correlation=float(C.loc[a, b]), mae_duo=duo, gain_duo=min(ma, mb) - duo))
        # mémoire : coefficient appris sur la validation, appliqué au test et à la marche avant
        for m in MODELES:
            e = (P[m] - P.WHP_psig).to_numpy()
            for h in RETARDS:
                av = memoire(P, e, h); ok = np.isfinite(av); v = ok & (P.jeu == 'val').to_numpy()
                if v.sum() < 20:
                    continue
                phi = float(np.clip((e[v] * av[v]).sum() / (av[v] ** 2).sum(), 0, 1))
                for jeu in ('test', 'avant'):
                    s = ok & (P.jeu == jeu).to_numpy()
                    if s.sum() < 20:
                        continue
                    ys = P.WHP_psig.to_numpy()[s]; sst = float(((ys - ys.mean()) ** 2).sum())
                    mem.append(dict(groupe=g, modele=m, jeu=jeu, retard=h, coefficient=phi, n=int(s.sum()), part=100 * s.sum() / (P.jeu == jeu).sum(),
                                    mae_sans=macro(np.abs(e[s]), P.Well[s]), mae_avec=macro(np.abs(e[s] - phi * av[s]), P.Well[s]),
                                    r2_sans=1 - float((e[s] ** 2).sum()) / sst, r2_avec=1 - float(((e[s] - phi * av[s]) ** 2).sum()) / sst))
        print(f'{g} fait · {time.time() - t0:.0f} s', flush=True)
    for nom_f, lignes in (('renforts', renforts), ('poids_empilement', poids), ('paires', paires), ('memoire', mem)):
        d = pd.DataFrame(lignes)
        d[d.select_dtypes('float').columns] = d.select_dtypes('float').round(3)
        d.to_csv(os.path.join(SORTIE, nom_f + '.csv'), index=False)
    r = pd.DataFrame(renforts)
    print(r[(r.puits == 'tous') | (r.groupe != 'B')].pivot_table(index=['groupe', 'renfort'], columns='jeu', values=['mae', 'ecart'], sort=False).round(1).to_string())


if __name__ == '__main__':
    main()
