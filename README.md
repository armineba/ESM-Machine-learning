# ESM 2026 — Prédire la pression en tête de puits (WHP) de puits ESP

Projet Machine Learning. Jeu de données : `DB_ESP_wells.csv` (5 puits, relevés journaliers).

## Contenu

| Fichier | Rôle |
|---|---|
| `1_data_exploration.ipynb` | Première exploration des données |
| `2_prediction_WHP.ipynb` | Le projet complet, exécuté : diagnostics, sélection, découpage, modèles, choix, test, limites |
| `jumeau_numerique/index.html` + `jumeau.json` | Jumeau numérique 3D : site simulé de 5 puits, modèle embarqué, comparaison avec / sans le modèle |
| `presentation/ESM_WHP_explique.pptx` | Deck pédagogique de 74 diapositives : la physique du puits, la donnée, les corrélations, chaque étape et chaque décision, glossaire et questions du jury |
| `jumeau_numerique/src/` | Sources du jumeau (`core.js` : modèle, moteur physique, simulation ; `scene3d.js` : rendu WebGL ; `ui.js` : interface) |

## Résultats

- Modèle retenu : moyenne d'une régression ridge par puits et d'un réseau de neurones (2 × 64), 9 variables physiques.
- Test officiel (1 385 journées, des mois entiers jamais vus) : R² 0,982, erreur moyenne 10,0 psi, erreur médiane 4,6 psi.
- Le score dépend du protocole : R² 0,983 en tirage aléatoire, 0,94 par blocs de 180 jours, 0,29 sur le futur sans recalage.
- Les modèles à base d'arbres font environ 3 psi de mieux en interpolation mais mémorisent ; capteur ré-ancré sur le futur à 7 jours : 9,4 psi pour le modèle retenu contre 13,4.

## Lancer

Notebook : `numpy`, `pandas`, `matplotlib`, `scipy`, `joblib`, `scikit-learn` ≥ 1.4. Une quinzaine de minutes sur 2 cœurs. Il écrit `jumeau_export.json`.

Jumeau numérique (la page charge `jumeau.json`, il faut donc un serveur local) :

```bash
cd jumeau_numerique
python -m http.server 8000      # puis ouvrir http://localhost:8000
```

Reconstruire la page après une nouvelle exécution du notebook :

```bash
python jumeau_numerique/src/build.py jumeau_numerique jumeau_export.json
```

## À garder en tête

- Les quatre derniers mois de W03 (autre pompe, 75 à 99 Hz) sont écartés de l'apprentissage ; le détecteur de domaine les classe hors domaine.
- Le bilan en barils du jumeau est une simulation ; il dépend surtout de l'hypothèse « production différée par essai de puits », réglable dans la page.
- Les débits simulés sont des ordres de grandeur : sur 35 manœuvres réelles, la pression est bien prévue, pas le débit.
- Débit et BSW : sur W01, le débit reste sur des paliers (valeur du dernier essai de puits) ; sur W03 à W05, il change presque chaque jour et c'est le BSW qui reste sur des paliers.
