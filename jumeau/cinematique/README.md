# Cinématique 3D : cinq puits, une pression à ne jamais perdre de vue

Un film de 3 min 19 qui présente le projet : le champ, un puits ESP en surface et au fond, la méthode pas à pas
(regroupements et leurs raisons, entrées, façon de noter, réglages, quinze modèles), la comparaison des modèles
regroupement par regroupement, le modèle retenu, trois scénarios où il sert (jauge muette, jauge qui dérive, longue panne),
puis un bilan qui dit aussi ses limites.

Tout est calculé ici, sans moteur 3D ni bibliothèque : un petit moteur de rendu WebGL2 écrit à la main, filmé image par
image dans un navigateur sans carte graphique, puis monté avec ffmpeg.

## Ce qui est mesuré, ce qui est simulé

- **Mesuré sur l'historique** : tous les chiffres affichés. Erreurs des quinze modèles en régime connu (test) et en régime
  à venir (marche avant stricte), essais de réglages, effectifs, écarts après 21 et 100 jours sans jauge, délai de détection
  d'une dérive, fausses alertes par an. Ils viennent de `modelisation/resultats/` : `metriques.csv`, `marche_stricte.csv`,
  `essais.csv`, `preuves.csv`, `bascule_pannes.csv` et `bascule_detection.csv`. Le repère « sans modèle » en régime à venir
  (médiane passée de la cible, par puits et par installation) est recalculé dans `donnees.py`.
- **Simulé** : les courbes des trois scénarios. La vraie pression y est une trajectoire inventée (paliers, manœuvres).
  L'erreur du capteur virtuel est une suite réelle de résidus de Huber sur le même puits ; celle de la règle simple est la
  variation réelle de la perte de charge sur les mêmes journées. La période réelle est choisie pour ressembler aux moyennes
  mesurées, pas pour flatter le modèle (`donnees.py`).
- **Inventé** : le décor. Les données ne décrivent pas le site : relief, plateformes, installation centrale, torche et
  mât de service dressé sur chacun des cinq puits sont une mise en scène (les cinq puits sont identiques : arbre de vannes
  au pied d'un mât de 30 m sur camion porteur). Dans la coupe du puits, les diamètres sont grossis.

Chaque erreur en psi est suivie de son pourcentage, rapporté à la WHP médiane du regroupement (A 198,5 psi, B 271,5 psi,
C 392,4 psi). Pour l'essai de regroupement de W02 à W05, la référence est la moyenne des médianes des quatre puits.

## Les fichiers

| Fichier | Rôle |
|---|---|
| `donnees.py` | Prépare les séries des scénarios et les chiffres affichés (`donnees.json`, `donnees.js`) |
| `moteur.js` | Moteur de rendu : géométrie, éclairage, ombres, ciel, brume, occlusion, profondeur de champ, halo |
| `decor_tete.js` | Pièces : arbre de vannes, cabine, transformateur, passerelle, treillis du mât |
| `decor_site.js` | Le site : cinq plateformes identiques (arbre de vannes et mât de service), lignes, installation centrale, relief |
| `decor_coupe.js` | La maquette en coupe du puits et la pompe immergée |
| `film_base.js` | Ambiances selon l'heure, assemblage de la scène |
| `film_outils.js` | Outils communs aux plans : formats, tracés, étiquettes épinglées sur la scène |
| `film_ml.js` | La partie méthode : regroupements, entrées, notation, réglages, quinze modèles, comparaisons, modèle retenu |
| `film_plans.js` | Le déroulé : caméras, textes, scénarios ; `frame(t)` dessine l'image de l'instant `t` |
| `film.html`, `style.css` | La page filmée |
| `rendu.py` | Filme plan par plan, un fichier par plan dans `plans/` |
| `voir.py` | Rend quelques instants pour les regarder avant de tout filmer |

## Refaire le film

```bash
python jumeau/cinematique/donnees.py                 # après modelisation/bascule.py et marche_stricte.py
python jumeau/cinematique/voir.py t 3.5 27 66        # trois instants, dans vues/
python jumeau/cinematique/rendu.py                   # tous les plans (compter 30 à 60 minutes sur deux cœurs)
cd jumeau/cinematique/plans && for p in titre champ tete descente groupes entrees jugement reglages modeles compA compB compC retenu s1 s2 s3 bilan fin; do echo "file '$p.mp4'"; done > liste.txt
ffmpeg -f concat -safe 0 -i liste.txt -c copy ../cinematique.mp4
```

Il faut Python avec Playwright (Chromium) et ffmpeg. Les polices utilisées sont Anton et DM Sans.

## Limites

Le rendu est fait par logiciel, sans carte graphique : ce n'est pas le niveau d'un moteur de jeu. Le film n'a pas de son.

Un mât de service sur chaque puits en production est un choix de mise en scène : sur un vrai champ, un tel appareil ne
vient que pour changer la pompe.

Un défaut de la première version (des carrés noirs sur quelques images) venait de pixels au calcul invalide, étalés par les
flous du halo. Les nuanceurs sont corrigés et protégés (`sain()` dans `moteur.js`).
