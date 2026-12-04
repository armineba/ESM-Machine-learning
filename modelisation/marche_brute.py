"""Marche avant sur les journées brutes : que vaut le modèle sur ce qu'il verrait vraiment en service ?

    python modelisation/marche_brute.py          # trois minutes sur 2 cœurs

Dans la marche avant d'entrainer.py, les 200 jours prédits sont des journées du jeu nettoyé. Or plusieurs filtres ne
peuvent pas s'appliquer en temps réel : ils regardent la cible (E3, E5, E9), ou les jours suivants (médianes centrées de
E7 et E8, « veille d'un arrêt » de E6). Ici le modèle apprend toujours sur le passé nettoyé (au moment d'apprendre, le
passé et sa WHP sont connus : le nettoyer est légitime), mais il prédit TOUTES les journées du fichier brut de la fenêtre.

Populations mesurées (il faut une WHP pour noter, et la pression de retour pour prédire) :
    propres        les journées du jeu nettoyé : la mesure d'origine
    temps réel     ce qu'un filtre applicable le jour même laisse passer : pompe en marche (courant ou Pd − Pi), pas un
                   lendemain d'arrêt ni de trou, courant et Pd proches de leur médiane des 7 journées de marche PRÉCÉDENTES
    en marche      toute journée où la pompe tourne, sans autre filtre
    tout           toute journée prédictible, pompe arrêtée comprise
    E3 ... E9      les journées écartées par chaque règle, une à une
W03 après le 1er août 1993 (autre installation, E4) est hors fenêtres : voir preuves.py, installation_w03.csv.

Sorties, dans modelisation/resultats/ : marche_brute.csv, marche_brute_predictions_<A|B|C>.csv
"""
import json, os, time, warnings
import numpy as np, pandas as pd
from joblib import Parallel, delayed
from commun import GROUPES, SORTIE, Preparation, charger, macro, plis_marche_avant, vers_whp
from zoo import CATALOGUE, fabriquer, nom
from preuves import table_etendue
import sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data', 'dataset'))
from construire_dataset import SEUILS

warnings.filterwarnings('ignore')
MODELES = list(CATALOGUE)


def drapeaux(T):
    """Ce qu'on peut savoir le jour même, sans la WHP et sans les jours suivants."""
    T = T.sort_values(['Well', 'Date']).reset_index(drop=True); dpp = T.Pd_psia - T.Pi_psia
    T['en_marche'] = (T.courant > SEUILS['courant_arret']) | (T.courant.isna() & (dpp > SEUILS['dpp_arret']))
    hier = T.groupby('Well').en_marche.shift(1); trou = T.groupby('Well').Date.diff().dt.days.ne(1)
    T['lendemain'] = (hier == False) | trou                                  # noqa: E712
    for col in ('courant', 'Pd_psia'):
        m = T[T.en_marche].groupby('Well')[col].transform(lambda s: s.shift(1).rolling(SEUILS['fenetre_mediane'], min_periods=3).median())
        T['med_' + col] = m.reindex(T.index)
    T['courant_bas'] = (T.courant / T.med_courant) < SEUILS['courant_ratio']
    T['pd_ecart'] = (T.Pd_psia - T.med_Pd_psia).abs() > SEUILS['pd_ecart']
    T['temps_reel'] = T.en_marche & ~T.lendemain & ~T.courant_bas & ~T.pd_ecart
    T['unite'] = T.Well + '-' + T.installation.astype(str)
    return T


def tour(g, f, tr, brut, R):
    warnings.filterwarnings('ignore')
    c = GROUPES[g]; prep = Preparation(c['entrees'], c['cible']).fit(tr); X, y = prep.X(tr), prep.y(tr); Xb, nv = prep.X(brut), prep.niveau_de(brut)
    out = brut[['Well', 'Date', 'code', 'WHP_psig', 'en_marche', 'temps_reel']].copy(); out['fenetre'] = f
    for m in MODELES:
        out[m] = vers_whp(g, brut, fabriquer(m, X.columns, R[(g, m)]).fit(X, y).predict(Xb) + nv)
    return out


def main():
    t0 = time.time(); k = charger(); T = drapeaux(table_etendue()); lignes = []
    R = {(r.groupe, r.modele): {a: tuple(b) if isinstance(b, list) else b for a, b in json.loads(r.reglages).items()} for r in pd.read_csv(os.path.join(SORTIE, 'reglages.csv')).itertuples()}
    for g in GROUPES:
        kg = k[k.groupe == g]; taches = []
        for w, f, itr, ite in plis_marche_avant(kg):
            d0, d1 = kg.loc[ite].Date.min(), kg.loc[ite].Date.max()
            taches.append(delayed(tour)(g, f, kg.loc[itr], T[(T.Well == w) & (T.Date >= d0) & (T.Date <= d1) & (T.code != 'E4')], R))
        S = pd.concat(Parallel(n_jobs=2)(taches), ignore_index=True)
        S['moyenne15'] = S[MODELES].mean(axis=1); S['mediane15'] = S[MODELES].median(axis=1)
        S = S[S.WHP_psig.notna() & S.huber.notna()].reset_index(drop=True)             # il faut une mesure pour noter, une pression de retour pour prédire
        S.round(2).to_csv(os.path.join(SORTIE, f'marche_brute_predictions_{g}.csv'), index=False)
        pops = {'propres': S.code == '', 'temps réel': S.temps_reel, 'en marche': S.en_marche, 'tout': pd.Series(True, index=S.index)}
        pops.update({c: S.code == c for c in sorted(S.code.unique()) if c})
        for m in MODELES + ['moyenne15', 'mediane15']:
            for pop, masque in pops.items():
                d = S[masque]
                if len(d) < 1:
                    continue
                y, p = d.WHP_psig.to_numpy(), d[m].to_numpy(); sst = float(((y - y.mean()) ** 2).sum())
                lignes.append(dict(groupe=g, modele=m, nom={'moyenne15': 'Moyenne des quinze modèles', 'mediane15': 'Médiane des quinze modèles'}.get(m) or nom(m), population=pop,
                                   journees=len(d), dont_propres=int((d.code == '').sum()), mae=macro(np.abs(p - y), d.Well), mediane=float(np.median(np.abs(p - y))),
                                   r2=1 - float(((p - y) ** 2).sum()) / sst if sst > 0 and len(d) > 5 else np.nan))
        print(f'{g} fait · {time.time() - t0:.0f} s', flush=True)
    d = pd.DataFrame(lignes); d[d.select_dtypes('float').columns] = d.select_dtypes('float').round(3)
    d.to_csv(os.path.join(SORTIE, 'marche_brute.csv'), index=False)
    v = d[d.modele.isin(['huber', 'knn', 'moyenne15', 'mediane15'])]
    print(v.pivot_table(index=['groupe', 'population'], columns='modele', values='mae', sort=False).round(1).join(v[v.modele == 'huber'].set_index(['groupe', 'population'])[['journees', 'dont_propres']]).to_string())
    print(v[v.population.isin(['propres', 'temps réel', 'en marche'])].pivot_table(index=['groupe', 'population'], columns='modele', values='r2', sort=False).round(3).to_string())


if __name__ == '__main__':
    main()
