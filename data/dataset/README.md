# Jeu de données de modélisation — puits ESP

Produit par `construire_dataset.py` à partir du fichier brut `DB_ESP_wells.csv`. Relancer le script réécrit tous les fichiers.

```bash
python data/dataset/construire_dataset.py      # quelques secondes
python data/dataset/analyse_decoupage.py       # environ 7 minutes, facultatif : refait l'analyse du découpage
```

## Périmètre

Trois modèles, selon l'arbitrage du 3 décembre 2026. La cible est `WHP_psig`.

| Modèle | Puits | Variables retenues | Fichiers |
|---|---|---|---|
| A | W01 | `FLP_psig`, `Pi_psia`, `BSW`, `Choke`, `Freq`, `Rate` | `A_W01_train.csv`, `_val.csv`, `_test.csv` |
| B | W02, W03, W05 | `FLP_psig`, `Pd_psia`, `Pi_psia`, `BSW`, `Choke` | `B_W02-W03-W05_train.csv`, `_val.csv`, `_test.csv` |
| C | W04 | `FLP_psig`, `Pd_psia`, `Pi_psia`, `BSW`, `Choke`, `Freq`, `Rate` | `C_W04_train.csv`, `_val.csv`, `_test.csv` |

| Modèle | Apprentissage | Validation | Test | Total |
|---|---|---|---|---|
| A | 793 | 171 | 169 | 1 133 |
| B | 3 457 | 745 | 741 | 4 943 |
| C | 1 770 | 379 | 380 | 2 529 |

## Charger un modèle

```python
import pandas as pd
train = pd.read_csv('data/dataset/B_W02-W03-W05_train.csv', parse_dates=['Date'])
val   = pd.read_csv('data/dataset/B_W02-W03-W05_val.csv',   parse_dates=['Date'])
test  = pd.read_csv('data/dataset/B_W02-W03-W05_test.csv',  parse_dates=['Date'])

entrees = ['dP_ligne', 'DPp', 'Pi_FLP', 'BSW', 'Choke']          # modèle B
# prédire la colonne, puis revenir à la cible : WHP = Pd_psia − cible_colonne
# retirer d'abord une constante par puits et par installation, apprise sur train seul :
niveau = train.groupby(['Well', 'installation']).cible_colonne.median()
```

## Colonnes

| Colonne | Contenu |
|---|---|
| `Well`, `Date` | puits et jour |
| `WHP_psig` | **la cible** |
| `FLP_psig`, `Pi_psia`, `Pd_psia`, `BSW`, `Choke`, `Freq`, `Rate` | variables retenues (selon le modèle), nettoyées |
| `Pi_FLP` | `Pi − FLP`, entrée |
| `dP_ligne` | `Pd − FLP`, entrée (B, C) |
| `DPp` | `Pd − Pi`, pression ajoutée par la pompe, entrée (B, C) |
| `cible_colonne` | `Pd − WHP` (B, C). **Contient la cible** : à prédire, jamais en entrée |
| `cible_duse` | `WHP − FLP` (A). **Contient la cible** : à prédire, jamais en entrée |
| `installation` | 1 ; 2 pour W04 à partir du 9 juillet 1989 (saut de colonne au redémarrage) |
| `periode` | numéro de la période de marche dans le puits (nouvelle période après 5 jours sans journée gardée) |
| `fenetre` | numéro de la fenêtre glissante dans le puits, croissant avec le temps |
| `jours_frontiere` | distance en jours à la journée la plus proche de l'autre côté de la frontière apprentissage / évaluation |

Les pressions entrent par leurs différences : la constante ajoutée aux pressions de chaque puits (35 à 135 psi) s'y annule.

## Filtres

9 469 lignes brutes, 8 605 journées gardées (90,9 %). Chaque journée exclue est dans `exclusions.csv` avec sa règle ; `bilan_filtres.csv` donne les effectifs par règle et par puits. Les seuils sont en tête de `construire_dataset.py`.

| Règle | Définition | Journées |
|---|---|---|
| E1 pas de cible | `WHP_psig` absente | 72 |
| E2 pompe à l'arrêt | courant ≤ 20 A ; si le courant manque, `Pd − Pi` ≤ 20 psi | 54 |
| E3 cible au plancher | WHP à moins de 5 psi de la constante du puits | 2 |
| E4 autre installation | W03 à partir du 1er août 1993 | 261 |
| E5 WHP sous la ligne | WHP inférieure à FLP de plus de 5 psi | 4 |
| E6 veille ou lendemain d'un arrêt | la journée touche un jour sans marche | 88 |
| E7 marche partielle | courant moyen sous 90 % de sa médiane sur 7 jours | 149 |
| E8 sortie de pompe hors norme | Pd à plus de 30 psi de sa médiane sur 7 jours | 188 |
| E9 cible aberrante | grandeur physique à plus de 150 psi de sa médiane sur 7 jours | 1 |
| E10 pression absente | FLP ou Pi manquante | 3 |
| E11 Pd indisponible | modèles B et C : jauge Pd en défaut | 42 |

Les graphiques du rapport (du brut au net, puits par puits) se retracent depuis `graphiques/` : `sources_graphiques.py` écrit `serie_gardee.csv` (la cible des journées gardées), `journees_reperees.csv` (chaque journée exclue, avec sa règle, son étape et les deux grandeurs que lisent E7 et E8) et `cascade.csv` (journées retirées et reste après chaque règle).

Les règles E6 à E8 repèrent les journées perturbées sans regarder la cible. Six valeurs de BSW isolées sont remplacées par du vide (`valeurs_effacees.csv`). Aucun vide n'est rempli : BSW 1 à 2 %, Rate 0,4 à 1,3 %, Freq 19 % sur W04.

## Découpage

70 % / 15 % / 15 % par **fenêtres glissantes** : dans chaque puits, chaque période de marche est coupée en fenêtres de 200 jours ; l'apprentissage ouvre la fenêtre, validation et test se partagent la fin (environ 28 jours chacun), dans un ordre qui alterne d'une fenêtre à l'autre.

- Un découpage chronologique unique place la validation et le test dans des régimes que l'apprentissage n'a pas vus : 96 % des journées de test y ont au moins une entrée hors de la plage d'apprentissage.
- Le découpage glissant mesure la précision dans les régimes connus. Il ne dit pas comment le modèle se comporte dans le régime à venir : pour cela, test en marche avant avec la colonne `fenetre` (apprendre sur tout ce qui précède une fenêtre, prédire la fenêtre entière).
- Des jours voisins se ressemblent. Pour mesurer ce que cette ressemblance apporte à un modèle, retirer de l'apprentissage les journées dont `jours_frontiere` est petit.

### Repères à battre

Erreur absolue moyenne sur WHP, en psi, moyenne des cinq puits (chaque puits pèse autant). Les sondes sont deux modèles à réglages fixes, définis dans `analyse_decoupage.py` ; elles servent de repère, pas de modèle livré.

| Prévision | Validation | Test | Marche avant |
|---|---|---|---|
| Une constante par puits et par installation | 27,1 | 27,9 | |
| Copie du jour d'apprentissage le plus proche | 9,3 | 9,1 | |
| Sonde rigide (régression linéaire) | 9,7 | 9,9 | 17,3 |
| Sonde souple (arbres boostés) | 6,2 | 6,4 | 20,3 |

Le classement des deux sondes s'inverse entre le découpage glissant et la marche avant : un modèle choisi sur la seule validation glissante sera le plus souple. Juger chaque modèle sur les deux. Régler sur la validation ; n'ouvrir le test qu'une fois, à la fin.

Les chiffres de cette analyse sont dans `analyse_decoupage.json`.
