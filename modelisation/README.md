# Modélisation de la WHP — seize modèles par regroupement, et nos choix à l'épreuve

Suite du jeu de données (`data/dataset/`). Trois regroupements issus de l'arbitrage : **A** = W01, **B** = W02 + W03 + W05, **C** = W04.

Ouvrir `tableau_de_bord.html` dans un navigateur : fichier autonome, aucune installation. Cinq parties : classement des modèles, diagnostic d'un modèle (résidus, loi, dispersion, mémoire, intervalles), variables, nos choix à l'épreuve, méthode et limites.

```bash
python modelisation/entrainer.py      # 4 min  : 16 modèles + 2 repères par regroupement, réglés sur la validation
python modelisation/diagnostics.py    # 30 s   : résidus, tests statistiques, intervalles
python modelisation/variables.py      # 2 min  : importance, effets, courbes d'apprentissage, redondance
python modelisation/preuves.py        # 4 min  : chaque choix contre ses alternatives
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
| `resultats/` | toutes les sorties, en CSV |
| `tableau/page/` | la page (structure, style, scripts) ; `tableau/construire.py` l'assemble |

## Protocole

1. Chaque modèle prédit la **cible physique** de son regroupement (WHP − FLP pour A, Pd − WHP pour B et C), après retrait d'une constante par puits et par installation apprise sur l'apprentissage seul.
2. Les réglages sont choisis sur la **validation** ; le modèle est ensuite mesuré une fois sur le **test** du découpage glissant (régime connu).
3. Les mêmes réglages sont rejoués en **marche avant** (régime à venir) : on apprend sur tout ce qui précède une fenêtre de 200 jours, on prédit la fenêtre. Rien n'est réglé sur la marche avant.
4. Erreur = écart absolu moyen sur la WHP, en psi ; dans B, chaque puits pèse autant.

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

| Regroupement | Référence (connu / à venir) | Meilleur renfort | Connu | À venir | Établi ? |
|---|---|---|---|---|---|
| A · W01 | Polynomiale de degré 2, 6,6 / 22,2 | Moyenne des 3 meilleurs | 6,0 | 12,2 | Non : 6 ou 7 fenêtres ne départagent rien |
| B · W02, W03, W05 | k plus proches voisins, 3,9 / 12,2 | Moyenne des 3 meilleurs (k voisins, réseau, Extra-Trees) | 3,1 | 9,0 | Oui, sur les deux mesures |
| C · W04 | Extra-Trees, 7,7 / 27,8 | Empilement (linéaire, réseau, gradient boosting, Extra-Trees) | 8,5 | 19,8 | Oui en régime à venir, pas en régime connu |

- Un modèle souple appris sur les résidus d'un modèle linéaire aide W04 en régime à venir (Huber + k voisins : 17,9 psi) mais coûte en régime connu.
- Le renfort le plus fort est la dernière WHP mesurée : corriger la prédiction par le résidu constaté 1 à 7 jours plus tôt fait passer
  Huber, sur B en régime à venir, de 11,3 à 4,0 psi (mesure de la veille) ou 4,7 psi (mesure de 7 jours) ; les splines, sur W01, de 15,0 à 6,4 ;
  Huber, sur W04, de 20,6 à 14,9. Cela suppose une mesure récente de la WHP : c'est un modèle recalé, plus un capteur virtuel pur.

**Un regroupement renforcé par un autre** (`transferts.py`)

- Sur 134 comparaisons (cible, donneur, méthode, sonde, mesure), 49 nuisent, 78 ne changent rien d'établi, 7 aident, dont 5 de moins de 1 psi.
- Fusionner W02, W03 et W05 avec W01 fait passer le modèle rigide de W01 de 12,7 à 83,9 psi. Le modèle d'un donneur appliqué tel quel échoue presque partout.
- Seule aide utile : des journées de W04 pesant 0,2 dans le modèle rigide de B, de 12,6 à 10,7 psi en régime à venir.
- Puits jamais vu, 30 journées d'historique, modèle rigide, formule de la colonne : le modèle des autres puits recalé sur le niveau du nouveau
  fait mieux que son niveau seul sur W02, W03 et W04 (100 journées suivantes : 3,1 contre 6,3 ; 43,4 contre 56,0 ; 22,4 contre 45,9), pas sur W05 (11,5 contre 2,2).

**Capteurs** (`comparaisons.py`) : un Pd figé coûte environ 90 psi sur B, un FLP figé environ 48 psi sur W01 ; avec 5 psi de bruit sur les pressions,
k plus proches voisins passe de 3,9 à 6,1 psi sur B. L'erreur suit l'éloignement du domaine d'apprentissage.

## Conclusion

- **Sans mesure récente de la WHP** : splines additives seules sur W01 (7,3 / 15,0 psi), moyenne des 3 meilleurs sur B (3,1 / 9,0), empilement sur W04 (8,5 / 19,8).
- **Avec une WHP mesurée dans les 7 derniers jours** : un modèle linéaire robuste corrigé par son dernier résidu (B : 4,0 à 4,7 psi en régime à venir).
- **On garde** trois regroupements sans fusion, la cible physique, la constante par installation, et deux juges : test glissant et marche avant.
- **On change** : assemblage sur B et W04 ; recalage dès qu'une mesure existe ; alarmes sur Pd ou FLP figé et sur l'éloignement du domaine ; variables à revoir (Pi, Freq ou Rate sur W01, courant du variateur sur B).
- **Reste incertain** : W01 (trop peu de fenêtres), W04 en régime à venir (15 à 20 psi), un puits nouveau.

## Limites

- Peu de fenêtres : sur W01 (7 fenêtres), presque aucun écart entre modèles n'est établi.
- Le test a servi une fois, au choix de la longueur des fenêtres du découpage. Aucun réglage de modèle n'y a été fait.
- La marche avant inclut le changement d'installation de W04, prédit sans constante adaptée.
- Tous les modèles ont besoin de FLP, et B et C de Pd.
