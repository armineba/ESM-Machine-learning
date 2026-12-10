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
        ('Physics, well grouping and inputs', 'Pair plot and correlations, the column loss, three models for five wells'), ('A fair test', 'Known regime vs future regime; no random split'),
        ('Models, tuning and results', '15 models on one map, overfitting checked, MAE, RMSE, R², residuals'), ('Use, limits and key points', 'An answer in real time, and what we do not claim')]
for k, (t, d) in enumerate(PLAN):
    x, y = (.60, 5.05)[k % 2], 1.70 + 1.08 * (k // 2)
    carte(s, x, y, 4.25, .95, T_BLEU); pastille(s, x + .18, y + .285, .38, k + 1, sz=13)
    texte(s, x + .70, y + .125, 3.45, .70, [para(r(t, 13, SOMBRE, b=True)), para(r(d, 10.5, GRIS))], ancre='m')
notes(s, 'Six steps, and the same six appear at the top of every slide so you always know where we are. Steps 1 to 3 are about data and physics, step 4 about how we judge, step 5 about models, step 6 about use and limits.')

# ================================================================ 3. Le problème : un puits ESP, ses capteurs de pression, celui qu'on prédit
s = diapo('The problem: an ESP well and one pressure to predict', 0, ('Goal:', 'a pressure in psi we can stand behind, not a leaderboard score. First, look at the data.'),
          'An ESP well is a well with an electric submersible pump at the bottom: it is on the lower image, the wellhead on the upper one. Four pressure gauges sit along the path of the fluid: pump intake, pump discharge, wellhead and flowline. '
          'At the surface, the wellhead pressure is read on the tree, before the choke, the yellow valve on its side; the flowline pressure is read on the line, after the choke. What the choke takes is the difference between the two. '
          'The pump frequency, the choke opening, the liquid rate and the water cut are also read every day. We predict the wellhead pressure, WHP. Why a model: a full physical simulation of a well takes days of computation, where a trained model answers at once, fast enough to help steer the well. '
          'It also gives a value the day the gauge fails, and a witness to compare a drifting gauge with. '
          'The two images are stills from the 3D film we made of the wells: the scenery is invented and nothing is to scale.')
LI = 2.70; Y1 = 1.22; E1 = LI / 1233; H1 = 804 * E1; E2 = LI / 940; H2 = 435 * E2; Y2 = Y1 + H1 + .18   # deux images de la cinématique : la tête de puits avec sa duse et sa ligne, puis la pompe au fond
image(s, os.path.join(ICI, 'film_tete.jpg'), .60, Y1, LI, H1, 'Wellhead, choke and flowline (3D film)', 'Still from the project’s 3D film: the wellhead valve tree with its pressure gauge on top, the yellow choke on its side, and the flowline leaving along the ground with its own gauge')
image(s, os.path.join(ICI, 'film_pompe.jpg'), .60, Y2, LI, H2, 'Downhole pump (3D film)', 'Still from the project’s 3D film: the electric submersible pump at the bottom of the well, its discharge at the top and its intake below')
texte(s, .60, Y1 + H1 - .01, LI, .20, para(r('tubing · not to scale', 9, GRIS, i=True)), 'c', 'm')
# un repère sur l'image, un trait, une étiquette : les quatre capteurs, et la duse qui sépare les deux mesures de surface
REPERES = [('WHP', 'wellhead pressure', 'the target · before the choke', 1, (275, 100), 1.26, ORANGE), ('Choke', '', 'it takes WHP − FLP', 1, (416, 321), 1.88, GRIS),
           ('FLP', 'flowline pressure', 'after the choke', 1, (782, 739), 2.50, BLEU), ('Pd', 'pump discharge', 'pressure leaving the pump', 2, (487, 52), 3.08, BLEU), ('Pi', 'pump intake', 'pressure reaching the pump', 2, (470, 333), 3.66, BLEU)]
for sigle, nom_, role, img, (px, py), yc, col in REPERES:
    cible = sigle == 'WHP'; duse = sigle == 'Choke'; e = E1 if img == 1 else E2; x0, y0 = .60 + px * e, (Y1 if img == 1 else Y2) + py * e
    trait(s, x0, y0, 3.55, yc + .24, col, 1.5, nom=f'Leader {sigle}'); point(s, x0, y0, .15, col, nom=f'Marker {sigle}')
    carte(s, 3.55, yc, 2.05, .48, ORANGE if cible else T_GRIS if duse else T_BLEU, nom=f'Label {sigle}')
    texte(s, 3.62, yc, 1.92, .48, [para(r(sigle + '  ', 11 if duse else 12.5, 'FFFFFF' if cible else GRIS if duse else BLEU, b=True), r(nom_, 10.5, 'FFFFFF' if cible else SOMBRE, b=cible)), para(r(role, 9.5, 'FFFFFF' if cible else GRIS))], ancre='m')
texte(s, 3.55, 4.17, 2.05, .26, para(r('Stills from our 3D film (invented scenery)', 8.5, GRIS, i=True)), ancre='m')
bloc_titre(s, 5.85, 1.22, 3.55, .88, 'The question', 'Can a model stand in for the WHP gauge, and when should we not trust it?', T_ORANGE, ORANGE, sz_t=12.5, sz=11)
bloc_titre(s, 5.85, 2.22, 3.55, .88, 'Why a model?', 'A physical simulation takes days of computation; a trained model answers at once.', T_VERT, VERT, sz_t=12.5, sz=11)
for (g, p_), x, w in zip([('9,469', 'daily records'), ('5 wells', 'W01 to W05'), ('1986 – 1996', '29 columns per day')], (5.85, 6.85, 7.90), (1.00, 1.05, 1.50)):
    texte(s, x, 3.36, w, .46, para(r(g, 20, BLEU, b=True)), 'c', 'm'); texte(s, x, 3.82, w, .30, para(r(p_, 10.5, GRIS)), 'c')

# ================================================================ 4. Explorer : cinq puits qui ne se ressemblent pas
s = diapo('Explore first: the five wells do not look alike', 0, ('So what?', 'One model for all wells, or a random split, would both be wrong here. Clean first, then think per well.'),
          'Monthly median of the raw WHP for each well. Each well sits at its own level, from about 160 to about 390 psi, and the level moves over the years. '
          'W02 only has nine months of history. W03 changes installation in August 1993, W04 restarts at another level in July 1989, and W01 loses its pump discharge gauge in October 1991.')
COUL = dict(W01=ORANGE, W02=SOMBRE, W03=BLEU_CLAIR, W04=VERT, W05=BLEU)
texte(s, .60, 1.20, 5.40, .26, para(r('Monthly median of the raw wellhead pressure, psig', 11, BLEU, b=True)), ancre='m')
texte(s, .60, 1.44, 5.40, .22, para(*[x_ for w in sorted(D['serie_whp']) for x_ in (r('● ', 10, COUL[w]), r(w + '     ', 10, GRIS))]), ancre='m')
nuage(s, .45, 1.66, 5.60, 2.76, [dict(nom=w, points=D['serie_whp'][w], couleur=COUL[w], taille=4) for w in sorted(D['serie_whp'])], legende=False, x_min=1986, x_max=1997, x_pas=1, x_fmt='0', y_min=0, y_max=700, y_pas=100, nom='WHP by well')
B_ = D['brut']['puits']
FAITS = [('Each well has its own level', f"Median WHP from {B_['W03']['whp_mediane']:.0f} psi (W03) to {B_['W04']['whp_mediane']:.0f} psi (W04)", T_BLEU, BLEU),
         ('Regimes change over time', 'W03 changes installation in August 1993', T_ORANGE, ORANGE),
         ('Unequal histories', f"W02: {B_['W02']['lignes']} days; W03 and W04: {B_['W03']['lignes']:,} each", T_GRIS, GRIS)]
for k, (t, d, f, c) in enumerate(FAITS):
    bloc_titre(s, 6.25, 1.30 + 1.06 * k, 3.15, .88, t, d, f, c, sz_t=12.5, sz=11)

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
          'Eleven rules with fixed thresholds, and each removed day is logged with its rule. They find those days from the pump current and the pump discharge pressure, without looking at the target: only 7 days go because of WHP itself. '
          'An impossible sensor value, a 400 hertz pump frequency for instance, is blanked but the day is kept, and no gap is filled. '
          'Check: when the model predicts the raw days anyway, the error barely moves, so the cleaning does not flatter the result.')
texte(s, .60, 1.20, 5.45, .26, para(r(f"Four months of {EX['puits']} in 1991: ", 11, BLEU, b=True), r('wellhead pressure, psig', 10, GRIS)), ancre='m')
texte(s, .60, 1.44, 5.45, .22, para(r('● ', 10, BLEU), r('kept   ', 9.5, GRIS), r('● ', 10, SOMBRE), r('pump stopped, or the day before / after   ', 9.5, GRIS), r('● ', 10, ORANGE), r('running partially   ', 9.5, GRIS), r('● ', 10, ROUGE), r('Pd off its norm', 9.5, GRIS)), ancre='m')
lignes(s, .45, 1.66, 5.60, 2.74, [datetime.date.fromisoformat(d) for d in EX['dates']], [dict(nom='Kept', valeurs=EX['gardee'], couleur=BLEU, trait=1.5, taille=3), dict(nom='Pump stopped, or the day before or after', valeurs=EX['arret'], couleur=SOMBRE, trait=0, taille=7),
       dict(nom='Running partially', valeurs=EX['partielle'], couleur=ORANGE, trait=0, taille=7), dict(nom='Pump discharge off its norm', valeurs=EX['pd'], couleur=ROUGE, trait=0, taille=7)],
       legende=False, y_min=100, y_max=400, y_pas=100, dates='mmm', nom=f"WHP of {EX['puits']} over four months: days kept and days removed", sz=9)
bloc_titre(s, 6.25, 1.30, 3.15, .88, 'A physical reason, written down', 'Eleven rules, fixed thresholds, every removal logged.', T_VERT, VERT, sz_t=12.5, sz=11)
bloc_titre(s, 6.25, 2.36, 3.15, .88, 'Rules do not look at the target', 'They read the pump current and Pd, not WHP.', T_BLEU, BLEU, sz_t=12.5, sz=11)
bloc_titre(s, 6.25, 3.42, 3.15, .88, 'Blank, do not invent', 'An impossible value is blanked, the day kept.', T_ORANGE, ORANGE, sz_t=12.5, sz=11)

# ================================================================ 7. Le pair plot, avant et après nettoyage, au clic : le brut, ce que le nettoyage écarte (en rouge), le net, puis ce qu'on y lit (une droite par puits, un plancher)
EXP = D['exploration']; pe = EXP['pente']; trois = [pe[w] for w in ('W02', 'W03', 'W05')]; tous = EXP['tous']; JG = EXP['jauge']; GEO = json.load(open(os.path.join(ICI, 'exploration.json')))
sc = lambda v: f'{v:+.2f}'.replace('-', '−'); rho_net = EXP['corr']['Pd_psia']['W01']; retires = EXP['jours_bruts'] - EXP['jours']
an_jauge = {1: 'one', 2: 'two', 3: 'three'}[round((datetime.date.fromisoformat(JG['fin']) - datetime.date.fromisoformat(JG['debut'])).days / 365.25)]
s = diapo('The pair plot, before and after cleaning', 2, ('Clean first, then read per well:', 'raw, a dead gauge rules the picture; clean, each well follows its own line.'),
          'This slide is animated: four clicks. The first thing we do on any dataset is a pair plot: the four pressures crossed two by two, one colour per well, one dot per day. At the size of a slide its panels are too small to read, '
          'so here are the two that carry the message, enlarged: on the left WHP against Pd, on the right WHP against the flowline pressure. '
          f"We start from the raw file, {EXP['jours_bruts']:,} days: clouds, and a lot of dots around them. "
          'Click one: in red, what the cleaning removes or blanks. '
          f"Look at the red wall on the left: from October 1991 to the end of its history, {an_jauge} years, the discharge gauge of W01 reads the intake pressure, as if the pump added nothing. "
          f"Left in, it makes WHP and Pd look opposed on W01: a rank correlation of {sc(EXP['rho_w01_brut'])}. Once those {JG['jours']} readings are blanked, it is {sc(rho_net)}, over the {EXP['jours_pd']['W01']} days where the gauge works. "
          f"The red dust around the clouds is the disturbed days: stops, partial runs, and the other installation of W03; {retires} days removed in all. "
          f"Click two: the same two panels after cleaning, {EXP['jours']:,} days, same axes. The red is gone and the patterns can be read. "
          f"Click three, on the left: three wells, W02, W03 and W05, each follow a line; the thin dark lines are their own fits, one per well: slope {min(trois):.2f} to {max(trois):.2f}. "
          'In plain words: a hundred psi more at the pump discharge gives eighty to a hundred more at the wellhead. The three lines are parallel but shifted: WHP is Pd minus a gap, and each well has its own gap. The next slides are about that gap. '
          f"W04, in green, bends, and W01, in orange, barely moves over the {EXP['jours_pd']['W01']} days where its gauge works: both will need their own model. "
          f"This is also why we never read the wells pooled: a single line fitted through all five would be almost flat, slope {tous['pente']:.2f}, and would say that Pd tells nothing. "
          'Click four, on the right: no day falls under the dashed line, WHP is never below FLP, and W01, in orange, sits on that floor: its story is the choke, not the pump. '
          f"One more reading from the full pair plot: each well has its own level. The name of the well alone explains {EXP['part_du_puits']['Pi_psia']} percent of the variance of Pi and {EXP['part_du_puits']['Pd_psia']} percent of Pd.")
PW, PH = GEO['taille']; PY = 1.48; PXS = dict(pd=.60, flp=9.40 - PW); CY = PY + PH + .08; CH = 4.42 - CY; cg = GEO['cadre']
ALT = dict(pd=('WHP against Pd', 'the days of W01 make a vertical wall near 2,100 psia', 'W02, W03 and W05 each lie along their own rising line, W04 bends and W01 stays in a small cloud'),
           flp=('WHP against FLP', 'many days lie off the clouds and a few fall under the line WHP = FLP', 'no day falls under the line WHP = FLP, and the days of W01 lie along it'))
def calque(cle, mode, nom_, alt_): return image(s, os.path.join(ICI, f'exploration_{cle}_{mode}.png'), PXS[cle], PY, PW, PH, nom_, alt_)
# --- au départ : le brut, tel quel
texte(s, .60, 1.20, 2.20, .26, para(r('Raw: ', 11, ROUGE, b=True), r(f"{EXP['jours_bruts']:,} days", 11, SOMBRE, b=True)), ancre='m', nom='Header: raw')
texte(s, 9.40 - 3.00, 1.20, 3.00, .26, para(*[x_ for k_, w in enumerate(PUITS) for x_ in (r('● ', 10, COUL[w]), r(w + ('   ' if k_ < 4 else ''), 9.5, GRIS))]), 'r', 'm', nom='Wells')
for cle in PXS: calque(cle, 'brut', f'{ALT[cle][0]}, raw data', f'{ALT[cle][0]} on the raw data, one colour per well: {ALT[cle][1]}')
for cle, t_ in (('pd', 'One dot = one day, one colour per well.'), ('flp', 'Two of the six panels of the pair plot of the four pressures.')):
    texte(s, PXS[cle] + .10, CY + .04, PW - .20, .30, para(r(t_, 10, GRIS, i=True)), 'c', 'm', nom='Caption')
# --- clic 1 : en rouge, ce que le nettoyage retire ou efface ; le « mur rouge » encadré ; deux cartes
rouges = [calque(cle, 'rouge', f'{ALT[cle][0]}, removed or blanked', 'In red, the days removed and the readings blanked by the cleaning') for cle in PXS]
bx, by = GEO['bornes']['Pd_psia'], GEO['bornes']['WHP_psig']; mx, my = GEO['mur']['pd'], GEO['mur']['whp']
en_x = lambda v: PXS['pd'] + (cg['gauche'] + (v - bx[0]) / (bx[1] - bx[0]) * cg['largeur']) * PW; en_y = lambda v: PY + (1 - cg['bas'] - (v - by[0]) / (by[1] - by[0]) * cg['hauteur']) * PH
mur = carte(s, en_x(mx[0]) - .06, en_y(my[1]) - .05, en_x(mx[1]) - en_x(mx[0]) + .12, en_y(my[0]) - en_y(my[1]) + .10, None, ROUGE, rayon=.3, nom='The red wall'); mur.line.width = Pt(1.25)
leg_rouge = texte(s, 2.30, 1.20, 3.40, .26, para(r('● ', 10, ROUGE), r('removed or blanked by the cleaning', 9.5, GRIS)), ancre='m', nom='Legend: removed or blanked')
c_mur = groupe(s, 'Raw: the red wall'); bloc_titre(c_mur, PXS['pd'], CY, PW, CH, 'The red wall: a dead gauge',
                                                 [f"W01’s Pd gauge reads Pi for {an_jauge} years.", f"Its WHP–Pd correlation: {sc(EXP['rho_w01_brut'])} with those readings, {sc(rho_net)} without."], T_ROUGE, ROUGE, sz_t=12, sz=10.5)
c_pous = groupe(s, 'Raw: the red dust'); bloc_titre(c_pous, PXS['flp'], CY, PW, CH, 'Red dust: disturbed days',
                                                  f"Stops, partial runs, W03’s other installation: {retires} days removed.", T_ROUGE, ROUGE, sz_t=12, sz=10.5)
# --- clic 2 : le net recouvre le brut et le rouge ; le titre change, la légende du rouge et les deux cartes s'effacent
t_net = groupe(s, 'Header: after cleaning'); forme(t_net, MSO_SHAPE.RECTANGLE, .55, 1.18, 5.55, .30, 'FFFFFF')
texte(t_net, .60, 1.20, 3.40, .26, para(r('After cleaning: ', 11, BLEU, b=True), r(f"{EXP['jours']:,} days", 11, SOMBRE, b=True)), ancre='m')
nets = [calque(cle, 'net', f'{ALT[cle][0]}, after cleaning', f'{ALT[cle][0]} after cleaning, same axes: {ALT[cle][2]}') for cle in PXS]
caches = [forme(s, MSO_SHAPE.RECTANGLE, PXS[cle] - .03, CY - .03, PW + .06, CH + .06, 'FFFFFF', nom='Cover') for cle in PXS]
# --- clics 3 et 4 : ce qu'on lit une fois le rouge parti
m_pd = calque('pd', 'motif', 'Fitted line of W02, W03 and W05', 'One thin dark line per well for W02, W03 and W05: the three lines are parallel but shifted')
c_pd = groupe(s, 'Reading: own line'); bloc_titre(c_pd, PXS['pd'], CY, PW, CH, 'Each well follows its own line',
                                                [f"W02, W03, W05: slope {min(trois):.2f} to {max(trois):.2f}.", 'Parallel but shifted: WHP = Pd − a gap, one gap per well.'], T_BLEU, BLEU, sz_t=12, sz=10.5)
m_flp = calque('flp', 'motif', 'The line WHP = FLP', 'A dashed line WHP = FLP: every day lies on it or above it')
c_flp = groupe(s, 'Reading: the floor'); bloc_titre(c_flp, PXS['flp'], CY, PW, CH, 'A floor: WHP never under FLP', 'W01 sits on it: its story is the choke, not the pump.', T_BLEU, BLEU, sz_t=12, sz=10.5)
animer(s, [rouges + [mur, leg_rouge, c_mur, c_pous], [t_net] + nets + caches, [m_pd, c_pd], [m_flp, c_flp]])

# ================================================================ 8. Les corrélations avec la cible, puits par puits : un tableau coloré et trois lectures
CO = EXP['corr']; RS = EXP['ressemblance']; LIGNES_C = [('Pd_psia', 'Pump discharge (Pd)'), ('Pi_psia', 'Pump intake (Pi)'), ('FLP_psig', 'Flowline pressure (FLP)'), ('Freq', 'Pump frequency'), ('Rate', 'Liquid rate'), ('Choke', 'Choke opening'), ('BSW', 'Water cut')]
autres = [RS['W01'][w] for w in PUITS[1:]]; entre4 = [RS[u][v] for a_, u in enumerate(PUITS[1:]) for v in PUITS[1:][a_ + 1:]]
pd_ = [CO['Pd_psia'][w] for w in PUITS]; eau4 = [CO['BSW'][w] for w in PUITS[1:]]
s = diapo('Correlations with the target, well by well', 2, ('A lead, not a proof:', 'Pd is the common lever and W01 a case apart. Both are tested on errors, next.'),
          'Second reflex: the correlations with the target. This is Spearman’s rank correlation, computed inside each well on the kept days, because a pooled figure would mostly measure the difference of level between wells. '
          'Blue means the variable rises with WHP, orange that it falls when WHP rises; the darker, the stronger. '
          f"First row: Pd goes with WHP in every well, from {min(pd_):.2f} on W04 to {max(pd_):.2f} on W02. Below, it depends on the well: the water cut is at plus {CO['BSW']['W01']:.2f} on W01 and between minus {min(abs(v) for v in eau4):.2f} and minus {max(abs(v) for v in eau4):.2f} on the four others, and the choke opening changes sign too. "
          f"And W01 does not look like the others: its WHP follows the flowline pressure, at {CO['FLP_psig']['W01']:.2f}, and ignores the pump frequency and the liquid rate. "
          f"If we compare the whole correlation tables of two wells, W01 resembles the others at {sc(min(autres))} to {sc(max(autres))}, when the four others resemble each other at {sc(min(entre4))} to {sc(max(entre4))}. "
          'A correlation is a lead, not a proof, and it says nothing about what still holds in the future regime. We keep two hypotheses, Pd as the lever and W01 apart, and we test them on errors in the next slides.')
texte(s, .60, 1.20, 5.40, .26, para(r('Spearman correlation with WHP, inside each well', 11, BLEU, b=True)), ancre='m')
texte(s, .60, 1.44, 5.40, .22, para(r('■ ', 10, BLEU), r('rises with WHP     ', 9.5, GRIS), r('■ ', 10, ORANGE), r('falls when WHP rises     ', 9.5, GRIS), r('darker = stronger', 9.5, GRIS, i=True)), ancre='m')
chaleur(s, .60, 1.72, [n_ for _, n_ in LIGNES_C], PUITS, [[CO[v][w] for w in PUITS] for v, _ in LIGNES_C], w_nom=2.05, w_cel=.67, h_entete=.30, h_ligne=.34, sz=10.5, nom='Spearman correlation with WHP, per well')
LECTURES = [('Pd goes with WHP in every well', f"From {sc(min(pd_))} (W04) to {sc(max(pd_))} (W02).", T_BLEU, BLEU),
            ('The rest depends on the well', f"Water cut: {sc(CO['BSW']['W01'])} on W01, {sc(max(eau4))} to {sc(min(eau4))} elsewhere.", T_ORANGE, ORANGE),
            ('W01 stands apart', f"WHP follows the flowline ({sc(CO['FLP_psig']['W01'])}), not the pump: frequency {sc(CO['Freq']['W01'])}, rate {sc(CO['Rate']['W01'])}.", T_GRIS, GRIS)]
for k, (t, d, f, c) in enumerate(LECTURES):
    bloc_titre(s, 6.25, 1.30 + 1.06 * k, 3.15, .88, t, d, f, c, sz_t=12.5, sz=11)

# ================================================================ 9. La grandeur physique : la perte de charge de la colonne
PH = D['physique']; PUITS = ['W01', 'W02', 'W03', 'W04', 'W05']
s = diapo('One physical quantity to compare the wells: the column loss', 2, ('Why it matters:', 'Pd is measured, so knowing the column loss is knowing WHP:  WHP = Pd − column loss.'),
          'The pair plot showed WHP following Pd inside each well; the physics says why, with one quantity. Follow the fluid on each small chart: the pump lifts the pressure from Pi to Pd, the tubing column takes most of it back between the pump and the wellhead, and the choke takes the rest down to the flowline. '
          'The bold segment is the column loss, Pd minus WHP: the weight of the fluid above the pump, plus friction. It is between about 1,300 and 2,400 psi depending on the well, far larger than WHP itself. '
          'Since Pd is measured, a model that knows the column loss gives WHP by a subtraction. On W01 the medians only cover the 41 percent of days where the Pd gauge works. '
          'For questions: Pi and Pd are in psia, WHP and FLP in psig, and a constant offset of 35 to 135 psi is added to each well’s pressures; both cancel in a difference.')
texte(s, .60, 1.20, 8.80, .30, para(r('Follow the fluid: ', 11.5, BLEU, b=True), r('the pump lifts the pressure, the column takes most of it back, the choke takes the rest.', 11.5, SOMBRE)), ancre='m')
LW = 1.70; GP = (8.80 - 5 * LW) / 4
for k, w in enumerate(PUITS):                                                                      # cinq petits profils de pression, comme dans l'analyse d'arbitrage : le tronçon Pd → WHP en gras
    x = .60 + k * (LW + GP); p = PH[w]['profil']
    carte(s, x, 1.60, LW, 2.50, 'FFFFFF', contour=GRILLE, rayon=.05, nom=f'Frame {w}'); texte(s, x, 1.64, LW, .26, para(r(w, 12, SOMBRE, b=True)), 'c', 'm')
    lignes(s, x + .03, 1.88, LW - .06, 1.54, ['Pi', 'Pd', 'WHP', 'FLP'], [dict(nom='Median pressure', valeurs=p, couleur=GRIS_CLAIR, trait=1.5, taille=5), dict(nom='Column loss', valeurs=[None, p[1], p[2], None], couleur=COUL[w], trait=3.5, taille=7)],
           legende=False, y_min=-800, y_max=3300, axe_y=False, grille=False, etiquettes={0: [f'{v:,}' for v in p]}, dessous=(2, 3), noms_en_bas=True, nom=f'Pressure profile {w}', sz=9)
    texte(s, x, 3.42, LW, .36, para(r(f"{PH[w]['colonne']:,}", 18, SOMBRE, b=True), r(f'{NB}psi', 10.5, GRIS)), 'c', 'm'); texte(s, x, 3.76, LW, .26, para(r('column loss', 10, GRIS)), 'c', 'm')
texte(s, .60, 4.16, 8.80, .26, para(r(f"Median pressures. On W01, over the {PH['W01']['pd_valide']}{NB}% of days where its Pd gauge works.", 9.5, GRIS, i=True)), ancre='m')

# ================================================================ 10. La colonne bouge peu là où la WHP bouge beaucoup : une série, puis les écarts-types
CW = D['colonne_whp']; rap = [PH[w]['et_whp'] / PH[w]['et_colonne'] for w in ('W02', 'W03', 'W05')]
s = diapo('The column loss moves little where WHP moves a lot', 2, ('So we predict the column loss:', f"on a probe model the future-regime error goes from {psi(47.9, 'CINQ')} to {psi(25.1, 'CINQ')}."),
          'How do we know the column loss is the right thing to predict? Look at how each quantity moves around its own median. On W05 the wellhead pressure swings by hundreds of psi while the column loss stays almost flat. '
          'The standard deviation says the same well by well: on W02, W03 and W05 the column loss is two and a half to four times steadier than WHP. Two exceptions, and they matter for the next slide. '
          'On W04 the column loss itself drifts, while its water cut goes from 0 to 52 percent. On W01 it is the reverse, and its Pd gauge works on 41 percent of the days only. '
          'On a probe model, predicting the column loss and then taking WHP as Pd minus the prediction nearly halves the future-regime error.')
texte(s, .60, 1.20, 5.45, .26, para(r('W05: deviation from its own median, psi', 11, BLEU, b=True)), ancre='m')
texte(s, .60, 1.44, 5.45, .22, para(r('▬ ', 10, GRIS_CLAIR), r('wellhead pressure (WHP)     ', 10, GRIS), r('▬ ', 10, BLEU), r('column loss (Pd − WHP)', 10, GRIS)), ancre='m')
ser = [dict(nom=f'WHP {i + 1}', points=m, couleur=GRIS_CLAIR, taille=0, trait=1.5) for i, m in enumerate(CW['W05']['whp'])] + [dict(nom=f'Column loss {i + 1}', points=m, couleur=BLEU, taille=0, trait=2.25) for i, m in enumerate(CW['W05']['col'])]
nuage(s, .45, 1.66, 5.60, 2.76, ser, legende=False, x_min=1987, x_max=1996, x_pas=1, x_fmt='0', y_min=-200, y_max=400, y_pas=100, nom='WHP and column loss over time, W05', sz=9)
texte(s, 6.25, 1.20, 3.15, .26, para(r('Standard deviation per well, psi', 11, BLEU, b=True)), ancre='m')
barres(s, 6.10, 1.44, 3.35, 1.90, PUITS, [('WHP', [PH[w]['et_whp'] for w in PUITS]), ('Column loss', [PH[w]['et_colonne'] for w in PUITS])], [GRIS_CLAIR, BLEU], horizontal=False, ecart=60, legende=True,
       etiquettes={0: [f"{PH[w]['et_whp']:.0f}" for w in PUITS], 1: [f"{PH[w]['et_colonne']:.0f}" for w in PUITS]}, maxi=250, pas=50, nom='Standard deviation of WHP and of the column loss', sz=9)
carte_texte(s, 6.25, 3.42, 3.15, 1.00, [para(r('W02, W03, W05  ', 10.5, BLEU, b=True), r(f'{min(rap):.1f} to {max(rap):.1f} times steadier', 10.5, SOMBRE), apres=4),
                                        para(r('W04  ', 10.5, VERT, b=True), r(f"both move: {PH['W04']['et_whp']:.0f} vs {PH['W04']['et_colonne']:.0f}{NB}psi", 10.5, SOMBRE), apres=4),
                                        para(r('W01  ', 10.5, ORANGE, b=True), r(f"the reverse: {PH['W01']['et_whp']:.0f} vs {PH['W01']['et_colonne']:.0f}{NB}psi", 10.5, SOMBRE))], T_BLEU2, ancre='m')

# ================================================================ 11. Trois comportements, trois modèles
n = D['n']; tt = lambda g: n[g]['train'] + n[g]['val'] + n[g]['test']; pct = lambda v: f'{v}{NB}%'.replace('-', '−')
s = diapo('Three behaviours, three models', 2, ('Next question:', 'does each well really gain from its group? Look at the RMSE well by well.'),
          'Each well’s behaviour in one chart. Two one-line rules: WHP equals Pd minus a constant, the well follows its pump; WHP equals the flowline pressure plus a constant, the well follows its flowline. '
          'Each bar is the share of the error of a constant forecast that the rule removes: 100 percent means the rule explains everything a constant misses, below zero means worse than a constant. W02, W03 and W05 follow the pump: more than 60 percent removed. '
          'W01 follows the flowline; there the pump rule does worse than a constant, and its Pd gauge has been dead since October 1991, so the column loss cannot be its target. W04 follows neither: its column loss drifts. Hence three models. '
          f'A is W01 alone, {tt("A"):,} days, and predicts the choke loss, WHP minus FLP. B groups W02, W03 and W05, {tt("B"):,} days, and predicts the column loss. C is W04 alone, {tt("C"):,} days, with pump frequency and liquid rate added. '
          'The grouping was then checked on trials: next slide.')
texte(s, .60, 1.20, 4.75, .26, para(r('What drives each well’s WHP?', 11, BLEU, b=True)), ancre='m')
texte(s, .60, 1.44, 4.75, .22, para(r('■ ', 10, BLEU), r('follows the pump (Pd − constant)    ', 10, GRIS), r('■ ', 10, ORANGE), r('follows the flowline (FLP + constant)', 10, GRIS)), ancre='m')
barres(s, .45, 1.66, 4.80, 1.80, PUITS, [('Follows the pump', [PH[w]['suit_pompe'] for w in PUITS]), ('Follows the flowline', [PH[w]['suit_ligne'] for w in PUITS])], [BLEU, ORANGE], horizontal=False, ecart=60,
       etiquettes={0: [pct(PH[w]['suit_pompe']) for w in PUITS], 1: [pct(PH[w]['suit_ligne']) for w in PUITS]}, mini=-150, maxi=100, pas=50, fmt=f'0"{NB}%"', nom='What drives WHP, well by well', sz=9)
XI, LIM = 5.45, 3.95; EC = LIM / 1920                                                              # les cinq puits dans la cinématique, étiquetés à la couleur de leur modèle
image(s, os.path.join(ICI, 'film_champ.jpg'), XI, 1.22, LIM, 600 * EC, 'Five wells (3D film)', 'Still from the project’s 3D film: the five wells in a row on the field')
for w, px, c in zip(PUITS, (90, 593, 960, 1327, 1830), (ORANGE, BLEU, BLEU, VERT, BLEU)):
    xc = min(max(XI + px * EC, XI + .29), XI + LIM - .29); sh = carte(s, xc - .25, 1.47, .50, .20, c, rayon=.5, nom=f'Tag {w}'); remplir(sh.text_frame, para(r(w, 9.5, 'FFFFFF', b=True)), 'c', 'm', marge=0)
texte(s, XI, 1.22 + 600 * EC + .01, LIM, .20, para(r('Our five wells in the project’s 3D film (invented scenery)', 8.5, GRIS, i=True)))
texte(s, XI, 2.78, LIM, .56, para(r('Each bar: ', 10.5, BLEU, b=True), r('the share of a constant forecast’s error that a one-line rule removes.', 10.5, SOMBRE)), ancre='m')
GROUPES = [('A', 'W01 alone', ORANGE, T_ORANGE, 'Follows the flowline', 'WHP − FLP'), ('B', 'W02 + W03 + W05', BLEU, T_BLEU, 'Follow the pump', 'Pd − WHP'), ('C', 'W04 alone', VERT, T_VERT, 'Follows neither', 'Pd − WHP, with pump frequency and rate')]
for k, (g, puits, c, fond, pourquoi, cible) in enumerate(GROUPES):
    x = .60 + 2.985 * k; carte(s, x, 3.58, 2.83, .86, fond, nom=f'Model {g}'); pastille(s, x + .10, 3.66, .30, g, c, 12)
    texte(s, x + .46, 3.62, 2.30, .36, para(r(puits, 12, SOMBRE, b=True)), ancre='m')
    texte(s, x + .12, 3.98, 2.62, .42, para(r(pourquoi + ' → predicts ', 10.5, SOMBRE), r(cible, 10.5, SOMBRE, b=True)), ancre='m')

# ================================================================ 12. Les regroupements tiennent-ils ? RMSE de chaque puits et d'ensemble
RG = D['regroupements']['avant']; rr, un, tous = RG; RT = D['regroupements']['test']; rang = D['rang_retenu']['huber']['test']; rang = {1: '1st', 2: '2nd', 3: '3rd'}.get(rang, f'{rang}th')
CLE = ['W02', 'W03', 'W04', 'W05', 'tous']; CAT = ['W02', 'W03', 'W04', 'W05', 'Overall, all days pooled']
s = diapo('Does the grouping hold? RMSE per well and overall', 2, ('Honest limit:', f"the gap to one model per well, {psi(un['ecart'][0], 'Q')}, is not established: 95{NB}% interval [{sg(un['ecart'][1])}; {sg(un['ecart'][2])}]."),
          'This is the check that the grouping holds, read in RMSE, well by well and overall, with the retained model itself, in the future regime. Three ways of grouping the four wells that have a Pd gauge: ours, one model per well, one single model. '
          'Overall, ours has the lowest RMSE, and it is the best of the fifteen possible groupings. W03 is the well that gains from its group: 53 psi alone, 33 in the group. W04 must stay apart: merged with the others its RMSE goes from 31 to 111 psi. '
          'A single model would do a little better on W03 and W05, but W04 pays for it. W01 has no Pd, so it cannot share the column-loss target at all; learnt with the four others on its own target, its error in the known regime goes from 17 to 101 psi. Two limits. Against one model per well the gap is not established. '
          'And in the known regime the groupings are within a psi of each other: ours ranks fifth of fifteen with Huber, 18.0 psi against 17.5 for one model per well. Keep in mind that W02 only has 75 scored days.')
texte(s, .60, 1.20, 5.60, .26, para(r('RMSE in the future regime, psi ', 11, BLEU, b=True), r('(% of the four wells’ median WHP, 302 psi) · Huber', 10, GRIS)), ancre='m')
ordre = (tous, un, rr)                                                                             # barres horizontales : séries et catégories à l'envers pour lire de haut en bas
barres(s, .45, 1.44, 5.75, 3.00, CAT[::-1], [(x['nom'], [x[c] for c in CLE][::-1]) for x in ordre], [GRIS_CLAIR, BLEU_CLAIR, BLEU], ecart=40, legende=True,
       etiquettes={i: [court(x[c], 'Q') for c in CLE][::-1] for i, x in enumerate(ordre)}, maxi=140, pas=20, nom='RMSE by way of grouping', sz=9)
bloc_titre(s, 6.35, 1.30, 3.05, .90, 'Best of the 15 groupings', f"in the future regime: {psi(rr['tous'], 'Q')} overall.", T_VERT, VERT, sz_t=12.5, sz=11)
bloc_titre(s, 6.35, 2.36, 3.05, .90, 'W04 must stay apart', f"Merged with the others: {psi(tous['W04'], 'Q')}, vs {psi(rr['W04'], 'Q')}.", T_BLEU, BLEU, sz_t=12.5, sz=11)
bloc_titre(s, 6.35, 3.42, 3.05, .90, 'W03 gains from its group', f"{psi(un['W03'], 'Q')} alone, {psi(rr['W03'], 'Q')} in the group.", T_BLEU, BLEU, sz_t=12.5, sz=11)

# ================================================================ 13. Le choix des variables : pas les mêmes entrées, parce que pas la même physique (exemple de A et de B)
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
PAN = [('A', ORANGE, T_ORANGE, 'The choke loss, WHP − FLP', 'What a choke takes depends on the flow through it.', 'H', 60),
       ('B', BLEU, T_BLEU, 'The column loss, Pd − WHP', 'The weight of the fluid above the pump.', 'E', 20)]
JEUX = [('E', 'Essential*'), ('H', '+ frequency, rate'), ('X', '+ temperature, current')]
for k, (g, c, fond, cible, phys, garde, haut) in enumerate(PAN):                                   # deux exemples : la physique décrite, puis l'erreur de chaque jeu de variables candidat
    x = 3.95 + 2.78 * k; carte(s, x, 1.22, 2.67, .84, fond, nom=f'Physics of model {g}'); pastille(s, x + .10, 1.30, .28, g, c, 10.5)
    texte(s, x + .44, 1.27, 2.18, .30, para(r(cible, 11.5, SOMBRE, b=True)), ancre='m'); texte(s, x + .12, 1.60, 2.46, .40, para(r(phys, 10.5, SOMBRE)), ancre='m')
    v = [VA[g]['jeux'][j]['rigide_avant'] for j, _ in JEUX]
    barres(s, x - .10, 2.12, 2.85, 2.04, [n_ for _, n_ in JEUX], [('Future-regime error', v)], [[c if j == garde else GRIS_CLAIR for j, _ in JEUX]], horizontal=False, ecart=60, etiquettes={0: [court(x_, g) for x_ in v]}, maxi=haut,
           nom=f'Variable sets tried on model {g}', sz=9)
texte(s, 3.95, 4.16, 5.45, .26, para(r('Future-regime error of a linear probe model, psi (%). Coloured: the set we kept. * pressures, water cut, choke.', 9, GRIS, i=True)), ancre='m')

# ================================================================ 14. Un test honnête : le découpage réel, puis la marche avant
DC = D['decoupage']; P_ = D['predites']; hk = D['hasard_knn']; JEU = dict(train=BLEU, val=VERT, test=ORANGE)
s = diapo('A fair test: two questions, two scores', 3, ('The score we announce:', 'strict walk-forward. Baseline to beat: a constant per well and installation, i.e. no model.'),
          'Two different questions. Known regime: this is the real split, well by well. Each 200-day window gives 70 percent of its days to training, 15 to validation and 15 to test, so every period of the history is trained on and tested on. '
          'Future regime: we walk forward. At each round we refit and retune on the past only, then predict the next 200 days. That is the score we announce. '
          f"In that strict walk-forward {P_['A']:,}, {P_['B']:,} and {P_['C']:,} days are scored for W01, B and W04. "
          'Why not a random split: neighbouring days look alike, so a nearest-neighbour model looks far better than it is; on W04, 3.8 psi on random days against 10.9 on blocks. '
          'Why not a single chronological cut: 96 percent of the test days would have an input outside the training range, against 5 percent with rolling windows.')
texte(s, .60, 1.20, 6.30, .26, para(r('Known regime  ', 12, BLEU, b=True), r('how accurate in regimes the model has already seen?', 10.5, SOMBRE)), ancre='m')
texte(s, 5.90, 1.20, 3.50, .26, para(r('■ ', 10, BLEU), r('70 % train   ', 10, GRIS), r('■ ', 10, VERT), r('15 % validation   ', 10, GRIS), r('■ ', 10, ORANGE), r('15 % test', 10, GRIS)), 'r', 'm')
X0, AN0, EA = 1.20, 1986, (9.40 - 1.20) / 11; xa = lambda a: X0 + (a - AN0) * EA                   # le découpage réel : une ligne par puits, un rectangle par période
for a in range(1986, 1998):
    trait(s, xa(a), 1.54, xa(a), 2.92, GRILLE, .5, nom=f'Year {a}')
    if a < 1997: texte(s, xa(a), 2.92, EA, .20, para(r(str(a), 9, GRIS)), 'c', 'm')
for i, w in enumerate(PUITS):
    y = 1.60 + .265 * i; texte(s, .60, y - .02, .58, .23, para(r(w, 10, SOMBRE, b=True)), ancre='m'); grp = s.shapes.add_group_shape(); grp.name = f'Split {w}'
    for a, b, j in DC[w]:
        forme(grp, MSO_SHAPE.RECTANGLE, xa(a), y, max(xa(b) - xa(a), .012), .19, JEU[j])
texte(s, .60, 3.30, 6.30, .26, para(r('Future regime  ', 12, ORANGE, b=True), r('how accurate once the well has changed?', 10.5, SOMBRE)), ancre='m')
texte(s, 5.20, 3.30, 4.20, .26, para(r('■ ', 10, BLEU), r('past: refit and retune   ', 10, GRIS), r('■ ', 10, ORANGE), r('next 200 days: predict', 10, GRIS)), 'r', 'm')
for k in range(3):
    y = 3.66 + .21 * k; w = 1.60 + 1.10 * k; bloc(s, .60, y, w, .15, BLEU, rayon=.3); bloc(s, .60 + w + .04, y, 1.00, .15, ORANGE, rayon=.3)
texte(s, 5.90, 3.62, 3.50, .62, para(r('Strict walk-forward: ', 10.5, SOMBRE, b=True), r('at every round, refit and retune on the past only.', 10.5, SOMBRE)), ancre='m')

# ================================================================ 15. Quinze candidats, réglés de la même façon : ce que fait un réglage, comment on le choisit
CX = D['complexite']; G = {(float(x['reglages'].split(',')[0].split(':')[1]), float(x['reglages'].split(':')[2])): x['mae'] for x in D['grille']}
s = diapo('Fifteen candidates, tuned the same way', 4, ('Fair comparison:', 'same days, same protocol and same tuning effort for every model.'),
          'Fifteen models in four families. Six linear ones: linear regression, ridge, elastic net, Huber, a polynomial and splines. Three with neighbours and kernels: k-nearest neighbours, SVR and a Gaussian process. '
          'Five tree models: a decision tree, a random forest, extra-trees and two gradient boostings. And one neural network. Plus two baselines with no model: a constant per well, and the nearest known day. '
          'Every model has settings, its hyperparameters, and we have to choose them. The chart shows what one setting does, on a decision tree: the deeper the tree, the lower the training error, down to zero: the tree memorises. '
          'Validation stops improving around depth 6, and in the future regime the error never goes below about 14 psi. So a setting is never chosen on the training error. '
          f"The method is the same for every model: a short grid, every combination tried, {D['essais']} trials per grouping, each scored on validation; the test is read once. "
          f"Example, Huber on B: its threshold epsilon barely matters, {G[(1.35, .001)]:.2f} against {G[(2.0, .001)]:.2f} psi, while its penalty alpha does: {G[(2.0, .001)]:.1f} psi at 0.001, {G[(2.0, 100.0)]:.1f} at 100. "
          'In the strict walk-forward the whole search is redone at every round.')
for k, (t, combien) in enumerate([('Linear', 6), ('Neighbours & kernels', 3), ('Trees', 5), ('Neural network', 1)]):
    sh = carte(s, .60 + 2.23 * k, 1.22, 2.11, .42, T_BLEU2, rayon=.3, nom=f'Family {t}'); remplir(sh.text_frame, para(r(t, 11.5, BLEU, b=True), r(f'    {combien}', 11.5, SOMBRE, b=True)), 'c', 'm', marge=0)
texte(s, .60, 1.66, 8.80, .22, para(r('15 models in four families, plus 2 baselines with no model', 9.5, GRIS, i=True)), 'c', 'm')
texte(s, .60, 2.02, 5.45, .26, para(r('What a hyperparameter does: ', 11, BLEU, b=True), r('a decision tree on B, MAE (psi) against its depth', 10, GRIS)), ancre='m')
texte(s, .60, 2.26, 5.45, .22, para(r('▬ ', 10, BLEU), r('training   ', 9.5, GRIS), r('▬ ', 10, VERT), r('validation   ', 9.5, GRIS), r('▬ ', 10, ORANGE), r('test   ', 9.5, GRIS), r('▬ ▬ ', 10, SOMBRE), r('future regime', 9.5, GRIS)), ancre='m')
lignes(s, .45, 2.48, 5.60, 1.70, [str(v) for v in CX['valeurs']], [dict(nom='Training', valeurs=CX['train'], couleur=BLEU, trait=2, taille=4), dict(nom='Validation', valeurs=CX['val'], couleur=VERT, trait=2, taille=4),
       dict(nom='Test', valeurs=CX['test'], couleur=ORANGE, trait=2, taille=4), dict(nom='Future regime', valeurs=CX['avant'], couleur=SOMBRE, trait=2, taille=4, tirets=True)], legende=False, y_min=0, y_max=25, y_pas=5, nom='Decision tree on B: error against depth', sz=9)
texte(s, .60, 4.18, 5.45, .24, para(r('Deeper = memorising: training falls to 0, validation stops improving near depth 6.', 9.5, GRIS, i=True)), ancre='m')
texte(s, 6.35, 2.02, 3.05, .26, para(r('How we choose it', 11, BLEU, b=True)), ancre='m')
PAS = [f"A short grid per model: {D['essais']} trials per grouping", 'Each trial is scored on validation, never on training', 'The test is read once; all redone at every walk-forward round']
for k, t in enumerate(PAS):
    pastille(s, 6.35, 2.50 + .60 * k, .32, k + 1, sz=11); texte(s, 6.77, 2.42 + .60 * k, 2.63, .48, para(r(t, 11, SOMBRE)), ancre='m')

# ================================================================ 16. Régime connu contre régime à venir : une seule carte pour les trois regroupements, au clic (A, puis B, puis C), puis la grille des hyperparamètres de Huber
h = {g: M[g]['huber']['mae_strict'] for g in 'ABC'}; c0 = {g: M[g]['constante']['mae_strict'] for g in 'ABC'}
en_pc = lambda g, v: 100 * v / REF[g]; ptm = lambda v: f'{v:.1f}'                                  # les deux axes en % de la WHP médiane du regroupement : les trois regroupements se comparent
P16 = {g: {m['cle']: (en_pc(g, m['mae_test']), en_pc(g, m['mae_strict'])) for m in D['modeles'][g] if m['cle'] != 'constante'} for g in 'ABC'}
fut = {g: sorted(v[1] for v in P16[g].values()) for g in 'ABC'}; avance = {g: fut[g][1] - fut[g][0] for g in 'ABC'}; assert all(min(P16[g], key=lambda k: P16[g][k][1]) == 'huber' for g in 'ABC')
souples = ('knn', 'svr', 'foret', 'extra', 'gbm', 'hgb', 'mlp'); GR = D['grilles']; ret = {g: next(c for c in GR[g] if c['retenu']) for g in 'ABC'}
s = diapo('Known regime vs future regime: where each model stands', 4, ('Reading the map:', 'left = accurate on known days; low = accurate once the well has changed. Huber is the lowest of each grouping.'),
          'This slide is animated: four clicks. One map instead of rankings. Each mark is one model on one grouping. To the left, it is accurate in the known regime, on the test days of the rolling split; lower, it is accurate in the future regime, the strict walk-forward. '
          'Both errors are in percent of the median wellhead pressure of the grouping, so the three groupings share one map. The colour is the grouping; the shape is the model: squares and diamonds for the linear models, triangles for the trees, '
          'round marks for neighbours and kernels, a cross for the neural network, and a star for Huber. '
          f"Click one, in orange: A, well W01. Its flexible models are accurate on known days, {ptm(min(P16['A'][k][0] for k in souples))} to {ptm(max(P16['A'][k][0] for k in souples))} percent, but in the future regime every model lands between {ptm(fut['A'][0])} and {ptm(fut['A'][-2])} percent. "
          f"The dashed line is no model at all, {ptm(en_pc('A', c0['A']))} percent: nobody does clearly better. Huber is the lowest, at {ptm(P16['A']['huber'][1])} percent. The neural network is off the map, at {ptm(P16['A']['mlp'][1])} percent. "
          f"Click two, in blue: B, the three wells that follow their Pd line. It is the lowest band of the map. The flexible models are far to the left, {ptm(min(P16['B'][k][0] for k in souples))} to {ptm(max(P16['B'][k][0] for k in souples))} percent on known days, "
          f"but once the well changes they climb, and Huber, a plain linear model, is the lowest point at {ptm(P16['B']['huber'][1])} percent. "
          f"Click three, in green: C, well W04. Same picture: the low marks are linear models, the star of Huber at {ptm(P16['C']['huber'][1])} percent. "
          'So the model we keep is the one that stays low for the three groupings, not the one that is furthest left: the three stars. '
          f"Honest note: its lead over the runner-up is small, {avance['B']:.1f} point on B and almost nothing on A and C, and those gaps are not established. "
          'Click four: how each of those points was tuned. Every model has hyperparameters. Huber has two: the penalty alpha and the threshold epsilon. We try every combination of a short grid, six here, score each one on validation, and keep the lowest: the framed cells. '
          f"Alpha drives the error, epsilon far less. The setting kept is not the same everywhere: alpha {ret['A']['alpha']:g} on A and B, {ret['C']['alpha']:g} on C. "
          f"The recipe is the same for the fifteen models: {D['essais']} trials per grouping, and in the strict walk-forward the whole search is redone at every round.")
C_G = dict(A=ORANGE, B=BLEU, C=VERT)
texte(s, .60, 1.20, 5.45, .24, para(r('● ', 11, ORANGE), r('A · W01      ', 9.5, GRIS), r('● ', 11, BLEU), r('B · W02, W03, W05      ', 9.5, GRIS), r('● ', 11, VERT), r('C · W04      ', 9.5, GRIS), r('★ ', 10, SOMBRE), r('Huber, retained', 9.5, GRIS)), ancre='m', nom='Groupings')
# --- les axes, dessinés à la main : les marques et le repère restent alignés quel que soit le lecteur
X0, X1, Y0, Y1 = 1.12, 5.95, 1.52, 3.98; BX, BY = (.8, 6.8), (3.0, 14.6)
fx = lambda v: X0 + (v - BX[0]) / (BX[1] - BX[0]) * (X1 - X0); fy = lambda v: Y1 - (v - BY[0]) / (BY[1] - BY[0]) * (Y1 - Y0)
axes = groupe(s, 'Axes')
for v in range(1, 7): trait(axes, fx(v), Y0, fx(v), Y1, GRILLE, .5); texte(axes, fx(v) - .30, Y1 + .02, .60, .20, para(r(f'{v}', 9, GRIS)), 'c', 'm')
for v in range(4, 15, 2): trait(axes, X0, fy(v), X1, fy(v), GRILLE, .5); texte(axes, X0 - .52, fy(v) - .10, .46, .20, para(r(f'{v}', 9, GRIS)), 'r', 'm')
trait(axes, X0, Y1, X1, Y1, GRIS_CLAIR, .75); trait(axes, X0, Y0, X0, Y1, GRIS_CLAIR, .75)
texte(s, X0, 4.19, X1 - X0, .24, para(r('← more accurate     ', 9, GRIS, i=True), r('Known regime: MAE, % of median WHP', 9.5, GRIS)), 'c', 'm', nom='X axis')
ty = texte(s, .72 - (Y1 - Y0) / 2, (Y0 + Y1) / 2 - .12, Y1 - Y0, .24, para(r('← more accurate     ', 9, GRIS, i=True), r('Future regime: MAE, %', 9.5, GRIS)), 'c', 'm', nom='Y axis'); ty.rotation = 270
# --- une marque par modèle : la forme dit le modèle (une classe de formes par famille), la couleur le regroupement ; Huber est l'étoile, plus grosse, cernée, nommée
SIGNES = dict(lineaire=('carre', True, 'Linear reg.'), ridge=('carre', False, 'Ridge'), elastic=('losange', True, 'Elastic Net'), poly2=('losange', False, 'Polynomial'), splines=('biais', True, 'Splines'), huber=('etoile', True, 'Huber'),
              arbre=('haut', True, 'Tree'), foret=('haut', False, 'Forest'), extra=('bas', True, 'Extra-Trees'), gbm=('bas', False, 'Grad. boost.'), hgb=('droite', True, 'Hist. GB'),
              knn=('rond', True, 'k-NN'), svr=('rond', False, 'SVR'), gp=('ovale', True, 'Gauss. proc.'), mlp=('croix', True, 'Neural net.'))
TRACE = dict(carre=(MSO_SHAPE.RECTANGLE, .86, .86, 0), losange=(MSO_SHAPE.DIAMOND, 1.15, 1.15, 0), biais=(MSO_SHAPE.PARALLELOGRAM, 1.40, .80, 0), etoile=(MSO_SHAPE.STAR_5_POINT, 1.50, 1.50, 0), rond=(MSO_SHAPE.OVAL, .95, .95, 0),
             ovale=(MSO_SHAPE.OVAL, 1.55, .66, 0), haut=(MSO_SHAPE.ISOSCELES_TRIANGLE, 1.10, 1.0, 0), bas=(MSO_SHAPE.ISOSCELES_TRIANGLE, 1.10, 1.0, 180), droite=(MSO_SHAPE.ISOSCELES_TRIANGLE, 1.10, 1.0, 90), croix=(MSO_SHAPE.CROSS, 1.12, 1.12, 0))
def marque(cible, cle, x, y, couleur, k=1.0, cerne=None, d=.13):
    genre, kw, kh, rot = TRACE[SIGNES[cle][0]]; w, h_ = d * kw * k, d * kh * k; plein = SIGNES[cle][1]
    sh = forme(cible, genre, x - w / 2, y - h_ / 2, w, h_, couleur if plein else None, (cerne or 'FFFFFF') if plein else couleur); sh.line.width = Pt(1.25 if not plein else 1.0 if cerne else .5); sh.rotation = rot; return sh
# la légende des quinze formes, dans le coin vide de la carte (en bas à droite) : toujours visible
LX, LY = fx(4.0), fy(9.15); leg = groupe(s, 'The fifteen models'); carte(leg, LX - .05, LY - .04, 2.50, 1.26, 'FFFFFF', GRILLE, rayon=.04)
COLONNES = [[('Linear', ['lineaire', 'ridge', 'elastic', 'poly2', 'splines', 'huber'])], [('Trees', ['arbre', 'foret', 'extra', 'gbm', 'hgb'])], [('k-NN & kernels', ['knn', 'svr', 'gp']), ('Neural network', ['mlp'])]]
for k_, (colonne, lx) in enumerate(zip(COLONNES, (LX, LX + .84, LX + 1.66))):
    i_ = 0
    for titre_, cles in colonne:
        texte(leg, lx - .02, LY + .165 * i_, .80, .165, para(r(titre_, 8, SOMBRE, b=True)), 'l', 'm').text_frame.word_wrap = False; i_ += 1
        for cle in cles:
            marque(leg, cle, lx + .08, LY + .165 * i_ + .0825, GRIS, .85 if cle != 'huber' else .8); texte(leg, lx + .17, LY + .165 * i_, .64, .165, para(r(SIGNES[cle][2], 8, GRIS)), 'l', 'm').text_frame.word_wrap = False; i_ += 1
COTE_H = dict(A='l', B='r', C='l'); grp = {}
for g in 'ABC':
    grp[g] = groupe(s, f'Models of {g}')
    if g == 'A':                                                          # le niveau « sans modèle » de A, et le modèle hors carte
        trait(grp[g], fx(1.9), fy(en_pc('A', c0['A'])), fx(6.2), fy(en_pc('A', c0['A'])), C_G['A'], 1, True); texte(grp[g], fx(6.2) + .02, fy(en_pc('A', c0['A'])) - .10, .62, .20, para(r('no model', 8.5, C_G['A'], i=True)), ancre='m')
        texte(grp[g], X0 + .04, Y0, 1.55, .32, [para(r('↑ off the map: the neural', 8.5, GRIS, i=True)), para(r(f"network on A, {ptm(P16['A']['mlp'][1])} %", 8.5, GRIS, i=True))], ancre='t')
    for cle, (x, y) in sorted(P16[g].items(), key=lambda kv: kv[0] == 'huber'):
        if BX[0] <= x <= BX[1] and BY[0] <= y <= BY[1]: marque(grp[g], cle, fx(x), fy(y), C_G[g], 1.3 if cle == 'huber' else 1, SOMBRE if cle == 'huber' else None)
    hx, hy = fx(P16[g]['huber'][0]), fy(P16[g]['huber'][1])
    if COTE_H[g] == 'r': texte(grp[g], hx + .11, hy - .06, .60, .20, para(r('Huber', 9.5, SOMBRE, b=True)), 'l', 'm')
    else: texte(grp[g], hx - .75, hy - (.10 if g == 'A' else .04), .60, .20, para(r('Huber', 9.5, SOMBRE, b=True)), 'r', 'm')
# --- à droite, au dernier clic : la grille des hyperparamètres de Huber, dans chaque regroupement
pan = groupe(s, 'Hyperparameters: the grid of Huber'); GX, GY = 6.30, 1.46; ALPHAS, EPS = [0.001, 1, 100], [1.35, 2.0]
texte(pan, GX, GY, 3.10, .26, para(r('Hyperparameters of Huber: the grid', 11, BLEU, b=True)), ancre='m')
texte(pan, GX, GY + .25, 3.10, .20, para(r('validation MAE, % of median WHP · ', 9, GRIS), r('▢', 9, ORANGE, b=True), r(' kept', 9, GRIS)), ancre='m')
vals = [en_pc(g, c['mae']) for g in 'ABC' for c in GR[g]]; v0, v1 = min(vals), max(vals); CX = [GX + 1.14 + .66 * k for k in range(3)]; CW, CHT = .62, .25
melange = lambda t: ''.join(f'{round(255 + (int(BLEU[k:k + 2], 16) - 255) * t):02X}' for k in (0, 2, 4))
for k, a_ in enumerate(ALPHAS): texte(pan, CX[k] - .04, GY + .50, CW + .08, .20, para(r(f'α = {a_:g}', 9, GRIS, b=True)), 'c', 'm')
ligne = 0
for gi, g in enumerate('ABC'):
    for e_ in EPS:
        y = GY + .74 + .27 * ligne + .06 * gi; ligne += 1
        if e_ == EPS[0]: carte(pan, GX + .02, y + CHT / 2 - .07, .14, .14, C_G[g], rayon=.5); texte(pan, GX + .18, y, .30, CHT, para(r(g, 10.5, SOMBRE, b=True)), 'l', 'm')
        texte(pan, GX + .44, y, .68, CHT, para(r(f'ε = {e_}', 9, GRIS)), 'l', 'm')
        for k, a_ in enumerate(ALPHAS):
            c = next(c for c in GR[g] if c['epsilon'] == e_ and c['alpha'] == a_); v = en_pc(g, c['mae']); t = (v - v0) / (v1 - v0)
            cel = carte(pan, CX[k], y, CW, CHT, melange(.06 + .62 * t), ORANGE if c['retenu'] else None, rayon=.18)
            if c['retenu']: cel.line.width = Pt(1.75)
            texte(pan, CX[k], y, CW, CHT, para(r(f'{v:.1f}', 9.5, 'FFFFFF' if t > .62 else SOMBRE, b=c['retenu'])), 'c', 'm')
texte(pan, GX, 3.97, 3.10, .45, [para(r('α, the penalty, drives the error; ε, the threshold, far less.', 9.5, SOMBRE), apres=2), para(r(f"Same recipe for the 15 models: {D['essais']} trials per grouping.", 9.5, SOMBRE))], ancre='t')
animer(s, [[grp['A']], [grp['B']], [grp['C']], [pan]])

# ================================================================ 17. Pourquoi les modèles souples décrochent : plus l'épreuve est stricte, plus ils perdent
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
bloc_titre(s, 6.35, 1.66, 3.05, 1.02, 'Not noise', f"With a shuffled target every model falls to {psi(melange, 'B')} or worse.", T_VERT, VERT, sz_t=12.5, sz=11)
bloc_titre(s, 6.35, 2.86, 3.05, 1.24, 'Memory of neighbouring days', f"60-day embargo: Extra-Trees goes from {psi(SU['Extra-Trees'][2], 'B')} to {psi(SU['Extra-Trees'][3], 'B')}. Huber stays at {psi(SU['Huber (robust)'][3], 'B')}.", T_ORANGE, ORANGE, sz_t=12.5, sz=11)

# ================================================================ 18. Le modèle retenu, puits par puits : MAE, RMSE et R²
H = D['huber']; HP = {x['nom']: x for x in H}; ordre = ['W01', 'W02', 'W03', 'W05', 'W04']; a_, c_ = M['A'], M['C']
s = diapo('The retained model: Huber, well by well', 4, ('Why Huber:', 'linear (weights you can read), robust (one bad reading weighs little), first in MAE when the regime changes.'),
          'The retained model, well by well, in the future regime. Two bars per well: MAE, the typical error, and RMSE, which punishes the large ones; R squared is written next to each well. W02 and W05 are well predicted, W03 and W04 are the hard wells, '
          'and on W01 the error is about 10 percent of the pressure. On B we give both conventions: about 10 psi with each well weighing the same, about 14 with all days pooled, because W03 has many more days than W02. '
          'Judged on MAE, Huber is first on the three groupings. Judged on RMSE it stays first on B, but it is second on W01 and fifth on W04; none of these gaps is established. '
          'RMSE is 1.6 to 1.9 times MAE: a few very bad days. W02 only has 75 scored days. The adjusted R squared equals R squared to the third decimal, because we have hundreds of days for about ten columns.')
texte(s, .60, 1.20, 5.60, .26, para(r('Huber in the future regime, psi ', 11, BLEU, b=True), r('(% of the grouping’s median WHP) · strict walk-forward', 10, GRIS)), ancre='m')
lig = [HP[w] for w in ordre][::-1]
barres(s, .45, 1.44, 5.75, 2.56, [f"{x['nom']}   R² {x['r2']:.2f}" for x in lig], [('RMSE', [x['rmse'] for x in lig]), ('MAE', [x['mae'] for x in lig])], [BLEU_CLAIR, BLEU], ecart=45, legende=True,
       etiquettes={0: [court(x['rmse'], x['g']) for x in lig], 1: [court(x['mae'], x['g']) for x in lig]}, maxi=50, pas=10, nom='Huber, MAE and RMSE well by well', sz=9)
hb = [x for x in H if x['nom'].startswith('B overall')]
texte(s, .60, 4.06, 5.60, .34, para(r('B as a whole: ', 9.5, SOMBRE, b=True), r(f"{psi(hb[1]['mae'], 'B')} with each well weighing the same, {psi(hb[0]['mae'], 'B')} with all days pooled.", 9.5, GRIS)), ancre='m')
bloc_titre(s, 6.35, 1.30, 3.05, .90, 'MAE: first on all three', f"B: {psi(h['B'], 'B')} in the future regime.", T_VERT, VERT, sz_t=12.5, sz=11)
bloc_titre(s, 6.35, 2.36, 3.05, .90, 'RMSE: first on B only', 'Second on W01, fifth on W04; no gap established.', T_ORANGE, ORANGE, sz_t=12.5, sz=11)
bloc_titre(s, 6.35, 3.42, 3.05, .90, 'Adjusted R² = R²', 'to the third decimal.', T_BLEU, BLEU, sz_t=12.5, sz=11)

# ================================================================ 19. Les résidus : trois hypothèses, un graphique chacune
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

# ================================================================ 20. Un scénario : le jour où la jauge tombe en panne
PA = D['panne']; i7, i28, i100 = (PA['B']['jours'].index(j) for j in (7, 28, 100)); det = [d for d in D['detection'] if d['temoin'] == 'Huber' and '5 psi' in d['panne']][0]
s = diapo('Scenario: the day the gauge fails', 5, ('Honest answer:', 'on B and W01 a simple physical rule does as well. The model earns its place on W04, and when no recent reading exists.'),
          'Every day of the walk-forward is in turn the day the WHP gauge fails; we then look at the error after 1 to 150 days for four possible displays. Keeping the last measured WHP gets bad quickly. '
          'Keeping the last pressure loss and applying it to today’s other gauges is a physical rule with no learning, and it is already very good. The model re-anchored on the last valid reading matches that rule on B and beats it on W04 after two weeks. '
          f"The same residual is used as a witness to detect a drifting gauge: on B, with a threshold of 15 psi, a drift of 5 psi a day is seen in 6 days, for {det['fausses_alertes_par_an']:.1f} false alarms a year.")
SER = [('figee', 'Last WHP kept', GRIS_CLAIR, 1.5), ('physique', 'Last pressure loss kept (physical rule)', ORANGE, 1.75), ('modele', 'Huber alone', BLEU_CLAIR, 1.5), ('recale', 'Huber re-anchored on the last reading', BLEU, 2.25)]
for k, (cle, nom, col, ep) in enumerate(SER):
    xl, yl = .60 + 2.05 * (k % 2), 1.20 + .22 * (k // 2); forme(s, MSO_SHAPE.RECTANGLE, xl, yl + .11, .24, .04, col); texte(s, xl + .28, yl, 3.90 if k % 2 else 1.72, .26, para(r(nom, 10, GRIS)), ancre='m')
for k, (g, nom) in enumerate([('B', 'B (W02, W03, W05)'), ('C', 'W04')]):
    x = .45 + 3.02 * k; texte(s, x + .15, 1.66, 2.80, .24, para(r(nom, 11, BLEU, b=True), r('  MAE, psi', 10, GRIS)), ancre='m')
    nuage(s, x, 1.86, 3.00, 2.28, [dict(nom=n_, points=list(zip(PA[g]['jours'], PA[g][c])), couleur=col, taille=0, trait=ep) for c, n_, col, ep in SER], legende=False, x_titre='Days since the gauge failed (log scale)',
          x_min=1, x_max=200, y_min=0, y_max=40, y_pas=10, log_x=True, nom=f'Gauge failure {g}')
bloc_titre(s, 6.60, 1.30, 2.80, .96, 'Most of the gain is physics', f"B, after 4 weeks: {psi(PA['B']['figee'][i28], 'B')} → {psi(PA['B']['physique'][i28], 'B')}.", T_BLEU, BLEU, sz_t=12, sz=10.5)
bloc_titre(s, 6.60, 2.38, 2.80, .96, 'The model adds on W04', f"After 100 days: {psi(PA['C']['recale'][i100], 'C')}, vs {psi(PA['C']['physique'][i100], 'C')} for the rule.", T_VERT, VERT, sz_t=12, sz=10.5)
bloc_titre(s, 6.60, 3.46, 2.80, .96, 'A drifting gauge', 'A drift of 5 psi a day is seen in 6 days.', T_GRIS, GRIS, sz_t=12, sz=10.5)

# ================================================================ 21. L'idée de fond : pas faire mieux que la physique, répondre en temps réel
TP = D['temps']; t_jour = max(TP[g]['jour_ms'] for g in 'ABC'); t_fit = max(TP[g]['ajustement_ms'] for g in 'ABC'); duree = lambda ms: f'{ms:.0f}{NB}ms' if ms < 1000 else f'{ms / 1000:.1f}{NB}s'
s = diapo('The point: not to beat physics, but to answer in real time', 5, ('In one sentence:', 'physics to understand the well and to design the model; the model to answer in real time.'),
          'This is the idea behind the whole project, beyond the scenario of the failed gauge. We are not trying to be better than physics. A full physical simulation of a well, with finite elements, is the reference, '
          'but one run takes days of computation, so it cannot follow a well day by day. A trained model gives the pressure in a few milliseconds at every new reading, which is what piloting needs. '
          f"On our machine, {TP['coeurs']} CPU cores, one prediction takes about {t_jour:.0f} milliseconds and refitting the model on the whole history about {t_fit:.0f}; in the future regime its error is 10 psi on B, 23 on W04 and 20 on W01. Careful with the word physics: the one-line rule of the previous slide is also instant, "
          'but it needs a recent reading and it drifts; the slow physics is the full simulation. Two things we did not do, and we say so: we ran no physical simulation ourselves, so we compare no accuracy with one, '
          'and we did not test the model in a control loop. Our model also reads the other gauges: it is an instant estimator, not a what-if simulator.')
texte(s, .60, 1.24, 4.40, .80, [para(r(f'≈ {duree(t_jour)}', 26, BLEU, b=True), r('  per day predicted', 12, SOMBRE)), para(r('Trained model (Huber)', 11, BLEU, b=True))], ancre='m')
texte(s, 5.00, 1.24, 4.40, .80, [para(r('days', 26, ORANGE, b=True), r('  per run', 12, SOMBRE)), para(r('Full physical simulation (finite elements)', 11, ORANGE, b=True), r(' · not run by us', 10, GRIS))], 'r', 'm')
XT, UT, YA = .95, (9.05 - .95) / 9, 2.66; xt = lambda sec: XT + (math.log10(sec) + 3) * UT                # une échelle de temps logarithmique, de la milliseconde à dix jours
trait(s, XT, YA, 9.05, YA, FLECHE, 1.5, nom='Time axis')
for sec, lib in [(1e-3, '1 ms'), (1, '1 s'), (60, '1 min'), (3600, '1 hour'), (86400, '1 day'), (864000, '10 days')]:
    trait(s, xt(sec), YA - .10, xt(sec), YA + .10, FLECHE, 1, nom=f'Tick {lib}'); texte(s, xt(sec) - .45, YA + .20, .90, .24, para(r(lib, 10, GRIS)), 'c', 'm')
xm1, xm2 = xt(min(TP[g]['jour_ms'] for g in 'ABC') / 1000), xt(t_fit / 1000)
carte(s, xm1 - .06, YA - .18, max(xm2 - xm1, .10) + .12, .36, BLEU, rayon=.5, nom='Trained model: time to answer')
carte(s, xt(86400), YA - .18, xt(864000) - xt(86400), .36, T_ORANGE, contour=ORANGE, rayon=.5, nom='Physical simulation: time per run')
texte(s, 3.30, YA - .44, 3.90, .24, para(r('millions of times slower  →', 10.5, GRIS, i=True)), 'c', 'm')
bloc_titre(s, .60, 3.42, 2.83, .90, 'Physics stays the reference', 'It designed the model: its target and its inputs.', T_BLEU, BLEU, sz_t=12, sz=10.5)
bloc_titre(s, 3.585, 3.42, 2.83, .90, 'The model answers in real time', 'A pressure at every new reading, to help steer the well.', T_VERT, VERT, sz_t=12, sz=10.5)
bloc_titre(s, 6.57, 3.42, 2.83, .90, 'What we did not do', 'No simulation was run, no control loop was tested.', T_ORANGE, ORANGE, sz_t=12, sz=10.5)

# ================================================================ 22. Pièges
s = diapo('Pitfalls, and how we de-risked them', 5, ('Garbage in = garbage out:', 'our biggest gains came from cleaning and physics, not from the algorithm.'),
          'The six pitfalls of the course, and what we did about each. Overfitting: a flexible model shines on days that look like its training days; we give two scores and announce the strict walk-forward. '
          'Data leakage: the target or the future slips into training; the target is never an input, levels and tuning come from the past only, and the test is opened once. '
          'Extrapolation and drift: a new regime lies outside the training range; hence the walk-forward by 200-day windows, and disturbed days are flagged, not predicted. '
          'Collinearity: pressures move together and weights become unstable; we use three differences along the flow path and drop the redundant one for linear models. '
          'Outliers and bad data: a few wrong readings drive a squared loss; physical filters, logged, and a robust loss. '
          'Too little data to conclude: a 1-psi gap looks like a result; we give 95 percent intervals from whole windows drawn at random, and we say not established out loud.')
PIEGES = [('Overfitting', ROUGE, 'Two scores; the strict walk-forward is the one we announce'), ('Data leakage', ROUGE, 'Target never an input; test opened once'), ('Extrapolation & drift', ORANGE, 'Walk-forward by 200-day windows'),
          ('Collinearity', BLEU, 'Pressure differences along the flow path'), ('Outliers & bad data', BLEU, 'Physical filters and a robust loss (Huber)'), ('Too little data to conclude', BLEU, '95 % intervals; “not established” said out loud')]
for k, (t, col, fait) in enumerate(PIEGES):
    x, y = .60 + 2.985 * (k % 3), 1.34 + 1.50 * (k // 3); carte(s, x, y, 2.83, 1.28, T_BLEU2, nom=f'Pitfall {k + 1}'); pastille(s, x + .14, y + .14, .36, k + 1, col)
    texte(s, x + .60, y + .12, 2.15, .40, para(r(t, 12.5, SOMBRE, b=True)), ancre='m'); texte(s, x + .14, y + .62, 2.58, .56, para(r(fait, 11, SOMBRE)), ancre='m')

# ================================================================ 23. Limites et suites
hb = [x for x in H if x['nom'].startswith('B overall')]; w3 = [x for x in H if x['nom'] == 'W03'][0]
s = diapo('Limits and next steps', 5, ('Kept simple on purpose:', 'no stacking, no blending. One readable model per grouping.'),
          'What we do not claim. On W01 the model is barely better than a constant, so without a recent reading W01 is not reliably predicted. The headline 10 psi on B gives each well the same weight; pooled over days it is 14. '
          'W03 is the hard well, with an RMSE of 31 psi, and W02 is too short: 75 scored days. Disturbed days cannot be predicted, about 50 psi of error on B when the pump discharge is off its norm, and should raise an alarm instead. '
          'We have one dataset and one history; Huber was chosen after seeing these results, so it should be confirmed on new wells. '
          'And we ran no physical simulation: we measured how fast the model answers, not how its accuracy compares with a simulation. '
          'Next steps: an alarm on disturbed days, re-anchoring on the last valid reading and retraining when each 200-day window closes, testing on wells the model has never seen, and revisiting the inputs on W01.')
L1 = [('W01 is not really predicted: ', f"{psi(h['A'], 'A')}, vs {psi(c0['A'], 'A')} with no model"),
      ('B depends on the weighting: ', f"{psi(hb[1]['mae'], 'B')} per well, {psi(hb[0]['mae'], 'B')} with all days pooled"),
      ('Disturbed days are not predictable: ', 'flag them'),
      ('One dataset, one history: ', 'and no physical simulation was run')]
carte(s, .60, 1.22, 5.05, 3.20, T_ORANGE, rayon=.04); texte(s, .76, 1.34, 4.73, .34, para(r('What we do not claim', 13, ORANGE, b=True)), ancre='m')
texte(s, .76, 1.84, 4.73, 2.44, [para(r(a, 11.5, SOMBRE, b=True), r(b, 11.5, SOMBRE), apres=14) for a, b in L1])
L2 = ['An alarm on disturbed days, instead of a prediction', 'Re-anchor on the last valid reading; retrain every 200 days', 'Test on wells the model has never seen']
carte(s, 5.80, 1.22, 3.60, 3.20, T_VERT, rayon=.04); texte(s, 5.96, 1.34, 3.28, .34, para(r('Next steps', 13, VERT, b=True)), ancre='m')
for k, t in enumerate(L2):
    pastille(s, 5.98, 1.98 + .78 * k, .32, k + 1, VERT, 11); texte(s, 6.42, 1.88 + .78 * k, 2.86, .52, para(r(t, 11.5, SOMBRE)), ancre='m')

# ================================================================ 24. Points clés
s = prs.slides.add_slide(L_CLES); sans_corps(s); numero(s)
CLES = [('Data first: ', 'every removed day has a physical rule'), ('Physics before algorithms: ', 'predict a pressure loss, not the pressure'),
        ('Judge on the future regime: ', 'strict walk-forward, never a random split'), ('Simple wins when the well changes: ', f"Huber, {psi(h['B'], 'B')} on B"),
        ('Not better than physics, faster: ', 'milliseconds, where a simulation takes days'), ('Say what is not established', '')]
for k, (a, b) in enumerate(CLES):
    y = 1.30 + .52 * k; pastille(s, .60, y + .06, .34, k + 1, sz=12); texte(s, 1.08, y, 4.27, .46, para(r(a, 11.5, SOMBRE, b=True), r(b, 11.5, SOMBRE)), ancre='m')
texte(s, .60, 4.48, 4.60, .38, para(r('Thank you – questions?', 14, BLEU, b=True)), ancre='m')
image(s, os.path.join(ICI, 'film_cinq.jpg'), 5.55, 1.32, w=3.85, nom='Five wells', alt='The five wells and the gathering facility as rendered in the project’s 3D film, at dusk')
texte(s, 5.55, 2.95, 3.85, .26, para(r('Our five wells in the project’s 3D film (invented scenery)', 10, GRIS, i=True)))
carte(s, 5.55, 3.28, 3.85, 1.56, T_BLEU); texte(s, 5.67, 3.32, 3.61, .30, para(r('To go further', 12, BLEU, b=True)), ancre='m')
texte(s, 5.67, 3.62, 3.61, 1.20, [para(r('Dashboard, every figure: ', 10.5, SOMBRE, b=True), r('claude.ai/artifact/1tWVqQBNnq6HDAXTzgLQpU', 10.5, BLEU, lien='https://claude.ai/artifact/1tWVqQBNnq6HDAXTzgLQpU'), apres=3),
      para(r('3D film of the project: ', 10.5, SOMBRE, b=True), r('claude.ai/artifact/XMtHkWWLBDCmJDCwNtSRxw', 10.5, BLEU, lien='https://claude.ai/artifact/XMtHkWWLBDCmJDCwNtSRxw'), apres=3),
      para(r('Code and data: ', 10.5, SOMBRE, b=True), r('github.com/armineba/ESM-Machine-learning', 10.5, BLEU, lien='https://github.com/armineba/ESM-Machine-learning'), r(', branch DATA', 10.5, SOMBRE))])
notes(s, 'Six points to remember. Data first: 9,469 raw days, 8,605 kept, and every removed day has a physical rule. Physics before algorithms. Judge on the future regime. Simple wins when the well changes: Huber, about 10 psi on B, 23 on W04, 20 on W01. '
         'The point is not to beat physics but to answer in real time, where a full simulation takes days. And say what is not established: W01, W02, and where a physical rule does as well as the model. The dashboard has every figure behind these slides.')

prs.save(SORTIE); print('écrit :', SORTIE, len(prs.slides), 'diapositives')
