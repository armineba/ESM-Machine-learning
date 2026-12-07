/* Outils communs : formats, état des sources, infobulle, et quatre formes de graphique réutilisées par toutes les vues. */
(() => {
  const T = (window.T = {});
  const nf = (d) => new Intl.NumberFormat('fr-FR', { minimumFractionDigits: d, maximumFractionDigits: d });
  const F = [nf(0), nf(1), nf(2), nf(3)];
  T.f = (v, d = 1) => (v == null || v === '' || !isFinite(v) ? '—' : F[d].format(+v));
  /* Une erreur en psi, dite aussi en % de la WHP médiane du regroupement (source « niveaux »). */
  T.ref = (g) => { const s = dash.data('niveaux'), r = s.status === 'ok' ? s.data.find((x) => x.cle === g) : null; return r ? +r.whp_ref : NaN; };
  T.pc = (v, g) => { const ref = T.ref(g || T.p().g); return v == null || v === '' || !isFinite(v) || !isFinite(ref) ? '' : ' (' + T.f(100 * Math.abs(v) / ref, 1) + ' %)'; };
  const nombre = (t) => parseFloat(String(t).replace(/\s/g, '').replace(',', '.').replace('−', '-'));
  const fr = d3.timeFormatLocale({ dateTime: '%A %e %B %Y', date: '%d/%m/%Y', time: '%H:%M:%S', periods: ['', ''], days: ['dimanche', 'lundi', 'mardi', 'mercredi', 'jeudi', 'vendredi', 'samedi'], shortDays: ['dim.', 'lun.', 'mar.', 'mer.', 'jeu.', 'ven.', 'sam.'],
    months: ['janvier', 'février', 'mars', 'avril', 'mai', 'juin', 'juillet', 'août', 'septembre', 'octobre', 'novembre', 'décembre'], shortMonths: ['janv.', 'févr.', 'mars', 'avr.', 'mai', 'juin', 'juil.', 'août', 'sept.', 'oct.', 'nov.', 'déc.'] });
  T.temps = (d) => fr.utcFormat(d3.utcMonth(d) < d ? '%e %b' : d3.utcYear(d) < d ? '%b' : '%Y')(d);
  T.p = () => dash.params();
  T.c = (i) => dash.colors[i % dash.colors.length];
  T.JEUX = { test: 'régime connu (test)', avant: 'régime à venir (marche avant)' };
  T.el = (tag, props = {}, ...enfants) => {
    const e = document.createElement(tag);
    for (const [k, v] of Object.entries(props)) k === 'class' ? (e.className = v) : k === 'text' ? (e.textContent = v) : e.setAttribute(k, v);
    e.append(...enfants);
    return e;
  };

  /* Une vue ne se dessine que si toutes ses sources sont là ; sinon l'élément garde un tiret, ou son squelette de chargement. */
  T.dessin = (nom, ids, fn) =>
    dash.draw(nom, (el) => {
      const etats = ids.map((id) => dash.data(id).status);
      const charge = etats.includes('loading');
      el.classList.toggle('dash-skeleton', charge);
      if (etats.every((s) => s === 'ok')) return fn(el, ...ids.map((id) => dash.data(id).data));
      const liste = /^(TBODY|SELECT|UL)$/.test(el.tagName);
      el.replaceChildren(...(charge || liste ? [] : [etats.includes('error') ? 'Ces chiffres n’ont pas pu être chargés.' : '—']));
    });

  /* Le modèle affiché : celui que la personne a choisi, sinon le meilleur compromis du regroupement. */
  T.modele = (modeles) => {
    const { g, m } = T.p();
    const du = modeles.filter((r) => r.groupe === g);
    return du.find((r) => r.modele === m) || du.find((r) => String(r.role).includes('compromis')) || du[0];
  };
  T.puits = (g, w) => ({ A: ['W01'], B: ['tous', 'W02', 'W03', 'W05'], C: ['W04'] }[g].includes(w) ? w : g === 'B' ? 'tous' : g === 'A' ? 'W01' : 'W04');

  T.svg = (el, h, label) => {
    const w = Math.max(260, Math.floor(el.clientWidth || 640));
    const svg = d3.create('svg').attr('viewBox', `0 0 ${w} ${h}`).attr('width', '100%').attr('height', h).attr('role', 'img').attr('aria-label', label).attr('class', 'tb-svg');
    return { svg, w };
  };
  T.bulle = (el) => {
    const b = T.el('div', { class: 'tb-bulle' });
    b.hidden = true;
    return {
      noeud: b,
      montre(evt, lignes) {
        b.replaceChildren(...lignes.map(([a, v]) => (v === undefined ? T.el('div', { class: 'tb-bulle-titre', text: a }) : /^psi[ ,]/.test(a) && !/cumul/.test(a) && isFinite(nombre(v)) ? T.el('div', {}, T.el('strong', { text: v }), ' psi' + T.pc(nombre(v)) + a.slice(3)) : T.el('div', {}, T.el('strong', { text: v }), ' ' + a))));
        b.hidden = false;
        const r = el.getBoundingClientRect();
        let x = evt.clientX - r.left + 14, y = evt.clientY - r.top + 14;
        if (x + b.offsetWidth > r.width) x = Math.max(0, evt.clientX - r.left - b.offsetWidth - 14);
        if (y + b.offsetHeight > r.height) y = Math.max(0, evt.clientY - r.top - b.offsetHeight - 14);
        b.style.left = x + 'px';
        b.style.top = y + 'px';
      },
      cache() { b.hidden = true; },
    };
  };
  T.legende = (items) =>
    T.el('div', { class: 'tb-legende' }, ...items.map((it) => {
      let cle = T.el('span', { class: 'tb-cle tb-cle-' + (it.forme || 'point') });
      if (it.symbole) cle = d3.create('svg').attr('width', 12).attr('height', 12).attr('viewBox', '-7 -7 14 14').attr('aria-hidden', 'true').call((sv) => sv.append('path').attr('d', d3.symbol(it.symbole, 70)()).style('fill', it.couleur)).node();
      else cle.style.setProperty('--c', it.couleur);
      return T.el('span', { class: 'tb-legende-item' }, cle, it.nom);
    }));
  T.axeX = (svg, x, y, o = {}) => {
    const ax = d3.axisBottom(x).ticks(o.ticks ?? Math.max(3, Math.floor((x.range()[1] - x.range()[0]) / 80))).tickSizeOuter(0);
    if (o.format) ax.tickFormat(o.format);
    svg.append('g').attr('class', 'tb-axe').attr('transform', `translate(0,${y})`).call(ax);
    if (o.titre) svg.append('text').attr('class', 'tb-axe-titre').attr('x', x.range()[1]).attr('y', y + 32).attr('text-anchor', 'end').text(o.titre);
  };
  T.axeY = (svg, y, x0, x1, o = {}) => {
    const ax = d3.axisLeft(y).ticks(o.ticks ?? 5).tickSize(-(x1 - x0)).tickSizeOuter(0);
    if (o.format) ax.tickFormat(o.format);
    svg.append('g').attr('class', 'tb-axe tb-grille').attr('transform', `translate(${x0},0)`).call(ax);
    if (o.titre) svg.append('text').attr('class', 'tb-axe-titre').attr('x', x0 - 34).attr('y', y.range()[1] - 10).text(o.titre);
  };
  const fmtAxe = (v) => T.f(v, Math.abs(v) < 10 && v % 1 ? 1 : 0);

  /* ---------- 1. Nuage de points : axes, repères, bande, courbes, point le plus proche sous le pointeur. */
  T.nuage = (el, pts, o) => {
    const h = o.h || 300, { svg, w } = T.svg(el, h, o.aria), m = { g: 46, d: 14, h: 22, b: 38 };
    const dx = o.domaineX || d3.extent(pts, o.x), dy = o.domaineY || d3.extent(pts, o.y);
    const x = (o.temps ? d3.scaleUtc() : d3.scaleLinear()).domain(dx).range([m.g, w - m.d]);
    const y = d3.scaleLinear().domain(dy).range([h - m.b, m.h]);
    if (!o.temps && !o.domaineX) x.nice();
    if (!o.domaineY) y.nice();
    T.axeY(svg, y, m.g, w - m.d, { titre: o.yTitre, format: fmtAxe });
    T.axeX(svg, x, h - m.b, { titre: o.xTitre, format: o.temps ? T.temps : fmtAxe });
    if (o.zero) svg.append('line').attr('class', 'tb-repere').attr('x1', m.g).attr('x2', w - m.d).attr('y1', y(0)).attr('y2', y(0));
    if (o.identite) {
      const a = Math.max(dx[0], dy[0]), b = Math.min(x.domain()[1], y.domain()[1]);
      svg.append('line').attr('class', 'tb-repere').attr('x1', x(a)).attr('y1', y(a)).attr('x2', x(b)).attr('y2', y(b));
    }
    for (const bd of o.bandes || []) svg.append('path').attr('class', 'tb-bande').attr('d', d3.area().x((d) => x(d[0])).y0((d) => y(d[1])).y1((d) => y(d[2]))(bd));
    const cx = (d) => x(o.x(d)), cy = (d) => Math.max(m.h, Math.min(h - m.b, y(o.y(d))));
    const r = o.r || (pts.length > 1500 ? 1.6 : pts.length > 400 ? 2.2 : 3.2);
    const marques = svg.append('g').selectAll('.tb-point').data(pts);
    (o.symbole ? marques.join('path').attr('transform', (d) => `translate(${cx(d)},${cy(d)})`).attr('d', (d) => d3.symbol(o.symbole(d), 110)()) : marques.join('circle').attr('cx', cx).attr('cy', cy).attr('r', o.rayon ? o.rayon : r))
      .attr('class', (d) => (o.gros ? 'tb-point tb-anneau' : 'tb-point') + (o.choisi && o.choisi(d) ? ' tb-choisi' : '')).style('fill', o.couleur || (() => T.c(0))).style('fill-opacity', o.gros ? 1 : pts.length > 400 ? 0.45 : 0.7);
    for (const l of o.lignes || []) svg.append('path').attr('class', 'tb-courbe ' + (l.classe || '')).style('stroke', l.couleur || 'var(--color-fg)').attr('d', d3.line().x((d) => x(d[0])).y((d) => y(d[1]))(l.pts));
    for (const e of o.etiquettes || []) svg.append('text').attr('class', 'tb-etiquette').attr('x', x(e.x) + (e.dx ?? 8)).attr('y', y(e.y) + (e.dy ?? 4)).attr('text-anchor', e.ancre || 'start').text(e.texte);
    const cible = svg.append('circle').attr('class', 'tb-cible').attr('r', (o.gros ? 7 : r + 3)).style('display', 'none');
    const bulle = T.bulle(el), del = d3.Delaunay.from(pts, cx, cy);
    svg.on('pointermove', (evt) => {
      const [px, py] = d3.pointer(evt), i = del.find(px, py), d = pts[i];
      if (d === undefined || Math.hypot(cx(d) - px, cy(d) - py) > 40) return cible.style('display', 'none'), bulle.cache();
      cible.attr('cx', cx(d)).attr('cy', cy(d)).style('display', null);
      bulle.montre(evt, o.bulle(d));
    }).on('pointerleave', () => (cible.style('display', 'none'), bulle.cache()));
    if (o.clic) svg.style('cursor', 'pointer').on('click', (evt) => { const [px, py] = d3.pointer(evt), d = pts[del.find(px, py)]; if (d !== undefined && Math.hypot(cx(d) - px, cy(d) - py) <= 40) o.clic(d); });
    el.replaceChildren(...(o.legende ? [T.legende(o.legende)] : []), svg.node(), bulle.noeud);
  };

  /* ---------- 2. Rangs : une ligne par objet, un ou plusieurs points avec leur intervalle, un repère vertical éventuel. */
  T.rangs = (el, rows, o) => {
    const pas = o.pas || 24, m = { h: 8, b: 40, d: 18 };
    const { svg, w } = T.svg(el, 1, o.aria);
    const large = d3.max(rows, (r) => r.label.length) || 10;
    m.g = Math.min(Math.round(w * 0.46), Math.round(large * 6.4) + 16);
    const max = Math.max(4, Math.floor((m.g - 14) / 6.4));
    const h = m.h + rows.length * pas + m.b;
    svg.attr('viewBox', `0 0 ${w} ${h}`).attr('height', h);
    const vals = rows.flatMap((r) => r.points.flatMap((p) => [p.v, p.bas, p.haut])).filter((v) => v != null && isFinite(v));
    let dom = o.domaine || d3.extent(vals.concat(o.ref != null ? [o.ref] : []));
    if (o.plafond != null) dom = [Math.max(dom[0], -o.plafond), Math.min(dom[1], o.plafond)];
    const x = d3.scaleLinear().domain(dom).nice().range([m.g, w - m.d]).clamp(true);
    svg.append('g').attr('class', 'tb-axe tb-grille').attr('transform', `translate(0,${h - m.b})`).call(d3.axisBottom(x).ticks(Math.max(3, Math.floor((w - m.g) / 70))).tickSize(-(h - m.b - m.h)).tickSizeOuter(0).tickFormat(o.format || fmtAxe));
    if (o.xTitre) svg.append('text').attr('class', 'tb-axe-titre').attr('x', w - m.d).attr('y', h - 6).attr('text-anchor', 'end').text(o.xTitre);
    if (o.ref != null) svg.append('line').attr('class', 'tb-repere').attr('x1', x(o.ref)).attr('x2', x(o.ref)).attr('y1', m.h).attr('y2', h - m.b);
    const bulle = T.bulle(el);
    const g = svg.selectAll('g.tb-rang').data(rows).join('g').attr('class', (r) => 'tb-rang' + (r.accent ? ' tb-accent' : '')).attr('transform', (r, i) => `translate(0,${m.h + i * pas})`);
    g.append('rect').attr('class', 'tb-survol').attr('x', 0).attr('width', w).attr('height', pas);
    g.append('text').attr('class', 'tb-rang-nom').attr('x', m.g - 12).attr('y', pas / 2 + 4).attr('text-anchor', 'end').text((r) => (r.label.length > max ? r.label.slice(0, max - 1) + '…' : r.label));
    if (o.relier) g.append('line').attr('class', 'tb-lien').attr('y1', pas / 2).attr('y2', pas / 2).attr('x1', (r) => x(d3.min(r.points, (p) => p.v))).attr('x2', (r) => x(d3.max(r.points, (p) => p.v)));
    const n = (o.series || []).length, dec = (p) => pas / 2 + (o.relier || o.aligne || n < 2 ? 0 : (p.s - (n - 1) / 2) * 7);
    const pt = g.selectAll('g.tb-pt').data((r) => r.points.filter((p) => p.v != null && isFinite(p.v))).join('g').attr('class', 'tb-pt');
    pt.filter((p) => p.bas != null).append('line').attr('class', 'tb-ic').style('stroke', (p) => o.series[p.s].couleur).attr('x1', (p) => x(p.bas)).attr('x2', (p) => x(p.haut)).attr('y1', dec).attr('y2', dec);
    pt.append('circle').attr('class', 'tb-point tb-anneau').attr('r', (p) => (o.series[p.s].petit ? 3 : 4.5)).attr('cx', (p) => x(p.v)).attr('cy', dec).style('fill', (p) => o.series[p.s].couleur);
    if (o.valeur) g.append('text').attr('class', 'tb-etiquette').attr('x', (r) => x(d3.max(r.points, (p) => Math.max(p.v, p.haut ?? p.v))) + 9).attr('y', pas / 2 + 4).text(o.valeur);
    g.on('pointermove', (evt, r) => bulle.montre(evt, o.bulle(r))).on('pointerleave', () => bulle.cache());
    if (o.clic) g.style('cursor', 'pointer').on('click', (evt, r) => o.clic(r));
    el.replaceChildren(...(o.series && o.series.length > 1 ? [T.legende(o.series)] : []), svg.node(), bulle.noeud);
  };

  /* ---------- 3. Barres : verticales (histogramme, retards) ou horizontales (classement d'une grandeur). */
  T.barresH = (el, rows, o) => {
    const pas = 26, m = { h: 6, b: 36, d: 56 };
    const { svg, w } = T.svg(el, 1, o.aria);
    m.g = Math.min(Math.round(w * 0.42), (d3.max(rows, (r) => r.label.length) || 8) * 6.4 + 16);
    const h = m.h + rows.length * pas + m.b;
    svg.attr('viewBox', `0 0 ${w} ${h}`).attr('height', h);
    const x = d3.scaleLinear().domain([Math.min(0, d3.min(rows, (r) => r.v)), Math.max(o.mini || 1, d3.max(rows, (r) => r.v + (r.err || 0)))]).nice().range([m.g, w - m.d]);
    svg.append('g').attr('class', 'tb-axe tb-grille').attr('transform', `translate(0,${h - m.b})`).call(d3.axisBottom(x).ticks(Math.max(3, Math.floor((w - m.g) / 80))).tickSize(-(h - m.b - m.h)).tickSizeOuter(0).tickFormat(fmtAxe));
    if (o.xTitre) svg.append('text').attr('class', 'tb-axe-titre').attr('x', w - m.d).attr('y', h - 4).attr('text-anchor', 'end').text(o.xTitre);
    const bulle = T.bulle(el);
    const g = svg.selectAll('g.tb-rang').data(rows).join('g').attr('class', 'tb-rang').attr('transform', (r, i) => `translate(0,${m.h + i * pas})`);
    g.append('rect').attr('class', 'tb-survol').attr('x', 0).attr('width', w).attr('height', pas);
    g.append('text').attr('class', 'tb-rang-nom').attr('x', m.g - 10).attr('y', pas / 2 + 4).attr('text-anchor', 'end').text((r) => r.label);
    g.append('path').attr('class', 'tb-bar').style('fill', (r) => r.couleur || T.c(0)).attr('d', (r) => {
      const a = x(Math.min(0, r.v)), b = x(Math.max(0, r.v)), l = Math.max(1, b - a), ry = Math.min(4, l), y0 = pas / 2 - 8;
      return r.v >= 0 ? `M${a},${y0}h${l - ry}a${ry},${ry} 0 0 1 ${ry},${ry}v${16 - 2 * ry}a${ry},${ry} 0 0 1 ${-ry},${ry}h${-(l - ry)}z` : `M${b},${y0}h${-(l - ry)}a${ry},${ry} 0 0 0 ${-ry},${ry}v${16 - 2 * ry}a${ry},${ry} 0 0 0 ${ry},${ry}h${l - ry}z`;
    });
    g.filter((r) => r.err).append('line').attr('class', 'tb-moustache').attr('x1', (r) => x(r.v - r.err)).attr('x2', (r) => x(r.v + r.err)).attr('y1', pas / 2).attr('y2', pas / 2);
    g.append('text').attr('class', 'tb-etiquette').attr('x', (r) => x(Math.max(0, r.v) + (r.err || 0)) + 7).attr('y', pas / 2 + 4).text((r) => r.texte ?? T.f(r.v));
    g.on('pointermove', (evt, r) => bulle.montre(evt, o.bulle(r))).on('pointerleave', () => bulle.cache());
    el.replaceChildren(svg.node(), bulle.noeud);
  };
  T.barresV = (el, rows, o) => {
    const h = o.h || 260, { svg, w } = T.svg(el, h, o.aria), m = { g: 46, d: 12, h: 18, b: 38 };
    const x = d3.scaleBand().domain(rows.map((r) => r.x)).range([m.g, w - m.d]).paddingInner(o.serre ? 0.08 : 0.3);
    const y = d3.scaleLinear().domain(o.domaineY || [Math.min(0, d3.min(rows, (r) => r.v)), d3.max(rows, (r) => r.v)]).nice().range([h - m.b, m.h]);
    T.axeY(svg, y, m.g, w - m.d, { titre: o.yTitre, format: o.formatY || fmtAxe });
    const large = d3.max(rows, (r) => String(o.formatX ? o.formatX(r.x) : r.x).length) * 6.8 + 10;
    const pasTick = Math.ceil(rows.length / Math.max(2, Math.floor((w - m.g - m.d) / large)));
    svg.append('g').attr('class', 'tb-axe').attr('transform', `translate(0,${h - m.b})`).call(d3.axisBottom(x).tickSizeOuter(0).tickValues(x.domain().filter((_, i) => i % pasTick === 0)).tickFormat(o.formatX || String));
    if (o.xTitre) svg.append('text').attr('class', 'tb-axe-titre').attr('x', w - m.d).attr('y', h - 4).attr('text-anchor', 'end').text(o.xTitre);
    const lb = Math.min(24, x.bandwidth()), bulle = T.bulle(el);
    svg.append('g').selectAll('path').data(rows).join('path').attr('class', 'tb-bar').style('fill', (r) => r.couleur || T.c(0)).attr('d', (r) => {
      const x0 = x(r.x) + (x.bandwidth() - lb) / 2, a = y(Math.max(0, r.v)), b = y(Math.min(0, r.v)), l = Math.max(1, b - a), ry = Math.min(4, l, lb / 2);
      return r.v >= 0 ? `M${x0},${b}v${-(l - ry)}a${ry},${ry} 0 0 1 ${ry},${-ry}h${lb - 2 * ry}a${ry},${ry} 0 0 1 ${ry},${ry}v${l - ry}z` : `M${x0},${a}v${l - ry}a${ry},${ry} 0 0 0 ${ry},${ry}h${lb - 2 * ry}a${ry},${ry} 0 0 0 ${ry},${-ry}v${-(l - ry)}z`;
    }).on('pointermove', (evt, r) => bulle.montre(evt, o.bulle(r))).on('pointerleave', () => bulle.cache());
    for (const v of o.reperes || []) svg.append('line').attr('class', 'tb-repere').attr('x1', m.g).attr('x2', w - m.d).attr('y1', y(v)).attr('y2', y(v));
    for (const l of o.lignes || []) {
      const xl = d3.scaleLinear().domain(l.domaineX).range([m.g, w - m.d]);
      svg.append('path').attr('class', 'tb-courbe').style('stroke', l.couleur).attr('d', d3.line().x((d) => xl(d[0])).y((d) => y(d[1]))(l.pts));
    }
    if (o.valeurs) svg.append('g').selectAll('text').data(rows).join('text').attr('class', 'tb-etiquette').attr('text-anchor', 'middle').attr('x', (r) => x(r.x) + x.bandwidth() / 2).attr('y', (r) => y(Math.max(0, r.v)) - 6).text((r) => T.f(r.v));
    el.replaceChildren(...(o.legende ? [T.legende(o.legende)] : []), svg.node(), bulle.noeud);
  };

  /* ---------- 4. Courbes : une ou plusieurs séries point à point ; le pointeur lit toutes les séries à l'abscisse la plus proche. */
  T.courbes = (el, series, o) => {
    const h = o.h || 260, { svg, w } = T.svg(el, h, o.aria), m = { g: 46, d: o.fin ? 64 : 14, h: 18, b: 38 };
    const tous = series.flatMap((s) => s.pts);
    const x = (o.ordinal ? d3.scalePoint().domain(o.ordinal).padding(0.4) : d3.scaleLinear().domain(o.domaineX || d3.extent(tous, (d) => d[0]))).range([m.g, w - m.d]);
    const y = d3.scaleLinear().domain(o.domaineY || [Math.min(0, d3.min(tous, (d) => d[1])), d3.max(tous, (d) => d[1])]).nice().range([h - m.b, m.h]);
    T.axeY(svg, y, m.g, w - m.d, { titre: o.yTitre, format: fmtAxe, ticks: o.ticksY });
    if (o.ordinal) svg.append('g').attr('class', 'tb-axe').attr('transform', `translate(0,${h - m.b})`).call(d3.axisBottom(x).tickSizeOuter(0).tickFormat(o.formatX || String));
    else T.axeX(svg, x, h - m.b, { titre: o.xTitre, format: o.formatX || fmtAxe, ticks: o.ticksX });
    if (o.ordinal && o.xTitre) svg.append('text').attr('class', 'tb-axe-titre').attr('x', w - m.d).attr('y', h - 6).attr('text-anchor', 'end').text(o.xTitre);
    if (o.zero) svg.append('line').attr('class', 'tb-repere').attr('x1', m.g).attr('x2', w - m.d).attr('y1', y(0)).attr('y2', y(0));
    const tri = [...series].sort((a, b) => !!a.accent - !!b.accent), masque = 'tb-m' + Math.random().toString(36).slice(2, 9);
    svg.append('clipPath').attr('id', masque).append('rect').attr('x', m.g).attr('y', m.h - 4).attr('width', w - m.d - m.g + 6).attr('height', h - m.b - m.h + 8);
    for (const s of tri) {
      svg.append('path').attr('clip-path', `url(#${masque})`).attr('class', 'tb-courbe' + (s.accent === false ? ' tb-fond' : '')).style('stroke', s.accent === false ? 'var(--cds-chart-muted)' : s.couleur).attr('d', d3.line().x((d) => x(d[0])).y((d) => y(d[1]))(s.pts));
      if (s.accent !== false && o.points !== false) svg.append('g').selectAll('circle').data(s.pts).join('circle').attr('class', 'tb-point tb-anneau').attr('r', 4).attr('cx', (d) => x(d[0])).attr('cy', (d) => y(d[1])).style('fill', s.couleur);
      if (s.accent !== false && o.fin) { const d = s.pts[s.pts.length - 1]; svg.append('text').attr('class', 'tb-etiquette').attr('x', x(d[0]) + 9).attr('y', y(d[1]) + 4).text(T.f(d[1])); }
      if (s.accent !== false && o.valeurs) svg.append('g').selectAll('text').data(s.pts).join('text').attr('class', 'tb-etiquette').attr('text-anchor', 'middle').attr('x', (d) => x(d[0])).attr('y', (d) => y(d[1]) - 9).text((d) => T.f(d[1]));
    }
    const accent = series.filter((s) => s.accent !== false), xs = [...new Set(accent.flatMap((s) => s.pts.map((d) => d[0])))];
    const regle = svg.append('line').attr('class', 'tb-reticule').attr('y1', m.h).attr('y2', h - m.b).style('display', 'none'), bulle = T.bulle(el);
    svg.on('pointermove', (evt) => {
      const px = d3.pointer(evt)[0], v = d3.least(xs, (q) => Math.abs(x(q) - px));
      regle.attr('x1', x(v)).attr('x2', x(v)).style('display', null);
      bulle.montre(evt, [[o.titreBulle ? o.titreBulle(v) : String(v)], ...accent.map((s) => [s.nom, T.f((s.pts.find((d) => d[0] === v) || [])[1]) + (o.unite || '')])]);
    }).on('pointerleave', () => (regle.style('display', 'none'), bulle.cache()));
    el.replaceChildren(...(o.legende ? [T.legende(o.legende)] : []), svg.node(), bulle.noeud);
  };

  /* ---------- Tableau : remplit un <tbody>, une ligne par objet, clé en data-key pour que chaque cellule retrouve sa source. */
  T.table = (tbody, rows, cols) =>
    tbody.replaceChildren(...rows.map((r) => {
      const tr = T.el('tr', { 'data-key': r.cle });
      if (r._accent) tr.className = 'tb-ligne-accent';
      tr.append(...cols.map((c) => T.el('td', { class: c.num ? 'tb-num' : c.fixe ? 'tb-fixe' : '', text: c.f ? c.f(r[c.k], r) : r[c.k] ?? '—' })));
      return tr;
    }));
})();
