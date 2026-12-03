# Données préparées — puits ESP

Ce dossier est produit par le notebook `data_preparation.ipynb` (à la racine du dépôt) à partir de `DB_ESP_wells.csv`. Relancer le notebook réécrit les deux fichiers.

> **Jeu de modélisation : voir `dataset/`.** Trois modèles (A = W01, B = W02 + W03 + W05, C = W04), filtres définitifs et découpage 70 / 15 / 15 par fenêtres glissantes. Il repart du fichier brut et remplace, pour la modélisation, les filtres et les drapeaux décrits ci-dessous.

| Fichier | Contenu |
|---|---|
| `DB_ESP_clean.csv` | 9 266 journées gardées (une ligne = un puits, un jour), 29 colonnes |
| `lignes_ecartees.csv` | les 203 journées écartées, avec la règle qui a écarté chacune |

## Charger le jeu propre

```python
import pandas as pd
d = pd.read_csv('data/DB_ESP_clean.csv', parse_dates=['Date'])
d = d[~d.regime_atypique]            # recommandé : écarter la fin de W03 (régime hors norme)
d = d[~d.pic_cible]                  # conseillé pour l'apprentissage : écarter les pics isolés de la cible
un_puits = d[d.Well == 'W04']        # recommandation du notebook : un modèle par puits
```

## Colonnes de `DB_ESP_clean.csv`

| Colonne | Contenu |
|---|---|
| `Well`, `Date` | puits (W01 à W05) et jour |
| `jour` | nombre de jours depuis la première journée gardée du puits |
| `periode` | numéro de la période de marche (nouvelle période après une interruption d'au moins 5 jours) |
| `WHP_psig` | **la cible** : pression en tête de puits |
| `Freq`, `Choke` | commandes : fréquence de la pompe (Hz), ouverture de la duse |
| `FLP_psig`, `Casing_Pr`, `WHT_degF` | surface : pression de ligne, pression d'annulaire, température en tête |
| `Pi_psia`, `Pd_psia` | pression à l'entrée et à la sortie de la pompe |
| `DPp` | `Pd − Pi`, pression ajoutée par la pompe (remplace `DP_psia`) |
| `Rate`, `BSW` | débit de liquide (barils par jour), part d'eau (%) |
| `VSD_amp`, `DH_amp`, `Volt_entree` | courant du variateur, courant au fond, tension d'alimentation : médiane des trois phases |
| `Ti_degC`, `Tm_degC`, `Vx_G`, `Vy_G`, `Ct_mA` | jauge de fond : températures, vibrations, courant d'instrumentation |
| `DG_kW` | somme de la charge des deux groupes électrogènes |
| `decalage` | constante `c` du puits (62, 108, 35, 94, 135 psi) : voir § 2.3 du notebook. Aucune valeur n'a été corrigée de cette constante |
| `pd_valide` | `False` si la jauge de sortie de pompe est en défaut ce jour-là (`Pd_psia` et `DPp` sont alors vides) |
| `stable` | `True` si la veille est présente et que ni la fréquence, ni `Pd`, ni `FLP` n'ont bougé franchement depuis |
| `pic_cible` | `True` si la WHP s'écarte de plus de 100 psi de sa médiane sur 7 jours |
| `regime_atypique` | `True` pour la fin de W03 (à partir du 3 février 1994) |

## Ce qui a été fait, en bref

- **Valeurs impossibles** (785) remplacées par du vide, sans supprimer la ligne : par exemple `Freq` ≈ 400, températures de fond au-delà de 150 °C.
- **Journées écartées** (203), selon quatre règles : pas de cible (72), pompe à l'arrêt (54), cible au plancher (2), pressions de fond incohérentes (75).
- **Cas discutables signalés par des drapeaux**, jamais supprimés : `stable`, `pic_cible`, `regime_atypique`, `pd_valide`. Le choix des filtres revient à l'étape de modélisation.
- Les vides restants sont laissés tels quels : aucun remplissage n'a été fait.

## À savoir avant de modéliser

- W01 n'a plus de `Pd_psia` ni de `DPp` à partir du 6 octobre 1991 (jauge en panne) : 41 % de présence seulement sur ce puits.
- `Freq` est absente 19 à 25 % du temps sur W03, W04 et W05.
- Valider par blocs de temps (par exemple 30 jours, ou par `periode`), jamais par tirage au hasard : deux jours voisins se ressemblent trop.
