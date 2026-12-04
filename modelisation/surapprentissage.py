"""Le modèle surapprend-il ? Un R² élevé ne répond pas à la question : cinq épreuves qui y répondent.

    python modelisation/surapprentissage.py      # cinq à dix minutes sur 2 cœurs

Sept modèles par regroupement (du plus rigide au plus souple), avec les réglages retenus par entrainer.py.
Toutes les mesures portent sur les MÊMES journées de test, sauf « apprentissage » et « marche avant ».

    apprentissage   erreur sur les journées apprises : le plancher, ce que le modèle sait par cœur
    hasard          les journées de test sont prédites par un modèle qui a appris des journées tirées au hasard, donc
                    leurs voisines immédiates : l'évaluation naïve, celle qui flatte le plus
    test            le découpage glissant retenu : blocs entiers de journées jamais vues
    embargo k       on retire de l'apprentissage toutes les journées à moins de k jours d'une journée de test
    témoin k        on retire autant de journées, mais au hasard : sépare « moins de données » de « données plus loin »
    permutation     la cible est brouillée à l'intérieur de chaque installation avant d'apprendre (10 tirages) : ce que
                    le modèle obtient quand il n'y a plus rien à apprendre. Si le R² reste haut, il ne mesure pas le modèle.
    marche avant    le modèle apprend le passé et prédit les 200 jours suivants (repris de metriques.csv)

r2      : R² sur la WHP, toutes journées réunies.     r2_net : part de ce que la constante par installation laisse inexpliqué.

Courbes de complexité : erreur d'apprentissage, de validation, de test et de marche avant quand on rend le modèle de plus
en plus souple (k voisins : de moins en moins de voisins ; arbre : de plus en plus profond ; boosting : de plus en plus d'arbres).

Sorties, dans modelisation/resultats/ : surapprentissage.csv, complexite.csv
"""
import json, os, time, warnings
import numpy as np, pandas as pd
from joblib import Parallel, delayed
from sklearn.model_selection import KFold
from commun import GROUPES, SORTIE, Preparation, charger, macro, plis_marche_avant, vers_whp
from zoo import fabriquer, nom

warnings.filterwarnings('ignore')
MODELES = ['huber', 'splines', 'knn', 'arbre', 'extra', 'gbm', 'mlp']
EMBARGOS = [3, 7, 15, 30, 60]
PERMUTATIONS = 10
COMPLEXITE = {'knn': ('n_neighbors', [160, 80, 40, 20, 10, 5, 3, 2, 1], dict(weights='uniform')),
              'arbre': ('max_depth', [1, 2, 3, 4, 6, 8, 12, 16, 24], dict(min_samples_leaf=1)),
              'hgb': ('max_iter', [5, 10, 20, 50, 100, 300, 1000], {})}


def tuples(r):
    return {k: tuple(v) if isinstance(v, list) else v for k, v in r.items()}


def mesurer(d, p, niveau):
    """p : WHP prédite ; niveau : WHP prédite par la seule constante par installation."""
    y = d.WHP_psig.to_numpy(); sse = float(((p - y) ** 2).sum())
    return dict(n=len(d), mae=macro(np.abs(p - y), d.Well), r2=1 - sse / float(((y - y.mean()) ** 2).sum()), r2_net=1 - sse / float(((niveau - y) ** 2).sum()))


def ajuster(g, ident, r, tr, brouille=None):
    c = GROUPES[g]; prep = Preparation(c['entrees'], c['cible']).fit(tr); X, y = prep.X(tr), prep.y(tr)
    if brouille is not None:                          # la cible change de journée à l'intérieur de chaque installation
        y = y.copy()
        for u, i in tr.groupby('unite').indices.items():
            y[i] = brouille.permutation(y[i])
    m = fabriquer(ident, X.columns, r).fit(X, y)
    return lambda d: (vers_whp(g, d, m.predict(prep.X(d)) + prep.niveau_de(d)), vers_whp(g, d, prep.niveau_de(d)))


def echelle(g, ident, r, kg):
    rng = np.random.default_rng(0); tr, va, te = (kg[kg.jeu == j] for j in ('train', 'val', 'test')); L = []
    ajoute = lambda epreuve, d, f, **k: L.append(dict(groupe=g, modele=ident, nom=nom(ident), epreuve=epreuve, embargo=k.pop('embargo', 0), **k, **mesurer(d, *f(d))))
    f = ajuster(g, ident, r, tr)
    ajoute('apprentissage', tr, f, n_appris=len(tr)); ajoute('validation', va, f, n_appris=len(tr)); ajoute('test', te, f, n_appris=len(tr))
    # tirage au hasard : chaque journée de test est prédite par un modèle qui a appris 4 journées sur 5, voisines comprises
    tout = pd.concat([tr, va, te]); p = pd.Series(np.nan, index=tout.index); nv = p.copy()
    for a, b in KFold(5, shuffle=True, random_state=0).split(tout):
        fa = ajuster(g, ident, r, tout.iloc[a]); d = tout.iloc[b]; p.loc[d.index], nv.loc[d.index] = fa(d)
    L.append(dict(groupe=g, modele=ident, nom=nom(ident), epreuve='hasard', embargo=0, n_appris=int(len(tout) * .8), **mesurer(te, p[te.index].to_numpy(), nv[te.index].to_numpy())))
    # embargo : distance de chaque journée d'apprentissage à la journée de test la plus proche du même puits
    dist = pd.Series(np.inf, index=tr.index)
    for w, tw in tr.groupby('Well'):
        t = np.sort(te[te.Well == w].Date.to_numpy()); x = tw.Date.to_numpy(); i = np.clip(np.searchsorted(t, x), 1, len(t) - 1)
        dist.loc[tw.index] = np.minimum(np.abs(x - t[i - 1]), np.abs(x - t[i])) / np.timedelta64(1, 'D')
    for k in EMBARGOS:
        garde = tr[dist > k]
        ajoute('embargo', te, ajuster(g, ident, r, garde), embargo=k, n_appris=len(garde))
        ajoute('temoin', te, ajuster(g, ident, r, tr.loc[rng.choice(tr.index, len(garde), replace=False)]), embargo=k, n_appris=len(garde))
    perms = [mesurer(te, *ajuster(g, ident, r, tr, brouille=rng)(te)) for _ in range(PERMUTATIONS)]
    L.append(dict(groupe=g, modele=ident, nom=nom(ident), epreuve='permutation', embargo=0, n_appris=len(tr), n=len(te),
                  **{c: float(np.mean([x[c] for x in perms])) for c in ('mae', 'r2', 'r2_net')}, mae_min=min(x['mae'] for x in perms)))
    return L


def complexite(g, ident, r, kg):
    param, valeurs, fixe = COMPLEXITE[ident]; tr, va, te = (kg[kg.jeu == j] for j in ('train', 'val', 'test')); plis = plis_marche_avant(kg); L = []
    for i, v in enumerate(valeurs):
        rv = {**r, **fixe, param: v}; f = ajuster(g, ident, rv, tr)
        e = {j: mesurer(d, *f(d))['mae'] for j, d in (('apprentissage', tr), ('validation', va), ('test', te))}
        av = pd.concat([pd.DataFrame(dict(Well=kg.loc[ite].Well, e=np.abs(ajuster(g, ident, {**rv, param: min(v, len(itr))} if ident == 'knn' else rv, kg.loc[itr])(kg.loc[ite])[0] - kg.loc[ite].WHP_psig.to_numpy()))) for w, fe, itr, ite in plis])
        e['marche avant'] = macro(av.e.to_numpy(), av.Well)
        L += [dict(groupe=g, modele=ident, nom=nom(ident), parametre=param, rang=i, valeur=v, jeu=j, mae=x) for j, x in e.items()]
    return L


def main():
    t0 = time.time(); k = charger()
    R = {(r.groupe, r.modele): tuples(json.loads(r.reglages)) for r in pd.read_csv(os.path.join(SORTIE, 'reglages.csv')).itertuples()}
    taches = [delayed(echelle)(g, m, R[(g, m)], k[k.groupe == g]) for g in GROUPES for m in MODELES]
    taches += [delayed(complexite)(g, m, R[(g, m)], k[k.groupe == g]) for g in GROUPES for m in COMPLEXITE]
    res = Parallel(n_jobs=2)(taches); n = len(GROUPES) * len(MODELES)
    ech = pd.DataFrame([l for ls in res[:n] for l in ls]); cx = pd.DataFrame([l for ls in res[n:] for l in ls])
    # la marche avant, déjà mesurée par entrainer.py
    M = pd.read_csv(os.path.join(SORTIE, 'metriques.csv')); M = M[(M.jeu == 'avant') & (M.puits == 'tous')].set_index(['groupe', 'modele'])
    av = [dict(groupe=g, modele=m, nom=nom(m), epreuve='marche avant', embargo=0, n=int(M.loc[(g, m), 'n']), mae=M.loc[(g, m), 'mae'], r2=M.loc[(g, m), 'r2'],
               r2_net=1 - (1 - M.loc[(g, m), 'r2']) / (1 - M.loc[(g, 'constante'), 'r2'])) for g in GROUPES for m in MODELES]
    ech = pd.concat([ech, pd.DataFrame(av)], ignore_index=True)
    for f, d in (('surapprentissage', ech), ('complexite', cx)):
        d[d.select_dtypes('float').columns] = d.select_dtypes('float').round(3)
        d.to_csv(os.path.join(SORTIE, f + '.csv'), index=False)
    print(f'terminé · {time.time() - t0:.0f} s')
    e = ech[(ech.epreuve != 'temoin') & ~((ech.epreuve == 'embargo') & (ech.embargo != 30))]
    for c in ('mae', 'r2', 'r2_net'):
        print(c); print(e.pivot_table(index=['groupe', 'modele'], columns='epreuve', values=c, sort=False).round(3 if c != 'mae' else 1).to_string())
    print(ech[ech.epreuve.isin(['embargo', 'temoin'])].pivot_table(index=['groupe', 'modele', 'epreuve'], columns='embargo', values='mae', sort=False).round(1).to_string())


if __name__ == '__main__':
    main()
