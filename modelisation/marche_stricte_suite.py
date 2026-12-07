"""Compléments de la marche avant stricte, calculés sur ses prédictions (quelques secondes).

    python modelisation/marche_stricte_suite.py      # après marche_stricte.py

1. Intervalle à 95 % de l'erreur de chacun des quinze modèles (fenêtres entières retirées au sort, puits par puits,
   10 000 tirages).
2. Faut-il choisir le modèle d'après ses notes ? « choix_passe » : à chaque fenêtre, on prend le modèle le plus précis
   sur les prédictions strictes antérieures à son début (Huber tant que le passé compte moins de 60 journées).
   C'est ce que vaudrait le fait de suivre « le meilleur du moment », sans jamais regarder la suite.

Sortie, dans modelisation/resultats/ : marche_stricte_intervalles.csv
"""
import os
import numpy as np, pandas as pd
from commun import GROUPES, SORTIE, macro
from zoo import CATALOGUE, nom

QUINZE = list(CATALOGUE); RNG = np.random.default_rng(0)


def intervalle(P, a, reps=10000):
    """Erreur (chaque puits pèse autant) et son intervalle à 95 % : fenêtres entières retirées au sort, puits par puits."""
    obs, boots = [], []
    for _, i in P.groupby('Well').indices.items():
        fen, inv = np.unique(P.fenetre.to_numpy()[i], return_inverse=True)
        S, N = np.bincount(inv, a[i]), np.bincount(inv); t = RNG.integers(0, len(fen), (reps, len(fen)))
        obs.append(a[i].mean()); boots.append(S[t].sum(1) / N[t].sum(1))
    bt = np.mean(boots, axis=0)
    return float(np.mean(obs)), float(np.quantile(bt, .025)), float(np.quantile(bt, .975))


def main():
    inter = []
    for g in GROUPES:
        P = pd.read_csv(os.path.join(SORTIE, f'marche_stricte_predictions_{g}.csv'), parse_dates=['Date']).reset_index(drop=True); y = P.WHP_psig.to_numpy()
        debut = P.groupby(['Well', 'fenetre']).Date.transform('min').to_numpy(); P['choix_passe'] = P['huber']; choisis = []
        for (w, f), i in P.groupby(['Well', 'fenetre']).indices.items():
            passe = (P.Date.to_numpy() < debut[i[0]])
            if passe.sum() >= 60:
                m = min(QUINZE, key=lambda q: macro(np.abs(P[q].to_numpy()[passe] - y[passe]), P.Well[passe])); P.loc[i, 'choix_passe'] = P[m].to_numpy()[i]; choisis.append(m)
        print(g, 'modèle choisi d’après les tours passés :', pd.Series(choisis).value_counts().to_dict(), flush=True)
        for m in QUINZE + ['choix_passe']:
            mae, bas, haut = intervalle(P, np.abs(P[m].to_numpy() - y))
            inter.append(dict(groupe=g, modele=m, nom='Modèle le plus précis sur les tours déjà joués' if m == 'choix_passe' else nom(m), mae=mae, bas=bas, haut=haut))
    d = pd.DataFrame(inter); d[d.select_dtypes('float').columns] = d.select_dtypes('float').round(3); d.to_csv(os.path.join(SORTIE, 'marche_stricte_intervalles.csv'), index=False)
    print(d.round(1).to_string(index=False), flush=True)


if __name__ == '__main__':
    main()
