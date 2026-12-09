"""Image de la diapositive « pair plot » : les quatre pressions croisées deux à deux, une couleur par puits.

    python presentation/images_exploration.py

Écrit, à côté de ce script, exploration_pairplot.png : un pair plot en triangle (nuages sous la diagonale, répartitions sur la diagonale)
des journées gardées par le nettoyage. Comme dans le carnet data_preparation.ipynb, on tire 400 journées au plus par puits, pour
qu'aucun puits n'écrase les autres, et la dernière ligne montre la cible (WHP) face à chacune des trois autres pressions.
Les chiffres qui accompagnent l'image (corrélations, pentes) sont calculés par donnees_ppt.py sur toutes les journées gardées.
"""
import os, sys, warnings
import numpy as np, pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator

ICI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(ICI, '..', 'data', 'dataset'))
PUITS = ['W01', 'W02', 'W03', 'W04', 'W05']; COUL = dict(W01='#E87722', W02='#243746', W03='#9CC3E6', W04='#7AA300', W05='#006EB9')
VARS = [('Pd_psia', 'Pd (psia)'), ('Pi_psia', 'Pi (psia)'), ('FLP_psig', 'FLP (psig)'), ('WHP_psig', 'WHP (psig)')]      # la cible en dernier : elle occupe la ligne du bas
LARGEUR, HAUTEUR, DPI = 5.50, 2.96, 320; GRIS, REPERE = '#595959', '#D9D9D9'


def gardees():
    """Les journées gardées par le nettoyage, avec leurs mesures d'origine."""
    from construire_dataset import nettoyer
    with warnings.catch_warnings():
        warnings.simplefilter('ignore'); d, _ = nettoyer()
    return d[d.regle == ''].copy()


def echantillon(k, n=400):
    return pd.concat([g.sample(min(len(g), n), random_state=0) for _, g in k.groupby('Well')])


def main():
    k = gardees(); e = echantillon(k); nv = len(VARS)
    plt.rcParams.update({'font.family': ['Carlito', 'DejaVu Sans'], 'font.size': 7.5, 'axes.linewidth': .5, 'xtick.major.width': .5, 'ytick.major.width': .5, 'xtick.major.size': 2, 'ytick.major.size': 2})
    bornes = {v: (k[v].quantile(.005), k[v].quantile(.995)) for v, _ in VARS}; bornes = {v: (lo - .04 * (hi - lo), hi + .04 * (hi - lo)) for v, (lo, hi) in bornes.items()}
    fig = plt.figure(figsize=(LARGEUR, HAUTEUR), dpi=DPI); g0, b0, pas_x, pas_y, ex, ey = .085, .135, .228, .214, .018, .028      # marges, pas et espaces, en fraction de la figure
    for i, (vy, ny) in enumerate(VARS):
        for j, (vx, nx) in enumerate(VARS):
            if j > i: continue
            ax = fig.add_axes([g0 + j * pas_x, b0 + (nv - 1 - i) * pas_y, pas_x - ex, pas_y - ey])
            for cote in ('top', 'right'): ax.spines[cote].set_visible(False)
            for cote in ('left', 'bottom'): ax.spines[cote].set_color(REPERE)
            ax.tick_params(colors=GRIS, labelsize=6.5, pad=1.5); ax.set_xlim(*bornes[vx])
            if i == j:                                                   # la diagonale : comment chaque puits se répartit sur cette variable
                for w in PUITS:
                    x = k.loc[k.Well == w, vx].dropna()
                    if len(x): ax.hist(x, bins=np.linspace(*bornes[vx], 34), density=True, histtype='step', color=COUL[w], lw=.9)
                ax.set_yticks([]); ax.spines['left'].set_visible(False)
            else:                                                        # sous la diagonale : une journée, un point
                for w in PUITS:
                    p = e.loc[e.Well == w, [vx, vy]].dropna(); ax.scatter(p[vx], p[vy], s=2.2, color=COUL[w], alpha=.55, linewidths=0)
                ax.set_ylim(*bornes[vy]); ax.yaxis.set_major_locator(MaxNLocator(3))
            ax.xaxis.set_major_locator(MaxNLocator(3))
            if i < nv - 1: ax.set_xticklabels([])
            else: ax.set_xlabel(nx, fontsize=8, color=GRIS, labelpad=2)
            if j > 0 or i == j: ax.set_yticklabels([])
            if j == 0: ax.set_ylabel(ny, fontsize=8, color=GRIS, labelpad=2)
    fig.savefig(os.path.join(ICI, 'exploration_pairplot.png'), dpi=DPI, facecolor='white'); plt.close(fig)
    print('écrit : exploration_pairplot.png', {w: int((e.Well == w).sum()) for w in PUITS})


if __name__ == '__main__':
    main()
