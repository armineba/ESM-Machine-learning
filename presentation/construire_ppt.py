"""Construit le PowerPoint du projet ML sur le modèle de l'école (mises en page, couleurs et formes du modèle).
    python presentation/donnees_ppt.py && python presentation/construire_ppt.py
Le modèle (modele.pptx) est à déposer dans ce dossier ; il n'est pas versé au dépôt.
"""
import json, os, sys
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
        ('Physics-based features and well grouping', 'Pressure differences; three models for five wells'), ('A fair test', 'Known regime vs future regime; no random split'),
        ('Models, tuning and results', '15 models, grid search, MAE, RMSE, R², residuals'), ('Use, limits and key points', 'A virtual sensor, and what we do not claim')]
for k, (t, d) in enumerate(PLAN):
    x, y = (.60, 5.05)[k % 2], 1.70 + 1.08 * (k // 2)
    carte(s, x, y, 4.25, .95, T_BLEU); pastille(s, x + .18, y + .285, .38, k + 1, sz=13)
    texte(s, x + .70, y + .125, 3.45, .70, [para(r(t, 13, SOMBRE, b=True)), para(r(d, 10.5, GRIS))], ancre='m')
notes(s, 'Six steps, and the same six appear at the top of every slide so you always know where we are. Steps 1 to 3 are about data and physics, step 4 about how we judge, step 5 about models, step 6 about use and limits.')

# ================================================================ 3. Le problème
s = diapo('The problem: one target, the wellhead pressure', 0, ('Goal:', 'a pressure in psi we can stand behind, not a leaderboard score. First, look at the data.'),
          'An ESP well is a well with an electric submersible pump at the bottom. Sensors give pressures along the flow path, the pump frequency, the choke opening, the liquid rate and the water cut. '
          'We predict the wellhead pressure, WHP. Why: if the WHP gauge fails we still want a value, and if a gauge drifts we want a witness to compare it with.')
ENTREES = [('FLP', 'flowline pressure (psig)'), ('Pd, Pi', 'pump discharge & intake pressures'), ('Freq, Choke', 'pump frequency, choke opening'), ('Rate, BSW', 'liquid rate, water cut (%)')]
for k, (a, b) in enumerate(ENTREES):
    carte(s, .60, 1.22 + .56 * k, 3.05, .46, T_BLEU); texte(s, .68, 1.22 + .56 * k, 2.92, .46, para(r(a + '  ', 11.5, BLEU, b=True), r(b, 10.5, SOMBRE)), ancre='m')
fleche(s, 3.75, 2.07, .50, .38)
sh = carte(s, 4.35, 1.67, 1.70, 1.15, VERT); remplir(sh.text_frame, [para(r('Regression model', 12.5, 'FFFFFF', b=True)), para(r('one per group of wells', 10.5, 'FFFFFF'))], 'c', 'm')
fleche(s, 6.15, 2.07, .50, .38)
sh = carte(s, 6.75, 1.52, 2.65, 1.45, ORANGE); remplir(sh.text_frame, [para(r('WHP', 24, 'FFFFFF', b=True)), para(r('wellhead pressure (psig)', 11, 'FFFFFF'))], 'c', 'm')
for k, (g, p_) in enumerate([('9,469', 'daily records'), ('5 wells', 'W01 to W05'), ('1986 – 1996', '29 columns per day')]):
    texte(s, 3.95 + 1.83 * k, 3.38, 1.75, .50, para(r(g, 22, BLEU, b=True)), 'c', 'm'); texte(s, 3.95 + 1.83 * k, 3.88, 1.75, .32, para(r(p_, 10.5, GRIS)), 'c')
bloc_titre(s, .60, 3.52, 3.15, .88, 'Why predict WHP?', 'A virtual sensor when the gauge fails, and a witness to tell a drifting gauge from a changing well.', T_VERT, VERT)

# ================================================================ 4. Explorer
s = diapo('Explore first: the five wells do not look alike', 0, ('So what?', 'One model for all wells, or a random split, would both be wrong here. Clean first, then think per well.'),
          'Monthly median of the raw WHP for each well. Each well sits at its own level, from about 160 to about 390 psi, and the level moves over the years. '
          'W02 only has nine months of history. W03 changes installation in August 1993 and W01 loses its pump discharge gauge in October 1991.')
COUL = dict(W01=ORANGE, W02=SOMBRE, W03=BLEU_CLAIR, W04=VERT, W05=BLEU)
nuage(s, .45, 1.20, 5.60, 3.00, [dict(nom=w, points=D['serie_whp'][w], couleur=COUL[w], taille=4) for w in sorted(D['serie_whp'])], x_min=1986, x_max=1997, x_pas=1, x_fmt='0', y_min=0, y_max=700, y_pas=100, y_titre='WHP (psig)', nom='WHP by well')
texte(s, .60, 4.18, 5.40, .26, para(r('Monthly median of the raw wellhead pressure, one dot per month and per well', 10, GRIS, i=True)))
B_ = D['brut']['puits']
FAITS = [('Each well has its own level', f"Median WHP from {B_['W03']['whp_mediane']:.0f} psi (W03) to {B_['W04']['whp_mediane']:.0f} psi (W04)", T_BLEU, BLEU),
         ('Regimes change over time', 'W03 changes installation in August 1993; W04 restarts at another level in July 1989', T_BLEU, BLEU),
         ('Gauges fail', 'W01 loses its pump discharge gauge (Pd) in October 1991', T_ORANGE, ORANGE),
         ('Unequal histories', f"W02: {B_['W02']['lignes']} days only; W03 and W04: {B_['W03']['lignes']:,} each", T_GRIS, GRIS)]
for k, (t, d, f, c) in enumerate(FAITS):
    bloc_titre(s, 6.25, 1.22 + .80 * k, 3.15, .70, t, d, f, c)

# ================================================================ 5. Nettoyer
tot = D['brut']['lignes']; gard = D['gardees']
s = diapo(f'From raw to clean: {gard:,} of {tot:,} days kept', 1, ('Does cleaning flatter the score?', f"No: on the raw, uncleaned days of B the future-regime error is {psi(12.0, 'B')}, vs {psi(11.3, 'B')}."),
          'We remove 864 days, 9.1 percent. Every removed day has a physical reason and is logged with its rule. Three rules flag disturbed days from the pump current and the pump discharge pressure, without looking at the target. '
          'Impossible sensor values are blanked but the day is kept. Check: when the model predicts the raw days anyway, the error barely moves, so the cleaning does not flatter the result.')
COURT = ['No WHP reading', 'Pump stopped or disturbed*', 'W03 after its new installation', 'Pump discharge off its norm', 'Pd gauge down (B, C)', 'Other']
vals = [v for _, v in D['filtres']]
texte(s, .60, 1.20, 5.40, .28, para(r('Days removed, by reason ', 11, BLEU, b=True), r(f'({tot - gard} days, {100 * (tot - gard) / tot:.1f}{NB}%)', 10.5, GRIS)))
barres(s, .45, 1.45, 5.60, 2.55, COURT[::-1], [('Days removed', vals[::-1])], [BLEU], etiquettes={0: [f'{v}' for v in vals[::-1]]}, maxi=350, nom='Days removed by rule')
texte(s, .60, 4.02, 5.40, .40, para(r('* stopped, running partially, or the day before or after a shutdown. Eleven rules in all, with fixed thresholds.', 10, GRIS, i=True)))
bloc_titre(s, 6.25, 1.22, 3.15, .98, 'A physical reason, written down', 'Each removed day is logged with the rule that removed it. Nothing is dropped “because it looks odd”.', T_VERT, VERT)
bloc_titre(s, 6.25, 2.30, 3.15, .98, 'Rules do not look at the target', 'Disturbed days are flagged from the pump current and Pd. Only 7 days are removed because of WHP itself.', T_BLEU, BLEU)
bloc_titre(s, 6.25, 3.38, 3.15, .98, 'Blank, do not invent', 'An impossible value (a 400 Hz pump frequency) is blanked and the day is kept. No gap is filled in the dataset.', T_ORANGE, ORANGE)

# ================================================================ 6. Physique
s = diapo('Physics first: pressures enter as differences', 2, ('So what?', 'The model only has to learn a small physical quantity; the rest of WHP is measured.'),
          'Follow the fluid: pump intake, pump discharge, wellhead, flowline. Instead of predicting WHP directly, the model predicts the pressure lost in the tubing column, Pd minus WHP: fluid weight plus friction. '
          'Then WHP is Pd minus the prediction. Three reasons: each well carries a constant offset that cancels in a difference; the column loss varies much less than WHP; and on a probe model the future-regime error is almost halved.')
NOEUDS = [('Pi', 'pump intake'), ('Pd', 'pump discharge'), ('WHP', 'wellhead: the target'), ('FLP', 'flowline')]
for k, (a, b) in enumerate(NOEUDS):
    sh = carte(s, .60 + 2.45 * k, 1.24, 1.45, .62, ORANGE if a == 'WHP' else T_BLEU, contour=None if a == 'WHP' else BLEU)
    remplir(sh.text_frame, [para(r(a, 14, 'FFFFFF' if a == 'WHP' else BLEU, b=True)), para(r(b, 10, 'FFFFFF' if a == 'WHP' else SOMBRE))], 'c', 'm')
    if k < 3: fleche(s, 2.13 + 2.45 * k, 1.45, .84, .20)
LIENS = [('The pump adds', 'Pd − Pi', 'an input', T_BLEU2, BLEU), ('Column loss', 'Pd − WHP', 'what the model predicts (B, C)', T_ORANGE, ORANGE), ('Choke loss', 'WHP − FLP', 'the target on W01 (no Pd)', T_BLEU2, BLEU)]
for k, (t, f, d, fond, c) in enumerate(LIENS):
    carte_texte(s, 1.52 + 2.45 * k, 1.98, 2.06, .66, [para(r(t + ': ', 10.5, SOMBRE), r(f, 11.5, c, b=True)), para(r(d, 10, GRIS))], fond, align='c', ancre='m', dx=.05, dy=.03)
STATS = [('35 – 135 psi', 'offset added to each well’s pressures: it cancels in a difference'), ('37 → 14 psi', 'spread (standard deviation) on W02: WHP vs column loss. On W05: 107 → 25 psi'),
         ('47.9 → 25.1 psi', f"future-regime error of a probe model once it predicts the column loss ({pc(47.9, 'CINQ')} → {pc(25.1, 'CINQ')})")]
for k, (g, d) in enumerate(STATS):
    x = .60 + 2.985 * k; carte(s, x, 2.80, 2.83, 1.02, T_BLEU)
    texte(s, x + .08, 2.82, 2.67, .42, para(r(g, 19, BLEU, b=True)), 'c', 'm'); texte(s, x + .10, 3.24, 2.63, .56, para(r(d, 10, SOMBRE)), 'c')
texte(s, .60, 3.90, 8.80, .52, para(r('Inputs: ', 10.5, BLEU, b=True), r('Pd − FLP, Pd − Pi, Pi − FLP, water cut (BSW), choke opening; plus pump frequency and liquid rate where they help. '
      'A constant level per well and installation is removed first, learnt on the training days only.', 10.5, SOMBRE)), ancre='m')

# ================================================================ 7. Trois modèles
s = diapo('Three models for five wells', 2, ('Next question:', 'does each well really gain from its group? Look at the RMSE well by well.'),
          'Model A is W01 alone: its Pd gauge is dead, so it predicts the choke loss. Model B groups W02, W03 and W05 and predicts the column loss. Model C is W04 alone, with pump frequency and rate added. '
          'This was decided on trials with two fixed probe models, a linear regression and boosted trees, comparing from one to five models.')
texte(s, .60, 1.20, 8.80, .30, para(r('Decided on trials, not on intuition: ', 11, BLEU, b=True), r('every way of grouping was scored with two fixed probe models (a linear regression, boosted trees).', 11, SOMBRE)), ancre='m')
n = D['n']; tt = lambda g: n[g]['train'] + n[g]['val'] + n[g]['test']
GROUPES = [('A', 'W01 alone', ORANGE, T_ORANGE, 'WHP − FLP (choke loss)', '5: Pi − FLP, BSW, Choke, Freq, Rate', 'A', 'Its Pd gauge has been dead since October 1991: no column loss to predict.'),
           ('B', 'W02 + W03 + W05', BLEU, T_BLEU, 'Pd − WHP (column loss)', '5: Pd − FLP, Pd − Pi, Pi − FLP, BSW, Choke', 'B', 'Grouping costs nothing measurable, and W03 gains from it.'),
           ('C', 'W04 alone', VERT, T_VERT, 'Pd − WHP (column loss)', '7: the five of B, plus Freq and Rate', 'C', 'Merged with the others, its error more than triples.')]
for k, (lettre, puits, c, fond, cible, entrees, g, pourquoi) in enumerate(GROUPES):
    x = .60 + 2.985 * k; carte(s, x, 1.60, 2.83, 2.80, fond); pastille(s, x + .14, 1.72, .40, lettre, c, 14)
    texte(s, x + .64, 1.70, 2.10, .44, para(r(puits, 14, SOMBRE, b=True)), ancre='m')
    lig = lambda a, b: para(r(a + '  ', 10, GRIS, b=True), r(b, 10.5, SOMBRE), apres=5)
    texte(s, x + .12, 2.16, 2.60, .44, para(r(f'{tt(g):,}', 22, c, b=True), r('  days kept', 11, GRIS)), ancre='m')
    texte(s, x + .12, 2.60, 2.60, .26, para(r(f"{n[g]['train']:,} train · {n[g]['val']} validation · {n[g]['test']} test", 10, GRIS)), ancre='m')
    texte(s, x + .12, 2.94, 2.60, 1.42, [lig('TARGET', cible), lig('INPUTS', entrees), para(r('WHY  ', 10, c, b=True), r(pourquoi, 10.5, SOMBRE))])

# ================================================================ 8. Les regroupements ont-ils du sens ?
RG = D['regroupements']['avant']
s = diapo('Does the grouping make sense? RMSE per well and overall', 2, ('Honest limits:', 'the gap to one model per well is not established (its interval contains 0), and W02 has only 75 scored days.'),
          'This is the check that the grouping holds, read in RMSE, well by well and overall, with the retained model itself. In the future regime the retained grouping has the lowest overall RMSE of the fifteen possible groupings. '
          'W03 is the well that gains: 53 psi alone, 33 in the group. W04 must stay apart: merged with the others its RMSE goes from 31 to 111 psi. W01 cannot share the column-loss target at all.')
texte(s, .60, 1.20, 8.80, .28, para(r('RMSE in psi (% of the four wells’ median WHP, 302 psi) ', 11, BLEU, b=True), r('· Huber · future regime (walk-forward) · overall = all days pooled', 10.5, GRIS)), ancre='m')
ec = lambda e: '—' if e == [0, 0, 0] else f'{sg(e[0])} [{sg(e[1])}; {sg(e[2])}]'
lignes = [['Way of grouping', 'W02', 'W03', 'W04', 'W05', 'Overall', f'Gap to retained [95{NB}%{NB}CI]']] + [[x['nom']] + [court(x[w], 'Q') for w in ('W02', 'W03', 'W04', 'W05', 'tous')] + [ec(x['ecart'])] for x in RG]
tableau(s, .60, 1.52, [2.42, .93, .95, .98, .93, 1.00, 1.59], lignes, h_ligne=.32, sz=10, fonds={1: T_VERT}, gras={(1, 0), (1, 5), (2, 5), (3, 5)}, nom='RMSE by grouping')
r_ = {x['nom'][:3]: x for x in RG}; rr, un, tous = RG[0], RG[1], RG[2]
bloc_titre(s, .60, 2.96, 2.83, 1.44, 'Best of the 15 possible groupings', f"in the future regime, for the three models tried (Huber, ridge, boosted trees). Overall: {psi(rr['tous'], 'Q')}, vs {psi(un['tous'], 'Q')} with one model per well.", T_VERT, VERT)
bloc_titre(s, 3.585, 2.96, 2.83, 1.44, 'W03 gains, W04 must stay apart', f"W03 alone: {psi(un['W03'], 'Q')}; in its group: {psi(rr['W03'], 'Q')}. W04 merged with the others: {psi(tous['W04'], 'Q')}, an established loss.", T_BLEU, BLEU)
bloc_titre(s, 6.57, 2.96, 2.83, 1.44, 'And W01?', f"No Pd, so it can only share the target WHP − FLP. Learnt with the four others, known regime: from {psi(D['w01']['test'][0], 'A')} to {psi(D['w01']['test'][1], 'A')}.", T_ORANGE, ORANGE)

# ================================================================ 9. Un test honnête
P_ = D['predites']; hk = D['hasard_knn']
s = diapo('A fair test: two questions, two scores', 3, ('The score we announce:', 'strict walk-forward. Baseline to beat: a constant per well and installation, i.e. no model.'),
          'Two different questions. Known regime: inside each 200-day window we train on the first 70 percent, tune on 15 and test on 15. Future regime: we walk forward, and at each round we refit and retune on the past only, then predict the next 200 days. '
          'Why not a random split: neighbouring days look alike, so a nearest-neighbour model looks far better than it is. Why not a single chronological cut: 96 percent of test days would be outside the training range.')
texte(s, .60, 1.20, 4.20, .30, para(r('Known regime ', 12, BLEU, b=True), r('rolling 200-day windows, 70 / 15 / 15', 10.5, GRIS)), ancre='m')
for k in range(3):
    x = .60 + 1.42 * k; bloc(s, x, 1.60, .90, .44, BLEU, 'Train'); ordre = [(VERT, 'Val.'), (ORANGE, 'Test')][::(1 if k % 2 == 0 else -1)]
    bloc(s, x + .92, 1.60, .21, .44, ordre[0][0]); bloc(s, x + 1.15, 1.60, .21, .44, ordre[1][0])
texte(s, .60, 2.10, 4.25, .26, para(r('■ ', 10, BLEU), r('train   ', 10, GRIS), r('■ ', 10, VERT), r('validation   ', 10, GRIS), r('■ ', 10, ORANGE), r('test   ·   one block = one 200-day window', 10, GRIS)))
texte(s, .60, 2.44, 4.25, .86, [para(r('Tune on validation; open the test once.', 10.5, SOMBRE), apres=3), para(r('Answers: ', 10.5, BLEU, b=True), r('how accurate is the model in regimes it has already seen?', 10.5, SOMBRE))])
texte(s, 5.15, 1.20, 4.25, .30, para(r('Future regime ', 12, ORANGE, b=True), r('strict walk-forward', 10.5, GRIS)), ancre='m')
for k in range(4):
    y = 1.58 + .235 * k; w = .85 + .72 * k; bloc(s, 5.15, y, w, .18, BLEU, rayon=.3); bloc(s, 5.15 + w + .03, y, .70, .18, ORANGE, rayon=.3)
    texte(s, 5.15 + w + .78, y - .035, .80, .25, para(r(f'round {k + 1}', 9.5, GRIS)), ancre='m')
texte(s, 5.15, 2.52, 4.25, .26, para(r('■ ', 10, BLEU), r('past: fit and tune   ', 10, GRIS), r('■ ', 10, ORANGE), r('next 200 days: predict', 10, GRIS)))
texte(s, 5.15, 2.80, 4.25, .56, [para(r('Answers: ', 10.5, ORANGE, b=True), r('how accurate once the well has changed?', 10.5, SOMBRE), apres=3), para(r(f"{P_['A']:,} / {P_['B']:,} / {P_['C']:,} days scored (W01 / B / W04)", 10.5, GRIS))])
bloc_titre(s, .60, 3.44, 4.30, .98, 'Why not a random split?', f"Neighbouring days look alike. k-NN on B: {psi(hk['B'][0], 'B')} on random days, {psi(hk['B'][1], 'B')} on blocks. On W04: {psi(hk['C'][0], 'C')} vs {psi(hk['C'][1], 'C')}.", T_BLEU2, BLEU, sz=10)
bloc_titre(s, 5.10, 3.44, 4.30, .98, 'Why not a single chronological cut?', '96 % of test days would have an input outside the training range (5 % with rolling windows): it would only measure extrapolation.', T_BLEU2, BLEU, sz=10)

# ================================================================ 10. Quinze candidats, réglés de la même façon
s = diapo('Fifteen candidates, tuned the same way', 4, ('Fair comparison:', 'same days, same protocol and same tuning effort for every model.'),
          'Fifteen models in four families, from a plain linear regression to a neural network, plus two baselines with no model. Each model has a short grid of hyperparameters; every combination is tried, 110 trials per grouping, '
          'and scored on validation. Example: Huber on B. Its threshold epsilon barely matters, its penalty alpha does. In the strict walk-forward the whole search is redone at every round.')
fleche(s, .60, 1.20, 8.80, .28, GRILLE); texte(s, .72, 1.20, 3.5, .28, para(r('simple · interpretable', 10, GRIS, b=True)), ancre='m'); texte(s, 5.55, 1.20, 3.45, .28, para(r('flexible · black box', 10, GRIS, b=True)), 'r', 'm')
FAM = [('Linear (6)', 'Linear regression, Ridge, Elastic Net, Huber (robust), Polynomial (degree 2), Additive splines'), ('Neighbours & kernels (3)', 'k-nearest neighbours, SVR (RBF kernel), Gaussian process'),
       ('Trees (5)', 'Decision tree, Random forest, Extra-Trees, Gradient boosting, Histogram gradient boosting'), ('Neural network (1)', 'Multi-layer perceptron. Plus 2 baselines with no model: a constant per well, the nearest known day')]
for k, (t, d) in enumerate(FAM):
    bloc_titre(s, .60 + 2.23 * k, 1.56, 2.11, 1.20, t, d, T_BLEU2, BLEU, sz=10)
texte(s, .60, 2.86, 4.30, .28, para(r('Hyperparameters: a short grid, chosen on validation', 11.5, BLEU, b=True)), ancre='m')
PAS = [f"A short grid per model, every combination tried: {D['essais']} trials per grouping", 'Each trial learns on the training days and is scored on validation (MAE)', 'The best is kept, the test is read once. In strict walk-forward the search is redone at every round']
for k, t in enumerate(PAS):
    pastille(s, .60, 3.20 + .41 * k, .28, k + 1, sz=10); texte(s, .96, 3.15 + .41 * k, 3.95, .40, para(r(t, 10.5, SOMBRE)), ancre='m')
G = {(float(x['reglages'].split(',')[0].split(':')[1]), float(x['reglages'].split(':')[2])): x for x in D['grille']}
texte(s, 5.10, 2.86, 4.30, .28, para(r('Huber on B: validation MAE, psi ', 11.5, BLEU, b=True), r('(% of median WHP)', 10, GRIS)), ancre='m')
cel = lambda e, a: f"{G[(e, a)]['mae']:.2f} ({pc(G[(e, a)]['mae'], 'B')})" + ('  kept' if G[(e, a)]['retenu'] else '')
tableau(s, 5.10, 3.16, [.95, 1.25, 1.05, 1.05], [['', 'α = 0.001', 'α = 1', 'α = 100'], ['ε = 1.35'] + [cel(1.35, a) for a in (.001, 1, 100)], ['ε = 2.0'] + [cel(2.0, a) for a in (.001, 1, 100)]], h_ligne=.30, sz=10,
        gras={(2, 1), (1, 0), (2, 0)}, nom='Huber grid on B')
texte(s, 5.10, 4.08, 4.30, .34, para(r('The threshold ε barely matters; the penalty α does.', 10, GRIS, i=True)))

# ================================================================ 11. Régime connu
tri = sorted(D['modeles']['B'], key=lambda m: m['mae_test'])
best = {g: min([m for m in D['modeles'][g] if m['cle'] != 'constante'], key=lambda m: m['mae_test']) for g in 'ABC'}
s = diapo('Known regime: flexible models win', 4, ('If we stopped here', 'we would ship a neural network or a tree ensemble. But what happens when the well changes regime?'),
          'On the test days of the rolling split, the flexible models are the most accurate: a neural network on B, a decision tree on W01, Extra-Trees on W04, all between 1 and 2.5 percent of the median WHP. '
          'Huber, a linear model, is only in the middle of the table. Every model beats the no-model baseline by far.')
texte(s, .60, 1.20, 5.50, .26, para(r('Test MAE on B (W02, W03, W05), psi ', 11, BLEU, b=True), r('– lower is better', 10.5, GRIS)))
coul = [ORANGE if m['cle'] == 'huber' else GRIS_CLAIR if m['cle'] == 'constante' else BLEU for m in tri][::-1]
barres(s, .45, 1.42, 5.70, 3.02, [m['nom'] for m in tri][::-1], [('Test MAE', [m['mae_test'] for m in tri][::-1])], [coul], ecart=35, etiquettes={0: [court(m['mae_test'], 'B') for m in tri][::-1]}, maxi=32, nom='Test MAE on B', sz=9)
for k, (g, nom) in enumerate([('A', 'W01'), ('B', 'B'), ('C', 'W04')]):
    y = 1.22 + .74 * k; carte(s, 6.35, y, 3.05, .66, T_VERT)
    texte(s, 6.45, y, .70, .66, para(r(nom, 13, VERT, b=True)), ancre='m'); texte(s, 7.10, y, 2.25, .66, [para(r(best[g]['nom'], 11, SOMBRE, b=True)), para(r(psi(best[g]['mae_test'], g), 11, SOMBRE))], ancre='m')
bloc_titre(s, 6.35, 3.46, 3.05, .96, 'Huber is only mid-table', f"{psi(M['A']['huber']['mae_test'], 'A')} on W01, {psi(M['B']['huber']['mae_test'], 'B')} on B, {psi(M['C']['huber']['mae_test'], 'C')} on W04 (orange bar).", T_ORANGE, ORANGE, sz=10)

# ================================================================ 12. Régime à venir
choix = ['huber', 'ridge', 'knn', 'extra', 'mlp', 'gbm', 'constante']; mb = [M['B'][c] for c in choix]; su = D['surapprentissage']['modeles']
s = diapo('Future regime: the ranking flips', 4, ('Regime memory, not noise:', 'a simple linear model carries over; on W01 nothing clearly beats the constant.'),
          'Same models, now scored in strict walk-forward. The flexible models lose their lead and Huber comes first on the three groupings: about 10 psi on B, 23 on W04, 20 on W01. '
          'We checked overfitting five ways. It is not noise: validation and test agree and a shuffled target gives nothing. It is memory of known regimes: remove the training days within 60 days and the error of the tree ensemble is multiplied by four, while Huber does not move.')
texte(s, .60, 1.20, 5.50, .26, para(r('MAE on B, psi: known regime vs future regime ', 11, BLEU, b=True), r('(strict walk-forward)', 10.5, GRIS)))
barres(s, .45, 1.42, 5.70, 3.02, [m['nom'] for m in mb][::-1], [('Future regime (strict walk-forward)', [m['mae_strict'] for m in mb][::-1]), ('Known regime (test)', [m['mae_test'] for m in mb][::-1])], [BLEU, BLEU_CLAIR], ecart=55, legende=True,
       etiquettes={0: [court(m['mae_strict'], 'B') for m in mb][::-1], 1: [court(m['mae_test'], 'B') for m in mb][::-1]}, maxi=36, nom='Known vs future regime on B')
h = {g: M[g]['huber']['mae_strict'] for g in 'ABC'}; c0 = {g: M[g]['constante']['mae_strict'] for g in 'ABC'}
carte_texte(s, 6.35, 1.22, 3.05, 1.24, [para(r('Huber first on all three (MAE)', 11.5, BLEU, b=True), r('  vs no model', 10, GRIS), apres=2)] +
            [para(r(f'{nom_}{NB} ', 10.5, SOMBRE, b=True), r(psi(h[g], g), 10.5, SOMBRE, b=True), r(f'  vs {psi(c0[g], g)}', 10, GRIS), apres=1) for g, nom_ in (('A', 'W01'), ('B', 'B'), ('C', 'W04'))], T_BLEU)
bloc_titre(s, 6.35, 2.54, 3.05, .82, 'Not noise…', f"Validation and test agree; with a shuffled target the error is {psi(su['Huber (robust)'][5], 'B')}.", T_VERT, VERT, sz=10)
bloc_titre(s, 6.35, 3.44, 3.05, .98, '…but memory of known regimes', f"No training day within 60 days: Extra-Trees goes from {psi(su['Extra-Trees'][2], 'B')} to {psi(su['Extra-Trees'][3], 'B')}; Huber stays at {psi(su['Huber (robust)'][3], 'B')}.", T_ORANGE, ORANGE, sz=10)

# ================================================================ 13. Le modèle retenu, sur quatre critères
H = D['huber']
s = diapo('The retained model: Huber, judged on four criteria', 4, ('Why Huber:', 'linear (weights you can read), robust (one bad reading weighs little), first in MAE when the regime changes.'),
          'MAE, RMSE, R squared and adjusted R squared for the retained model, well by well, in strict walk-forward. On B we show both conventions: each well weighing the same, about 10 psi, and all days pooled, about 14 psi, because W03 has many more days than W02. '
          'With RMSE, which punishes large errors, Huber stays first on B but is second on W01 and fifth on W04; none of these gaps is established. The adjusted R squared follows R squared to the third decimal because we have hundreds of days for about ten columns.')
texte(s, .60, 1.20, 5.80, .26, para(r('Huber, strict walk-forward ', 11, BLEU, b=True), r('· errors in psi (% of the grouping’s median WHP)', 10.5, GRIS)))
f3 = lambda v: '—' if v is None else f'{v:.3f}'
lignes = [['Scope', 'Days', 'MAE', 'RMSE', 'R²', 'Adj. R²']] + [[x['nom'], f"{x['n']:,}", court(x['mae'], x['g']), court(x['rmse'], x['g']), f3(x['r2']), f3(x['r2a'])] for x in H]
tableau(s, .60, 1.48, [2.02, .55, 1.08, 1.08, .50, .62], lignes, h_ligne=.295, sz=10, fonds={5: T_BLEU, 6: T_BLEU}, gras={(i, 3) for i in range(1, 8)}, nom='Huber by well')
texte(s, .60, 3.88, 5.85, .56, para(r('Adjusted R² = 1 − (1 − R²)(n − 1) / (n − p − 1), with p the columns given to the model (7, 8 and 11). A well’s R² only counts that well’s own variations.', 10, GRIS, i=True)))
a_, c_ = M['A'], M['C']
bloc_titre(s, 6.60, 1.22, 2.80, 1.22, 'RMSE reshuffles the podium', f"First on B. Second on W01: {psi(a_['huber']['rmse_strict'], 'A')} vs {psi(a_['poly2']['rmse_strict'], 'A')}. Fifth on W04: {psi(c_['huber']['rmse_strict'], 'C')} vs {psi(c_['ridge']['rmse_strict'], 'C')} for Ridge. No gap is established.", T_ORANGE, ORANGE, sz=10)
bloc_titre(s, 6.60, 2.52, 2.80, .96, 'Adjusted R² ≈ R²', f"Hundreds of days for about ten columns. It only drops where days are few: W02 test, {D['w02_test']['n']} days, {D['w02_test']['r2']:.3f} → {D['w02_test']['r2a']:.3f}.", T_BLEU, BLEU, sz=10)
bloc_titre(s, 6.60, 3.56, 2.80, .86, 'A few very bad days', 'RMSE is 1.6 to 1.9 times MAE (1.25 if errors were Gaussian). W03 is the hard well.', T_GRIS, GRIS, sz=10)

# ================================================================ 14. Les résidus
R_ = D['residus']['B']
s = diapo('Checking the residuals: what we may and may not claim', 4, ('Useful model, non-textbook errors:', 'hence a robust loss, block bootstrap, and no Gaussian interval.'),
          'The three classical assumptions on the residuals are all rejected. The variance is not constant, the errors are strongly correlated from one day to the next, and the tails are heavy: on the QQ-plot both ends leave the line. '
          'Consequence: we do not use Gaussian confidence or prediction intervals. Our intervals come from observed quantiles and from drawing whole 200-day windows at random, which respects the serial correlation.')
texte(s, .60, 1.20, 2.85, .28, para(r('Three assumptions, three rejections', 11.5, BLEU, b=True)), ancre='m')
HYP = [('Constant variance ✗', 'it changes over time and with the inputs: 4 tests out of 5 reject'), ('Independent errors ✗', f"today’s error announces tomorrow’s: lag-1 autocorrelation {R_['rho1']:.2f}"),
       ('Gaussian errors ✗', f"heavy tails: kurtosis {R_['kurtosis']:.1f} (3 for a Gaussian), {R_['part_2s']:.1f} % of days beyond 2σ (4.6 % expected)")]
for k, (t, d) in enumerate(HYP):
    y = 1.56 + .70 * k; pastille(s, .60, y + .04, .30, k + 1, sz=10.5); texte(s, .98, y - .04, 2.50, .68, [para(r(t, 11, SOMBRE, b=True)), para(r(d, 10, GRIS))])
bloc_titre(s, .60, 3.66, 2.85, .76, 'So: no Gaussian intervals', 'Ours come from observed quantiles and from whole 200-day windows drawn at random.', T_ORANGE, ORANGE, sz=10)
nuage(s, 3.50, 1.20, 3.00, 2.85, [dict(nom='Residuals', points=D['nuage'], couleur=BLEU_CLAIR, taille=3), dict(nom='Mean by class of predicted WHP', points=D['moyenne_par_classe'], couleur=VERT, taille=0, trait=2)],
      legende=False, x_titre='Predicted WHP (psig)', y_titre='Residual (psi)', y_min=-150, y_max=150, y_pas=50, x_min=0, x_max=700, x_pas=100, nom='Residuals vs predicted')
texte(s, 3.55, 4.05, 2.95, .40, para(r('Residuals vs predicted on B (350 days drawn at random); green: mean by class', 10, GRIS, i=True)))
lim = max(abs(D['qq'][0][0]), abs(D['qq'][-1][0]))
nuage(s, 6.50, 1.20, 2.95, 2.85, [dict(nom='Residuals', points=D['qq'], couleur=BLEU, taille=3), dict(nom='Gaussian', points=[[-4, -4], [4, 4]], couleur=ORANGE, taille=0, trait=1.5)],
      legende=False, x_titre='Theoretical quantiles N(0,1)', y_titre='Standardised residuals', x_min=-4, x_max=4, x_pas=2, y_min=-8, y_max=8, y_pas=2, nom='QQ plot')
texte(s, 6.55, 4.05, 2.90, .40, para(r('QQ-plot: on the line in the middle, both tails far off', 10, GRIS, i=True)))

# ================================================================ 15. À quoi sert le modèle
PA = D['panne']; i7, i28, i100 = (PA['B']['jours'].index(j) for j in (7, 28, 100)); det = [d for d in D['detection'] if d['temoin'] == 'Huber' and '5 psi' in d['panne']][0]
s = diapo('What the model is for: the day the gauge fails', 5, ('Honest answer:', 'on B and W01 a simple physical rule does as well. The model earns its place on W04, and when no recent reading exists.'),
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

# ================================================================ 16. Pièges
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

# ================================================================ 17. Limites et suites
hb = [x for x in H if x['nom'].startswith('B overall')]; w3 = [x for x in H if x['nom'] == 'W03'][0]
s = diapo('Limits and next steps', 5, ('Kept simple on purpose:', 'no stacking, no blending. One readable model per grouping.'),
          'What we do not claim. On W01 the model is barely better than a constant, so without a recent reading W01 is not reliably predicted. The headline 10 psi on B gives each well the same weight; pooled over days it is 14. '
          'Disturbed days cannot be predicted and should raise an alarm instead. And we have one dataset and one history; Huber was chosen after seeing these results, so it should be confirmed on new wells.')
L1 = [('W01 is not really predicted: ', f"{psi(h['A'], 'A')} with Huber, {psi(c0['A'], 'A')} with no model."),
      ('The headline on B depends on the weighting: ', f"{psi(hb[1]['mae'], 'B')} with each well weighing the same, {psi(hb[0]['mae'], 'B')} with all days pooled."),
      ('W03 is the hard well; W02 is too short: ', f"RMSE {psi(w3['rmse'], 'B')} on W03; 75 scored days on W02."),
      ('Disturbed days are not predictable: ', f"{psi(50.4, 'B')} on B when the pump discharge is off its norm. Flag them."),
      ('One dataset, one history (1986 – 1996): ', 'and Huber was chosen after seeing these results.')]
carte(s, .60, 1.22, 5.05, 3.20, T_ORANGE, rayon=.04); texte(s, .74, 1.30, 4.77, .34, para(r('What we do not claim', 13, ORANGE, b=True)), ancre='m')
texte(s, .74, 1.70, 4.77, 2.68, [para(r(a, 11, SOMBRE, b=True), r(b, 11, SOMBRE), apres=8) for a, b in L1])
L2 = ['Raise an alarm on disturbed days instead of predicting them', 'Re-anchor on the last valid reading; retrain when each 200-day window closes', 'Revisit the inputs: Pi, Freq or Rate on W01; drive current on B', 'Test on wells the model has never seen']
carte(s, 5.80, 1.22, 3.60, 3.20, T_VERT, rayon=.04); texte(s, 5.94, 1.30, 3.32, .34, para(r('Next steps', 13, VERT, b=True)), ancre='m')
for k, t in enumerate(L2):
    pastille(s, 5.96, 1.84 + .64 * k, .30, k + 1, VERT, 10.5); texte(s, 6.36, 1.74 + .64 * k, 2.94, .50, para(r(t, 11, SOMBRE)), ancre='m')

# ================================================================ 18. Points clés
s = prs.slides.add_slide(L_CLES); sans_corps(s); numero(s)
CLES = [('Data first: ', f'{tot:,} raw days, {gard:,} kept; every removal has a physical rule'), ('Physics before algorithms: ', 'predict a pressure loss, not the pressure'),
        ('Judge on the future regime: ', 'strict walk-forward, never a random split'), ('Simple wins when the well changes: ', f"Huber, {psi(h['B'], 'B')} on B, {psi(h['C'], 'C')} on W04, {psi(h['A'], 'A')} on W01"),
        ('Say what is not established: ', 'W01, W02, and where a physical rule does as well as the model')]
for k, (a, b) in enumerate(CLES):
    y = 1.32 + .60 * k; pastille(s, .60, y + .08, .36, k + 1, sz=12); texte(s, 1.10, y, 4.25, .54, para(r(a, 11.5, SOMBRE, b=True), r(b, 11.5, SOMBRE)), ancre='m')
texte(s, .60, 4.42, 4.60, .40, para(r('Thank you – questions?', 14, BLEU, b=True)), ancre='m')
image(s, os.path.join(ICI, 'film_cinq.jpg'), 5.55, 1.32, w=3.85, nom='Five wells', alt='The five wells and the gathering facility as rendered in the project’s 3D film, at dusk')
texte(s, 5.55, 2.95, 3.85, .26, para(r('Our five wells in the project’s 3D film (invented scenery)', 10, GRIS, i=True)))
carte(s, 5.55, 3.28, 3.85, 1.56, T_BLEU); texte(s, 5.67, 3.32, 3.61, .30, para(r('To go further', 12, BLEU, b=True)), ancre='m')
texte(s, 5.67, 3.62, 3.61, 1.20, [para(r('Dashboard, every figure: ', 10.5, SOMBRE, b=True), r('claude.ai/artifact/1tWVqQBNnq6HDAXTzgLQpU', 10.5, BLEU, lien='https://claude.ai/artifact/1tWVqQBNnq6HDAXTzgLQpU'), apres=3),
      para(r('3D film of the project: ', 10.5, SOMBRE, b=True), r('claude.ai/artifact/XMtHkWWLBDCmJDCwNtSRxw', 10.5, BLEU, lien='https://claude.ai/artifact/XMtHkWWLBDCmJDCwNtSRxw'), apres=3),
      para(r('Code and data: ', 10.5, SOMBRE, b=True), r('github.com/armineba/ESM-Machine-learning', 10.5, BLEU, lien='https://github.com/armineba/ESM-Machine-learning'), r(', branch DATA', 10.5, SOMBRE))])
notes(s, 'Five points to remember. Data first, physics before algorithms, judge on the future regime, simple wins when the well changes, and say what is not established. The dashboard has every figure behind these slides.')

prs.save(SORTIE); print('écrit :', SORTIE, len(prs.slides), 'diapositives')
