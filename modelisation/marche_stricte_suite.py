"""Compléments de la marche avant stricte, calculés sur ses prédictions (quelques secondes).

    python modelisation/marche_stricte_suite.py      # après marche_stricte.py

1. Intervalle à 95 % de l'erreur de Huber, de la moyenne et de la médiane des quinze modèles, et de l'écart entre la
   moyenne des quinze et Huber (fenêtres entières retirées au sort, puits par puits, 10 000 tirages).
   Avec une recette de plus, « choix_passe » : à chaque fenêtre, le modèle seul le plus précis sur les prédictions
   strictes antérieures à son début (la moyenne des quinze tant que le passé compte moins de 60 journées). Elle dit ce
   que vaut le fait de choisir un modèle d'après la marche avant elle-même, sans regarder la suite.
2. Mémoire stricte. La prédiction du jour est corrigée par le résidu mesuré h jours plus tôt (même puits, même
   fenêtre) : corrigé = prédit + part × (mesuré − prédit, h jours plus tôt). Dans renforts.py, la part est apprise sur
   la validation, qui couvre tout l'historique. Ici elle ne voit que le passé :
       part apprise  : moindres carrés sur les paires de résidus antérieures au début de la fenêtre, bornée entre 0 et 1,
                       0,5 tant que le passé compte moins de 30 paires ;
       part fixe     : 1, rien n'est appris. Revient à : WHP mesurée h jours plus tôt + variation prédite depuis.
   Le repère honnête de cet usage n'est pas le modèle seul mais la recopie : la WHP mesurée h jours plus tôt, telle quelle.
   ecart_recopie : erreur du modèle recalé (part fixe) moins erreur de la recopie, avec son intervalle à 95 %.

Sorties, dans modelisation/resultats/ : marche_stricte_intervalles.csv, marche_stricte_memoire.csv
"""
import os
import numpy as np, pandas as pd
from commun import GROUPES, SORTIE, macro
from zoo import CATALOGUE, nom

QUINZE = list(CATALOGUE); RETARDS = (1, 2, 3, 5, 7, 14, 28); RNG = np.random.default_rng(0)
RECETTES = {'huber': 'Huber (robuste)', 'moyenne15': 'Moyenne des quinze modèles', 'mediane15': 'Médiane des quinze modèles', 'top3': 'Moyenne des 3 meilleurs de la validation',
            'choix_passe': 'Modèle seul le plus précis sur les tours déjà joués'}


def intervalle(P, a, reps=10000):
    """Erreur (chaque puits pèse autant) et son intervalle à 95 % : fenêtres entières retirées au sort, puits par puits."""
    obs, boots = [], []
    for _, i in P.groupby('Well').indices.items():
        fen, inv = np.unique(P.fenetre.to_numpy()[i], return_inverse=True)
        S, N = np.bincount(inv, a[i]), np.bincount(inv); t = RNG.integers(0, len(fen), (reps, len(fen)))
        obs.append(a[i].mean()); boots.append(S[t].sum(1) / N[t].sum(1))
    bt = np.mean(boots, axis=0)
    return float(np.mean(obs)), float(np.quantile(bt, .025)), float(np.quantile(bt, .975))


def r2(p, y):
    return 1 - float(((p - y) ** 2).sum()) / float(((y - y.mean()) ** 2).sum())


def avant(P, e, h):
    """Le résidu mesuré h jours plus tôt, même puits, même fenêtre."""
    a = P[['Well', 'fenetre', 'Date']].copy(); b = a.copy(); b['avant'] = e; b['Date'] = b.Date + pd.Timedelta(days=h)
    return a.merge(b, on=['Well', 'fenetre', 'Date'], how='left').avant.to_numpy()


def main():
    inter, mem = [], []
    for g in GROUPES:
        P = pd.read_csv(os.path.join(SORTIE, f'marche_stricte_predictions_{g}.csv'), parse_dates=['Date']).reset_index(drop=True)
        P['moyenne15'] = P[QUINZE].mean(axis=1); P['mediane15'] = P[QUINZE].median(axis=1); y = P.WHP_psig.to_numpy()
        # un modèle choisi d'après les tours déjà joués : à chaque fenêtre, le plus précis sur les prédictions antérieures à son début
        debut = P.groupby(['Well', 'fenetre']).Date.transform('min').to_numpy(); P['choix_passe'] = P['moyenne15']; choisis = []
        for (w, f), i in P.groupby(['Well', 'fenetre']).indices.items():
            passe = (P.Date.to_numpy() < debut[i[0]])
            if passe.sum() >= 60:
                m = min(QUINZE, key=lambda q: macro(np.abs(P[q].to_numpy()[passe] - y[passe]), P.Well[passe])); P.loc[i, 'choix_passe'] = P[m].to_numpy()[i]; choisis.append(m)
        print(g, 'modèle choisi d’après les tours passés :', pd.Series(choisis).value_counts().to_dict(), flush=True)
        A = {m: np.abs(P[m].to_numpy() - y) for m in RECETTES}
        for m, lib in RECETTES.items():
            mae, bas, haut = intervalle(P, A[m]); inter.append(dict(groupe=g, recette=m, nom=lib, mesure='erreur', valeur=mae, bas=bas, haut=haut))
        d, bas, haut = intervalle(P, A['moyenne15'] - A['huber'])
        inter.append(dict(groupe=g, recette='moyenne15-huber', nom='Moyenne des quinze moins Huber', mesure='écart', valeur=d, bas=bas, haut=haut))
        for m in QUINZE + ['moyenne15', 'mediane15']:
            p = P[m].to_numpy(); e = y - p
            for h in RETARDS:
                av = avant(P, e, h); ok = np.isfinite(av); part = np.full(len(P), np.nan)
                for (w, f), i in P.groupby(['Well', 'fenetre']).indices.items():
                    passe = ok & (P.Date.to_numpy() < debut[i[0]])
                    part[i] = float(np.clip((e[passe] * av[passe]).sum() / (av[passe] ** 2).sum(), 0, 1)) if passe.sum() >= 30 else 0.5
                s = ok; ys = y[s]; hier = avant(P, y, h)[s]
                appris, fixe = p[s] + part[s] * av[s], p[s] + av[s]
                d, bas, haut = intervalle(P[s].reset_index(drop=True), np.abs(fixe - ys) - np.abs(hier - ys))
                mem.append(dict(groupe=g, modele=m, nom=RECETTES.get(m) or nom(m), retard=h, journees=int(s.sum()), part_des_journees=100 * s.mean(), part_moyenne=float(part[s].mean()),
                                mae_sans=macro(np.abs(p[s] - ys), P.Well[s]), mae_part_apprise=macro(np.abs(appris - ys), P.Well[s]), mae_part_1=macro(np.abs(fixe - ys), P.Well[s]),
                                mae_recopie=macro(np.abs(hier - ys), P.Well[s]), ecart_recopie=d, ecart_bas=bas, ecart_haut=haut,
                                lecture='fait mieux que la recopie' if haut < 0 else 'fait moins bien que la recopie' if bas > 0 else 'écart non établi', r2_sans=r2(p[s], ys), r2_part_apprise=r2(appris, ys), r2_part_1=r2(fixe, ys), r2_recopie=r2(hier, ys)))
    for nomf, L in (('marche_stricte_intervalles.csv', inter), ('marche_stricte_memoire.csv', mem)):
        d = pd.DataFrame(L); d[d.select_dtypes('float').columns] = d.select_dtypes('float').round(3); d.to_csv(os.path.join(SORTIE, nomf), index=False)
        print(d[d.modele.isin(['huber', 'moyenne15'])].round(2).to_string(index=False) if 'modele' in d else d.round(2).to_string(index=False), flush=True)


if __name__ == '__main__':
    main()
