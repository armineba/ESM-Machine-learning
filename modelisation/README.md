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

## Limites

- Peu de fenêtres : sur W01 (7 fenêtres), presque aucun écart entre modèles n'est établi.
- Le test a servi une fois, au choix de la longueur des fenêtres du découpage. Aucun réglage de modèle n'y a été fait.
- La marche avant inclut le changement d'installation de W04, prédit sans constante adaptée.
- Tous les modèles ont besoin de FLP, et B et C de Pd.
