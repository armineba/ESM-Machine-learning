# Présentation du projet (PowerPoint)

20 diapositives en anglais, pour 15 à 20 minutes, construites sur le modèle de l'école. Le fil directeur tient en six étapes, rappelées en haut de chaque diapositive :
le problème et les données, le nettoyage, la physique et le regroupement des puits, la façon de juger, les modèles et leurs résultats, l'usage et les limites.

```bash
python presentation/donnees_ppt.py        # rassemble chiffres et séries dans donnees_ppt.json, depuis data/ et modelisation/resultats/
python presentation/construire_ppt.py     # écrit « ESP wellhead pressure - ML project.pptx »
```

| Fichier | Rôle |
|---|---|
| `donnees_ppt.py` | tous les chiffres du PowerPoint viennent de là ; aucun n'est tapé à la main dans les diapositives, sauf ceux repris tels quels des README |
| `outils_pptx.py` | cartes, pastilles, textes, graphiques natifs et tableaux dans le style du modèle |
| `construire_ppt.py` | les 20 diapositives et leurs notes d'orateur |
| `film_tete.jpg`, `film_pompe.jpg` | la tête de puits et la pompe de fond, tirées de la cinématique (vue en coupe) : le portrait du puits et de ses capteurs, diapositive 3 |
| `film_champ.jpg`, `film_cinq.jpg` | les cinq puits dans la cinématique : diapositive 8 (étiquetés à la couleur de leur modèle) et dernière diapositive |

Le modèle de l'école (`modele.pptx`) est à déposer dans ce dossier : ni lui ni le PowerPoint produit ne sont versés au dépôt.
Bibliothèques : `python-pptx`, `pandas`, `numpy`, `scipy`.

Chaque sujet est montré par les données qui le portent, reprises des rapports du projet plutôt que par un schéma :

| Diapositive | Ce qu'on voit | Source |
|---|---|---|
| 5. Nettoyage | quatre mois de W05 en 1991, journées gardées et journées retirées, puis le bilan par raison | `data/dataset/graphiques/journees_reperees.csv`, `bilan_filtres.csv` |
| 6. La grandeur physique | le profil de pression Pi → Pd → WHP → ligne de chaque puits, la perte de la colonne en gras | `arbitrage/arbitrage_data.json` |
| 7. Colonne et WHP | les deux séries autour de leur médiane (W05, W04) et leurs écarts-types, puits par puits | idem |
| 8. Trois comportements | part de l'erreur d'une constante retirée par « suit la pompe » et « suit la ligne » | idem |
| 9. Les regroupements | RMSE de chaque puits et du tout, pour trois façons de regrouper | `modelisation/resultats/regroupements.csv` |
| 10. Un test honnête | le découpage réel, période par période, de chaque puits | `data/dataset/*_train.csv`, `_val.csv`, `_test.csv` |
| 11. Les réglages | erreur d'un arbre selon sa profondeur, puis la grille de Huber | `modelisation/resultats/complexite.csv`, `essais.csv` |
| 17. L'idée de fond | une échelle de temps : le modèle répond en millisecondes (mesuré par `donnees_ppt.py`), une simulation physique complète en jours (ordre de grandeur, non calculée dans le projet) | `donnees_ppt.py` |

Les images de la cinématique montrent un décor inventé, sans échelle ; elles sont créditées sur les diapositives.

Conventions : toute erreur en psi est suivie de sa part de la WHP médiane du regroupement (199, 272 et 392 psi ; 302 psi pour l'épreuve à quatre puits).
Les graphiques sont des graphiques PowerPoint natifs, modifiables.
