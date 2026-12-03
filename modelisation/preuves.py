"""Nos choix mis à l'épreuve : chaque décision prise en amont est comparée à ses alternatives, à modèle égal.

    python modelisation/preuves.py          # une quinzaine de minutes sur 2 cœurs
    python modelisation/preuves.py --rapide # essai : marche avant allégée

Deux sondes à réglages fixes, les mêmes que dans l'arbitrage et l'analyse du découpage :
    rigide = régression ridge ; souple = boosting par histogrammes (300 arbres, profondeur 4).
Chaque option est mesurée sur le test du découpage glissant et en marche avant ; l'écart à l'option retenue est donné
avec son intervalle à 95 % (rééchantillonnage par fenêtres entières). Un écart positif = l'option fait PIRE que le choix retenu.

Épreuves :
    etapes        de la WHP brute au choix retenu, une décision à la fois (cible physique, entrées en différences, constante)
    cible         colonne (Pd − WHP) ou perte de charge de la duse (WHP − FLP), pour les puits qui ont Pd
    constante     aucune constante, une par puits, une par puits et par installation
    regroupement  les 15 façons de regrouper W02, W03, W04 et W05 (W01, sans Pd fiable, reste à part)
    variables     retrait de chaque variable retenue, ajout de chaque variable écartée, options de l'arbitrage
    filtres       apprentissage avec les journées écartées remises ; erreur du modèle sur les journées écartées
    installation  W03 après août 1993 : erreur sans recalage, puis avec une constante recalée sur ses 30 premiers jours
    recalage      marche avant : part de l'erreur qui tient à un décalage de niveau (recalé sur les 7 premiers jours de la fenêtre)

Sorties, dans modelisation/resultats/ : preuves.csv, partitions.csv, journees_ecartees.csv, installation_w03.csv, recalage.csv
"""
import itertools, os, sys, time, warnings
import numpy as np, pandas as pd
from joblib import Parallel, delayed
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import RidgeCV
from sklearn.pipeline import make_pipeline
from commun import GROUPES, RACINE, SORTIE, Preparation, charger, plis_marche_avant
from zoo import colonnes

sys.path.insert(0, os.path.join(RACINE, 'data', 'dataset'))
from construire_dataset import SEUILS, nettoyer

warnings.filterwarnings('ignore')
RAPIDE = '--rapide' in sys.argv
CANDIDATES = ['Casing_Pr', 'WHT_degF', 'VSD_amp', 'DH_amp', 'Ti_degC', 'Tm_degC', 'Volt_entree', 'DG_kW', 'Vx_G', 'Vy_G', 'Ct_mA']
BRUTES = {'A': ['FLP_psig', 'Pi_psia', 'BSW', 'Choke', 'Freq', 'Rate'], 'B': ['FLP_psig', 'Pd_psia', 'Pi_psia', 'BSW', 'Choke'],
          'C': ['FLP_psig', 'Pd_psia', 'Pi_psia', 'BSW', 'Choke', 'Freq', 'Rate']}
CIBLES = {'colonne': ('cible_colonne', 'Pd_psia', -1), 'duse': ('cible_duse', 'FLP_psig', 1), 'brute': ('WHP_psig', None, 0)}
RNG = np.random.default_rng(0)


def table_etendue():
    """Toutes les journées du fichier brut, avec leur règle, les variables écartées et, pour les journées gardées, leur jeu."""
    d, _ = nettoyer()
    d['code'] = d.regle.str.split(' ').str[0]
    extra = pd.read_csv(os.path.join(RACINE, 'data', 'DB_ESP_clean.csv'), parse_dates=['Date'])[['Well', 'Date'] + CANDIDATES]
    d = d.merge(extra, on=['Well', 'Date'], how='left')
    k = charger()[['Well', 'Date', 'jeu', 'fenetre', 'groupe']]
    d = d.merge(k, on=['Well', 'Date'], how='left')
    d['installation'] = np.where((d.Well == 'W04') & (d.Date >= SEUILS['w04_installation']), 2, 1)
    d['Pi_FLP'] = d.Pi_psia - d.FLP_psig; d['dP_ligne'] = d.Pd_psia - d.FLP_psig; d['DPp'] = d.Pd_psia - d.Pi_psia
    d['cible_colonne'] = d.Pd_psia - d.WHP_psig; d['cible_duse'] = d.WHP_psig - d.FLP_psig
    # une journée écartée est rattachée au jeu de la journée gardée la plus proche, dans son puits
    for w, g in d.groupby('Well'):
        gardee = g[g.code == ''].sort_values('Date'); autre = g[g.code != '']
        if len(autre) == 0:
            continue
        jg = gardee.Date.values.astype('datetime64[D]').astype(int); ja = autre.Date.values.astype('datetime64[D]').astype(int)
        i = np.searchsorted(jg, ja); a = np.clip(i - 1, 0, len(jg) - 1); b = np.clip(i, 0, len(jg) - 1)
        proche = np.where(np.abs(ja - jg[a]) <= np.abs(jg[b] - ja), a, b)
        d.loc[autre.index, 'jeu'] = gardee.jeu.to_numpy()[proche]; d.loc[autre.index, 'fenetre'] = gardee.fenetre.to_numpy()[proche]
    return d.sort_values(['Well', 'Date']).reset_index(drop=True)


def sonde(genre, cols):
    if genre == 'rigide':
        return make_pipeline(colonnes(cols), RidgeCV(alphas=np.logspace(-3, 3, 13)))
    return HistGradientBoostingRegressor(max_iter=300, learning_rate=0.05, max_depth=4, min_samples_leaf=20, l2_regularization=1.0, random_state=0)


def evaluer(T, puits, entrees, cible='colonne', genre='souple', unite='installation', niveau=True, ajout=None, unite_ajout=None):
    """Un modèle pour la liste `puits`. Rend l'erreur absolue sur la WHP, par journée gardée : colonnes test et avant."""
    col, retour, signe = CIBLES[cible]
    K = T[(T.code == '') & T.Well.isin(puits)].copy()
    K['unite'] = K.Well if unite == 'puits' else 'tous' if unite == 'aucune' else K.Well + '-' + K.installation.astype(str)
    K = K[K[col].notna()]
    A = None
    if ajout is not None and len(ajout):
        A = ajout[ajout.Well.isin(puits) & ajout[col].notna() & ajout[[e for e in entrees if e in ('Pi_FLP', 'dP_ligne', 'DPp', 'FLP_psig', 'Pi_psia', 'Pd_psia')]].notna().all(axis=1)].copy()
        A['unite'] = unite_ajout(A) if unite_ajout is not None else A.Well + '-' + A.installation.astype(str)

    def ajuster(tr, te):
        prep = Preparation(entrees, col, niveau_par_unite=niveau).fit(tr); X = prep.X(tr)
        p = sonde(genre, X.columns).fit(X, prep.y(tr)).predict(prep.X(te)) + prep.niveau_de(te)
        whp = p if retour is None else te[retour].to_numpy() + signe * p
        return np.abs(whp - te.WHP_psig.to_numpy())

    sortie = pd.DataFrame(index=K.index, columns=['test', 'avant'], dtype=float)
    tr = K[K.jeu == 'train']; te = K[K.jeu == 'test']
    if A is not None:
        tr = pd.concat([tr, A[A.jeu == 'train']])
    sortie.loc[te.index, 'test'] = ajuster(tr, te)
    plis = plis_marche_avant(K)
    for w, f, itr, ite in (plis[::4] if RAPIDE else plis):
        tr, te = K.loc[itr], K.loc[ite]
        if A is not None:
            tr = pd.concat([tr, A[A.Date < te.Date.min()]])
        sortie.loc[ite, 'avant'] = ajuster(tr, te)
    return sortie


def resume(T, e, e_ref=None, reps=1000):
    """Erreur absolue moyenne (chaque puits pèse autant) sur le test et en marche avant, par puits et tous puits,
    et écart à la référence avec son intervalle à 95 % (fenêtres entières retirées au sort, puits par puits)."""
    lignes = []
    for jeu in ('test', 'avant'):
        x = e[jeu].dropna()
        if len(x) == 0:
            continue
        info = T.loc[x.index, ['Well', 'fenetre']]
        r = e_ref[jeu].reindex(x.index) if e_ref is not None else None
        boots, obs = {}, {}
        for w, iw in info.groupby('Well').groups.items():
            a = x.loc[iw].to_numpy(); f = info.loc[iw, 'fenetre'].to_numpy(); fen = np.unique(f)
            dd = (a - r.loc[iw].to_numpy()) if r is not None else None
            obs[w] = (a.mean(), dd.mean() if dd is not None else np.nan, len(a))
            if dd is not None and np.isfinite(dd).all():
                S = np.array([dd[f == v].sum() for v in fen]); N = np.array([(f == v).sum() for v in fen])
                t = RNG.integers(0, len(fen), (reps, len(fen))); boots[w] = S[t].sum(axis=1) / N[t].sum(axis=1)
        for w in list(obs) + ['tous']:
            if w == 'tous':
                mae = np.mean([v[0] for v in obs.values()]); ec = np.mean([v[1] for v in obs.values()]); n = sum(v[2] for v in obs.values())
                b = np.mean(list(boots.values()), axis=0) if len(boots) == len(obs) and boots else None
            else:
                mae, ec, n = obs[w]; b = boots.get(w)
            lignes.append(dict(jeu=jeu, puits=w, n=n, mae=mae, ecart=ec, ecart_bas=np.quantile(b, .025) if b is not None else np.nan,
                               ecart_haut=np.quantile(b, .975) if b is not None else np.nan))
    return lignes


def options_variables(g):
    base = GROUPES[g]['entrees']; opts = []
    def sans(*v):
        return [e for e in base if e not in v]
    for v in ('BSW', 'Choke', 'Freq', 'Rate'):
        if v in base:
            opts.append((f'sans {v}', 'retrait', sans(v)))
    opts.append(('sans Pi', 'retrait', sans('DPp', 'Pi_FLP') if g != 'A' else sans('Pi_FLP')))
    if g != 'A':
        opts.append(('sans FLP', 'retrait', sans('Pi_FLP', 'dP_ligne')))
    for v in [x for x in ('Freq', 'Rate') if x not in base] + CANDIDATES:
        opts.append((f'avec {v}', 'ajout', base + [v]))
    opts.append(('toutes les variables', 'ensemble', base + [x for x in ('Freq', 'Rate') if x not in base] + CANDIDATES))
    if g == 'B':
        opts.append(('chaîne hydraulique (avec Freq et Rate)', 'ensemble', base + ['Freq', 'Rate']))
    else:
        opts.append(('essentiel (sans Freq ni Rate)', 'ensemble', sans('Freq', 'Rate')))
    return opts


def main():
    t0 = time.time(); T = table_etendue(); taches = []      # (preuve, perimetre, option, retenu, sonde, kwargs)
    for g, c in GROUPES.items():
        P, ent, cib = c['puits'], c['entrees'], 'duse' if g == 'A' else 'colonne'
        for s in ('rigide', 'souple'):
            # --- étapes : une décision à la fois
            taches += [('etapes', g, '1. WHP brute, variables brutes', False, s, dict(puits=P, entrees=BRUTES[g], cible='brute', unite='puits', niveau=False)),
                       ('etapes', g, '2. + cible physique', False, s, dict(puits=P, entrees=BRUTES[g], cible=cib, unite='puits', niveau=False)),
                       ('etapes', g, '3. + entrées en différences', False, s, dict(puits=P, entrees=ent, cible=cib, unite='puits', niveau=False)),
                       ('etapes', g, '4. + constante par installation (retenu)', True, s, dict(puits=P, entrees=ent, cible=cib))]
            # --- cible
            if g != 'A':
                taches += [('cible', g, 'colonne Pd − WHP (retenu)', True, s, dict(puits=P, entrees=ent, cible='colonne')),
                           ('cible', g, 'duse WHP − FLP', False, s, dict(puits=P, entrees=ent, cible='duse'))]
            # --- constante
            if g != 'A':
                taches += [('constante', g, 'par puits et par installation (retenu)', True, s, dict(puits=P, entrees=ent, cible=cib)),
                           ('constante', g, 'par puits', False, s, dict(puits=P, entrees=ent, cible=cib, unite='puits')),
                           ('constante', g, 'aucune', False, s, dict(puits=P, entrees=ent, cible=cib, unite='aucune'))]
            # --- variables
            taches.append(('variables', g, 'retenu', True, s, dict(puits=P, entrees=ent, cible=cib)))
            for lib, _, e in options_variables(g):
                taches.append(('variables', g, lib, False, s, dict(puits=P, entrees=e, cible=cib)))
            # --- filtres : journées écartées remises dans l'apprentissage
            ec = T[T.code != '']
            w03 = lambda A, inst: np.where(A.code == 'E4', 'W03-' + inst, A.Well + '-' + A.installation.astype(str))
            remises = [('net (retenu)', True, None, None), ('+ journées perturbées (E6 à E8)', False, ec[ec.code.isin(['E6', 'E7', 'E8'])], None),
                       ('+ lectures aberrantes (E5, E9)', False, ec[ec.code.isin(['E5', 'E9'])], None),
                       ('+ arrêts et plancher (E2, E3)', False, ec[ec.code.isin(['E2', 'E3'])], None)]
            if g == 'B':
                remises += [('+ W03 après août 1993, même constante', False, ec[ec.code == 'E4'], lambda A: w03(A, '1')),
                            ('+ W03 après août 1993, constante à part', False, ec[ec.code == 'E4'], lambda A: w03(A, '2'))]
            remises.append(('tout remettre', False, ec[ec.code != 'E1'], (lambda A: w03(A, '1')) if g == 'B' else None))
            for lib, ret, aj, ua in remises:
                taches.append(('filtres', g, lib, ret, s, dict(puits=P, entrees=ent, cible=cib, ajout=aj, unite_ajout=ua)))
    # --- regroupement : chaque sous-ensemble de W02..W05, avec les variables communes (celles du modèle B)
    quatre = ['W02', 'W03', 'W04', 'W05']; ent_b = GROUPES['B']['entrees']
    sous = [list(s) for n in range(1, 5) for s in itertools.combinations(quatre, n)]
    for s in ('rigide', 'souple'):
        for S in sous:
            taches.append(('sous_ensemble', '+'.join(S), '+'.join(S), False, s, dict(puits=S, entrees=ent_b, cible='colonne')))

    def lancer(t):
        return t[:5], evaluer(T, genre=t[4], **t[5])
    res = Parallel(n_jobs=2)(delayed(lancer)(t) for t in taches)
    print(f'{len(res)} évaluations · {time.time() - t0:.0f} s', flush=True)

    # ---------- preuves.csv : chaque option contre l'option retenue de la même épreuve
    lignes = []
    ref = {(p, per, s): e for (p, per, o, ret, s), e in res if ret}
    for (p, per, o, ret, s), e in res:
        if p == 'sous_ensemble':
            continue
        for l in resume(T, e, ref[(p, per, s)]):
            lignes.append(dict(preuve=p, perimetre=per, option=o, retenu=ret, sonde=s, **l))
    # ---------- regroupement : les 15 partitions de W02..W05
    par_sous = {(per, s): e for (p, per, o, ret, s), e in res if p == 'sous_ensemble'}

    def partitions(elts):
        if len(elts) == 1:
            yield [elts]; return
        premier, reste = elts[0], elts[1:]
        for part in partitions(reste):
            for i in range(len(part)):
                yield part[:i] + [[premier] + part[i]] + part[i + 1:]
            yield [[premier]] + part
    parts = []
    for s in ('rigide', 'souple'):
        e_ref = pd.concat([par_sous[('W02+W03+W05', s)], par_sous[('W04', s)]])        # la partition retenue
        e_seul = pd.concat([par_sous[(w, s)] for w in quatre])
        for part in partitions(quatre):
            blocs = sorted(['+'.join(sorted(b)) for b in part]); lib = ' | '.join(blocs)
            e = pd.concat([par_sous[(b, s)] for b in blocs])
            for l in resume(T, e, e_ref):
                parts.append(dict(partition=lib, modeles=len(blocs), retenu=lib == 'W02+W03+W05 | W04', sonde=s, **l))
            if lib == 'W02+W03+W05 | W04':
                for l in resume(T, e, e_seul):
                    lignes.append(dict(preuve='regroupement', perimetre='W02 à W05', option='retenu, contre un modèle par puits', retenu=True, sonde=s, **l))
        for l in resume(T, pd.concat([par_sous[('W02+W03+W04+W05', s)]]), e_ref):
            lignes.append(dict(preuve='regroupement', perimetre='W02 à W05', option='un seul modèle, contre le choix retenu', retenu=False, sonde=s, **l))

    # ---------- journées écartées : que fait le modèle appris sur le jeu net, quand on lui montre une journée écartée ?
    ecartees, installation = [], []
    for g, c in GROUPES.items():
        col, retour, signe = CIBLES['duse' if g == 'A' else 'colonne']
        K = T[(T.code == '') & T.Well.isin(c['puits'])].copy(); K['unite'] = K.Well + '-' + K.installation.astype(str)
        E = T[(T.code != '') & T.Well.isin(c['puits']) & T[col].notna() & T[[v for v in c['entrees'] if v in ('Pi_FLP', 'dP_ligne', 'DPp')]].notna().all(axis=1)].copy()
        E['unite'] = E.Well + '-' + E.installation.astype(str)
        tr, te = K[K.jeu == 'train'], K[K.jeu == 'test']; prep = Preparation(c['entrees'], col).fit(tr); X = prep.X(tr)
        for s in ('rigide', 'souple'):
            m = sonde(s, X.columns).fit(X, prep.y(tr))
            err = lambda d: np.abs(d[retour].to_numpy() + signe * (m.predict(prep.X(d)) + prep.niveau_de(d)) - d.WHP_psig.to_numpy())
            et = pd.Series(err(te), index=te.index); ee = pd.Series(err(E), index=E.index) if len(E) else pd.Series(dtype=float)
            for w in c['puits']:
                ecartees.append(dict(groupe=g, puits=w, sonde=s, regle='journées gardées (test)', n=int((te.Well == w).sum()), mae=et[te.Well == w].mean(), mediane=et[te.Well == w].median()))
                for code, ix in E[E.Well == w].groupby('code').groups.items():
                    ecartees.append(dict(groupe=g, puits=w, sonde=s, regle=code, n=len(ix), mae=ee.loc[ix].mean(), mediane=ee.loc[ix].median()))
            if g == 'B':                                            # W03 après août 1993 : et si on recalait la constante ?
                e4 = E[E.code == 'E4'].sort_values('Date'); brut = e4[retour].to_numpy() + signe * (m.predict(prep.X(e4)) + prep.niveau_de(e4)) - e4.WHP_psig.to_numpy()
                jours = (e4.Date - e4.Date.min()).dt.days.to_numpy(); cal = jours < 30
                recale = brut - np.median(brut[cal])
                inst = [dict(sonde=s, lecture='sans recalage', journees=int((~cal).sum()), mae=np.abs(brut[~cal]).mean(), mediane=np.median(np.abs(brut[~cal])), biais=brut[~cal].mean()),
                        dict(sonde=s, lecture='constante recalée sur les 30 premiers jours', journees=int((~cal).sum()), mae=np.abs(recale[~cal]).mean(), mediane=np.median(np.abs(recale[~cal])), biais=recale[~cal].mean())]
                for a, b, lib in ((30, 150, 'recalée, jours 30 à 150'), (150, 999, 'recalée, après 150 jours')):
                    mm = (jours >= a) & (jours < b)
                    inst.append(dict(sonde=s, lecture=lib, journees=int(mm.sum()), mae=np.abs(recale[mm]).mean(), mediane=np.median(np.abs(recale[mm])), biais=recale[mm].mean()))
                installation += inst

    # ---------- recalage du niveau en marche avant, pour chaque modèle entraîné
    recal = []
    for g, c in GROUPES.items():
        p = pd.read_csv(os.path.join(SORTIE, f'predictions_{g}.csv'), parse_dates=['Date']); p = p[p.jeu == 'avant']
        idents = [x for x in p.columns if x not in ('Well', 'Date', 'jeu', 'installation', 'fenetre', 'jours_frontiere', 'WHP_psig')]
        rang = p.groupby(['Well', 'fenetre']).cumcount(); cal = rang < 7
        for i in idents:
            e = p[i] - p.WHP_psig; decal = e[cal].groupby([p.Well[cal], p.fenetre[cal]]).median().rename('decalage')
            er = e - p[['Well', 'fenetre']].join(decal, on=['Well', 'fenetre']).decalage
            for w in list(c['puits']) + ['tous']:
                mm = (~cal) & ((p.Well == w) if w != 'tous' else True)
                f = (lambda v: v[mm].abs().groupby(p.Well[mm]).mean().mean())
                recal.append(dict(groupe=g, modele=i, puits=w, journees=int(mm.sum()), mae_sans=f(e), mae_recale=f(er)))

    for nomf, lg in (('preuves', lignes), ('partitions', parts), ('journees_ecartees', ecartees), ('installation_w03', installation), ('recalage', recal)):
        d = pd.DataFrame(lg)
        for col in d.columns:
            if d[col].dtype == float:
                d[col] = d[col].round(3)
        d.to_csv(os.path.join(SORTIE, nomf + '.csv'), index=False); print(nomf, len(d))
    print(f'terminé · {time.time() - t0:.0f} s')


if __name__ == '__main__':
    main()
