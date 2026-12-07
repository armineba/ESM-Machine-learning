"""Séries des trois scénarios de la cinématique (quelques secondes).

    python jumeau/cinematique/donnees.py      # écrit donnees.json et donnees.js à côté

Rien n'est rejoué de l'historique. La vraie WHP de chaque scénario est une trajectoire inventée (paliers, événements).
Deux choses seulement viennent des données réelles, pour que l'écran ne flatte pas le modèle :
    - l'erreur de Huber : une suite de résidus réels de la marche avant stricte, pour le même puits ;
    - l'erreur de la règle simple : la variation réelle de la perte de charge sur les mêmes journées.
La période réelle est choisie pour être ordinaire : celle dont les erreurs sont les plus proches des moyennes mesurées.
Les chiffres affichés à l'écran (« mesuré sur l'historique ») viennent de modelisation/resultats/bascule_*.csv.
"""
import json, os, sys
import numpy as np, pandas as pd

ICI = os.path.dirname(os.path.abspath(__file__))
MOD = os.environ.get('MODELISATION', os.path.join(ICI, '..', '..', 'modelisation'))
sys.path.insert(0, MOD)
from commun import GROUPES, SORTIE, charger          # noqa: E402

RNG = np.random.default_rng(7)
REF = {'A': 198.5, 'B': 271.5, 'C': 392.4}           # WHP médiane du regroupement, psi


def suites(g, w):
    """Résidus de Huber et perte de charge, jour par jour, par fenêtre de la marche avant stricte."""
    k = charger(); P = pd.read_csv(os.path.join(SORTIE, f'marche_stricte_predictions_{g}.csv'), parse_dates=['Date']); P = P[P.Well == w]
    P = P.merge(k[k.groupe == g][['Well', 'Date', GROUPES[g]['cible']]].rename(columns={GROUPES[g]['cible']: 'cible'}), on=['Well', 'Date'], how='left')
    for f, d in P.groupby('fenetre'):
        d = d.set_index('Date').sort_index(); j = pd.date_range(d.index[0], d.index[-1], freq='D')
        comble = lambda s: s.reindex(j).interpolate(limit=6, limit_area='inside').to_numpy()      # trous courts comblés, pour le tracé seulement
        yield comble(d.WHP_psig - d.huber), comble(d.cible)


def periode(g, w, avant, duree, cibles):
    """La tranche réelle de avant + duree jours sans trou dont les erreurs, aux délais donnés, sont les plus proches des cibles."""
    meilleur = None
    for e, c in suites(g, w):
        for t in range(avant, len(e) - duree):
            s = slice(t - avant + 1, t + duree + 1)
            if not (np.isfinite(e[s]).all() and np.isfinite(c[s]).all()): continue
            d = sum(p * (((abs(e[t + k] - e[t]) - m) / max(m, 1)) ** 2 + ((abs(c[t + k] - c[t]) - r) / max(r, 1)) ** 2) for k, m, r, p in cibles)
            if meilleur is None or d < meilleur[0]: meilleur = (d, e[s].copy(), c[s].copy())
    return meilleur[1], meilleur[2]


def marche(n, sigma=0.9, rho=0.85):
    x = np.zeros(n)
    for i in range(1, n): x[i] = rho * x[i - 1] + sigma * RNG.normal()
    return x


def palier(n, jour, saut, pente=1.5):
    return saut / (1 + np.exp(-(np.arange(n) - jour) / pente * 4))


def habituel(r, t):
    v = r[max(0, t - 21):t - 6]; return float(np.median(v)) if len(v) >= 7 else np.nan


def methode():
    """Ce que montre la partie « méthode » du film : regroupements, entrées, effectifs, réglages, notes des quinze modèles."""
    me = pd.read_csv(os.path.join(SORTIE, 'metriques.csv')); ms = pd.read_csv(os.path.join(SORTIE, 'marche_stricte.csv')); es = pd.read_csv(os.path.join(SORTIE, 'essais.csv'))
    pr = pd.read_csv(os.path.join(SORTIE, 'preuves.csv')); pr = pr[(pr.preuve == 'regroupement') & (pr.sonde == 'rigide') & (pr.jeu == 'test') & (pr.puits == 'tous')].set_index('retenu')
    noms = me[['modele', 'nom', 'famille']].drop_duplicates().set_index('modele'); tous = me[me.puits == 'tous']
    t = tous[tous.jeu == 'test'].set_index(['groupe', 'modele']).mae; n = tous[tous.modele == 'huber'].set_index(['groupe', 'jeu']).n; k = charger(); G = {}
    for g in 'ABC':
        s = ms[ms.groupe == g].set_index('modele').mae_stricte; o = ms[ms.groupe == g].set_index('modele').mae_ordinaire; c = GROUPES[g]['cible']
        # repère sans modèle, en régime à venir : la médiane passée de la cible, par puits et par installation
        P = pd.read_csv(os.path.join(SORTIE, f'marche_stricte_predictions_{g}.csv'), parse_dates=['Date']); d = k[k.groupe == g][['Well', 'Date', c, 'installation']]; P = P.merge(d, on=['Well', 'Date'], how='left'); e = []
        for (w, f), x in P.groupby(['Well', 'fenetre']):
            passe = d[(d.Well == w) & (d.Date < x.Date.min())]
            for i, y in x.groupby('installation'):
                q = passe[passe.installation == i]; e.append(pd.DataFrame({'Well': w, 'e': (y[c] - (q[c].median() if len(q) else passe[c].median())).abs()}))
        cst = float(pd.concat(e).groupby('Well').e.mean().mean())
        G[g] = dict(puits=GROUPES[g]['puits'], entrees=GROUPES[g]['entrees'], ref=REF[g], n={j: int(n[g, j]) for j in ('train', 'val', 'test')}, predites=int(ms[ms.groupe == g].journees.iloc[0]),
                    modeles=[dict(cle=m, test=round(float(t[g, m]), 1), stricte=round(float(s[m]), 1), ordinaire=round(float(o[m]), 1)) for m in s.sort_values().index],
                    constante=dict(test=round(float(t[g, 'constante']), 1), stricte=round(cst, 1)),
                    grille=[dict(reglages=r.reglages, mae=round(float(r.mae_val), 2), retenu=r.retenu == 'oui') for r in es[(es.groupe == g) & (es.modele == 'huber')].itertuples()])
    return dict(noms={m: [noms.nom[m], noms.famille[m]] for m in noms.index}, groupes=G, essais=int((es.groupe == 'B').sum()), lignes=9469, gardees=int(len(k)),
                regroupement=dict(retenu=round(float(pr.mae[True]), 1), par_puits=round(float(pr.mae[True] - pr.ecart[True]), 1), un_seul=round(float(pr.mae[False]), 1)))


def main():
    pan = pd.read_csv(os.path.join(SORTIE, 'bascule_pannes.csv')).set_index(['groupe', 'jours'])
    det = pd.read_csv(os.path.join(SORTIE, 'bascule_detection.csv')).set_index(['groupe', 'temoin', 'seuil', 'panne'])
    ms = pd.read_csv(os.path.join(SORTIE, 'marche_stricte.csv')).set_index(['groupe', 'modele'])
    pc = lambda v, g: round(100 * v / REF[g], 1)
    S = {}
    # ---- S1 : la jauge de W05 se tait pendant 21 jours ; deux ouvertures de duse pendant la panne
    av, du, ap = 12, 21, 5; n = av + du + ap
    e, c = periode('B', 'W05', av, du + ap, [(7, pan.recale['B', 7], pan.physique['B', 7], 1), (21, pan.recale['B', 21], pan.physique['B', 21], 3)])
    vraie = 313 + marche(n) + palier(n, av + 5, 9) + palier(n, av + 13, 5); t0 = av - 1; k = np.arange(n)
    panne = (k > t0) & (k <= t0 + du)
    S['s1'] = dict(puits='W05', jours=n, debut=av, fin=av + du, vraie=vraie, mesure=np.where(panne, np.nan, vraie + RNG.normal(0, .4, n)),
                   figee=np.where(panne, vraie[t0], np.nan), virtuel=np.where(panne, vraie - (e - e[t0]), np.nan), regle=np.where(panne, vraie + (c - c[t0]), np.nan),
                   evenements=[dict(jour=av + 5, texte='Ouverture de la duse'), dict(jour=av + 13, texte='Nouvelle ouverture')],
                   mesure_fige=float(pan.figee['B', 21]), mesure_virtuel=float(pan.recale['B', 21]), pc_fige=pc(pan.figee['B', 21], 'B'), pc_virtuel=pc(pan.recale['B', 21], 'B'))
    # ---- S2 : la jauge de W03 dérive de 5 psi par jour ; le témoin la voit
    av = 26; n = av + 16; seuil = 15; essais = []
    for e, c in suites('B', 'W03'):
        for t in range(av, len(e) - 16):
            s = slice(t - av, t + 16)
            if not np.isfinite(e[s]).all(): continue
            r = e[s].copy(); r[av:] += 5.0 * (np.arange(16) + 1); z = np.array([r[i] - habituel(r, i) for i in range(len(r))]); hors = np.abs(z) > seuil
            vu = next((i for i in range(av, len(r)) if hors[i] and hors[i - 1]), None); sain = not hors[:av][np.isfinite(z[:av])].any()
            if vu is not None and sain: essais.append((vu - av + 1, e[s].copy(), z))
    cible = int(det.delai_median['B', 'Huber', seuil, 'dérive 5 psi/j']); delai, e, z = next(x for x in essais if x[0] == cible)
    vraie = 160 + marche(n, .7) + 0.35 * np.arange(n); derive = np.where(np.arange(n) >= av, 5.0 * (np.arange(n) - av + 1), 0.0)
    temoin = vraie - (e - np.median(e[av - 21:av - 6]))
    S['s2'] = dict(puits='W03', jours=n, debut=av, vu=av + delai - 1, delai=delai, seuil=seuil, vraie=vraie, mesure=vraie + derive + RNG.normal(0, .4, n), ecart=z, temoin=temoin,
                   virtuel=np.where(np.arange(n) >= av + delai - 1, temoin, np.nan),
                   fausses_alertes=float(det.fausses_alertes_par_an['B', 'Huber', seuil, 'dérive 5 psi/j']))
    # ---- S3 : la jauge de W04 se tait pendant 100 jours ; fréquence, eau, duse
    av, du, ap = 10, 100, 4; n = av + du + ap
    e, c = periode('C', 'W04', av, du + ap, [(28, pan.recale['C', 28], pan.physique['C', 28], 1), (60, pan.recale['C', 60], pan.physique['C', 60], 1), (100, pan.recale['C', 100], pan.physique['C', 100], 5)])
    vraie = 392 + marche(n, 1.2) + palier(n, av + 18, 14) + palier(n, av + 52, 9) + palier(n, av + 84, 8, 6); t0 = av - 1; k = np.arange(n); panne = (k > t0) & (k <= t0 + du)
    S['s3'] = dict(puits='W04', jours=n, debut=av, fin=av + du, vraie=vraie, mesure=np.where(panne, np.nan, vraie + RNG.normal(0, .5, n)),
                   figee=np.where(panne, vraie[t0], np.nan), virtuel=np.where(panne, vraie - (e - e[t0]), np.nan), regle=np.where(panne, vraie + (c - c[t0]), np.nan),
                   evenements=[dict(jour=av + 18, texte='Hausse de fréquence'), dict(jour=av + 52, texte='Arrivée d’eau'), dict(jour=av + 84, texte='Réglage de duse')],
                   mesure_fige=float(pan.figee['C', 100]), mesure_regle=float(pan.physique['C', 100]), mesure_virtuel=float(pan.recale['C', 100]),
                   pc_fige=pc(pan.figee['C', 100], 'C'), pc_regle=pc(pan.physique['C', 100], 'C'), pc_virtuel=pc(pan.recale['C', 100], 'C'))
    for s in S.values():
        for a, v in s.items():
            if isinstance(v, np.ndarray): s[a] = [None if not np.isfinite(x) else round(float(x), 2) for x in v]
    brut = pd.read_csv(os.path.join(MOD, '..', 'data', 'DB_ESP_clean.csv')); brut['huile'] = brut.Rate * (1 - brut.BSW / 100); med = brut.groupby('Well')[['WHP_psig', 'huile']].median()
    modele = {g: dict(mae=round(float(ms.mae_stricte[g, 'huber']), 1), pc=pc(ms.mae_stricte[g, 'huber'], g), r2=round(float(ms.r2_stricte[g, 'huber']), 3)) for g in 'ABC'}
    out = dict(scenarios=S, modele=modele, puits={w: dict(whp=round(float(med.WHP_psig[w])), huile=int(round(med.huile[w], -1))) for w in med.index},
               sans_mesure=dict(B=[modele['B']['mae'], 29.5], C=[modele['C']['mae'], 60.4]), methode=methode())
    json.dump(out, open(os.path.join(ICI, 'donnees.json'), 'w'), ensure_ascii=False)
    open(os.path.join(ICI, 'donnees.js'), 'w').write('const DONNEES=' + json.dumps(out, ensure_ascii=False) + ';')
    for nom, s in S.items():
        fin = s.get('fin', s['jours']) - 1
        print(nom, s['puits'], s['jours'], 'jours |', {a: s[a][fin] for a in ('vraie', 'figee', 'regle', 'virtuel') if a in s and s[a][fin] is not None}, {a: v for a, v in s.items() if not isinstance(v, list)})
    print(modele, out['puits'])
    m = out['methode']; print({g: (v['n'], v['predites'], v['constante'], v['modeles'][0], [x['mae'] for x in v['grille']]) for g, v in m['groupes'].items()}, m['regroupement'], m['essais'], m['gardees'])


if __name__ == '__main__':
    main()
