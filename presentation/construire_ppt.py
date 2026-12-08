"""Construit le PowerPoint du projet ML sur le modèle de l'école (mises en page, couleurs et formes du modèle).
    python presentation/donnees_ppt.py && python presentation/construire_ppt.py
Le modèle (modele.pptx) est à déposer dans ce dossier ; il n'est pas versé au dépôt.
"""
import datetime, json, math, os, sys
ICI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, ICI)
from outils_pptx import *

D = json.load(open(os.path.join(ICI, 'donnees_ppt.json')))
REF = dict(A=198.5, B=271.5, C=392.4, Q=301.8, CINQ=281.1)
SORTIE = os.path.join(ICI, 'ESP wellhead pressure - ML project.pptx')
nb = lambda v, d=1: f'{v:,.{d}f}'.replace('-', '−')
pc = lambda v, g: f'{100 * abs(v) / REF[g]:.1f}{NB}%'
psi = lambda v, g: f'{nb(v)}{NB}psi ({pc(v, g)})'                    # toute erreur en psi est suivie de son pourcentage
court = lambda v, g: f'{nb(v)} ({pc(v, g)})'
sg = lambda v: ('+' if v > 0 else '') + nb(v)
M = {g: {m['cle']: m for m in D['modeles'][g]} for g in 'ABC'}
PUITS = ['W01', 'W02', 'W03', 'W04', 'W05']

prs = modele_vide(); L = prs.slide_layouts
L_TITRE, L_CONTENU, L_SOMMAIRE, L_CLES = L[0], L[1], L[3], L[8]
ETAPES = ['1  Problem & data', '2  Clean data', '3  Physics & grouping', '4  Fair test', '5  Models & results', '6  Use & limits']


def fil(s, k):
    """Le fil directeur : les six étapes, celle de la diapositive en bleu."""
    g = .06; w = (8.80 - 5 * g) / 6
    for i, e in enumerate(ETAPES):
        sh = carte(s, .60 + i * (w + g), .87, w, .21, BLEU if i == k else T_BLEU, rayon=.5, nom=f'Step {i + 1}')
        remplir(sh.text_frame, para(r(e, 9, 'FFFFFF' if i == k else GRIS, b=i == k)), 'c', 'm', marge=0)


def bandeau(s, accroche, suite):
    carte(s, .60, 4.54, 8.80, .42, T_ORANGE, rayon=.2, nom='Takeaway')
    texte(s, .72, 4.54, 8.56, .42, para(r(accroche + ' ', 11, ORANGE, b=True), r(suite, 11, SOMBRE)), 'c', 'm')


def diapo(titre, etape, message=None, note=None):
    s = prs.slides.add_slide(L_CONTENU); s.shapes.title.text_frame.text = titre; sans_corps(s); numero(s); fil(s, etape)
    if message: bandeau(s, *message)
    if note: notes(s, note)
    return s


def bloc_titre(s, x, y, w, h, titre, corps, fond=T_BLEU, c=BLEU, sz_t=12, sz=10.5, contour=None):
    """Carte du modèle : un titre de couleur, puis une ou plusieurs lignes."""
    corps = corps if isinstance(corps, list) else [corps]
    ps = [para(r(titre, sz_t, c, b=True), apres=2)] + [x_ if isinstance(x_, dict) and 'runs' in x_ else para(r(x_, sz, SOMBRE), apres=2) for x_ in corps]
    return carte_texte(s, x, y, w, h, ps, fond, contour)


# ================================================================ 1. Titre
s = prs.slides.add_slide(L_TITRE); ph = {p.placeholder_format.idx: p for p in s.placeholders}
ph[0].text_frame.text = 'Predicting wellhead pressure on ESP wells'
ph[1].text_frame.text = 'ML project – Machine Learning & Data Analytics (ESM)'
ph[2].text_frame.text = 'December 2026'
notes(s, 'Our project in one sentence: can a model stand in for the wellhead-pressure gauge of an ESP well, and when should we not trust it? '
         'We go through every step, from the raw file to the use of the model.')

# ================================================================ 2. Sommaire
s = prs.slides.add_slide(L_SOMMAIRE); sans_corps(s); numero(s)
texte(s, .60, 1.20, 8.80, .36, para(r('One question runs through this deck: ', 12, BLEU, b=True), r('can a model stand in for the wellhead-pressure gauge, and when should we not trust it?', 12, SOMBRE)), ancre='m')
PLAN = [('The problem and the data', 'Five ESP wells, one target: the wellhead pressure (WHP)'), ('From raw data to a clean dataset', '9,469 daily records, physical rules, nothing hidden'),
        ('Physics, well grouping and inputs', 'The column loss, three models for five wells, inputs chosen by the physics'), ('A fair test', 'Known regime vs future regime; no random split'),
        ('Models, tuning and results', '15 models on one map, overfitting checked, MAE, RMSE, R², residuals'), ('Use, limits and key points', 'An answer in real time, and what we do not claim')]
for k, (t, d) in enumerate(PLAN):
    x, y = (.60, 5.05)[k % 2], 1.70 + 1.08 * (k // 2)
    carte(s, x, y, 4.25, .95, T_BLEU); pastille(s, x + .18, y + .285, .38, k + 1, sz=13)
    texte(s, x + .70, y + .125, 3.45, .70, [para(r(t, 13, SOMBRE, b=True)), para(r(d, 10.5, GRIS))], ancre='m')
notes(s, 'Six steps, and the same six appear at the top of every slide so you always know where we are. Steps 1 to 3 are about data and physics, step 4 about how we judge, step 5 about models, step 6 about use and limits.')

# ================================================================ 3. Le problème : un puits ESP, ses capteurs de pression, celui qu'on prédit
s = diapo('The problem: an ESP well and one pressure to predict', 0, ('Goal:', 'a pressure in psi we can stand behind, not a leaderboard score. First, look at the data.'),
          'An ESP well is a well with an electric submersible pump at the bottom: it is on the lower image, the wellhead on the upper one. Four pressure gauges sit along the path of the fluid: pump intake, pump discharge, wellhead and flowline. '
          'The pump frequency, the choke opening, the liquid rate and the water cut are also read every day. We predict the wellhead pressure, WHP. Why a model: a full physical simulation of a well takes days of computation, where a trained model answers at once, fast enough to help steer the well. '
          'It also gives a value the day the gauge fails, and a witness to compare a drifting gauge with. '
          'The two images are stills from the 3D film we made of the wells: the scenery is invented and nothing is to scale.')
LI = 1.86; EI = LI / 940; Y1 = 1.22; H1 = 660 * EI; Y2 = Y1 + H1 + .18; H2 = 740 * EI          # deux images de la cinématique, l'une au-dessus de l'autre : la tête de puits, puis la pompe au fond
image(s, os.path.join(ICI, 'film_tete.jpg'), .60, Y1, LI, H1, 'Wellhead (3D film)', 'Still from the project’s 3D film: the wellhead valve tree on the ground and the tubing going down')
image(s, os.path.join(ICI, 'film_pompe.jpg'), .60, Y2, LI, H2, 'Downhole pump (3D film)', 'Still from the project’s 3D film: the electric submersible pump at the bottom of the well')
texte(s, .60, Y1 + H1 - .01, LI, .20, para(r('tubing · not to scale', 9, GRIS, i=True)), 'c', 'm')
texte(s, .60, Y2 + H2 + .02, 2.20, .22, para(r('Stills from our 3D film (invented scenery)', 8.5, GRIS, i=True)))
CAPTEURS = [('WHP', 'wellhead pressure', 'the target', 1, (468.5, 82), 1.22), ('FLP', 'flowline pressure', 'downstream of the choke', 1, (612, 222), 1.80),
            ('Pd', 'pump discharge pressure', 'leaving the pump', 2, (487, 52), 2.64), ('Pi', 'pump intake pressure', 'reaching the pump', 2, (470, 333), 3.22)]
for sigle, nom_, role, img, (px, py), yc in CAPTEURS:                                              # un repère sur l'image, un trait, l'étiquette du capteur
    cible = sigle == 'WHP'; col = ORANGE if cible else BLEU; x0, y0 = .60 + px * EI, (Y1 if img == 1 else Y2) + py * EI
    trait(s, x0, y0, 2.85, yc + .25, col, 1.25, nom=f'Leader {sigle}'); point(s, x0, y0, .13, col, nom=f'Gauge {sigle}')
    carte(s, 2.85, yc, 2.75, .50, ORANGE if cible else T_BLEU, nom=f'Label {sigle}')
    texte(s, 2.93, yc, 2.60, .50, [para(r(sigle + '  ', 12.5, 'FFFFFF' if cible else BLEU, b=True), r(nom_, 10.5, 'FFFFFF' if cible else SOMBRE, b=cible)), para(r(role, 9.5, 'FFFFFF' if cible else GRIS))], ancre='m')
carte_texte(s, 2.85, 3.80, 2.75, .62, [para(r('Also read every day', 10, GRIS, b=True)), para(r('pump frequency, choke opening, liquid rate, water cut (BSW)', 10, SOMBRE))], T_GRIS, ancre='m')
bloc_titre(s, 5.85, 1.22, 3.55, .84, 'The question', 'Can a model stand in for the WHP gauge, and when should we not trust it?', T_ORANGE, ORANGE, sz=11)
bloc_titre(s, 5.85, 2.16, 3.55, 1.24, 'Why a model?', 'A full physical simulation takes days of computation; a trained model answers at once. It can help steer the well, stand in for a silent gauge, and witness a drifting one.', T_VERT, VERT, sz=11)
for (g, p_), x, w in zip([('9,469', 'daily records'), ('5 wells', 'W01 to W05'), ('1986 – 1996', '29 columns per day')], (5.85, 6.85, 7.90), (1.00, 1.05, 1.50)):
    texte(s, x, 3.52, w, .46, para(r(g, 19, BLEU, b=True)), 'c', 'm'); texte(s, x, 3.98, w, .30, para(r(p_, 10, GRIS)), 'c')

# ================================================================ 4. Explorer
s = diapo('Explore first: the five wells do not look alike', 0, ('So what?', 'One model for all wells, or a random split, would both be wrong here. Clean first, then think per well.'),
          'Monthly median of the raw WHP for each well. Each well sits at its own level, from about 160 to about 390 psi, and the level moves over the years. '
          'W02 only has nine months of history. W03 changes installation in August 1993 and W01 loses its pump discharge gauge in October 1991.')
COUL = dict(W01=ORANGE, W02=SOMBRE, W03=BLEU_CLAIR, W04=VERT, W05=BLEU)
texte(s, .60, 1.20, 5.40, .24, para(*[x_ for w in sorted(D['serie_whp']) for x_ in (r('● ', 10, COUL[w]), r(w + '    ', 10, GRIS))]), 'c', 'm')
nuage(s, .45, 1.40, 5.60, 2.80, [dict(nom=w, points=D['serie_whp'][w], couleur=COUL[w], taille=4) for w in sorted(D['serie_whp'])], legende=False, x_min=1986, x_max=1997, x_pas=1, x_fmt='0', y_min=0, y_max=700, y_pas=100, y_titre='WHP (psig)', nom='WHP by well')
texte(s, .60, 4.18, 5.40, .26, para(r('Monthly median of the raw wellhead pressure, one dot per month and per well', 10, GRIS, i=True)))
B_ = D['brut']['puits']
FAITS = [('Each well has its own level', f"Median WHP from {B_['W03']['whp_mediane']:.0f} psi (W03) to {B_['W04']['whp_mediane']:.0f} psi (W04)", T_BLEU, BLEU),
         ('Regimes change over time', 'W03 changes installation in August 1993; W04 restarts at another level in July 1989', T_BLEU, BLEU),
         ('Gauges fail', 'W01 loses its pump discharge gauge (Pd) in October 1991', T_ORANGE, ORANGE),
         ('Unequal histories', f"W02: {B_['W02']['lignes']} days only; W03 and W04: {B_['W03']['lignes']:,} each", T_GRIS, GRIS)]
for k, (t, d, f, c) in enumerate(FAITS):
    bloc_titre(s, 6.25, 1.22 + .80 * k, 3.15, .70, t, d, f, c)

# ================================================================ 5. Qualité des données : le brut, puis une étape du nettoyage à chaque clic, jusqu'à la vue d'ensemble
Q = json.load(open(os.path.join(ICI, 'qualite.json'))); CA = D['cascade']['regles']; ET = D['cascade']['etapes']; tot = D['brut']['lignes']; gard = D['gardees']; part = f'{100 * (tot - gard) / tot:.1f}{NB}%'
s = diapo('Data quality: the raw data, one filter at a time', 1, ('Every removal has a physical reason,', f'written down with its rule. In red: everything that goes, {part} of the days.'),
          'This slide is animated: each click shows one step of the cleaning and, in red, the days it removes. We start from the raw data: 9,469 days, one band per well, each dot is the wellhead pressure of one day. '
          'Click one: days with no target, or with the pump stopped; the small red ticks at the foot of a band are days with no WHP reading at all. Click two: W03 after its new installation in August 1993, in practice another well. '
          'Click three, the largest step: disturbed days, that is the day before or after a shutdown, the pump running partially, or the pump discharge pressure off its norm. Click four: days where a gauge the model needs is missing. '
          'Last click, the global view: 864 days removed, 9.1 percent, and 8,605 kept. Nothing is dropped because it looks odd: every red dot has a rule.')
PX, PY, PW, PHT = 1.12, 1.50, Q['largeur'], Q['hauteur']; NA = Q['an1'] - Q['an0']
texte(s, .60, 1.20, 6.10, .26, para(r('The raw data: ', 11, BLEU, b=True), r(f'{tot:,} days. One dot = one day of one well, its wellhead pressure', 10, GRIS)), ancre='m')
image(s, os.path.join(ICI, 'qualite_brut.png'), PX, PY, PW, PHT, 'Raw data, all wells', 'Wellhead pressure of every raw day, one band per well from W01 to W05, from 1986 to 1996')
for k, w in enumerate(Q['puits']):
    texte(s, .60, PY + (k + .5) / 5 * PHT - .13, .50, .26, para(r(w, 10, SOMBRE, b=True)), ancre='m')
for a in range(Q['an0'], Q['an1']):
    texte(s, PX + (a - Q['an0']) / NA * PW, PY + PHT, PW / NA, .20, para(r(str(a), 9, GRIS)), 'c', 'm')
ETAPES_Q = [('No target, or pump stopped', f"no reading {CA['E1']} (red ticks), pump stopped {CA['E2']}, other {CA['E3']}"),
            ('Another installation', 'W03 after its new installation, August 1993'),
            ('Disturbed days', f"near a shutdown {CA['E6']}, partial run {CA['E7']}, Pd off its norm {CA['E8']}, other {CA['E5'] + CA['E9']}"),
            ('A needed gauge is missing', f"Pd down {CA['E11']} (models B and C), FLP or Pi absent {CA['E10']}")]
clics = []
for k, (titre_, detail) in enumerate(ETAPES_Q):                                                    # à chaque clic : les journées retirées en rouge sur l'image, et la carte de l'étape
    ov = image(s, os.path.join(ICI, f'qualite_etape{k + 1}.png'), PX, PY, PW, PHT, f'Removed at step {k + 1}', f'In red, the days removed at step {k + 1}: {titre_}')
    y = 1.20 + .66 * k; grp = groupe(s, f'Filter {k + 1}'); carte(grp, 6.82, y, 2.58, .62, T_ROUGE); pastille(grp, 6.90, y + .09, .26, k + 1, ROUGE, 10)
    texte(grp, 7.20, y + .02, 2.18, .58, [para(r(titre_, 10.5, SOMBRE, b=True)), para(r(f"{ET[str(k + 1)]} days: ", 9, ROUGE, b=True), r(detail, 9, GRIS))], ancre='m')
    clics.append([ov, grp])
grp = groupe(s, 'Global view'); carte(grp, 6.82, 3.86, 2.58, .58, SOMBRE)
texte(grp, 6.90, 3.86, 2.42, .58, [para(r(f'{tot - gard} days removed ({part})', 11.5, 'FFFFFF', b=True)), para(r(f'{gard:,} kept: the global view', 10, 'FFFFFF'))], 'c', 'm')
clics.append([grp]); animer(s, clics)

# ================================================================ 6. De près : à quoi ressemble une journée retirée (quatre mois de W05), et trois principes
EX = D['exemple_nettoyage']
s = diapo('Up close: what a removed day looks like', 1, ('Does cleaning flatter the score?', f"No: on the raw, uncleaned days of B the future-regime error is {psi(12.0, 'B')}, vs {psi(11.3, 'B')}."),
          'A zoom on four real months of W05. The wellhead pressure is steady, and the coloured dots are the days the rules remove: the pump was stopped, was running partially, or its discharge pressure had left its norm. '
          'The rules find those days from the pump current and the pump discharge pressure, without looking at the target. Impossible sensor values are blanked but the day is kept. '
          'Check: when the model predicts the raw days anyway, the error barely moves, so the cleaning does not flatter the result.')
texte(s, .60, 1.20, 5.45, .26, para(r(f"Four months of {EX['puits']} in 1991: ", 11, BLEU, b=True), r('wellhead pressure, psig', 10, GRIS)), ancre='m')
texte(s, .60, 1.44, 5.45, .22, para(r('● ', 10, BLEU), r('kept   ', 9.5, GRIS), r('● ', 10, SOMBRE), r('pump stopped, or the day before / after   ', 9.5, GRIS), r('● ', 10, ORANGE), r('running partially   ', 9.5, GRIS), r('● ', 10, ROUGE), r('Pd off its norm', 9.5, GRIS)), ancre='m')
lignes(s, .45, 1.66, 5.60, 2.74, [datetime.date.fromisoformat(d) for d in EX['dates']], [dict(nom='Kept', valeurs=EX['gardee'], couleur=BLEU, trait=1.5, taille=3), dict(nom='Pump stopped, or the day before or after', valeurs=EX['arret'], couleur=SOMBRE, trait=0, taille=7),
       dict(nom='Running partially', valeurs=EX['partielle'], couleur=ORANGE, trait=0, taille=7), dict(nom='Pump discharge off its norm', valeurs=EX['pd'], couleur=ROUGE, trait=0, taille=7)],
       legende=False, y_min=100, y_max=400, y_pas=100, dates='mmm', nom=f"WHP of {EX['puits']} over four months: days kept and days removed", sz=9)
bloc_titre(s, 6.25, 1.22, 3.15, .98, 'A physical reason, written down', 'Eleven rules with fixed thresholds; each removed day is logged with its rule.', T_VERT, VERT, sz=10)
bloc_titre(s, 6.25, 2.30, 3.15, .98, 'Rules do not look at the target', 'Disturbed days are found from the pump current and Pd. Only 7 days go because of WHP itself.', T_BLEU, BLEU, sz=10)
bloc_titre(s, 6.25, 3.38, 3.15, 1.02, 'Blank, do not invent', 'An impossible value (a 400 Hz pump frequency) is blanked and the day is kept. No gap is filled.', T_ORANGE, ORANGE, sz=10)

# ================================================================ 7. La grandeur physique : la perte de charge de la colonne
PH = D['physique']; PUITS = ['W01', 'W02', 'W03', 'W04', 'W05']
s = diapo('One physical quantity to compare the wells: the column loss', 2, ('Why it matters:', 'Pd is measured, so knowing the column loss is knowing WHP:  WHP = Pd − column loss.'),
          'Before any model, one physical quantity. Follow the fluid on each small chart: the pump lifts the pressure from Pi to Pd, the tubing column takes most of it back between the pump and the wellhead, and the choke takes the rest down to the flowline. '
          'The bold segment is the column loss, Pd minus WHP: the weight of the fluid above the pump, plus friction. It is between about 1,300 and 2,400 psi depending on the well, far larger than WHP itself. '
          'Since Pd is measured, a model that knows the column loss gives WHP by a subtraction. On W01 the medians only cover the 41 percent of days where the Pd gauge works.')
texte(s, .60, 1.20, 8.80, .42, para(r('Follow the fluid: ', 11, BLEU, b=True), r('the pump lifts the pressure (Pi → Pd), the tubing column takes most of it back (Pd → WHP: weight of the fluid above the pump, plus friction), '
                                                                                'the choke takes the rest (WHP → FLP).', 11, SOMBRE)), ancre='m')
LW = 1.70; GP = (8.80 - 5 * LW) / 4
for k, w in enumerate(PUITS):                                                                      # cinq petits profils de pression, comme dans l'analyse d'arbitrage : le tronçon Pd → WHP en gras
    x = .60 + k * (LW + GP); p = PH[w]['profil']
    carte(s, x, 1.70, LW, 2.32, 'FFFFFF', contour=GRILLE, rayon=.05, nom=f'Frame {w}'); texte(s, x, 1.73, LW, .26, para(r(w, 12, SOMBRE, b=True)), 'c', 'm')
    lignes(s, x + .03, 1.96, LW - .06, 1.40, ['Pi', 'Pd', 'WHP', 'FLP'], [dict(nom='Median pressure', valeurs=p, couleur=GRIS_CLAIR, trait=1.5, taille=5), dict(nom='Column loss', valeurs=[None, p[1], p[2], None], couleur=COUL[w], trait=3.5, taille=7)],
           legende=False, y_min=-800, y_max=3300, axe_y=False, grille=False, etiquettes={0: [f'{v:,}' for v in p]}, dessous=(2, 3), noms_en_bas=True, nom=f'Pressure profile {w}', sz=9)
    texte(s, x, 3.36, LW, .36, para(r(f"{PH[w]['colonne']:,}", 18, SOMBRE, b=True), r(f'{NB}psi', 10.5, GRIS)), 'c', 'm'); texte(s, x, 3.70, LW, .26, para(r('column loss', 10, GRIS)), 'c', 'm')
texte(s, .60, 4.06, 8.80, .40, para(r(f"Median pressures over the days analysed (Pi and Pd in psia, WHP and FLP in psig; on W01, over the {PH['W01']['pd_valide']}{NB}% of days where the Pd gauge works). "
                                      f'A constant offset of 35{NB}–{NB}135{NB}psi is added to each well’s pressures: it cancels in any difference.', 9.5, GRIS, i=True)), ancre='m')

# ================================================================ 8. La colonne bouge peu là où la WHP bouge beaucoup : séries et écarts-types
CW = D['colonne_whp']; rap = [PH[w]['et_whp'] / PH[w]['et_colonne'] for w in ('W02', 'W03', 'W05')]
s = diapo('The column loss moves little where WHP moves a lot', 2, ('So we predict the column loss:', f"on a probe model the future-regime error goes from {psi(47.9, 'CINQ')} to {psi(25.1, 'CINQ')}."),
          'How do we know the column loss is the right thing to predict? Look at how each quantity moves around its own median. On W05 the wellhead pressure swings by hundreds of psi while the column loss stays almost flat. '
          'The standard deviation says the same well by well: on W02, W03 and W05 the column loss is two and a half to four times steadier than WHP. Two exceptions, and they matter for the next slide. '
          'On W04 the column loss itself drifts, while its water cut goes from 0 to 52 percent. On W01 it is the reverse, and its Pd gauge is dead most of the time. '
          'On a probe model, predicting the column loss and then taking WHP as Pd minus the prediction nearly halves the future-regime error.')
texte(s, .60, 1.20, 4.95, .26, para(r('Deviation from the well’s own median, psi   ', 11, BLEU, b=True), r('▬ ', 10, GRIS_CLAIR), r('WHP   ', 10, GRIS), r('▬ ', 10, BLEU), r('column loss (Pd − WHP)', 10, GRIS)), ancre='m')
for k, (w, lib) in enumerate([('W05', 'the column loss stays flat while WHP swings'), ('W04', 'here the column loss itself drifts')]):
    y = 1.46 + 1.50 * k
    texte(s, .60, y, 4.95, .24, para(r(f'{w}  ', 11, SOMBRE, b=True), r(lib, 10, SOMBRE)), ancre='m')
    ser = [dict(nom=f'WHP {i + 1}', points=m, couleur=GRIS_CLAIR, taille=0, trait=1.25) for i, m in enumerate(CW[w]['whp'])] + [dict(nom=f'Column loss {i + 1}', points=m, couleur=BLEU, taille=0, trait=2) for i, m in enumerate(CW[w]['col'])]
    nuage(s, .45, y + .20, 5.10, 1.28, ser, legende=False, x_min=1987, x_max=1996, x_pas=1, x_fmt='0', y_min=-400, y_max=400, y_pas=200, nom=f'WHP and column loss over time, {w}', sz=9)
texte(s, 5.75, 1.20, 3.65, .26, para(r('Standard deviation per well, psi', 11, BLEU, b=True)), ancre='m')
barres(s, 5.60, 1.44, 3.85, 1.72, PUITS, [('WHP', [PH[w]['et_whp'] for w in PUITS]), ('Column loss (Pd − WHP)', [PH[w]['et_colonne'] for w in PUITS])], [GRIS_CLAIR, BLEU], horizontal=False, ecart=60, legende=True,
       etiquettes={0: [f"{PH[w]['et_whp']:.0f}" for w in PUITS], 1: [f"{PH[w]['et_colonne']:.0f}" for w in PUITS]}, maxi=250, pas=50, nom='Standard deviation of WHP and of the column loss', sz=9)
carte_texte(s, 5.75, 3.22, 3.65, 1.22, [para(r('W02, W03, W05  ', 10.5, BLEU, b=True), r(f'column loss {min(rap):.1f} to {max(rap):.1f} times steadier than WHP', 10, SOMBRE), apres=3),
                                        para(r('W04  ', 10.5, VERT, b=True), r(f"both move ({PH['W04']['et_whp']:.0f} vs {PH['W04']['et_colonne']:.0f}{NB}psi); its water cut spans {PH['W04']['bsw'][0]} to {PH['W04']['bsw'][1]}{NB}%", 10, SOMBRE), apres=3),
                                        para(r('W01  ', 10.5, ORANGE, b=True), r(f"the reverse ({PH['W01']['et_whp']:.0f} vs {PH['W01']['et_colonne']:.0f}{NB}psi), and Pd is valid on {PH['W01']['pd_valide']}{NB}% of days only", 10, SOMBRE))], T_BLEU2, ancre='m')

# ================================================================ 9. Trois comportements, trois modèles
n = D['n']; tt = lambda g: n[g]['train'] + n[g]['val'] + n[g]['test']; pct = lambda v: f'{v}{NB}%'.replace('-', '−')
s = diapo('Three behaviours, three models', 2, ('Next question:', 'does each well really gain from its group? Look at the RMSE well by well.'),
          'Each well’s behaviour in one chart. Two one-line rules: WHP equals Pd minus a constant, the well follows its pump; WHP equals the flowline pressure plus a constant, the well follows its flowline. '
          'Each bar is the share of the error of a constant forecast that the rule removes. W02, W03 and W05 follow the pump: more than 60 percent removed. W01 follows the flowline; there the pump rule does worse than a constant, '
          'and its Pd gauge has been dead since October 1991, so the column loss cannot be its target. W04 follows neither: its column loss drifts. Hence three models. A is W01 alone and predicts the choke loss, WHP minus FLP. '
          'B groups W02, W03 and W05 and predicts the column loss. C is W04 alone, with pump frequency and liquid rate added. The grouping was then checked on trials: next slide.')
texte(s, .60, 1.20, 4.75, .26, para(r('What drives each well’s WHP?', 11, BLEU, b=True)), ancre='m')
texte(s, .60, 1.44, 4.75, .22, para(r('■ ', 10, BLEU), r('follows the pump (Pd − constant)    ', 10, GRIS), r('■ ', 10, ORANGE), r('follows the flowline (FLP + constant)', 10, GRIS)), ancre='m')
barres(s, .45, 1.66, 4.80, 1.58, PUITS, [('Follows the pump', [PH[w]['suit_pompe'] for w in PUITS]), ('Follows the flowline', [PH[w]['suit_ligne'] for w in PUITS])], [BLEU, ORANGE], horizontal=False, ecart=60,
       etiquettes={0: [pct(PH[w]['suit_pompe']) for w in PUITS], 1: [pct(PH[w]['suit_ligne']) for w in PUITS]}, mini=-150, maxi=100, pas=50, fmt=f'0"{NB}%"', nom='What drives WHP, well by well', sz=9)
XI, LIM = 5.45, 3.95; EC = LIM / 1920                                                              # les cinq puits dans la cinématique, étiquetés à la couleur de leur modèle
image(s, os.path.join(ICI, 'film_champ.jpg'), XI, 1.22, LIM, 600 * EC, 'Five wells (3D film)', 'Still from the project’s 3D film: the five wells in a row on the field')
for w, px, c in zip(PUITS, (90, 593, 960, 1327, 1830), (ORANGE, BLEU, BLEU, VERT, BLEU)):
    xc = min(max(XI + px * EC, XI + .29), XI + LIM - .29); sh = carte(s, xc - .25, 1.47, .50, .20, c, rayon=.5, nom=f'Tag {w}'); remplir(sh.text_frame, para(r(w, 9.5, 'FFFFFF', b=True)), 'c', 'm', marge=0)
texte(s, XI, 1.22 + 600 * EC + .01, LIM, .20, para(r('Our five wells in the project’s 3D film (invented scenery)', 8.5, GRIS, i=True)))
texte(s, XI, 2.68, LIM, .56, para(r('Each bar: ', 10, BLEU, b=True), r('share of a constant forecast’s error that a one-line rule removes. 100 % = the rule explains all that a constant misses; below 0 = worse than a constant.', 10, SOMBRE)), ancre='m')
GROUPES = [('A', 'W01 alone', ORANGE, T_ORANGE, 'Follows the flowline; Pd gauge dead', 'WHP − FLP (choke loss)', 'Pi − FLP, BSW, Choke, Freq, Rate'),
           ('B', 'W02 + W03 + W05', BLEU, T_BLEU, 'Follow the pump; steady column loss', 'Pd − WHP (column loss)', 'Pd − FLP, Pd − Pi, Pi − FLP, BSW, Choke'),
           ('C', 'W04 alone', VERT, T_VERT, 'Follows neither; drifting column loss', 'Pd − WHP (column loss)', 'the five of B, plus Freq and Rate')]
for k, (g, puits, c, fond, pourquoi, cible, entrees) in enumerate(GROUPES):
    x = .60 + 2.985 * k; carte(s, x, 3.30, 2.83, 1.14, fond, nom=f'Model {g}'); pastille(s, x + .10, 3.37, .30, g, c, 12)
    texte(s, x + .46, 3.34, 2.30, .36, para(r(puits, 12, SOMBRE, b=True), r(f'   {tt(g):,} days', 10, GRIS)), ancre='m')
    texte(s, x + .10, 3.71, 2.63, .72, [para(r(pourquoi, 10, SOMBRE), apres=2), para(r('Target  ', 9.5, c, b=True), r(cible, 9.5, SOMBRE), apres=1), para(r('Inputs  ', 9.5, c, b=True), r(entrees, 9.5, SOMBRE))])

# ================================================================ 10. Les regroupements tiennent-ils ? RMSE de chaque puits et d'ensemble
RG = D['regroupements']['avant']; rr, un, tous = RG; RT = D['regroupements']['test']; rang = D['rang_retenu']['huber']['test']; rang = {1: '1st', 2: '2nd', 3: '3rd'}.get(rang, f'{rang}th')
CLE = ['W02', 'W03', 'W04', 'W05', 'tous']; CAT = ['W02', 'W03', 'W04', 'W05', 'Overall, all days pooled']
s = diapo('Does the grouping hold? RMSE per well and overall', 2, ('Honest limit:', f"the gap to one model per well, {psi(un['ecart'][0], 'Q')}, is not established: 95{NB}% interval [{sg(un['ecart'][1])}; {sg(un['ecart'][2])}]."),
          'This is the check that the grouping holds, read in RMSE, well by well and overall, with the retained model itself, in the future regime. Three ways of grouping the four wells that have a Pd gauge: ours, one model per well, one single model. '
          'Overall, ours has the lowest RMSE, and it is the best of the fifteen possible groupings. W03 is the well that gains from its group: 53 psi alone, 33 in the group. W04 must stay apart: merged with the others its RMSE goes from 31 to 111 psi. '
          'A single model would do a little better on W03 and W05, but W04 pays for it. W01 has no Pd, so it cannot share the column-loss target at all. Two limits. Against one model per well the gap is not established. '
          'And in the known regime the groupings are within a psi of each other: ours ranks fifth of fifteen with Huber, 18.0 psi against 17.5 for one model per well. Keep in mind that W02 only has 75 scored days.')
texte(s, .60, 1.20, 5.60, .26, para(r('RMSE in the future regime, psi ', 11, BLEU, b=True), r('(% of the four wells’ median WHP, 302 psi) · Huber', 10, GRIS)), ancre='m')
ordre = (tous, un, rr)                                                                             # barres horizontales : séries et catégories à l'envers pour lire de haut en bas
barres(s, .45, 1.44, 5.75, 3.00, CAT[::-1], [(x['nom'], [x[c] for c in CLE][::-1]) for x in ordre], [GRIS_CLAIR, BLEU_CLAIR, BLEU], ecart=40, legende=True,
       etiquettes={i: [court(x[c], 'Q') for c in CLE][::-1] for i, x in enumerate(ordre)}, maxi=140, pas=20, nom='RMSE by way of grouping', sz=9)
bloc_titre(s, 6.35, 1.22, 3.05, 1.22, 'Best of the 15 possible groupings', f"in the future regime, with each of the three models tried: {psi(rr['tous'], 'Q')} overall, vs {psi(un['tous'], 'Q')} with one model per well. "
           f"In the known regime it ranks {rang}: {psi(RT[0]['tous'], 'Q')} vs {psi(RT[1]['tous'], 'Q')}.", T_VERT, VERT, sz=10)
bloc_titre(s, 6.35, 2.52, 3.05, .90, 'W03 gains, W04 must stay apart', f"W03 alone: {psi(un['W03'], 'Q')}; in its group: {psi(rr['W03'], 'Q')}. W04 merged with the others: {psi(tous['W04'], 'Q')}.", T_BLEU, BLEU, sz=10)
bloc_titre(s, 6.35, 3.50, 3.05, .94, 'And W01?', f"No Pd: it can only share the target WHP − FLP. Learnt with the four others, known regime: {psi(D['w01']['test'][0], 'A')} → {psi(D['w01']['test'][1], 'A')}.", T_ORANGE, ORANGE, sz=10)

# ================================================================ 11. Le choix des variables : pas les mêmes entrées, parce que pas la même physique (exemple de A et de B)
VA = D['variables']; CG = (ORANGE, BLEU, VERT); ea, eb = VA['A']['jeux']['E']['ecart_rigide_avant'], VA['B']['jeux']['E']['ecart_rigide_avant']
s = diapo('Variable selection: different physics, different inputs', 2, ('Same candidates, opposite verdicts:', 'pump frequency and liquid rate help W01, and hurt B. The physics differs, so do the inputs.'),
          'How did we choose the inputs? The same three candidate sets were tried on every grouping: the essential ones, pressures, water cut and choke; the same plus pump frequency and liquid rate; and the same plus wellhead temperature and drive current. '
          'Take A and B. Model A describes the choke loss, WHP minus FLP: what a choke takes depends on the flow through it, so frequency and rate help, and the future-regime error of a linear probe drops from 44 to 34 psi. '
          'Model B describes the column loss, Pd minus WHP: the weight of the fluid above the pump. The pressures along the path and the water cut are enough, and adding frequency and rate makes it worse, 13.9 against 11.3 psi. '
          'So A and B do not get the same inputs because they do not describe the same physics. W04 behaves like W01: 30 psi without frequency and rate, 20 with them. Temperature and current bring nothing worth two more inputs. '
          'These trials were run with a linear probe on the raw pressures; with boosted trees the three sets stay within about 3 psi of each other.')
texte(s, .60, 1.20, 3.15, .26, para(r('Which input in which model', 11, BLEU, b=True)), ancre='m')
XM = (2.66, 3.08, 3.50)
VARS_M = [('Pd − FLP', '-ff'), ('Pd − Pi', '-ff'), ('Pi − FLP', 'fff'), ('Water cut (BSW)', 'fff'), ('Choke opening', 'fff'), ('Pump frequency', 'fvf'), ('Liquid rate', 'fvf'), ('Temperature, drive current', 'vvv')]
for j, g in enumerate('ABC'): pastille(s, XM[j] - .14, 1.50, .28, g, CG[j], 10.5)
for i, (nom_, etat) in enumerate(VARS_M):                                                          # une ligne par variable, une colonne par modèle : pleine = retenue, vide = essayée puis écartée
    y = 2.02 + .27 * i; trait(s, .60, y - .135, 3.72, y - .135, GRILLE, .5); texte(s, .60, y - .12, 1.92, .24, para(r(nom_, 10, SOMBRE)), ancre='m')
    for j, e in enumerate(etat):
        if e == 'f': forme(s, MSO_SHAPE.OVAL, XM[j] - .075, y - .075, .15, .15, CG[j], nom=f'{nom_} kept in {"ABC"[j]}')
        elif e == 'v': forme(s, MSO_SHAPE.OVAL, XM[j] - .075, y - .075, .15, .15, 'FFFFFF', contour=GRIS_CLAIR, nom=f'{nom_} tried in {"ABC"[j]}, not kept')
        else: texte(s, XM[j] - .22, y - .12, .44, .24, para(r('no Pd', 8, GRIS_CLAIR, i=True)), 'c', 'm')
texte(s, .60, 4.06, 3.15, .40, [para(r('● ', 10, GRIS), r('kept      ', 9.5, GRIS), r('○ ', 10, GRIS_CLAIR), r('tried, not kept', 9.5, GRIS)),
                                para(r('A', 9.5, ORANGE, b=True), r(' W01    ', 9.5, GRIS), r('B', 9.5, BLEU, b=True), r(' W02, W03, W05    ', 9.5, GRIS), r('C', 9.5, VERT, b=True), r(' W04', 9.5, GRIS))], ancre='m')
PAN = [('A', ORANGE, T_ORANGE, 'The choke loss, WHP − FLP', 'What the choke takes depends on the flow through it: pump frequency and liquid rate carry it.', 'H', 60),
       ('B', BLEU, T_BLEU, 'The column loss, Pd − WHP', 'The weight of the fluid above the pump: the pressures along the path and the water cut are enough.', 'E', 20)]
JEUX = [('E', 'Essential*'), ('H', '+ frequency, rate'), ('X', '+ temperature, current')]
for k, (g, c, fond, cible, phys, garde, haut) in enumerate(PAN):                                   # deux exemples : la physique décrite, puis l'erreur de chaque jeu de variables candidat
    x = 3.95 + 2.78 * k; carte(s, x, 1.22, 2.67, .98, fond, nom=f'Physics of model {g}'); pastille(s, x + .10, 1.30, .28, g, c, 10.5)
    texte(s, x + .44, 1.27, 2.18, .30, para(r(cible, 11, SOMBRE, b=True)), ancre='m'); texte(s, x + .10, 1.60, 2.50, .58, para(r(phys, 9.5, SOMBRE)))
    v = [VA[g]['jeux'][j]['rigide_avant'] for j, _ in JEUX]
    barres(s, x - .10, 2.24, 2.85, 1.88, [n_ for _, n_ in JEUX], [('Future-regime error', v)], [[c if j == garde else GRIS_CLAIR for j, _ in JEUX]], horizontal=False, ecart=60, etiquettes={0: [court(x_, g) for x_ in v]}, maxi=haut,
           nom=f'Variable sets tried on model {g}', sz=9)
texte(s, 3.95, 4.10, 5.45, .36, para(r('Future-regime error of a linear probe model, psi (% of the grouping’s median WHP). Coloured bar: the set we kept. * pressures, water cut, choke.', 9, GRIS, i=True)), ancre='m')

# ================================================================ 12. Un test honnête : le découpage réel, puis la marche avant
DC = D['decoupage']; P_ = D['predites']; hk = D['hasard_knn']; JEU = dict(train=BLEU, val=VERT, test=ORANGE)
s = diapo('A fair test: two questions, two scores', 3, ('The score we announce:', 'strict walk-forward. Baseline to beat: a constant per well and installation, i.e. no model.'),
          'Two different questions. Known regime: this is the real split, well by well. Each 200-day window gives 70 percent of its days to training, 15 to validation and 15 to test, so every period of the history is trained on and tested on. '
          'Future regime: we walk forward. At each round we refit and retune on the past only, then predict the next 200 days. That is the score we announce. '
          'Why not a random split: neighbouring days look alike, so a nearest-neighbour model looks far better than it is. Why not a single chronological cut: 96 percent of the test days would be outside the training range.')
texte(s, .60, 1.20, 6.30, .26, para(r('Known regime  ', 12, BLEU, b=True), r('how accurate in regimes the model has already seen?', 10.5, SOMBRE)), ancre='m')
texte(s, 5.90, 1.20, 3.50, .26, para(r('■ ', 10, BLEU), r('70 % train   ', 10, GRIS), r('■ ', 10, VERT), r('15 % validation   ', 10, GRIS), r('■ ', 10, ORANGE), r('15 % test', 10, GRIS)), 'r', 'm')
X0, AN0, EA = 1.20, 1986, (9.40 - 1.20) / 11; xa = lambda a: X0 + (a - AN0) * EA                   # le découpage réel : une ligne par puits, un rectangle par période
for a in range(1986, 1998):
    trait(s, xa(a), 1.50, xa(a), 2.48, GRILLE, .5, nom=f'Year {a}')
    if a < 1997: texte(s, xa(a), 2.47, EA, .20, para(r(str(a), 9, GRIS)), 'c', 'm')
for i, w in enumerate(PUITS):
    y = 1.53 + .19 * i; texte(s, .60, y - .04, .58, .23, para(r(w, 10, SOMBRE, b=True)), ancre='m'); grp = s.shapes.add_group_shape(); grp.name = f'Split {w}'
    for a, b, j in DC[w]:
        forme(grp, MSO_SHAPE.RECTANGLE, xa(a), y, max(xa(b) - xa(a), .012), .15, JEU[j])
texte(s, .60, 2.72, 4.40, .26, para(r('Future regime  ', 12, ORANGE, b=True), r('how accurate once the well has changed?', 10.5, SOMBRE)), ancre='m')
for k in range(3):
    y = 3.02 + .14 * k; w = 1.00 + .75 * k; bloc(s, .60, y, w, .11, BLEU, rayon=.3); bloc(s, .60 + w + .03, y, .70, .11, ORANGE, rayon=.3)
texte(s, 5.20, 2.72, 4.20, .26, para(r('■ ', 10, BLEU), r('past: refit and retune   ', 10, GRIS), r('■ ', 10, ORANGE), r('next 200 days: predict', 10, GRIS)), 'r', 'm')
texte(s, 4.10, 2.96, 5.30, .50, [para(r('Strict walk-forward: ', 10.5, SOMBRE, b=True), r('at every round, every model is refitted and retuned on the past only, then predicts the next 200 days.', 10, SOMBRE), apres=2),
                                 para(r(f"{P_['A']:,} / {P_['B']:,} / {P_['C']:,} days scored this way (W01 / B / W04)", 10, GRIS))], ancre='m')
bloc_titre(s, .60, 3.56, 4.30, .90, 'Why not a random split?', f"Neighbouring days look alike. k-NN on B: {psi(hk['B'][0], 'B')} on random days, {psi(hk['B'][1], 'B')} on blocks. On W04: {psi(hk['C'][0], 'C')} vs {psi(hk['C'][1], 'C')}.", T_BLEU2, BLEU, sz_t=11, sz=10)
bloc_titre(s, 5.10, 3.56, 4.30, .90, 'Why not a single chronological cut?', '96 % of test days would have an input outside the training range (5 % with rolling windows): it would only measure extrapolation.', T_BLEU2, BLEU, sz_t=11, sz=10)

# ================================================================ 13. Quinze candidats, réglés de la même façon : ce que fait un réglage, comment on le choisit
CX = D['complexite']
s = diapo('Fifteen candidates, tuned the same way', 4, ('Fair comparison:', 'same days, same protocol and same tuning effort for every model.'),
          'Fifteen models in four families, from a plain linear regression to a neural network, plus two baselines with no model. Every model has settings, its hyperparameters, and we have to choose them. '
          'The chart shows what one setting does, on a decision tree: the deeper the tree, the lower the training error, down to zero: the tree memorises. Validation stops improving around depth 6, and in the future regime the error never goes below about 14 psi. '
          'So a setting is never chosen on the training error. The method is the same for every model: a short grid, every combination tried, 110 trials per grouping, each scored on validation; the test is read once. '
          'Example on the right, Huber on B: its threshold epsilon barely matters, its penalty alpha does. In the strict walk-forward the whole search is redone at every round.')
FAM = [('Linear (6)', 'Linear, Ridge, Elastic Net, Huber (robust), Polynomial, Splines'), ('Neighbours & kernels (3)', 'k-nearest neighbours, SVR (RBF kernel), Gaussian process'),
       ('Trees (5)', 'Decision tree, Random forest, Extra-Trees, Gradient boosting, Hist. gradient boosting'), ('Neural network (1)', 'Multi-layer perceptron. Plus 2 baselines with no model')]
for k, (t, d) in enumerate(FAM):
    bloc_titre(s, .60 + 2.23 * k, 1.20, 2.11, .80, t, d, T_BLEU2, BLEU, sz_t=11, sz=9.5)
texte(s, .60, 2.08, 4.40, .26, para(r('What a setting does: ', 11, BLEU, b=True), r('decision tree on B, MAE (psi) against its depth', 10, GRIS)), ancre='m')
texte(s, .60, 2.32, 4.40, .22, para(r('▬ ', 10, BLEU), r('training   ', 10, GRIS), r('▬ ', 10, VERT), r('validation   ', 10, GRIS), r('▬ ', 10, ORANGE), r('test   ', 10, GRIS), r('▬ ▬ ', 10, SOMBRE), r('future regime', 10, GRIS)), ancre='m')
lignes(s, .45, 2.52, 4.60, 1.56, [str(v) for v in CX['valeurs']], [dict(nom='Training', valeurs=CX['train'], couleur=BLEU, trait=2, taille=4), dict(nom='Validation', valeurs=CX['val'], couleur=VERT, trait=2, taille=4),
       dict(nom='Test', valeurs=CX['test'], couleur=ORANGE, trait=2, taille=4), dict(nom='Future regime', valeurs=CX['avant'], couleur=SOMBRE, trait=2, taille=4, tirets=True)], legende=False, y_min=0, y_max=25, y_pas=5, nom='Decision tree on B: error against depth', sz=9)
texte(s, .60, 4.06, 4.40, .40, para(r(f"Deeper = memorising: training falls to 0, validation stops improving near depth 6, the future regime never goes below {psi(min(CX['avant']), 'B')}.", 9.5, GRIS, i=True)), ancre='m')
texte(s, 5.15, 2.08, 4.25, .26, para(r('How we choose it: ', 11, BLEU, b=True), r('a grid search scored on validation', 10, GRIS)), ancre='m')
PAS = [f"A short grid per model, all combinations tried: {D['essais']} trials per grouping", 'Each trial: fit on the training days, score on validation (MAE)', 'Best kept, test read once; redone at every walk-forward round']
for k, t in enumerate(PAS):
    pastille(s, 5.15, 2.42 + .34 * k, .26, k + 1, sz=10); texte(s, 5.49, 2.38 + .34 * k, 3.91, .34, para(r(t, 10, SOMBRE)), ancre='m')
G = {(float(x['reglages'].split(',')[0].split(':')[1]), float(x['reglages'].split(':')[2])): x for x in D['grille']}
texte(s, 5.15, 3.44, 4.25, .24, para(r('Huber on B: validation MAE, psi ', 10.5, BLEU, b=True), r('(% of median WHP)', 9.5, GRIS)), ancre='m')
cel = lambda e, a: f"{G[(e, a)]['mae']:.2f} ({pc(G[(e, a)]['mae'], 'B')})" + ('  kept' if G[(e, a)]['retenu'] else '')
tableau(s, 5.15, 3.70, [.85, 1.30, 1.05, 1.05], [['', 'α = 0.001', 'α = 1', 'α = 100'], ['ε = 1.35'] + [cel(1.35, a) for a in (.001, 1, 100)], ['ε = 2.0'] + [cel(2.0, a) for a in (.001, 1, 100)]], h_ligne=.24, sz=9.5,
        gras={(2, 1), (1, 0), (2, 0)}, nom='Huber grid on B')

# ================================================================ 14. Régime connu contre régime à venir : la carte qui situe chaque modèle
h = {g: M[g]['huber']['mae_strict'] for g in 'ABC'}; c0 = {g: M[g]['constante']['mae_strict'] for g in 'ABC'}
FAMILLES = [('linéaire', 'Linear', BLEU), ('arbres', 'Trees', VERT), ('voisinage', 'Neighbours & kernels', BLEU_CLAIR), ('réseau', 'Neural network', SOMBRE)]
COURT_M = dict(huber='Huber', ridge='Ridge', lineaire='Linear regression', elastic='Elastic Net', poly2='Polynomial', splines='Splines', knn='k-NN', svr='SVR', gp='Gaussian process', arbre='Decision tree', foret='Random forest',
               extra='Extra-Trees', gbm='Gradient boosting', hgb='Hist. grad. boosting', mlp='Neural network')


def carte_modeles(s, g, x, y, w, h_, bx, by, pos=None, coins=None, x_titre=None, y_titre=None, sz=9, pas=(1, 1), nom=None):
    """Chaque modèle placé selon son erreur en régime connu (abscisse) et en régime à venir (ordonnée). pos : côté du nom de chaque modèle
    (None = seul Huber est nommé) ; coins : les quatre légendes de quadrant ; en pointillé, la médiane des quinze modèles sur chaque axe."""
    mods = [m for m in D['modeles'][g] if m['cle'] != 'constante']; dans = lambda m: bx[0] <= m['mae_test'] <= bx[1] and by[0] <= m['mae_strict'] <= by[1]
    mx, my = sorted(m['mae_test'] for m in mods)[len(mods) // 2], sorted(m['mae_strict'] for m in mods)[len(mods) // 2]
    ser = []; cst = D['modeles'][g][[m['cle'] for m in D['modeles'][g]].index('constante')]
    for f, nomf, col in FAMILLES:
        pts = [m for m in mods if m['famille'] == f and m['cle'] != 'huber' and dans(m)]
        if pts: ser.append(dict(nom=nomf, points=[[m['mae_test'], m['mae_strict']] for m in pts], couleur=col, taille=8 if pos else 6, etiquettes=[COURT_M[m['cle']] if pos else None for m in pts], positions=[(pos or {}).get(m['cle'], 'r') for m in pts], sz_etiq=sz))
    hb = M[g]['huber']; ser.append(dict(nom='Huber (retained)', points=[[hb['mae_test'], hb['mae_strict']]], couleur=ORANGE, taille=11 if pos else 9, etiquettes=['Huber'], positions=[(pos or {}).get('huber', 'r')], gras=True, sz_etiq=sz + (1 if pos else 0)))
    ser += [dict(nom='Median, known regime', points=[[mx, by[0]], [mx, by[1]]], couleur=GRIS_CLAIR, taille=0, trait=1, tirets=True), dict(nom='Median, future regime', points=[[bx[0], my], [bx[1], my]], couleur=GRIS_CLAIR, taille=0, trait=1, tirets=True)]
    if by[0] <= cst['mae_strict'] <= by[1] and pos is None:
        ser.append(dict(nom='No model', points=[[bx[0], cst['mae_strict']], [bx[0] + .55 * (bx[1] - bx[0]), cst['mae_strict']], [bx[1], cst['mae_strict']]], couleur=ROUGE, taille=0, trait=1, etiquettes=[None, 'no model', None], positions=['t', 't', 't'], c_etiq=ROUGE, italique=True, sz_etiq=sz))
    if coins:
        d = (.012 * (bx[1] - bx[0]), .06 * (by[1] - by[0])); P4 = [[bx[0] + d[0], by[1] - d[1]], [bx[0] + d[0], by[0] + 1.6 * d[1]], [bx[1] - d[0], by[0] + 1.6 * d[1]], [bx[1] - d[0], by[1] - d[1]]]
        ser.append(dict(nom='Quadrants', points=P4, couleur=GRIS, taille=0, trait=0, etiquettes=coins, positions=['r', 'r', 'l', 'l'], c_etiq=GRIS, italique=True, sz_etiq=sz))
    return nuage(s, x, y, w, h_, ser, legende=False, x_titre=x_titre, y_titre=y_titre, x_min=bx[0], x_max=bx[1], x_pas=pas[0], y_min=by[0], y_max=by[1], y_pas=pas[1], nom=nom, sz=sz)


mB = M['B']; meil = min((m for m in D['modeles']['B'] if m['cle'] != 'constante'), key=lambda m: m['mae_test'])
s = diapo('Known regime vs future regime: where each model stands', 4, ('Reading the map:', 'left = accurate on days like those it has seen; low = accurate once the well has changed. Huber is the lowest point on the three maps.'),
          'One map instead of two rankings. Each dot is a model. To the left, it is accurate in the known regime, on the test days of the rolling split. Lower, it is accurate in the future regime, the strict walk-forward. The dotted lines are the medians of the fifteen models, '
          'so the four corners read: good on known days only, good in both, good in the future only, good in neither. '
          'On B the flexible models, the neural network, k-nearest neighbours and the tree ensembles, are far to the left: about 3 to 4 psi on known days. But once the well changes they all climb to 12 psi or more, and Huber, a plain linear model, is the lowest point at about 10 psi. '
          'On W04 the picture is the same, sharper: the linear models are the low ones. On W01 every model sits at the level of no model at all. So the model we keep is the one that stays low on the three maps, not the one that is furthest left. '
          'Honest note: on B the lead of Huber over the best flexible models is about 1.5 psi, and that gap is not established.')
texte(s, .60, 1.20, 8.80, .24, para(r('● ', 10, BLEU), r('linear   ', 9.5, GRIS), r('● ', 10, VERT), r('trees   ', 9.5, GRIS), r('● ', 10, BLEU_CLAIR), r('neighbours & kernels   ', 9.5, GRIS), r('● ', 10, SOMBRE), r('neural network   ', 9.5, GRIS),
                                    r('● ', 11, ORANGE), r('Huber, retained   ', 9.5, GRIS), r('┄ ', 10, GRIS_CLAIR), r('median of the 15 models', 9.5, GRIS)), ancre='m')
POS_B = dict(mlp='l', knn='b', extra='t', foret='r', gbm='l', hgb='r', arbre='r', svr='r', huber='r', ridge='r', lineaire='r', splines='r', elastic='l')
carte_modeles(s, 'B', .45, 1.42, 5.75, 2.78, (1, 11), (10, 15), POS_B, ['good on known days only', 'good in both regimes', 'good in the future only', 'good in neither'],
              x_titre='Known regime: MAE on B, psi', y_titre='Future regime: MAE on B, psi', nom='Map of the models on B')
texte(s, .60, 4.18, 5.55, .26, para(r(f"1 psi = {100 / REF['B']:.2f}{NB}% of B’s median WHP. Higher up, off the map: Gaussian process, polynomial, and no model at {psi(c0['B'], 'B')}.", 9, GRIS, i=True)), ancre='m')
for k, (g, nomg, bx, by, pas_, lib) in enumerate([('C', 'W04', (6, 16), (22, 38), (2, 4), 'same picture, sharper'), ('A', 'W01', (4, 13), (19, 28), (3, 3), 'everyone at the level of no model')]):
    y = 1.42 + 1.50 * k; texte(s, 6.35, y, 3.05, .24, para(r(f'{nomg}  ', 11, SOMBRE, b=True), r(lib, 10, GRIS)), ancre='m')
    carte_modeles(s, g, 6.20, y + .20, 3.25, 1.28, bx, by, pas=pas_, sz=8, nom=f'Map of the models on {nomg}')

# ================================================================ 15. Pourquoi les modèles souples décrochent : plus l'épreuve est stricte, plus ils perdent
SU = D['surapprentissage']['modeles']; melange = min(v[5] for v in SU.values())
s = diapo('Why flexible models slip: they remember neighbouring days', 4, ('That is why', 'we announce the strict walk-forward, and why a simple model is the safe choice.'),
          'Is that overfitting to noise? We checked. From left to right the test days look less and less like the training days. On the training days a flexible model is almost perfect. On a random split or on our rolling blocks it is still at 3 to 4 psi. '
          'Now forbid any training day within 60 days of a test day: Extra-Trees goes from about 4 to 15 psi, the neural network to 10. Huber does not move: about 7 psi in all three. In walk-forward they all meet around 11 to 14 psi. '
          'So the flexible models are not fitting noise: validation and test agree, and with a shuffled target every model falls to 27 psi or worse. They are remembering neighbouring days, and that memory is useless once the well has changed.')
texte(s, .60, 1.20, 5.60, .26, para(r('MAE on B, psi, as the test gets stricter', 11, BLEU, b=True)), ancre='m')
texte(s, .60, 1.44, 5.60, .22, para(r('▬ ', 10, ORANGE), r('Huber   ', 9.5, GRIS), r('▬ ', 10, BLEU_CLAIR), r('k-nearest neighbours   ', 9.5, GRIS), r('▬ ', 10, VERT), r('Extra-Trees   ', 9.5, GRIS), r('▬ ', 10, SOMBRE), r('neural network', 9.5, GRIS)), ancre='m')
lignes(s, .45, 1.66, 5.75, 2.50, ['Training days', 'Random split', 'Rolling blocks (our test)', '60-day embargo', 'Walk-forward'],
       [dict(nom='k-nearest neighbours', valeurs=SU['k-nearest neighbours'][:5], couleur=BLEU_CLAIR, trait=2, taille=5), dict(nom='Extra-Trees', valeurs=SU['Extra-Trees'][:5], couleur=VERT, trait=2, taille=5),
        dict(nom='Neural network', valeurs=SU['Neural network (MLP)'][:5], couleur=SOMBRE, trait=2, taille=5), dict(nom='Huber', valeurs=SU['Huber (robust)'][:5], couleur=ORANGE, trait=3.25, taille=7)],
       legende=False, y_min=0, y_max=18, y_pas=3, etiquettes={3: [f'{v:.1f}' for v in SU['Huber (robust)'][:5]]}, dessous=(3, 4), nom='Error on B as the test gets stricter', sz=9)
texte(s, .60, 4.16, 5.60, .26, para(r('From left to right, the test days look less and less like the training days.', 9.5, GRIS, i=True)), ancre='m')
bloc_titre(s, 6.35, 1.22, 3.05, 1.00, 'Not noise', f"Validation and test agree, and with a shuffled target every model falls to {psi(melange, 'B')} or worse.", T_VERT, VERT, sz=10)
bloc_titre(s, 6.35, 2.32, 3.05, 1.16, 'Memory of neighbouring days', f"No training day within 60 days of the test: Extra-Trees goes from {psi(SU['Extra-Trees'][2], 'B')} to {psi(SU['Extra-Trees'][3], 'B')}.", T_ORANGE, ORANGE, sz=10)
bloc_titre(s, 6.35, 3.58, 3.05, .84, 'Huber does not move', f"{psi(SU['Huber (robust)'][2], 'B')} on our test, {psi(SU['Huber (robust)'][3], 'B')} with the embargo.", T_BLEU, BLEU, sz=10)

# ================================================================ 16. Le modèle retenu, puits par puits : MAE, RMSE et R²
H = D['huber']; HP = {x['nom']: x for x in H}; ordre = ['W01', 'W02', 'W03', 'W05', 'W04']; a_, c_ = M['A'], M['C']
s = diapo('The retained model: Huber, well by well', 4, ('Why Huber:', 'linear (weights you can read), robust (one bad reading weighs little), first in MAE when the regime changes.'),
          'The retained model, well by well, in the future regime. Two bars per well: MAE, the typical error, and RMSE, which punishes the large ones; R squared is written next to each well. W02 and W05 are well predicted, W03 and W04 are the hard wells, '
          'and on W01 the error is about 10 percent of the pressure. On B we give both conventions: about 10 psi with each well weighing the same, about 14 with all days pooled, because W03 has many more days than W02. '
          'Judged on MAE, Huber is first on the three groupings. Judged on RMSE it stays first on B, but it is second on W01 and fifth on W04; none of these gaps is established. '
          'The adjusted R squared equals R squared to the third decimal, because we have hundreds of days for about ten columns.')
texte(s, .60, 1.20, 5.60, .26, para(r('Huber in the future regime, psi ', 11, BLEU, b=True), r('(% of the grouping’s median WHP) · strict walk-forward', 10, GRIS)), ancre='m')
lig = [HP[w] for w in ordre][::-1]
barres(s, .45, 1.44, 5.75, 2.56, [f"{x['nom']}   R² {x['r2']:.2f}" for x in lig], [('RMSE', [x['rmse'] for x in lig]), ('MAE', [x['mae'] for x in lig])], [BLEU_CLAIR, BLEU], ecart=45, legende=True,
       etiquettes={0: [court(x['rmse'], x['g']) for x in lig], 1: [court(x['mae'], x['g']) for x in lig]}, maxi=50, pas=10, nom='Huber, MAE and RMSE well by well', sz=9)
hb = [x for x in H if x['nom'].startswith('B overall')]
texte(s, .60, 4.02, 5.60, .42, para(r('B as a whole (W02, W03, W05): ', 9.5, SOMBRE, b=True), r(f"{psi(hb[1]['mae'], 'B')} with each well weighing the same, {psi(hb[0]['mae'], 'B')} with all days pooled. W02 has {HP['W02']['n']} scored days only.", 9.5, GRIS)), ancre='m')
bloc_titre(s, 6.35, 1.22, 3.05, .94, 'MAE: first on all three', f"W01 {psi(h['A'], 'A')}, B {psi(h['B'], 'B')}, W04 {psi(h['C'], 'C')}.", T_VERT, VERT, sz=10)
bloc_titre(s, 6.35, 2.26, 3.05, 1.18, 'RMSE: first on B only', 'Second on W01, fifth on W04; no gap is established. A few very bad days: RMSE is 1.6 to 1.9 times MAE.', T_ORANGE, ORANGE, sz=10)
bloc_titre(s, 6.35, 3.54, 3.05, .88, 'Adjusted R² = R²', 'to the third decimal: hundreds of days for about ten columns.', T_BLEU, BLEU, sz=10)

# ================================================================ 17. Les résidus : trois hypothèses, un graphique chacune
R_ = D['residus']['B']; TR = D['tests_rejetes']
s = diapo('Checking the residuals: three assumptions, three rejections', 4, ('So, no Gaussian intervals:', 'ours come from observed quantiles and from whole 200-day windows drawn at random.'),
          'The residuals of Huber on B, in the future regime. Three classical assumptions, one chart each, and all three are rejected. Left: the variance is not constant, the spread of the residuals changes with the level of the pressure. '
          'Middle: the errors are not independent. The bars are the correlation between the error of one day and the error some days later: 0.7 the next day, still 0.5 two weeks later. Today’s error announces tomorrow’s. '
          'Right: the errors are not Gaussian. On the QQ-plot the points should follow the line; both tails leave it, which means a few very large errors. '
          'Consequence: no Gaussian confidence interval. Ours come from observed quantiles and from drawing whole 200-day windows at random, which respects the correlation in time.')
texte(s, .60, 1.20, 8.80, .24, para(r('Residuals of Huber on B, future regime ', 11, BLEU, b=True), r('(strict walk-forward)', 10, GRIS)), ancre='m')
HYP = [('Constant variance', f"{TR['homoscedasticite'][0]} tests of {TR['homoscedasticite'][1]} reject it", 'The spread changes with the pressure level'),
       ('Independent errors', f"correlation with the next day: {R_['rho1']:.2f}", 'Today’s error announces tomorrow’s'),
       ('Gaussian errors', f"kurtosis {R_['kurtosis']:.1f}, against 3 for a Gaussian", 'Both tails leave the line: a few very large errors')]
for k, (t, d, lec) in enumerate(HYP):
    x = .60 + 2.985 * k; carte(s, x, 1.48, 2.83, .56, T_ROUGE, nom=f'Assumption {k + 1}'); texte(s, x + .08, 1.48, .34, .56, para(r('✗', 18, ROUGE, b=True)), 'c', 'm')
    texte(s, x + .44, 1.48, 2.33, .56, [para(r(t, 11.5, SOMBRE, b=True)), para(r(d, 9.5, GRIS))], ancre='m'); texte(s, x, 4.16, 2.83, .26, para(r(lec, 9.5, GRIS, i=True)), 'c', 'm')
nuage(s, .50, 2.08, 3.00, 2.10, [dict(nom='Residuals', points=D['nuage'], couleur=BLEU_CLAIR, taille=3), dict(nom='Mean by class of predicted WHP', points=D['moyenne_par_classe'], couleur=VERT, taille=0, trait=2)],
      legende=False, x_titre='Predicted WHP (psig)', y_titre='Residual (psi)', y_min=-150, y_max=150, y_pas=50, x_min=0, x_max=700, x_pas=100, nom='Residuals against the predicted pressure', sz=9)
barres(s, 3.50, 2.08, 2.98, 1.90, [str(r_) for r_, _ in D['acf']], [('Autocorrelation', [v for _, v in D['acf']])], [BLEU], horizontal=False, ecart=40, axe_valeurs='Correlation of the errors', maxi=1, pas=.25, nom='Autocorrelation of the residuals by lag', sz=9)
texte(s, 3.95, 3.95, 2.50, .20, para(r('Days apart', 9, GRIS)), 'c', 'm')
nuage(s, 6.47, 2.08, 2.98, 2.10, [dict(nom='Residuals', points=D['qq'], couleur=BLEU, taille=3), dict(nom='Gaussian', points=[[-4, -4], [4, 4]], couleur=ORANGE, taille=0, trait=1.5)],
      legende=False, x_titre='Gaussian quantiles', y_titre='Standardised residuals', x_min=-4, x_max=4, x_pas=2, y_min=-8, y_max=8, y_pas=2, nom='QQ plot of the residuals', sz=9)

# ================================================================ 18. Un scénario : le jour où la jauge tombe en panne
PA = D['panne']; i7, i28, i100 = (PA['B']['jours'].index(j) for j in (7, 28, 100)); det = [d for d in D['detection'] if d['temoin'] == 'Huber' and '5 psi' in d['panne']][0]
s = diapo('Scenario: the day the gauge fails', 5, ('Honest answer:', 'on B and W01 a simple physical rule does as well. The model earns its place on W04, and when no recent reading exists.'),
          'Every day of the walk-forward is in turn the day the WHP gauge fails; we then look at the error after 1 to 150 days for four possible displays. Keeping the last measured WHP gets bad quickly. '
          'Keeping the last pressure loss and applying it to today’s other gauges is a physical rule with no learning, and it is already very good. The model re-anchored on the last valid reading matches that rule on B and beats it on W04 after two weeks. '
          'The same residual is used as a witness to detect a drifting gauge.')
SER = [('figee', 'Last WHP kept', GRIS_CLAIR, 1.5), ('physique', 'Last pressure loss kept (physics, no learning)', ORANGE, 1.75), ('modele', 'Huber alone', BLEU_CLAIR, 1.5), ('recale', 'Huber re-anchored on the last valid reading', BLEU, 2.25)]
for k, (cle, nom, col, ep) in enumerate(SER):
    xl, yl = .60 + 2.05 * (k % 2), 1.20 + .22 * (k // 2); forme(s, MSO_SHAPE.RECTANGLE, xl, yl + .11, .24, .04, col); texte(s, xl + .28, yl, 3.90 if k % 2 else 1.72, .26, para(r(nom, 10, GRIS)), ancre='m')
for k, (g, nom) in enumerate([('B', 'B (W02, W03, W05)'), ('C', 'W04')]):
    x = .45 + 3.02 * k; texte(s, x + .15, 1.66, 2.80, .24, para(r(nom, 11, BLEU, b=True), r('  MAE, psi', 10, GRIS)), ancre='m')
    nuage(s, x, 1.86, 3.00, 2.28, [dict(nom=n_, points=list(zip(PA[g]['jours'], PA[g][c])), couleur=col, taille=0, trait=ep) for c, n_, col, ep in SER], legende=False, x_titre='Days since the gauge failed (log scale)',
          x_min=1, x_max=200, y_min=0, y_max=40, y_pas=10, log_x=True, nom=f'Gauge failure {g}')
texte(s, .60, 4.14, 5.85, .28, para(r('Each day of the strict walk-forward is in turn the day of the failure.', 10, GRIS, i=True)))
bloc_titre(s, 6.60, 1.22, 2.80, 1.10, 'Most of the gain is physics', f"On B after four weeks, keeping the last pressure loss instead of the last WHP: {psi(PA['B']['figee'][i28], 'B')} → {psi(PA['B']['physique'][i28], 'B')}.", T_BLEU, BLEU, sz=10)
bloc_titre(s, 6.60, 2.40, 2.80, 1.10, 'The model adds on W04', f"After 100 days: {psi(PA['C']['recale'][i100], 'C')}, vs {psi(PA['C']['physique'][i100], 'C')} for the physical rule and {psi(PA['C']['figee'][i100], 'C')} for the frozen value.", T_VERT, VERT, sz=10)
bloc_titre(s, 6.60, 3.58, 2.80, .86, 'A drifting gauge: seen in 6 days', f"5 psi/day drift, {psi(15, 'B')} threshold, {det['fausses_alertes_par_an']:.1f} false alarms a year (B).", T_GRIS, GRIS, sz=10)

# ================================================================ 19. L'idée de fond : pas faire mieux que la physique, répondre en temps réel
TP = D['temps']; t_jour = max(TP[g]['jour_ms'] for g in 'ABC'); t_fit = max(TP[g]['ajustement_ms'] for g in 'ABC'); duree = lambda ms: f'{ms:.0f}{NB}ms' if ms < 1000 else f'{ms / 1000:.1f}{NB}s'
s = diapo('The point: not to beat physics, but to answer in real time', 5, ('In one sentence:', 'physics to understand the well and to design the model; the model to answer in real time.'),
          'This is the idea behind the whole project, beyond the scenario of the failed gauge. We are not trying to be better than physics. A full physical simulation of a well, with finite elements, is the reference, '
          'but one run takes days of computation, so it cannot follow a well day by day. A trained model gives the pressure in a few milliseconds at every new reading, which is what piloting needs. '
          f"On our machine one prediction takes about {t_jour:.0f} milliseconds and refitting the model on the whole history about {t_fit:.0f}. Careful with the word physics: the one-line rule of the previous slide is also instant, "
          'but it needs a recent reading and it drifts; the slow physics is the full simulation. Two things we did not do, and we say so: we ran no physical simulation ourselves, so we compare no accuracy with one, '
          'and we did not test the model in a control loop. Our model also reads the other gauges: it is an instant estimator, not a what-if simulator.')
texte(s, .60, 1.20, 8.80, .42, para(r('The aim is not to be better than physics. ', 11, BLEU, b=True), r('A full physical simulation of a well (finite elements, not the one-line rule of the previous slide) is the reference, '
                                                                                                          'but each run costs days of computation. Once trained, the model answers at once.', 11, SOMBRE)), ancre='m')
XT, UT, YA = .95, (9.05 - .95) / 9, 2.64; xt = lambda sec: XT + (math.log10(sec) + 3) * UT                # une échelle de temps logarithmique, de la milliseconde à dix jours
trait(s, XT, YA, 9.05, YA, FLECHE, 1.5, nom='Time axis')
for sec, lib in [(1e-3, '1 ms'), (1, '1 s'), (60, '1 min'), (3600, '1 hour'), (86400, '1 day'), (864000, '10 days')]:
    trait(s, xt(sec), YA - .09, xt(sec), YA + .09, FLECHE, 1, nom=f'Tick {lib}'); texte(s, xt(sec) - .45, YA + .17, .90, .22, para(r(lib, 9.5, GRIS)), 'c', 'm')
xm1, xm2 = xt(min(TP[g]['jour_ms'] for g in 'ABC') / 1000), xt(t_fit / 1000)
carte(s, xm1 - .06, YA - .15, max(xm2 - xm1, .10) + .12, .30, BLEU, rayon=.5, nom='Trained model: time to answer')
carte(s, xt(86400), YA - .15, xt(864000) - xt(86400), .30, T_ORANGE, contour=ORANGE, rayon=.5, nom='Physical simulation: time per run')
texte(s, .60, 1.66, 4.40, .62, [para(r(f'≈ {duree(t_jour)}', 18, BLEU, b=True), r('  per day predicted', 11, SOMBRE)), para(r('Trained model (Huber)', 10, BLEU, b=True), r(f' · ≈ {duree(t_fit)} to refit on all the history', 10, GRIS))], ancre='m')
texte(s, 5.00, 1.66, 4.40, .62, [para(r('days', 18, ORANGE, b=True), r('  per run', 11, SOMBRE)), para(r('Full physical simulation (finite elements)', 10, ORANGE, b=True), r(' · order of magnitude, not run by us', 10, GRIS))], 'r', 'm')
texte(s, 3.30, YA - .40, 3.90, .22, para(r('millions of times slower  →', 10, GRIS, i=True)), 'c', 'm')
bloc_titre(s, .60, 3.12, 2.83, 1.32, 'Physics stays the reference', 'It explains the well, and it designed our model: the target (the column loss) and the inputs come from it. But a full simulation is too slow to follow a well day by day.', T_BLEU, BLEU, sz_t=11.5, sz=10)
bloc_titre(s, 3.585, 3.12, 2.83, 1.32, 'The model answers in real time', f"A pressure at every new reading: fast enough to help steer the well, or to stand in for a silent gauge. Future-regime error: {psi(h['B'], 'B')} on B, {psi(h['C'], 'C')} on W04, {psi(h['A'], 'A')} on W01.", T_VERT, VERT, sz_t=11.5, sz=10)
bloc_titre(s, 6.57, 3.12, 2.83, 1.32, 'What we did not do', f"No physical simulation was run, no control loop tested: the speed is measured ({TP['coeurs']} CPU cores), accuracy against a simulation is not. The model reads the other gauges: it estimates, it is not a what-if simulator.", T_ORANGE, ORANGE, sz_t=11.5, sz=10)

# ================================================================ 20. Pièges
s = diapo('Pitfalls, and how we de-risked them', 5, ('Garbage in = garbage out:', 'our biggest gains came from cleaning and physics, not from the algorithm.'),
          'The six pitfalls of the course, and what we did about each in this project. The two that mattered most were overfitting, handled by the strict walk-forward, and data leakage, handled by learning levels and tuning on the past only and opening the test once.')
PIEGES = [('Overfitting', ROUGE, 'a flexible model shines on days that look like its training days', 'two scores; the strict walk-forward is the one we announce'),
          ('Data leakage', ROUGE, 'the target or the future slips into training', 'target never an input; levels and tuning from the past only; test opened once'),
          ('Extrapolation & drift', ORANGE, 'a new regime lies outside the training range', 'walk-forward by 200-day windows; disturbed days flagged, not predicted'),
          ('Collinearity', BLEU, 'pressures move together, weights become unstable', 'three differences along the flow path; the redundant one dropped for linear models'),
          ('Outliers & bad data', BLEU, 'a few wrong readings drive a squared loss', 'physical filters, logged; a robust loss (Huber)'),
          ('Too little data to conclude', BLEU, 'a 1-psi gap looks like a result', '95 % intervals from whole windows drawn at random; “not established” said out loud')]
for k, (t, col, risque, fait) in enumerate(PIEGES):
    x, y = .60 + 2.985 * (k % 3), 1.20 + 1.66 * (k // 3); carte(s, x, y, 2.83, 1.58, T_BLEU2); pastille(s, x + .12, y + .10, .34, k + 1, col)
    texte(s, x + .55, y + .07, 2.20, .40, para(r(t, 12.5, SOMBRE, b=True)), ancre='m')
    texte(s, x + .12, y + .50, 2.62, 1.02, [para(r('Risk: ', 10.5, GRIS, b=True), r(risque, 10.5, GRIS), apres=3), para(r('What we did: ', 10.5, VERT, b=True), r(fait, 10.5, SOMBRE))])

# ================================================================ 21. Limites et suites
hb = [x for x in H if x['nom'].startswith('B overall')]; w3 = [x for x in H if x['nom'] == 'W03'][0]
s = diapo('Limits and next steps', 5, ('Kept simple on purpose:', 'no stacking, no blending. One readable model per grouping.'),
          'What we do not claim. On W01 the model is barely better than a constant, so without a recent reading W01 is not reliably predicted. The headline 10 psi on B gives each well the same weight; pooled over days it is 14. '
          'Disturbed days cannot be predicted and should raise an alarm instead. We have one dataset and one history; Huber was chosen after seeing these results, so it should be confirmed on new wells. '
          'And we ran no physical simulation: we measured how fast the model answers, not how its accuracy compares with a simulation.')
L1 = [('W01 is not really predicted: ', f"{psi(h['A'], 'A')} with Huber, {psi(c0['A'], 'A')} with no model."),
      ('The headline on B depends on the weighting: ', f"{psi(hb[1]['mae'], 'B')} with each well weighing the same, {psi(hb[0]['mae'], 'B')} with all days pooled."),
      ('W03 is the hard well; W02 is too short: ', f"RMSE {psi(w3['rmse'], 'B')} on W03; 75 scored days on W02."),
      ('Disturbed days are not predictable: ', f"{psi(50.4, 'B')} on B when the pump discharge is off its norm. Flag them."),
      ('One dataset, one history (1986 – 1996): ', 'and Huber was chosen after seeing these results.'),
      ('No physical simulation was run: ', 'the model’s speed is measured, its accuracy against a simulation is not.')]
carte(s, .60, 1.22, 5.05, 3.20, T_ORANGE, rayon=.04); texte(s, .74, 1.30, 4.77, .34, para(r('What we do not claim', 13, ORANGE, b=True)), ancre='m')
texte(s, .74, 1.68, 4.77, 2.72, [para(r(a, 10.5, SOMBRE, b=True), r(b, 10.5, SOMBRE), apres=6) for a, b in L1])
L2 = ['Raise an alarm on disturbed days instead of predicting them', 'Re-anchor on the last valid reading; retrain when each 200-day window closes', 'Revisit the inputs: Pi, Freq or Rate on W01; drive current on B', 'Test on wells the model has never seen']
carte(s, 5.80, 1.22, 3.60, 3.20, T_VERT, rayon=.04); texte(s, 5.94, 1.30, 3.32, .34, para(r('Next steps', 13, VERT, b=True)), ancre='m')
for k, t in enumerate(L2):
    pastille(s, 5.96, 1.84 + .64 * k, .30, k + 1, VERT, 10.5); texte(s, 6.36, 1.74 + .64 * k, 2.94, .50, para(r(t, 11, SOMBRE)), ancre='m')

# ================================================================ 22. Points clés
s = prs.slides.add_slide(L_CLES); sans_corps(s); numero(s)
CLES = [('Data first: ', f'{tot:,} raw days, {gard:,} kept; every removal has a physical rule'), ('Physics before algorithms: ', 'predict a pressure loss, not the pressure'),
        ('Judge on the future regime: ', 'strict walk-forward, never a random split'), ('Simple wins when the well changes: ', f"Huber, {psi(h['B'], 'B')} on B, {psi(h['C'], 'C')} on W04, {psi(h['A'], 'A')} on W01"),
        ('Not better than physics, faster: ', 'an answer in milliseconds, where a full simulation takes days'),
        ('Say what is not established: ', 'W01, W02, and where a physical rule does as well as the model')]
for k, (a, b) in enumerate(CLES):
    y = 1.28 + .52 * k; pastille(s, .60, y + .07, .34, k + 1, sz=12); texte(s, 1.08, y, 4.27, .48, para(r(a, 11, SOMBRE, b=True), r(b, 11, SOMBRE)), ancre='m')
texte(s, .60, 4.46, 4.60, .38, para(r('Thank you – questions?', 14, BLEU, b=True)), ancre='m')
image(s, os.path.join(ICI, 'film_cinq.jpg'), 5.55, 1.32, w=3.85, nom='Five wells', alt='The five wells and the gathering facility as rendered in the project’s 3D film, at dusk')
texte(s, 5.55, 2.95, 3.85, .26, para(r('Our five wells in the project’s 3D film (invented scenery)', 10, GRIS, i=True)))
carte(s, 5.55, 3.28, 3.85, 1.56, T_BLEU); texte(s, 5.67, 3.32, 3.61, .30, para(r('To go further', 12, BLEU, b=True)), ancre='m')
texte(s, 5.67, 3.62, 3.61, 1.20, [para(r('Dashboard, every figure: ', 10.5, SOMBRE, b=True), r('claude.ai/artifact/1tWVqQBNnq6HDAXTzgLQpU', 10.5, BLEU, lien='https://claude.ai/artifact/1tWVqQBNnq6HDAXTzgLQpU'), apres=3),
      para(r('3D film of the project: ', 10.5, SOMBRE, b=True), r('claude.ai/artifact/XMtHkWWLBDCmJDCwNtSRxw', 10.5, BLEU, lien='https://claude.ai/artifact/XMtHkWWLBDCmJDCwNtSRxw'), apres=3),
      para(r('Code and data: ', 10.5, SOMBRE, b=True), r('github.com/armineba/ESM-Machine-learning', 10.5, BLEU, lien='https://github.com/armineba/ESM-Machine-learning'), r(', branch DATA', 10.5, SOMBRE))])
notes(s, 'Six points to remember. Data first, physics before algorithms, judge on the future regime, simple wins when the well changes. The point is not to beat physics but to answer in real time, where a full simulation takes days. '
         'And say what is not established. The dashboard has every figure behind these slides.')

prs.save(SORTIE); print('écrit :', SORTIE, len(prs.slides), 'diapositives')
