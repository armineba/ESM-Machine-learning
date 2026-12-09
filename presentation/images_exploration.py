"""Images de la diapositive « pair plot » : les deux panneaux du pair plot des pressions qui portent le message, en grand.

    python presentation/images_exploration.py

Le pair plot complet croise Pd, Pi, la pression de ligne et la WHP deux à deux ; à la taille d'une diapositive ses panneaux sont illisibles.
On n'en garde que les deux qu'on commente, une couleur par puits, un point par journée, sans tirage :
  exploration_pd_brut.png   WHP face à Pd sur les 9 469 journées du fichier d'origine ; en rouge, ce que le nettoyage retire (la journée)
                            ou efface (la valeur de Pd, quand la jauge lit la pression d'entrée alors que la pompe tourne) ;
  exploration_pd_net.png    le même panneau, mêmes axes, sur les journées gardées ; un trait fin par puits pour W02, W03 et W05 : la droite
                            ajustée sur ses seules journées (W04 se courbe et W01 ne bouge presque pas : pas de droite pour eux) ;
  exploration_flp_net.png   WHP face à la pression de ligne sur les journées gardées ; en pointillé, la droite WHP = FLP ;
  exploration.json          le cadre du tracé dans l'image, les bornes des axes et la place du « mur rouge », pour poser les repères.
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
GRIS, REPERE, ROUGE, DPI = '#595959', '#D9D9D9', '#C0392B', 320
LARGEUR, HAUTEUR = 2.83, 1.92                                           # taille de chaque image sur la diapositive, en pouces
CADRE = dict(gauche=.44 / LARGEUR, bas=.37 / HAUTEUR, largeur=(LARGEUR - .44 - .07) / LARGEUR, hauteur=(HAUTEUR - .37 - .07) / HAUTEUR)   # le tracé dans l'image, en fraction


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


def panneau(j, vx, vy, bornes, fichier, brut=False, trait=None, etiquette=None, droites=()):
    """Un panneau du pair plot : vy face à vx. brut : toutes les journées, en rouge celles que le nettoyage écarte. trait : (x0, y0, x1, y1) en pointillé. droites : des (x0, y0, x1, y1) en trait plein."""
    fig = plt.figure(figsize=(LARGEUR, HAUTEUR), dpi=DPI); ax = fig.add_axes([CADRE['gauche'], CADRE['bas'], CADRE['largeur'], CADRE['hauteur']])
    for cote in ('top', 'right'): ax.spines[cote].set_visible(False)
    for cote in ('left', 'bottom'): ax.spines[cote].set_color(REPERE)
    ax.tick_params(colors=GRIS, labelsize=7.5, pad=2); ax.set_xlim(*bornes[vx]); ax.set_ylim(*bornes[vy]); ax.grid(color='#EFEFEF', lw=.5); ax.set_axisbelow(True)
    ok = j['ok_' + vx] & j['ok_' + vy]
    for w in PUITS:
        p = j[(j.Well == w) & ok]; ax.scatter(p[vx], p[vy], s=3.2, color=COUL[w], alpha=.5, linewidths=0)
    if brut:
        p = j[~ok].dropna(subset=[vx, vy]); ax.scatter(p[vx], p[vy], s=3.2, color=ROUGE, alpha=.6, linewidths=0)
    for x0, y0, x1, y1 in droites: ax.plot([x0, x1], [y0, y1], lw=1.0, color='#243746', zorder=3, solid_capstyle='round')
    if trait:
        x0, y0, x1, y1 = trait; ax.plot([x0, x1], [y0, y1], ls=(0, (4, 3)), lw=1.0, color=GRIS, zorder=3)
        if etiquette:                                                    # le nom du trait, couché le long du trait, juste dessous
            texte, x_ = etiquette; y_ = y0 + (y1 - y0) * (x_ - x0) / (x1 - x0)
            pente = (y1 - y0) / (bornes[vy][1] - bornes[vy][0]) * CADRE['hauteur'] * HAUTEUR / ((x1 - x0) / (bornes[vx][1] - bornes[vx][0]) * CADRE['largeur'] * LARGEUR)
            ax.text(x_, y_ - .035 * (bornes[vy][1] - bornes[vy][0]), texte, rotation=np.degrees(np.arctan(pente)), rotation_mode='anchor', ha='center', va='top', fontsize=7.5, color=GRIS, style='italic')
    ax.xaxis.set_major_locator(MaxNLocator(4)); ax.yaxis.set_major_locator(MaxNLocator(4))
    ax.set_xlabel(NOMS[vx], fontsize=8.5, color=GRIS, labelpad=2); ax.set_ylabel(NOMS[vy], fontsize=8.5, color=GRIS, labelpad=2)
    fig.savefig(os.path.join(ICI, fichier), dpi=DPI, facecolor='white'); plt.close(fig)


def main():
    j = jours()
    plt.rcParams.update({'font.family': ['Carlito', 'DejaVu Sans'], 'font.size': 7.5, 'axes.linewidth': .6, 'xtick.major.width': .5, 'ytick.major.width': .5, 'xtick.major.size': 2, 'ytick.major.size': 2})
    bornes = {v: (j[v].quantile(.002), j[v].quantile(.998)) for v in COLS}; bornes = {v: (lo - .05 * (hi - lo), hi + .05 * (hi - lo)) for v, (lo, hi) in bornes.items()}   # mêmes axes avant et après
    net = j[j.ok_Pd_psia & j.ok_WHP_psig]; droites, pentes = [], {}
    for w in ('W02', 'W03', 'W05'):                                      # la droite de chaque puits, ajustée sur ses seules journées et tracée sur l'étendue de son Pd
        g = net[net.Well == w]; a, b = np.polyfit(g.Pd_psia, g.WHP_psig, 1); x0, x1 = g.Pd_psia.quantile(.002) - 25, g.Pd_psia.quantile(.998) + 25
        droites.append((x0, a * x0 + b, x1, a * x1 + b)); pentes[w] = round(float(a), 2)
    panneau(j, 'Pd_psia', 'WHP_psig', bornes, 'exploration_pd_brut.png', brut=True)
    panneau(j, 'Pd_psia', 'WHP_psig', bornes, 'exploration_pd_net.png', droites=droites)
    lo, hi = max(bornes['FLP_psig'][0], bornes['WHP_psig'][0]), min(bornes['FLP_psig'][1], bornes['WHP_psig'][1])
    panneau(j, 'FLP_psig', 'WHP_psig', bornes, 'exploration_flp_net.png', trait=(lo, lo, hi, hi), etiquette=('WHP = FLP', lo + .80 * (hi - lo)))
    # le « mur rouge » : les journées gardées dont la valeur de Pd est effacée (la jauge lit la pression d'entrée)
    mur = j[(j.regle == '') & ~j.ok_Pd_psia].dropna(subset=['Pd_psia', 'WHP_psig'])
    json.dump(dict(taille=[LARGEUR, HAUTEUR], cadre=CADRE, bornes={v: [round(float(u), 1), round(float(w), 1)] for v, (u, w) in bornes.items()},
                   mur=dict(pd=[round(float(mur.Pd_psia.quantile(.01)), 0), round(float(mur.Pd_psia.quantile(.99)), 0)], whp=[round(float(mur.WHP_psig.quantile(.01)), 0), round(float(mur.WHP_psig.quantile(.99)), 0)])),
              open(os.path.join(ICI, 'exploration.json'), 'w'), indent=1)
    t = j.dropna(subset=['Pd_psia', 'WHP_psig'])
    print('écrit : exploration_pd_brut.png, exploration_pd_net.png, exploration_flp_net.png, exploration.json',
          dict(jours=len(j), gardees=int((j.regle == '').sum()), traces_whp_pd=len(t), rouges_whp_pd=int((~(t.ok_Pd_psia & t.ok_WHP_psig)).sum()), pentes=pentes))


if __name__ == '__main__':
    main()
