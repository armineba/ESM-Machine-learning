"""Analyse pour l'arbitrage — projet ESM 2026, branche DATA.

Produit arbitrage/arbitrage_data.json, lu par l'interface d'arbitrage (interface_arbitrage.html).
Deux décisions à préparer :
  1. le regroupement des puits (de 1 à 5 modèles) ;
  2. les variables à conserver, modèle par modèle.

Rien ici n'est le modèle final : ce sont des SONDES, identiques pour toutes les options, faites pour comparer.

Lancer depuis la racine du dépôt :  python arbitrage/analyse_arbitrage.py     (8 à 12 minutes)
Entrée : data/DB_ESP_clean.csv (sortie de data_preparation.ipynb).
"""
import itertools, json, os, pickle, sys, time, warnings
import numpy as np, pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import HuberRegressor, RidgeCV
from sklearn.preprocessing import StandardScaler

warnings.filterwarnings('ignore')
ICI = os.path.dirname(os.path.abspath(__file__))
RACINE = os.path.dirname(ICI)
CACHE = os.path.join(ICI, '.cache'); os.makedirs(CACHE, exist_ok=True)
PUITS = ['W01', 'W02', 'W03', 'W04', 'W05']
W03_WORKOVER = pd.Timestamp('1993-08-01')        # après l'arrêt du 25/07/1993, W03 repart avec une autre installation (voir § physique)
RNG = np.random.default_rng(0)
B = 400                                          # tirages du bootstrap par blocs

# ------------------------------------------------------------------ 0. données
SOURCES = ['FLP_psig', 'Pd_psia', 'Pi_psia', 'Freq', 'Choke', 'Rate', 'BSW', 'WHT_degF', 'VSD_amp', 'DH_amp', 'DG_kW',
           'Ti_degC', 'Tm_degC', 'Vx_G', 'Vy_G', 'Casing_Pr', 'Volt_entree', 'Ct_mA']
PRESSIONS = ('FLP_psig', 'Pd_psia', 'Pi_psia')


def charger():
    d = pd.read_csv(os.path.join(RACINE, 'data', 'DB_ESP_clean.csv'), parse_dates=['Date']).sort_values(['Well', 'Date']).reset_index(drop=True)
    for c in ['DH_amp', 'Vx_G', 'Vy_G']:                       # capteur à zéro alors que la pompe tourne : défaut, pas une mesure
        d.loc[d[c] <= 0, c] = np.nan
    # grandeurs physiques : toutes des différences, donc insensibles à la constante ajoutée aux pressions de chaque puits
    d['dP_tubing'] = d.Pd_psia - d.WHP_psig                    # sortie de pompe -> tête de puits : poids de la colonne + frottements
    d['dP_duse'] = d.WHP_psig - d.FLP_psig                     # tête de puits -> ligne : perte de charge de la duse
    d['dP_ligne'] = d.Pd_psia - d.FLP_psig                     # sortie de pompe -> ligne (ne contient pas la cible)
    d['Pi_FLP'] = d.Pi_psia - d.FLP_psig
    d['Q2'] = (d.Rate / 1000.0) ** 2
    d['w03_apres_workover'] = (d.Well == 'W03') & (d.Date >= W03_WORKOVER)
    return d


def jeu_analyse(d):
    a = d[~d.pic_cible & ~d.w03_apres_workover & d.FLP_psig.notna()].copy().reset_index(drop=True)
    t0 = a.groupby('Well').Date.transform('min')
    a['rang'] = a.groupby('Well').cumcount() / a.groupby('Well').Date.transform('size')
    a['pli'] = (((a.Date - t0).dt.days // 60) % 5).astype(int)          # blocs de 60 jours, 5 plis alternés
    a['seg'] = np.where(a.rang < 0.5, -1, np.minimum(((a.rang - 0.5) / 0.125).astype(int), 3))   # marche en avant : 4 segments
    a['bloc30'] = ((a.Date - t0).dt.days // 30).astype(int)
    return a


# ------------------------------------------------------------------ sondes
def traits(src):
    """Variables retenues -> entrées de la sonde. Les pressions entrent par leurs différences ; une pression isolée entre telle quelle."""
    s = set(src); f = []
    if {'Pd_psia', 'FLP_psig'} <= s: f.append('dP_ligne')
    if {'Pd_psia', 'Pi_psia'} <= s: f.append('DPp')
    if {'Pi_psia', 'FLP_psig'} <= s: f.append('Pi_FLP')
    seules = [p for p in PRESSIONS if p in s and not any(p in pair and pair <= s for pair in ({'Pd_psia', 'FLP_psig'}, {'Pd_psia', 'Pi_psia'}, {'Pi_psia', 'FLP_psig'}))]
    return f + seules + [v for v in src if v not in PRESSIONS]


def _hgb():
    return HistGradientBoostingRegressor(max_iter=300, learning_rate=0.05, max_depth=4, min_samples_leaf=20, l2_regularization=1.0, random_state=0)


def _apprendre_predire(tr, te, S, cols, ycol, sonde, centrer=True):
    tr = tr[tr[ycol].notna()]
    if len(tr) < 30 or len(te) == 0: return np.full(len(te), np.nan)
    cols = [c for c in cols if tr[c].notna().any()]
    Xtr, Xte = tr[cols].copy(), te[cols].copy()
    if sonde == 'rigide':                                   # la régression ne tolère pas les vides : médiane du puits + drapeau d'absence
        med = tr.groupby('Well')[cols].median(); gmed = tr[cols].median()
        for part, X in ((tr, Xtr), (te, Xte)):
            for w in S:
                m = (part.Well == w).to_numpy()
                if m.any():
                    if w in med.index: X.loc[m] = X.loc[m].fillna(med.loc[w])
                    X.loc[m] = X.loc[m].fillna(gmed)
        for c in cols:
            if 0 < tr[c].isna().mean() < 1:
                Xtr[c + '_absent'] = tr[c].isna().astype(float).to_numpy(); Xte[c + '_absent'] = te[c].isna().astype(float).to_numpy()
    for w in S[1:]:                                         # identité du puits
        Xtr['est_' + w] = (tr.Well == w).astype(float).to_numpy(); Xte['est_' + w] = (te.Well == w).astype(float).to_numpy()
    # une constante par puits (médiane de la cible sur l'apprentissage) est retirée avant d'apprendre et rendue après
    niv = tr.groupby('Well')[ycol].median() if centrer else None
    y = tr[ycol].to_numpy() - (tr.Well.map(niv).to_numpy() if centrer else 0.0)
    rendu = te.Well.map(niv).fillna(niv.median()).to_numpy() if centrer else 0.0
    if sonde != 'rigide': return _hgb().fit(Xtr, y).predict(Xte) + rendu
    sc = StandardScaler().fit(Xtr)
    return RidgeCV(alphas=np.logspace(-3, 3, 13)).fit(sc.transform(Xtr), y).predict(sc.transform(Xte)) + rendu


def predire(a, S, src, sonde='souple', test='blocs', centrer=True):
    """WHP prédite hors échantillon pour les puits de S, par UN modèle commun.
    sonde 'souple' : arbres (gradient boosting), cible physique.   'rigide' : régression linéaire, cible physique.
    sonde 'brute'  : arbres sur la WHP telle quelle, entrées en niveaux (témoin, sans grandeur physique).
    Cible physique : Pd − WHP quand Pd est retenue et valide ce jour-là ; sinon WHP − FLP si FLP est retenue ; sinon WHP."""
    sub = a[a.Well.isin(S)]
    out = pd.Series(np.nan, index=sub.index)
    plis = [(sub[sub.pli != k], sub[sub.pli == k]) for k in range(5)] if test == 'blocs' else [(sub[sub.seg < k], sub[sub.seg == k]) for k in range(4)]
    f_tout, f_sans_pd = traits(src), traits([v for v in src if v != 'Pd_psia'])
    for tr, te in plis:
        if sonde == 'brute':
            out.loc[te.index] = _apprendre_predire(tr, te, S, list(src), 'WHP_psig', 'souple', centrer=False); continue
        te2 = te
        if 'Pd_psia' in src:
            te1, te2 = te[te.Pd_psia.notna()], te[te.Pd_psia.isna()]
            if len(te1): out.loc[te1.index] = te1.Pd_psia.to_numpy() - _apprendre_predire(tr[tr.Pd_psia.notna()], te1, S, f_tout, 'dP_tubing', sonde, centrer)
        if len(te2):
            if 'FLP_psig' in src: out.loc[te2.index] = te2.FLP_psig.to_numpy() + _apprendre_predire(tr, te2, S, f_sans_pd, 'dP_duse', sonde, centrer)
            else: out.loc[te2.index] = _apprendre_predire(tr, te2, S, f_sans_pd, 'WHP_psig', sonde, centrer)
    return out


class Erreurs:
    """Erreurs absolues par puits, rangées par blocs de 30 jours, pour comparer deux options sur les mêmes journées."""
    def __init__(self, a):
        self.a = a; self.blocs = {}; self.tirages = {}
        for test in ('blocs', 'avant'):
            for w in PUITS:
                g = a[(a.Well == w) & ((a.seg >= 0) if test == 'avant' else True)]
                ids = np.sort(g.bloc30.unique()); self.blocs[(test, w)] = ids
                self.tirages[(test, w)] = RNG.integers(0, len(ids), size=(B, len(ids)))

    def resume(self, p, w, test):
        """-> (erreur moyenne, sommes par bloc, effectifs par bloc)"""
        a = self.a; i = p.index[(a.loc[p.index, 'Well'] == w) & p.notna()]
        if test == 'avant': i = i[a.loc[i, 'seg'] >= 0]
        e = (p.loc[i] - a.loc[i, 'WHP_psig']).abs()
        ids = self.blocs[(test, w)]
        s = e.groupby(a.loc[i, 'bloc30']).sum().reindex(ids).fillna(0.0).to_numpy()
        n = e.groupby(a.loc[i, 'bloc30']).size().reindex(ids).fillna(0).to_numpy()
        return float(e.mean()), s, n

    def boot(self, s, n, w, test):
        idx = self.tirages[(test, w)]
        return s[idx].sum(axis=1) / np.maximum(n[idx].sum(axis=1), 1)


def partitions(s):
    if not s: yield []; return
    for k in range(len(s)):
        for comb in itertools.combinations(s[1:], k):
            reste = [x for x in s[1:] if x not in comb]
            for p in partitions(reste): yield [[s[0]] + list(comb)] + p


def cle(S): return '+'.join(S)
def r1(x): return None if x is None or (isinstance(x, float) and not np.isfinite(x)) else round(float(x), 1)


def en_cache(nom, f):
    chemin = os.path.join(CACHE, nom + '.pkl')
    if os.path.exists(chemin): return pickle.load(open(chemin, 'rb'))
    t = time.time(); r = f(); pickle.dump(r, open(chemin, 'wb')); print(f'  {nom} : {time.time() - t:.0f} s', flush=True); return r


# ------------------------------------------------------------------ 1. physique
def physique(d, a):
    out = {'puits': {}, 'series': {}, 'evenements': []}
    for w in PUITS:
        g = a[a.Well == w]; gp = g.dropna(subset=['dP_tubing'])
        gl = gp.dropna(subset=['BSW', 'Rate'])
        m = HuberRegressor(max_iter=3000, alpha=1e-8).fit(gl[['BSW', 'Q2']], gl.dP_tubing)      # colonne = a + b·BSW + c·Q²
        res = gl.dP_tubing - m.predict(gl[['BSW', 'Q2']])
        mae_const = float((gp.WHP_psig - gp.WHP_psig.median()).abs().mean())
        mae_pompe = float((gp.WHP_psig - (gp.Pd_psia - gp.dP_tubing.median())).abs().mean())
        mae_const_l = float((g.WHP_psig - g.WHP_psig.median()).abs().mean())
        mae_ligne = float((g.WHP_psig - (g.FLP_psig + g.dP_duse.median())).abs().mean())
        out['puits'][w] = dict(
            n=int(len(g)), debut=str(g.Date.min().date()), fin=str(g.Date.max().date()), pd_valide=round(100 * len(gp) / len(g)),
            colonne=round(float(gp.dP_tubing.median())), colonne_p5=round(float(gp.dP_tubing.quantile(.05))), colonne_p95=round(float(gp.dP_tubing.quantile(.95))),
            whp_med=round(float(g.WHP_psig.median())), whp_p5=round(float(g.WHP_psig.quantile(.05))), whp_p95=round(float(g.WHP_psig.quantile(.95))),
            et_colonne=r1(gp.dP_tubing.std()), et_whp=r1(gp.WHP_psig.std()), et_whp_tout=r1(g.WHP_psig.std()),
            loi_a=round(float(m.intercept_)), loi_eau=round(float(m.coef_[0]), 2), loi_frott=round(float(m.coef_[1]), 2),
            loi_eau_rel=round(float(1000 * m.coef_[0] / m.intercept_), 2), loi_mae=r1(res.abs().mean()), loi_mae_const=r1((gl.dP_tubing - gl.dP_tubing.median()).abs().mean()),
            suit_pompe=round(100 * (1 - mae_pompe / mae_const)), mae_pompe=r1(mae_pompe), mae_const=r1(mae_const),
            suit_ligne=round(100 * (1 - mae_ligne / mae_const_l)), mae_ligne=r1(mae_ligne), mae_const_tout=r1(mae_const_l),
            duse=round(float(g.dP_duse.median())), debit=round(float(g.Rate.median())), debit_p5=round(float(g.Rate.quantile(.05))), debit_p95=round(float(g.Rate.quantile(.95))),
            bsw_p5=round(float(g.BSW.quantile(.05))), bsw_p95=round(float(g.BSW.quantile(.95))), pi=round(float(g.Pi_psia.median())), flp_et=r1(g.FLP_psig.std()),
            # profil de pression médian, sur les journées où la jauge de sortie de pompe est valide
            cascade=dict(pi=round(float(gp.Pi_psia.median())), pd=round(float(gp.Pd_psia.median())), whp=round(float(gp.WHP_psig.median())), flp=round(float(gp.FLP_psig.median()))))
        # séries pour les graphiques : médiane par quinzaine, y compris la partie de W03 exclue de l'analyse
        gg = d[(d.Well == w) & ~d.pic_cible].set_index('Date')
        q = gg[['WHP_psig', 'dP_tubing']].resample('14D').median()
        q['excl'] = gg.w03_apres_workover.resample('14D').max().reindex(q.index).fillna(False).astype(bool)
        q = q.dropna(subset=['WHP_psig'])
        out['series'][w] = dict(t=[str(x.date()) for x in q.index], whp=[r1(v) for v in q.WHP_psig], col=[r1(v) for v in q.dP_tubing], excl=[bool(v) for v in q.excl])
    # changements d'installation vus par la colonne
    def saut(w, fin_avant, debut_apres, n=90):
        g = d[(d.Well == w) & ~d.pic_cible]
        av = g[g.Date <= fin_avant].tail(n); ap = g[g.Date >= debut_apres].head(n)
        return dict(puits=w, fin_avant=fin_avant, debut_apres=debut_apres, colonne_avant=round(float(av.dP_tubing.median())), colonne_apres=round(float(ap.dP_tubing.median())),
                    ti_avant=r1(av.Ti_degC.median()), ti_apres=r1(ap.Ti_degC.median()), bsw_avant=r1(av.BSW.median()), bsw_apres=r1(ap.BSW.median()),
                    debit_avant=round(float(av.Rate.median())), debit_apres=round(float(ap.Rate.median())), jours_apres=int((g.Date >= debut_apres).sum()) if w == 'W03' else None)
    out['evenements'] = [saut('W03', '1993-07-25', '1993-09-02'), saut('W04', '1989-06-08', '1989-07-08')]
    return out


# ------------------------------------------------------------------ 2. regroupement
H = ['FLP_psig', 'Pd_psia', 'Pi_psia', 'Freq', 'Choke', 'Rate', 'BSW']          # chaîne hydraulique : entrées des sondes de regroupement
SOUS_ENSEMBLES = [list(c) for k in range(1, 6) for c in itertools.combinations(PUITS, k)]


def regroupement(a, E):
    R = {}      # (sonde, test, sous-ensemble, puits) -> (mae, sommes, effectifs)
    for sonde in ('souple', 'rigide', 'brute'):
        for test in ('blocs', 'avant'):
            for S in SOUS_ENSEMBLES:
                p = predire(a, S, H, sonde, test)
                for w in S: R[(sonde, test, cle(S), w)] = E.resume(p, w, test)
            print('  regroupement', sonde, test, flush=True)
    return R


# ------------------------------------------------------------------ 3. variables
def option_vars(a, S):
    """Trois jeux emboîtés. Une variable n'entre que si elle est présente au moins 75 % du temps sur un puits du modèle (Pd)
    ou sur tous (jauge de fond)."""
    dispo = a[a.Well.isin(S)].groupby('Well')[SOURCES].apply(lambda g: g.notna().mean())
    avec_pd = dispo.Pd_psia.max() >= 0.75
    ess = ['FLP_psig'] + (['Pd_psia'] if avec_pd else []) + ['Pi_psia', 'BSW', 'Choke']
    hyd = ess + ['Freq', 'Rate']
    ela = hyd + ['WHT_degF', 'VSD_amp'] + [v for v in ('Ti_degC', 'Tm_degC') if dispo[v].min() >= 0.75]
    return {'E': ess, 'H': hyd, 'X': ela}


def variables_options(a, E):
    R = {}
    for S in SOUS_ENSEMBLES:
        for o, src in option_vars(a, S).items():
            for sonde in ('souple', 'rigide'):
                for test in ('blocs', 'avant'):
                    p = predire(a, S, src, sonde, test)
                    for w in S: R[(cle(S), o, sonde, test, w)] = E.resume(p, w, test)
        print('  options', cle(S), flush=True)
    return R


def variables_effets(a, E):
    """Par puits, sonde souple : ce que coûte le retrait d'une variable de la chaîne hydraulique, ce que rapporte l'ajout d'une autre."""
    R = {}
    for w in PUITS:
        base = option_vars(a, [w])['H']
        ref = {t: E.resume(predire(a, [w], base, 'souple', t), w, t) for t in ('blocs', 'avant')}
        R[(w, '(base)', 'base')] = ref
        for v in SOURCES:
            mode = 'retrait' if v in base else 'ajout'
            src = [x for x in base if x != v] if mode == 'retrait' else base + [v]
            R[(w, v, mode)] = {t: E.resume(predire(a, [w], src, 'souple', t), w, t) for t in ('blocs', 'avant')}
        print('  effets', w, flush=True)
    return R


# ------------------------------------------------------------------ 4. assemblage
def main():
    t0 = time.time()
    d = charger(); a = jeu_analyse(d); E = Erreurs(a)
    print(f'jeu d\'analyse : {len(a)} journées', flush=True)
    etapes = sys.argv[1:] or ['G', 'VO', 'VE', 'json']
    if 'G' in etapes: G = en_cache('regroupement', lambda: regroupement(a, E))
    if 'VO' in etapes: VO = en_cache('variables_options', lambda: variables_options(a, E))
    if 'VE' in etapes: VE = en_cache('variables_effets', lambda: variables_effets(a, E))
    if 'json' not in etapes: return
    G = en_cache('regroupement', None); VO = en_cache('variables_options', None); VE = en_cache('variables_effets', None)

    def ic(x):  # intervalle à 90 %
        return [r1(np.percentile(x, 5)), r1(np.percentile(x, 95))]

    # --- regroupement : tableau par sous-ensemble, écart au modèle du puits seul
    sous = {}
    for S in SOUS_ENSEMBLES:
        k = cle(S); sous[k] = {}
        for sonde in ('souple', 'rigide', 'brute'):
            sous[k][sonde] = {}
            for test in ('blocs', 'avant'):
                cell = {}
                for w in S:
                    m, s, n = G[(sonde, test, k, w)]; m0, s0, n0 = G[(sonde, test, w, w)]
                    dd = E.boot(s, n, w, test) - E.boot(s0, n0, w, test)
                    lo, hi = np.percentile(dd, [5, 95])
                    cell[w] = dict(mae=r1(m), d=r1(m - m0), ic=[r1(lo), r1(hi)], verdict=('mieux' if hi < 0 else 'pire' if lo > 0 else 'egal'))
                sous[k][sonde][test] = cell
    parts = {}
    for P in partitions(PUITS):
        k = '|'.join(cle(g) for g in P); parts[k] = {'groupes': P, 'n': len(P)}
        for sonde in ('souple', 'rigide', 'brute'):
            parts[k][sonde] = {}
            for test in ('blocs', 'avant'):
                ms, dd = [], np.zeros(B)
                for g in P:
                    for w in g:
                        m, s, n = G[(sonde, test, cle(g), w)]; m0, s0, n0 = G[(sonde, test, w, w)]
                        ms.append(m); dd += (E.boot(s, n, w, test) - E.boot(s0, n0, w, test)) / 5
                seul = np.mean([G[(sonde, test, w, w)][0] for w in PUITS])
                lo, hi = np.percentile(dd, [5, 95])
                parts[k][sonde][test] = dict(macro=r1(np.mean(ms)), d=r1(np.mean(ms) - seul), ic=[r1(lo), r1(hi)])
    ref = {}
    for test in ('blocs', 'avant'):
        ref[test] = {}
        for w in PUITS:
            g = a[a.Well == w]; e = []
            plis = [(g[g.pli != k], g[g.pli == k]) for k in range(5)] if test == 'blocs' else [(g[g.seg < k], g[g.seg == k]) for k in range(4)]
            for tr, te in plis: e.append((te.WHP_psig - tr.WHP_psig.median()).abs())
            ref[test][w] = r1(pd.concat(e).mean())

    # --- variables
    info = {}
    for w in PUITS:
        g = a[a.Well == w]
        c = g[SOURCES].corr(method='spearman').abs()
        base = option_vars(a, [w])['H']
        eff = {}
        for v in SOURCES:
            mode = 'retrait' if v in base else 'ajout'; eff[v] = {'mode': mode}
            for t in ('blocs', 'avant'):
                m, s, n = VE[(w, v, mode)][t]; m0, s0, n0 = VE[(w, '(base)', 'base')][t]
                dd = E.boot(s, n, w, t) - E.boot(s0, n0, w, t)
                eff[v][t] = dict(d=r1(m - m0), ic=ic(dd))
        info[w] = dict(
            dispo={v: round(100 * float(g[v].notna().mean())) for v in SOURCES},
            fige={v: round(100 * float((g[v].diff().abs() < 1e-9).sum() / max(g[v].notna().sum(), 1))) for v in SOURCES},
            corr=[[None if not np.isfinite(x) else round(float(x), 2) for x in row] for row in c.to_numpy()],
            base={t: r1(VE[(w, '(base)', 'base')][t][0]) for t in ('blocs', 'avant')}, base_vars=base, effets=eff)
    opts = {}
    for S in SOUS_ENSEMBLES:
        k = cle(S); ov = option_vars(a, S); opts[k] = {}
        for o in 'EHX':
            opts[k][o] = {'vars': ov[o]}
            for sonde in ('souple', 'rigide'):
                opts[k][o][sonde] = {t: {w: r1(VO[(k, o, sonde, t, w)][0]) for w in S} for t in ('blocs', 'avant')}
        # écart de chaque jeu à la chaîne hydraulique (H), erreur moyenne des puits du modèle, intervalle à 90 %
        for o in 'EHX':
            for sonde in ('souple', 'rigide'):
                opts[k][o][sonde]['ecart'] = {}
                for t in ('blocs', 'avant'):
                    dd = np.zeros(B); m_o = []; m_h = []
                    for w in S:
                        m, s_, n_ = VO[(k, o, sonde, t, w)]; m0, s0, n0 = VO[(k, 'H', sonde, t, w)]
                        m_o.append(m); m_h.append(m0); dd += (E.boot(s_, n_, w, t) - E.boot(s0, n0, w, t)) / len(S)
                    lo, hi = np.percentile(dd, [5, 95])
                    opts[k][o][sonde]['ecart'][t] = dict(macro=r1(np.mean(m_o)), d=r1(np.mean(m_o) - np.mean(m_h)), ic=[r1(lo), r1(hi)])
        # jeu conseillé : le plus petit dont l'erreur reste à 3 % du meilleur, en moyenne sur les 4 mesures (2 sondes × 2 tests)
        rel = {o: [] for o in 'EHX'}
        for sonde in ('souple', 'rigide'):
            for t in ('blocs', 'avant'):
                macro = {o: np.mean(list(opts[k][o][sonde][t].values())) for o in 'EHX'}
                for o in 'EHX': rel[o].append(macro[o] / min(macro.values()))
        score = {o: float(np.mean(rel[o])) for o in 'EHX'}
        opts[k]['score'] = {o: round(score[o], 3) for o in 'EHX'}
        opts[k]['conseil'] = next(o for o in 'EHX' if score[o] <= min(score.values()) + 0.03)

    phys = physique(d, a)
    # pourquoi il faut retirer une constante par puits : même modèle commun W01+W05, avec et sans
    def controle():
        r = {}
        for nom, c in (('avec', True), ('sans', False)):
            p = predire(a, ['W01', 'W05'], H, 'souple', 'blocs', centrer=c); i = p.index[a.loc[p.index, 'Well'] == 'W05']
            e = (p.loc[i] - a.loc[i, 'WHP_psig']).abs(); r[nom] = dict(mae=r1(e.mean()), max=round(float(e.max())), plus_de_100=int((e > 100).sum()))
        return r
    phys['sans_constante'] = en_cache('controle_constante', controle)
    sortie = dict(
        meta=dict(genere=time.strftime('%Y-%m-%d'), n_brut=9469, n_propre=int(len(d)), n_analyse=int(len(a)),
                  exclus=dict(pics=int(d.pic_cible.sum()), w03=int((d.w03_apres_workover & ~d.pic_cible).sum()), flp=int((~d.pic_cible & ~d.w03_apres_workover & d.FLP_psig.isna()).sum())),
                  par_puits={w: int((a.Well == w).sum()) for w in PUITS}, puits=PUITS, sources=SOURCES, chaine=H, tirages=B),
        physique=phys, regroupement=dict(sous_ensembles=sous, partitions=parts, reference=ref), variables=dict(puits=info, options=opts))
    chemin = os.path.join(ICI, 'arbitrage_data.json')
    json.dump(sortie, open(chemin, 'w'), ensure_ascii=False, separators=(',', ':'))
    print(f'{chemin} : {os.path.getsize(chemin) / 1e3:.0f} ko · {time.time() - t0:.0f} s')


if __name__ == '__main__':
    main()
