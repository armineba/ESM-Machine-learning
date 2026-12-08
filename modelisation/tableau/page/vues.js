/* Navigation, filtres, chiffres dans les phrases, puis les vues « Classement » et « Variables ». */
(() => {
  const P = () => dash.params();
  const choisir = (m) => dash.setParams({ m });

  /* ---------- onglets : une section visible à la fois, et le lien copié garde la section ouverte */
  const ouvrir = (id, lien) => {
    const pages = [...document.querySelectorAll('.tb-page')];
    if (!pages.some((s) => s.id === id)) id = 'classement';
    pages.forEach((s) => { s.hidden = s.id !== id; });
    document.querySelectorAll('.tb-onglet').forEach((b) => b.setAttribute('aria-selected', String(b.dataset.onglet === id)));
    if (lien) dash.setLink(id);
    if (apres) new Set([...document.querySelectorAll('#' + id + ' [data-draw]')].map((e) => e.dataset.draw)).forEach((n) => dash.draw(n));
  };
  let apres = false;
  document.querySelectorAll('.tb-onglet').forEach((b) => b.addEventListener('click', () => ouvrir(b.dataset.onglet, true)));
  window.addEventListener('hashchange', () => ouvrir(location.hash.slice(1), false));
  ouvrir(location.hash.slice(1), false);
  apres = true;
  let avant = null;
  window.addEventListener('beforeprint', () => { if (avant) return; avant = [...document.querySelectorAll('.tb-page')].filter((s) => !s.hidden).map((s) => s.id)[0] || 'classement'; document.querySelectorAll('.tb-page').forEach((s) => { s.hidden = false; }); });
  window.addEventListener('afterprint', () => { if (avant) ouvrir(avant, false); avant = null; });

  /* ---------- filtres fixes : regroupement, jeu de mesure, modèle de référence */
  const lier = (id, nom, plus) => document.querySelectorAll('#' + id).forEach((s) => s.addEventListener('change', () => dash.setParams({ [nom]: s.value, ...(plus || {}) })));
  lier('f-g', 'g', { m: '', w: 'tous', v: '' });
  lier('f-j', 'j');
  lier('f-s', 's');
  dash.onData(() => {
    const p = P();
    for (const [id, v] of [['f-g', p.g], ['f-j', p.j], ['f-s', p.s]]) document.querySelectorAll('#' + id).forEach((s) => { if (document.activeElement !== s) s.value = v; });
  });

  /* ---------- un chiffre dans une phrase : l'élément dit lui-même sa source, sa colonne et sa ligne */
  dash.draw('val', (el) => {
    const src = dash.data(el.dataset.source);
    if (src.status !== 'ok') return void (el.textContent = '—');
    const [k, v] = el.dataset.where.split('=');
    const r = src.data.find((x) => String(x[k]) === v), val = r ? r[el.dataset.field] : null;
    const pct = el.dataset.pct;      // « t » : dans une phrase, avec l'unité ; « c » : dans une case de tableau
    el.textContent = val == null ? '—' : typeof val === 'number' || /^-?[0-9]/.test(val) ? T.f(val, +(el.dataset.fmt || 1)) + (pct ? (pct === 't' ? ' psi' : '') + T.pc(val, el.dataset.ref || v.charAt(0)) : '') : val;
  });

  /* ---------- listes de choix qui dépendent du regroupement */
  dash.draw('sel-modele', (sel) => {
    const s = dash.data('modeles'), g = P().g, rows = s.status === 'ok' ? s.data.filter((r) => r.groupe === g) : [];
    sel.replaceChildren(...rows.map((r) => new Option(r.nom + (r.role ? ' · ' + r.role : ''), r.modele)));
    if (rows.length) sel.value = T.modele(s.data).modele;
    sel.onchange = () => choisir(sel.value);
  });

  /* ---------- synthèse des trois regroupements */
  const psi = { num: 1, f: (v, r) => T.f(v) + T.pc(v, r && r.groupe) };
  const r2 = { num: 1, f: (v) => T.f(v, 3) };
  T.dessin('synthese', ['synthese'], (tb, rows) =>
    T.table(tb, rows.map((r) => ({ ...r, cle: r.groupe })), [{ k: 'groupe' }, { k: 'puits' }, { k: 'connu_nom' }, { k: 'connu_test', ...psi }, { k: 'avenir_nom' }, { k: 'avenir_avant', ...psi },
      { k: 'compromis_nom' }, { k: 'compromis_test', ...psi }, { k: 'compromis_avant', ...psi }, { k: 'voisin_test', ...psi }, { k: 'voisin_avant', ...psi }]));

  /* ---------- Classement */
  const FORMES = { 'linéaire': d3.symbolCircle, 'voisinage': d3.symbolTriangle, 'arbres': d3.symbolSquare, 'réseau': d3.symbolDiamond, 'repère': d3.symbolCross };
  const legendeFamilles = () => [...Object.entries(FORMES).map(([f, sy]) => ({ nom: f === 'repère' ? 'repère sans modèle' : f, couleur: f === 'repère' ? 'var(--cds-chart-muted)' : 'var(--color-fg)', symbole: sy })), { nom: 'en gris : battu sur les deux mesures', couleur: 'var(--cds-chart-muted)' }];
  T.dessin('compromis', ['modeles'], (el, modeles) => {
    const g = P().g, pts = modeles.filter((r) => r.groupe === g && r.modele !== 'constante'), choisi = T.modele(modeles).modele;
    const front = pts.filter((d) => d.pareto === 'oui').sort((a, b) => a.mae_test - b.mae_test);
    const marge = (vals) => { const [a, b] = d3.extent(vals), m = (b - a) * 0.1; return [Math.max(0, a - m), b + m]; };
    T.nuage(el, pts, {
      h: 360, gros: true, rayon: 5.5, x: (d) => +d.mae_test, y: (d) => +d.mae_avant,
      domaineX: marge(pts.map((d) => +d.mae_test)), domaineY: marge(pts.map((d) => +d.mae_avant)),
      xTitre: 'erreur en régime connu (test), psi', yTitre: 'erreur en régime à venir, psi', couleur: (d) => (d.pareto === 'oui' ? 'var(--color-fg)' : 'var(--cds-chart-muted)'), symbole: (d) => FORMES[d.famille], choisi: (d) => d.modele === choisi,
      lignes: [{ pts: front.map((d) => [+d.mae_test, +d.mae_avant]), classe: 'tb-fine', couleur: 'var(--cds-chart-reference)' }],
      etiquettes: front.map((d, i) => ({ x: +d.mae_test, y: +d.mae_avant, texte: d.nom, dx: 11, dy: i === front.length - 1 && i > 0 ? 18 : -9 })),
      legende: legendeFamilles(), clic: (d) => choisir(d.modele),
      bulle: (d) => [[d.nom], ['psi en régime connu', T.f(d.mae_test)], ['psi en régime à venir', T.f(d.mae_avant)], ...(d.role ? [[d.role]] : [])],
      aria: 'Erreur en régime connu contre erreur en régime à venir, un point par modèle du regroupement ' + g,
    });
  });
  T.dessin('classement', ['modeles'], (el, modeles) => {
    const g = P().g, rows = modeles.filter((r) => r.groupe === g).sort((a, b) => a.mae_test - b.mae_test), choisi = T.modele(modeles).modele;
    const plafond = d3.max(rows, (r) => +r.mae_avant) * 1.2;
    T.rangs(el, rows.map((r) => ({ label: r.nom, accent: r.modele === choisi, r, points: [{ s: 0, v: +r.mae_train }, { s: 1, v: +r.mae_test, bas: +r.test_bas, haut: +r.test_haut }, { s: 2, v: +r.mae_avant, bas: +r.avant_bas, haut: +r.avant_haut }] })), {
      pas: 28, domaine: [0, plafond], xTitre: 'erreur absolue moyenne, psi', clic: (x) => choisir(x.r.modele),
      series: [{ nom: 'apprentissage', couleur: 'var(--cds-chart-muted)', petit: true }, { nom: 'régime connu (test)', couleur: T.c(0) }, { nom: 'régime à venir (marche avant)', couleur: T.c(1) }],
      bulle: ({ r }) => [[r.nom], ['psi sur l’apprentissage', T.f(r.mae_train)], ['psi en validation', T.f(r.mae_val)], ['psi en régime connu, ' + r.ic_test, T.f(r.mae_test)], ['psi en régime à venir, ' + r.ic_avant, T.f(r.mae_avant)]],
      aria: 'Erreur de chaque modèle du regroupement ' + g + ' sur l’apprentissage, le test et la marche avant, avec intervalles à 95 %',
    });
  });
  T.dessin('mesures', ['modeles'], (tb, modeles) => {
    const g = P().g, choisi = T.modele(modeles).modele;
    T.table(tb, modeles.filter((r) => r.groupe === g).sort((a, b) => a.ordre - b.ordre).map((r) => ({ ...r, _accent: r.modele === choisi })),
      [{ k: 'nom' }, { k: 'famille' }, { k: 'mae_train', ...psi }, { k: 'mae_val', ...psi }, { k: 'mae_test', ...psi }, { k: 'ic_test', fixe: 1 }, { k: 'mae_avant', ...psi }, { k: 'ic_avant', fixe: 1 }, { k: 'compromis', ...psi }, { k: 'p90_test', ...psi }, { k: 'biais_test', ...psi }, { k: 'r2_train', ...r2 }, { k: 'r2_test', ...r2 }, { k: 'r2_avant', ...r2 }, { k: 'r2_net_test', num: 1, f: (x) => T.f(x, 2) }, { k: 'reglages' }]);
  });

  /* ---------- Variables */
  T.dessin('importance', ['importance', 'modeles'], (el, imp, modeles) => {
    const mo = T.modele(modeles), rows = imp.filter((r) => r.groupe === mo.groupe && r.modele === mo.modele).sort((a, b) => b.hausse_mae - a.hausse_mae);
    if (!rows.length) return el.replaceChildren('Ce choix n’a pas de variables propres : prenez un des quinze modèles.');
    T.barresH(el, rows.map((r) => ({ label: r.variable, v: +r.hausse_mae, err: +r.ecart_type })), {
      xTitre: 'hausse de l’erreur de test, psi', aria: 'Hausse de l’erreur de test quand on brouille chaque variable, modèle ' + mo.nom,
      bulle: (r) => [[r.label], ['psi de plus quand la variable est brouillée', T.f(r.v)], ['psi d’écart-type sur 20 tirages', T.f(r.err)]],
    });
  });
  T.dessin('apprentissage', ['apprentissage', 'modeles'], (el, app, modeles) => {
    const mo = T.modele(modeles), du = app.filter((r) => r.groupe === mo.groupe), noms = new Map(modeles.filter((r) => r.groupe === mo.groupe).map((r) => [r.modele, r.nom]));
    const series = d3.groups(du, (r) => r.modele).map(([m, rs]) => ({ nom: noms.get(m), accent: m === mo.modele, couleur: T.c(0), pts: rs.sort((a, b) => a.journees - b.journees).map((r) => [+r.journees, +r.mae_test]) }));
    if (!series.some((s) => s.accent)) return el.replaceChildren('Ce choix n’a pas de courbe d’apprentissage : prenez un des quinze modèles.');
    const haut = d3.quantile(du.map((r) => +r.mae_test).sort(d3.ascending), 0.97);
    T.courbes(el, series, { fin: true, domaineY: [0, haut * 1.1], xTitre: 'journées d’apprentissage', yTitre: 'erreur de test, psi', unite: ' psi', titreBulle: (v) => T.f(v, 0) + ' journées', aria: 'Erreur de test selon le nombre de journées d’apprentissage, modèle ' + mo.nom });
  });
  T.dessin('dependance', ['dependance', 'modeles'], (el, dep, modeles) => {
    const mo = T.modele(modeles), du = dep.filter((r) => r.groupe === mo.groupe && r.modele === mo.modele);
    if (!du.length) return el.replaceChildren('Ce choix n’a pas de variables propres : prenez un des quinze modèles.');
    const dom = d3.extent(du, (r) => +r.effet_whp), blocs = d3.groups(du, (r) => r.variable).map(([v, rs]) => ({ v, rs, graph: T.el('div', { class: 'tb-graph' }) }));
    el.replaceChildren(...blocs.map((b) => T.el('div', {}, T.el('div', { class: 'tb-mini-titre', text: b.v }), b.graph)));
    for (const b of blocs) T.courbes(b.graph, [{ nom: 'effet sur la WHP prédite', couleur: T.c(0), pts: b.rs.map((r) => [+r.x, +r.effet_whp]) }], { h: 170, points: false, zero: true, domaineY: [Math.min(dom[0], -1), Math.max(dom[1], 1)], ticksY: 4, ticksX: 3, unite: ' psi', titreBulle: (v) => b.v + ' = ' + T.f(v, 0), aria: 'Effet de ' + b.v + ' sur la WHP prédite, modèle ' + mo.nom });
  });
  T.dessin('correlations', ['correlations'], (el, cor) => {
    const g = P().g, du = cor.filter((r) => r.groupe === g), noms = [...new Set(du.map((r) => r.a))], n = noms.length;
    const { svg, w } = T.svg(el, 1, 'Corrélations de Spearman entre les entrées du regroupement ' + g + ' et avec la cible physique');
    const mg = 96, cote = Math.min(58, (w - mg - 4) / n), h = n * cote + 78;
    svg.attr('viewBox', `0 0 ${w} ${h}`).attr('height', h);
    const bulle = T.bulle(el), pos = (v) => mg + noms.indexOf(v) * cote;
    svg.append('g').selectAll('text').data(noms).join('text').attr('class', 'tb-rang-nom').attr('x', mg - 8).attr('y', (v) => noms.indexOf(v) * cote + cote / 2 + 4).attr('text-anchor', 'end').text((v) => v.replace('cible_', 'cible : '));
    svg.append('g').selectAll('text').data(noms).join('text').attr('class', 'tb-rang-nom').attr('transform', (v) => `translate(${pos(v) + cote / 2 + 4},${n * cote + 10}) rotate(40)`).text((v) => v.replace('cible_', 'cible : '));
    const c = svg.append('g').selectAll('g').data(du).join('g').attr('transform', (r) => `translate(${pos(r.b)},${noms.indexOf(r.a) * cote})`);
    c.append('rect').attr('width', cote - 2).attr('height', cote - 2).attr('rx', 3).style('fill', (r) => T.c(r.rho >= 0 ? 0 : 1)).style('fill-opacity', (r) => 0.08 + 0.72 * Math.abs(r.rho));
    if (cote >= 34) c.append('text').attr('class', 'tb-case-texte').attr('x', (cote - 2) / 2).attr('y', cote / 2 + 3).attr('text-anchor', 'middle').text((r) => T.f(r.rho, 2));
    c.on('pointermove', (evt, r) => bulle.montre(evt, [[r.a + ' et ' + r.b], ['corrélation de Spearman', T.f(r.rho, 2)]])).on('pointerleave', () => bulle.cache());
    el.replaceChildren(T.legende([{ nom: 'varient dans le même sens', couleur: T.c(0), forme: 'barre' }, { nom: 'en sens contraire', couleur: T.c(1), forme: 'barre' }]), svg.node(), bulle.noeud);
  });
  T.dessin('redondance', ['redondance'], (tb, red) => {
    const g = P().g;
    T.table(tb, red.filter((r) => r.groupe === g), [{ k: 'jeu_de_variables' }, { k: 'variable' }, { k: 'r2_par_les_autres', num: 1, f: (v) => T.f(v, 2) }, { k: 'vif', num: 1, f: (v) => T.f(v) }]);
  });
})();
