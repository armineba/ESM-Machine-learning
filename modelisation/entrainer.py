"""Entraîne seize modèles et deux repères pour chacun des trois regroupements de puits.

    python modelisation/entrainer.py             # tout : une quinzaine de minutes sur 2 cœurs
    python modelisation/entrainer.py --rapide    # essai : quatre modèles, marche avant allégée

Protocole, identique pour tous les modèles :
  1. réglages choisis sur la VALIDATION (erreur absolue moyenne sur la WHP, chaque puits pesant autant) ;
  2. modèle appris sur l'apprentissage seul, mesuré sur le TEST du découpage glissant ;
  3. mêmes réglages rejoués en MARCHE AVANT : on apprend sur tout ce qui précède une fenêtre, on prédit la fenêtre.
     Rien n'est réglé sur la marche avant : c'est la mesure indépendante de la tenue dans le régime à venir.

Sorties, dans modelisation/resultats/ :
    predictions_<A|B|C>.csv   une ligne par journée évaluée (jeu = val, test ou avant), une colonne par modèle (WHP prédite)
    metriques.csv             erreurs par regroupement, modèle, jeu (train, val, test, avant) et puits
    reglages.csv              réglages retenus, erreur de validation de chaque réglage essayé, temps de calcul
"""
import json, os, sys, time, warnings
import numpy as np, pandas as pd
from joblib import Parallel, delayed
from commun import GROUPES, SORTIE, Preparation, charger, macro, mesures, plis_marche_avant, vers_whp
from zoo import CATALOGUE, ORDRE, fabriquer, famille, nom, reglages_possibles

warnings.filterwarnings('ignore')
RAPIDE = '--rapide' in sys.argv
MODELES = ['ridge', 'splines', 'hgb', 'knn'] if RAPIDE else list(CATALOGUE)


def voisin(tr, te, cible, niveau):
    """Repère sans modèle : la cible physique du jour d'apprentissage le plus proche, même puits et même installation."""
    p = pd.Series(np.asarray(niveau, float), index=te.index)
    for u, gt in te.groupby('unite'):
        a = tr[tr.unite == u].sort_values('Date')
        if len(a) == 0:
            continue
        ja = a.Date.values.astype('datetime64[D]').astype(int); jt = gt.Date.values.astype('datetime64[D]').astype(int)
        i = np.searchsorted(ja, jt); g = np.clip(i - 1, 0, len(ja) - 1); d = np.clip(i, 0, len(ja) - 1)
        proche = np.where(np.abs(jt - ja[g]) <= np.abs(ja[d] - jt), g, d)
        p.loc[gt.index] = a[cible].to_numpy()[proche]
    return p.to_numpy()


def regler(g, ident, tr, va, te):
    """Essaie chaque réglage sur la validation, garde le meilleur, rend ses prédictions (WHP) sur train, val et test."""
    c = GROUPES[g]; prep = Preparation(c['entrees'], c['cible']).fit(tr)
    Xtr, ytr, Xva, Xte = prep.X(tr), prep.y(tr), prep.X(va), prep.X(te)
    essais, meilleur = [], None
    for r in reglages_possibles(ident):
        t0 = time.time()
        try:
            m = fabriquer(ident, Xtr.columns, r).fit(Xtr, ytr)
            pva = vers_whp(g, va, m.predict(Xva) + prep.niveau_de(va))
            err = macro(np.abs(pva - va.WHP_psig.to_numpy()), va.Well)
        except Exception as ex:                                   # un réglage qui échoue est noté et écarté
            essais.append(dict(reglages=json.dumps(r, default=str), mae_val=None, echec=str(ex)[:120])); continue
        dt = time.time() - t0
        essais.append(dict(reglages=json.dumps(r, default=str), mae_val=round(err, 3), temps_s=round(dt, 2)))
        if meilleur is None or err < meilleur['err'] - 1e-9:
            meilleur = dict(err=err, r=r, m=m, pva=pva, temps=dt)
    m = meilleur['m']; t0 = time.time()
    pte = vers_whp(g, te, m.predict(Xte) + prep.niveau_de(te)); t_pred = (time.time() - t0) / max(len(te), 1) * 1000
    ptr = vers_whp(g, tr, m.predict(Xtr) + prep.niveau_de(tr))
    return dict(ident=ident, reglages=meilleur['r'], essais=essais, temps_fit=meilleur['temps'], temps_pred=t_pred,
                train=ptr, val=meilleur['pva'], test=pte)


def marche_avant(g, ident, reglages, kg, plis):
    """Rejoue le modèle, réglages figés, sur chaque pli de la marche avant. Rend la WHP prédite, indexée comme kg."""
    c = GROUPES[g]; sortie = pd.Series(np.nan, index=kg.index)
    for w, f, itr, ite in plis:
        tr, te = kg.loc[itr], kg.loc[ite]
        prep = Preparation(c['entrees'], c['cible']).fit(tr)
        if ident == 'constante':
            p = prep.niveau_de(te)
        elif ident == 'voisin':
            p = voisin(tr, te, c['cible'], prep.niveau_de(te))
        else:
            try:
                Xtr = prep.X(tr)
                p = fabriquer(ident, Xtr.columns, reglages).fit(Xtr, prep.y(tr)).predict(prep.X(te)) + prep.niveau_de(te)
            except Exception:
                p = prep.niveau_de(te)
        sortie.loc[ite] = vers_whp(g, te, p)
    return ident, sortie


def lignes_mesures(g, ident, jeu, d, pred):
    c = GROUPES[g]; lignes = []
    cp = c['signe'] * (np.asarray(pred) - d[c['retour']].to_numpy())           # la cible physique prédite
    for w in list(c['puits']) + ['tous']:
        m = np.ones(len(d), bool) if w == 'tous' else (d.Well == w).to_numpy()
        if m.sum() == 0:
            continue
        r = mesures(d.WHP_psig.to_numpy()[m], np.asarray(pred)[m], d[c['cible']].to_numpy()[m], cp[m])
        r['mae_jours'] = r['mae']
        if w == 'tous':                                                        # chaque puits pèse autant
            r['mae'] = macro(np.abs(np.asarray(pred) - d.WHP_psig.to_numpy()), d.Well)
        lignes.append(dict(groupe=g, modele=ident, nom=nom(ident), famille=famille(ident), jeu=jeu, puits=w, **r))
    return lignes


def main():
    t0 = time.time(); os.makedirs(SORTIE, exist_ok=True)
    k = charger(); metriques, reglages = [], []
    for g, c in GROUPES.items():
        kg = k[k.groupe == g]; tr, va, te = (kg[kg.jeu == j] for j in ('train', 'val', 'test'))
        prep = Preparation(c['entrees'], c['cible']).fit(tr)
        # 1. réglage sur la validation
        res = Parallel(n_jobs=2)(delayed(regler)(g, i, tr, va, te) for i in MODELES)
        pred = {r['ident']: r for r in res}
        pred['constante'] = dict(ident='constante', reglages={}, essais=[], temps_fit=0, temps_pred=0,
                                 **{j: vers_whp(g, d, prep.niveau_de(d)) for j, d in (('train', tr), ('val', va), ('test', te))})
        pred['voisin'] = dict(ident='voisin', reglages={}, essais=[], temps_fit=0, temps_pred=0, train=tr.WHP_psig.to_numpy(),
                              **{j: vers_whp(g, d, voisin(tr, d, c['cible'], prep.niveau_de(d))) for j, d in (('val', va), ('test', te))})
        val_de = {i: macro(np.abs(pred[i]['val'] - va.WHP_psig.to_numpy()), va.Well) for i in pred}
        # mélange : moyenne du meilleur modèle linéaire et du meilleur modèle à arbres, choisis sur la validation
        membres = [min((i for i in MODELES if famille(i) == f), key=val_de.get) for f in ('linéaire', 'arbres') if any(famille(i) == f for i in MODELES)]
        pred['melange'] = dict(ident='melange', reglages=dict(membres=membres), essais=[], temps_fit=sum(pred[i]['temps_fit'] for i in membres),
                               temps_pred=sum(pred[i]['temps_pred'] for i in membres),
                               **{j: np.mean([pred[i][j] for i in membres], axis=0) for j in ('train', 'val', 'test')})
        val_de['melange'] = macro(np.abs(pred['melange']['val'] - va.WHP_psig.to_numpy()), va.Well)
        print(f'{g} réglages faits · {time.time() - t0:.0f} s', flush=True)
        # 2. marche avant, réglages figés
        plis = plis_marche_avant(kg)
        if RAPIDE:
            plis = plis[::4]
        ma = dict(Parallel(n_jobs=2)(delayed(marche_avant)(g, i, pred[i]['reglages'], kg, plis) for i in ['constante', 'voisin'] + MODELES))
        ma['melange'] = pd.concat([ma[i] for i in membres], axis=1).mean(axis=1)
        evalues = ma['constante'].notna()
        print(f'{g} marche avant faite ({len(plis)} plis, {int(evalues.sum())} journées) · {time.time() - t0:.0f} s', flush=True)
        # 3. sorties
        idents = [i for i in ORDRE if i in pred]
        base = ['Well', 'Date', 'installation', 'fenetre', 'jours_frontiere', 'WHP_psig']
        blocs = []
        for j, d in (('val', va), ('test', te)):
            b = d[base].copy(); b.insert(2, 'jeu', j)
            for i in idents:
                b[i] = np.round(pred[i][j], 2)
            blocs.append(b)
        b = kg.loc[evalues, base].copy(); b.insert(2, 'jeu', 'avant')
        for i in idents:
            b[i] = np.round(ma[i][evalues].to_numpy(), 2)
        blocs.append(b)
        pd.concat(blocs, ignore_index=True).to_csv(os.path.join(SORTIE, f'predictions_{g}.csv'), index=False)
        for i in idents:
            for j, d in (('train', tr), ('val', va), ('test', te)):
                metriques += lignes_mesures(g, i, j, d, pred[i][j])
            metriques += lignes_mesures(g, i, 'avant', kg[evalues], ma[i][evalues].to_numpy())
            reglages.append(dict(groupe=g, modele=i, nom=nom(i), famille=famille(i), reglages=json.dumps(pred[i]['reglages'], default=str, ensure_ascii=False),
                                 mae_val=round(val_de[i], 3), essais=len(pred[i]['essais']), temps_fit_s=round(pred[i]['temps_fit'], 3),
                                 temps_pred_ms=round(pred[i]['temps_pred'], 4), detail_essais=json.dumps(pred[i]['essais'], ensure_ascii=False)))
    m = pd.DataFrame(metriques)
    for col in m.columns:
        if m[col].dtype == float:
            m[col] = m[col].round(3)
    m.to_csv(os.path.join(SORTIE, 'metriques.csv'), index=False)
    pd.DataFrame(reglages).to_csv(os.path.join(SORTIE, 'reglages.csv'), index=False)
    print(f'terminé · {time.time() - t0:.0f} s')
    t = m[(m.puits == 'tous')].pivot_table(index=['groupe', 'modele'], columns='jeu', values='mae', sort=False)[['train', 'val', 'test', 'avant']]
    print(t.round(1).to_string())


if __name__ == '__main__':
    main()
