"""Jeu de données de modélisation — puits ESP (projet ESM 2026, branche DATA).

Part du fichier brut DB_ESP_wells.csv, applique chaque filtre dans l'ordre, puis découpe en
apprentissage / validation / test (70 / 15 / 15) par fenêtres glissantes.

    python data/dataset/construire_dataset.py

Sorties, dans data/dataset/ :
    <modèle>_train.csv, <modèle>_val.csv, <modèle>_test.csv     un trio par modèle (A, B, C)
    exclusions.csv            chaque journée exclue, avec la règle qui l'exclut
    valeurs_effacees.csv      chaque valeur de capteur remplacée par du vide sur une journée gardée
    bilan_filtres.csv         effectifs par règle et par puits

Périmètre (arbitrage du 3 décembre 2026) :
    A  W01             FLP_psig, Pi_psia, BSW, Choke, Freq, Rate
    B  W02, W03, W05   FLP_psig, Pd_psia, Pi_psia, BSW, Choke
    C  W04             FLP_psig, Pd_psia, Pi_psia, BSW, Choke, Freq, Rate
Cible : WHP_psig.  Bibliothèques : numpy, pandas.
"""
import os
import numpy as np
import pandas as pd

ICI = os.path.dirname(os.path.abspath(__file__))
BRUT = os.path.join(ICI, '..', '..', 'DB_ESP_wells.csv')

MODELES = {
    'A': dict(puits=['W01'], variables=['FLP_psig', 'Pi_psia', 'BSW', 'Choke', 'Freq', 'Rate'], fichier='A_W01'),
    'B': dict(puits=['W02', 'W03', 'W05'], variables=['FLP_psig', 'Pd_psia', 'Pi_psia', 'BSW', 'Choke'], fichier='B_W02-W03-W05'),
    'C': dict(puits=['W04'], variables=['FLP_psig', 'Pd_psia', 'Pi_psia', 'BSW', 'Choke', 'Freq', 'Rate'], fichier='C_W04'),
}
MODELE_DE = {w: m for m, v in MODELES.items() for w in v['puits']}

SEUILS = dict(
    courant_arret=20,        # A   : en dessous, la pompe est à l'arrêt
    dpp_arret=20,            # psi : Pd − Pi en dessous, la pompe n'ajoute pas de pression
    plancher=5,              # psi : marge au-dessus de la constante du puits (cible « à zéro »)
    w03_installation='1993-08-01',   # W03 repart le 24 août 1993 avec une autre installation
    w04_installation='1989-06-24',   # W04 repart en juin-juillet 1989 avec un saut de colonne : gardé, numéroté installation 2
    inversion=5,             # psi : WHP sous la pression de ligne de plus que cette marge = incohérent
    fenetre_mediane=7,       # jours : médiane glissante centrée, repère les événements de 1 à 3 jours
    courant_ratio=0.90,      # courant moyen / médiane 7 j : en dessous, la pompe n'a pas tourné toute la journée
    pd_ecart=30,             # psi : écart de Pd à sa médiane 7 j
    cible_ecart=150,         # psi : écart de la grandeur physique à sa médiane 7 j, sans cause dans les entrées
    bsw_ecart=30,            # points : écart de BSW à sa médiane 7 j et à ses deux voisines
    freq_min=20, freq_max=120,                       # Hz
    periode_trou=5,          # jours sans journée gardée : nouvelle période de marche
    periode_min=30,          # journées : une période plus courte est rattachée à sa voisine pour le découpage
    fenetre_decoupe=200,     # jours : longueur d'une fenêtre glissante (140 j d'apprentissage, 30 de validation, 30 de test)
    parts=(0.70, 0.15, 0.15),
)


def mediane_glissante(d, col, n, mini=3):
    return d.groupby('Well')[col].transform(lambda s: s.rolling(n, center=True, min_periods=mini).median())


# ---------------------------------------------------------------- 1. filtres
def nettoyer(s=SEUILS):
    """Retourne (table complète avec la colonne `regle`, journal des valeurs effacées)."""
    b = pd.read_csv(BRUT, parse_dates=['Date']).sort_values(['Well', 'Date']).reset_index(drop=True)
    d = b[['Well', 'Date', 'WHP_psig', 'FLP_psig', 'Pi_psia', 'Pd_psia', 'DP_psia', 'BSW', 'Choke', 'Freq', 'Rate']].copy()
    d['courant'] = b[['VSD_Output_AmpA', 'VSD_Output_AmpB', 'VSD_Output_AmpC']].median(axis=1)     # médiane des trois phases
    d['modele'] = d.Well.map(MODELE_DE)
    ecart = (d.DP_psia - (d.Pd_psia - d.Pi_psia)).round(0)
    d['constante'] = d.Well.map(ecart.groupby(d.Well).agg(lambda x: x.mode().iloc[0]))            # constante par puits (notebook § 2.3)
    d['regle'] = ''
    efface = []

    def exclure(masque, nom):
        d.loc[masque.reindex(d.index, fill_value=False) & (d.regle == ''), 'regle'] = nom

    def effacer(masque, col, nom):
        masque = masque.reindex(d.index, fill_value=False) & d[col].notna()
        j = d.loc[masque, ['Well', 'Date', 'modele']].copy()
        j['variable'] = col; j['valeur_brute'] = d.loc[masque, col]; j['regle'] = nom
        efface.append(j); d.loc[masque, col] = np.nan

    dpp = d.Pd_psia - d.Pi_psia
    # --- E1 à E4 : journées hors périmètre
    exclure(d.WHP_psig.isna(), 'E1 pas de cible')
    en_marche = (d.courant > s['courant_arret']) | (d.courant.isna() & (dpp > s['dpp_arret']))
    exclure(~en_marche, 'E2 pompe à l’arrêt')
    exclure(d.WHP_psig <= d.constante + s['plancher'], 'E3 cible au plancher')
    exclure((d.Well == 'W03') & (d.Date >= s['w03_installation']), 'E4 autre installation (W03)')
    # --- V1, V2 : capteurs en défaut (la ligne reste)
    effacer((d.courant > s['courant_arret']) & (dpp <= s['dpp_arret']), 'Pd_psia', 'V1 Pd en défaut (Pd ≈ Pi, pompe en marche)')
    effacer((d.Freq < s['freq_min']) | (d.Freq > s['freq_max']), 'Freq', 'V2 Freq impossible')
    # --- E5 : incohérence physique
    marche = d[d.regle == ''].copy()                    # journées de marche, base des médianes glissantes
    exclure(d.WHP_psig < d.FLP_psig - s['inversion'], 'E5 WHP sous la pression de ligne')
    # --- E6 à E8 : journées perturbées, repérées sans regarder la cible
    hors = d.regle.isin(['E1 pas de cible', 'E2 pompe à l’arrêt', 'E3 cible au plancher'])
    bord = pd.Series(False, index=d.index)
    for w, g in d.groupby('Well'):                      # calendrier complet : un jour absent du fichier compte comme un arrêt
        cal = pd.Series(True, index=pd.date_range(g.Date.min(), g.Date.max(), freq='D'))
        cal.loc[g.loc[~hors[g.index], 'Date']] = False
        voisin = cal.shift(1, fill_value=False) | cal.shift(-1, fill_value=False)
        bord.loc[g.index] = voisin.reindex(g.Date).to_numpy()
    exclure(bord, 'E6 veille ou lendemain d’un arrêt')
    n = s['fenetre_mediane']
    exclure(marche.courant / mediane_glissante(marche, 'courant', n) < s['courant_ratio'], 'E7 marche partielle (courant en retrait)')
    exclure((marche.Pd_psia - mediane_glissante(marche, 'Pd_psia', n)).abs() > s['pd_ecart'], 'E8 sortie de pompe hors norme')
    # --- E9 : erreur manifeste sur la cible, après les règles précédentes
    r = d[d.regle == ''].copy(); r['colonne'] = r.Pd_psia - r.WHP_psig; r['duse'] = r.WHP_psig - r.FLP_psig
    e_col = (r.colonne - mediane_glissante(r, 'colonne', n)).abs(); e_duse = (r.duse - mediane_glissante(r, 'duse', n)).abs()
    exclure(e_col.where(r.colonne.notna(), e_duse) > s['cible_ecart'], 'E9 cible aberrante')
    # --- V3 : analyse d'eau isolée : à plus de 30 points de sa médiane 7 j ET de chacune des deux analyses voisines
    r = d[d.regle == ''].copy()
    avant = r.groupby('Well').BSW.transform(lambda x: x.ffill().shift(1)); apres = r.groupby('Well').BSW.transform(lambda x: x.bfill().shift(-1))
    isolee = ((r.BSW - mediane_glissante(r, 'BSW', n)).abs() > s['bsw_ecart']) & ((r.BSW - avant).abs() > s['bsw_ecart']) & ((r.BSW - apres).abs() > s['bsw_ecart'])
    effacer(isolee, 'BSW', 'V3 BSW isolée')
    # --- E10, E11 : variable indispensable absente
    exclure(d.FLP_psig.isna() | d.Pi_psia.isna(), 'E10 pression de ligne ou d’entrée absente')
    exclure(d.modele.isin(['B', 'C']) & d.Pd_psia.isna(), 'E11 Pd indisponible (modèles B et C)')
    return d, pd.concat(efface, ignore_index=True)


# ---------------------------------------------------------------- 2. table finale
def table_finale(d, s=SEUILS):
    k = d[d.regle == ''].drop(columns=['regle']).sort_values(['Well', 'Date']).reset_index(drop=True)
    k['installation'] = np.where((k.Well == 'W04') & (k.Date >= s['w04_installation']), 2, 1)
    # période de marche : nouvelle période après un trou d'au moins `periode_trou` jours, ou au changement d'installation
    nouvelle = (k.groupby('Well').Date.diff().dt.days.fillna(0) >= s['periode_trou']) | (k.groupby('Well').installation.diff().fillna(0) != 0)
    k['periode'] = (nouvelle.groupby(k.Well).cumsum() + 1).astype(int)
    # grandeurs physiques : des différences, insensibles à la constante de chaque puits
    k['Pi_FLP'] = k.Pi_psia - k.FLP_psig                 # entrée
    k['dP_ligne'] = k.Pd_psia - k.FLP_psig               # entrée (B, C)
    k['DPp'] = k.Pd_psia - k.Pi_psia                     # entrée (B, C) : pression ajoutée par la pompe
    k['cible_colonne'] = k.Pd_psia - k.WHP_psig          # CONTIENT LA CIBLE : colonne de fluide + frottements (B, C)
    k['cible_duse'] = k.WHP_psig - k.FLP_psig            # CONTIENT LA CIBLE : perte de charge de la duse (A)
    return k


# ---------------------------------------------------------------- 3. découpage glissant
def decouper(k, s=SEUILS, decalage=0):
    """Dans chaque puits : périodes de marche -> fenêtres de `fenetre_decoupe` jours -> 70 % / 15 % / 15 % dans l'ordre du temps.
    L'apprentissage ouvre chaque fenêtre ; validation et test se partagent la fin, dans un ordre qui alterne."""
    L, parts = s['fenetre_decoupe'], s['parts']
    k = k.copy(); k['jeu'] = ''; k['fenetre'] = 0
    for w, g in k.groupby('Well'):
        g = g.sort_values('Date')
        # segments = périodes de marche ; une période trop courte est rattachée à la suivante (la dernière : à la précédente)
        courant, compte, ids = 0, 0, {}
        tailles = g.groupby('periode', sort=False).size()
        for cle, nb in tailles.items():
            ids[cle] = courant; compte += nb
            if compte >= s['periode_min']: courant += 1; compte = 0
        if compte and courant > 0:                      # reliquat final trop court : rattaché au segment précédent
            for cle in ids:
                if ids[cle] == courant: ids[cle] = courant - 1
        segment = g.periode.map(ids).to_numpy()
        numero = 0
        for sgm in np.unique(segment):
            h = g[segment == sgm]
            f = (((h.Date - h.Date.min()).dt.days + decalage) // L).to_numpy().copy()
            compte_f = pd.Series(f).value_counts().sort_index()
            if len(compte_f) > 1 and compte_f.iloc[-1] < 0.3 * L: f[f == compte_f.index[-1]] = compte_f.index[-2]   # dernière fenêtre trop courte
            if len(compte_f) > 1 and compte_f.iloc[0] < 0.3 * L: f[f == compte_f.index[0]] = compte_f.index[1]       # première aussi (cas d'un décalage)
            for v in np.unique(f):
                idx = h.index[f == v]; nb = len(idx); numero += 1
                a = int(round(parts[0] * nb)); b = int(round((parts[0] + parts[1]) * nb))
                # validation et test alternent d'une fenêtre à l'autre : aucun des deux n'est toujours le plus loin de l'apprentissage
                premier, second = ('val', 'test') if numero % 2 == 1 else ('test', 'val')
                if premier == 'test': b = a + (nb - b)                     # garde 15 % à chacun quel que soit l'ordre
                k.loc[idx[:a], 'jeu'] = 'train'; k.loc[idx[a:b], 'jeu'] = premier; k.loc[idx[b:], 'jeu'] = second
                k.loc[idx, 'fenetre'] = numero
    # distance, en jours, à la journée la plus proche de l'autre côté de la frontière apprentissage / évaluation
    k['jours_frontiere'] = 0
    for w, g in k.groupby('Well'):
        jour = g.Date.values.astype('datetime64[D]').astype(int)
        tr = np.sort(jour[(g.jeu == 'train').to_numpy()]); ev = np.sort(jour[(g.jeu != 'train').to_numpy()])
        def proche(x, ref):
            i = np.searchsorted(ref, x); return np.minimum(np.abs(x - ref[np.clip(i - 1, 0, len(ref) - 1)]), np.abs(ref[np.clip(i, 0, len(ref) - 1)] - x))
        k.loc[g.index, 'jours_frontiere'] = np.where(g.jeu == 'train', proche(jour, ev), proche(jour, tr))
    return k


# ---------------------------------------------------------------- 4. écriture
ENTREES = {'A': ['Pi_FLP'], 'B': ['dP_ligne', 'DPp', 'Pi_FLP'], 'C': ['dP_ligne', 'DPp', 'Pi_FLP']}
CIBLE_PHYSIQUE = {'A': 'cible_duse', 'B': 'cible_colonne', 'C': 'cible_colonne'}


def ecrire():
    d, efface = nettoyer()
    k = decouper(table_finale(d))
    for m, spec in MODELES.items():
        cols = ['Well', 'Date', 'installation', 'periode', 'fenetre', 'jours_frontiere', 'WHP_psig'] + spec['variables'] + ENTREES[m] + [CIBLE_PHYSIQUE[m]]
        km = k[k.modele == m]
        for jeu in ('train', 'val', 'test'):
            t = km.loc[km.jeu == jeu, cols].copy()
            num = t.select_dtypes('float').columns; t[num] = t[num].round(3)
            t.to_csv(os.path.join(ICI, f"{spec['fichier']}_{jeu}.csv"), index=False)
    exc = d.loc[d.regle != '', ['Well', 'Date', 'modele', 'regle', 'WHP_psig', 'FLP_psig', 'Pi_psia', 'Pd_psia', 'courant']].copy()
    num = exc.select_dtypes('float').columns; exc[num] = exc[num].round(3)
    exc.to_csv(os.path.join(ICI, 'exclusions.csv'), index=False)
    # valeurs effacées : seulement sur les journées gardées et pour les variables du modèle concerné
    gardees = d.loc[d.regle == '', ['Well', 'Date']]
    ef = efface.merge(gardees, on=['Well', 'Date'])
    ef = ef[[v in MODELES[m]['variables'] for v, m in zip(ef.variable, ef.modele)]]
    ef = ef[['Well', 'Date', 'modele', 'variable', 'valeur_brute', 'regle']].copy(); ef['valeur_brute'] = ef.valeur_brute.round(3)
    ef.to_csv(os.path.join(ICI, 'valeurs_effacees.csv'), index=False)
    bilan = d.assign(regle=d.regle.replace('', 'gardée')).groupby(['regle', 'Well']).size().unstack(fill_value=0)
    bilan['total'] = bilan.sum(axis=1); bilan.to_csv(os.path.join(ICI, 'bilan_filtres.csv'))
    return d, efface, k


if __name__ == '__main__':
    d, efface, k = ecrire()
    print(f'{len(d)} lignes brutes -> {len(k)} journées gardées ({100 * len(k) / len(d):.1f} %)')
    print(k.groupby(['modele', 'jeu']).size().unstack()[['train', 'val', 'test']].to_string())
