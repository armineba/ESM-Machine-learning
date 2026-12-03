"""Diagnostic des résidus de chaque modèle : loi des erreurs, homoscédasticité, indépendance, biais, intervalles.

    python modelisation/diagnostics.py       # une à deux minutes ; lit resultats/predictions_<g>.csv

Résidu = WHP prédite − WHP mesurée, en psi. Chaque diagnostic est calculé par regroupement, modèle,
jeu (test du découpage glissant, ou marche avant) et puits (chacun, puis tous ensemble).

Sorties, dans modelisation/resultats/ :
    residus.csv       une ligne par cas : moments, parts à 1, 2, 3 écarts-types, loi la mieux ajustée, autocorrélation
    tests.csv         une ligne par cas et par test statistique : statistique, p-valeur, lecture
    intervalles_mae.csv   intervalle à 95 % de l'erreur absolue moyenne (rééchantillonnage par fenêtres) et écart au meilleur modèle
    couverture.csv    intervalles de prédiction calés sur la validation : largeur et part des journées couvertes
"""
import os, warnings
import numpy as np, pandas as pd
from scipy import stats
from commun import GROUPES, SORTIE, Preparation, charger

warnings.filterwarnings('ignore')
INFOS = ['Well', 'Date', 'jeu', 'installation', 'fenetre', 'jours_frontiere', 'WHP_psig']
RNG = np.random.default_rng(0)


def lecture(p):
    return 'non rejetée' if p >= 0.05 else 'douteuse' if p >= 0.01 else 'rejetée'


def autocorrelations(d, e, retards=range(1, 31)):
    """Corrélation entre le résidu d'un jour et celui de k jours plus tard, même puits (les jours absents sont sautés)."""
    s = pd.DataFrame({'Well': d.Well.to_numpy(), 'j': d.Date.values.astype('datetime64[D]').astype(int), 'e': e})
    r, n1 = {}, 0
    for k in retards:
        b = s.assign(j=s.j - k).merge(s, on=['Well', 'j'], suffixes=('_apres', ''))
        r[k] = float(np.corrcoef(b.e, b.e_apres)[0, 1]) if len(b) >= 20 and b.e.std() > 0 and b.e_apres.std() > 0 else np.nan
        if k == 1:
            n1 = len(b)
    return r, n1


def breusch_pagan(e, X):
    """Version de Koenker : n·R² de la régression de e² sur les entrées. Sous l'hypothèse d'une dispersion constante, suit un khi-deux."""
    X = np.asarray(X, float); X = X[:, X.std(axis=0) > 0]
    A = np.column_stack([np.ones(len(X)), (X - X.mean(axis=0)) / X.std(axis=0)]); y = e ** 2
    beta, *_ = np.linalg.lstsq(A, y, rcond=None); r2 = 1 - ((y - A @ beta) ** 2).sum() / ((y - y.mean()) ** 2).sum()
    lm = len(y) * r2; ddl = int(np.linalg.matrix_rank(A)) - 1
    return float(lm), float(stats.chi2.sf(lm, ddl)), ddl


def un_cas(d, e, pred, X):
    """d : journées ; e : résidus ; pred : WHP prédite ; X : entrées du modèle sur ces journées."""
    n = len(e); res, tests = {}, []
    sd = e.std(ddof=1); z = (e - e.mean()) / sd
    res.update(n=n, biais=e.mean(), ecart_type=sd, mediane=np.median(e), mae=np.abs(e).mean(), asymetrie=stats.skew(e), aplatissement=stats.kurtosis(e),
               part_1s=100 * (np.abs(z) <= 1).mean(), part_2s=100 * (np.abs(z) <= 2).mean(), part_3s=100 * (np.abs(z) <= 3).mean(),
               q05=np.quantile(e, .05), q95=np.quantile(e, .95))
    # --- loi des erreurs : normale, Laplace ou Student ?
    aic = {'normale': 4 - 2 * stats.norm.logpdf(e, *stats.norm.fit(e)).sum(), 'Laplace': 4 - 2 * stats.laplace.logpdf(e, *stats.laplace.fit(e)).sum()}
    pt = stats.t.fit(e); aic['Student'] = 6 - 2 * stats.t.logpdf(e, *pt).sum()
    res.update(loi=min(aic, key=aic.get), ddl_student=min(pt[0], 999.0), aic_normale_moins_meilleure=aic['normale'] - min(aic.values()))
    w, p = stats.shapiro(e[:5000]); tests.append(('normalite', 'shapiro', 'Shapiro-Wilk', w, p))
    if n >= 20:
        s, p = stats.normaltest(e); tests.append(('normalite', 'dagostino', "D'Agostino-Pearson", s, p))
    s, p = stats.jarque_bera(e); tests.append(('normalite', 'jarque_bera', 'Jarque-Bera', s, p))
    a = stats.anderson(e, 'norm'); crit = float(a.critical_values[2])                     # seuil à 5 %
    tests.append(('normalite', 'anderson', 'Anderson-Darling', a.statistic, 0.2 if a.statistic < crit else 0.03 if a.statistic < float(a.critical_values[4]) else 0.001))
    # --- homoscédasticité : la dispersion dépend-elle des entrées, du niveau prédit, du puits, du temps ?
    lm, p, ddl = breusch_pagan(e, X); tests.append(('homoscedasticite', 'breusch_pagan', 'Breusch-Pagan (entrées)', lm, p))
    rho, p = stats.spearmanr(np.abs(e), pred); tests.append(('homoscedasticite', 'spearman', 'Spearman |résidu| ~ WHP prédite', rho, p))
    o = np.argsort(pred); t = n // 3; bas, haut = e[o[:t]], e[o[-t:]]; f = haut.var(ddof=1) / bas.var(ddof=1)
    p = 2 * min(stats.f.cdf(f, t - 1, t - 1), stats.f.sf(f, t - 1, t - 1)); tests.append(('homoscedasticite', 'goldfeld_quandt', 'Goldfeld-Quandt (tiers haut / tiers bas)', f, p))
    res.update(rapport_variance=f, rho_abs_pred=rho)
    ordre = np.argsort(d.Date.to_numpy(), kind='stable'); m = n // 2
    s, p = stats.levene(e[ordre[:m]], e[ordre[m:]]); tests.append(('homoscedasticite', 'levene_temps', 'Levene (première moitié / seconde moitié)', s, p))
    if d.Well.nunique() > 1:
        s, p = stats.levene(*[e[(d.Well == w).to_numpy()] for w in sorted(d.Well.unique())]); tests.append(('homoscedasticite', 'levene_puits', 'Levene (entre puits)', s, p))
    # --- indépendance : un résidu ressemble-t-il à celui de la veille ?
    ac, n1 = autocorrelations(d, e); rho1 = ac.get(1, np.nan)
    if np.isfinite(rho1) and n1 > 30:
        k10 = [k for k in range(1, 11) if np.isfinite(ac[k])]
        q = n1 * (n1 + 2) * sum(ac[k] ** 2 / (n1 - k) for k in k10); tests.append(('independance', 'ljung_box', 'Ljung-Box (10 retards)', q, stats.chi2.sf(q, len(k10))))
        tests.append(('independance', 'durbin_watson', 'Durbin-Watson', 2 * (1 - rho1), stats.chi2.sf(n1 * rho1 ** 2, 1)))
        n_eff = float(np.clip(n * (1 - rho1) / (1 + rho1), 2, n))
    else:
        n_eff = float(n)
    res.update(rho1=rho1, rho7=ac.get(7, np.nan), n_eff=n_eff)
    # --- biais : la moyenne des résidus est-elle nulle ? (corrigé de la ressemblance entre jours voisins)
    tt = e.mean() / (sd / np.sqrt(n_eff)); tests.append(('biais', 'moyenne_nulle', 'Moyenne nulle (t, jours voisins pris en compte)', tt, 2 * stats.t.sf(abs(tt), max(n_eff - 1, 1))))
    return res, tests, ac


def intervalles_mae(p, idents, puits, reps=2000):
    """Intervalle à 95 % de l'erreur absolue moyenne : on retire au sort des fenêtres entières (puits par puits), 2 000 fois."""
    lignes = []
    for jeu, pj in p.groupby('jeu'):
        par_puits = {}
        for w, pw in pj.groupby('Well'):
            a = np.abs(pw[idents].to_numpy() - pw.WHP_psig.to_numpy()[:, None]); f = pw.fenetre.to_numpy(); fen = np.unique(f)
            S = np.stack([a[f == x].sum(axis=0) for x in fen]); N = np.array([(f == x).sum() for x in fen])
            t = RNG.integers(0, len(fen), (reps, len(fen)))
            par_puits[w] = dict(obs=a.mean(axis=0), boot=S[t].sum(axis=1) / N[t].sum(axis=1)[:, None], fenetres=len(fen))
        for w in list(puits) + ['tous']:
            if w == 'tous':
                obs = np.mean([v['obs'] for v in par_puits.values()], axis=0); boot = np.mean([v['boot'] for v in par_puits.values()], axis=0)
                nf = sum(v['fenetres'] for v in par_puits.values())
            elif w in par_puits:
                obs, boot, nf = par_puits[w]['obs'], par_puits[w]['boot'], par_puits[w]['fenetres']
            else:
                continue
            modeles = [i for i in idents if i not in ('constante', 'voisin')]; best = idents.index(min(modeles, key=lambda i: obs[idents.index(i)]))
            for x, i in enumerate(idents):
                diff = boot[:, x] - boot[:, best]
                lignes.append(dict(jeu=jeu, puits=w, modele=i, mae=obs[x], ic_bas=np.quantile(boot[:, x], .025), ic_haut=np.quantile(boot[:, x], .975), fenetres=nf,
                                   ecart_au_meilleur=obs[x] - obs[best], ecart_bas=np.quantile(diff, .025), ecart_haut=np.quantile(diff, .975),
                                   egal_au_meilleur=bool(np.quantile(diff, .025) <= 0)))
    return lignes


def couverture(p, idents, puits):
    """Intervalle de prédiction calé sur la validation (conforme, par puits) : WHP prédite ± la demi-largeur qui couvrait
    la part voulue des journées de validation. On mesure la part réellement couverte sur le test et en marche avant."""
    lignes = []
    for w in list(puits):
        v = p[(p.jeu == 'val') & (p.Well == w)]
        for i in idents:
            ev = np.abs(v[i].to_numpy() - v.WHP_psig.to_numpy()); n = len(ev)
            for niveau in (80, 90, 95):
                q = float(np.quantile(ev, min(1.0, niveau / 100 * (1 + 1 / n))))
                for jeu in ('test', 'avant'):
                    t = p[(p.jeu == jeu) & (p.Well == w)]
                    if len(t):
                        lignes.append(dict(modele=i, puits=w, jeu=jeu, niveau=niveau, demi_largeur=q, n=len(t),
                                           couverture=100 * float((np.abs(t[i].to_numpy() - t.WHP_psig.to_numpy()) <= q).mean())))
    return lignes


def main():
    k = charger(); res, tests, acs, ics, couv = [], [], [], [], []
    for g, c in GROUPES.items():
        p = pd.read_csv(os.path.join(SORTIE, f'predictions_{g}.csv'), parse_dates=['Date'])
        idents = [x for x in p.columns if x not in INFOS]
        kg = k[k.groupe == g]; prep = Preparation(c['entrees'], c['cible'], indicateurs=False).fit(kg[kg.jeu == 'train'])
        X = prep.X(kg)[c['entrees']].set_index(pd.MultiIndex.from_frame(kg[['Well', 'Date']]))
        for jeu in ('test', 'avant'):
            pj = p[p.jeu == jeu]
            for w in list(c['puits']) + (['tous'] if len(c['puits']) > 1 else []):
                d = pj if w == 'tous' else pj[pj.Well == w]
                if len(d) < 30:
                    continue
                Xd = X.loc[list(zip(d.Well, d.Date))].to_numpy()
                for i in idents:
                    e = d[i].to_numpy() - d.WHP_psig.to_numpy()
                    if e.std() == 0:
                        continue
                    r, t, ac = un_cas(d, e, d[i].to_numpy(), Xd)
                    cle = dict(groupe=g, modele=i, jeu=jeu, puits=w)
                    res.append({**cle, **r})
                    tests += [{**cle, 'theme': th, 'test': ident, 'libelle': lib, 'statistique': s, 'p': pv, 'lecture': lecture(pv)} for th, ident, lib, s, pv in t]
                    acs += [{**cle, 'retard': kk, 'autocorrelation': v} for kk, v in ac.items() if np.isfinite(v)]
        ics += [dict(groupe=g, **l) for l in intervalles_mae(p, idents, c['puits'])]
        couv += [dict(groupe=g, **l) for l in couverture(p, idents, c['puits'])]
        print(g, 'fait', flush=True)
    for nomf, lignes in (('residus', res), ('tests', tests), ('autocorrelations', acs), ('intervalles_mae', ics), ('couverture', couv)):
        d = pd.DataFrame(lignes)
        for col in d.columns:
            if d[col].dtype == float:
                d[col] = d[col].round(4)
        d.to_csv(os.path.join(SORTIE, nomf + '.csv'), index=False); print(nomf, len(d))


if __name__ == '__main__':
    main()
