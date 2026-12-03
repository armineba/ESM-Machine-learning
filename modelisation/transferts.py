"""Renforcer un regroupement par un autre : ce que les puits d'un regroupement « donneur » apportent à un regroupement « cible ».

    python modelisation/transferts.py            # une dizaine de minutes sur 2 cœurs
    python modelisation/transferts.py --rapide   # marche avant allégée

Mêmes sondes à réglages fixes que preuves.py (rigide = ridge, souple = boosting par histogrammes), même mesure : test du
découpage glissant et marche avant, écart à « seul » (le regroupement cible sans aide) avec intervalle à 95 %.
En marche avant, le donneur ne fournit que ses journées antérieures à la fenêtre prédite.

Six façons d'aider, pour chaque couple donneur -> cible :
    fusion            les journées du donneur rejoignent l'apprentissage de la cible (même cible physique, mêmes entrées)
    fusion légère     idem, chaque journée du donneur pesant 0,2
    pentes propres    fusion où la cible garde une correction de pente à elle sur chaque entrée (sonde rigide seulement :
                      les arbres de la sonde souple séparent déjà les puits)
    donneur seul      le modèle du donneur tel quel ; la cible n'apporte que son niveau (une constante par installation)
    point de départ   le modèle de la cible n'apprend que ce que le modèle du donneur laisse (ses résidus)
    en entrée         l'avis du modèle du donneur devient une variable d'entrée du modèle de la cible
W01 n'a pas de Pd : il ne peut donner ni recevoir de journées dans la formule « colonne ». Comme donneur de B ou de C, son
modèle (perte de charge de la duse) est converti : colonne = (Pd − FLP) − duse, à une constante près.

Puits jamais vu : chaque puits est prédit par les autres, avec 30 journées de son historique pour tout bagage.

Sorties, dans modelisation/resultats/ : transferts.csv, transferts_historique.csv, puits_inconnu.csv
"""
import os, sys, time, warnings
import numpy as np, pandas as pd
from joblib import Parallel, delayed
from commun import GROUPES, SORTIE, Preparation, plis_marche_avant

from preuves import CIBLES, resume, sonde, table_etendue

warnings.filterwarnings('ignore')
RAPIDE = '--rapide' in sys.argv
FORMULES = {g: (c['entrees'], 'duse' if g == 'A' else 'colonne') for g, c in GROUPES.items()}
COUPLES = [('A', 'B'), ('A', 'C'), ('A', 'BC'), ('B', 'C'), ('B', 'A'), ('C', 'B'), ('C', 'A')]          # (cible, donneur)
METHODES = {'fusion': 'fusion', 'fusion_legere': 'fusion légère', 'pentes': 'fusion à pentes propres', 'donneur_seul': 'donneur seul', 'depart': 'point de départ', 'entree': 'en entrée'}
NOMS = {'A': 'W01', 'B': 'W02, W03, W05', 'C': 'W04', 'BC': 'W02 à W05'}
COMMUNES = ['Pi_FLP', 'BSW', 'Choke', 'Freq', 'Rate']


def ajuster(genre, X, y, w=None):
    m = sonde(genre, X.columns)
    return m.fit(X, y) if w is None else m.fit(X, y, **({'ridgecv__sample_weight': w} if genre == 'rigide' else {'sample_weight': w}))


def puits_de(d):
    return [w for g in d for w in GROUPES[g]['puits']]


def predire(g, d, methode, genre, trT, trD, te):
    """Erreur absolue sur la WHP des journées `te` de la cible g, aidée par le donneur d selon `methode`."""
    entrees, formule = FORMULES[g]; col, retour, signe = CIBLES[formule]
    if methode == 'seul' or len(trD) < 30:
        prep = Preparation(entrees, col).fit(trT); X = prep.X(trT)
        p = ajuster(genre, X, prep.y(trT)).predict(prep.X(te)) + prep.niveau_de(te)
    elif methode in ('fusion', 'fusion_legere', 'pentes'):
        tr = pd.concat([trT, trD]); prep = Preparation(entrees, col).fit(tr); X, Xte = prep.X(tr), prep.X(te)
        if methode == 'pentes':                       # pentes communes + correction de pente propre à la cible
            ici = np.r_[np.ones(len(trT)), np.zeros(len(trD))]
            for v in entrees:
                X['propre_' + v] = X[v].to_numpy() * ici; Xte['propre_' + v] = Xte[v].to_numpy()
        w = np.r_[np.ones(len(trT)), np.full(len(trD), .2)] if methode == 'fusion_legere' else None
        p = ajuster(genre, X, prep.y(tr), w).predict(Xte) + prep.niveau_de(te)
    else:
        # le modèle du donneur : dans la formule de la cible s'il en a la cible physique, sinon dans la sienne (W01)
        meme = d != 'A'; eD, fD = FORMULES[g] if meme else FORMULES['A']
        prepD = Preparation(eD, CIBLES[fD][0]).fit(trD); XD = prepD.X(trD); mD = ajuster(genre, XD, prepD.y(trD))
        avis = lambda z: mD.predict(prepD.X(z)) if meme else z.dP_ligne.to_numpy() - mD.predict(prepD.X(z))
        a_tr, a_te = avis(trT), avis(te)
        if methode == 'donneur_seul':
            niveau = (trT[col] - a_tr).groupby(trT.unite).median()
            p = te.unite.map(niveau).fillna(niveau.median()).to_numpy() + a_te
        elif methode == 'depart':
            tr2 = trT.assign(_reste=trT[col].to_numpy() - a_tr); prep = Preparation(entrees, '_reste').fit(tr2); X = prep.X(tr2)
            p = ajuster(genre, X, prep.y(tr2)).predict(prep.X(te)) + prep.niveau_de(te) + a_te
        else:
            tr2, te2 = trT.assign(avis=a_tr), te.assign(avis=a_te); prep = Preparation(entrees + ['avis'], col).fit(tr2); X = prep.X(tr2)
            p = ajuster(genre, X, prep.y(tr2)).predict(prep.X(te2)) + prep.niveau_de(te2)
    return np.abs(te[retour].to_numpy() + signe * p - te.WHP_psig.to_numpy())


def evaluer(K, g, d, methode, genre):
    col = CIBLES[FORMULES[g][1]][0]
    KT = K[K.groupe == g]; KT = KT[KT[col].notna()]
    KD = K[K.Well.isin(puits_de(d))] if d else K.iloc[:0]
    if methode in ('fusion', 'fusion_legere', 'pentes'):
        KD = KD[KD[col].notna()]
    e = pd.DataFrame(index=KT.index, columns=['test', 'avant'], dtype=float)
    te = KT[KT.jeu == 'test']; e.loc[te.index, 'test'] = predire(g, d, methode, genre, KT[KT.jeu == 'train'], KD[KD.jeu == 'train'], te)
    plis = plis_marche_avant(KT)
    for w, f, itr, ite in (plis[::4] if RAPIDE else plis):
        te = KT.loc[ite]; e.loc[ite, 'avant'] = predire(g, d, methode, genre, KT.loc[itr], KD[KD.Date < te.Date.min()], te)
    return (g, d, methode, genre), e


def puits_inconnu(K, w, formule, entrees, genre):
    """Le puits w prédit par les autres. Son niveau s'apprend sur les 30 premières journées de chaque installation ;
    la mesure porte sur les journées suivantes. Trois points de comparaison avec le même bagage de 30 journées."""
    col = CIBLES[formule][0]; K = K[K[col].notna()]
    autres, moi = K[K.Well != w], K[K.Well == w].sort_values('Date')
    prep = Preparation(entrees, col).fit(autres); avis = pd.Series(ajuster(genre, prep.X(autres), prep.y(autres)).predict(prep.X(moi)), index=moi.index)
    e = {m: [] for m in ('niveau seul', 'puits seul, 30 journées', 'autres puits + niveau', 'autres puits + 30 journées')}; rang = []
    for u, gu in moi.groupby('unite'):
        debut, suite = gu.iloc[:30], gu.iloc[30:]
        if len(suite) < 10:
            continue
        y = suite[col].to_numpy(); rang.append(np.arange(len(suite)))
        e['niveau seul'].append(np.abs(y - debut[col].median()))
        e['autres puits + niveau'].append(np.abs(y - ((debut[col] - avis[debut.index]).median() + avis[suite.index].to_numpy())))
        p1 = Preparation(entrees, col).fit(debut)
        e['puits seul, 30 journées'].append(np.abs(y - (ajuster(genre, p1.X(debut), p1.y(debut)).predict(p1.X(suite)) + p1.niveau_de(suite))))
        tr = pd.concat([autres, debut]); p2 = Preparation(entrees, col).fit(tr)
        e['autres puits + 30 journées'].append(np.abs(y - (ajuster(genre, p2.X(tr), p2.y(tr)).predict(p2.X(suite)) + p2.niveau_de(suite))))
    rang = np.concatenate(rang)
    return [dict(puits=w, formule=formule, sonde=genre, methode=m, journees=len(rang), mae=np.concatenate(v).mean(), mediane=np.median(np.concatenate(v)),
                 mae_100_jours=np.concatenate(v)[rang < 100].mean()) for m, v in e.items()]


def main():
    t0 = time.time(); T = table_etendue(); K = T[T.code == ''].copy(); K['unite'] = K.Well + '-' + K.installation.astype(str)
    taches = [(g, '', 'seul', s) for g in GROUPES for s in ('rigide', 'souple')]
    taches += [(g, d, m, s) for g, d in COUPLES for m in METHODES if not (d == 'A' and m in ('fusion', 'fusion_legere', 'pentes')) for s in ('rigide', 'souple')
               if not (m == 'pentes' and s == 'souple')]
    res = dict(Parallel(n_jobs=2)(delayed(evaluer)(K, *t) for t in taches))
    print(f'transferts faits ({len(taches)}) · {time.time() - t0:.0f} s', flush=True)
    lignes, hist = [], []
    for (g, d, m, s), e in res.items():
        ref = res[(g, '', 'seul', s)]
        for r in resume(T, e, None if m == 'seul' else ref):
            lect = 'seul' if m == 'seul' else 'aide' if r['ecart_haut'] < 0 else 'nuit' if r['ecart_bas'] > 0 else 'écart non établi'
            lignes.append(dict(cible=g, donneur=d, methode=METHODES.get(m, 'seul'), option='sans aide' if m == 'seul' else f'{NOMS[d]} · {METHODES[m]}',
                               retenu='oui' if m == 'seul' else 'non', sonde=s, lecture=lect, **r))
        if m == 'seul':
            continue
        # le gain selon l'historique dont dispose le puits cible avant la fenêtre prédite
        j = e.avant.dropna().index; D = T.loc[j, ['Well', 'fenetre', 'Date']].assign(aide=e.avant[j], seul=ref.avant[j])
        for (w, f), x in D.groupby(['Well', 'fenetre']):
            hist.append(dict(cible=g, donneur=d, methode=METHODES[m], sonde=s, puits=w, fenetre=int(f), debut=x.Date.min().date(),
                             historique=int(((K.Well == w) & (K.Date < x.Date.min())).sum()), journees=len(x), mae_seul=x.seul.mean(), mae_aide=x.aide.mean()))
    inconnu = []
    for s in ('rigide', 'souple'):
        for w in ('W01', 'W02', 'W03', 'W04', 'W05'):
            inconnu += puits_inconnu(K, w, 'duse', COMMUNES, s)
        for w in ('W02', 'W03', 'W04', 'W05'):
            inconnu += puits_inconnu(K, w, 'colonne', GROUPES['B']['entrees'], s)
    for nom_f, l in (('transferts', lignes), ('transferts_historique', hist), ('puits_inconnu', inconnu)):
        d = pd.DataFrame(l); d[d.select_dtypes('float').columns] = d.select_dtypes('float').round(3)
        d.to_csv(os.path.join(SORTIE, nom_f + '.csv'), index=False)
    print(f'terminé · {time.time() - t0:.0f} s')
    t = pd.DataFrame(lignes); t = t[t.puits == 'tous']
    print(t.pivot_table(index=['cible', 'option'], columns=['sonde', 'jeu'], values='mae', sort=False).round(1).to_string())
    print(pd.DataFrame(inconnu).pivot_table(index=['formule', 'puits'], columns=['sonde', 'methode'], values='mae', sort=False).round(1).to_string())


if __name__ == '__main__':
    main()
