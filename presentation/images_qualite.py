"""Images de la diapositive « qualité des données » : toutes les journées brutes, puis les journées retirées, étape par étape.

    python presentation/images_qualite.py

Écrit, à côté de ce script :
    qualite_brut.png          la WHP de chaque journée brute, une bande par puits (fond blanc, repères des années)
    qualite_etape1.png … 4    les journées retirées par chaque étape du nettoyage, en rouge sur fond transparent : même cadre que l'image
                              de base, elles se posent exactement dessus et apparaissent une à une au clic
    qualite.json              ce que la diapositive doit savoir : taille des images, étendue des années, bornes de WHP de chaque bande

Une journée sans mesure de WHP n'a pas de point : elle est marquée par un petit trait rouge au pied de la bande de son puits.
Sources : data/dataset/graphiques/serie_gardee.csv (journées gardées) et journees_reperees.csv (journées retirées, avec leur règle).
"""
import json, os
import numpy as np, pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ICI = os.path.dirname(os.path.abspath(__file__)); G = os.path.join(ICI, '..', 'data', 'dataset', 'graphiques')
PUITS = ['W01', 'W02', 'W03', 'W04', 'W05']; AN0, AN1 = 1986, 1997
LARGEUR, HAUTEUR, DPI = 5.55, 2.70, 320                 # taille de l'image sur la diapositive, en pouces
BRUT, ROUGE, REPERE = '#8AA4BF', '#C0392B', '#D9D9D9'


def charger():
    s = pd.read_csv(os.path.join(G, 'serie_gardee.csv')); pts = []
    for r in s.itertuples():
        for p in r.pts.split():
            j, v = p.split(':'); pts.append((r.puits, r.an + int(j) / 366, float(v)))
    gardees = pd.DataFrame(pts, columns=['puits', 't', 'whp'])
    r = pd.read_csv(os.path.join(G, 'journees_reperees.csv')); retirees = r[r.etape > 0][['puits', 't', 'whp', 'etape', 'code']]
    return gardees, retirees


def bornes(gardees, retirees):
    """Étendue de WHP de chaque bande : presque tout le brut, les rares valeurs extrêmes étant ramenées au bord."""
    b = {}
    for w in PUITS:
        v = np.concatenate([gardees[gardees.puits == w].whp, retirees[(retirees.puits == w) & retirees.whp.notna()].whp]); lo, hi = np.percentile(v, [.3, 99.7]); m = .08 * (hi - lo)
        b[w] = [float(lo - m), float(hi + m)]
    return b


def cadre(fond):
    fig = plt.figure(figsize=(LARGEUR, HAUTEUR), dpi=DPI); fig.patch.set_alpha(1 if fond else 0); axes = {}
    for k, w in enumerate(PUITS):
        ax = fig.add_axes([0, 1 - (k + 1) / 5 + .012, 1, 1 / 5 - .024]); ax.set_xlim(AN0, AN1); ax.axis('off'); ax.patch.set_alpha(0); axes[w] = ax
    return fig, axes


def main():
    gardees, retirees = charger(); b = bornes(gardees, retirees)
    # ---- l'image de base : tout le brut, d'une seule couleur
    fig, axes = cadre(True)
    fd = fig.add_axes([0, 0, 1, 1]); fd.set_xlim(AN0, AN1); fd.set_ylim(0, 1); fd.axis('off'); fd.set_zorder(-1)
    for a in range(AN0, AN1 + 1): fd.plot([a, a], [0, 1], color=REPERE, lw=.5)
    for k in range(6): fd.plot([AN0, AN1], [k / 5, k / 5], color=REPERE, lw=.5)
    for w, ax in axes.items():
        lo, hi = b[w]; ax.set_ylim(lo, hi)
        tout = pd.concat([gardees[gardees.puits == w][['t', 'whp']], retirees[(retirees.puits == w) & retirees.whp.notna()][['t', 'whp']]])
        ax.scatter(tout.t, np.clip(tout.whp, lo, hi), s=1.1, color=BRUT, linewidths=0)
    fig.savefig(os.path.join(ICI, 'qualite_brut.png'), dpi=DPI, facecolor='white'); plt.close(fig)
    # ---- une image par étape : seulement les journées qu'elle retire
    bilan = []
    for e in (1, 2, 3, 4):
        fig, axes = cadre(False); x = retirees[retirees.etape == e]
        for w, ax in axes.items():
            lo, hi = b[w]; ax.set_ylim(lo, hi); xw = x[x.puits == w]; avec, sans = xw[xw.whp.notna()], xw[xw.whp.isna()]
            ax.scatter(avec.t, np.clip(avec.whp, lo, hi), s=4.5, color=ROUGE, linewidths=0, zorder=3)
            for t in sans.t: ax.plot([t, t], [lo, lo + .16 * (hi - lo)], color=ROUGE, lw=.7, zorder=3)
        fig.savefig(os.path.join(ICI, f'qualite_etape{e}.png'), dpi=DPI, transparent=True); plt.close(fig)
        bilan.append(dict(etape=e, jours=int(len(x)), sans_whp=int(x.whp.isna().sum()), par_puits={w: int((x.puits == w).sum()) for w in PUITS}))
    json.dump(dict(largeur=LARGEUR, hauteur=HAUTEUR, an0=AN0, an1=AN1, puits=PUITS, bornes={w: [round(v) for v in b[w]] for w in PUITS}, etapes=bilan,
                   brut_avec_whp=int(len(gardees) + retirees.whp.notna().sum()), gardees=int(len(gardees)), retirees=int(len(retirees))),
              open(os.path.join(ICI, 'qualite.json'), 'w'), indent=1)
    print('écrit : qualite_brut.png, qualite_etape1.png à 4, qualite.json', bilan)


if __name__ == '__main__':
    main()
