"""Images de la diapositive « pair plot » : les deux panneaux du pair plot des pressions qu'on commente, en grand, avec leurs calques.

    python presentation/images_exploration.py

Le pair plot complet croise Pd, Pi, la pression de ligne et la WHP deux à deux ; à la taille d'une diapositive ses panneaux sont illisibles.
On n'en garde que deux, WHP face à Pd (« pd ») et WHP face à la pression de ligne (« flp »), une couleur par puits, un point par journée,
sans tirage. La diapositive s'anime : pour chaque panneau, quatre images de même taille qui se superposent au pixel près.
  exploration_<p>_brut.png    les 9 469 journées du fichier d'origine, telles quelles ;
  exploration_<p>_rouge.png   calque transparent : en rouge, ce que le nettoyage retire (la journée) ou efface (la valeur de Pd, quand la
                              jauge lit la pression d'entrée alors que la pompe tourne) ;
  exploration_<p>_net.png     les journées gardées, mêmes axes ; opaque, elle recouvre les deux précédentes ;
  exploration_<p>_motif.png   calque transparent : ce qu'on lit une fois le rouge parti. Pour « pd », la droite ajustée de W02, W03 et W05,
                              une par puits (W04 se courbe et W01 ne bouge presque pas : pas de droite pour eux) ; pour « flp », la droite
                              WHP = FLP en pointillé.
  exploration.json            la taille des images, le cadre du tracé, les bornes des axes et la place du « mur rouge ».
Les chiffres qui accompagnent les images (corrélations, pentes) sont calculés par donnees_ppt.py.
"""
import json, os, sys, warnings
import numpy as np, pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator

ICI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(ICI, '..', 'data', 'dataset'))
PUITS = ['W01', 'W02', 'W03', 'W04', 'W05']; COUL = dict(W01='#E87722', W02='#243746', W03='#9CC3E6', W04='#7AA300', W05='#006EB9')
NOMS = dict(Pd_psia='Pd (psia)', Pi_psia='Pi (psia)', FLP_psig='FLP (psig)', WHP_psig='WHP (psig)'); COLS = list(NOMS)
GRIS, SOMBRE, REPERE, ROUGE, DPI = '#595959', '#243746', '#D9D9D9', '#C0392B', 320
LARGEUR, HAUTEUR = 4.30, 2.08                                           # taille de chaque image sur la diapositive, en pouces
CADRE = dict(gauche=.50 / LARGEUR, bas=.40 / HAUTEUR, largeur=(LARGEUR - .50 - .08) / LARGEUR, hauteur=(HAUTEUR - .40 - .07) / HAUTEUR)   # le tracé dans l'image, en fraction
PANNEAUX = dict(pd=('Pd_psia', 'WHP_psig'), flp=('FLP_psig', 'WHP_psig'))


def nettoyage():
    from construire_dataset import nettoyer
    with warnings.catch_warnings():
        warnings.simplefilter('ignore'); d, _ = nettoyer()
    return d


def gardees():
    """Les journées gardées par le nettoyage, avec leurs valeurs valides (une valeur effacée est vide)."""
    d = nettoyage(); return d[d.regle == ''].copy()


def jours():
    """Toutes les journées du fichier d'origine, avec leurs valeurs d'origine ; ok_<variable> dit si la journée est gardée et la valeur valide."""
    from construire_dataset import BRUT
    d = nettoyage(); b = pd.read_csv(BRUT, parse_dates=['Date']).sort_values(['Well', 'Date']).reset_index(drop=True)
    assert (b.Well.to_numpy() == d.Well.to_numpy()).all() and (b.Date.to_numpy() == d.Date.to_numpy()).all()
    j = b[['Well', 'Date'] + COLS].copy(); j['regle'] = d.regle.to_numpy()
    for v in COLS: j['ok_' + v] = (j.regle == '') & d[v].notna().to_numpy()
    return j


def image(j, cle, bornes, mode, traits=()):
    """Une image du panneau cle. mode : 'brut' (toutes les journées), 'rouge' (calque : les journées écartées), 'net' (les journées gardées),
    'motif' (calque : les traits). traits : des dictionnaires (x0, y0, x1, y1, tirets, etiquette)."""
    vx, vy = PANNEAUX[cle]; calque = mode in ('rouge', 'motif')
    fig = plt.figure(figsize=(LARGEUR, HAUTEUR), dpi=DPI); ax = fig.add_axes([CADRE['gauche'], CADRE['bas'], CADRE['largeur'], CADRE['hauteur']])
    ax.set_xlim(*bornes[vx]); ax.set_ylim(*bornes[vy]); ok = j['ok_' + vx] & j['ok_' + vy]
    if calque: ax.axis('off')
    else:
        for cote in ('top', 'right'): ax.spines[cote].set_visible(False)
        for cote in ('left', 'bottom'): ax.spines[cote].set_color(REPERE)
        ax.tick_params(colors=GRIS, labelsize=8, pad=2); ax.grid(color='#EFEFEF', lw=.5); ax.set_axisbelow(True)
        ax.xaxis.set_major_locator(MaxNLocator(5)); ax.yaxis.set_major_locator(MaxNLocator(4))
        ax.set_xlabel(NOMS[vx], fontsize=9, color=GRIS, labelpad=2); ax.set_ylabel(NOMS[vy], fontsize=9, color=GRIS, labelpad=2)
        for w in PUITS:
            p = j[j.Well == w] if mode == 'brut' else j[(j.Well == w) & ok]; ax.scatter(p[vx], p[vy], s=3.6, color=COUL[w], alpha=.5, linewidths=0)
    if mode == 'rouge':
        p = j[~ok].dropna(subset=[vx, vy]); ax.scatter(p[vx], p[vy], s=4.2, color=ROUGE, alpha=.85, linewidths=0)
    for t in traits:
        ax.plot([t['x0'], t['x1']], [t['y0'], t['y1']], ls=(0, (4, 3)) if t.get('tirets') else '-', lw=1.1, color=GRIS if t.get('tirets') else SOMBRE, solid_capstyle='round')
        if t.get('etiquette'):                                           # le nom du trait, couché le long du trait, juste dessous
            texte, x_ = t['etiquette']; y_ = t['y0'] + (t['y1'] - t['y0']) * (x_ - t['x0']) / (t['x1'] - t['x0'])
            pente = (t['y1'] - t['y0']) / (bornes[vy][1] - bornes[vy][0]) * CADRE['hauteur'] * HAUTEUR / ((t['x1'] - t['x0']) / (bornes[vx][1] - bornes[vx][0]) * CADRE['largeur'] * LARGEUR)
            ax.text(x_, y_ - .035 * (bornes[vy][1] - bornes[vy][0]), texte, rotation=np.degrees(np.arctan(pente)), rotation_mode='anchor', ha='center', va='top', fontsize=8, color=GRIS, style='italic')
    fig.savefig(os.path.join(ICI, f'exploration_{cle}_{mode}.png'), dpi=DPI, transparent=calque, facecolor='none' if calque else 'white'); plt.close(fig)


def main():
    j = jours()
    plt.rcParams.update({'font.family': ['Carlito', 'DejaVu Sans'], 'font.size': 8, 'axes.linewidth': .6, 'xtick.major.width': .5, 'ytick.major.width': .5, 'xtick.major.size': 2, 'ytick.major.size': 2})
    bornes = {v: (j[v].quantile(.002), j[v].quantile(.998)) for v in COLS}; bornes = {v: (lo - .05 * (hi - lo), hi + .05 * (hi - lo)) for v, (lo, hi) in bornes.items()}   # mêmes axes avant et après
    net = j[j.ok_Pd_psia & j.ok_WHP_psig]; droites, pentes = [], {}
    for w in ('W02', 'W03', 'W05'):                                      # la droite de chaque puits, ajustée sur ses seules journées et tracée sur l'étendue de son Pd
        g = net[net.Well == w]; a, b = np.polyfit(g.Pd_psia, g.WHP_psig, 1); x0, x1 = g.Pd_psia.quantile(.002) - 25, g.Pd_psia.quantile(.998) + 25
        droites.append(dict(x0=x0, y0=a * x0 + b, x1=x1, y1=a * x1 + b)); pentes[w] = round(float(a), 2)
    lo, hi = max(bornes['FLP_psig'][0], bornes['WHP_psig'][0]), min(bornes['FLP_psig'][1], bornes['WHP_psig'][1])
    motifs = dict(pd=droites, flp=[dict(x0=lo, y0=lo, x1=hi, y1=hi, tirets=True, etiquette=('WHP = FLP', lo + .80 * (hi - lo)))])
    for cle in PANNEAUX:
        for mode in ('brut', 'rouge', 'net'): image(j, cle, bornes, mode)
        image(j, cle, bornes, 'motif', motifs[cle])
    # le « mur rouge » : les journées gardées dont la valeur de Pd est effacée (la jauge lit la pression d'entrée)
    mur = j[(j.regle == '') & ~j.ok_Pd_psia].dropna(subset=['Pd_psia', 'WHP_psig']); compte = {}
    for cle, (vx, vy) in PANNEAUX.items():
        t = j.dropna(subset=[vx, vy]); compte[cle] = dict(traces=len(t), rouges=int((~(t['ok_' + vx] & t['ok_' + vy])).sum()))
    json.dump(dict(taille=[LARGEUR, HAUTEUR], cadre=CADRE, bornes={v: [round(float(u), 1), round(float(w), 1)] for v, (u, w) in bornes.items()}, points=compte,
                   mur=dict(pd=[round(float(mur.Pd_psia.quantile(.01)), 0), round(float(mur.Pd_psia.quantile(.99)), 0)], whp=[round(float(mur.WHP_psig.quantile(.01)), 0), round(float(mur.WHP_psig.quantile(.99)), 0)])),
              open(os.path.join(ICI, 'exploration.json'), 'w'), indent=1)
    print('écrit : exploration_{pd,flp}_{brut,rouge,net,motif}.png, exploration.json', dict(jours=len(j), gardees=int((j.regle == '').sum()), points=compte, pentes=pentes))


if __name__ == '__main__':
    main()
