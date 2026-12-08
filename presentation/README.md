# Présentation du projet (PowerPoint)

18 diapositives en anglais, pour 15 à 20 minutes, construites sur le modèle de l'école. Le fil directeur tient en six étapes, rappelées en haut de chaque diapositive :
le problème et les données, le nettoyage, la physique et le regroupement des puits, la façon de juger, les modèles et leurs résultats, l'usage et les limites.

```bash
python presentation/donnees_ppt.py        # rassemble chiffres et séries dans donnees_ppt.json, depuis data/ et modelisation/resultats/
python presentation/construire_ppt.py     # écrit « ESP wellhead pressure - ML project.pptx »
```

| Fichier | Rôle |
|---|---|
| `donnees_ppt.py` | tous les chiffres du PowerPoint viennent de là ; aucun n'est tapé à la main dans les diapositives, sauf ceux repris tels quels des README |
| `outils_pptx.py` | cartes, pastilles, textes, graphiques natifs et tableaux dans le style du modèle |
| `construire_ppt.py` | les 18 diapositives et leurs notes d'orateur |
| `film_cinq.jpg` | image tirée de la cinématique (décor inventé), pour la dernière diapositive |

Le modèle de l'école (`modele.pptx`) est à déposer dans ce dossier : ni lui ni le PowerPoint produit ne sont versés au dépôt.
Bibliothèques : `python-pptx`, `pandas`, `numpy`, `scipy`.

Conventions : toute erreur en psi est suivie de sa part de la WHP médiane du regroupement (199, 272 et 392 psi ; 302 psi pour l'épreuve à quatre puits).
Les graphiques sont des graphiques PowerPoint natifs, modifiables.
