/* Diagnostic d'un modèle : ses journées, ses résidus, leur loi, leur dispersion, leur mémoire. */
(() => {
  const COUL_PUITS = { W02: 0, W03: 1, W05: 2 };
  const cas = (modeles) => { const p = T.p(), mo = T.modele(modeles); return { g: p.g, j: p.j === 'avant' ? 'avant' : 'test', w: T.puits(p.g, p.w), m: mo.modele, nom: mo.nom }; };
  const cle = (c) => [c.g, c.m, c.j, c.w].join('-');
  const titre = (c) => c.nom + ', ' + T.JEUX[c.j] + ', ' + (c.w === 'tous' ? 'tous les puits' : c.w);
  /* Les journées du cas choisi : mesuré (y), prédit (p), résidu (e = prédit − mesuré). Les cellules d'un CSV sont du texte. */
  const jours = (pred, c) => pred.filter((r) => r.groupe === c.g && r.jeu === c.j && (c.w === 'tous' || r.puits === c.w) && r[c.m] !== '' && r[c.m] != null)
    .map((r) => ({ r, puits: r.puits, t: new Date(r.date + 'T00:00:00Z'), y: +r.whp, p: +r[c.m], e: +r[c.m] - +r.whp, d: +r.distance }));
  const couleur = (c) => (c.w === 'tous' && c.g === 'B' ? (d) => T.c(COUL_PUITS[d.puits]) : () => T.c(0));
  const legende = (c) => (c.w === 'tous' && c.g === 'B' ? Object.entries(COUL_PUITS).map(([w, i]) => ({ nom: w, couleur: T.c(i) })) : null);
  const date = d3.utcFormat('%d/%m/%Y');
  const vue = (nom, sources, fn) => T.dessin(nom, ['pred', 'modeles', ...sources], (el, pred, modeles, ...reste) => { const c = cas(modeles); fn(el, c, jours(pred, c), ...reste); });

  dash.draw('sel-puits', (sel) => {
    const g = T.p().g, liste = { A: ['W01'], B: ['tous', 'W02', 'W03', 'W05'], C: ['W04'] }[g];
    sel.replaceChildren(...liste.map((w) => new Option(w === 'tous' ? 'tous les puits' : w, w)));
    sel.value = T.puits(g, T.p().w);
    sel.onchange = () => dash.setParams({ w: sel.value });
  });
  dash.draw('sel-var', (sel) => {
    const s = dash.data('importance'), g = T.p().g, vars = s.status === 'ok' ? [...new Set(s.data.filter((r) => r.groupe === g).map((r) => r.variable))] : [];
    sel.replaceChildren(...vars.map((v) => new Option(v, v)));
    if (vars.length) sel.value = vars.includes(T.p().v) ? T.p().v : vars[0];
    sel.onchange = () => dash.setParams({ v: sel.value });
  });

  /* ---------- tuiles : les chiffres du cas, chacun relié à sa ligne */
  T.dessin('tuiles', ['par_puits', 'residus', 'modeles'], (el, pp, res, modeles) => {
    const c = cas(modeles), k = cle(c), a = pp.find((r) => r.cle === k), b = res.find((r) => r.cle === k);
    if (!a) return el.replaceChildren('—');
    const tuile = (nom, src, champ, r, fmt, note) => {
      const v = T.el('span', { class: 'tb-tuile-val', 'data-source': src, 'data-field': champ, 'data-where': 'cle=' + k, text: fmt(r[champ]) });
      return T.el('div', { class: 'tb-tuile' }, T.el('span', { class: 'tb-tuile-nom', text: nom }), v, T.el('span', { class: 'tb-tuile-note', text: note || '' }));
    };
    const psi = (v) => T.f(v) + T.pc(v), pc = (v) => T.f(v, 0) + ' %';
    el.replaceChildren(
      tuile('Erreur absolue moyenne', 'par_puits', 'mae', a, psi, 'psi, sur ' + T.f(a.n, 0) + ' journées'),
      tuile('Erreur médiane', 'par_puits', 'mediane_abs', a, psi, 'psi : une journée sur deux fait mieux'),
      tuile('Neuf journées sur dix', 'par_puits', 'p90', a, psi, 'psi d’erreur au plus'),
      tuile('À moins de 5 psi', 'par_puits', 'part_5', a, pc, 'des journées'),
      tuile('Biais', 'par_puits', 'biais', a, psi, 'psi : prédit moins mesuré, en moyenne'),
      tuile('RMSE', 'par_puits', 'rmse', a, psi, 'psi : racine de la moyenne des erreurs au carré'),
      tuile('R²', 'par_puits', 'r2', a, (v) => T.f(v, 3), 'part de la variance de la WHP expliquée'),
      tuile('R² ajusté', 'par_puits', 'r2_ajuste', a, (v) => T.f(v, 3), 'corrigé du nombre de colonnes du modèle'),
      ...(b ? [tuile('À moins d’un écart-type', 'residus', 'part_1s', b, pc, 'des résidus ; 68 % sous une loi normale'),
        tuile('Loi la plus proche', 'residus', 'loi', b, (v) => v, b.loi === 'Student' ? 'à ' + T.f(b.ddl_student) + ' degrés de liberté : queues épaisses' : ''),
        tuile('D’un jour au suivant', 'residus', 'rho1', b, (v) => T.f(v, 2), 'corrélation des résidus ; 0 s’ils étaient indépendants'),
        tuile('Journées indépendantes', 'residus', 'n_eff', b, (v) => T.f(v, 0), 'c’est ce que valent les ' + T.f(b.n, 0) + ' journées')] : []));
  });

  /* ---------- la WHP mesurée et la WHP prédite au fil du temps ; un glisser sur le graphique zoome, un double clic revient */
  const zoom = new Map();
  vue('serie', [], (el, c, js) => {
    const puits = [...new Set(js.map((d) => d.puits))].sort(), id = cle(c), blocs = puits.map((w) => ({ w, graph: T.el('div', { class: 'tb-graph' }) }));
    el.replaceChildren(T.legende([{ nom: 'WHP mesurée', couleur: 'var(--color-fg)', forme: 'trait' }, { nom: 'WHP prédite', couleur: T.c(0), forme: 'trait' }]), ...blocs.map((b) => b.graph));
    const tracer = (b) => {
      const tous = js.filter((d) => d.puits === b.w).sort((x, y) => x.t - y.t), dom = zoom.get(id + b.w) || d3.extent(tous, (d) => d.t), pts = tous.filter((d) => d.t >= dom[0] && d.t <= dom[1]);
      const h = puits.length > 1 ? 170 : 260, { svg, w } = T.svg(b.graph, h, 'WHP mesurée et WHP prédite au fil du temps, ' + b.w + '. ' + titre(c)), m = { g: 46, d: 14, h: 22, b: 26 };
      const x = d3.scaleUtc().domain(dom).range([m.g, w - m.d]), y = d3.scaleLinear().domain(d3.extent(pts.flatMap((d) => [d.y, d.p]))).nice().range([h - m.b, m.h]);
      T.axeY(svg, y, m.g, w - m.d, { titre: b.w + ', psig', ticks: 4 });
      T.axeX(svg, x, h - m.b, { format: T.temps });
      const ligne = (v) => d3.line().x((d) => x(d.t)).y((d) => y(v(d)));
      const morceaux = d3.groups(pts.map((d, i) => ({ d, k: 0 })).map((o, i, a) => { o.k = i && o.d.t - a[i - 1].d.t > 3 * 864e5 ? a[i - 1].k + 1 : i ? a[i - 1].k : 0; return o; }), (o) => o.k).map(([, v]) => v.map((o) => o.d));
      for (const [v, coul] of [[(d) => d.y, 'var(--color-fg)'], [(d) => d.p, T.c(0)]]) for (const mc of morceaux) {
        if (mc.length > 1) svg.append('path').attr('class', 'tb-courbe tb-fine').style('stroke', coul).attr('d', ligne(v)(mc));
        else svg.append('circle').attr('r', 1.6).attr('cx', x(mc[0].t)).attr('cy', y(v(mc[0]))).style('fill', coul);
      }
      const regle = svg.append('line').attr('class', 'tb-reticule').attr('y1', m.h).attr('y2', h - m.b).style('display', 'none'), bulle = T.bulle(b.graph);
      const pinceau = d3.brushX().extent([[m.g, m.h], [w - m.d, h - m.b]]).on('end', (evt) => { if (!evt.selection) return; const [a, z] = evt.selection.map(x.invert); if (z - a > 5 * 864e5) zoom.set(id + b.w, [a, z]); tracer(b); });
      const gp = svg.append('g').attr('class', 'tb-pinceau').call(pinceau);
      gp.on('pointermove', (evt) => { const px = d3.pointer(evt)[0], d = d3.least(pts, (q) => Math.abs(x(q.t) - px)); if (!d) return; regle.attr('x1', x(d.t)).attr('x2', x(d.t)).style('display', null); bulle.montre(evt, [[b.w + ', ' + date(d.t)], ['psig mesurés', T.f(d.y)], ['psig prédits', T.f(d.p)], ['psi de résidu', T.f(d.e)]]); })
        .on('pointerleave', () => (regle.style('display', 'none'), bulle.cache())).on('dblclick', () => { zoom.delete(id + b.w); tracer(b); });
      b.graph.replaceChildren(svg.node(), bulle.noeud);
    };
    blocs.forEach(tracer);
  });

  /* ---------- prédit contre mesuré, résidus dans le temps */
  vue('pred-mes', [], (el, c, js) => {
    const dom = d3.extent(js.flatMap((d) => [d.y, d.p]));
    T.nuage(el, js, { h: 320, x: (d) => d.y, y: (d) => d.p, domaineX: dom, domaineY: dom, identite: true, couleur: couleur(c), legende: legende(c), xTitre: 'WHP mesurée, psig', yTitre: 'WHP prédite, psig',
      bulle: (d) => [[d.puits + ', ' + date(d.t)], ['psig mesurés', T.f(d.y)], ['psig prédits', T.f(d.p)], ['psi de résidu', T.f(d.e)]], aria: 'WHP prédite contre WHP mesurée. ' + titre(c) });
  });
  vue('temps', [], (el, c, js) => {
    const q = d3.quantile(js.map((d) => Math.abs(d.e)).sort(d3.ascending), 0.995) || 1;
    T.nuage(el, js, { h: 320, temps: true, x: (d) => d.t, y: (d) => d.e, domaineY: [-q, q], zero: true, couleur: couleur(c), legende: legende(c), yTitre: 'résidu, psi',
      bulle: (d) => [[d.puits + ', ' + date(d.t)], ['psi de résidu', T.f(d.e)], ['psig mesurés', T.f(d.y)]], aria: 'Résidus au fil du temps. ' + titre(c) });
  });

  /* ---------- loi des résidus : histogramme et droite de Henry */
  const quantileNormal = (p) => {          // inverse de la loi normale (approximation d'Acklam)
    const a = [-39.69683028665376, 220.9460984245205, -275.9285104469687, 138.357751867269, -30.66479806614716, 2.506628277459239], b = [-54.47609879822406, 161.5858368580409, -155.6989798598866, 66.80131188771972, -13.28068155288572];
    const cc = [-0.007784894002430293, -0.3223964580411365, -2.400758277161838, -2.549732539343734, 4.374664141464968, 2.938163982698783], dd = [0.007784695709041462, 0.3224671290700398, 2.445134137142996, 3.754408661907416];
    if (p < 0.02425) { const q = Math.sqrt(-2 * Math.log(p)); return (((((cc[0] * q + cc[1]) * q + cc[2]) * q + cc[3]) * q + cc[4]) * q + cc[5]) / ((((dd[0] * q + dd[1]) * q + dd[2]) * q + dd[3]) * q + 1); }
    if (p > 1 - 0.02425) return -quantileNormal(1 - p);
    const q = p - 0.5, r = q * q;
    return ((((((a[0] * r + a[1]) * r + a[2]) * r + a[3]) * r + a[4]) * r + a[5]) * q) / (((((b[0] * r + b[1]) * r + b[2]) * r + b[3]) * r + b[4]) * r + 1);
  };
  vue('histo', [], (el, c, js) => {
    const e = js.map((d) => d.e).sort(d3.ascending), n = e.length, mu = d3.mean(e), sd = d3.deviation(e) || 1;
    const dom = [d3.quantile(e, 0.005), d3.quantile(e, 0.995)], cases = d3.bin().domain(dom).thresholds(d3.ticks(dom[0], dom[1], 34))(e).filter((b) => b.x1 > b.x0);
    const hors = n - d3.sum(cases, (b) => b.length), dens = (x) => Math.exp(-0.5 * ((x - mu) / sd) ** 2) / (sd * Math.sqrt(2 * Math.PI));
    T.barresV(el, cases.map((b) => ({ x: (b.x0 + b.x1) / 2, v: b.length, b, couleur: T.c(0) })), { h: 280, serre: true, yTitre: 'journées', xTitre: 'résidu, psi', formatX: (v) => T.f(v, 0),
      lignes: [{ domaineX: [cases[0].x0, cases[cases.length - 1].x1], couleur: 'var(--color-fg)', pts: d3.range(0, 121).map((i) => { const x = cases[0].x0 + (i / 120) * (cases[cases.length - 1].x1 - cases[0].x0); return [x, n * (cases[0].x1 - cases[0].x0) * dens(x)]; }) }],
      legende: [{ nom: 'résidus observés', couleur: T.c(0), forme: 'barre' }, { nom: 'loi normale de même écart-type', couleur: 'var(--color-fg)', forme: 'trait' }, ...(hors ? [{ nom: T.f(hors, 0) + ' journées hors du cadre', couleur: 'transparent' }] : [])],
      bulle: (r) => [['de ' + T.f(r.b.x0, 0) + ' à ' + T.f(r.b.x1, 0) + ' psi'], ['journées', T.f(r.v, 0)]], aria: 'Histogramme des résidus et loi normale de même écart-type. ' + titre(c) });
  });
  vue('qq', [], (el, c, js) => {
    const e = js.map((d) => d.e).sort(d3.ascending), n = e.length, mu = d3.mean(e), sd = d3.deviation(e) || 1, pas = Math.max(1, Math.floor(n / 400));
    const pts = e.map((v, i) => ({ q: quantileNormal((i + 0.5) / n), z: (v - mu) / sd, v })).filter((_, i) => i % pas === 0 || i === n - 1);
    T.nuage(el, pts, { h: 280, x: (d) => d.q, y: (d) => d.z, identite: true, couleur: () => T.c(0), xTitre: 'rang attendu sous une loi normale, en écarts-types', yTitre: 'résidu, en écarts-types',
      bulle: (d) => [['psi de résidu', T.f(d.v)], ['écarts-types observés', T.f(d.z, 2)], ['écarts-types attendus', T.f(d.q, 2)]], aria: 'Droite de Henry des résidus. ' + titre(c) });
  });

  /* ---------- dispersion : résidus selon la WHP prédite, puis selon une entrée */
  const tranches = (js, ax) => {
    const tri = js.filter((d) => isFinite(ax(d))).sort((a, b) => ax(a) - ax(b)), k = Math.min(10, Math.max(3, Math.floor(tri.length / 25)));
    return d3.range(k).map((i) => tri.slice(Math.floor((i * tri.length) / k), Math.floor(((i + 1) * tri.length) / k))).filter((t) => t.length).map((t) => { const e = t.map((d) => d.e).sort(d3.ascending); return [d3.median(t, ax), d3.quantile(e, 0.1), d3.quantile(e, 0.9), d3.median(e)]; });
  };
  const dispersion = (el, c, js, ax, xTitre, aria) => {
    const pts = js.filter((d) => isFinite(ax(d))), tr = tranches(pts, ax), q = d3.quantile(pts.map((d) => Math.abs(d.e)).sort(d3.ascending), 0.995) || 1;
    T.nuage(el, pts, { h: 300, x: ax, y: (d) => d.e, domaineY: [-q, q], zero: true, couleur: couleur(c), xTitre, yTitre: 'résidu, psi', bandes: [tr.map((t) => [t[0], Math.max(-q, t[1]), Math.min(q, t[2])])], lignes: [{ pts: tr.map((t) => [t[0], t[3]]), couleur: 'var(--color-fg)' }],
      legende: [...(legende(c) || []), { nom: 'médiane par tranche', couleur: 'var(--color-fg)', forme: 'trait' }, { nom: '80 % des résidus de la tranche', couleur: 'var(--cds-chart-muted)', forme: 'barre' }],
      bulle: (d) => [[d.puits + ', ' + date(d.t)], ['psi de résidu', T.f(d.e)], [xTitre, T.f(ax(d))]], aria });
  };
  vue('res-pred', [], (el, c, js) => dispersion(el, c, js, (d) => d.p, 'WHP prédite, psig', 'Résidus selon la WHP prédite, avec médiane et bande à 80 % par tranche. ' + titre(c)));
  vue('res-var', ['importance'], (el, c, js, imp) => {
    const vars = [...new Set(imp.filter((r) => r.groupe === c.g).map((r) => r.variable))], v = vars.includes(T.p().v) ? T.p().v : vars[0];
    dispersion(el, c, js, (d) => (d.r[v] === '' || d.r[v] == null ? NaN : +d.r[v]), v, 'Résidus selon ' + v + ', avec médiane et bande à 80 % par tranche. ' + titre(c));
  });

  /* ---------- mémoire des résidus, effet de la distance, intervalles, tests */
  T.dessin('acf', ['autocorrelations', 'par_puits', 'modeles'], (el, ac, pp, modeles) => {
    const c = cas(modeles), rows = ac.filter((r) => r.groupe === c.g && r.modele === c.m && r.jeu === c.j && r.puits === c.w).sort((a, b) => a.retard - b.retard), n = (pp.find((r) => r.cle === cle(c)) || {}).n || 100;
    if (!rows.length) return el.replaceChildren('Trop peu de journées consécutives pour mesurer une corrélation.');
    const seuil = 1.96 / Math.sqrt(n);
    T.barresV(el, rows.map((r) => ({ x: +r.retard, v: +r.autocorrelation, couleur: T.c(0) })), { h: 260, domaineY: [Math.min(-0.2, d3.min(rows, (r) => +r.autocorrelation)), 1], reperes: [seuil, -seuil], xTitre: 'retard, en jours', yTitre: 'corrélation', formatY: (v) => T.f(v, 1),
      bulle: (r) => [['à ' + r.x + ' jour' + (r.x > 1 ? 's' : '') + ' d’écart'], ['de corrélation', T.f(r.v, 2)]], aria: 'Autocorrélation des résidus selon le retard. ' + titre(c) });
  });
  vue('horizon', [], (el, c, js) => {
    const bornes = c.j === 'avant' ? [[1, 7], [8, 30], [31, 60], [61, 100], [101, 150], [151, 999]] : [[1, 3], [4, 7], [8, 14], [15, 21], [22, 999]];
    const rows = bornes.map(([a, b]) => { const t = js.filter((d) => d.d >= a && d.d <= b); return { x: b === 999 ? a + ' +' : a + '–' + b, v: d3.mean(t, (d) => Math.abs(d.e)), n: t.length, couleur: T.c(0) }; }).filter((r) => r.n >= 5);
    T.barresV(el, rows, { h: 260, valeurs: true, yTitre: 'erreur absolue moyenne, psi', xTitre: 'jours de distance',
      bulle: (r) => [['à ' + r.x.replace('–', ' à ').replace(' +', ' jours et plus') + (r.x.endsWith('+') ? '' : ' jours')], ['psi d’erreur moyenne', T.f(r.v)], ['journées', T.f(r.n, 0)]], aria: 'Erreur absolue moyenne selon la distance à l’apprentissage. ' + titre(c) });
  });
  T.dessin('couverture', ['couverture', 'modeles'], (el, cv, modeles) => {
    const c = cas(modeles), du = cv.filter((r) => r.groupe === c.g && r.modele === c.m && (c.w === 'tous' || r.puits === c.w));
    const part = (niv, jeu) => { const t = du.filter((r) => +r.niveau === niv && r.jeu === jeu); return t.length ? d3.sum(t, (r) => r.couverture * r.n) / d3.sum(t, (r) => +r.n) : null; };
    const rows = [80, 90, 95].map((niv) => { const large = d3.mean(du.filter((r) => +r.niveau === niv && r.jeu === 'test'), (r) => +r.demi_largeur); return { label: niv + ' % promis, ± ' + T.f(large) + ' psi', niv, large, points: [{ s: 0, v: niv }, { s: 1, v: part(niv, 'test') }, { s: 2, v: part(niv, 'avant') }] }; });
    T.rangs(el, rows, { pas: 34, aligne: true, domaine: [0, 100], xTitre: 'part des journées couvertes, %',
      series: [{ nom: 'promis', couleur: 'var(--cds-chart-muted)', petit: true }, { nom: 'tenu en régime connu', couleur: T.c(0) }, { nom: 'tenu en régime à venir', couleur: T.c(1) }],
      bulle: (r) => [['Intervalle à ' + r.niv + ' % : ± ' + T.f(r.large) + ' psi'], ['% des journées de test couvertes', T.f(r.points[1].v, 0)], ['% des journées de marche avant couvertes', T.f(r.points[2].v, 0)]],
      aria: 'Part des journées couvertes par les intervalles de prédiction, promise et tenue. ' + c.nom });
  });
  T.dessin('tests', ['tests', 'modeles'], (tb, tests, modeles) => {
    const c = cas(modeles), k = cle(c) + '-';
    T.table(tb, tests.filter((r) => r.cle.startsWith(k) && r.groupe === c.g && r.modele === c.m && r.jeu === c.j && r.puits === c.w), [{ k: 'theme' }, { k: 'libelle' }, { k: 'statistique', num: 1, f: (v) => T.f(v, 2) }, { k: 'p_valeur' }, { k: 'lecture' }]);
  });
})();
