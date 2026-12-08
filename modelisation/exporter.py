"""Écrit les sources du tableau de bord : un fichier JSON {rows, meta} par jeu de chiffres, dans modelisation/tableau/sources/.

    python modelisation/exporter.py        # quelques secondes ; lit modelisation/resultats/

Chaque fichier garde, dans meta, le texte du script qui a produit ses chiffres. Les erreurs sont arrondies au dixième de psi.
"""
import json, os, re, unicodedata
import numpy as np, pandas as pd
from commun import GROUPES, RACINE, SORTIE, charger, macro
from zoo import ORDRE

ICI = os.path.dirname(os.path.abspath(__file__))
DEST = os.path.join(ICI, 'tableau', 'sources')
INFOS = ['Well', 'Date', 'jeu', 'installation', 'fenetre', 'jours_frontiere', 'WHP_psig']
PUITS = {'A': 'W01', 'B': 'W02, W03, W05', 'C': 'W04'}


def slug(t):
    t = unicodedata.normalize('NFKD', str(t)).encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z0-9]+', '_', t).strip('_')


def code(*scripts):
    return [dict(label=s, value=open(os.path.join(ICI, s), encoding='utf-8').read(), type='code', lang='python') for s in scripts]


def ecrire(ident, d, scripts, entree):
    d = d.copy()
    for c in d.columns:
        if d[c].dtype == bool:
            d[c] = np.where(d[c], 'oui', 'non')
    rows = json.loads(d.to_json(orient='records', double_precision=4, force_ascii=False))
    rows = [{k: v for k, v in r.items()} for r in rows]
    meta = code(*scripts) + [dict(label='Entrée', value=entree)]
    with open(os.path.join(DEST, ident + '.json'), 'w', encoding='utf-8') as f:
        json.dump(dict(rows=rows, meta=meta), f, ensure_ascii=False, separators=(',', ':'), allow_nan=False)
    print(f'{ident:18s} {len(rows):6d} lignes  {os.path.getsize(os.path.join(DEST, ident + ".json")) / 1024:7.0f} Ko')


def lire(nom):
    return pd.read_csv(os.path.join(SORTIE, nom + '.csv'))


def main():
    os.makedirs(DEST, exist_ok=True)
    m, ic, reg = lire('metriques'), lire('intervalles_mae'), lire('reglages')
    k = charger()
    # ------------------------------------------------------------------ modeles : une ligne par regroupement et par modèle
    t = m[m.puits == 'tous'].pivot_table(index=['groupe', 'modele', 'nom', 'famille'], columns='jeu', values='mae', sort=False).reset_index()
    t = t.rename(columns=dict(train='mae_train', val='mae_val', test='mae_test', avant='mae_avant'))
    te = m[(m.puits == 'tous') & (m.jeu == 'test')].set_index(['groupe', 'modele'])
    for col, src in (('rmse_test', 'rmse'), ('p90_test', 'p90'), ('biais_test', 'biais'), ('r2_cible_test', 'r2_cible')):
        t[col] = [te.loc[(g, i), src] for g, i in zip(t.groupe, t.modele)]
    # R² sur la WHP, toutes les journées du regroupement réunies ; « net » = part de ce que la constante par installation laisse inexpliqué
    rr = m[m.puits == 'tous'].set_index(['groupe', 'modele', 'jeu']).r2
    for jeu in ('train', 'test', 'avant'):
        t[f'r2_{jeu}'] = [round(float(rr[(g, i, jeu)]), 3) for g, i in zip(t.groupe, t.modele)]
    for jeu in ('test', 'avant'):
        t[f'r2_net_{jeu}'] = [round(1 - (1 - float(rr[(g, i, jeu)])) / (1 - float(rr[(g, 'constante', jeu)])), 2) for g, i in zip(t.groupe, t.modele)]
    i2 = ic[ic.puits == 'tous'].set_index(['groupe', 'modele', 'jeu'])
    for jeu in ('test', 'avant'):
        t[f'{jeu}_bas'] = [i2.loc[(g, i, jeu), 'ic_bas'] for g, i in zip(t.groupe, t.modele)]
        t[f'{jeu}_haut'] = [i2.loc[(g, i, jeu), 'ic_haut'] for g, i in zip(t.groupe, t.modele)]
        t[f'egal_{jeu}'] = [bool(i2.loc[(g, i, jeu), 'egal_au_meilleur']) for g, i in zip(t.groupe, t.modele)]
    r2 = reg.set_index(['groupe', 'modele'])
    t['reglages'] = [re.sub(r'[{}"]', '', r2.loc[(g, i), 'reglages']) or 'aucun réglage' for g, i in zip(t.groupe, t.modele)]
    t['essais'] = [int(r2.loc[(g, i), 'essais']) for g, i in zip(t.groupe, t.modele)]
    t['temps_fit_s'] = [r2.loc[(g, i), 'temps_fit_s'] for g, i in zip(t.groupe, t.modele)]
    for c in ('mae_train', 'mae_val', 'mae_test', 'mae_avant', 'rmse_test', 'p90_test', 'biais_test', 'test_bas', 'test_haut', 'avant_bas', 'avant_haut'):
        t[c] = t[c].round(1)
    t['compromis'] = ((t.mae_test + t.mae_avant) / 2).round(1)
    t['r2_cible_test'] = t.r2_cible_test.round(2)
    med = pd.read_csv(os.path.join(RACINE, 'data', 'DB_ESP_clean.csv')).groupby('Well').WHP_psig.median(); ref = {g: float(np.mean([med[w] for w in c['puits']])) for g, c in GROUPES.items()}
    ic_txt = lambda a, b, g: ('de ' + f'{a:.1f} à {b:.1f}' + f' ({100 * a / ref[g]:.1f} à {100 * b / ref[g]:.1f} %)').replace('.', ',')      # en psi, puis en % de la WHP médiane
    t['ic_test'] = [ic_txt(a, b, g) for a, b, g in zip(t.test_bas, t.test_haut, t.groupe)]
    t['ic_avant'] = [ic_txt(a, b, g) for a, b, g in zip(t.avant_bas, t.avant_haut, t.groupe)]
    t['role'] = ''; t['pareto'] = False; syn = []
    for g, tg in t.groupby('groupe'):
        vrais = tg[~tg.famille.isin(['repère'])]
        bt, ba, bc = vrais.mae_test.idxmin(), vrais.mae_avant.idxmin(), vrais.compromis.idxmin()
        for ix, role in ((bt, 'le plus précis en régime connu'), (ba, 'le plus sûr dans le régime à venir'), (bc, 'le meilleur compromis')):
            t.loc[ix, 'role'] = (t.loc[ix, 'role'] + ' ; ' if t.loc[ix, 'role'] else '') + role
        for ix, r in vrais.iterrows():                               # frontière : aucun modèle ne fait mieux sur les deux mesures
            t.loc[ix, 'pareto'] = not ((vrais.mae_test <= r.mae_test) & (vrais.mae_avant <= r.mae_avant) & ((vrais.mae_test < r.mae_test) | (vrais.mae_avant < r.mae_avant))).any()
        rep = tg.set_index('modele'); kg = k[k.groupe == g]; p = pd.read_csv(os.path.join(SORTIE, f'predictions_{g}.csv'))
        syn.append(dict(groupe=g, puits=PUITS[g], modeles=len(vrais), journees_apprentissage=int((kg.jeu == 'train').sum()), journees_test=int((kg.jeu == 'test').sum()),
                        journees_avant=int((p.jeu == 'avant').sum()), fenetres_avant=int(p[p.jeu == 'avant'].groupby(['Well', 'fenetre']).ngroups),
                        connu_nom=t.loc[bt, 'nom'], connu_test=t.loc[bt, 'mae_test'], connu_avant=t.loc[bt, 'mae_avant'],
                        avenir_nom=t.loc[ba, 'nom'], avenir_test=t.loc[ba, 'mae_test'], avenir_avant=t.loc[ba, 'mae_avant'],
                        compromis_nom=t.loc[bc, 'nom'], compromis_modele=t.loc[bc, 'modele'], compromis_test=t.loc[bc, 'mae_test'], compromis_avant=t.loc[bc, 'mae_avant'],
                        voisin_test=rep.loc['voisin', 'mae_test'], voisin_avant=rep.loc['voisin', 'mae_avant'],
                        constante_test=rep.loc['constante', 'mae_test'], constante_avant=rep.loc['constante', 'mae_avant']))
    t['ordre'] = t.modele.map({i: n for n, i in enumerate(ORDRE)}); t.insert(0, 'cle', t.groupe + '-' + t.modele)
    ecrire('modeles', t, ['entrainer.py', 'zoo.py', 'commun.py'], 'data/dataset : neuf fichiers train, val et test')
    ecrire('synthese', pd.DataFrame(syn), ['exporter.py'], 'modelisation/resultats/metriques.csv')

    # ------------------------------------------------------------------ par_puits, residus, tests
    pp = m[m.jeu.isin(['test', 'avant'])][['groupe', 'modele', 'jeu', 'puits', 'n', 'mae', 'mediane_abs', 'p90', 'p95', 'maxi', 'biais', 'rmse', 'r2', 'r2_cible']].copy()
    parts = []
    for g in GROUPES:
        p = pd.read_csv(os.path.join(SORTIE, f'predictions_{g}.csv'))
        idents = [c for c in p.columns if c not in INFOS]
        for jeu in ('test', 'avant'):
            pj = p[p.jeu == jeu]
            for w in list(GROUPES[g]['puits']) + ['tous']:
                d = pj if w == 'tous' else pj[pj.Well == w]
                for i in idents:
                    a = (d[i] - d.WHP_psig).abs()
                    parts.append(dict(groupe=g, modele=i, jeu=jeu, puits=w, part_5=100 * (a <= 5).mean(), part_10=100 * (a <= 10).mean(), part_20=100 * (a <= 20).mean()))
    pp = pp.merge(pd.DataFrame(parts), on=['groupe', 'modele', 'jeu', 'puits']).merge(ic[['groupe', 'modele', 'jeu', 'puits', 'ic_bas', 'ic_haut', 'fenetres']], on=['groupe', 'modele', 'jeu', 'puits'], how='left')
    for c in ('mae', 'mediane_abs', 'p90', 'p95', 'maxi', 'biais', 'rmse', 'ic_bas', 'ic_haut'):
        pp[c] = pp[c].round(1)
    for c in ('part_5', 'part_10', 'part_20'):
        pp[c] = pp[c].round(0).astype(int)
    pp[['r2', 'r2_cible']] = pp[['r2', 'r2_cible']].round(3)
    pp = pp.merge(lire('mesures_completes')[['groupe', 'modele', 'jeu', 'puits', 'r2_ajuste']], on=['groupe', 'modele', 'jeu', 'puits'], how='left'); pp['r2_ajuste'] = pp.r2_ajuste.round(3)
    pp.insert(0, 'cle', pp.groupe + '-' + pp.modele + '-' + pp.jeu + '-' + pp.puits)
    ecrire('par_puits', pp, ['entrainer.py', 'diagnostics.py'], 'modelisation/resultats/predictions_<A|B|C>.csv')
    r = lire('residus')
    for g in ('A', 'C'):                                               # un seul puits : la ligne « tous » est la même
        d = r[r.groupe == g].copy(); d['puits'] = 'tous'; r = pd.concat([r, d])
    for c in ('biais', 'ecart_type', 'mediane', 'mae', 'q05', 'q95'):
        r[c] = r[c].round(1)
    for c in ('asymetrie', 'aplatissement', 'rho1', 'rho7', 'rapport_variance', 'rho_abs_pred', 'ddl_student'):
        r[c] = r[c].round(2)
    for c in ('part_1s', 'part_2s', 'part_3s', 'n_eff'):
        r[c] = r[c].round(0).astype(int)
    r.insert(0, 'cle', r.groupe + '-' + r.modele + '-' + r.jeu + '-' + r.puits)
    ecrire('residus', r.drop(columns=['aic_normale_moins_meilleure']), ['diagnostics.py'], 'modelisation/resultats/predictions_<A|B|C>.csv')
    t2 = lire('tests')
    for g in ('A', 'C'):
        d = t2[t2.groupe == g].copy(); d['puits'] = 'tous'; t2 = pd.concat([t2, d])
    t2['statistique'] = t2.statistique.round(2)
    t2['theme'] = t2.theme.map({'normalite': 'Résidus gaussiens', 'homoscedasticite': 'Dispersion constante', 'independance': 'Résidus indépendants', 'biais': 'Pas de biais'})
    t2['p_valeur'] = np.where(t2.test == 'anderson', np.where(t2.p > 0.1, 'supérieure à 0,05', np.where(t2.p > 0.01, 'entre 0,01 et 0,05', 'inférieure à 0,01')),
                              np.where(t2.p < 0.001, 'inférieure à 0,001', t2.p.map(lambda v: f'{v:.3f}'.replace('.', ','))))
    t2 = t2.drop(columns=['p']); t2.insert(0, 'cle', t2.groupe + '-' + t2.modele + '-' + t2.jeu + '-' + t2.puits + '-' + t2.test)
    ecrire('tests', t2, ['diagnostics.py'], 'modelisation/resultats/predictions_<A|B|C>.csv')
    ac = lire('autocorrelations')
    for g in ('A', 'C'):
        d = ac[ac.groupe == g].copy(); d['puits'] = 'tous'; ac = pd.concat([ac, d])
    ac['autocorrelation'] = ac.autocorrelation.round(3)
    ecrire('autocorrelations', ac, ['diagnostics.py'], 'modelisation/resultats/predictions_<A|B|C>.csv')
    cv = lire('couverture'); cv['demi_largeur'] = cv.demi_largeur.round(1); cv['couverture'] = cv.couverture.round(0).astype(int)
    cv.insert(0, 'cle', cv.groupe + '-' + cv.modele + '-' + cv.puits + '-' + cv.jeu + '-' + cv.niveau.astype(str))
    ecrire('couverture', cv, ['diagnostics.py'], 'modelisation/resultats/predictions_<A|B|C>.csv')

    # ------------------------------------------------------------------ prédictions jour par jour (test et marche avant) : un seul fichier CSV
    blocs = []
    for g, c in GROUPES.items():
        p = pd.read_csv(os.path.join(SORTIE, f'predictions_{g}.csv'), parse_dates=['Date']); p = p[p.jeu.isin(['test', 'avant'])].copy()
        idents = [x for x in p.columns if x not in INFOS]
        debut = p.groupby(['Well', 'fenetre', 'jeu']).Date.transform('min')
        p['distance'] = np.where(p.jeu == 'avant', (p.Date - debut).dt.days + 1, p.jours_frontiere)
        p = p.merge(k[k.groupe == g][['Well', 'Date'] + c['entrees']], on=['Well', 'Date'], how='left')
        out = pd.DataFrame(dict(groupe=g, puits=p.Well, date=p.Date.dt.strftime('%Y-%m-%d'), jeu=p.jeu, fenetre=p.fenetre, distance=p.distance.astype(int), whp=p.WHP_psig.round(1)))
        el = lire('eloignement'); el = el[el.groupe == g].assign(Date=lambda d: pd.to_datetime(d.Date))
        out['eloignement'] = p.merge(el, on=['Well', 'Date', 'jeu'], how='left').eloignement.round(2).to_numpy()
        for v in c['entrees']:
            out[v] = p[v].round(1)
        for i in idents:
            out[i] = p[i].round(1)
        blocs.append(out)
    pred = pd.concat(blocs, ignore_index=True)
    pred = pred[['groupe', 'puits', 'date', 'jeu', 'fenetre', 'distance', 'eloignement', 'whp', 'Pi_FLP', 'dP_ligne', 'DPp', 'BSW', 'Choke', 'Freq', 'Rate'] + idents]
    pred.to_csv(os.path.join(DEST, 'pred.csv'), index=False)
    print(f"{'pred (csv)':18s} {len(pred):6d} lignes  {os.path.getsize(os.path.join(DEST, 'pred.csv')) / 1024:7.0f} Ko")

    # ------------------------------------------------------------------ variables
    imp = lire('importance'); imp[['hausse_mae', 'ecart_type']] = imp[['hausse_mae', 'ecart_type']].round(1)
    ecrire('importance', imp.drop(columns=['mae_reference']), ['variables.py'], 'data/dataset et modelisation/resultats/reglages.csv')
    dep = lire('dependance'); dep['x'] = dep.x.round(1); dep['effet_whp'] = dep.effet_whp.round(1)
    ecrire('dependance', dep, ['variables.py'], 'data/dataset et modelisation/resultats/reglages.csv')
    ap = lire('apprentissage').groupby(['groupe', 'modele', 'part'], as_index=False).agg(journees=('journees', 'mean'), mae_val=('mae_val', 'mean'), mae_test=('mae_test', 'mean'))
    ap['journees'] = ap.journees.round(0).astype(int); ap[['mae_val', 'mae_test']] = ap[['mae_val', 'mae_test']].round(1); ap['part'] = (100 * ap.part).round(0).astype(int)
    ecrire('apprentissage', ap, ['variables.py'], 'data/dataset et modelisation/resultats/reglages.csv')
    co = lire('correlations'); co['rho'] = co.rho.round(2); co.insert(0, 'cle', co.groupe + '-' + co.a + '-' + co.b)
    ecrire('correlations', co, ['variables.py'], 'data/dataset : fichiers train')
    rd = lire('redondance'); rd['r2_par_les_autres'] = rd.r2_par_les_autres.round(2); rd['vif'] = rd.vif.round(1)
    rd.insert(0, 'cle', rd.groupe + '-' + rd.jeu_de_variables.map(slug) + '-' + rd.variable)
    ecrire('redondance', rd, ['variables.py'], 'data/dataset : fichiers train')

    # ------------------------------------------------------------------ preuves
    pr = lire('preuves')
    for c in ('mae', 'ecart', 'ecart_bas', 'ecart_haut'):
        pr[c] = pr[c].round(1)
    pr['lecture'] = np.where(pr.retenu, 'choix retenu', np.where(pr.ecart_bas > 0, 'fait pire que le choix retenu', np.where(pr.ecart_haut < 0, 'fait mieux que le choix retenu', 'écart non établi')))
    pr.insert(0, 'cle', pr.preuve + '.' + pr.perimetre.map(slug) + '.' + pr.option.map(slug) + '.' + pr.sonde + '.' + pr.jeu + '.' + pr.puits)
    assert pr.cle.is_unique
    ecrire('preuves', pr, ['preuves.py'], 'DB_ESP_wells.csv, data/dataset, data/DB_ESP_clean.csv')
    pa = lire('partitions')
    for c in ('mae', 'ecart', 'ecart_bas', 'ecart_haut'):
        pa[c] = pa[c].round(1)
    pa.insert(0, 'cle', pa.partition.str.replace(' | ', '_', regex=False).str.replace('+', '-', regex=False) + '.' + pa.sonde + '.' + pa.jeu + '.' + pa.puits)
    assert pa.cle.is_unique
    ecrire('partitions', pa, ['preuves.py'], 'data/dataset')
    je = lire('journees_ecartees'); je[['mae', 'mediane']] = je[['mae', 'mediane']].round(1); je['n'] = je.n.astype(int)
    je.insert(0, 'cle', je.groupe + '-' + je.puits + '-' + je.sonde + '-' + je.regle.map(slug))
    ecrire('journees_ecartees', je, ['preuves.py'], 'DB_ESP_wells.csv et data/dataset')
    iw = lire('installation_w03'); iw[['mae', 'mediane', 'biais']] = iw[['mae', 'mediane', 'biais']].round(1); iw.insert(0, 'cle', iw.sonde + '-' + iw.lecture.map(slug))
    ecrire('installation_w03', iw, ['preuves.py'], 'DB_ESP_wells.csv : W03 du 24 août 1993 au 20 mai 1994')
    rc = lire('recalage'); rc[['mae_sans', 'mae_recale']] = rc[['mae_sans', 'mae_recale']].round(1); rc.insert(0, 'cle', rc.groupe + '-' + rc.modele + '-' + rc.puits)
    ecrire('recalage', rc, ['preuves.py'], 'modelisation/resultats/predictions_<A|B|C>.csv')
    dc = pd.DataFrame(json.load(open(os.path.join(RACINE, 'data', 'dataset', 'analyse_decoupage.json')))['comparaison'])
    dc = dc[['decoupage', 'souple_val', 'souple_test', 'rigide_val', 'rigide_test', 'ecart_val_test']].round(1); dc['retenu'] = dc.decoupage == 'glissant 200 j'
    dc.insert(0, 'cle', dc.decoupage.map(slug))
    with open(os.path.join(DEST, 'decoupage.json'), 'w', encoding='utf-8') as f:
        rows = json.loads(dc.assign(retenu=np.where(dc.retenu, 'oui', 'non')).to_json(orient='records', force_ascii=False))
        code_dec = open(os.path.join(RACINE, 'data', 'dataset', 'analyse_decoupage.py'), encoding='utf-8').read()
        json.dump(dict(rows=rows, meta=[dict(label='analyse_decoupage.py', value=code_dec, type='code', lang='python'), dict(label='Entrée', value='DB_ESP_wells.csv')]), f, ensure_ascii=False, separators=(',', ':'))
    print('decoupage', len(dc))
    suite()


def arrondir(d, cols, n=1):
    d[cols] = d[cols].round(n); return d


def suite():
    """Comparaisons, surapprentissage, marche avant stricte et sur journées brutes, panne de jauge."""
    pred = 'modelisation/resultats/predictions_<A|B|C>.csv'
    # ------------------------------------------------------------------ comparaisons
    fe = arrondir(lire('fenetres'), ['mae', 'biais'])
    ecrire('fenetres', fe, ['comparaisons.py'], pred)
    rg = lire('rangs'); rg['valeur'] = rg.valeur.round(2); rg['rang'] = rg.rang.astype(int); rg.insert(0, 'cle', rg.groupe + '-' + rg.modele + '-' + rg.ordre.astype(str))
    ecrire('rangs', rg, ['comparaisons.py'], 'modelisation/resultats : metriques, residus, couverture, reglages')
    es = arrondir(lire('essais'), ['mae_val']); es = es.groupby(['groupe', 'modele', 'nom'], as_index=False, sort=False).apply(lambda d: pd.Series(dict(
        essais=int(len(d)), mae_retenu=d.mae_val[d.retenu == 'oui'].min(), reglage_retenu=d.reglages[d.retenu == 'oui'].iloc[0] or 'aucun réglage', mae_pire=d.mae_val.max(),
        reglage_pire=d.reglages[d.mae_val.idxmax()] or 'aucun réglage', mae_mediane=round(d.mae_val.median(), 1))))
    es['essais'] = es.essais.astype(int); es.insert(0, 'cle', es.groupe + '-' + es.modele); ecrire('essais', es, ['entrainer.py', 'comparaisons.py'], 'modelisation/resultats/reglages.csv')
    ro = arrondir(lire('robustesse'), ['mae', 'hausse']); ro.insert(0, 'cle', ro.groupe + '-' + ro.modele + '-' + ro.epreuve + '-' + ro.capteur + '-' + ro.niveau.astype(str))
    assert ro.cle.is_unique; ecrire('robustesse', ro, ['comparaisons.py'], 'data/dataset et modelisation/resultats/reglages.csv')
    # ------------------------------------------------------------------ surapprentissage
    su = lire('surapprentissage'); su['mae'] = su.mae.round(1); su['mae_min'] = su.mae_min.round(1); su['r2'] = su.r2.round(3); su['r2_net'] = su.r2_net.round(2)
    su['embargo'] = su.embargo.astype(int); su['n_appris'] = su.n_appris.fillna(0).astype(int)
    su.insert(0, 'cle', su.groupe + '-' + su.modele + '-' + su.epreuve.map(slug) + '-' + su.embargo.astype(str)); assert su.cle.is_unique
    ecrire('surapprentissage', su, ['surapprentissage.py'], 'data/dataset, modelisation/resultats : reglages, metriques')
    cx = lire('complexite'); cx['mae'] = cx.mae.round(1); cx['valeur'] = cx.valeur.astype(int).astype(str)
    cx.insert(0, 'cle', cx.groupe + '-' + cx.modele + '-' + cx.rang.astype(str) + '-' + cx.jeu.map(slug)); assert cx.cle.is_unique
    ecrire('complexite', cx, ['surapprentissage.py'], 'data/dataset, modelisation/resultats/reglages.csv')
    # ------------------------------------------------------------------ niveaux de WHP : pour dire une erreur en % (psi / WHP médiane du regroupement)
    med = pd.read_csv(os.path.join(RACINE, 'data', 'DB_ESP_clean.csv')).groupby('Well').WHP_psig.median()
    nv = [dict(cle=g, groupe=g, puits=' + '.join(c['puits']), whp_ref=round(float(np.mean([med[w] for w in c['puits']])), 1)) for g, c in GROUPES.items()]
    nv += [dict(cle=w, groupe=g, puits=w, whp_ref=round(float(med[w]), 1)) for g, c in GROUPES.items() for w in c['puits']]
    nv.append(dict(cle='W02-W05', groupe='', puits='W02 + W03 + W04 + W05', whp_ref=round(float(np.mean([med[w] for w in ('W02', 'W03', 'W04', 'W05')])), 1)))
    ecrire('niveaux', pd.DataFrame(nv), ['exporter.py'], 'data/DB_ESP_clean.csv')
    REF = {d['cle']: d['whp_ref'] for d in nv}
    # ------------------------------------------------------------------ chaque réglage essayé
    ed = lire('essais'); ed = ed[ed.essais > 1].copy(); ed['mae_val'] = ed.mae_val.round(2); ed['rang'] = ed.groupby(['groupe', 'modele']).mae_val.rank(method='first').astype(int)
    ed.insert(0, 'cle', ed.groupe + '-' + ed.modele + '-' + ed.reglages.map(slug)); assert ed.cle.is_unique
    ecrire('essais_detail', ed[['cle', 'groupe', 'modele', 'nom', 'reglages', 'mae_val', 'temps_s', 'retenu', 'rang']], ['entrainer.py'], 'data/dataset')
    # ------------------------------------------------------------------ les modèles deux à deux
    pa = arrondir(lire('paires'), ['mae_a', 'mae_b', 'ecart', 'ecart_bas', 'ecart_haut']); pa['part_a'] = pa.part_a.round(0).astype(int); pa['correlation'] = pa.correlation.round(2)
    pa.insert(0, 'cle', pa.groupe + '-' + pa.jeu + '-' + pa.a + '-' + pa.b); ecrire('paires', pa, ['comparaisons.py'], pred)
    # ------------------------------------------------------------------ marche avant stricte, marche avant sur journées brutes
    ms = lire('marche_stricte').drop(columns='ecart'); iv = lire('marche_stricte_intervalles'); nb = ms.groupby('groupe').journees.first()
    cp = iv[iv.modele == 'choix_passe']      # recette sans équivalent ordinaire : une seule note
    ms = pd.concat([ms, pd.DataFrame(dict(groupe=cp.groupe, modele='choix_passe', nom=cp.nom, journees=cp.groupe.map(nb), mae_stricte=cp.mae))], ignore_index=True)
    ms[['mae_ordinaire', 'mae_stricte']] = ms[['mae_ordinaire', 'mae_stricte']].round(1); ms[['r2_ordinaire', 'r2_stricte']] = ms[['r2_ordinaire', 'r2_stricte']].round(3)
    ms['ecart'] = (ms.mae_stricte - ms.mae_ordinaire).round(1); ms.insert(0, 'cle', ms.groupe + '-' + ms.modele); assert ms.cle.is_unique
    ms = ms.merge(iv[['groupe', 'modele', 'bas', 'haut']], on=['groupe', 'modele'], how='left')
    ms['ic_stricte'] = ['' if pd.isna(a_) else ('de ' + f'{a_:.1f} à {b_:.1f}' + f' ({100 * a_ / REF[g_]:.1f} à {100 * b_ / REF[g_]:.1f} %)').replace('.', ',') for a_, b_, g_ in zip(ms.bas, ms.haut, ms.groupe)]; ms[['bas', 'haut']] = ms[['bas', 'haut']].round(1)
    ecrire('marche_stricte', ms, ['marche_stricte.py', 'marche_stricte_suite.py'], 'data/dataset, modelisation/resultats/predictions_<A|B|C>.csv')
    mb = lire('marche_brute'); mb[['mae', 'mediane']] = mb[['mae', 'mediane']].round(1); mb['r2'] = mb.r2.round(3)
    mb.insert(0, 'cle', mb.groupe + '-' + mb.modele + '-' + mb.population.map(slug)); assert mb.cle.is_unique
    ecrire('marche_brute', mb, ['marche_brute.py'], 'DB_ESP_wells.csv, data/dataset, modelisation/resultats/reglages.csv')
    # ------------------------------------------------------------------ panne de jauge : ce que vaut le modèle quand la mesure manque
    strict = 'modelisation/resultats/marche_stricte_predictions_<A|B|C>.csv'
    bp = lire('bascule_pannes'); c1 = ['figee', 'physique', 'physique_habituel', 'modele', 'recale', 'recale_7j', 'recale_habituel']; bp[c1] = bp[c1].round(1)
    c2 = [c for c in bp.columns if 'plus_' in c]; bp[c2] = bp[c2].round(0).astype(int); bp.insert(0, 'cle', bp.groupe + '-' + bp.jours.astype(str)); assert bp.cle.is_unique
    ecrire('bascule_pannes', bp, ['marche_stricte.py', 'bascule.py'], strict)
    bd = lire('bascule_detection'); bd['fausses_alertes_par_an'] = bd.fausses_alertes_par_an.round(1); bd['non_detectee_28j'] = bd.non_detectee_28j.round(0).astype(int)
    bd['vue_28j'] = 100 - bd.non_detectee_28j; bd[['delai_median', 'delai_p90']] = bd[['delai_median', 'delai_p90']].round(0)
    bd.insert(0, 'cle', bd.groupe + '-' + bd.temoin.map(slug) + '-' + bd.seuil.astype(str) + '-' + bd.panne.map(slug)); assert bd.cle.is_unique
    ecrire('bascule_detection', bd, ['marche_stricte.py', 'bascule.py'], strict)
    # ------------------------------------------------------------------ RMSE et R² ajusté, puits par puits ; RMSE selon la façon de regrouper
    mc = lire('mesures_completes'); mc[['mae', 'rmse', 'biais']] = mc[['mae', 'rmse', 'biais']].round(1); mc[['r2', 'r2_ajuste']] = mc[['r2', 'r2_ajuste']].round(3)
    mc['ordre'] = mc.modele.map({i: n for n, i in enumerate(ORDRE)}); mc.insert(0, 'cle', mc.groupe + '-' + mc.modele + '-' + mc.jeu + '-' + mc.puits); assert mc.cle.is_unique
    ecrire('mesures_completes', mc, ['mesures_completes.py', 'entrainer.py', 'marche_stricte.py'], pred + ', ' + strict + ', modelisation/resultats/metriques.csv')
    rp = lire('regroupements'); c3 = ['mae', 'rmse', 'ecart_rmse', 'ecart_bas', 'ecart_haut']; rp[c3] = rp[c3].round(1); rp['r2'] = rp.r2.round(3)
    rp['lecture'] = np.where(rp.retenu, 'regroupement retenu', np.where((rp.ecart_bas == 0) & (rp.ecart_haut == 0), 'identique au regroupement retenu', np.where(rp.fenetres <= 2, 'trop peu de fenêtres pour conclure',
                    np.where(rp.ecart_bas > 0, 'fait pire que le regroupement retenu', np.where(rp.ecart_haut < 0, 'fait mieux que le regroupement retenu', 'écart non établi')))))
    rp.loc[rp.puits == 'tous_egal', 'lecture'] = ''
    rp.insert(0, 'cle', rp.partition.str.replace(' | ', '_', regex=False).str.replace('+', '-', regex=False) + '.' + rp.sonde + '.' + rp.jeu + '.' + rp.puits); assert rp.cle.is_unique
    ecrire('regroupements', rp.drop(columns='fenetres'), ['regroupements.py', 'preuves.py'], 'DB_ESP_wells.csv, data/dataset, data/DB_ESP_clean.csv')

if __name__ == '__main__':
    main()
