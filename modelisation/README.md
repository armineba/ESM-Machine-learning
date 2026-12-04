# Modélisation de la WHP — seize modèles par regroupement, et nos choix à l'épreuve

Suite du jeu de données (`data/dataset/`). Trois regroupements issus de l'arbitrage : **A** = W01, **B** = W02 + W03 + W05, **C** = W04.

Ouvrir `tableau_de_bord.html` dans un navigateur : fichier autonome, aucune installation. Neuf onglets : classement, comparer, surapprentissage, diagnostic d'un modèle (résidus, loi, dispersion, mémoire, intervalles), variables, renforts, nos choix à l'épreuve, méthode et limites, conclusion.

```bash
python modelisation/entrainer.py      # 4 min  : 16 modèles + 2 repères par regroupement, réglés sur la validation
python modelisation/diagnostics.py    # 30 s   : résidus, tests statistiques, intervalles
python modelisation/variables.py      # 2 min  : importance, effets, courbes d'apprentissage, redondance
python modelisation/preuves.py        # 4 min  : chaque choix contre ses alternatives
python modelisation/comparaisons.py   # 2 min  : fenêtres, rangs, réglages, capteurs, éloignement
python modelisation/renforts.py       # 6 min  : assemblages, hybrides, duos, mémoire
python modelisation/transferts.py     # 5 min  : un regroupement aidé par un autre, puits jamais vu
python modelisation/surapprentissage.py   # 6 min : hasard, embargo, cible brouillée, complexité
python modelisation/marche_stricte.py     # 10 min : marche avant où réglages et choix ne voient que le passé
python modelisation/marche_stricte_suite.py   # 5 s : intervalles, choix d'après les tours passés, recalage strict
python modelisation/marche_brute.py   # 2 min  : marche avant sur toutes les journées brutes
python modelisation/exporter.py       # sources du tableau de bord
python modelisation/tableau/construire.py   # assemble tableau_de_bord.html
```

Bibliothèques : `numpy`, `pandas`, `scipy`, `scikit-learn`, `joblib`. La page autonome embarque d3 (chemin donné par `D3_JS`).

| Fichier | Rôle |
|---|---|
| `commun.py` | lecture du jeu, préparation (vides, constante par installation), retour à la WHP, plis de la marche avant |
| `zoo.py` | le catalogue : 16 modèles en 5 familles, et leurs grilles de réglages |
| `entrainer.py` | réglage sur la validation, mesure sur le test et en marche avant |
| `diagnostics.py` | loi des résidus, homoscédasticité, indépendance, biais, intervalles |
| `variables.py` | importance par permutation, dépendances partielles, courbes d'apprentissage, corrélations |
| `preuves.py` | étapes, cible, constante, 15 regroupements, variables, filtres, W03 après août 1993, recalage |
| `comparaisons.py` | erreur par fenêtre, dix critères et leurs rangs, coût d'un mauvais réglage, capteurs bruités ou figés, éloignement du domaine d'apprentissage |
| `renforts.py` | un modèle renforcé par un autre : assemblages, duos, hybrides sur les résidus, correction par le dernier résidu mesuré |
| `transferts.py` | un regroupement renforcé par un autre : fusion, modèle donneur, puits jamais vu |
| `surapprentissage.py` | tirage au hasard, embargo, cible brouillée, courbes de complexité : le modèle surapprend-il ? |
| `marche_stricte.py` | marche avant stricte : à chaque tour, réglages et choix des modèles refaits avec le passé seul |
| `marche_stricte_suite.py` | intervalles à 95 %, modèle choisi d'après les tours passés, recalage sur la dernière WHP mesurée face à sa simple recopie |
| `marche_brute.py` | marche avant sur les journées brutes : filtre applicable le jour même, pompe en marche, journées que chaque règle écarte |
| `resultats/` | toutes les sorties, en CSV |
| `tableau/page/` | la page (structure, style, scripts) ; `tableau/construire.py` l'assemble |

## Protocole

1. Chaque modèle prédit la **cible physique** de son regroupement (WHP − FLP pour A, Pd − WHP pour B et C), après retrait d'une constante par puits et par installation apprise sur l'apprentissage seul.
2. Les réglages sont choisis sur la **validation** ; le modèle est ensuite mesuré une fois sur le **test** du découpage glissant (régime connu).
3. Les mêmes réglages sont rejoués en **marche avant** (régime à venir) : on apprend sur tout ce qui précède une fenêtre de 200 jours, on prédit la fenêtre. Rien n'est réglé sur la marche avant.
4. Erreur = écart absolu moyen sur la WHP, en psi ; dans B, chaque puits pèse autant.
5. Réserve sur le point 3 : la validation qui sert aux réglages couvre tout l'historique, donc des journées postérieures à certaines fenêtres prédites.
   La **marche avant stricte** refait tout avec le passé seul. C'est la note à annoncer.

## Résultats

| Regroupement | Le plus précis en régime connu | Le plus sûr en régime à venir | Meilleur compromis (connu / à venir) | Sans modèle (connu / à venir) |
|---|---|---|---|---|
| A · W01 | Arbre de décision, 4,6 psi | Splines additives, 15,0 psi | Splines additives, 7,3 / 15,0 | 11,1 / 36,4 |
| B · W02, W03, W05 | Réseau de neurones, 3,4 psi | Huber, 11,3 psi | k plus proches voisins, 3,9 / 12,2 | 5,9 / 15,0 |
| C · W04 | Extra-Trees, 7,7 psi | Huber, 20,9 psi | Gradient boosting, 8,6 / 25,5 | 16,7 / 34,1 |

- **Aucun modèle ne gagne sur les deux mesures.** Les modèles souples (arbres, voisins, réseau) sont les plus précis dans les régimes connus ; les modèles linéaires tiennent mieux dans le régime à venir.
- **Les résidus ne sont ni gaussiens, ni de dispersion constante, ni indépendants** : les trois hypothèses sont rejetées pour les 54 cas (18 modèles ou repères × 3 regroupements). Le biais, lui, n'est rejeté qu'une fois. Les intervalles sont donc construits sur des quantiles observés et des fenêtres entières tirées au sort.
- **En marche avant, l'essentiel de l'erreur est un décalage de niveau.** Une fois le niveau recalé sur les 7 premiers jours de la fenêtre, une simple constante fait 8,5 psi sur B, autant que les meilleurs modèles.

### Et le R² ?

R² sur la WHP, toutes les journées du regroupement réunies. Il est calculé pour tous les modèles (`resultats/metriques.csv`, colonne `r2`) et affiché
dans le tableau de bord. Il flatte : la WHP varie tant au fil de la vie d'un puits qu'une simple constante par installation obtient déjà un R² élevé.
D'où le R² « au-delà de la constante » : la part de ce que la constante laisse inexpliqué.

| Regroupement | Modèle | R² apprentissage | R² connu | R² à venir | Au-delà de la constante (connu / à venir) |
|---|---|---|---|---|---|
| A · W01 | Constante par installation | 0,799 | 0,656 | 0,672 | 0 / 0 |
| A · W01 | Splines additives | 0,988 | 0,983 | 0,884 | 0,95 / 0,65 |
| B · W02, W03, W05 | Constante par installation | 0,920 | 0,917 | 0,869 | 0 / 0 |
| B · W02, W03, W05 | k plus proches voisins | 1,000 | 0,998 | 0,971 | 0,98 / 0,78 |
| B · W02, W03, W05 | Huber | 0,995 | 0,992 | 0,975 | 0,90 / 0,81 |
| B · W02, W03, W05 | Moyenne des 3 meilleurs | | 0,999 | 0,987 | |
| C · W04 | Constante par installation | 0,623 | 0,623 | 0,510 | 0 / 0 |
| C · W04 | Gradient boosting | 0,998 | 0,979 | 0,892 | 0,94 / 0,78 |
| C · W04 | Empilement | | 0,979 | 0,938 | |

Un bon R² ne prouve pas l'absence de surapprentissage. Trois garde-fous : réglages choisis sur la validation et test lu une seule fois ; écart entre
apprentissage et test ; et surtout la marche avant, où le modèle prédit 200 jours qu'il n'a pas vus. C'est là que le surapprentissage se voit : les modèles
souples retiennent les régimes déjà vus (SVR : de 0,96 à 0,44 au-delà de la constante ; réseau de neurones : de 0,99 à 0,60), les modèles linéaires
tiennent mieux (Huber : de 0,90 à 0,81).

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
sur les seules journées antérieures à la fenêtre prédite, et refait de même tout choix de modèles. Erreurs en psi, régime à venir.

| Recette | A · W01 | B · W02, W03, W05 | C · W04 |
|---|---|---|---|
| Huber, réglages vus une fois → stricts | 19,5 → 19,7 | 11,3 → 10,4 | 20,9 → 23,0 |
| Moyenne des quinze modèles | 17,7 → 19,4 | 8,7 → 9,7 | 24,4 → 26,5 |
| Médiane des quinze modèles | 21,1 → 23,3 | 9,7 → 9,9 | 24,0 → 24,7 |
| Moyenne des 3 meilleurs de la validation | 12,2 → 24,9 | 9,0 → 16,2 | 27,9 → 34,0 |
| Modèle seul le plus précis sur les tours déjà joués | 22,3 | 15,0 | 26,9 |
| Intervalle à 95 % de Huber strict | 3,9 à 44,6 | 6,7 à 14,3 | 13,6 à 37,1 |
| R² de Huber strict | 0,793 | 0,979 | 0,880 |

- **Les réglages ne cachaient rien** : sur B, les modèles seuls bougent de −1,8 à +1,9 psi.
- **Choisir des modèles d'après leurs notes est fragile** : la moyenne des 3 meilleurs devait ses 9,0 psi sur B à un choix qui avait vu la suite.
  Refait avec le passé seul, il retient une fois la polynomiale, qui s'emballe : 16,2 psi. Choisir le modèle seul le plus précis sur les tours déjà joués ne vaut pas mieux.
- **Huber et la moyenne des quinze font jeu égal** : écart de −0,3 psi sur A (de −3,1 à 1,9), −0,7 sur B (de −3,8 à 2,4), +3,4 sur C (de −0,1 à 6,8). Aucun n'est établi.
- **W01** : 19,4 à 19,7 psi, contre 20,4 pour la constante seule. Sans mesure récente, W01 n'est pas prédit de façon fiable.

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
| W02 + W03 + W05 ensemble | Équivalent à un modèle par puits | Moins d'un psi d'écart, deux modèles au lieu de quatre |
| BSW, Choke, FLP | Confirmé | Sans BSW sur W04 : de 14,7 à 32,3 psi ; sans Choke sur W01 : de 12,7 à 27,7 psi |
| Pi | À revoir | Aucun gain établi ; sur W01, le retirer améliore la marche avant |
| Freq et Rate sur W01 | À revoir | Corrélées à 0,96 : une des deux suffit |
| Courant du variateur écarté de B | À revoir | L'ajouter ferait passer le modèle rigide de 12,6 à 8,5 psi en marche avant |
| Filtres | Confirmé pour mesurer juste, peu d'effet pour apprendre | Le modèle se trompe plusieurs fois plus sur une journée écartée que sur une journée gardée |
| W03 après août 1993 écarté | À nuancer | Avec une constante recalée sur 30 jours, le modèle rigide fait 8,8 psi sur les 120 jours suivants, puis décroche |
| Découpage glissant | Confirmé | Chronologique : 13 psi d'écart entre validation et test ; glissant : 0,7 |

## Renforts

Tout ce qui se choisit (membres, poids, dosage) se choisit sur la validation ; la mesure se fait sur le test et en marche avant.
La référence est le modèle seul retenu sur la validation. Un écart est dit établi quand son intervalle à 95 % exclut zéro.

**Un modèle renforcé par un autre** (`renforts.py`)

| Regroupement | Référence (connu / à venir) | Meilleur renfort du protocole ordinaire | Connu | À venir | Tient en protocole strict ? |
|---|---|---|---|---|---|
| A · W01 | Polynomiale de degré 2, 6,6 / 22,2 | Moyenne des 3 meilleurs | 6,0 | 12,2 | Non : 24,9 |
| B · W02, W03, W05 | k plus proches voisins, 3,9 / 12,2 | Moyenne des 3 meilleurs (k voisins, réseau, Extra-Trees) | 3,1 | 9,0 | Non : 16,2 |
| C · W04 | Extra-Trees, 7,7 / 27,8 | Empilement (linéaire, réseau, gradient boosting, Extra-Trees) | 8,5 | 19,8 | Non refait ; la moyenne des 3 meilleurs y passe de 27,9 à 34,0 |

- Les recettes qui **choisissent** leurs membres ou leurs poids sur la validation ne sont pas retenues : ce choix avait vu la suite (voir plus haut).
- La seule qui ne choisit rien, la **moyenne des quinze modèles**, tient : 4,6 psi en régime connu et 9,7 en régime à venir strict sur B.
- Un modèle souple appris sur les résidus d'un modèle linéaire aide W04 en régime à venir (Huber + k voisins : 17,9 psi, protocole ordinaire) mais coûte en régime connu.
- Le renfort le plus fort est la **dernière WHP mesurée** : prédiction recalée = dernière mesure + variation prédite par le modèle depuis. Rien n'est appris.
  Le bon repère est la simple recopie de cette mesure. Marche avant stricte, Huber, psi :

| Regroupement | Sans mesure | Veille : recopiée / recalé | 7 jours : recopiée / recalé | 28 jours : recopiée / recalé |
|---|---|---|---|---|
| A · W01 | 20,4 | 5,4 / 4,0 | 13,9 / 5,6 | 30,2 / 10,2 |
| B · W02, W03, W05 | 10,5 | 2,1 / 3,0 | 6,6 / 3,7 | 17,3 / 5,1 |
| C · W04 | 22,9 | 3,6 / 7,4 | 10,5 / 10,8 | 17,8 / 13,5 |

  Si la mesure date d'hier, la recopier suffit sur B et sur W04. Le modèle recalé prend l'avantage quand elle vieillit : établi dès la veille sur W01,
  à partir de 5 jours sur B, à 28 jours seulement sur W04. C'est un modèle recalé, fait pour combler les trous d'une jauge, pas un capteur virtuel pur.

**Un regroupement renforcé par un autre** (`transferts.py`)

- Sur 134 comparaisons (cible, donneur, méthode, sonde, mesure), 49 nuisent, 78 ne changent rien d'établi, 7 aident, dont 5 de moins de 1 psi.
- Fusionner W02, W03 et W05 avec W01 fait passer le modèle rigide de W01 de 12,7 à 83,9 psi. Le modèle d'un donneur appliqué tel quel échoue presque partout.
- Seule aide utile : des journées de W04 pesant 0,2 dans le modèle rigide de B, de 12,6 à 10,7 psi en régime à venir.
- Puits jamais vu, 30 journées d'historique, modèle rigide, formule de la colonne : le modèle des autres puits recalé sur le niveau du nouveau
  fait mieux que son niveau seul sur W02, W03 et W04 (100 journées suivantes : 3,1 contre 6,3 ; 43,4 contre 56,0 ; 22,4 contre 45,9), pas sur W05 (11,5 contre 2,2).

**Capteurs** (`comparaisons.py`) : un Pd figé coûte environ 90 psi sur B, un FLP figé environ 48 psi sur W01 ; avec 5 psi de bruit sur les pressions,
k plus proches voisins passe de 3,9 à 6,1 psi sur B. L'erreur suit l'éloignement du domaine d'apprentissage.

## Conclusion

Note de référence : la marche avant stricte.

- **Sans aucune mesure de WHP en service** : Huber seul, réappris sur tout l'historique du regroupement. Environ 10 psi sur B (de 7 à 14), 23 sur W04 (de 14 à 37),
  20 sur W01 (de 4 à 45, à peine mieux que la constante). La moyenne des quinze modèles fait jeu égal, sans rien avoir à choisir, au prix de quinze modèles à maintenir.
- **Avec une jauge qui a des trous** : Huber recalé sur la dernière WHP mesurée. Sur B, 3,7 psi avec une mesure de 7 jours, 5,1 avec une mesure de 28 jours.
  Mesure de la veille : la recopier suffit sur B et sur W04.
- **Ne pas choisir « le meilleur du moment »** : les deux façons de choisir d'après des notes échouent en protocole strict.
- **On garde** trois regroupements sans fusion, la cible physique, la constante par installation, le nettoyage du jeu d'apprentissage.
- **On change** : la marche avant stricte comme note annoncée ; un seul modèle linéaire robuste par regroupement, recalé dès qu'une mesure existe ;
  des alarmes plutôt qu'une prédiction sur les journées perturbées, sur Pd ou FLP figé et loin du domaine d'apprentissage ; variables à revoir (Pi, Freq ou Rate sur W01, courant du variateur sur B).
- **Corrigé depuis la première version** : elle recommandait la moyenne des 3 meilleurs sur B (9,0 psi) et un empilement sur W04. Ces recettes choisissaient
  leurs membres sur une validation qui couvre tout l'historique ; elles sont retirées.
- **Reste incertain** : W01 sans mesure ; le choix de Huber lui-même, fait en regardant ces résultats (sa note peut être un peu optimiste, celle de la moyenne des quinze non) ;
  un seul historique, de 1986 à 1996.

## Limites

- Peu de fenêtres : sur W01 (7 fenêtres), presque aucun écart entre modèles n'est établi.
- Le test a servi une fois, au choix de la longueur des fenêtres du découpage. Aucun réglage de modèle n'y a été fait.
- La marche avant inclut le changement d'installation de W04, prédit sans constante adaptée.
- Tous les modèles ont besoin de FLP, et B et C de Pd.
