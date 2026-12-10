# Présentation du projet (PowerPoint)

24 diapositives en anglais, pour 15 à 20 minutes, construites sur le modèle de l'école. Le fil directeur tient en six étapes, rappelées en haut de chaque diapositive :
le problème et les données, le nettoyage, la physique et le regroupement des puits, la façon de juger, les modèles et leurs résultats, l'usage et les limites.

```bash
python presentation/images_qualite.py     # images de la diapositive animée sur la qualité des données (qualite_*.png, qualite.json)
python presentation/images_exploration.py # les deux panneaux du pair plot qu'on commente et leurs calques (exploration_{pd,flp}_{brut,rouge,net,motif}.png, exploration.json)
python presentation/donnees_ppt.py        # rassemble chiffres et séries dans donnees_ppt.json, depuis data/, arbitrage/ et modelisation/resultats/
python presentation/construire_ppt.py     # écrit « ESP wellhead pressure - ML project.pptx »
```

| Fichier | Rôle |
|---|---|
| `donnees_ppt.py` | tous les chiffres du PowerPoint viennent de là ; aucun n'est tapé à la main dans les diapositives, sauf ceux repris tels quels des README |
| `outils_pptx.py` | cartes, pastilles, textes, graphiques natifs et tableaux dans le style du modèle |
| `construire_ppt.py` | les 24 diapositives et leurs notes d'orateur |
| `images_qualite.py` | dessine `qualite_brut.png` (toutes les journées brutes, une bande par puits) et `qualite_etape1.png` à `4` (les journées retirées par chaque étape, en rouge sur fond transparent) ; `qualite.json` en donne le cadre |
| `images_exploration.py` | dessine en grand les deux panneaux du pair plot des pressions qu'on commente, WHP face à Pd (`pd`) et WHP face à la pression de ligne (`flp`), une couleur par puits ; pour chacun, quatre images qui se superposent : `exploration_<p>_brut.png` (les 9 469 journées d'origine), `_rouge.png` (calque : les journées retirées et les valeurs de Pd effacées), `_net.png` (les journées gardées, mêmes axes) et `_motif.png` (calque : la droite ajustée de W02, W03 et W05, ou la droite WHP = FLP) ; `exploration.json` donne le cadre du tracé, les bornes des axes et la place du « mur rouge » |
| `film_tete.jpg`, `film_pompe.jpg` | la tête de puits sur son site (manomètre en tête, duse, ligne de production et son manomètre) et la pompe de fond en coupe, tirées de la cinématique : le portrait du puits et de ses capteurs, diapositive 3. La WHP est pointée avant la duse, la pression de ligne après |
| `film_champ.jpg`, `film_cinq.jpg` | les cinq puits dans la cinématique : diapositive 11 (étiquetés à la couleur de leur modèle) et dernière diapositive |

Le modèle de l'école (`modele.pptx`) est à déposer dans ce dossier : ni lui ni le PowerPoint produit ne sont versés au dépôt.
Bibliothèques : `python-pptx`, `pandas`, `numpy`, `scipy`.

Chaque sujet est montré par les données qui le portent, reprises des rapports du projet plutôt que par un schéma :

| Diapositive | Ce qu'on voit | Source |
|---|---|---|
| 5. Qualité des données (animée) | toutes les journées brutes ; à chaque clic, une étape du nettoyage et ses journées retirées en rouge ; à la fin, la vue d'ensemble | `data/dataset/graphiques/serie_gardee.csv`, `journees_reperees.csv`, `cascade.csv` |
| 6. De près | quatre mois de W05 en 1991, journées gardées et journées retirées | `journees_reperees.csv` |
| 7. Le pair plot, avant et après nettoyage | deux panneaux en grand (WHP face à Pd, WHP face à la pression de ligne), animés en quatre clics : le brut ; en rouge ce que le nettoyage retire ou efface (le « mur rouge » : la jauge de sortie de pompe de W01, qui lit la pression d'entrée pendant deux ans) ; le net, mêmes axes ; puis ce qu'on y lit : une droite par puits pour W02, W03 et W05, parallèles mais décalées, et un plancher (la WHP ne passe jamais sous la pression de ligne) | `DB_ESP_wells.csv` et les règles de `data/dataset/construire_dataset.py` |
| 8. Les corrélations | corrélation de Spearman de chaque variable avec la WHP, calculée dans chaque puits sur les journées gardées (bleu : monte avec la WHP ; orange : descend) | journées gardées de `construire_dataset.py` |
| 9. La grandeur physique | le profil de pression Pi → Pd → WHP → ligne de chaque puits, la perte de la colonne en gras | `arbitrage/arbitrage_data.json` |
| 10. Colonne et WHP | la WHP et la colonne de W05 autour de leur médiane, puis les écarts-types des cinq puits | idem |
| 11. Trois comportements | part de l'erreur d'une constante retirée par « suit la pompe » et « suit la ligne » | idem |
| 12. Les regroupements | RMSE de chaque puits et du tout, pour trois façons de regrouper | `modelisation/resultats/regroupements.csv` |
| 13. Le choix des variables | quelles entrées pour quel modèle, puis l'erreur des trois jeux candidats sur A et sur B | `arbitrage/arbitrage_data.json` (essais de variables) |
| 14. Un test honnête | le découpage réel, période par période, de chaque puits | `data/dataset/*_train.csv`, `_val.csv`, `_test.csv` |
| 15. Les réglages | ce que fait un hyperparamètre (erreur d'un arbre selon sa profondeur), puis la méthode en trois étapes ; la grille de Huber est montrée à la diapositive suivante | `complexite.csv`, `essais.csv` |
| 16. La carte des modèles | une seule carte pour les trois regroupements, animée en quatre clics : chaque modèle placé selon son erreur en régime connu (abscisse) et en régime à venir (ordonnée), en % de la WHP médiane du regroupement ; la couleur dit le regroupement (A orange, B bleu, C vert), la forme le modèle (quinze formes, une classe par famille : carrés et losanges pour les linéaires, triangles pour les arbres, ronds pour voisins et noyaux, croix pour le réseau, étoile pour Huber), avec leur légende dans le coin vide de la carte ; au dernier clic, la grille des hyperparamètres de Huber (erreur de validation de chaque couple epsilon, alpha, le couple retenu encadré) | `metriques.csv`, `marche_stricte.csv`, `essais.csv` |
| 17. Le surapprentissage | l'erreur de quatre modèles quand l'épreuve se durcit, de l'apprentissage à la marche avant | `surapprentissage.csv` |
| 18. Le modèle retenu | MAE, RMSE et R² de Huber, puits par puits | `mesures_completes.csv` |
| 19. Les résidus | une hypothèse, un graphique : variance, autocorrélation selon le retard, droite de Henry | `marche_stricte_predictions_B.csv`, `tests.csv` |
| 21. L'idée de fond | une échelle de temps : le modèle répond en millisecondes (mesuré par `donnees_ppt.py`), une simulation physique complète en jours (ordre de grandeur, non calculée dans le projet) | `donnees_ppt.py` |

Les diapositives 5, 7 et 16 s'animent au clic (effet « Fondu » de PowerPoint, écrit par `animer()` dans `outils_pptx.py`). Hors diaporama, on voit l'état final : pour la 5, la vue d'ensemble avec tout le rouge ; pour la 7, les journées gardées et les deux lectures, car l'image nette recouvre le brut et le rouge ; pour la 16, les trois regroupements et la grille.
La carte de la diapositive 16 est dessinée avec des formes (axes compris) et non un graphique natif : chaque regroupement est un groupe de formes, qu'on fait apparaître au clic.
Leurs images sont des PNG et non des graphiques natifs : 9 469 points par image, et des calques qui doivent se superposer au pixel près.

Les diapositives 7 et 8 reprennent le premier regard du carnet `data_preparation.ipynb` (pair plots, corrélations de Spearman par puits). Du pair plot, la diapositive ne garde que les deux panneaux qu'on commente (entier, ses panneaux sont illisibles à cette taille), avant et après nettoyage, un point par journée, sans tirage ; les corrélations sont calculées sur les journées gardées.
Une corrélation n'y est qu'une piste : le regroupement et le choix des entrées sont jugés plus loin, sur des erreurs.
Les étiquettes de données des graphiques ne passent jamais à la ligne (`word_wrap = False`) : PowerPoint coupait sinon « 1,485 » en deux sur les petits graphiques.

Les images de la cinématique montrent un décor inventé, sans échelle ; elles sont créditées sur les diapositives.

Chaque diapositive tient à un visuel principal et à quelques repères courts ; le détail (chiffres secondaires, précautions, listes de modèles) est dans les notes d'orateur.

Conventions : toute erreur en psi est suivie de sa part de la WHP médiane du regroupement (199, 272 et 392 psi ; 302 psi pour l'épreuve à quatre puits).
Les graphiques sont des graphiques PowerPoint natifs, modifiables.
