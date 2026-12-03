"""Modélisation de la WHP des puits ESP — briques communes (projet ESM 2026).

Trois regroupements, issus de l'arbitrage du 3 décembre 2026, lus dans data/dataset/ :
    A  W01             cible physique = WHP − FLP  (perte de charge de la duse)   WHP = FLP + cible
    B  W02, W03, W05   cible physique = Pd − WHP   (colonne de fluide)            WHP = Pd − cible
    C  W04             cible physique = Pd − WHP                                  WHP = Pd − cible

Tous les modèles prédisent la cible physique, recentrée par une constante par puits et par installation
apprise sur l'apprentissage seul. Toutes les erreurs sont ensuite mesurées sur la WHP, en psi.
"""
import os
import numpy as np
import pandas as pd

ICI = os.path.dirname(os.path.abspath(__file__))
RACINE = os.path.abspath(os.path.join(ICI, '..'))
JEU = os.path.join(RACINE, 'data', 'dataset')
SORTIE = os.path.join(ICI, 'resultats')

GROUPES = {
    'A': dict(puits=['W01'], fichier='A_W01', cible='cible_duse', retour='FLP_psig', signe=1,
              entrees=['Pi_FLP', 'BSW', 'Choke', 'Freq', 'Rate']),
    'B': dict(puits=['W02', 'W03', 'W05'], fichier='B_W02-W03-W05', cible='cible_colonne', retour='Pd_psia', signe=-1,
              entrees=['dP_ligne', 'DPp', 'Pi_FLP', 'BSW', 'Choke']),
    'C': dict(puits=['W04'], fichier='C_W04', cible='cible_colonne', retour='Pd_psia', signe=-1,
              entrees=['dP_ligne', 'DPp', 'Pi_FLP', 'BSW', 'Choke', 'Freq', 'Rate']),
}
JEUX = ('train', 'val', 'test')


def charger():
    """Les neuf fichiers du jeu de données, réunis. Colonnes ajoutées : groupe, jeu, unite (puits-installation)."""
    t = []
    for g, c in GROUPES.items():
        for j in JEUX:
            d = pd.read_csv(os.path.join(JEU, f"{c['fichier']}_{j}.csv"), parse_dates=['Date'])
            d['groupe'] = g; d['jeu'] = j
            t.append(d)
    k = pd.concat(t, ignore_index=True).sort_values(['groupe', 'Well', 'Date']).reset_index(drop=True)
    k['unite'] = k.Well + '-' + k.installation.astype(str)
    return k


class Preparation:
    """Tout ce qui s'apprend sur l'apprentissage avant le modèle : médianes pour remplir les vides (par unité, puis
    générale), indicateurs de vide, indicateurs d'unité, et le niveau de la cible par unité."""

    def __init__(self, entrees, cible, niveau_par_unite=True, indicateurs=True):
        self.entrees, self.cible, self.par_unite, self.indicateurs = list(entrees), cible, niveau_par_unite, indicateurs

    def fit(self, tr):
        c = self.entrees
        self.med_unite = tr.groupby('unite')[c].median()
        self.med = tr[c].median().fillna(0.0)
        self.vides = [v for v in c if 0 < tr[v].isna().mean() < 1]
        self.unites = sorted(tr.unite.unique())
        self.niveau = tr.groupby('unite')[self.cible].median() if self.par_unite else pd.Series({u: tr[self.cible].median() for u in self.unites})
        self.repli = float(self.niveau.median())
        return self

    def X(self, d):
        X = d[self.entrees].copy()
        for v in self.vides:
            X['vide_' + v] = d[v].isna().astype(float).to_numpy()
        for u in d.unite.unique():
            m = (d.unite == u).to_numpy()
            if u in self.med_unite.index:
                X.loc[m, self.entrees] = X.loc[m, self.entrees].fillna(self.med_unite.loc[u])
        X[self.entrees] = X[self.entrees].fillna(self.med)
        if self.indicateurs:
            for u in self.unites[1:]:
                X['est_' + u] = (d.unite == u).astype(float).to_numpy()
        return X

    def niveau_de(self, d):
        return d.unite.map(self.niveau).fillna(self.repli).to_numpy()

    def y(self, d):
        return d[self.cible].to_numpy() - self.niveau_de(d)


def vers_whp(g, d, cible_predite):
    """Revient de la cible physique à la WHP."""
    c = GROUPES[g]
    return d[c['retour']].to_numpy() + c['signe'] * np.asarray(cible_predite)


def plis_marche_avant(kg):
    """Marche avant : pour chaque puits et chaque fenêtre à partir de la deuxième, on apprend sur tout ce qui précède
    la fenêtre (tous les puits du regroupement) et on prédit la fenêtre entière."""
    plis = []
    for w, gw in kg.groupby('Well'):
        for f in sorted(gw.fenetre.unique())[1:]:
            te = gw[gw.fenetre == f]
            tr = kg[kg.Date < te.Date.min()]
            if len(tr) >= 30:
                plis.append((w, int(f), tr.index.to_numpy(), te.index.to_numpy()))
    return plis


def mesures(whp, pred, cible=None, cible_pred=None):
    """Mesures d'erreur sur la WHP (psi). e = prédit − mesuré."""
    whp, pred = np.asarray(whp, float), np.asarray(pred, float)
    e = pred - whp; a = np.abs(e)
    if len(e) == 0:
        return {}
    sst = float(((whp - whp.mean()) ** 2).sum())
    m = dict(n=int(len(e)), mae=a.mean(), rmse=np.sqrt((e ** 2).mean()), mediane_abs=np.median(a), p90=np.quantile(a, .9),
             p95=np.quantile(a, .95), maxi=a.max(), biais=e.mean(), mape=100 * (a / np.abs(whp)).mean(),
             r2=1 - float((e ** 2).sum()) / sst if sst > 0 else np.nan)
    if cible is not None:
        c = np.asarray(cible, float); ec = np.asarray(cible_pred, float) - c; s = float(((c - c.mean()) ** 2).sum())
        m['r2_cible'] = 1 - float((ec ** 2).sum()) / s if s > 0 else np.nan
    return m


def macro(erreurs_abs, puits):
    """Erreur absolue moyenne de chaque puits, puis moyenne des puits : chaque puits pèse autant."""
    return float(pd.Series(np.asarray(erreurs_abs)).groupby(np.asarray(puits)).mean().mean())
