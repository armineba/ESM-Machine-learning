# Présentation du projet (PowerPoint)

22 diapositives en anglais, pour 15 à 20 minutes, construites sur le modèle de l'école. Le fil directeur tient en six étapes, rappelées en haut de chaque diapositive :
le problème et les données, le nettoyage, la physique et le regroupement des puits, la façon de juger, les modèles et leurs résultats, l'usage et les limites.

```bash
python presentation/images_qualite.py     # images de la diapositive animée sur la qualité des données (qualite_*.png, qualite.json)
python presentation/donnees_ppt.py        # rassemble chiffres et séries dans donnees_ppt.json, depuis data/, arbitrage/ et modelisation/resultats/
python presentation/construire_ppt.py     # écrit « ESP wellhead pressure - ML project.pptx »
```

| Fichier | Rôle |
|---|---|
| `donnees_ppt.py` | tous les chiffres du PowerPoint viennent de là ; aucun n'est tapé à la main dans les diapositives, sauf ceux repris tels quels des README |
| `outils_pptx.py` | cartes, pastilles, textes, graphiques natifs et tableaux dans le style du modèle |
| `construire_ppt.py` | les 22 diapositives et leurs notes d'orateur |
| `images_qualite.py` | dessine `qualite_brut.png` (toutes les journées brutes, une bande par puits) et `qualite_etape1.png` à `4` (les journées retirées par chaque étape, en rouge sur fond transparent) ; `qualite.json` en donne le cadre |
| `film_tete.jpg`, `film_pompe.jpg` | la tête de puits sur son site (manomètre en tête, duse, ligne de production et son manomètre) et la pompe de fond en coupe, tirées de la cinématique : le portrait du puits et de ses capteurs, diapositive 3. La WHP est pointée avant la duse, la pression de ligne après |
| `film_champ.jpg`, `film_cinq.jpg` | les cinq puits dans la cinématique : diapositive 8 (étiquetés à la couleur de leur modèle) et dernière diapositive |

Le modèle de l'école (`modele.pptx`) est à déposer dans ce dossier : ni lui ni le PowerPoint produit ne sont versés au dépôt.
Bibliothèques : `python-pptx`, `pandas`, `numpy`, `scipy`.

Chaque sujet est montré par les données qui le portent, reprises des rapports du projet plutôt que par un schéma :

| Diapositive | Ce qu'on voit | Source |
|---|---|---|
| 5. Qualité des données (animée) | toutes les journées brutes ; à chaque clic, une étape du nettoyage et ses journées retirées en rouge ; à la fin, la vue d'ensemble | `data/dataset/graphiques/serie_gardee.csv`, `journees_reperees.csv`, `cascade.csv` |
| 6. De près | quatre mois de W05 en 1991, journées gardées et journées retirées | `journees_reperees.csv` |
| 7. La grandeur physique | le profil de pression Pi → Pd → WHP → ligne de chaque puits, la perte de la colonne en gras | `arbitrage/arbitrage_data.json` |
| 8. Colonne et WHP | la WHP et la colonne de W05 autour de leur médiane, puis les écarts-types des cinq puits | idem |
| 9. Trois comportements | part de l'erreur d'une constante retirée par « suit la pompe » et « suit la ligne » | idem |
| 10. Les regroupements | RMSE de chaque puits et du tout, pour trois façons de regrouper | `modelisation/resultats/regroupements.csv` |
| 11. Le choix des variables | quelles entrées pour quel modèle, puis l'erreur des trois jeux candidats sur A et sur B | `arbitrage/arbitrage_data.json` (essais de variables) |
| 12. Un test honnête | le découpage réel, période par période, de chaque puits | `data/dataset/*_train.csv`, `_val.csv`, `_test.csv` |
| 13. Les réglages | erreur d'un arbre selon sa profondeur, puis la méthode en trois étapes (la grille de Huber est dite dans les notes) | `complexite.csv`, `essais.csv` |
| 14. La carte des modèles | chaque modèle placé selon son erreur en régime connu (abscisse) et en régime à venir (ordonnée), sur B, W04 et W01 | `metriques.csv`, `marche_stricte.csv` |
| 15. Le surapprentissage | l'erreur de quatre modèles quand l'épreuve se durcit, de l'apprentissage à la marche avant | `surapprentissage.csv` |
| 16. Le modèle retenu | MAE, RMSE et R² de Huber, puits par puits | `mesures_completes.csv` |
| 17. Les résidus | une hypothèse, un graphique : variance, autocorrélation selon le retard, droite de Henry | `marche_stricte_predictions_B.csv`, `tests.csv` |
| 19. L'idée de fond | une échelle de temps : le modèle répond en millisecondes (mesuré par `donnees_ppt.py`), une simulation physique complète en jours (ordre de grandeur, non calculée dans le projet) | `donnees_ppt.py` |

La diapositive 5 s'anime au clic (effet « Fondu » de PowerPoint, écrit par `animer()` dans `outils_pptx.py`) ; hors diaporama, tout est visible : c'est la vue d'ensemble.
Ses images sont des PNG et non des graphiques natifs : 9 469 points par image, et des calques qui doivent se superposer au pixel près.

Les images de la cinématique montrent un décor inventé, sans échelle ; elles sont créditées sur les diapositives.

Chaque diapositive tient à un visuel principal et à quelques repères courts ; le détail (chiffres secondaires, précautions, listes de modèles) est dans les notes d'orateur.

Conventions : toute erreur en psi est suivie de sa part de la WHP médiane du regroupement (199, 272 et 392 psi ; 302 psi pour l'épreuve à quatre puits).
Les graphiques sont des graphiques PowerPoint natifs, modifiables.
