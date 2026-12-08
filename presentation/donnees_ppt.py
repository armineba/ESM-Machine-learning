"""Rassemble dans donnees_ppt.json tous les chiffres et séries du PowerPoint, depuis les fichiers du dépôt."""
import json, sys, os
import numpy as np, pandas as pd
from scipy import stats
ICI = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(ICI, '..', ''); S = R + 'modelisation/resultats/'
sys.path.insert(0, R + 'modelisation')
REF = dict(A=198.5, B=271.5, C=392.4, Q=301.8, W01=198.5)
ar = lambda v: float(np.round(float(v), 1))
D = {}
# ---------------------------------------------------------------- données brutes
raw = pd.read_csv(R + 'DB_ESP_wells.csv', parse_dates=['Date'])
bil = pd.read_csv(R + 'data/dataset/bilan_filtres.csv').set_index('regle')
D['brut'] = dict(lignes=len(raw), colonnes=raw.shape[1], debut=str(raw.Date.min().date()), fin=str(raw.Date.max().date()),
                 puits={w: dict(lignes=int(n), debut=str(raw[raw.Well == w].Date.min().date()), fin=str(raw[raw.Well == w].Date.max().date()), gardees=int(bil.loc['gardée', w]),
                                whp_mediane=ar(raw[(raw.Well == w)].WHP_psig.median())) for w, n in raw.Well.value_counts().sort_index().items()})
m = raw.dropna(subset=['WHP_psig']).copy(); m['mois'] = m.Date.dt.to_period('M')
serie = m.groupby(['Well', 'mois']).agg(whp=('WHP_psig', 'median'), n=('WHP_psig', 'size')).reset_index(); serie = serie[serie.n >= 5]
D['serie_whp'] = {w: [[round(p.year + (p.month - .5) / 12, 3), ar(v)] for p, v in zip(g.mois, g.whp)] for w, g in serie.groupby('Well')}
regles = [('No WHP measurement', ['E1']), ('Pump stopped, partial run, day next to a shutdown', ['E2', 'E6', 'E7']), ('W03 after its new installation (Aug 1993)', ['E4']),
          ('Pump discharge pressure out of its norm', ['E8']), ('Pd gauge down (models B and C)', ['E11']), ('Other (target on the floor, WHP below FLP, missing pressure)', ['E3', 'E5', 'E9', 'E10'])]
tot = {r.split(' ')[0]: int(bil.loc[r, 'total']) for r in bil.index if r != 'gardée'}
D['filtres'] = [[nom, sum(tot[c] for c in codes)] for nom, codes in regles]; D['gardees'] = int(bil.loc['gardée', 'total']); assert sum(v for _, v in D['filtres']) == len(raw) - D['gardees']
# ---------------------------------------------------------------- modèles
EN = dict(lineaire='Linear regression', ridge='Ridge', elastic='Elastic Net', huber='Huber (robust)', poly2='Polynomial, degree 2', splines='Additive splines', knn='k-nearest neighbours',
          svr='SVR, RBF kernel', gp='Gaussian process', arbre='Decision tree', foret='Random forest', extra='Extra-Trees', gbm='Gradient boosting', hgb='Hist. gradient boosting',
          mlp='Neural network (MLP)', constante='No model (constant per well)', voisin='Nearest known day')
mc = pd.read_csv(S + 'mesures_completes.csv'); me = pd.read_csv(S + 'metriques.csv'); ms = pd.read_csv(S + 'marche_stricte.csv')
assert set(mc.modele) <= set(EN), set(mc.modele) - set(EN)
fam = me[['modele', 'famille']].drop_duplicates().set_index('modele').famille.to_dict()
de = lambda g, mo, j, w: mc[(mc.groupe == g) & (mc.modele == mo) & (mc.jeu == j) & (mc.puits == w)].iloc[0]
D['modeles'] = {}
for g in 'ABC':
    L = []
    for mo in mc[mc.groupe == g].modele.unique():
        if mo == 'voisin': continue
        e = lambda j: de(g, mo, j, 'tous_egal'); t = lambda j: de(g, mo, j, 'tous')
        L.append(dict(cle=mo, nom=EN[mo], famille=fam.get(mo, ''), mae_train=ar(e('train').mae), mae_test=ar(e('test').mae), mae_strict=ar(e('stricte').mae), rmse_strict=ar(e('stricte').rmse), rmse_strict_tous=ar(t('stricte').rmse),
                      r2_strict=round(float(t('stricte').r2), 3), ecart_rmse=[None if pd.isna(t('stricte').ecart_rmse_huber) else ar(x) for x in (t('stricte').ecart_rmse_huber, t('stricte').ecart_bas, t('stricte').ecart_haut)]))
    D['modeles'][g] = L
    s = ms[(ms.groupe == g) & (ms.modele == 'huber')].iloc[0]; assert abs(ar(s.mae_stricte) - [x for x in L if x['cle'] == 'huber'][0]['mae_strict']) < 1e-9
ic = pd.read_csv(S + 'marche_stricte_intervalles.csv'); ic = ic[ic.modele == 'huber'].set_index('groupe')
D['huber'] = []
for nom, g, w in [('W01', 'A', 'tous'), ('W02', 'B', 'W02'), ('W03', 'B', 'W03'), ('W05', 'B', 'W05'), ('B overall, pooled days', 'B', 'tous'), ('B overall, equal weight per well', 'B', 'tous_egal'), ('W04', 'C', 'tous')]:
    s = de(g, 'huber', 'stricte', w); f3 = lambda v: None if pd.isna(v) else round(float(v), 3)
    D['huber'].append(dict(nom=nom, g=g, n=int(s.n), mae=ar(s.mae), rmse=ar(s.rmse), r2=f3(s.r2), r2a=f3(s.r2_ajuste), p=None if pd.isna(s.p) else int(s.p)))
D['ic'] = {g: [ar(ic.mae[g]), ar(ic.bas[g]), ar(ic.haut[g])] for g in 'ABC'}
D['w02_test'] = dict(r2=round(float(de('B', 'huber', 'test', 'W02').r2), 3), r2a=round(float(de('B', 'huber', 'test', 'W02').r2_ajuste), 3), n=int(de('B', 'huber', 'test', 'W02').n))
D['n'] = {g: {j: int(me[(me.groupe == g) & (me.modele == 'huber') & (me.jeu == j) & (me.puits == 'tous')].n.iloc[0]) for j in ('train', 'val', 'test')} for g in 'ABC'}
D['predites'] = {g: int(ms[ms.groupe == g].journees.iloc[0]) for g in 'ABC'}
# ---------------------------------------------------------------- réglages : grille de Huber sur B
es = pd.read_csv(S + 'essais.csv'); D['essais'] = int((es.groupe == 'B').sum())
D['grille'] = [dict(reglages=r.reglages, mae=round(float(r.mae_val), 2), retenu=r.retenu == 'oui') for r in es[(es.groupe == 'B') & (es.modele == 'huber')].itertuples()]
D['retenus'] = {g: es[(es.groupe == g) & (es.modele == 'huber') & (es.retenu == 'oui')].reglages.iloc[0] for g in 'ABC'}
# ---------------------------------------------------------------- surapprentissage (B)
su = pd.read_csv(S + 'surapprentissage.csv'); su = su[su.groupe == 'B']
ep = [('Train', 'apprentissage', 0), ('Random split', 'hasard', 0), ('Test (rolling blocks)', 'test', 0), ('60-day embargo', 'embargo', 60), ('Walk-forward', 'marche avant', 0), ('Shuffled target', 'permutation', 0)]
D['surapprentissage'] = dict(epreuves=[e[0] for e in ep], modeles={EN[mo]: [ar(su[(su.modele == mo) & (su.epreuve == e) & (su.embargo == b)].mae.iloc[0]) for _, e, b in ep] for mo in ('huber', 'knn', 'extra', 'mlp')})
suC = pd.read_csv(S + 'surapprentissage.csv'); D['hasard_knn'] = {g: [ar(suC[(suC.groupe == g) & (suC.modele == 'knn') & (suC.epreuve == e) & (suC.embargo == 0)].mae.iloc[0]) for e in ('hasard', 'test')] for g in 'BC'}
# ---------------------------------------------------------------- regroupements (Huber)
rg = pd.read_csv(S + 'regroupements.csv'); q = rg[(rg.perimetre == 'W02 à W05') & (rg.sonde == 'huber')]
P = [('Retained: B together, W04 apart', 'W02+W03+W05 | W04'), ('One model per well', 'W02 | W03 | W04 | W05'), ('One single model', 'W02+W03+W04+W05')]
D['regroupements'] = {j: [dict(nom=nom, **{w: ar(q[(q.partition == p) & (q.jeu == j) & (q.puits == w)].rmse.iloc[0]) for w in ('W02', 'W03', 'W04', 'W05', 'tous')},
                               ecart=[ar(x) for x in q[(q.partition == p) & (q.jeu == j) & (q.puits == 'tous')][['ecart_rmse', 'ecart_bas', 'ecart_haut']].iloc[0]]) for nom, p in P] for j in ('avant', 'test')}
D['rang_retenu'] = {s: {j: list(rg[(rg.perimetre == 'W02 à W05') & (rg.puits == 'tous') & (rg.sonde == s) & (rg.jeu == j)].sort_values('rmse').partition).index('W02+W03+W05 | W04') + 1 for j in ('avant', 'test')} for s in ('huber', 'rigide', 'souple')}
w1 = rg[(rg.perimetre == 'W01') & (rg.sonde == 'huber')]; D['w01'] = {j: [ar(w1[(w1.jeu == j) & (w1.retenu == r)].rmse.iloc[0]) for r in (True, False)] for j in ('test', 'avant')}
# ---------------------------------------------------------------- résidus de Huber, marche avant stricte
D['residus'] = {}
for g in 'ABC':
    Sg = pd.read_csv(S + f'marche_stricte_predictions_{g}.csv', parse_dates=['Date']).sort_values(['Well', 'Date']); e = (Sg.huber - Sg.WHP_psig).to_numpy(); z = (e - e.mean()) / e.std()
    rho1 = float(np.mean([pd.Series((x.huber - x.WHP_psig).to_numpy()).autocorr(1) for _, x in Sg.groupby('Well') if len(x) > 30]))
    D['residus'][g] = dict(n=len(e), biais=ar(e.mean()), ecart_type=ar(e.std()), asymetrie=round(float(stats.skew(e)), 2), kurtosis=round(float(stats.kurtosis(e, fisher=False)), 1), rho1=round(rho1, 2),
                           rho_abs=round(float(stats.spearmanr(np.abs(e), Sg.huber).correlation), 2), part_2s=round(float((np.abs(z) > 2).mean() * 100), 1), rmse_sur_mae=round(float(np.sqrt((e ** 2).mean()) / np.abs(e).mean()), 2))
    if g == 'B':
        rng = np.random.default_rng(0); i = rng.choice(len(e), 350, replace=False); D['nuage'] = [[ar(Sg.huber.to_numpy()[k]), ar(e[k])] for k in i]
        bornes = np.quantile(Sg.huber, np.linspace(0, 1, 11)); cl = np.clip(np.digitize(Sg.huber, bornes[1:-1]), 0, 9)
        D['moyenne_par_classe'] = [[ar(Sg.huber.to_numpy()[cl == c].mean()), ar(e[cl == c].mean())] for c in range(10)]
        zs = np.sort(z); k = np.unique(np.concatenate([np.arange(0, 12), np.linspace(12, len(zs) - 13, 150).astype(int), np.arange(len(zs) - 12, len(zs))]))
        D['qq'] = [[round(float(stats.norm.ppf((j + .5) / len(zs))), 3), round(float(zs[j]), 3)] for j in k]
te = pd.read_csv(S + 'tests.csv'); D['tests_rejetes'] = {th: [int((x.lecture == 'rejetée').sum()), len(x)] for th, x in te[(te.modele == 'huber') & (te.puits == 'tous') & (te.jeu == 'avant')].groupby('theme')}
# ---------------------------------------------------------------- panne de jauge et dérive
ba = pd.read_csv(S + 'bascule_pannes.csv')
D['panne'] = {g: dict(jours=[int(j) for j in ba[ba.groupe == g].jours], **{c: [ar(v) for v in ba[ba.groupe == g][c]] for c in ('figee', 'physique', 'modele', 'recale')}) for g in 'ABC'}
bd = pd.read_csv(S + 'bascule_detection.csv'); D['detection'] = bd[(bd.groupe == 'B') & (bd.seuil == 15)].to_dict('records')
mb = pd.read_csv(S + 'marche_brute.csv'); D['marche_brute_colonnes'] = mb.columns.tolist(); D['marche_brute'] = mb.head(14).to_dict('records')
json.dump(D, open(os.path.join(ICI, 'donnees_ppt.json'), 'w'), ensure_ascii=False, indent=1, default=str)
print(json.dumps({k: D[k] for k in ('brut', 'filtres', 'huber', 'ic', 'residus', 'tests_rejetes', 'regroupements', 'rang_retenu', 'w01', 'grille', 'retenus', 'surapprentissage', 'hasard_knn', 'detection', 'n', 'predites', 'w02_test')}, ensure_ascii=False, default=str)[:6500])
for g in 'ABC': print(g, [(x['nom'][:14], x['mae_test'], x['mae_strict'], x['rmse_strict']) for x in sorted(D['modeles'][g], key=lambda x: x['mae_strict'])][:17])
print({g: {k: [v[i] for i in (4, 8, 10)] for k, v in D['panne'][g].items()} for g in 'ABC'})
