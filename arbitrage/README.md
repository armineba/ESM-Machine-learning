# Arbitrage — regroupement des puits et variables à conserver

Ce dossier prépare deux décisions, à prendre avant de construire le jeu de données de modélisation :

1. **le regroupement des puits** : de 1 à 5 modèles ;
2. **les variables à conserver**, modèle par modèle.

Ouvrir `interface_arbitrage.html` dans un navigateur (fichier autonome, aucune installation). Chaque décision y propose trois options chiffrées, un regroupement libre et un récapitulatif à copier.

| Fichier | Rôle |
|---|---|
| `interface_arbitrage.html` | l'interface, données incluses |
| `analyse_arbitrage.py` | calcule tout ce que l'interface affiche, à partir de `data/DB_ESP_clean.csv` |
| `arbitrage_data.json` | sortie de l'analyse |
| `construire_interface.py` | assemble l'interface à partir de `gabarit/` et du JSON |
| `gabarit/` | style, structure et script de la page |

```bash
python arbitrage/analyse_arbitrage.py        # 8 à 12 minutes ; résultats intermédiaires gardés dans arbitrage/.cache
python arbitrage/construire_interface.py
```

Bibliothèques : `numpy`, `pandas`, `scikit-learn`.

## Ce que l'analyse établit

- **Une grandeur physique simplifie le problème : la colonne, `Pd − WHP`.** C'est le poids du fluide dans le tubing, plus les frottements. Elle contient la cible (`WHP = Pd − colonne`), la constante ajoutée aux pressions de chaque puits s'y annule, et elle varie bien moins que la WHP (écart-type de 14 psi sur W02 et 25 psi sur W05, contre 37 et 107 psi pour leur WHP).
- **Prédire la colonne plutôt que la WHP** fait passer l'erreur de la même sonde par arbres de 9,6 à 7,3 psi par blocs, et de 47,9 à 25,1 psi en marche avant (un modèle par puits).
- **Chaque puits a sa constante de colonne** (1 322 à 2 368 psi) : un modèle commun doit la retirer, sinon il confond les puits.
- **W03 change d'installation en août 1993** : sa colonne passe de 1 742 à 2 281 psi et la température à l'entrée de la pompe de 71,4 à 80,5 °C. Les 257 journées qui suivent sont mises de côté dans l'analyse (le notebook n'écartait que les 106 dernières).
- **Regroupement.** Aucun regroupement ne gagne plus de 1,9 psi sur un test. W02 + W05 est la seule association qui ne pénalise aucun de ses puits. Un modèle unique pour les cinq puits coûte de 1,4 à 34,3 psi selon la sonde et le test.
- **Variables.** Fréquence, débit, courants, charge des groupes et température en tête décrivent toutes le régime de pompage. Hors de la chaîne hydraulique (FLP, Pd, Pi, Freq, Choke, Rate, BSW), aucune candidate n'apporte un gain régulier d'un puits à l'autre.

## Méthode, en bref

- **Jeu d'analyse** : 8 972 journées sur les 9 266 du jeu propre (sans 35 pics isolés de la cible, 257 journées de W03 après le changement d'installation, 2 journées sans pression de ligne). Ce tri est provisoire.
- **Sondes** : un modèle souple (arbres boostés) et un modèle rigide (régression linéaire), identiques pour toutes les options. Ce ne sont pas les modèles du projet.
- **Tests** : par blocs de 60 jours retirés, et en marche avant (on prédit la suite de l'historique sans l'avoir vue).
- **Écarts** : intervalle à 90 % par rééchantillonnage de blocs de 30 jours ; un écart compte s'il exclut zéro et dépasse 0,5 psi.
