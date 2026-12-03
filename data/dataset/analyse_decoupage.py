"""Analyse du découpage apprentissage / validation / test — puits ESP.

Question : un découpage glissant évite-t-il « l'effet des régimes » d'un découpage chronologique,
et à quel prix (ressemblance entre jours voisins) ?

    python data/dataset/analyse_decoupage.py            # environ 7 minutes ; écrit analyse_decoupage.json
    python data/dataset/analyse_decoupage.py --rapide   # moins d'une minute : garde la comparaison des fenêtres déjà calculée

Les modèles utilisés ici sont des SONDES, identiques pour tous les découpages : elles servent à comparer
des découpages, pas à livrer un modèle. Sonde souple : arbres boostés. Sonde rigide : régression linéaire.
Toutes deux prédisent la grandeur physique (colonne Pd − WHP pour B et C, WHP − FLP pour A) après retrait
d'une constante par puits et par installation, apprise sur l'apprentissage seul.
"""
import json, os, sys, time, warnings
import numpy as np, pandas as pd
from scipy.stats import spearmanr
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import RidgeCV
from sklearn.preprocessing import StandardScaler
from construire_dataset import MODELES, ENTREES, CIBLE_PHYSIQUE, SEUILS, nettoyer, table_finale, decouper

warnings.filterwarnings('ignore')
ICI = os.path.dirname(os.path.abspath(__file__))
PARTS = SEUILS['parts']


def traits(m):
    return ENTREES[m] + [v for v in MODELES[m]['variables'] if v not in ('FLP_psig', 'Pd_psia', 'Pi_psia')]


def sonde(m, tr, te, genre='souple', hp=None):
    """Apprend sur tr, prédit WHP sur te. Retourne les erreurs absolues (psi)."""
    y = CIBLE_PHYSIQUE[m]; cols = traits(m)
    if genre == 'brute': y, cols = 'WHP_psig', list(MODELES[m]['variables'])           # témoin : WHP telle quelle, entrées en niveaux
    Xtr, Xte = tr[cols].copy(), te[cols].copy()
    if genre == 'rigide':                                                             # pas de vide pour la régression
        med = tr.groupby('unite')[cols].median(); gm = tr[cols].median()
        for part, X in ((tr, Xtr), (te, Xte)):
            for u in part.unite.unique():
                k = (part.unite == u).to_numpy()
                if u in med.index: X.loc[k] = X.loc[k].fillna(med.loc[u])
                X.loc[k] = X.loc[k].fillna(gm)
        for c in cols:
            if 0 < tr[c].isna().mean() < 1:
                Xtr[c + '_absent'] = tr[c].isna().astype(float).to_numpy(); Xte[c + '_absent'] = te[c].isna().astype(float).to_numpy()
    for w in MODELES[m]['puits'][1:]:
        Xtr['est_' + w] = (tr.Well == w).astype(float).to_numpy(); Xte['est_' + w] = (te.Well == w).astype(float).to_numpy()
    h = dict(max_iter=300, learning_rate=0.05, max_depth=4, min_samples_leaf=20, l2_regularization=1.0); h.update(hp or {})
    if genre == 'brute':
        p = HistGradientBoostingRegressor(random_state=0, **h).fit(Xtr, tr[y]).predict(Xte)
        return pd.Series(np.abs(p - te.WHP_psig.to_numpy()), index=te.index)
    niveau = tr.groupby('unite')[y].median()
    yc = tr[y].to_numpy() - tr.unite.map(niveau).to_numpy(); rendu = te.unite.map(niveau).fillna(niveau.median()).to_numpy()
    if genre == 'souple':
        p = HistGradientBoostingRegressor(random_state=0, **h).fit(Xtr, yc).predict(Xte) + rendu
    else:
        sc = StandardScaler().fit(Xtr); p = RidgeCV(alphas=np.logspace(-3, 3, 13)).fit(sc.transform(Xtr), yc).predict(sc.transform(Xte)) + rendu
    whp = te.FLP_psig.to_numpy() + p if m == 'A' else te.Pd_psia.to_numpy() - p
    return pd.Series(np.abs(whp - te.WHP_psig.to_numpy()), index=te.index)


def erreurs(k, jeu, part, genre='souple', hp=None, garder_train=None):
    """Erreurs absolues sur la partie `part` ('val', 'test' ou 'eval' = les deux), les trois modèles réunis."""
    e = []
    for m in MODELES:
        km = k[k.modele == m]; j = jeu[km.index]
        tr = km[j == 'train'] if garder_train is None else km[(j == 'train') & garder_train[km.index]]
        te = km[j != 'train'] if part == 'eval' else km[j == part]
        e.append(sonde(m, tr, te, genre, hp))
    return pd.concat(e)


def macro(k, e):
    """Erreur moyenne de chaque puits, puis moyenne des cinq puits : chaque puits pèse autant."""
    return float(e.groupby(k.loc[e.index, 'Well']).mean().mean())


def chronologique(k):
    jeu = pd.Series('', index=k.index)
    for u, g in k.groupby('unite'):
        n = len(g); a = int(round(PARTS[0] * n)); b = int(round((PARTS[0] + PARTS[1]) * n))
        jeu.loc[g.index[:a]] = 'train'; jeu.loc[g.index[a:b]] = 'val'; jeu.loc[g.index[b:]] = 'test'
    return jeu


def aleatoire(k, graine=0):
    jeu = pd.Series('', index=k.index); rng = np.random.default_rng(graine)
    for u, g in k.groupby('unite'):
        p = rng.permutation(len(g)); n = len(g); a = int(round(PARTS[0] * n)); b = int(round((PARTS[0] + PARTS[1]) * n))
        jeu.loc[g.index[p[:a]]] = 'train'; jeu.loc[g.index[p[a:b]]] = 'val'; jeu.loc[g.index[p[b:]]] = 'test'
    return jeu


# famille de modèles candidats : la validation les classe-t-elle comme le test ?
CANDIDATS = [('arbres peu profonds', 'souple', dict(max_depth=2, max_iter=300)), ('arbres courts', 'souple', dict(max_depth=4, max_iter=100)),
             ('arbres (sonde souple)', 'souple', {}), ('arbres longs', 'souple', dict(max_depth=4, max_iter=1000)),
             ('arbres profonds', 'souple', dict(max_depth=8, max_iter=300)),
             ('arbres très souples', 'souple', dict(max_depth=8, max_iter=1000, min_samples_leaf=5, l2_regularization=0.0)),
             ('linéaire (sonde rigide)', 'rigide', None), ('arbres sur WHP brute', 'brute', None)]


def juger(k, jeu):
    v = np.array([macro(k, erreurs(k, jeu, 'val', g, hp)) for _, g, hp in CANDIDATS])
    t = np.array([macro(k, erreurs(k, jeu, 'test', g, hp)) for _, g, hp in CANDIDATS])
    choisi = int(np.argmin(v))
    return dict(souple_val=v[2], souple_test=t[2], rigide_val=v[6], rigide_test=t[6], accord=float(spearmanr(v, t)[0]),
                ecart_val_test=float(np.abs(v - t).mean()), regret=float(t[choisi] - t.min()), choisi=CANDIDATS[choisi][0])


def main():
    t0 = time.time()
    d, _ = nettoyer(); base = table_finale(d)
    base['unite'] = base.Well + '-' + base.installation.astype(str)
    k = decouper(base); k['unite'] = base.unite
    sortie = {}
    r1 = lambda x: None if x is None or not np.isfinite(x) else round(float(x), 2)

    # 1. ressemblance entre jours voisins : erreur de « la grandeur physique d'il y a n jours »
    k['y'] = np.where(k.modele == 'A', k.cible_duse, k.cible_colonne)
    pers = {}
    for n in (1, 3, 7, 15, 30, 60, 120):
        v = []
        for w, g in k.groupby('Well'):
            s = g.set_index('Date').y; v.append(np.nanmean(np.abs(s.to_numpy() - s.reindex(s.index - pd.Timedelta(days=n)).to_numpy())))
        pers[n] = r1(np.mean(v))
    sortie['persistance'] = pers

    # 2. comparaison des découpages
    chemin = os.path.join(ICI, 'analyse_decoupage.json')
    rapide = '--rapide' in sys.argv and os.path.exists(chemin)
    lignes = []
    if rapide: sortie['comparaison'] = json.load(open(chemin))['comparaison']
    for nom, jeu in (() if rapide else (('aléatoire', aleatoire(k)), ('chronologique', chronologique(k)))):
        lignes.append(dict(decoupage=nom, fenetre=None, **juger(k, jeu))); print(nom, f'{time.time() - t0:.0f} s', flush=True)
    for L in (() if rapide else (60, 100, 150, 200, 300, 400)):
        essais = []
        for q in range(4):                                   # quatre positions de fenêtres, pour ne pas dépendre d'un calage particulier
            jeu = decouper(base, dict(SEUILS, fenetre_decoupe=L), decalage=q * L // 4).jeu
            essais.append(juger(k, jeu))
        moy = {c: float(np.mean([e[c] for e in essais])) for c in essais[0] if c != 'choisi'}
        moy['dispersion_test'] = float(np.std([e['souple_test'] for e in essais]))
        lignes.append(dict(decoupage=f'glissant {L} j', fenetre=L, **moy)); print('glissant', L, f'{time.time() - t0:.0f} s', flush=True)
    if not rapide: sortie['comparaison'] = [{c: (r1(v) if isinstance(v, float) else v) for c, v in l.items()} for l in lignes]

    # 3. le découpage livré : erreurs par puits, et effet d'un tampon entre apprentissage et évaluation
    livre = {}
    for genre in ('souple', 'rigide'):
        for part in ('val', 'test'):
            e = erreurs(k, k.jeu, part, genre)
            livre[f'{genre}_{part}'] = dict(macro=r1(macro(k, e)), **{w: r1(v) for w, v in e.groupby(k.loc[e.index, 'Well']).mean().items()})
    ch = chronologique(k)
    for genre in ('souple', 'rigide'):
        for part in ('val', 'test'):
            e = erreurs(k, ch, part, genre)
            livre[f'chrono_{genre}_{part}'] = dict(macro=r1(macro(k, e)), **{w: r1(v) for w, v in e.groupby(k.loc[e.index, 'Well']).mean().items()})
    sortie['livre'] = livre
    # repères sans modèle sur le découpage livré : une constante par puits, puis la copie du jour d'apprentissage le plus proche
    rep = {'constante': {}, 'voisin': {}}
    for part in ('val', 'test'):
        e_c, e_v = [], []
        for u, g in k.groupby('unite'):
            tr = g[g.jeu == 'train']; te = g[g.jeu == part]
            e_c.append((te.y - tr.y.median()).abs())
            jt = tr.Date.values.astype('datetime64[D]').astype(int); je = te.Date.values.astype('datetime64[D]').astype(int)
            i = np.searchsorted(jt, je); a = np.clip(i - 1, 0, len(jt) - 1); b = np.clip(i, 0, len(jt) - 1)
            proche = np.where(np.abs(je - jt[a]) <= np.abs(jt[b] - je), a, b)
            e_v.append(pd.Series(np.abs(te.y.to_numpy() - tr.y.to_numpy()[proche]), index=te.index))
        for nom, e in (('constante', pd.concat(e_c)), ('voisin', pd.concat(e_v))):
            rep[nom][part] = dict(macro=r1(macro(k, e)), **{w: r1(v) for w, v in e.groupby(k.loc[e.index, 'Well']).mean().items()})
    sortie['reperes'] = rep
    tampon = {}
    for g_ in (0, 3, 7, 15):
        garde = (k.jeu != 'train') | (k.jours_frontiere > g_)
        tampon[g_] = dict(souple=r1(macro(k, erreurs(k, k.jeu, 'eval', 'souple', garder_train=garde))), rigide=r1(macro(k, erreurs(k, k.jeu, 'eval', 'rigide', garder_train=garde))),
                          retirees=int(((k.jeu == 'train') & (k.jours_frontiere <= g_)).sum()))
    sortie['tampon'] = tampon
    e = erreurs(k, k.jeu, 'eval', 'souple'); dist = pd.cut(k.loc[e.index, 'jours_frontiere'], [0, 5, 10, 20, 30, 200])
    sortie['erreur_selon_distance'] = {str(i): dict(erreur=r1(v), journees=int(n)) for i, v, n in zip(e.groupby(dist).mean().index, e.groupby(dist).mean(), e.groupby(dist).size())}

    # 4. effet des régimes : part des journées de validation / test hors de la plage vue à l'apprentissage
    def hors_plage(jeu):
        r = {}
        for part in ('val', 'test'):
            v = []
            for m in MODELES:
                for u, g in k[k.modele == m].groupby('unite'):
                    tr = g[jeu[g.index] == 'train']; te = g[jeu[g.index] == part]; cols = traits(m)
                    lo, hi = tr[cols].min(), tr[cols].max()
                    v.append(((te[cols] < lo) | (te[cols] > hi)).any(axis=1).to_numpy())
            r[part] = r1(100 * np.concatenate(v).mean())
        return r
    sortie['hors_plage'] = dict(glissant=hors_plage(k.jeu), chronologique=hors_plage(ch))

    # 5. marche avant : apprendre sur tout ce qui précède une fenêtre, prédire cette fenêtre entière (régime à venir)
    def marche_avant(genre):
        e = []
        for m in MODELES:
            km = k[k.modele == m]
            for w, g in km.groupby('Well'):
                for f in sorted(g.fenetre.unique())[1:]:
                    te = g[g.fenetre == f]
                    e.append(sonde(m, km[km.Date < te.Date.min()], te, genre))
        return pd.concat(e)
    debut = k.groupby(['Well', 'fenetre']).Date.transform('min'); rang = (k.Date - debut).dt.days
    ma = {}
    for genre in ('souple', 'rigide'):
        e = marche_avant(genre); h = pd.cut(rang[e.index], [-1, 30, 100, 400], labels=['1 à 30 j', '31 à 100 j', 'au-delà'])
        ma[genre] = dict(macro=r1(macro(k, e)), fenetres=int(k.loc[e.index].groupby(['Well', 'fenetre']).ngroups), journees=int(len(e)),
                         **{w: r1(v) for w, v in e.groupby(k.loc[e.index, 'Well']).mean().items()},
                         horizon={str(i): r1(macro(k, e[h == i])) for i in h.cat.categories})
    sortie['marche_avant'] = ma
    json.dump(sortie, open(chemin, 'w'), ensure_ascii=False, indent=1)
    print(f'analyse_decoupage.json écrit · {time.time() - t0:.0f} s')


if __name__ == '__main__':
    main()
