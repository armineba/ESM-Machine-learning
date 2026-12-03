"""Sources des graphiques du rapport « Jeu de données ESP » : du brut au net, règle après règle.

    python data/dataset/graphiques/sources_graphiques.py

Relit le fichier brut par construire_dataset.nettoyer() et écrit, à côté de ce script :
    serie_gardee.csv        la cible WHP des journées gardées, une ligne par puits et par année.
                            `pts` = suite de « jour:WHP » (jour de l'année compté depuis 0, WHP en psig)
    journees_reperees.csv   une ligne par journée exclue (864), plus toutes les journées de la fenêtre de zoom
                            (W05, 1er mars – 8 juillet 1991), gardées comprises
    cascade.csv             journées retirées par règle, dans l'ordre d'application, et reste après chaque règle

Position dans le temps : t = année + jour de l'année / 366, la même formule dans les deux fichiers.
Une case vide = mesure absente ce jour-là. Aucune valeur n'est modifiée ici : ces fichiers ne servent qu'à tracer.
"""
import os, sys
import numpy as np, pandas as pd

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(ICI, '..'))
from construire_dataset import nettoyer, mediane_glissante, SEUILS

ZOOM = ('W05', '1991-03-01', '1991-07-08')
# les onze règles, dans l'ordre d'application, regroupées en quatre étapes
REGLES = [('E1', 'pas de cible', 1), ('E2', 'pompe à l’arrêt', 1), ('E3', 'cible au plancher', 1),
          ('E4', 'autre installation', 2),
          ('E5', 'WHP sous la pression de ligne', 3), ('E6', 'veille ou lendemain d’un arrêt', 3), ('E7', 'marche partielle', 3),
          ('E8', 'sortie de pompe hors norme', 3), ('E9', 'cible aberrante', 3),
          ('E10', 'pression de ligne ou d’entrée absente', 4), ('E11', 'Pd indisponible', 4)]
MOIS = ['janvier', 'février', 'mars', 'avril', 'mai', 'juin', 'juillet', 'août', 'septembre', 'octobre', 'novembre', 'décembre']


def main():
    d, _ = nettoyer()
    d['code'] = d.regle.str.split(' ').str[0]
    d['etape'] = d.code.map({c: e for c, _, e in REGLES}).fillna(0).astype(int)
    d['nom'] = d.code.map({c: n for c, n, _ in REGLES}).fillna('gardée')
    d['t'] = (d.Date.dt.year + (d.Date.dt.dayofyear - 1) / 366).round(5)
    d['jour'] = d.Date.dt.day.astype(str).str.replace(r'^1$', '1er', regex=True) + ' ' + d.Date.dt.month.map(lambda m: MOIS[m - 1]) + ' ' + d.Date.dt.year.astype(str)
    # les deux grandeurs que regardent E7 et E8, calculées comme dans nettoyer() : sur les journées de marche
    marche = d[~d.code.isin(['E1', 'E2', 'E3', 'E4'])]
    d['ratio_courant'] = (marche.courant / mediane_glissante(marche, 'courant', SEUILS['fenetre_mediane'])).round(3)
    d['ecart_pd'] = (marche.Pd_psia - mediane_glissante(marche, 'Pd_psia', SEUILS['fenetre_mediane'])).round(1)
    assert (d[d.code == 'E7'].ratio_courant < SEUILS['courant_ratio']).all() and (d[d.code == 'E8'].ecart_pd.abs() > SEUILS['pd_ecart']).all()

    # 1. série gardée, compacte
    k = d[d.etape == 0]
    lignes = []
    for (w, an), g in k.groupby(['Well', k.Date.dt.year]):
        lignes.append(dict(puits=w, an=an, journees=len(g), pts=' '.join(f'{j - 1}:{v:.1f}' for j, v in zip(g.Date.dt.dayofyear, g.WHP_psig))))
    serie = pd.DataFrame(lignes); serie.to_csv(os.path.join(ICI, 'serie_gardee.csv'), index=False)

    # 2. journées exclues + fenêtre de zoom
    w, a, b = ZOOM
    d['zoom'] = ((d.Well == w) & (d.Date >= a) & (d.Date <= b)).astype(int)
    r = d[(d.etape > 0) | (d.zoom == 1)].copy()
    r['whp'] = r.WHP_psig.round(1)
    r = r.rename(columns={'Well': 'puits'})
    r['date'] = r.Date.dt.strftime('%Y-%m-%d')
    r = r[['puits', 'date', 'jour', 't', 'code', 'nom', 'etape', 'whp', 'ratio_courant', 'ecart_pd', 'zoom']]
    r.to_csv(os.path.join(ICI, 'journees_reperees.csv'), index=False)

    # 3. cascade
    reste = len(d); c = []
    for code, nom, etape in REGLES:
        n = int((d.code == code).sum()); reste -= n
        c.append(dict(code=code, nom=nom, etape=etape, journees=n, reste=reste))
    pd.DataFrame(c).to_csv(os.path.join(ICI, 'cascade.csv'), index=False)

    print(f'serie_gardee.csv : {len(serie)} lignes, {serie.journees.sum()} journées')
    print(f'journees_reperees.csv : {len(r)} lignes, dont {int((r.etape > 0).sum())} exclues et {int(r.zoom.sum())} dans la fenêtre de zoom')
    print(pd.DataFrame(c).to_string(index=False))


if __name__ == '__main__':
    main()
