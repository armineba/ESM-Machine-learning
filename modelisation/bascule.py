"""Chiffres de la bascule jauge → modèle, pour le protocole du jumeau numérique (quelques secondes).

    python modelisation/bascule.py      # après marche_stricte.py

Tout est mesuré sur les prédictions de Huber en marche avant stricte : chaque journée est prédite par un modèle
qui n'a vu ni cette journée ni les suivantes. Aucun assemblage, aucun transfert entre regroupements.

1. bascule_pannes.csv : la jauge tombe en panne un jour J ; erreur sur la WHP k jours plus tard selon ce qu'on affiche
       figée    : la dernière WHP mesurée, gardée telle quelle ;
       physique : la dernière perte de charge connue, gardée telle quelle, et les autres jauges du jour
                  (WHP = Pd − dernière perte de colonne pour B et C, WHP = FLP + dernière perte à la duse pour A).
                  Aucun apprentissage : c'est le repère honnête de ce qu'on sait faire sans modèle ;
       physique_habituel : la même règle, avec la médiane des pertes de charge de J−21 à J−7 ;
       modele   : Huber seul ;
       recale   : Huber + l'écart constaté le jour J (dernière mesure + variation prédite depuis).
       recale_7j       : Huber + la médiane des écarts des 7 dernières journées (J comprise) ;
       recale_habituel : Huber + l'écart habituel de la règle de doute (médiane de J−21 à J−7), à l'abri d'une dérive récente.
   Avec la part des journées où la valeur figée s'écarte de plus de 25 et de 50 psi de la vraie WHP.
2. bascule_detection.csv : la règle de doute, avec deux témoins : Huber, ou la règle physique sans apprentissage.
   écart = mesure − témoin − écart habituel (médiane des journées J−21 à J−7).
   Doute si |écart| dépasse le seuil deux jours de suite. Pour chaque seuil : fausses alertes sur une jauge saine
   (épisodes par an), et délai de détection d'une jauge figée, d'une dérive de 2 psi/j et de 5 psi/j injectées
   à des dates tirées dans l'historique (médiane, 9e décile, part non détectée en 28 jours).
3. bascule_residus.csv : ce qu'il faut pour générer une erreur de modèle réaliste (écart-type, mémoire d'un jour
   à l'autre, quantiles de la variation sur 1, 7 et 28 jours), et le débit d'huile médian par puits.
"""
import os
import numpy as np, pandas as pd
from commun import GROUPES, RACINE, SORTIE, charger, macro

RETARDS = (1, 2, 3, 5, 7, 10, 14, 21, 28, 60, 100, 150); SEUILS = (10, 15, 20, 25, 30, 40); RNG = np.random.default_rng(0)


def blocs(P):
    """Chaque fenêtre de chaque puits, sur un calendrier journalier complet (NaN les jours absents)."""
    for (w, f), d in P.groupby(['Well', 'fenetre']):
        d = d.set_index('Date').sort_index(); j = pd.date_range(d.index[0], d.index[-1], freq='D')
        yield w, f, d.WHP_psig.reindex(j).to_numpy(), d.huber.reindex(j).to_numpy(), d.cible.reindex(j).to_numpy()


def habituel(r):
    """Écart habituel entre mesure et modèle : médiane des journées J−21 à J−7 (au moins 7 valeurs)."""
    b = np.full(len(r), np.nan)
    for t in range(14, len(r)):
        v = r[max(0, t - 21):t - 6]; v = v[np.isfinite(v)]
        if len(v) >= 7: b[t] = np.median(v)
    return b


def recent(r):
    """Médiane des 7 dernières journées, celle du jour comprise (au moins 4 valeurs)."""
    b = np.full(len(r), np.nan)
    for t in range(len(r)):
        v = r[max(0, t - 6):t + 1]; v = v[np.isfinite(v)]
        if len(v) >= 4: b[t] = np.median(v)
    return b


def premier(z, seuil, t0):
    """Premier jour, après t0, où |z| dépasse le seuil deux jours de suite ; NaN sinon."""
    d = np.abs(z[t0 + 1:]) > seuil; k = np.flatnonzero(d[1:] & d[:-1])
    return float(k[0] + 2) if len(k) else np.nan


def main():
    pannes, detection, residus = [], [], []; k0 = charger()
    for g in GROUPES:
        P = pd.read_csv(os.path.join(SORTIE, f'marche_stricte_predictions_{g}.csv'), parse_dates=['Date'])
        P = P.merge(k0[k0.groupe == g][['Well', 'Date', GROUPES[g]['cible']]].rename(columns={GROUPES[g]['cible']: 'cible'}), on=['Well', 'Date'], how='left')
        # 1. erreur k jours après la panne
        L = []
        for w, f, y, p, c in blocs(P):
            e = y - p; hab = habituel(e); rec = recent(e); habc = habituel(c)
            for k in RETARDS:
                if len(y) <= k: continue
                ok = np.isfinite(y[k:]) & np.isfinite(y[:-k]) & np.isfinite(p[k:]) & np.isfinite(p[:-k]) & np.isfinite(c[k:]) & np.isfinite(c[:-k])
                L.append(pd.DataFrame(dict(Well=w, k=k, figee=np.abs(y[k:] - y[:-k])[ok], physique=np.abs(c[k:] - c[:-k])[ok], physique_habituel=np.abs(c[k:] - habc[:-k])[ok],
                                           modele=np.abs(e[k:])[ok], recale=np.abs(e[k:] - e[:-k])[ok], recale_7j=np.abs(e[k:] - rec[:-k])[ok], recale_habituel=np.abs(e[k:] - hab[:-k])[ok])))
        L = pd.concat(L, ignore_index=True)
        for k, d in L.groupby('k'):
            pannes.append(dict(groupe=g, jours=k, journees=len(d), figee=macro(d.figee.to_numpy(), d.Well), physique=macro(d.physique.to_numpy(), d.Well),
                               physique_habituel=macro(d.physique_habituel.dropna().to_numpy(), d.Well[d.physique_habituel.notna()]),
                               physique_plus_25=100 * macro((d.physique > 25).to_numpy().astype(float), d.Well),
                               modele=macro(d.modele.to_numpy(), d.Well), recale=macro(d.recale.to_numpy(), d.Well),
                               recale_7j=macro(d.recale_7j.dropna().to_numpy(), d.Well[d.recale_7j.notna()]), recale_habituel=macro(d.recale_habituel.dropna().to_numpy(), d.Well[d.recale_habituel.notna()]),
                               figee_plus_25=100 * macro((d.figee > 25).to_numpy().astype(float), d.Well), recale_plus_25=100 * macro((d.recale > 25).to_numpy().astype(float), d.Well),
                               figee_plus_50=100 * macro((d.figee > 50).to_numpy().astype(float), d.Well), recale_plus_50=100 * macro((d.recale > 50).to_numpy().astype(float), d.Well),
                               habituel_plus_25=100 * macro((d.recale_habituel.dropna() > 25).to_numpy().astype(float), d.Well[d.recale_habituel.notna()]),
                               modele_plus_25=100 * macro((d.modele > 25).to_numpy().astype(float), d.Well)))
        # 2. règle de doute : fausses alertes et délais, avec deux témoins (Huber, ou la règle physique sans apprentissage)
        sg = GROUPES[g]['signe']; PANNES = ('figée', 'dérive 2 psi/j', 'dérive 5 psi/j')
        for temoin in ('Huber', 'règle physique'):
            saines, jours, delais = {s: 0 for s in SEUILS}, 0, {(s, c): [] for s in SEUILS for c in PANNES}; tirage = np.random.default_rng(1)
            for w, f, y, p, cb in blocs(P):
                r = y - p if temoin == 'Huber' else sg * cb          # mesure moins ce que dit le témoin, à une constante près
                b = habituel(r); z = r - b; jours += int(np.isfinite(z).sum())
                for s in SEUILS:
                    d = np.abs(z) > s; a = d[1:] & d[:-1]; saines[s] += int((a[1:] & ~a[:-1]).sum() + a[0])       # épisodes
                cand = [t for t in range(21, len(y) - 29) if np.isfinite(b[t]) and np.isfinite(y[t])]
                for t0 in tirage.choice(cand, size=min(12, len(cand)), replace=False) if cand else []:
                    fin = t0 + 29
                    zf = (y[t0] - (y[t0:fin] - r[t0:fin])) - b[t0]       # jauge figée : la mesure reste à y[t0] ; ce que dit le témoin (y − r) continue de bouger
                    for c, v in (('dérive 2 psi/j', 2.0), ('dérive 5 psi/j', 5.0)):
                        rd = r.copy(); rd[t0:] = r[t0:] + v * np.arange(len(r) - t0); zd = rd - habituel(rd)
                        for s in SEUILS: delais[(s, c)].append(premier(zd[:fin], s, t0 - 1))
                    for s in SEUILS: delais[(s, 'figée')].append(premier(zf, s, 0))
            for s in SEUILS:
                for c in PANNES:
                    d = np.array(delais[(s, c)]); vu = d[np.isfinite(d)]
                    detection.append(dict(groupe=g, temoin=temoin, seuil=s, panne=c, essais=len(d), fausses_alertes_par_an=365 * saines[s] / jours, delai_median=float(np.median(vu)) if len(vu) else np.nan,
                                          delai_p90=float(np.quantile(vu, .9)) if len(vu) else np.nan, non_detectee_28j=100 * float(np.isnan(d).mean())))
        # 3. de quoi générer une erreur de modèle réaliste
        for w in sorted(P.Well.unique()):
            E, D1, D7, D28 = [], [], [], []
            for ww, f, y, p, _ in blocs(P[P.Well == w]):
                e = y - p; E.append(e)
                for k, D in ((1, D1), (7, D7), (28, D28)):
                    if len(e) > k: D.append(e[k:] - e[:-k])
            e = np.concatenate(E); d1, d7, d28 = (np.concatenate(D) if D else np.array([np.nan]) for D in (D1, D7, D28)); ok = np.isfinite(e[1:]) & np.isfinite(e[:-1])
            q = lambda d, a: float(np.nanquantile(np.abs(d), a))
            residus.append(dict(groupe=g, puits=w, journees=int(np.isfinite(e).sum()), biais=float(np.nanmean(e)), ecart_type=float(np.nanstd(e)), memoire_1j=float(np.corrcoef(e[1:][ok], e[:-1][ok])[0, 1]),
                                var_1j_mediane=q(d1, .5), var_1j_p95=q(d1, .95), var_1j_p99=q(d1, .99), var_7j_mediane=q(d7, .5), var_7j_p95=q(d7, .95), var_28j_mediane=q(d28, .5), var_28j_p95=q(d28, .95)))
    brut = pd.read_csv(os.path.join(RACINE, 'data', 'DB_ESP_clean.csv')); brut['huile'] = brut.Rate * (1 - brut.BSW / 100)
    med = brut.groupby('Well')[['Rate', 'huile', 'WHP_psig']].median()
    R = pd.DataFrame(residus); R['liquide_bbl_j'] = R.puits.map(med.Rate); R['huile_bbl_j'] = R.puits.map(med.huile); R['whp_mediane'] = R.puits.map(med.WHP_psig)
    for nom, d in (('bascule_pannes.csv', pd.DataFrame(pannes)), ('bascule_detection.csv', pd.DataFrame(detection)), ('bascule_residus.csv', R)):
        d[d.select_dtypes('float').columns] = d.select_dtypes('float').round(3); d.to_csv(os.path.join(SORTIE, nom), index=False)
        print(nom); print(d.to_string(index=False), flush=True)


if __name__ == '__main__':
    main()
