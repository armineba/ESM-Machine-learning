(function () {
'use strict';
const D = JSON.parse(document.getElementById('donnees').textContent);
const PUITS = D.meta.puits, G = D.regroupement, V = D.variables, PH = D.physique;
const CLE_REF = PUITS.join('|');
const $ = (s, r) => (r || document).querySelector(s);
const nf0 = new Intl.NumberFormat('fr-FR', {maximumFractionDigits: 0});
const nf1 = new Intl.NumberFormat('fr-FR', {minimumFractionDigits: 1, maximumFractionDigits: 1});
const nf2 = new Intl.NumberFormat('fr-FR', {minimumFractionDigits: 2, maximumFractionDigits: 2});
const f0 = x => nf0.format(x), f1 = x => nf1.format(x), f2 = x => nf2.format(x);
const sg = x => (x > 0 ? '+' : x < 0 ? '−' : '') + f1(Math.abs(x));
const sg0 = x => (x > 0 ? '+' : x < 0 ? '−' : '') + f0(Math.abs(x));
const esc = s => String(s).replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
const coul = w => 'var(--w' + (PUITS.indexOf(w) + 1) + ')';
const puce = w => '<span class="puits" style="--c:' + coul(w) + '">' + w + '</span>';
const groupeHtml = g => '<span class="groupe">' + g.map(puce).join('') + '</span>';
const cleG = g => g.join('+');
const SEUIL = 0.5;                               // en dessous de 0,5 psi, un écart ne compte pas
function verdict(d, ic) { return (ic[1] < 0 && d <= -SEUIL) ? 'mieux' : (ic[0] > 0 && d >= SEUIL) ? 'pire' : 'egal'; }
const MOT = {mieux: 'mieux', pire: 'moins bon', egal: 'équivalent'};
const vHtml = (d, ic, mot) => { const v = verdict(d, ic); return '<span class="v ' + v + '">' + sg(d) + (mot === false ? '' : ' ' + MOT[v]) + '</span>'; };
const COURT = {souple: 'souple', rigide: 'rigide'}, SONDES = {souple: 'Sonde souple', rigide: 'Sonde rigide'}, TESTS = {blocs: 'Blocs de 60 j', avant: 'Marche en avant'};

/* ---------- état ---------- */
const etat = {regroupement: CLE_REF, vars: {}, vue: {sonde: 'rigide', test: 'blocs'}, modele: 0, remarques: '', enregistre: null};
try { const s = JSON.parse(localStorage.getItem('arbitrage-esp') || 'null'); if (s && G.partitions[s.regroupement]) { etat.regroupement = s.regroupement; etat.vars = s.vars || {}; etat.remarques = s.remarques || ''; } } catch (e) {}
const garder = () => { try { localStorage.setItem('arbitrage-esp', JSON.stringify({regroupement: etat.regroupement, vars: etat.vars, remarques: etat.remarques})); } catch (e) {} };
const groupes = () => G.partitions[etat.regroupement].groupes;
function choix(k) {
  if (!etat.vars[k]) { const o = V.options[k].conseil; etat.vars[k] = {option: o, liste: V.options[k][o].vars.slice()}; }
  return etat.vars[k];
}
function cleDepuis(affect) {                      // {puits: lettre} -> clé canonique
  const m = {}; PUITS.forEach(w => { (m[affect[w]] = m[affect[w]] || []).push(w); });
  return Object.values(m).sort((a, b) => PUITS.indexOf(a[0]) - PUITS.indexOf(b[0])).map(cleG).join('|');
}

/* ---------- bulle ---------- */
const bulle = $('#bulle');
function montrer(html, e) {
  bulle.innerHTML = html; bulle.style.display = 'block';
  const r = bulle.getBoundingClientRect(); let x = e.clientX + 14, y = e.clientY + 14;
  if (x + r.width > innerWidth - 8) x = e.clientX - r.width - 14;
  if (y + r.height > innerHeight - 8) y = e.clientY - r.height - 14;
  bulle.style.left = Math.max(8, x) + 'px'; bulle.style.top = Math.max(8, y) + 'px';
}
const cacher = () => { bulle.style.display = 'none'; };

/* ---------- en-tête ---------- */
function rendreFaits() {
  $('#faits').innerHTML = '<li><b>' + f0(D.meta.n_analyse) + '</b> journées analysées</li><li><b>5</b> puits, de 1986 à 1996</li>' +
    '<li>cible : <b>WHP</b>, pression en tête de puits</li><li>les chiffres viennent de sondes de comparaison, pas du modèle final</li>';
}

/* ---------- figure 1 : profil de pression ---------- */
function rendreCascade() {
  const Y = v => 150 - v / 2800 * 138, X = [22, 64, 106, 150], NOMS = ['Pi', 'Pd', 'WHP', 'Ligne'];
  const LONG = ['Entrée de pompe', 'Sortie de pompe', 'Tête de puits', 'Ligne, après la duse'];
  $('#cascade').innerHTML = PUITS.map(w => {
    const c = PH.puits[w].cascade, v = [c.pi, c.pd, c.whp, c.flp], y = v.map(Y);
    let s = '<svg viewBox="0 0 180 172" role="img" aria-label="Profil de pression médian de ' + w + '">';
    [1000, 2000].forEach(g => { s += '<line class="grille" x1="8" x2="172" y1="' + Y(g) + '" y2="' + Y(g) + '"/>'; });
    s += '<line class="base" x1="8" x2="172" y1="' + Y(0) + '" y2="' + Y(0) + '"/>';
    s += '<path d="M' + X[0] + ',' + y[0] + 'L' + X[1] + ',' + y[1] + '" fill="none" stroke="var(--ink-3)" stroke-width="1.5"/>';
    s += '<path d="M' + X[2] + ',' + y[2] + 'L' + X[3] + ',' + y[3] + '" fill="none" stroke="var(--ink-3)" stroke-width="1.5"/>';
    s += '<path d="M' + X[1] + ',' + y[1] + 'L' + X[2] + ',' + y[2] + '" fill="none" stroke="' + coul(w) + '" stroke-width="3" stroke-linecap="round"/>';
    v.forEach((val, i) => {
      const fort = i === 1 || i === 2;
      s += '<circle cx="' + X[i] + '" cy="' + y[i] + '" r="5" fill="' + (fort ? coul(w) : 'var(--surface)') + '" stroke="' + (fort ? 'var(--surface)' : 'var(--ink-2)') + '" stroke-width="2"/>';
      s += i === 2 ? '<text class="val" x="' + (X[i] + 8) + '" y="' + (y[i] - 7) + '">' + f0(val) + '</text>' : '<text class="val" x="' + X[i] + '" y="' + (y[i] - 10) + '" text-anchor="' + (i === 3 ? 'start' : 'middle') + '">' + f0(val) + '</text>';
      s += '<text x="' + X[i] + '" y="168" text-anchor="middle">' + NOMS[i] + '</text>';
      s += '<circle cx="' + X[i] + '" cy="' + y[i] + '" r="14" fill="transparent" data-b="<b>' + f0(val) + ' psi</b><div class=t>' + w + ' · ' + LONG[i] + ' (' + NOMS[i] + ')</div>"/>';
    });
    s += '</svg>';
    return '<figure>' + puce(w) + '<div class="col">colonne <b class="num">' + f0(PH.puits[w].colonne) + '</b> psi</div>' + s + '</figure>';
  }).join('');
  $('#cascade-note').textContent = 'Médianes en psi. La pompe ajoute de la pression (Pi → Pd), la colonne en reprend l’essentiel (Pd → WHP, trait épais), la duse le reste (WHP → ligne). ' +
    'Pour W01, médianes des ' + PH.puits.W01.pd_valide + ' % de journées où la jauge Pd est valide.';
}

/* ---------- figure 2 : séries ---------- */
function rendreSeries() {
  const W = 960, g = 92, dr = 14, hR = 84, gap = 14, haut = 4, bas = 22, yMin = -260, yMax = 640;
  const H = haut + PUITS.length * (hR + gap) - gap + bas;
  const S = {}; let t0 = Infinity, t1 = -Infinity;
  PUITS.forEach(w => { const s = PH.series[w]; S[w] = s.t.map((d, i) => ({t: Date.parse(d), d: d, whp: s.whp[i], col: s.col[i], ex: s.excl[i]})); t0 = Math.min(t0, S[w][0].t); t1 = Math.max(t1, S[w][S[w].length - 1].t); });
  const x = t => g + (t - t0) / (t1 - t0) * (W - g - dr);
  const top = r => haut + r * (hR + gap);
  const y = (v, r) => top(r) + (yMax - v) / (yMax - yMin) * hR;
  let s = '<svg viewBox="0 0 ' + W + ' ' + H + '" role="img" aria-label="WHP et colonne de chaque puits au cours du temps, en écart à leur médiane">';
  for (let an = 1987; an <= 1996; an++) { const xa = x(Date.UTC(an, 0, 1)); s += '<line class="grille" x1="' + xa + '" x2="' + xa + '" y1="' + haut + '" y2="' + (H - bas) + '"/><text x="' + xa + '" y="' + (H - 6) + '" text-anchor="middle">' + an + '</text>'; }
  PUITS.forEach((w, r) => {
    const P = PH.puits[w], pts = S[w];
    s += '<clipPath id="clip' + r + '"><rect x="' + g + '" y="' + top(r) + '" width="' + (W - g - dr) + '" height="' + hR + '"/></clipPath>';
    const ex = pts.filter(p => p.ex);
    if (ex.length) {
      const xa = x(ex[0].t) - 3, xb = x(pts[pts.length - 1].t) + 3;
      s += '<rect x="' + xa + '" y="' + top(r) + '" width="' + (xb - xa) + '" height="' + hR + '" fill="var(--bg)"/><line x1="' + xa + '" x2="' + xa + '" y1="' + top(r) + '" y2="' + (top(r) + hR) + '" stroke="var(--ink-2)" stroke-width="1"/>' +
        '<text x="' + (xa - 6) + '" y="' + (top(r) + 11) + '" text-anchor="end">autre installation, mise de côté</text>';
    }
    [0, 300, 600].forEach(v => { s += '<line class="' + (v ? 'grille' : 'base') + '" x1="' + g + '" x2="' + (W - dr) + '" y1="' + y(v, r) + '" y2="' + y(v, r) + '"/><text x="' + (g - 6) + '" y="' + (y(v, r) + 4) + '" text-anchor="end">' + (v ? '+' + v : '0') + '</text>'; });
    s += '<circle cx="6" cy="' + (y(0, r) - 4) + '" r="4.5" fill="' + coul(w) + '"/><text class="val" x="16" y="' + y(0, r) + '" style="font-weight:600;font-size:13px">' + w + '</text>';
    const chemin = (cle, med) => { let d = '', prec = null; pts.forEach(p => { if (p[cle] == null) { prec = null; return; } const cmd = (prec && p.t - prec.t < 46 * 864e5) ? 'L' : 'M'; d += cmd + x(p.t).toFixed(1) + ',' + y(Math.max(yMin, Math.min(yMax, p[cle] - med)), r).toFixed(1); prec = p; }); return d; };
    s += '<g clip-path="url(#clip' + r + ')"><path d="' + chemin('whp', P.whp_med) + '" fill="none" stroke="var(--ink-3)" stroke-width="1.5" stroke-linejoin="round"/>' +
      '<path d="' + chemin('col', P.colonne) + '" fill="none" stroke="' + coul(w) + '" stroke-width="2.25" stroke-linejoin="round"/></g>';
  });
  s += '<line id="reticule" x1="0" x2="0" y1="' + haut + '" y2="' + (H - bas) + '" stroke="var(--ink-2)" stroke-width="1" style="display:none"/>';
  s += '<rect id="capteur" x="' + g + '" y="' + haut + '" width="' + (W - g - dr) + '" height="' + (H - bas - haut) + '" fill="transparent"/></svg>';
  const boite = $('#series'); boite.innerHTML = s;
  const svg = $('svg', boite), ret = $('#reticule', boite);
  $('#capteur', boite).addEventListener('pointermove', e => {
    const r = svg.getBoundingClientRect(), xs = (e.clientX - r.left) / r.width * W, t = t0 + (xs - g) / (W - g - dr) * (t1 - t0);
    ret.setAttribute('x1', xs); ret.setAttribute('x2', xs); ret.style.display = '';
    let h = '<div class="t">' + new Date(t).toLocaleDateString('fr-FR', {month: 'long', year: 'numeric', timeZone: 'UTC'}) + '</div>', n = 0;
    PUITS.forEach(w => {
      let best = null; S[w].forEach(p => { if (!best || Math.abs(p.t - t) < Math.abs(best.t - t)) best = p; });
      if (best && Math.abs(best.t - t) < 21 * 864e5) { n++; h += '<div class="l"><span><i style="--c:' + coul(w) + '"></i>' + w + '</span><span>WHP <b>' + f0(best.whp) + '</b> · colonne <b>' + (best.col == null ? '—' : f0(best.col)) + '</b></span></div>'; }
    });
    if (n) montrer(h, e); else cacher();
  });
  $('#capteur', boite).addEventListener('pointerleave', () => { ret.style.display = 'none'; cacher(); });
  const p = PH.puits;
  $('#series-texte').innerHTML = 'L’écart-type de la colonne est de ' + f0(p.W02.et_colonne) + ' psi sur W02 et ' + f0(p.W05.et_colonne) + ' psi sur W05, contre ' + f0(p.W02.et_whp) + ' et ' + f0(p.W05.et_whp) +
    ' psi pour leur WHP. Sur W03 et W04 elle dérive lentement avec la part d’eau. Sur W01 la jauge Pd tombe en panne en octobre 1991 : la colonne n’y est connue que ' + p.W01.pd_valide + ' % du temps.';
}

/* ---------- fiche physique ---------- */
function regime(P) {
  const a = P.suit_pompe >= 50, b = P.suit_ligne >= 50;
  return a && b ? 'pilotée par la pompe, et par la ligne' : a ? 'pilotée par la pompe' : b ? 'pilotée par la ligne' : 'ni l’une ni l’autre : colonne qui dérive';
}
function rendreFiche() {
  const mx = Math.max.apply(null, PUITS.map(w => PH.puits[w].colonne));
  const gain = v => v > 0 ? '<span class="barre" style="width:' + Math.round(v * 0.36) + 'px"></span>' + v + ' %' : '<span class="muet">non (' + sg0(v) + ' %)</span>';
  let h = '<thead><tr><th>Puits</th><th class="n">Journées</th><th>Colonne<br>médiane (psi)</th><th class="n">Écart-type (psi)<br>colonne / WHP</th><th>Suit la<br>pompe</th><th>Suit la<br>ligne</th><th class="n">Effet de l’eau<br>(psi par point)</th><th style="min-width:160px">La WHP est…</th></tr></thead><tbody>';
  PUITS.forEach(w => {
    const P = PH.puits[w];
    h += '<tr><td>' + puce(w) + '</td><td class="n">' + f0(P.n) + '</td><td class="num" style="white-space:nowrap"><span class="barre" style="width:' + Math.round(P.colonne / mx * 48) + 'px;background:' + coul(w) + '"></span>' + f0(P.colonne) + '</td>' +
      '<td class="n">' + f0(P.et_colonne) + ' / ' + f0(P.et_whp) + '</td><td class="num" style="white-space:nowrap">' + gain(P.suit_pompe) + '</td><td class="num" style="white-space:nowrap">' + gain(P.suit_ligne) + '</td><td class="n">' + f1(P.loi_eau) + '</td><td class="regime">' + regime(P) + '</td></tr>';
  });
  $('#fiche').innerHTML = h + '</tbody>';
  const mae = PUITS.map(w => PH.puits[w].loi_mae);
  $('#fiche-note').textContent = 'Suit la pompe : part de l’erreur d’une prévision constante que supprime la règle « WHP = Pd − constante ». Suit la ligne : même mesure pour « WHP = pression de ligne + constante ». Écarts-types mesurés sur les journées où Pd est valide. Effet de l’eau : pente b de la loi colonne = a + b × BSW + c × débit², ajustée par puits ; avec ses trois termes, cette loi reproduit la colonne à ' +
    f0(Math.min.apply(null, mae)) + '–' + f0(Math.max.apply(null, mae)) + ' psi près selon le puits.';
}

/* ---------- constats ---------- */
function rendreConstats() {
  const p = PH.puits, c = PH.sans_constante, ev = PH.evenements[0], ev4 = PH.evenements[1];
  const cols = PUITS.map(w => p[w].colonne), ref = G.partitions[CLE_REF];
  const pompe = ['W02', 'W03', 'W05'].map(w => p[w].suit_pompe);
  $('#constats').innerHTML =
    '<div><h4>Chaque puits a sa constante</h4><p>La colonne médiane va de <b>' + f0(Math.min.apply(null, cols)) + ' à ' + f0(Math.max.apply(null, cols)) + ' psi</b> selon le puits. Un modèle commun doit donc retirer une constante par puits. Vérification sur un modèle commun W01 + W05 : sans ce retrait, l’erreur sur W05 passe de ' +
      f1(c.avec.mae) + ' à ' + f1(c.sans.mae) + ' psi, avec ' + c.sans.plus_de_100 + ' journées à plus de 100 psi d’écart (la sonde les range avec l’autre puits).</p></div>' +
    '<div><h4>Trois régimes</h4><p><b>W02, W03 et W05 suivent la pompe</b> : la règle « WHP = Pd − constante » supprime ' + Math.min.apply(null, pompe) + ' à ' + Math.max.apply(null, pompe) + ' % de l’erreur. <b>W01 suit la ligne</b> (' + p.W01.suit_ligne +
      ' %) : la WHP y reste à ' + p.W01.duse + ' psi de la pression de ligne. <b>W04 ne suit bien ni l’une ni l’autre</b> (' + p.W04.suit_pompe + ' et ' + p.W04.suit_ligne + ' %) : sa colonne s’alourdit de ' + f1(p.W04.loi_eau) +
      ' psi par point d’eau, et sa part d’eau va de ' + p.W04.bsw_p5 + ' à ' + p.W04.bsw_p95 + ' %.</p></div>' +
    '<div><h4>W03 change d’installation en août 1993</h4><p>Après l’arrêt du 25 juillet 1993, la colonne de W03 passe de <b>' + f0(ev.colonne_avant) + ' à ' + f0(ev.colonne_apres) + ' psi</b>, de l’ordre de 400 m de fluide en plus, et la température à l’entrée de la pompe de ' +
      f1(ev.ti_avant) + ' à ' + f1(ev.ti_apres) + ' °C. Lecture la plus probable : une pompe posée plus bas. Pour le modèle, c’est un autre puits : ces ' + D.meta.exclus.w03 +
      ' journées sont mises de côté ici, alors que le notebook n’écartait que les 106 dernières. Sur W04, un saut plus petit (' + sg0(ev4.colonne_apres - ev4.colonne_avant) + ' psi en juin 1989, à part d’eau égale) reste à vérifier.</p></div>' +
    '<div><h4>Prédire la colonne plutôt que la WHP</h4><p>Même sonde par arbres, un modèle par puits : l’erreur moyenne passe de <b>' + f1(ref.brute.blocs.macro) + ' à ' + f1(ref.souple.blocs.macro) + ' psi</b> par blocs, et de <b>' +
      f1(ref.brute.avant.macro) + ' à ' + f1(ref.souple.avant.macro) + ' psi</b> en marche avant. La colonne reste dans une plage étroite d’une époque à l’autre ; la WHP, non.</p></div>';
}

/* ---------- matrice des paires ---------- */
function rendreCommandes() {
  const mk = (id, obj, cle) => { $(id).innerHTML = Object.keys(obj).map(k => '<button type="button" data-vue="' + cle + '" data-val="' + k + '" aria-pressed="' + (etat.vue[cle] === k) + '">' + obj[k] + '</button>').join(''); };
  mk('#cmd-sonde', SONDES, 'sonde'); mk('#cmd-test', TESTS, 'test');
}
function paire(a, b) { return [a, b].sort((u, v) => PUITS.indexOf(u) - PUITS.indexOf(v)).join('+'); }
function rendreMatrice() {
  const so = etat.vue.sonde, te = etat.vue.test;
  let h = '<thead><tr><th></th>' + PUITS.map(w => '<th>avec ' + puce(w) + '</th>').join('') + '</tr></thead><tbody>';
  let pire = null; const gratuites = [];
  PUITS.forEach(a => {
    h += '<tr><th>' + puce(a) + '</th>';
    PUITS.forEach(b => {
      if (a === b) { const m = G.sous_ensembles[a][so][te][a].mae; h += '<td class="diag" data-b="<b>' + f1(m) + ' psi</b><div class=t>' + a + ' seul</div>">' + f1(m) + ' <span class="muet">seul</span></td>'; return; }
      const c = G.sous_ensembles[paire(a, b)][so][te][a], v = verdict(c.d, c.ic), al = v === 'egal' ? 0 : Math.min(0.5, 0.12 + Math.abs(c.d) / 40);
      if (v === 'pire' && (!pire || c.d > pire.d)) pire = {a: a, b: b, d: c.d, mae: c.mae};
      h += '<td class="' + (v === 'egal' ? 'flou' : 'sur') + '" style="background:rgba(var(--' + (v === 'mieux' ? 'pos' : 'neg') + '),' + al + ')" data-b="<b>' + sg(c.d) + ' psi</b> · ' + MOT[v] + '<div class=t>' + a + ' avec ' + b + ' : ' + f1(c.mae) + ' psi, contre ' +
        f1(c.mae - c.d) + ' seul. Intervalle à 90 % : ' + sg(c.ic[0]) + ' à ' + sg(c.ic[1]) + '.</div>">' + sg(c.d) + '</td>';
    });
    h += '</tr>';
  });
  for (let i = 0; i < 5; i++) for (let j = i + 1; j < 5; j++) {
    const a = PUITS[i], b = PUITS[j], c = G.sous_ensembles[a + '+' + b][so][te];
    if (verdict(c[a].d, c[a].ic) !== 'pire' && verdict(c[b].d, c[b].ic) !== 'pire') gratuites.push(a + ' + ' + b);
  }
  $('#matrice').innerHTML = h + '</tbody><caption class="note">Variation en psi. Bleu : le puits en ligne y gagne. Rouge : il y perd. Sans couleur : écart dans le bruit du test.</caption>';
  const partout = [];
  for (let i = 0; i < 5; i++) for (let j = i + 1; j < 5; j++) {
    const a = PUITS[i], b = PUITS[j]; let ok = true;
    Object.keys(SONDES).forEach(s => Object.keys(TESTS).forEach(t => { const c = G.sous_ensembles[a + '+' + b][s][t]; if (verdict(c[a].d, c[a].ic) === 'pire' || verdict(c[b].d, c[b].ic) === 'pire') ok = false; }));
    if (ok) partout.push(a + ' + ' + b);
  }
  $('#matrice-lecture').innerHTML = 'Dans cette vue, ' + (gratuites.length ? 'les paires qui ne pénalisent aucun des deux puits sont ' + gratuites.join(', ') + '.' : 'aucune paire n’épargne les deux puits.') +
    (pire ? ' La plus coûteuse : ' + pire.a + ' avec ' + pire.b + ', où l’erreur de ' + pire.a + ' passe de ' + f1(pire.mae - pire.d) + ' à ' + f1(pire.mae) + ' psi.' : '') +
    ' Sur les quatre vues (deux sondes, deux tests), <b>' + (partout.length ? partout.join(', ') + (partout.length > 1 ? ' sont les seules paires' : ' est la seule paire') + ' qui ne coûte jamais rien' : 'aucune paire n’est gratuite partout') + '</b>.';
}
function rendreMethode() {
  const x = D.meta.exclus;
  $('#methode').innerHTML =
    '<p><b>Sonde.</b> Un petit modèle de test, le même pour toutes les options : il sert à comparer, pas à livrer. La sonde souple est une forêt d’arbres boostés (courbes et seuils permis) ; la sonde rigide est une régression linéaire. Toutes deux prédisent la colonne (Pd − WHP) quand la jauge Pd est valide, sinon l’écart à la ligne (WHP − FLP), après retrait d’une constante par puits. Entrées : les sept variables de la chaîne hydraulique.</p>' +
    '<p><b>Tests.</b> Par blocs : on retire des blocs entiers de 60 jours, on apprend sur le reste, on prédit les blocs retirés ; le modèle connaît donc l’époque. En marche avant : on prédit la suite de l’historique sans l’avoir vue, en quatre pas sur la seconde moitié de chaque puits ; c’est le test du sur-apprentissage.</p>' +
    '<p><b>Chiffres.</b> L’erreur est l’écart moyen en psi entre WHP prédite et WHP mesurée, moyenné sur les puits (chaque puits pèse autant). Chaque écart porte un intervalle à 90 %, obtenu en rééchantillonnant des blocs de 30 jours. Un écart est dit meilleur ou moins bon quand cet intervalle exclut zéro et que l’écart dépasse 0,5 psi ; sinon il est équivalent.</p>' +
    '<p><b>Journées.</b> ' + f0(D.meta.n_analyse) + ' sur les ' + f0(D.meta.n_propre) + ' du jeu propre : sont mises de côté ' + x.pics + ' pics isolés de la cible, ' + x.w03 + ' journées de W03 après le changement d’installation et ' + x.flp + ' journées sans pression de ligne. Ce tri est provisoire : le jeu de données final reprendra chaque filtre.</p>';
}

/* ---------- options de regroupement ---------- */
function scoresPartition(cle) {
  const P = G.partitions[cle]; let h = '<div class="scores"><span class="h">Sonde</span><span class="h">Blocs de 60 j</span><span class="h">Marche en avant</span>';
  Object.keys(SONDES).forEach(s => {
    h += '<span class="h">' + COURT[s] + '</span>';
    Object.keys(TESTS).forEach(t => { const c = P[s][t]; h += '<span class="x"><b>' + f1(c.macro) + '</b> psi' + (cle === CLE_REF ? '<span class="v egal">référence</span>' : vHtml(c.d, c.ic)) + '</span>'; });
  });
  return h + '</div>';
}
function optionsG() {
  const p = PH.puits, B = G.partitions['W01|W02+W05|W03|W04'], C = G.partitions['W01|W02+W03+W05|W04'], cW02 = G.sous_ensembles['W02+W03+W05'].rigide.blocs.W02;
  let gainMax = 0; Object.keys(G.partitions).forEach(k => Object.keys(SONDES).forEach(s => Object.keys(TESTS).forEach(t => { gainMax = Math.min(gainMax, G.partitions[k][s][t].d); })));
  return [
    {id: 'A', cle: CLE_REF, titre: 'Un modèle par puits', reco: true,
      pourquoi: ['Référence de tous les tests. Le meilleur des 51 autres regroupements n’y gagne jamais plus de ' + f1(-gainMax) + ' psi.', 'Chaque puits garde sa constante, son régime et ses variables. W01, sans jauge Pd après octobre 1991, ne gêne personne.', 'Une dérive se corrige sur un puits sans toucher aux quatre autres.'],
      limite: '<b>Limite.</b> W02 apprend seul, sur ' + p.W02.n + ' journées et une seule période de marche.'},
    {id: 'B', cle: 'W01|W02+W05|W03|W04', titre: 'W02 adossé à W05',
      pourquoi: ['Seule association qui ne pénalise aucun de ses puits, avec les deux sondes et les deux tests ; un peu meilleure en moyenne en marche avant (' + sg(B.souple.avant.d) + ' et ' + sg(B.rigide.avant.d) + ' psi).',
        'Ce sont les deux puits à la colonne la plus stable (écart-type ' + f0(p.W02.et_colonne) + ' et ' + f0(p.W05.et_colonne) + ' psi), tous deux pilotés par la pompe.', 'W02 profite des sept ans d’historique de W05.'],
      limite: '<b>Limite.</b> W05 pèse neuf fois plus que W02 dans l’apprentissage (' + f0(p.W05.n) + ' journées contre ' + p.W02.n + ') : l’erreur de W02 est à suivre à part. L’avantage disparaît si le modèle prédit la WHP brute au lieu de la colonne (' + sg(B.brute.blocs.d) + ' psi par blocs).'},
    {id: 'C', cle: 'W01|W02+W03+W05|W04', titre: 'Trois familles physiques',
      pourquoi: ['Réunit les trois puits pilotés par la pompe. W01, piloté par la ligne, et W04, dont la colonne dérive, restent seuls.', 'Équivalent aux modèles séparés avec la sonde souple.', 'Trois modèles à construire et à suivre au lieu de cinq.'],
      limite: '<b>Limite.</b> Avec la sonde rigide, coûte ' + sg(C.rigide.blocs.d) + ' psi par blocs et ' + sg(C.rigide.avant.d) + ' psi en marche avant. C’est W02 qui paie : ' + f1(cW02.mae - cW02.d) + ' → ' + f1(cW02.mae) + ' psi.'}
  ];
}
function rendreOptionsG() {
  const ref = G.partitions[CLE_REF], U = G.partitions[PUITS.join('+')];
  $('#options-intro').innerHTML = 'Référence : un modèle par puits, soit ' + f1(ref.souple.blocs.macro) + ' psi par blocs et ' + f1(ref.souple.avant.macro) + ' psi en marche avant avec la sonde souple. Chaque écart se lit par rapport à cette référence. Pour mémoire, un modèle unique pour les cinq puits coûte ' +
    sg(U.souple.blocs.d) + ' et ' + sg(U.souple.avant.d) + ' psi avec la sonde souple, ' + sg(U.rigide.blocs.d) + ' et ' + sg(U.rigide.avant.d) + ' psi avec la sonde rigide.';
  $('#options-g').innerHTML = optionsG().map(o => {
    const P = G.partitions[o.cle];
    return '<div class="option" role="radio" tabindex="0" aria-checked="' + (etat.regroupement === o.cle) + '" data-regroupement="' + o.cle + '">' +
      '<div class="haut"><div class="lettre">Option ' + o.id + ' · ' + P.n + ' modèles</div><div class="tags">' + (o.reco ? '<span class="tag reco">Recommandée</span>' : '') + '<span class="tag choisie">Choisie</span></div></div><h4>' + o.titre + '</h4>' +
      '<div class="groupes">' + P.groupes.map(groupeHtml).join('') + '</div><ul>' + o.pourquoi.map(x => '<li>' + x + '</li>').join('') + '</ul><div class="limite">' + o.limite + '</div>' + scoresPartition(o.cle) + '</div>';
  }).join('');
}
function rendreCompose() {
  const gs = groupes(), L = 'ABCDE';
  $('#compose').innerHTML = PUITS.map(w => {
    const gi = gs.findIndex(g => g.indexOf(w) >= 0);
    return '<div>' + puce(w) + '</div><div class="segments" role="group" aria-label="Modèle de ' + w + '">' + L.split('').map((l, i) => '<button type="button" data-puits="' + w + '" data-lettre="' + l + '" aria-pressed="' + (gi === i) + '">' + l + '</button>').join('') + '</div>';
  }).join('');
}
function rendreDetailG() {
  const cle = etat.regroupement, P = G.partitions[cle], o = optionsG().find(x => x.cle === cle);
  $('#detail-titre').innerHTML = 'Détail par puits du regroupement choisi' + (o ? ' (option ' + o.id + ')' : ' (composé à la main)');
  const cols = []; Object.keys(SONDES).forEach(s => Object.keys(TESTS).forEach(t => cols.push([s, t])));
  let h = '<thead><tr><th>Modèle</th><th>Puits</th>' + cols.map(c => '<th class="n">' + SONDES[c[0]] + '<br>' + TESTS[c[1]].toLowerCase() + '</th>').join('') + '</tr></thead><tbody>';
  P.groupes.forEach((g, gi) => g.forEach((w, i) => {
    h += '<tr>' + (i === 0 ? '<td rowspan="' + g.length + '"><b>' + 'ABCDE'[gi] + '</b>' + (g.length > 1 ? ' <span class="muet">commun</span>' : '') + '</td>' : '') + '<td>' + puce(w) + '</td>' +
      cols.map(c => { const x = G.sous_ensembles[cleG(g)][c[0]][c[1]][w]; return '<td class="n">' + f1(x.mae) + (g.length > 1 ? '<br>' + vHtml(x.d, x.ic, false) : '') + '</td>'; }).join('') + '</tr>';
  }));
  h += '</tbody><tfoot><tr><td colspan="2">Moyenne des cinq puits</td>' + cols.map(c => { const x = P[c[0]][c[1]]; return '<td class="n">' + f1(x.macro) + (cle === CLE_REF ? '' : '<br>' + vHtml(x.d, x.ic)) + '</td>'; }).join('') + '</tr></tfoot>';
  $('#detail-g').innerHTML = h;
  $('#detail-note').textContent = 'Erreur en psi. Sous chaque valeur, l’écart au modèle du puits seul : rond vert, le puits y gagne ; losange rouge, il y perd ; carré gris, équivalent.';
}

/* ---------- variables ---------- */
const FAMILLES = [
  ['Chaîne de pression', ['FLP_psig', 'Pd_psia', 'Pi_psia']], ['Fluide et duse', ['BSW', 'Choke']],
  ['Régime de pompage', ['Freq', 'Rate', 'VSD_amp', 'DH_amp', 'DG_kW', 'WHT_degF']], ['Jauge de fond', ['Ti_degC', 'Tm_degC', 'Vx_G', 'Vy_G']],
  ['Presque constantes', ['Casing_Pr', 'Volt_entree', 'Ct_mA']]];
const NOM = {FLP_psig: 'Pression de ligne, après la duse', Pd_psia: 'Pression à la sortie de la pompe', Pi_psia: 'Pression à l’entrée de la pompe', BSW: 'Part d’eau', Choke: 'Ouverture de la duse (commande)',
  Freq: 'Fréquence de la pompe (commande)', Rate: 'Débit de liquide (test de puits)', VSD_amp: 'Courant du variateur', DH_amp: 'Courant au fond', DG_kW: 'Charge des groupes électrogènes', WHT_degF: 'Température en tête de puits',
  Ti_degC: 'Température à l’entrée de la pompe', Tm_degC: 'Température du moteur', Vx_G: 'Vibrations, axe x', Vy_G: 'Vibrations, axe y', Casing_Pr: 'Pression d’annulaire', Volt_entree: 'Tension d’alimentation', Ct_mA: 'Courant d’instrumentation'};
const IDX = {}; D.meta.sources.forEach((v, i) => { IDX[v] = i; });
function rho(S, u, v) {                            // |ρ| médian dans les puits du modèle
  const xs = S.map(w => V.puits[w].corr[IDX[u]][IDX[v]]).filter(x => x != null).sort((a, b) => a - b);
  if (!xs.length) return null; const m = xs.length >> 1; return xs.length % 2 ? xs[m] : (xs[m - 1] + xs[m]) / 2;
}
function utilite(w, v, t) {                        // gain en psi : positif = la variable aide
  const e = V.puits[w].effets[v], x = e[t]; return e.mode === 'retrait' ? {g: x.d, ic: x.ic} : {g: -x.d, ic: [-x.ic[1], -x.ic[0]]};
}
function avis(v, S, O) {
  const d = w => V.puits[w].dispo[v], sansPd = O.H.vars.indexOf('Pd_psia') < 0;
  switch (v) {
    case 'FLP_psig': { const ut = S.filter(w => ['blocs', 'avant'].some(t => { const u = utilite(w, v, t); return verdict(-u.g, [-u.ic[1], -u.ic[0]]) === 'mieux'; }));
      const w1 = S.indexOf('W01') >= 0, au = ut.filter(w => w !== 'W01');
      return ut.length ? 'Garder. Condition aval de la WHP' + (w1 ? ', indispensable à W01' : '') + (au.length ? (w1 ? ' et' : ',') + ' utile à ' + au.join(', ') : '') + '. Sert de référence à la cible quand Pd manque.' :
        'Peu d’effet sur ' + (S.length > 1 ? 'ces puits' : 'ce puits') + ', dont la WHP suit la pompe. À garder comme référence de la cible les jours où Pd manque.'; }
    case 'Pd_psia': return sansPd ? 'Écartée ici : la jauge est en défaut ' + (100 - d('W01')) + ' % du temps sur W01, et l’ajouter dégrade la sonde.' :
      'Garder : c’est la référence de la cible (WHP = Pd − colonne).' + (S.indexOf('W01') >= 0 ? ' Sur W01, absente ' + (100 - d('W01')) + ' % du temps : le modèle bascule alors sur la pression de ligne.' : '');
    case 'Pi_psia': return 'Garder. Avec Pd, donne la pression ajoutée par la pompe.';
    case 'BSW': return 'Garder. L’eau alourdit la colonne.' + (S.indexOf('W04') >= 0 ? ' C’est la première variable de W04.' : '');
    case 'Choke': return 'Garder. Seule mesure de l’étranglement entre la tête de puits et la ligne.';
    case 'Freq': { const ab = S.filter(w => d(w) < 100).map(w => (100 - d(w)) + ' % du temps sur ' + w);
      return 'À garder pour un modèle rigide, ou si le modèle doit répondre à une consigne. La sonde par arbres s’en passe : l’effet de la fréquence est déjà dans les pressions de pompe.' + (ab.length ? ' Absente ' + ab.join(', ') + '.' : ''); }
    case 'Rate': return 'Valeur de test de puits, reconduite d’un jour à l’autre' + (S.indexOf('W01') >= 0 ? ' (identique à la veille ' + V.puits.W01.fige.Rate + ' % des jours sur W01)' : '') + '. Très liée à la fréquence.' + (S.indexOf('W04') >= 0 ? ' Utile à W04 en marche avant.' : '');
    case 'WHT_degF': return 'Suit la fréquence. Pas de gain régulier.';
    case 'VSD_amp': return 'Suit le débit et la fréquence, et ne manque presque jamais : remplaçante possible de Freq là où elle est absente.';
    case 'DH_amp': return 'Même grandeur que le courant du variateur, vue du fond et moins souvent présente. Écarter.';
    case 'DG_kW': return 'Décrit le site, pas le puits. Écarter.';
    case 'Ti_degC': return 'Presque constante dans une installation : elle a signalé le changement de W03. Gain irrégulier d’un puits à l’autre.';
    case 'Tm_degC': return 'Suit la charge du moteur. Gain irrégulier d’un puits à l’autre.';
    case 'Vx_G': case 'Vy_G': return 'Renseigne sur la santé de la pompe, pas sur la pression. Écarter.';
    case 'Casing_Pr': return 'À sa valeur plancher presque tous les jours. Écarter.';
    case 'Volt_entree': return 'Tension du réseau, stable à quelques pour cent. Écarter.';
    case 'Ct_mA': return 'Constante. Écarter.';
  }
  return '';
}
function rendreVarIntro() {
  $('#var-intro').innerHTML = 'Le fichier brut contient 26 mesures en plus de la cible. Huit disparaissent sans perte d’information : <code>DP_psia</code> vaut Pd − Pi à une constante près (doublon exact), les neuf courants et tensions triphasés sont résumés par trois médianes, les deux charges de groupes électrogènes sont additionnées. Restent 18 candidates. Les trois pressions entrent par leurs différences (Pd − FLP, Pd − Pi, Pi − FLP), insensibles à la constante de chaque puits.';
  const m = (u, v) => f2(rho(PUITS, u, v));
  const pd = ['W02', 'W03', 'W04', 'W05'].map(w => utilite(w, 'Pd_psia', 'blocs').g);
  const ti3 = utilite('W03', 'Ti_degC', 'avant').g, ti4 = utilite('W04', 'Ti_degC', 'avant').g;
  let mxBlocs = 0; PUITS.forEach(w => D.meta.sources.forEach(v => { if (D.meta.chaine.indexOf(v) < 0) mxBlocs = Math.max(mxBlocs, Math.abs(V.puits[w].effets[v].blocs.d)); }));
  const cas = PUITS.map(w => V.puits[w].fige.Casing_Pr);
  $('#var-constats').innerHTML =
    '<div><h4>Six variables racontent la même histoire</h4><p>Fréquence, débit, courant du variateur, courant au fond, charge des groupes et température en tête décrivent toutes le <b>régime de pompage</b>. Corrélations médianes dans les puits : courant variateur et courant au fond ' + m('VSD_amp', 'DH_amp') +
      ', fréquence et température en tête ' + m('Freq', 'WHT_degF') + ', fréquence et charge des groupes ' + m('Freq', 'DG_kW') + ', débit et courant variateur ' + m('Rate', 'VSD_amp') + '. En garder six, c’est compter six fois la même information.</p></div>' +
    '<div><h4>La chaîne de pression porte l’information</h4><p>Retirer Pd coûte <b>' + sg(Math.min.apply(null, pd)) + ' à ' + sg(Math.max.apply(null, pd)) + ' psi</b> par blocs sur W02 à W05. Sur W01, où la jauge est en panne ' + (100 - V.puits.W01.dispo.Pd_psia) +
      ' % du temps, c’est la pression de ligne qui compte : la retirer coûte ' + sg(utilite('W01', 'FLP_psig', 'blocs').g) + ' psi. La part d’eau pèse surtout sur W04 (' + sg(utilite('W04', 'BSW', 'blocs').g) + ' psi par blocs, ' + sg(utilite('W04', 'BSW', 'avant').g) + ' en marche avant).</p></div>' +
    '<div><h4>Hors de la chaîne hydraulique, aucun gain régulier</h4><p>Les onze autres candidates ont été ajoutées une à une. Aucune n’aide tous les puits : ce qui sert l’un dessert l’autre. La température à l’entrée de la pompe, par exemple, fait gagner ' + f1(ti3) +
      ' psi à W03 en marche avant et en fait perdre ' + f1(-ti4) + ' à W04. Par blocs, aucun de ces ajouts ne déplace l’erreur de plus de ' + f1(mxBlocs) + ' psi.</p></div>' +
    '<div><h4>Trois candidates ne bougent presque pas</h4><p>La pression d’annulaire est identique à la veille ' + Math.min.apply(null, cas) + ' à ' + Math.max.apply(null, cas) + ' % des jours, la tension d’alimentation reste à quelques pour cent de 400 V, le courant d’instrumentation est constant. Elles ne peuvent rien apprendre au modèle.</p></div>';
  $('#var-modeles-texte').innerHTML = 'Trois jeux emboîtés sont mesurés pour chaque modèle. <b>Essentiel</b> : la chaîne de pression, la part d’eau et la duse. <b>Chaîne hydraulique</b> : l’essentiel, plus la fréquence et le débit. <b>Élargi</b> : la chaîne hydraulique, plus la température en tête et le courant du variateur, et les deux températures de fond quand la jauge est présente au moins 75 % du temps sur tous les puits du modèle. Le jeu conseillé est le plus petit dont l’erreur reste à 3 % du meilleur, en moyenne sur les quatre mesures.';
}
const TITRE_O = {E: 'Essentiel', H: 'Chaîne hydraulique', X: 'Élargi', perso: 'Sélection personnalisée'};
function rendreOnglets() {
  const gs = groupes(); if (etat.modele >= gs.length) etat.modele = 0;
  $('#onglets').innerHTML = gs.map((g, i) => { const c = choix(cleG(g)); return '<button type="button" role="tab" aria-selected="' + (etat.modele === i) + '" data-modele="' + i + '"><span class="gp">' + g.map(puce).join('') + '</span><span>' + TITRE_O[c.option] + ' · ' + c.liste.length + ' variables</span></button>'; }).join('');
}
function rendreModele() {
  const S = groupes()[etat.modele], k = cleG(S), O = V.options[k], c = choix(k), sel = c.liste;
  const n = S.reduce((a, w) => a + D.meta.par_puits[w], 0);
  let h = '<h4>Modèle ' + 'ABCDE'[etat.modele] + ' : ' + S.map(puce).join(' ') + ' <span class="muet" style="font-weight:400">· ' + f0(n) + ' journées</span></h4>';
  // cartes des trois jeux
  h += '<div class="options" role="radiogroup" aria-label="Jeu de variables">' + ['E', 'H', 'X'].map(o => {
    let sc = '<div class="scores"><span class="h">Sonde</span><span class="h">Blocs de 60 j</span><span class="h">Marche en avant</span>';
    Object.keys(SONDES).forEach(s => { sc += '<span class="h">' + COURT[s] + '</span>'; Object.keys(TESTS).forEach(t => { const x = O[o][s].ecart[t]; sc += '<span class="x"><b>' + f1(x.macro) + '</b> psi' + (o === 'H' ? '<span class="v egal">référence</span>' : vHtml(x.d, x.ic)) + '</span>'; }); });
    return '<div class="option" role="radio" tabindex="0" aria-checked="' + (c.option === o) + '" data-jeu="' + o + '"><div class="haut"><div class="lettre">' + O[o].vars.length + ' variables</div><div class="tags">' +
      (O.conseil === o ? '<span class="tag reco">Conseillé</span>' : '') + '<span class="tag choisie">Choisi</span></div></div><h4>' + TITRE_O[o] + '</h4><div class="varlist">' + O[o].vars.map(v => '<b>' + v.replace(/_(psig|psia|degF|degC)$/, '') + '</b>').join(', ') + '</div>' + sc + '</div></div>';
  }).join('') + '</div>';
  // alertes
  const al = [];
  if (c.option === 'perso') al.push(['', 'Sélection personnalisée : son erreur n’a pas été mesurée ici. Elle le sera à la construction du jeu de données.']);
  for (let i = 0; i < sel.length; i++) for (let j = i + 1; j < sel.length; j++) { const r = rho(S, sel[i], sel[j]); if (r != null && r >= 0.8) al.push(['att', '<b>' + sel[i] + '</b> et <b>' + sel[j] + '</b> disent presque la même chose dans ce modèle (corrélation ' + f2(r) + ') : en garder une suffit.']); }
  sel.forEach(v => { const bas = S.filter(w => V.puits[w].dispo[v] < 75); if (bas.length && v !== 'Pd_psia') al.push(['att', '<b>' + v + '</b> est absente ' + bas.map(w => (100 - V.puits[w].dispo[v]) + ' % du temps sur ' + w).join(', ') + ' : le modèle devra tolérer les vides.']); });
  if (sel.indexOf('Pd_psia') >= 0 && S.indexOf('W01') >= 0) al.push(['', '<b>Pd_psia</b> manque ' + (100 - V.puits.W01.dispo.Pd_psia) + ' % du temps sur W01 : ces journées-là, le modèle prédit l’écart à la pression de ligne.']);
  if (!al.length) al.push(['ok', 'Aucun doublon ni variable trop souvent absente dans la sélection.']);
  h += '<ul class="alertes">' + al.map(a => '<li class="' + a[0] + '">' + a[1] + '</li>').join('') + '</ul>';
  // tableau des 18 candidates
  h += '<div class="carte defile"><table class="vars"><thead><tr><th></th><th>Variable</th><th>Présente</th><th>Variables les plus liées<br>(corrélation)</th><th>Utilité mesurée (psi)<br>blocs · marche avant</th><th>Avis</th></tr></thead><tbody>';
  FAMILLES.forEach(f => {
    h += '<tr class="famille"><td colspan="6">' + f[0] + '</td></tr>';
    f[1].forEach(v => {
      const on = sel.indexOf(v) >= 0;
      const liens = D.meta.sources.filter(u => u !== v).map(u => [u, rho(S, u, v)]).filter(x => x[1] != null).sort((a, b) => b[1] - a[1]).slice(0, 2);
      h += '<tr class="' + (on ? '' : 'hors') + '"><td><input type="checkbox" id="v-' + v + '" data-var="' + v + '"' + (on ? ' checked' : '') + ' aria-label="Garder ' + v + '"></td><td class="nom"><label for="v-' + v + '"><b>' + v + '</b><span>' + NOM[v] + '</span></label></td><td>' +
        S.map(w => '<div class="lig">' + (S.length > 1 ? puce(w) : '') + V.puits[w].dispo[v] + ' %</div>').join('') + '</td><td>' +
        liens.map(x => '<div class="lig' + (x[1] >= 0.8 && on && sel.indexOf(x[0]) >= 0 ? ' dbl' : '') + '">' + x[0] + ' ' + f2(x[1]) + '</div>').join('') + '</td><td>' +
        S.map(w => { const a = utilite(w, v, 'blocs'), b = utilite(w, v, 'avant'); const cl = u => { const vd = verdict(-u.g, [-u.ic[1], -u.ic[0]]); return '<span class="v ' + vd + '">' + sg(u.g) + '</span>'; };
          return '<div class="lig">' + (S.length > 1 ? puce(w) : '') + cl(a) + cl(b) + '</div>'; }).join('') + '</td><td class="avis">' + avis(v, S, O) + '</td></tr>';
    });
  });
  h += '</tbody></table></div><p class="note">Utilité : psi d’erreur en moins grâce à la variable, mesurée puits par puits avec la sonde souple. Pour une variable de la chaîne hydraulique, c’est ce que coûte son retrait ; pour les autres, ce que rapporte leur ajout. Rond vert : elle aide ; losange rouge : elle dégrade ; carré gris : sans effet mesurable. Variables les plus liées : les deux plus corrélées à celle de la ligne ; en gras et en rouge au-delà de 0,80 quand les deux sont dans la sélection.</p>';
  // carte des corrélations
  const src = D.meta.sources, court = v => v.replace(/_(psig|psia|degF|degC|G|mA|kW|amp)$/, '').replace('Volt_entree', 'Volt').replace('Casing_Pr', 'Casing');
  let hm = '<table class="heat"><thead><tr><th></th>' + src.map(v => '<th>' + court(v) + '</th>').join('') + '</tr></thead><tbody>';
  src.forEach(u => { hm += '<tr><th>' + court(u) + '</th>' + src.map(v => { if (u === v) return '<td></td>'; const r = rho(S, u, v); return r == null ? '<td class="muet">·</td>' : '<td style="background:rgba(var(--pos),' + (r * 0.8).toFixed(2) + ')" data-b="<b>' + f2(r) + '</b><div class=t>' + u + ' et ' + v + '</div>">' + Math.round(r * 100) + '</td>'; }).join('') + '</tr>'; });
  h += '<details><summary>Toutes les corrélations entre candidates, pour ce modèle</summary><div><p class="note">Corrélation de rang (Spearman) en valeur absolue, × 100, calculée à l’intérieur de chaque puits puis médiane sur les puits du modèle. Plus la case est foncée, plus les deux variables se doublent.</p><div class="defile">' + hm + '</tbody></table></div></div></details>';
  $('#modele').innerHTML = h;
}
function rendreCoherence() {
  const gs = groupes(); $('#coherence-bloc').style.display = gs.length > 1 ? '' : 'none'; if (gs.length < 2) return;
  const listes = gs.map(g => choix(cleG(g)).liste), vars = D.meta.sources.filter(v => listes.some(l => l.indexOf(v) >= 0));
  let h = '<thead><tr><th>Variable</th>' + gs.map((g, i) => '<th>' + 'ABCDE'[i] + ' : ' + g.map(puce).join(' ') + '</th>').join('') + '<th></th></tr></thead><tbody>';
  vars.forEach(v => { const n = listes.filter(l => l.indexOf(v) >= 0).length; h += '<tr><td><b>' + v + '</b></td>' + listes.map(l => '<td>' + (l.indexOf(v) >= 0 ? 'gardée' : '<span class="muet">—</span>') + '</td>').join('') + '<td>' + (n === gs.length ? '<span class="muet">partout</span>' : '<b>diffère</b>') + '</td></tr>'; });
  $('#coherence').innerHTML = h + '</tbody>';
}

/* ---------- décision ---------- */
function nomOption() { const o = optionsG().find(x => x.cle === etat.regroupement); return o ? 'option ' + o.id + ', ' + o.titre.toLowerCase() : 'regroupement composé à la main'; }
function resume() {
  const gs = groupes(), P = G.partitions[etat.regroupement];
  let t = 'DÉCISION D’ARBITRAGE — puits ESP\nRegroupement : ' + P.n + ' modèle' + (P.n > 1 ? 's' : '') + ' (' + nomOption() + ')\n  ' + gs.map((g, i) => 'ABCDE'[i] + ' = ' + g.join(' + ')).join(' ; ') + '\nVariables :\n';
  gs.forEach((g, i) => { const c = choix(cleG(g)); t += '  ' + 'ABCDE'[i] + ' (' + g.join(' + ') + ') — ' + TITRE_O[c.option] + ' : ' + c.liste.join(', ') + '\n'; });
  if (etat.remarques.trim()) t += 'Remarques : ' + etat.remarques.trim() + '\n';
  return t;
}
function rendreDecision() {
  const gs = groupes(), P = G.partitions[etat.regroupement];
  let h = '<dl><dt>Regroupement</dt><dd><b>' + P.n + ' modèle' + (P.n > 1 ? 's' : '') + '</b>, ' + nomOption() + '<div class="groupes" style="margin-top:6px">' + gs.map(groupeHtml).join('') + '</div></dd>';
  if (etat.regroupement !== CLE_REF) h += '<dt>Écart aux modèles séparés</dt><dd>' + Object.keys(SONDES).map(s => SONDES[s].toLowerCase() + ' : ' + Object.keys(TESTS).map(t => vHtml(P[s][t].d, P[s][t].ic, false) + ' ' + TESTS[t].toLowerCase()).join(', ')).join(' ; ') + '</dd>';
  gs.forEach((g, i) => { const c = choix(cleG(g)); h += '<dt>Variables, modèle ' + 'ABCDE'[i] + '</dt><dd>' + g.map(puce).join(' ') + ' · <b>' + TITRE_O[c.option] + '</b><br>' + c.liste.join(', ') + '</dd>'; });
  $('#recap').innerHTML = h + '</dl>';
  $('#resume').value = resume();
  $('#rail-g').textContent = P.n + ' modèle' + (P.n > 1 ? 's' : '') + ' : ' + gs.map(g => g.map(w => w.slice(1)).join('+')).join(' | ');
  $('#rail-v').textContent = gs.map((g, i) => 'ABCDE'[i] + ' ' + choix(cleG(g)).liste.length + ' var.').join(' · ');
  const dirty = etat.enregistre !== resume();
  $('#rail-d').textContent = etat.enregistre == null ? 'pas encore enregistrée' : dirty ? 'modifiée depuis l’enregistrement' : 'enregistrée';
}
function rendreSuite() {
  $('#suite').innerHTML = ['Repartir du fichier brut et rejouer chaque filtre un par un, avec son effet chiffré et sa justification, y compris les quatre règles du notebook existant.',
    'Trancher le sort des ' + D.meta.exclus.w03 + ' journées de W03 après le changement d’installation d’août 1993, et vérifier le saut de colonne de W04 en juin 1989.',
    'Ajouter la colonne (Pd − WHP) et les différences de pression, avec le drapeau de validité de la jauge Pd.',
    'Livrer un jeu par modèle selon votre regroupement, limité aux variables retenues, avec l’état final de la donnée : lignes, vides par variable, périodes et drapeaux.'].map(x => '<li>' + x + '</li>').join('');
}

/* ---------- enregistrement ---------- */
let db = null;
const statut = t => { $('#statut').textContent = t; $('#rail-etat').textContent = t; };
function charge() {
  const gs = groupes(), o = optionsG().find(x => x.cle === etat.regroupement);
  return {regroupement: etat.regroupement, option: o ? o.id : 'perso', groupes: gs.map(g => g.join('+')), variables: gs.map(g => { const c = choix(cleG(g)); return {modele: g.join('+'), jeu: c.option, liste: c.liste}; }), remarques: etat.remarques.trim(), resume: resume(), date: new Date().toISOString()};
}
async function obtenirDb() {                       // le pont vers le stockage peut arriver après le premier rendu
  if (db) return db;
  for (let i = 0; i < 10 && !(window.claude && window.claude.use); i++) await new Promise(r => setTimeout(r, 300));
  if (!(window.claude && window.claude.use)) return null;
  try { db = await window.claude.use('db'); } catch (e) { db = null; }
  return db;
}
async function enregistrer() {
  garder();
  if (!db) { statut('Enregistrement…'); await obtenirDb(); }
  if (!db) { statut('Enregistrement indisponible ici : copiez le résumé ci-dessous et collez-le dans la conversation.'); return; }
  statut('Enregistrement…');
  try { await db.doc('decisions/arbitrage').set(charge()); etat.enregistre = resume(); statut('Décision enregistrée le ' + new Date().toLocaleString('fr-FR', {dateStyle: 'long', timeStyle: 'short'}) + '.'); rendreDecision(); }
  catch (e) { statut('L’enregistrement a échoué : copiez le résumé ci-dessous et collez-le dans la conversation.'); }
}
async function brancher() {
  try {
    if (!(await obtenirDb())) return;
    const snap = await Promise.race([db.doc('decisions/arbitrage').get(), new Promise(r => setTimeout(() => r(null), 10000))]);
    if (snap && snap.exists) {
      const d = snap.data();
      if (d && G.partitions[d.regroupement]) {
        etat.regroupement = d.regroupement; etat.vars = {}; (d.variables || []).forEach(v => { if (V.options[v.modele]) etat.vars[v.modele] = {option: v.jeu, liste: (v.liste || []).filter(x => x in IDX)}; });
        etat.remarques = d.remarques || ''; $('#remarques').value = etat.remarques; etat.modele = 0; toutRendre(); etat.enregistre = resume(); rendreDecision();
        statut('Décision enregistrée le ' + new Date(d.date).toLocaleString('fr-FR', {dateStyle: 'long', timeStyle: 'short'}) + '.');
      }
    }
  } catch (e) {}
}

/* ---------- événements ---------- */
function choisirRegroupement(cle) { if (!G.partitions[cle]) return; etat.regroupement = cle; etat.modele = 0; garder(); rendreOptionsG(); rendreCompose(); rendreDetailG(); rendreOnglets(); rendreModele(); rendreCoherence(); rendreDecision(); }
function choisirJeu(o) { const k = cleG(groupes()[etat.modele]); etat.vars[k] = {option: o, liste: V.options[k][o].vars.slice()}; garder(); rendreOnglets(); rendreModele(); rendreCoherence(); rendreDecision(); }
function basculerVar(v, on) {
  const k = cleG(groupes()[etat.modele]), c = choix(k); let l = c.liste.filter(x => x !== v); if (on) l.push(v);
  l = D.meta.sources.filter(x => l.indexOf(x) >= 0);
  const egal = o => { const a = V.options[k][o].vars; return a.length === l.length && a.every(x => l.indexOf(x) >= 0); };
  etat.vars[k] = {option: ['E', 'H', 'X'].find(egal) || 'perso', liste: l}; garder(); rendreOnglets(); rendreModele(); rendreCoherence(); rendreDecision();
}
document.addEventListener('click', e => {
  const t = e.target.closest('[data-regroupement],[data-jeu],[data-vue],[data-puits],[data-modele],[data-action]'); if (!t) return;
  if (t.dataset.regroupement) choisirRegroupement(t.dataset.regroupement);
  else if (t.dataset.jeu) choisirJeu(t.dataset.jeu);
  else if (t.dataset.vue) { etat.vue[t.dataset.vue] = t.dataset.val; rendreCommandes(); rendreMatrice(); }
  else if (t.dataset.puits) { const gs = groupes(), a = {}; PUITS.forEach(w => { a[w] = 'ABCDE'[gs.findIndex(g => g.indexOf(w) >= 0)]; }); a[t.dataset.puits] = t.dataset.lettre; choisirRegroupement(cleDepuis(a)); }
  else if (t.dataset.modele) { etat.modele = +t.dataset.modele; rendreOnglets(); rendreModele(); }
  else if (t.dataset.action === 'unique') choisirRegroupement(PUITS.join('+'));
  else if (t.dataset.action === 'enregistrer') enregistrer();
  else if (t.dataset.action === 'copier') { const ta = $('#resume'); const fin = ok => statut(ok ? 'Résumé copié.' : 'Copie refusée : sélectionnez le texte du résumé et copiez-le à la main.');
    try { navigator.clipboard.writeText(ta.value).then(() => fin(true), () => { ta.select(); fin(false); }); } catch (x) { ta.select(); fin(false); } }
});
document.addEventListener('keydown', e => { if ((e.key === 'Enter' || e.key === ' ') && e.target.matches('.option')) { e.preventDefault(); e.target.click(); } });
document.addEventListener('change', e => { if (e.target.dataset && e.target.dataset.var) basculerVar(e.target.dataset.var, e.target.checked); });
$('#remarques').addEventListener('input', e => { etat.remarques = e.target.value; garder(); $('#resume').value = resume(); rendreDecision(); });
document.addEventListener('pointermove', e => { const t = e.target.closest ? e.target.closest('[data-b]') : null; if (t) montrer(t.getAttribute('data-b'), e); else if (!e.target.closest || !e.target.closest('#capteur')) cacher(); });
document.addEventListener('scroll', cacher, {passive: true});
if ('IntersectionObserver' in window) {
  const liens = Array.from(document.querySelectorAll('.rail a'));
  const io = new IntersectionObserver(es => { es.forEach(x => { if (x.isIntersecting) liens.forEach(a => a.classList.toggle('actif', a.dataset.etape === x.target.id)); }); }, {rootMargin: '-20% 0px -70% 0px'});
  ['regroupement', 'variables', 'decision'].forEach(id => io.observe(document.getElementById(id)));
}

function toutRendre() {
  rendreFaits(); rendreCascade(); rendreSeries(); rendreFiche(); rendreConstats(); rendreCommandes(); rendreMatrice(); rendreMethode();
  rendreOptionsG(); rendreCompose(); rendreDetailG(); rendreVarIntro(); rendreOnglets(); rendreModele(); rendreCoherence(); rendreSuite(); rendreDecision();
}
$('#remarques').value = etat.remarques;
toutRendre();
statut('');
brancher();
})();
