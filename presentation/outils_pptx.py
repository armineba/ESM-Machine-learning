"""Briques du PowerPoint : ouvrir le modèle sans ses diapositives, puis cartes, textes, pastilles, graphiques natifs et tableaux
dans le style du modèle (Calibri, bleu 006EB9, cartes arrondies sans contour)."""
import copy, os
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE, MSO_CONNECTOR
from pptx.enum.dml import MSO_LINE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR, MSO_AUTO_SIZE
from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION, XL_LABEL_POSITION, XL_MARKER_STYLE, XL_TICK_LABEL_POSITION, XL_TICK_MARK
from pptx.chart.data import CategoryChartData, XyChartData
from pptx.oxml.ns import qn
from lxml import etree

BLEU, SOMBRE, GRIS, VERT, ORANGE, ROUGE = '006EB9', '243746', '595959', '7AA300', 'E87722', 'C0392B'
BLEU_CLAIR, GRIS_CLAIR, GRILLE, FLECHE = '9CC3E6', 'A6A6A6', 'D9D9D9', 'BFBFBF'
T_BLEU, T_BLEU2, T_GRIS, T_VERT, T_ORANGE, T_ROUGE = 'E6F1F8', 'F2F7FB', 'F3F3F3', 'EEF5DC', 'FDEFE3', 'FBE9E7'
POLICE = 'Calibri'
rgb = lambda h: RGBColor.from_string(h)
NB = ' '                                        # espace insécable : un nombre ne quitte pas son unité


ICI = os.path.dirname(os.path.abspath(__file__))


def modele_vide(chemin=None):
    chemin = chemin or os.path.join(ICI, 'modele.pptx')            # le modèle de l'école, à déposer ici (non versé au dépôt)
    p = Presentation(chemin); ids = p.slides._sldIdLst
    for sld in list(ids):
        p.part.drop_rel(sld.rId); ids.remove(sld)
    return p


# ---------------------------------------------------------------- texte
def r(texte, sz=11, c=SOMBRE, b=False, i=False, lien=None):
    return dict(t=texte, sz=sz, c=c, b=b, i=i, lien=lien)


def para(*runs, align=None, apres=0, avant=0):
    return dict(runs=list(runs), align=align, apres=apres, avant=avant)


ALIGN = dict(l=PP_ALIGN.LEFT, c=PP_ALIGN.CENTER, r=PP_ALIGN.RIGHT)
ANCRE = dict(t=MSO_ANCHOR.TOP, m=MSO_ANCHOR.MIDDLE, b=MSO_ANCHOR.BOTTOM)


def remplir(tf, paras, align='l', ancre='t', marge=36576):
    tf.word_wrap = True; tf.auto_size = MSO_AUTO_SIZE.NONE; tf.vertical_anchor = ANCRE[ancre]
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = Emu(marge)
    if isinstance(paras, (str, dict)):
        paras = [paras]
    for k, pa in enumerate(paras):
        if isinstance(pa, str):
            pa = para(r(pa))
        elif 'runs' not in pa:
            pa = para(pa)
        p = tf.paragraphs[0] if k == 0 else tf.add_paragraph()
        p.alignment = ALIGN[pa['align'] or align]
        if pa['apres']: p.space_after = Pt(pa['apres'])
        if pa['avant']: p.space_before = Pt(pa['avant'])
        for ru in pa['runs']:
            x = p.add_run(); x.text = ru['t']; f = x.font; f.name = POLICE; f.size = Pt(ru['sz']); f.bold = ru['b']; f.italic = ru['i']; f.color.rgb = rgb(ru['c'])
            if ru['lien']: x.hyperlink.address = ru['lien']


def texte(s, x, y, w, h, paras, align='l', ancre='t', nom=None):
    tb = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h)); remplir(tb.text_frame, paras, align, ancre)
    if nom: tb.name = nom
    return tb


# ---------------------------------------------------------------- formes
def forme(s, genre, x, y, w, h, fond, contour=None, nom=None):
    sh = s.shapes.add_shape(genre, Inches(x), Inches(y), Inches(w), Inches(h))
    st = sh._element.find(qn('p:style'))                    # comme dans le modèle : aucune référence au thème, donc ni ombre ni contour hérités
    if st is not None: sh._element.remove(st)
    if fond is None: sh.fill.background()
    else: sh.fill.solid(); sh.fill.fore_color.rgb = rgb(fond)
    if contour: sh.line.color.rgb = rgb(contour); sh.line.width = Pt(1)
    else: sh.line.fill.background()
    if nom: sh.name = nom
    return sh


def carte(s, x, y, w, h, fond=T_BLEU, contour=None, rayon=.08, nom=None):
    sh = forme(s, MSO_SHAPE.ROUNDED_RECTANGLE, x, y, w, h, fond, contour, nom); sh.adjustments[0] = rayon
    return sh


def carte_texte(s, x, y, w, h, paras, fond=T_BLEU, contour=None, align='l', ancre='t', dx=.10, dy=.06, nom=None):
    carte(s, x, y, w, h, fond, contour, nom=nom)
    return texte(s, x + dx, y + dy, w - 2 * dx, h - 2 * dy, paras, align, ancre)


def pastille(s, x, y, d, libelle, fond=BLEU, sz=11):
    sh = forme(s, MSO_SHAPE.OVAL, x, y, d, d, fond); remplir(sh.text_frame, para(r(str(libelle), sz, 'FFFFFF', b=True)), 'c', 'm', marge=0)
    return sh


def fleche(s, x, y, w, h, fond=FLECHE, genre=MSO_SHAPE.RIGHT_ARROW):
    return forme(s, genre, x, y, w, h, fond)


def bloc(s, x, y, w, h, fond, libelle=None, sz=10.5, c='FFFFFF', b=True, rayon=.12):
    """Petit bloc plein avec un mot au milieu (barres apprentissage / validation / test)."""
    sh = carte(s, x, y, w, h, fond, rayon=rayon)
    if libelle: remplir(sh.text_frame, para(r(libelle, sz, c, b=b)), 'c', 'm', marge=0)
    return sh


def image(s, chemin, x, y, w=None, h=None, nom=None, alt=None):
    pic = s.shapes.add_picture(chemin, Inches(x), Inches(y), Inches(w) if w else None, Inches(h) if h else None)
    if nom: pic.name = nom
    if alt: pic._element.xpath('./p:nvPicPr/p:cNvPr')[0].set('descr', alt)
    return pic


def trait(s, x1, y1, x2, y2, couleur=GRIS, ep=1.0, tirets=False, nom=None):
    """Un trait droit (repère, ligne de rappel), sans style de thème."""
    cx = s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    st = cx._element.find(qn('p:style'))
    if st is not None: cx._element.remove(st)
    cx.line.color.rgb = rgb(couleur); cx.line.width = Pt(ep)
    if tirets: cx.line.dash_style = MSO_LINE.DASH
    if nom: cx.name = nom
    return cx


def point(s, x, y, d=.13, fond=BLEU, contour='FFFFFF', nom=None):
    """Un repère rond posé sur une image, centré sur (x, y)."""
    sh = forme(s, MSO_SHAPE.OVAL, x - d / 2, y - d / 2, d, d, fond, contour, nom); sh.line.width = Pt(1.25)
    return sh


# ---------------------------------------------------------------- graphiques natifs
def habiller(chart, legende=True, sz=10):
    chart.font.size = Pt(sz); chart.font.name = POLICE; chart.font.color.rgb = rgb(GRIS); chart.has_title = False
    chart.has_legend = bool(legende)
    if legende:
        chart.legend.position = XL_LEGEND_POSITION.TOP; chart.legend.include_in_layout = False; chart.legend.font.size = Pt(sz); chart.legend.font.color.rgb = rgb(GRIS)
    return chart


def axe(ax, titre=None, grille=False, mini=None, maxi=None, pas=None, fmt=None, visible=True, sz=10):
    ax.has_major_gridlines = bool(grille); ax.has_minor_gridlines = False
    if grille:
        ax.major_gridlines.format.line.color.rgb = rgb(GRILLE); ax.major_gridlines.format.line.width = Pt(.5)
    ax.format.line.color.rgb = rgb(FLECHE); ax.format.line.width = Pt(.75)
    ax.tick_labels.font.size = Pt(sz); ax.tick_labels.font.color.rgb = rgb(GRIS); ax.tick_labels.font.name = POLICE
    if mini is not None: ax.minimum_scale = mini
    if maxi is not None: ax.maximum_scale = maxi
    if pas is not None: ax.major_unit = pas
    if fmt: ax.tick_labels.number_format = fmt; ax.tick_labels.number_format_is_linked = False
    ax.visible = visible
    if titre:
        ax.has_title = True; tf = ax.axis_title.text_frame; tf.text = titre; f = tf.paragraphs[0].runs[0].font; f.size = Pt(sz); f.bold = False; f.color.rgb = rgb(GRIS); f.name = POLICE
    return ax


def barres(s, x, y, w, h, categories, series, couleurs, horizontal=True, ecart=45, etiquettes=None, legende=False, axe_valeurs=None, nom=None, sz=10, maxi=None, mini=0, pas=None, fmt=None, recouvrement=-8):
    """series : [(nom, valeurs)] ; etiquettes : {indice de série: [textes]} pour écrire « 10.4 (3.8 %) » au bout de chaque barre."""
    cd = CategoryChartData(); cd.categories = categories
    for n, v in series: cd.add_series(n, v)
    gf = s.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED if horizontal else XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(x), Inches(y), Inches(w), Inches(h), cd); ch = habiller(gf.chart, legende, sz)
    if nom: gf.name = nom
    pl = ch.plots[0]; pl.gap_width = ecart; pl.overlap = recouvrement if len(series) > 1 else 0; pl.vary_by_categories = False
    for k, se in enumerate(pl.series):
        col = couleurs[k]
        if isinstance(col, str):
            se.format.fill.solid(); se.format.fill.fore_color.rgb = rgb(col)
        else:
            se.format.fill.solid(); se.format.fill.fore_color.rgb = rgb(col[0])
            for i, c in enumerate(col):
                pt = se.points[i]; pt.format.fill.solid(); pt.format.fill.fore_color.rgb = rgb(c)
        se.format.line.fill.background(); se.invert_if_negative = False
        if etiquettes and k in etiquettes:
            for i, t in enumerate(etiquettes[k]):
                dl = se.points[i].data_label; dl.position = XL_LABEL_POSITION.OUTSIDE_END; tf = dl.text_frame; tf.text = t; tf.word_wrap = False
                f = tf.paragraphs[0].runs[0].font; f.size = Pt(sz); f.color.rgb = rgb(SOMBRE); f.name = POLICE
    axe(ch.category_axis, sz=sz); ch.category_axis.format.line.color.rgb = rgb(FLECHE)
    ca = ch.category_axis._element; sk = etree.Element(qn('c:tickLblSkip')); sk.set('val', '1'); apres = ca.find(qn('c:noMultiLvlLbl'))      # une étiquette par barre, sans en sauter
    (apres.addprevious(sk) if apres is not None else ca.append(sk))
    axe(ch.value_axis, titre=axe_valeurs, grille=True, mini=mini, maxi=maxi, pas=pas, fmt=fmt, sz=sz); ch.value_axis.format.line.fill.background()
    if mini is not None and mini < 0: ch.category_axis.tick_label_position = XL_TICK_LABEL_POSITION.LOW      # les noms restent en bas quand une barre descend sous zéro
    return ch


def lignes(s, x, y, w, h, categories, series, legende=True, x_titre=None, y_titre=None, y_min=None, y_max=None, y_pas=None, y_fmt=None, axe_y=True, grille=True, etiquettes=None, dessous=(), noms_en_bas=False, dates=None, nom=None, sz=10):
    """Courbes sur des catégories. series : [dict(nom, valeurs (None = trou), couleur, trait=2, taille=5 ou 0, tirets=False)] ; etiquettes : {indice de série: [textes ou None]} ;
    dessous : rangs des points dont l'étiquette passe sous le point ; noms_en_bas : les catégories restent au pied du graphique quand l'axe descend sous zéro ;
    dates : format des graduations (« mmm ») quand les catégories sont des dates, une graduation par mois ; trait=0 : des points sans trait."""
    cd = CategoryChartData(); cd.categories = categories
    for se in series: cd.add_series(se['nom'], se['valeurs'])
    gf = s.shapes.add_chart(XL_CHART_TYPE.LINE_MARKERS, Inches(x), Inches(y), Inches(w), Inches(h), cd); ch = habiller(gf.chart, legende, sz)
    if nom: gf.name = nom
    for k, (se, o) in enumerate(zip(ch.plots[0].series, series)):
        col = rgb(o['couleur']); se.smooth = False
        if o.get('trait', 2): se.format.line.color.rgb = col; se.format.line.width = Pt(o.get('trait', 2))
        else: se.format.line.fill.background()
        if o.get('tirets'): se.format.line.dash_style = MSO_LINE.DASH
        if o.get('taille', 5):
            se.marker.style = XL_MARKER_STYLE.CIRCLE; se.marker.size = o.get('taille', 5); se.marker.format.fill.solid(); se.marker.format.fill.fore_color.rgb = col; se.marker.format.line.fill.background()
        else:
            se.marker.style = XL_MARKER_STYLE.NONE
        if etiquettes and k in etiquettes:
            for i, t in enumerate(etiquettes[k]):
                if t is None: continue
                dl = se.points[i].data_label; dl.position = XL_LABEL_POSITION.BELOW if i in dessous else XL_LABEL_POSITION.ABOVE; tf = dl.text_frame; tf.text = t; tf.word_wrap = False
                f = tf.paragraphs[0].runs[0].font; f.size = Pt(sz); f.color.rgb = rgb(SOMBRE); f.name = POLICE
    ax = axe(ch.category_axis, x_titre, sz=sz); ay = axe(ch.value_axis, y_titre, grille, y_min, y_max, y_pas, y_fmt, visible=axe_y, sz=sz); ay.format.line.fill.background()
    if noms_en_bas: ax.tick_label_position = XL_TICK_LABEL_POSITION.LOW; ax.major_tick_mark = XL_TICK_MARK.NONE
    if dates:
        ax.tick_labels.number_format = dates; ax.tick_labels.number_format_is_linked = False; el = ax._element; base = el.find(qn('c:baseTimeUnit'))
        for balise, v in (('c:majorTimeUnit', 'months'), ('c:majorUnit', '1')):                         # une graduation par mois
            x_ = etree.Element(qn(balise)); x_.set('val', v); base.addnext(x_)
    return ch


COTE = dict(r=XL_LABEL_POSITION.RIGHT, l=XL_LABEL_POSITION.LEFT, t=XL_LABEL_POSITION.ABOVE, b=XL_LABEL_POSITION.BELOW, c=XL_LABEL_POSITION.CENTER)


def nuage(s, x, y, w, h, series, legende=True, x_titre=None, y_titre=None, x_min=None, x_max=None, x_pas=None, y_min=None, y_max=None, y_pas=None, x_fmt=None, y_fmt=None, log_x=False, nom=None, sz=10):
    """series : [dict(nom, points=[[x, y]], couleur, taille=4 ou 0, trait=largeur en points ou 0, tirets=False,
    etiquettes=[texte ou None par point], positions=['r', 'l', 't' ou 'b' par point], gras=False, italique=False, c_etiq=couleur du texte)]"""
    series = sorted(series, key=lambda se: -len(se['points']))          # la plus longue série d'abord : LibreOffice n'affiche pas une série plus courte placée avant une plus longue
    cd = XyChartData()
    for se in series:
        ser = cd.add_series(se['nom'])
        for px, py in se['points']: ser.add_data_point(px, py)
    gf = s.shapes.add_chart(XL_CHART_TYPE.XY_SCATTER, Inches(x), Inches(y), Inches(w), Inches(h), cd); ch = habiller(gf.chart, legende, sz)
    if nom: gf.name = nom
    for se, o in zip(ch.plots[0].series, series):
        col = rgb(o['couleur']); se.smooth = False
        if o.get('trait'):
            se.format.line.color.rgb = col; se.format.line.width = Pt(o['trait'])
            if o.get('tirets'): se.format.line.dash_style = 4          # MSO_LINE.DASH
        else:
            se.format.line.fill.background()
        if o.get('taille', 4):
            se.marker.style = XL_MARKER_STYLE.CIRCLE; se.marker.size = o.get('taille', 4); se.marker.format.fill.solid(); se.marker.format.fill.fore_color.rgb = col; se.marker.format.line.fill.background()
        else:
            se.marker.style = XL_MARKER_STYLE.NONE
        for i, t in enumerate(o.get('etiquettes') or []):                       # un nom à côté de son point
            if not t: continue
            dl = se.points[i].data_label; dl.position = COTE[(o.get('positions') or ['r'] * (i + 1))[i]]; tf = dl.text_frame; tf.text = t; tf.word_wrap = False
            f = tf.paragraphs[0].runs[0].font; f.size = Pt(o.get('sz_etiq', sz)); f.color.rgb = rgb(o.get('c_etiq', SOMBRE)); f.name = POLICE; f.bold = bool(o.get('gras')); f.italic = bool(o.get('italique'))
    ax = axe(ch.category_axis, x_titre, True, x_min, x_max, x_pas, x_fmt, sz=sz); ay = axe(ch.value_axis, y_titre, True, y_min, y_max, y_pas, y_fmt, sz=sz)
    ax.tick_label_position = XL_TICK_LABEL_POSITION.LOW; ay.tick_label_position = XL_TICK_LABEL_POSITION.LOW
    if log_x:
        sc = ax._element.find(qn('c:scaling')); lb = etree.SubElement(sc, qn('c:logBase')); lb.set('val', '10'); sc.remove(lb); sc.insert(0, lb)
    return ch


# ---------------------------------------------------------------- tableaux
def tableau(s, x, y, largeurs, lignes, h_ligne=.30, entete=BLEU, sz=10.5, fonds=None, gras=None, align=None, nom=None):
    """lignes[0] = en-tête. fonds : {n° de ligne: couleur} ; gras : {(ligne, colonne)} ; align : liste par colonne ('l', 'c', 'r')."""
    nl, nc = len(lignes), len(largeurs)
    gf = s.shapes.add_table(nl, nc, Inches(x), Inches(y), Inches(sum(largeurs)), Inches(h_ligne * nl)); tb = gf.table
    if nom: gf.name = nom
    tb.first_row = True; tb.horz_banding = False
    for j, w in enumerate(largeurs): tb.columns[j].width = Inches(w)
    for i in range(nl):
        tb.rows[i].height = Inches(h_ligne)
        for j in range(nc):
            c = tb.cell(i, j); c.fill.solid(); c.fill.fore_color.rgb = rgb(entete if i == 0 else (fonds or {}).get(i, T_BLEU2 if i % 2 else 'FFFFFF'))
            c.margin_left = c.margin_right = Emu(54864); c.margin_top = c.margin_bottom = Emu(18288); c.vertical_anchor = MSO_ANCHOR.MIDDLE
            v = lignes[i][j]; tf = c.text_frame; tf.word_wrap = True; p = tf.paragraphs[0]; p.alignment = ALIGN[(align or ['l'] + ['r'] * (nc - 1))[j]]
            x_ = p.add_run(); x_.text = str(v); f = x_.font; f.name = POLICE; f.size = Pt(sz); f.bold = i == 0 or (gras is not None and (i, j) in gras); f.color.rgb = rgb('FFFFFF' if i == 0 else SOMBRE)
    return tb


def chaleur(s, x, y, noms, colonnes, valeurs, w_nom=2.0, w_cel=.64, h_entete=.30, h_ligne=.34, sz=10.5, pos=BLEU, neg=ORANGE, nom=None):
    """Tableau coloré de corrélations. valeurs[i][j] entre −1 et +1 (None = case vide) ; bleu = positif, orange = négatif,
    d'autant plus soutenu que la valeur est forte ; près de zéro, la case reste presque blanche."""
    nl, nc = len(noms) + 1, len(colonnes) + 1
    gf = s.shapes.add_table(nl, nc, Inches(x), Inches(y), Inches(w_nom + w_cel * len(colonnes)), Inches(h_entete + h_ligne * len(noms))); tb = gf.table
    if nom: gf.name = nom
    tb.first_row = True; tb.horz_banding = False; tb.columns[0].width = Inches(w_nom)
    for j in range(1, nc): tb.columns[j].width = Inches(w_cel)
    melange = lambda c, t: ''.join(f'{round(255 + (int(c[k:k + 2], 16) - 255) * t):02X}' for k in (0, 2, 4))
    canal = lambda u: u / 12.92 if u <= .04045 else ((u + .055) / 1.055) ** 2.4
    lum = lambda c: sum(k_ * canal(int(c[k:k + 2], 16) / 255) for k_, k in zip((.2126, .7152, .0722), (0, 2, 4)))
    contraste = lambda a, b: (max(lum(a), lum(b)) + .05) / (min(lum(a), lum(b)) + .05)
    for i in range(nl):
        tb.rows[i].height = Inches(h_entete if i == 0 else h_ligne)
        for j in range(nc):
            c = tb.cell(i, j); c.fill.solid(); c.margin_left = c.margin_right = Emu(54864); c.margin_top = c.margin_bottom = Emu(18288); c.vertical_anchor = MSO_ANCHOR.MIDDLE
            v = None if i == 0 or j == 0 else valeurs[i - 1][j - 1]; fort = v is not None and abs(v) >= .6
            fond = 'FFFFFF' if v is None else melange(pos if v >= 0 else neg, .08 + .82 * min(1, abs(v))); c.fill.fore_color.rgb = rgb(fond)
            t = colonnes[j - 1] if (i == 0 and j) else noms[i - 1] if (j == 0 and i) else '' if v is None else f'{v:+.2f}'.replace('-', '−')
            tf = c.text_frame; tf.word_wrap = j == 0; p_ = tf.paragraphs[0]; p_.alignment = ALIGN['l' if j == 0 else 'c']
            x_ = p_.add_run(); x_.text = t; f = x_.font; f.name = POLICE; f.size = Pt(sz); f.bold = i == 0 or fort; f.color.rgb = rgb(SOMBRE if i == 0 or j == 0 or contraste(fond, SOMBRE) >= contraste(fond, 'FFFFFF') else 'FFFFFF')
    return tb


# ---------------------------------------------------------------- animation au clic
def groupe(s, nom=None):
    """Un groupe de formes : ce qu'on y pose (carte, pastille, texte) apparaît d'un bloc au clic."""
    g = s.shapes.add_group_shape()
    if nom: g.name = nom
    return g


def animer(s, clics, duree=350):
    """Fait apparaître des formes au clic, en fondu. clics = [[formes du 1er clic], [formes du 2e clic], …] ; hors diaporama
    (vue normale, PDF) tout est visible, c'est l'état final. Effet « Fondu » de PowerPoint, écrit comme PowerPoint l'écrit."""
    P = 'http://schemas.openxmlformats.org/presentationml/2006/main'; n = [2]

    def suivant():
        n[0] += 1; return n[0]

    def effet(forme, premier):
        i1, i2, i3 = suivant(), suivant(), suivant(); sp = forme.shape_id
        return (f'<p:par><p:cTn id="{i1}" presetID="10" presetClass="entr" presetSubtype="0" fill="hold" grpId="0" nodeType="{"clickEffect" if premier else "withEffect"}">'
                f'<p:stCondLst><p:cond delay="0"/></p:stCondLst><p:childTnLst>'
                f'<p:set><p:cBhvr><p:cTn id="{i2}" dur="1" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst></p:cTn><p:tgtEl><p:spTgt spid="{sp}"/></p:tgtEl>'
                f'<p:attrNameLst><p:attrName>style.visibility</p:attrName></p:attrNameLst></p:cBhvr><p:to><p:strVal val="visible"/></p:to></p:set>'
                f'<p:animEffect transition="in" filter="fade"><p:cBhvr><p:cTn id="{i3}" dur="{duree}"/><p:tgtEl><p:spTgt spid="{sp}"/></p:tgtEl></p:cBhvr></p:animEffect>'
                f'</p:childTnLst></p:cTn></p:par>')

    pas = ''
    for formes in clics:
        i1, i2 = suivant(), suivant()
        pas += (f'<p:par><p:cTn id="{i1}" fill="hold"><p:stCondLst><p:cond delay="indefinite"/></p:stCondLst><p:childTnLst>'
                f'<p:par><p:cTn id="{i2}" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst><p:childTnLst>'
                + ''.join(effet(f, k == 0) for k, f in enumerate(formes)) + '</p:childTnLst></p:cTn></p:par></p:childTnLst></p:cTn></p:par>')
    xml = (f'<p:timing xmlns:p="{P}"><p:tnLst><p:par><p:cTn id="1" dur="indefinite" restart="never" nodeType="tmRoot"><p:childTnLst>'
           f'<p:seq concurrent="1" nextAc="seek"><p:cTn id="2" dur="indefinite" nodeType="mainSeq"><p:childTnLst>{pas}</p:childTnLst></p:cTn>'
           f'<p:prevCondLst><p:cond evt="onPrev" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:prevCondLst>'
           f'<p:nextCondLst><p:cond evt="onNext" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:nextCondLst></p:seq>'
           f'</p:childTnLst></p:cTn></p:par></p:tnLst></p:timing>')
    sld = s._element
    for vieux in sld.findall(qn('p:timing')): sld.remove(vieux)
    t = etree.fromstring(xml); ext = sld.find(qn('p:extLst'))
    (ext.addprevious(t) if ext is not None else sld.append(t))
    return t


# ---------------------------------------------------------------- diapositives
def sans_corps(s):
    """Retire les espaces réservés de texte que la diapositive n'utilise pas (le modèle les retire aussi)."""
    for ph in list(s.placeholders):
        if ph.placeholder_format.idx not in (0,) and ph.placeholder_format.type is not None and ph.placeholder_format.idx != 12:
            ph._element.getparent().remove(ph._element)


def numero(s):
    """Recopie le numéro de diapositive de la mise en page (python-pptx ne le pose pas)."""
    for ph in s.slide_layout.placeholders:
        if ph.placeholder_format.idx == 12:
            el = copy.deepcopy(ph._element); s.shapes._spTree.append(el); return el


def notes(s, t):
    s.notes_slide.notes_text_frame.text = t
