# Cinématique 3D : cinq puits, une pression à ne jamais perdre de vue

Un film d'environ deux minutes qui présente le projet : le champ, un puits ESP en surface et au fond, le modèle retenu,
trois scénarios où il sert (jauge muette, jauge qui dérive, longue panne), puis un bilan qui dit aussi ses limites.

Tout est calculé ici, sans moteur 3D ni bibliothèque : un petit moteur de rendu WebGL2 écrit à la main, filmé image par
image dans un navigateur sans carte graphique, puis monté avec ffmpeg.

## Ce qui est mesuré, ce qui est simulé

- **Mesuré sur l'historique** (marche avant stricte, journées jamais vues) : tous les chiffres affichés. Erreurs du modèle,
  écarts après 21 et 100 jours sans jauge, délai de détection d'une dérive, fausses alertes par an. Ils viennent de
  `modelisation/resultats/marche_stricte.csv`, `bascule_pannes.csv` et `bascule_detection.csv`.
- **Simulé** : les courbes des trois scénarios. La vraie pression y est une trajectoire inventée (paliers, manœuvres).
  L'erreur du capteur virtuel est une suite réelle de résidus de Huber sur le même puits ; celle de la règle simple est la
  variation réelle de la perte de charge sur les mêmes journées. La période réelle est choisie pour ressembler aux moyennes
  mesurées, pas pour flatter le modèle (`donnees.py`).
- **Inventé** : le décor. Les données ne décrivent pas le site : relief, plateformes, installation centrale, torche et
  appareil de reprise sur W01 sont une mise en scène. Dans la coupe du puits, les diamètres sont grossis.

Chaque erreur en psi est suivie de son pourcentage, rapporté à la WHP médiane du regroupement (A 198,5 psi, B 271,5 psi,
C 392,4 psi).

## Les fichiers

| Fichier | Rôle |
|---|---|
| `donnees.py` | Prépare les séries des scénarios et les chiffres affichés (`donnees.json`, `donnees.js`) |
| `moteur.js` | Moteur de rendu : géométrie, éclairage, ombres, ciel, brume, occlusion, profondeur de champ, halo |
| `decor_tete.js` | Pièces : arbre de vannes, cabine, transformateur, passerelle, mât en treillis |
| `decor_site.js` | Le site : cinq plateformes, appareil de reprise, lignes, installation centrale, relief |
| `decor_coupe.js` | La maquette en coupe du puits et la pompe immergée |
| `film_base.js` | Ambiances selon l'heure, assemblage de la scène |
| `film_plans.js` | Le déroulé : caméras, textes, tracés ; `frame(t)` dessine l'image de l'instant `t` |
| `film.html`, `style.css` | La page filmée |
| `rendu.py` | Filme plan par plan, un fichier par plan dans `plans/` |
| `voir.py` | Rend quelques instants pour les regarder avant de tout filmer |

## Refaire le film

```bash
python jumeau/cinematique/donnees.py                 # après modelisation/bascule.py et marche_stricte.py
python jumeau/cinematique/voir.py t 3.5 27 66        # trois instants, dans vues/
python jumeau/cinematique/rendu.py                   # tous les plans (compter 25 à 40 minutes sur deux cœurs)
cd jumeau/cinematique/plans && for p in titre champ tete descente modele s1 s2 s3 bilan fin; do echo "file '$p.mp4'"; done > liste.txt
ffmpeg -f concat -safe 0 -i liste.txt -c copy ../cinematique.mp4
```

Il faut Python avec Playwright (Chromium) et ffmpeg. Les polices utilisées sont Anton et DM Sans.

## Limites

Le rendu est fait par logiciel, sans carte graphique : ce n'est pas le niveau d'un moteur de jeu. Le film n'a pas de son.
