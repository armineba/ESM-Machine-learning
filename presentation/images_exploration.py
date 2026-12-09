"""Images de la diapositive « pair plot » : les quatre pressions croisées deux à deux, une couleur par puits, avant et après nettoyage.

    python presentation/images_exploration.py

Écrit, à côté de ce script :
  exploration_brut.png   le pair plot des 9 469 journées du fichier d'origine ; en rouge, ce que le nettoyage retire (la journée)
                         ou efface (la valeur de Pd, quand la jauge lit la pression d'entrée alors que la pompe tourne) ;
  exploration_net.png    le même pair plot, mêmes axes, sur les journées gardées et leurs valeurs valides ;
  exploration.json       le cadre des panneaux (en fraction de l'image), pour poser les repères de la diapositive.

Un point = une journée, sans tirage : les deux images montrent toutes les journées. La dernière ligne montre la cible (WHP) face à chacune
des trois autres pressions ; le trait pointillé du panneau WHP × pression de ligne est la droite WHP = FLP.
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
VARS = [('Pd_psia', 'Pd', 'psia'), ('Pi_psia', 'Pi', 'psia'), ('FLP_psig', 'FLP', 'psig'), ('WHP_psig', 'WHP', 'psig')]      # la cible en dernier : elle occupe la ligne du bas
COLS = [v for v, _, _ in VARS]; GRIS, REPERE, ROUGE, DPI = '#595959', '#D9D9D9', '#C0392B', 320
# cadre de chaque image : taille en pouces, puis marges, pas et espaces en fraction de l'image
CADRE = dict(brut=dict(largeur=3.30, hauteur=1.78, g0=.070, b0=.105, pas_x=.2305, pas_y=.221, ex=.020, ey=.030),
             net=dict(largeur=5.35, hauteur=2.88, g0=.085, b0=.135, pas_x=.228, pas_y=.214, ex=.018, ey=.028))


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


def tracer(j, mode, bornes):
    c = CADRE[mode]; nv = len(VARS); petit = mode == 'brut'
    fig = plt.figure(figsize=(c['largeur'], c['hauteur']), dpi=DPI)
    for i, (vy, ny, uy) in enumerate(VARS):
        for k, (vx, nx, ux) in enumerate(VARS):
            if k > i: continue
            ax = fig.add_axes([c['g0'] + k * c['pas_x'], c['b0'] + (nv - 1 - i) * c['pas_y'], c['pas_x'] - c['ex'], c['pas_y'] - c['ey']])
            for cote in ('top', 'right'): ax.spines[cote].set_visible(False)
            for cote in ('left', 'bottom'): ax.spines[cote].set_color(REPERE)
            ax.tick_params(colors=GRIS, labelsize=6.5, pad=1.5); ax.set_xlim(*bornes[vx])
            if i == k:                                                   # la diagonale : comment chaque puits se répartit sur cette variable
                for w in PUITS:
                    g = j[j.Well == w]; x = (g[vx] if petit else g.loc[g['ok_' + vx], vx]).dropna()
                    if len(x): ax.hist(x, bins=np.linspace(*bornes[vx], 34), density=True, histtype='step', color=COUL[w], lw=.6 if petit else .9)
                ax.set_yticks([]); ax.spines['left'].set_visible(False)
            else:                                                        # sous la diagonale : une journée, un point
                ok = j['ok_' + vx] & j['ok_' + vy]
                for w in PUITS:
                    p = j[(j.Well == w) & ok]; ax.scatter(p[vx], p[vy], s=.7 if petit else 1.7, color=COUL[w], alpha=.5, linewidths=0)
                if petit:                                                # en rouge : journée retirée, ou valeur effacée
                    p = j[~ok].dropna(subset=[vx, vy]); ax.scatter(p[vx], p[vy], s=.8, color=ROUGE, alpha=.6, linewidths=0)
                elif (vx, vy) == ('FLP_psig', 'WHP_psig'):                # le plancher : la WHP ne passe pas sous la pression de ligne
                    lo, hi = bornes[vx]; ax.plot([lo, hi], [lo, hi], ls=(0, (4, 3)), lw=.7, color=GRIS, zorder=0)
                ax.set_ylim(*bornes[vy]); ax.yaxis.set_major_locator(MaxNLocator(3))
            ax.xaxis.set_major_locator(MaxNLocator(3))
            if petit: ax.set_xticks([]); ax.set_yticks([])               # la vignette n'a pas de graduations : ce sont les axes de l'image de droite
            if i < nv - 1: ax.set_xticklabels([])
            else: ax.set_xlabel(nx if petit else f'{nx} ({ux})', fontsize=6.5 if petit else 8, color=GRIS, labelpad=1.5 if petit else 2)
            if k > 0 or i == k: ax.set_yticklabels([])
            if k == 0: ax.set_ylabel(ny if petit else f'{ny} ({uy})', fontsize=6.5 if petit else 8, color=GRIS, labelpad=1.5 if petit else 2)
    fig.savefig(os.path.join(ICI, f'exploration_{mode}.png'), dpi=DPI, facecolor='white'); plt.close(fig)


def main():
    j = jours()
    plt.rcParams.update({'font.family': ['Carlito', 'DejaVu Sans'], 'font.size': 7.5, 'axes.linewidth': .5, 'xtick.major.width': .5, 'ytick.major.width': .5, 'xtick.major.size': 2, 'ytick.major.size': 2})
    bornes = {v: (j[v].quantile(.002), j[v].quantile(.998)) for v in COLS}; bornes = {v: (lo - .05 * (hi - lo), hi + .05 * (hi - lo)) for v, (lo, hi) in bornes.items()}   # mêmes axes pour les deux images
    for mode in ('brut', 'net'): tracer(j, mode, bornes)
    json.dump(dict(cadre=CADRE, bornes={v: [round(float(a), 1), round(float(b), 1)] for v, (a, b) in bornes.items()}, variables=COLS), open(os.path.join(ICI, 'exploration.json'), 'w'), indent=1)
    ok = j.ok_Pd_psia & j.ok_WHP_psig; t = j.dropna(subset=['Pd_psia', 'WHP_psig'])
    print('écrit : exploration_brut.png, exploration_net.png, exploration.json', dict(jours=len(j), gardees=int((j.regle == '').sum()), rouges_whp_pd=int((~ok[t.index]).sum())))


if __name__ == '__main__':
    main()
