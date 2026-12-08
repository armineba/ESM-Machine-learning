# Modélisation de la WHP — quinze modèles par regroupement, un modèle retenu, et nos choix à l'épreuve

Suite du jeu de données (`data/dataset/`). Trois regroupements issus de l'arbitrage : **A** = W01, **B** = W02 + W03 + W05, **C** = W04.

Ouvrir `tableau_de_bord.html` dans un navigateur : fichier autonome, aucune installation. Neuf onglets : classement, comparer, réglages, surapprentissage, diagnostic d'un modèle (résidus, loi, dispersion, mémoire, intervalles), variables, nos choix à l'épreuve, méthode et limites, conclusion.

Chaque modèle est essayé seul : aucun assemblage de modèles, aucun échange entre regroupements.

```bash
python modelisation/entrainer.py      # 4 min  : 15 modèles + 2 repères par regroupement, réglés sur la validation
python modelisation/diagnostics.py    # 30 s   : résidus, tests statistiques, intervalles
python modelisation/variables.py      # 2 min  : importance, effets, courbes d'apprentissage, redondance
python modelisation/preuves.py        # 4 min  : chaque choix contre ses alternatives
python modelisation/comparaisons.py   # 2 min  : fenêtres, rangs, réglages, capteurs, éloignement, modèles deux à deux
python modelisation/surapprentissage.py   # 6 min : hasard, embargo, cible brouillée, complexité
python modelisation/marche_stricte.py     # 10 min : marche avant où les réglages ne voient que le passé
python modelisation/marche_stricte_suite.py   # 5 s : intervalles, modèle choisi d'après les tours passés
python modelisation/marche_brute.py   # 2 min  : marche avant sur toutes les journées brutes
python modelisation/bascule.py        # 5 s    : panne de jauge, règle de doute, face à une règle sans apprentissage
python modelisation/mesures_completes.py   # 5 s : RMSE et R² ajusté, puits par puits et pour le regroupement, dans chaque note
python modelisation/regroupements.py  # 1 min  : RMSE de chaque puits selon la façon de regrouper
python modelisation/exporter.py       # sources du tableau de bord
python modelisation/tableau/construire.py   # assemble tableau_de_bord.html
```

Bibliothèques : `numpy`, `pandas`, `scipy`, `scikit-learn`, `joblib`. La page autonome embarque d3 (chemin donné par `D3_JS`).

| Fichier | Rôle |
|---|---|
| `commun.py` | lecture du jeu, préparation (vides, constante par installation), retour à la WHP, plis de la marche avant |
| `zoo.py` | le catalogue : 15 modèles en 4 familles, et leurs grilles de réglages |
| `entrainer.py` | réglage sur la validation, mesure sur le test et en marche avant |
| `diagnostics.py` | loi des résidus, homoscédasticité, indépendance, biais, intervalles |
| `variables.py` | importance par permutation, dépendances partielles, courbes d'apprentissage, corrélations |
| `preuves.py` | étapes, cible, constante, 15 regroupements, variables, filtres, W03 après août 1993, recalage |
| `comparaisons.py` | erreur par fenêtre, dix critères et leurs rangs, coût d'un mauvais réglage, capteurs bruités ou figés, éloignement du domaine d'apprentissage, modèles deux à deux |
| `surapprentissage.py` | tirage au hasard, embargo, cible brouillée, courbes de complexité : le modèle surapprend-il ? |
| `marche_stricte.py` | marche avant stricte : à chaque tour, réglages refaits avec le passé seul |
| `marche_stricte_suite.py` | intervalles à 95 %, et ce que vaut le fait de suivre le modèle le plus précis sur les tours passés |
| `marche_brute.py` | marche avant sur les journées brutes : filtre applicable le jour même, pompe en marche, journées que chaque règle écarte |
| `bascule.py` | panne de jauge : dernière WHP gardée, dernière perte de charge gardée (sans apprentissage), Huber seul, Huber recalé ; règle de doute et ses seuils |
| `mesures_completes.py` | RMSE, R² et R² ajusté de chaque modèle, par puits et pour le regroupement, dans chaque note ; écart de RMSE à Huber |
| `regroupements.py` | RMSE de chaque puits et du tout pour les 15 façons de regrouper W02 à W05, et pour W01 seul ou avec les autres |
| `resultats/` | toutes les sorties, en CSV |
| `tableau/page/` | la page (structure, style, scripts) ; `tableau/construire.py` l'assemble |

## Protocole

1. Chaque modèle prédit la **cible physique** de son regroupement (WHP − FLP pour A, Pd − WHP pour B et C), après retrait d'une constante par puits et par installation apprise sur l'apprentissage seul.
2. Les réglages sont choisis sur la **validation** ; le modèle est ensuite mesuré une fois sur le **test** du découpage glissant (régime connu).
3. Les mêmes réglages sont rejoués en **marche avant** (régime à venir) : on apprend sur tout ce qui précède une fenêtre de 200 jours, on prédit la fenêtre. Rien n'est réglé sur la marche avant.
4. Erreur = écart absolu moyen sur la WHP, en psi ; dans B, chaque puits pèse autant. Les pourcentages rapportent cette erreur à la WHP médiane
   du regroupement : 199 psi pour W01, 272 pour B, 392 pour W04. Calculée jour par jour, l'erreur relative moyenne de Huber est de 7,2 %, 5,0 % et 6,2 %.
5. Réserve sur le point 3 : la validation qui sert aux réglages couvre tout l'historique, donc des journées postérieures à certaines fenêtres prédites.
   La **marche avant stricte** refait tout avec le passé seul. C'est la note à annoncer.

## Réglages (hyperparamètres)

Un réglage est ce qu'on choisit pour le modèle avant qu'il apprenne (un frein, un nombre de voisins, une profondeur d'arbre), par opposition à ce qu'il apprend seul.

1. **Une grille par modèle** (`zoo.py`) : une courte liste de valeurs par réglage, espacées d'un facteur 10 pour les freins. Toutes les combinaisons sont essayées :
   110 essais par regroupement pour les quinze modèles (6 pour Huber, 18 pour le SVR). La régression linéaire n'a aucun réglage ; le processus gaussien règle son noyau lui-même.
2. **Chaque combinaison apprend** sur les journées d'apprentissage et **est notée sur la validation** (28 journées par fenêtre de 200), par l'erreur absolue moyenne sur la WHP, chaque puits pesant autant.
3. **La meilleure est gardée**, une par modèle et par regroupement (`resultats/reglages.csv` ; tous les essais dans `resultats/essais.csv`).
4. **Le test n'est lu qu'ensuite**, une fois. La marche avant stricte refait toute la recherche à chaque tour avec le passé seul.

Huber retenu : seuil `epsilon` 1,35 et frein `alpha` 0,001 sur W01 ; 2,0 et 0,001 sur B ; 1,35 et 1 sur W04. Sur B, le seuil ne change presque rien (8,20 contre 8,21 psi en validation),
le frein compte (15,7 psi avec un frein de 100). Refaite à chaque tour, la recherche désigne un réglage voisin la plupart du temps, et la note ne bouge pas (11,3 → 10,4 psi) :
l'erreur forme un plateau autour du bon réglage. L'onglet Réglages du tableau de bord détaille chaque réglage de chaque modèle.

## Résultats

| Regroupement | Le plus précis en régime connu | Le plus sûr en régime à venir | Meilleur compromis (connu / à venir) | Sans modèle (connu / à venir) |
|---|---|---|---|---|
| A · W01 | Arbre de décision, 4,6 psi | Splines additives, 15,0 psi | Splines additives, 7,3 / 15,0 | 11,1 / 36,4 |
| B · W02, W03, W05 | Réseau de neurones, 3,4 psi | Huber, 11,3 psi | k plus proches voisins, 3,9 / 12,2 | 5,9 / 15,0 |
| C · W04 | Extra-Trees, 7,7 psi | Huber, 20,9 psi | Gradient boosting, 8,6 / 25,5 | 16,7 / 34,1 |

- **Aucun modèle ne gagne sur les deux mesures.** Les modèles souples (arbres, voisins, réseau) sont les plus précis dans les régimes connus ; les modèles linéaires tiennent mieux dans le régime à venir.
- **Les résidus ne sont ni gaussiens, ni de dispersion constante, ni indépendants** : les trois hypothèses sont rejetées pour les 51 cas (17 modèles ou repères × 3 regroupements). Le biais, lui, n'est rejeté qu'une fois. Les intervalles sont donc construits sur des quantiles observés et des fenêtres entières tirées au sort.
- **En marche avant, l'essentiel de l'erreur est un décalage de niveau.** Une fois le niveau recalé sur les 7 premiers jours de la fenêtre, une simple constante fait 8,5 psi sur B, autant que les meilleurs modèles.

### Et le R² ?

R² sur la WHP, toutes les journées du regroupement réunies. Il est calculé pour tous les modèles (`resultats/metriques.csv`, colonne `r2`) et affiché
dans le tableau de bord. Il flatte : la WHP varie tant au fil de la vie d'un puits qu'une simple constante par installation obtient déjà un R² élevé.
D'où le R² « au-delà de la constante » : la part de ce que la constante laisse inexpliqué.

| Regroupement | Modèle | R² apprentissage | R² connu | R² à venir | Au-delà de la constante (connu / à venir) |
|---|---|---|---|---|---|
| A · W01 | Constante par installation | 0,799 | 0,656 | 0,672 | 0 / 0 |
| A · W01 | Splines additives | 0,988 | 0,983 | 0,884 | 0,95 / 0,65 |
| A · W01 | Huber | 0,962 | 0,967 | 0,793 | 0,90 / 0,37 |
| B · W02, W03, W05 | Constante par installation | 0,920 | 0,917 | 0,869 | 0 / 0 |
| B · W02, W03, W05 | k plus proches voisins | 1,000 | 0,998 | 0,971 | 0,98 / 0,78 |
| B · W02, W03, W05 | Huber | 0,995 | 0,992 | 0,975 | 0,90 / 0,81 |
| C · W04 | Constante par installation | 0,623 | 0,623 | 0,510 | 0 / 0 |
| C · W04 | Gradient boosting | 0,998 | 0,979 | 0,892 | 0,94 / 0,78 |
| C · W04 | Huber | 0,963 | 0,947 | 0,924 | 0,86 / 0,84 |

Un bon R² ne prouve pas l'absence de surapprentissage. Trois garde-fous : réglages choisis sur la validation et test lu une seule fois ; écart entre
apprentissage et test ; et surtout la marche avant, où le modèle prédit 200 jours qu'il n'a pas vus. C'est là que le surapprentissage se voit : les modèles
souples retiennent les régimes déjà vus (SVR : de 0,96 à 0,44 au-delà de la constante ; réseau de neurones : de 0,99 à 0,60), les modèles linéaires
tiennent mieux (Huber : de 0,90 à 0,81).

### RMSE et R² ajusté, puits par puits (`mesures_completes.py`)

La RMSE est la racine de la moyenne des erreurs au carré, en psi : elle pèse plus lourd les grosses erreurs que l'erreur absolue moyenne.
Le R² ajusté corrige le R² du nombre de colonnes données au modèle : 1 − (1 − R²) × (n − 1) / (n − p − 1), avec n journées notées et p colonnes
(les entrées, plus les indicateurs de valeur manquante et de puits : 7 pour A, 8 pour B, 11 pour C). Tout est dans `resultats/mesures_completes.csv`,
pour chaque modèle, chaque note (apprentissage, validation, test, marche avant, marche avant stricte) et chaque puits.

Huber, marche avant stricte (les deux dernières colonnes : test du découpage glissant) :

| Périmètre | Journées notées | Erreur absolue moyenne | RMSE | R² | R² ajusté | RMSE, régime connu | R² ajusté, régime connu |
|---|---|---|---|---|---|---|---|
| A · W01 | 932 | 19,7 (9,9 %) | **37,8 (19,0 %)** | 0,793 | 0,791 | 16,9 (8,5 %) | 0,965 |
| B · W02 | 75 | 1,8 (0,7 %) | **2,6 (1,0 %)** | 0,990 | 0,989 | 6,5 (2,4 %) | 0,855 |
| B · W03 | 2 196 | 20,4 (7,5 %) | **30,8 (11,3 %)** | 0,971 | 0,971 | 19,3 (7,1 %) | 0,989 |
| B · W05 | 2 350 | 9,0 (3,3 %) | **14,1 (5,2 %)** | 0,982 | 0,982 | 5,6 (2,1 %) | 0,997 |
| B, toutes journées réunies | 4 621 | 14,3 (5,3 %) | **23,5 (8,7 %)** | 0,979 | 0,978 | 13,7 (5,0 %) | 0,992 |
| B, chaque puits pesant autant | 4 621 | 10,4 (3,8 %) | **19,6 (7,2 %)** | — | — | 12,2 (4,5 %) | — |
| C · W04 | 2 497 | 23,0 (5,9 %) | **36,9 (9,4 %)** | 0,880 | 0,879 | 23,4 (6,0 %) | 0,946 |

Les pourcentages rapportent l'erreur à la WHP médiane du regroupement. Le R² d'un puits ne compte que les variations de ce puits.

- **Deux façons de dire l'erreur de B.** L'erreur affichée partout ailleurs fait peser chaque puits autant : 10,4 psi (3,8 %).
  Toutes journées réunies, elle est de 14,3 psi (5,3 %), parce que W03, le moins bien prédit, a 2 196 journées notées et W02, le mieux prédit, 75 seulement.
- **W03 est le puits difficile de B** : sa RMSE est plus du double de celle de W05, et vaut 19 % de sa propre WHP médiane (160 psi).
- **Pour Huber, la RMSE vaut de 1,6 à 1,9 fois l'erreur absolue moyenne** (1,25 pour des erreurs gaussiennes) : quelques journées très mal prédites pèsent lourd.
- **Le R² ajusté suit le R² à la troisième décimale** : des centaines de journées pour une dizaine de colonnes. Il ne décroche que là où les journées manquent :
  sur W02 en régime connu (40 journées), 0,885 devient 0,855. Sur des journées jamais vues, le R² est déjà une mesure honnête : la correction n'y est qu'une convention.

Les plus petites RMSE en marche avant stricte, et la place de Huber :

| Regroupement | Rang en RMSE | Modèle | RMSE, toutes journées réunies | RMSE moins celle de Huber, intervalle à 95 % | R² ajusté |
|---|---|---|---|---|---|
| A · W01 | 1 | Polynomiale, degré 2 | 37,1 (18,7 %) | −0,7 psi, de −5,3 à +5,3 : non établi | 0,799 |
| A · W01 | 2 | Huber (robuste) | 37,8 (19,0 %) | modèle retenu | 0,791 |
| A · W01 | 3 | Arbre de décision | 38,0 (19,1 %) | +0,2 psi, de −1,9 à +4,0 : non établi | 0,789 |
| B · W02, W03, W05 | 1 | Huber (robuste) | 23,5 (8,7 %) | modèle retenu | 0,978 |
| B · W02, W03, W05 | 2 | Ridge | 25,2 (9,3 %) | +1,8 psi, de −0,9 à +4,9 : non établi | 0,975 |
| B · W02, W03, W05 | 3 | Elastic Net | 26,6 (9,8 %) | +3,2 psi, de −0,9 à +6,4 : non établi | 0,972 |
| C · W04 | 1 | Ridge | 34,2 (8,7 %) | −2,8 psi, de −7,8 à +3,0 : non établi | 0,897 |
| C · W04 | 2 | Elastic Net | 34,8 (8,9 %) | −2,1 psi, de −8,7 à +5,3 : non établi | 0,893 |
| C · W04 | 3 | Gradient boosting | 35,4 (9,0 %) | −1,6 psi, de −16,1 à +11,1 : non établi | 0,889 |
| C · W04 | 5 | Huber (robuste) | 36,9 (9,4 %) | modèle retenu | 0,879 |

- **Avec la RMSE, Huber reste premier sur B, mais il est deuxième sur W01 et cinquième sur W04.** Aucun de ces écarts n'est établi (l'intervalle contient zéro) :
  le choix de Huber tient, mais Ridge ferait aussi bien. Huber minimise une erreur proche de l'erreur absolue, Ridge l'erreur au carré : chacun est en tête sur sa propre mesure.

### Le modèle surapprend-il ? (`surapprentissage.py`)

Cinq épreuves sur sept modèles, toutes mesurées sur les mêmes journées de test. Erreurs en psi, regroupement B.

| Modèle | Appris | Hasard | Test | Embargo 30 j | Embargo 60 j | Témoin 60 j | Marche avant | Cible brouillée |
|---|---|---|---|---|---|---|---|---|
| Huber | 5,9 | 7,2 | 7,3 | 7,3 | 7,3 | 7,3 | 11,3 | 27,5 |
| k plus proches voisins | 0,0 | 2,8 | 3,9 | 4,9 | 8,4 | 4,5 | 12,2 | 28,6 |
| Extra-Trees | 1,7 | 2,5 | 3,9 | 8,0 | 15,3 | 4,9 | 13,3 | 27,7 |
| Réseau de neurones | 1,9 | 2,6 | 3,4 | 7,4 | 10,1 | 3,4 | 13,9 | 31,4 |

- **Pas de surapprentissage du bruit** : validation et test s'accordent (k voisins : 3,7 et 3,9), et une cible brouillée ne donne rien (28 psi, R² au-delà de la constante négatif).
- **Le R² brut ne mesure presque rien** : avec une cible brouillée, il reste à 0,89-0,92 sur B. Il vient de la pression de retour et de la constante.
- **L'évaluation naïve aurait flatté** : sur des journées tirées au hasard, k voisins afficherait 2,8 psi sur B et 3,8 sur W04, contre 3,9 et 10,9 avec le découpage par blocs.
- **Les modèles souples vivent de leurs voisines** : sans journée apprise à moins de 60 jours, leur erreur double ou plus ; celle de Huber ne bouge pas.
- **Complexité** : rendre un modèle plus souple fait tomber l'erreur d'apprentissage vers zéro ; validation et test atteignent un palier puis remontent peu.

La précision à annoncer est donc celle de la marche avant dès que le puits peut changer de régime.

### Les réglages avaient-ils vu la suite ? (`marche_stricte.py`, `marche_stricte_suite.py`)

Oui : ils sont choisis une fois, sur une validation qui couvre tout l'historique. La marche avant stricte les rechoisit à chaque tour
sur les seules journées antérieures à la fenêtre prédite. Erreurs en psi, régime à venir.

| | A · W01 | B · W02, W03, W05 | C · W04 |
|---|---|---|---|
| Huber, réglages vus une fois → stricts | 19,5 → 19,7 (9,9 %) | 11,3 → 10,4 (3,8 %) | 20,9 → 23,0 (5,9 %) |
| Intervalle à 95 % de Huber strict | 3,9 à 44,6 (2,0 à 22,5 %) | 6,7 à 14,4 (2,5 à 5,3 %) | 13,8 à 37,1 (3,5 à 9,5 %) |
| R² de Huber strict | 0,793 | 0,979 | 0,880 |
| Modèle le plus précis sur les tours déjà joués | 22,6 (11,4 %) | 15,1 (5,6 %) | 26,6 (6,8 %) |
| Constante seule | 20,4 (10,3 %) | 29,5 (10,9 %) | 60,4 (15,4 %) |

- **Les réglages ne cachaient rien** : sur B, les modèles bougent de −1,8 à +1,9 psi.
- **Huber est le plus précis en protocole strict** sur B et sur W04, à égalité avec les meilleurs sur W01.
- **Suivre « le meilleur du moment » ne marche pas** : prendre à chaque tour le modèle le plus précis sur les tours déjà joués fait moins bien qu'un modèle fixé à l'avance.
- **W01** : 19,7 psi, contre 20,4 pour la constante seule. Sans mesure récente, W01 n'est pas prédit de façon fiable.

### Et sur les journées brutes ? (`marche_brute.py`)

En service, on ne peut nettoyer ni avec la WHP ni avec les jours suivants. Le modèle apprend donc sur le passé nettoyé (le passé et sa WHP sont connus),
mais prédit toutes les journées brutes de la fenêtre. Filtre applicable le jour même : pompe en marche, pas un lendemain d'arrêt, courant et pression de
sortie proches de leur médiane des sept journées précédentes. Huber, psi, régime à venir.

| Journées prédites | A · W01 | B | C · W04 |
|---|---|---|---|
| Jeu nettoyé | 19,5 | 11,3 | 20,9 |
| Brutes, filtre du jour même | 20,2 | 11,3 | 20,0 |
| Brutes, pompe en marche, sans autre filtre | 20,3 | 12,0 | 22,6 |
| Brutes, toutes | 20,4 | 12,0 | 23,0 |

- **Le nettoyage ne flatte pas la note.** Sept journées seulement avaient été écartées à cause de la cible elle-même.
- **Les journées perturbées ne se prédisent pas** : sur B, 50,4 psi quand la pression de sortie de pompe sort de sa norme (95 j), 56,9 la veille ou le lendemain d'un arrêt (20 j),
  29,7 en marche partielle (62 j) ; sur W04, 68,0, 161,3 et 73,1. Il faut les signaler, pas les prédire.
- W03 après août 1993 (autre installation) reste traité à part, dans `preuves.py`.

## Nos choix, à l'épreuve

Deux modèles de référence à réglages fixes (ridge, rigide ; boosting par histogrammes, souple), écarts avec intervalle à 95 %.

| Choix | Verdict | Ce que montrent les chiffres |
|---|---|---|
| Cible physique plutôt que WHP brute | Confirmé pour B, et pour A en régime à venir ; sans effet établi pour C | B, modèle souple : de 10,9 à 4,8 psi (test), de 38,2 à 13,5 psi (marche avant) |
| Colonne (Pd − WHP) plutôt que duse (WHP − FLP) | Confirmé pour B | Modèle souple : 4,8 psi contre 32,4 |
| Constante par puits et par installation | Confirmé pour B | Sans constante, modèle rigide : de 8,1 à 81,3 psi |
| W04 à part | Confirmé | Le regrouper coûte de 1 à 9 psi au modèle rigide |
| W02 + W03 + W05 ensemble | Jamais pire qu'un modèle par puits de façon établie | Régime connu : moins d'un psi d'écart. Régime à venir : la plus petite RMSE des 15 regroupements |
| W01 à part | Confirmé | Appris avec les autres puits, un modèle linéaire s'effondre sur W01 |
| BSW, Choke, FLP | Confirmé | Sans BSW sur W04 : de 14,7 à 32,3 psi ; sans Choke sur W01 : de 12,7 à 27,7 psi |
| Pi | À revoir | Aucun gain établi ; sur W01, le retirer améliore la marche avant |
| Freq et Rate sur W01 | À revoir | Corrélées à 0,96 : une des deux suffit |
| Courant du variateur écarté de B | À revoir | L'ajouter ferait passer le modèle rigide de 12,6 à 8,5 psi en marche avant |
| Filtres | Confirmé pour mesurer juste, peu d'effet pour apprendre | Le modèle se trompe plusieurs fois plus sur une journée écartée que sur une journée gardée |
| W03 après août 1993 écarté | À nuancer | Avec une constante recalée sur 30 jours, le modèle rigide fait 8,8 psi sur les 120 jours suivants, puis décroche |
| Découpage glissant | Confirmé | Chronologique : 13 psi d'écart entre validation et test ; glissant : 0,7 |

### Les regroupements ont-ils du sens ? La RMSE de chaque puits et du tout (`regroupements.py`)

Même épreuve que le regroupement ci-dessus (les 15 façons de regrouper W02 à W05, entrées du modèle B), lue en RMSE, puits par puits puis toutes
journées réunies, avec en plus le modèle retenu lui-même : Huber, réglages rechoisis sur la validation pour chaque ensemble de puits.
Pourcentages : part de la WHP médiane des quatre puits (302 psi). Écart positif : fait pire que le regroupement retenu.

| Note | Façon de regrouper | W02 | W03 | W04 | W05 | Toutes journées réunies | Écart au regroupement retenu, intervalle à 95 % |
|---|---|---|---|---|---|---|---|
| Régime à venir | W02+W03+W05 \| W04 (retenu) | 2,8 (0,9 %) | 33,4 (11,1 %) | 31,2 (10,3 %) | 14,6 (4,8 %) | **27,5 (9,1 %)** | — |
| Régime à venir | Un modèle par puits | 3,2 (1,1 %) | 53,0 (17,6 %) | 31,2 (10,3 %) | 12,3 (4,1 %) | **35,5 (11,8 %)** | +8,0 psi, de −3,9 à +21,1 : non établi |
| Régime à venir | Un seul modèle | 4,3 (1,4 %) | 23,9 (7,9 %) | 111,4 (36,9 %) | 10,6 (3,5 %) | **67,6 (22,4 %)** | +40,1 psi, de +1,2 à +80,0 : fait pire |
| Régime connu | W02+W03+W05 \| W04 (retenu) | 6,5 (2,2 %) | 19,3 (6,4 %) | 24,2 (8,0 %) | 5,6 (1,9 %) | **18,0 (6,0 %)** | — |
| Régime connu | Un modèle par puits | 5,7 (1,9 %) | 18,1 (6,0 %) | 24,2 (8,0 %) | 5,0 (1,7 %) | **17,5 (5,8 %)** | −0,4 psi, de −1,3 à +0,2 : non établi |
| Régime connu | Un seul modèle | 6,2 (2,1 %) | 17,2 (5,7 %) | 33,4 (11,1 %) | 10,6 (3,5 %) | **22,4 (7,4 %)** | +4,5 psi, de +0,8 à +9,4 : fait pire |

- **En régime à venir, le regroupement retenu a la plus petite RMSE des quinze**, pour Huber comme pour les deux modèles de référence.
- **C'est W03 qui gagne à être regroupé** (de 53,0 à 33,4 psi en régime à venir) ; W05 y perd un peu. L'écart d'ensemble avec un modèle par puits n'est pas établi : il tient à quelques fenêtres de W03.
- **W04 doit rester à part** : appris avec les trois autres, sa RMSE passe de 31,2 à 111,4 psi en régime à venir, et l'écart est établi.
- **En régime connu, la façon de regrouper compte peu** : le regroupement retenu est 5e sur 15 avec Huber, 7e avec le modèle rigide, 13e avec le modèle souple,
  où deux regroupements qui mettent W02 avec W04 font mieux d'environ 1 psi de façon établie.
- **W02 ne permet pas de conclure** : 40 journées de test, une seule fenêtre de marche avant (75 journées).
- **W01 doit rester seul.** Sans Pd, la seule cible qu'il puisse partager est WHP − FLP. Appris avec les quatre autres puits sur cette cible, Huber passe sur W01
  de 16,9 psi (8,5 %) à 101,0 psi (50,9 %) en régime connu, et de 37,8 psi (19,0 %) à 161,6 psi (81,4 %) en régime à venir.
  Le modèle souple, qui sépare les puits de lui-même, n'y gagne rien d'établi.

## Le jour où la jauge tombe en panne (`bascule.py`)

Chaque journée de la marche avant stricte est tour à tour le jour de la panne. Quatre valeurs peuvent alors s'afficher :
la dernière WHP mesurée, gardée telle quelle ; la dernière perte de charge connue, gardée telle quelle et appliquée aux autres jauges du jour
(WHP = Pd − dernière perte de colonne, ou FLP + dernière perte à la duse sur W01), sans aucun apprentissage ; Huber seul ; Huber recalé sur l'écart
constaté le dernier jour où la jauge marchait. Erreurs en psi.

| Regroupement | Jours après la panne | WHP gardée | Perte de charge gardée | Huber seul | Huber recalé |
|---|---|---|---|---|---|
| A · W01 | 7 | 13,9 | 5,1 | 20,4 | 5,6 |
| A · W01 | 28 | 30,2 | 8,5 | 21,2 | 10,2 |
| A · W01 | 100 | 43,5 | 15,7 | 19,3 | 16,7 |
| B · W02, W03, W05 | 7 | 6,6 | 3,2 | 10,5 | 3,7 |
| B · W02, W03, W05 | 28 | 17,3 | 5,4 | 10,9 | 5,1 |
| B · W02, W03, W05 | 100 | 18,1 | 11,2 | 18,9 | 11,7 |
| C · W04 | 7 | 10,5 | 11,0 | 22,9 | 10,8 |
| C · W04 | 28 | 17,8 | 17,9 | 22,7 | 13,5 |
| C · W04 | 100 | 30,6 | 26,6 | 23,5 | 15,8 |

- **Le gros du gain vient des autres jauges, pas de l'apprentissage** : garder la dernière perte de charge plutôt que la dernière WHP ramène l'erreur de 17,3 psi (6,4 %) à 5,4 psi (2,0 %) sur B à quatre semaines.
- **Sur B et sur W01, Huber recalé ne fait pas mieux que cette règle simple.** Sur W04, il fait mieux à partir de la deuxième semaine, et deux fois mieux à cent jours.
- **Huber seul fait moins bien que la WHP gardée pendant deux à trois semaines.** Il ne sert que sans aucune mesure récente : 10,4 psi contre 29,5 pour la constante sur B, 23,0 contre 60,4 sur W04.
- **Règle de doute** : écart = mesure − témoin − écart habituel (médiane de J−21 à J−7) ; doute si l'écart dépasse le seuil deux jours de suite.
  Avec un seuil de 15 psi sur B : 1,8 fausse alerte par an, dérive de 5 psi par jour vue en 6 jours. La règle simple fait un témoin aussi bon que Huber.
  Une jauge figée n'est vue que lorsque le puits bouge ; dans l'historique, la WHP relevée reste identique deux jours de suite une fois sur cinq.

## Conclusion

Note de référence : la marche avant stricte.

- **Un modèle par regroupement : Huber**, seul, réappris sur tout l'historique. Environ 10 psi (4 %) sur B, entre 7 et 14 (3 à 5 %) ;
  23 psi (6 %) sur W04, entre 14 et 37 (4 à 9 %) ; 20 psi (10 %) sur W01, entre 4 et 45 (2 à 23 %), à peine mieux que la constante.
- **En RMSE**, Huber fait 23,5 psi (8,7 %) sur B toutes journées réunies (premier), 36,9 psi (9,4 %) sur W04 (cinquième) et 37,8 psi (19,0 %) sur W01 (deuxième) ;
  aucun modèle ne fait mieux de façon établie. R² ajusté : 0,978, 0,879 et 0,791.
- **En régime connu**, des modèles plus souples font mieux (k plus proches voisins : 3,9 psi sur B contre 7,3) ; ils perdent cet avantage dès que la période est nouvelle.
- **Ne pas suivre « le meilleur du moment »** : un modèle fixé à l'avance tient mieux.
- **Pendant une panne de jauge**, le modèle doit être comparé à la règle simple de la perte de charge gardée, pas à la WHP figée.
  Il ne la dépasse que sur W04. Son gain propre : fournir un niveau quand aucune mesure récente n'existe.
- **On garde** trois regroupements, la cible physique, la constante par installation, le nettoyage du jeu d'apprentissage.
- **On change** : la marche avant stricte comme note annoncée ; des alarmes plutôt qu'une prédiction sur les journées perturbées,
  sur Pd ou FLP figé et loin du domaine d'apprentissage ; variables à revoir (Pi, Freq ou Rate sur W01, courant du variateur sur B).
- **Reste incertain** : W01 sans mesure ; le choix de Huber, fait en regardant ces résultats ; pourquoi W04 est le seul puits où le modèle bat la règle simple ;
  un seul historique, de 1986 à 1996.

## Limites

- Peu de fenêtres : sur W01 (7 fenêtres), presque aucun écart entre modèles n'est établi.
- Le test a servi une fois, au choix de la longueur des fenêtres du découpage. Aucun réglage de modèle n'y a été fait.
- La marche avant inclut le changement d'installation de W04, prédit sans constante adaptée.
- Tous les modèles ont besoin de FLP, et B et C de Pd.
