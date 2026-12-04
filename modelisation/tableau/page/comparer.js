/* Comparer les modèles entre eux : rangs, duels, fenêtres, lois d'erreur, réglages, robustesse ; et quatre vues de plus pour le diagnostic. */
(() => {
  const P = () => T.p();
  const jeu = () => (P().j === 'avant' ? 'avant' : 'test');
  const signe = (v) => (v > 0 ? '+' : '') + T.f(v);
  const COURTS = { voisin: 'Jour proche', lineaire: 'Linéaire', ridge: 'Ridge', elastic: 'Elastic', huber: 'Huber', poly2: 'Poly. 2', splines: 'Splines', knn: 'k voisins', svr: 'SVR', gp: 'Proc. gauss.', arbre: 'Arbre', foret: 'Forêt', extra: 'Extra-Trees', gbm: 'Grad. boost.', hgb: 'Boost. histo.', mlp: 'Réseau', melange: 'Mélange' };
  const CRITERES = ['Régime connu', 'Régime à venir', 'Pire jour sur dix', 'Biais', 'Surapprentissage', 'Perte à venir', 'Irrégularité', 'Intervalle à 90 %', 'Mémoire', 'Temps', 'Rang moyen'];
  const COUL_PUITS = { W02: 0, W03: 1, W05: 2 };
  T.COURTS = COURTS;
  T.noms = (modeles, g) => new Map(modeles.filter((r) => r.groupe === g).map((r) => [r.modele, r.nom]));
  T.jeu = jeu;
  T.signe = signe;

  /* Les listes de choix écrites dans la page disent, par data-param, quel réglage elles pilotent. */
  document.querySelectorAll('select[data-param]').forEach((s) => s.addEventListener('change', () => dash.setParams({ [s.dataset.param]: s.value })));
  dash.onData(() => document.querySelectorAll('select[data-param]').forEach((s) => { if (document.activeElement !== s) s.value = P()[s.dataset.param]; }));

  /* Le second modèle d'un duel : celui choisi, sinon le plus précis en régime connu, sinon le premier autre. */
  T.second = (modeles) => {
    const { g, m2 } = P(), a = T.modele(modeles), du = modeles.filter((r) => r.groupe === g && r.modele !== a.modele && r.famille !== 'repère');
    return du.find((r) => r.modele === m2) || du.find((r) => String(r.role).includes('précis')) || du[0];
  };
  dash.draw('sel-modele2', (sel) => {
    const s = dash.data('modeles'), ok = s.status === 'ok', a = ok ? T.modele(s.data).modele : '';
    const rows = ok ? s.data.filter((r) => r.groupe === P().g && r.modele !== a && r.famille !== 'repère') : [];
    sel.replaceChildren(...rows.map((r) => new Option(r.nom, r.modele)));
    if (rows.length) sel.value = T.second(s.data).modele;
    sel.onchange = () => dash.setParams({ m2: sel.value });
  });

  T.tuile = (nom, src, champ, cle, texte, note) => T.el('div', { class: 'tb-tuile' }, T.el('span', { class: 'tb-tuile-nom', text: nom }),
    T.el('span', { class: 'tb-tuile-val', 'data-source': src, 'data-field': champ, 'data-where': 'cle=' + cle, text: texte }), T.el('span', { class: 'tb-tuile-note', text: note || '' }));

  /* ---------- Carte : une case par couple (ligne, colonne). o.fond donne la teinte, o.force son intensité de 0 à 1. */
  T.carte = (el, cases, o) => {
    const { svg, w } = T.svg(el, 1, o.aria), lg = o.lignes, cl = o.colonnes, tete = o.tete || 84, ch = o.haut || 24;
    const mg = Math.min(Math.round(w * 0.42), (d3.max(lg, (l) => l.nom.length) || 8) * 6.4 + 14), long = Math.max(4, Math.floor((mg - 12) / 6.4)), cw = Math.min(o.large || 46, (w - mg - 34) / cl.length), h = tete + lg.length * ch + 4;
    svg.attr('viewBox', `0 0 ${w} ${h}`).attr('height', h);
    const x = new Map(cl.map((c, i) => [c.id, mg + i * cw])), y = new Map(lg.map((l, i) => [l.id, tete + i * ch])), bulle = T.bulle(el), pas = Math.ceil(20 / cw);
    svg.append('g').selectAll('text').data(lg).join('text').attr('class', (l) => 'tb-rang-nom' + (l.accent ? ' tb-gras' : '')).attr('x', mg - 8).attr('y', (l) => y.get(l.id) + ch / 2 + 3).attr('text-anchor', 'end')
      .text((l) => (l.nom.length > long ? l.nom.slice(0, long - 1) + '…' : l.nom)).style('cursor', o.clic ? 'pointer' : null).on('click', (evt, l) => o.clic && o.clic(l));
    svg.append('g').selectAll('text').data(cl.filter((c, i) => i % pas === 0)).join('text').attr('class', 'tb-rang-nom').attr('transform', (c) => `translate(${x.get(c.id) + cw / 2 + 3},${tete - 8}) rotate(-50)`).text((c) => c.nom);
    const g = svg.append('g').selectAll('g').data(cases.filter((d) => x.has(o.col(d)) && y.has(o.lig(d)))).join('g').attr('transform', (d) => `translate(${x.get(o.col(d))},${y.get(o.lig(d))})`);
    g.append('rect').attr('width', Math.max(1, cw - 2)).attr('height', ch - 2).attr('rx', 3).style('fill', o.fond).style('fill-opacity', (d) => 0.05 + 0.7 * Math.max(0, Math.min(1, o.force(d) || 0)));
    if (o.texte && cw >= 30) g.append('text').attr('class', (d) => 'tb-case-texte' + (o.gras && o.gras(d) ? ' tb-gras' : '')).attr('x', (cw - 2) / 2).attr('y', ch / 2 + 3).attr('text-anchor', 'middle').text(o.texte);
    g.on('pointermove', (evt, d) => bulle.montre(evt, o.bulle(d))).on('pointerleave', () => bulle.cache());
    el.replaceChildren(...(o.legende ? [T.legende(o.legende)] : []), svg.node(), bulle.noeud);
  };
  const lignesModeles = (modeles, g, garde, tri) => { const choisi = T.modele(modeles).modele; return modeles.filter((r) => r.groupe === g && garde(r)).sort(tri).map((r) => ({ id: r.modele, nom: r.nom, accent: r.modele === choisi })); };
  const choisir = (l) => dash.setParams({ m: l.id });

  /* ---------- carte des rangs : dix critères, un rang par modèle */
  T.dessin('rangs', ['rangs', 'modeles'], (el, rg, modeles) => {
    const g = P().g, du = rg.filter((r) => r.groupe === g), n = new Set(du.map((r) => r.modele)).size, choisi = T.modele(modeles).modele;
    const ordre = du.filter((r) => r.ordre === 10).sort((a, b) => a.valeur - b.valeur);
    T.carte(el, du, { lignes: ordre.map((r) => ({ id: r.modele, nom: r.nom, accent: r.modele === choisi })), colonnes: CRITERES.map((c, i) => ({ id: i, nom: c })), lig: (d) => d.modele, col: (d) => d.ordre, tete: 96, clic: choisir,
      fond: () => T.c(0), force: (d) => 1 - (d.rang - 1) / (n - 1), texte: (d) => (d.ordre === 10 ? T.f(d.valeur) : d.rang), gras: (d) => d.rang === 1,
      legende: [{ nom: 'plus la case est foncée, mieux le modèle est classé sur ce critère', couleur: T.c(0), forme: 'barre' }],
      bulle: (d) => [[d.nom], [d.critere], [d.unite, T.f(d.valeur, d.unite === 'psi' || d.unite === 'points' ? 1 : 2)], ['sur ' + n + ' à ce critère', d.rang + 'e']],
      aria: 'Rang de chaque modèle du regroupement ' + g + ' sur dix critères' });
  });

  /* ---------- R² : apprentissage, test, régime à venir ; les valeurs sous le plancher de l'axe sont écrites après le nom */
  T.dessin('r2', ['modeles'], (el, modeles) => {
    const g = P().g, choisi = T.modele(modeles).modele, du = modeles.filter((r) => r.groupe === g).sort((a, b) => b.r2_test - a.r2_test);
    const dans = du.flatMap((r) => [r.r2_test, r.r2_avant]).filter((v) => v >= 0), bas = Math.max(0, Math.floor(d3.quantile(dans.sort(d3.ascending), 0.1) * 20 - 1) / 20);
    const rows = du.map((r) => { const hors = [r.r2_test, r.r2_avant].filter((v) => v < bas); return { label: r.nom + (hors.length ? ' (' + hors.map((v) => T.f(v, 2)).join(' et ') + ')' : ''), accent: r.modele === choisi, r, points: [{ s: 0, v: r.r2_train }, { s: 1, v: r.r2_test }, { s: 2, v: r.r2_avant }] }; });
    T.rangs(el, rows, { pas: 26, aligne: true, domaine: [bas, 1], format: (v) => T.f(v, 2), xTitre: 'R² sur la WHP', clic: (x) => dash.setParams({ m: x.r.modele }),
      series: [{ nom: 'apprentissage', couleur: 'var(--cds-chart-muted)', petit: true }, { nom: 'régime connu (test)', couleur: T.c(0) }, { nom: 'régime à venir (marche avant)', couleur: T.c(1) }],
      bulle: ({ r }) => [[r.nom], ['de R² sur l’apprentissage', T.f(r.r2_train, 3)], ['de R² en régime connu', T.f(r.r2_test, 3)], ['de R² en régime à venir', T.f(r.r2_avant, 3)], ['de R² au-delà de la constante, régime connu', T.f(r.r2_net_test, 2)], ['de R² au-delà de la constante, régime à venir', T.f(r.r2_net_avant, 2)]],
      aria: 'R² de chaque modèle du regroupement ' + g + ' sur l’apprentissage, le test et la marche avant' });
  });

  /* ---------- duels : chaque modèle face à chaque autre */
  const miroir = (r) => ({ ...r, a: r.b, b: r.a, mae_a: r.mae_b, mae_b: r.mae_a, ecart: -r.ecart, ecart_bas: -r.ecart_haut, ecart_haut: -r.ecart_bas, part_a: 100 - r.part_a });
  T.paires = (pa, g, j) => pa.filter((r) => r.groupe === g && r.jeu === j).flatMap((r) => [r, miroir(r)]);
  const etabli = (d) => d.ecart_bas > 0 || d.ecart_haut < 0;
  T.dessin('duels', ['paires', 'modeles'], (el, pa, modeles) => {
    const g = P().g, j = jeu(), cases = T.paires(pa, g, j), nm = T.noms(modeles, g), dans = new Set(cases.map((c) => c.a));
    const lg = lignesModeles(modeles, g, (r) => dans.has(r.modele), (a, b) => a['mae_' + j] - b['mae_' + j]);
    const maxi = d3.quantile(cases.map((c) => Math.abs(c.ecart)).sort(d3.ascending), 0.9) || 1;
    T.carte(el, cases, { lignes: lg, colonnes: lg.map((l) => ({ id: l.id, nom: COURTS[l.id] })), lig: (d) => d.a, col: (d) => d.b, clic: choisir,
      fond: (d) => (etabli(d) ? T.c(d.ecart < 0 ? 0 : 1) : 'var(--cds-chart-muted)'), force: (d) => (etabli(d) ? 0.3 + 0.7 * Math.abs(d.ecart) / maxi : 0.12), texte: (d) => (etabli(d) ? T.f(d.ecart, Math.abs(d.ecart) < 10 ? 1 : 0) : ''),
      legende: [{ nom: 'la ligne fait mieux que la colonne', couleur: T.c(0), forme: 'barre' }, { nom: 'elle fait moins bien', couleur: T.c(1), forme: 'barre' }, { nom: 'en gris : écart non établi', couleur: 'var(--cds-chart-muted)', forme: 'barre' }],
      bulle: (d) => [[nm.get(d.a) + ' face à ' + nm.get(d.b)], ['psi d’écart, de ' + signe(d.ecart_bas) + ' à ' + signe(d.ecart_haut), signe(d.ecart)], ['% des journées gagnées par ' + nm.get(d.a), d.part_a], ['psi pour l’un, ' + T.f(d.mae_b) + ' pour l’autre', T.f(d.mae_a)]],
      aria: 'Écart d’erreur entre chaque paire de modèles du regroupement ' + g + ', ' + T.JEUX[j] });
  });

  /* ---------- erreur de chaque modèle, fenêtre par fenêtre */
  T.dessin('fenetres', ['fenetres', 'modeles'], (el, fe, modeles) => {
    const g = P().g, j = jeu(), w = T.puits(g, P().w), nm = T.noms(modeles, g);
    const du = fe.filter((r) => r.groupe === g && r.jeu === j && (w === 'tous' || r.puits === w) && r.modele !== 'constante');
    const cols = [...new Map(du.map((r) => [r.puits + '-' + r.fenetre, r])).values()].sort((a, b) => d3.ascending(a.puits, b.puits) || a.fenetre - b.fenetre);
    const maxi = d3.quantile(du.map((r) => r.mae).sort(d3.ascending), 0.95) || 1;
    T.carte(el, du, { lignes: lignesModeles(modeles, g, (r) => r.modele !== 'constante', (a, b) => a['mae_' + j] - b['mae_' + j]), colonnes: cols.map((c) => ({ id: c.puits + '-' + c.fenetre, nom: (cols[0].puits !== cols[cols.length - 1].puits ? c.puits + ' ' : '') + c.debut.slice(0, 7) })),
      lig: (d) => d.modele, col: (d) => d.puits + '-' + d.fenetre, large: 34, tete: 78, clic: choisir, fond: () => T.c(1), force: (d) => d.mae / maxi, texte: (d) => T.f(d.mae, 0),
      legende: [{ nom: 'plus la case est foncée, plus l’erreur de la fenêtre est forte', couleur: T.c(1), forme: 'barre' }],
      bulle: (d) => [[nm.get(d.modele)], [d.puits + ', fenêtre ouverte le ' + d.debut.split('-').reverse().join('/')], ['psi d’erreur moyenne', T.f(d.mae)], ['psi de biais', signe(d.biais)], ['journées', T.f(d.journees, 0)]],
      aria: 'Erreur de chaque modèle du regroupement ' + g + ' fenêtre par fenêtre, ' + T.JEUX[j] });
  });

  /* ---------- lois d'erreur : les journées du regroupement, lues dans les prédictions */
  const journees = (pred, g, j, w) => pred.filter((r) => r.groupe === g && r.jeu === j && (w === 'tous' || r.puits === w));
  const duo = (modeles) => { const a = T.modele(modeles), b = T.second(modeles); return { a, b, legende: [{ nom: a.nom, couleur: T.c(0), forme: 'trait' }, { nom: b.nom, couleur: T.c(1), forme: 'trait' }, { nom: 'les autres modèles', couleur: 'var(--cds-chart-muted)', forme: 'trait' }] }; };
  T.dessin('repartition', ['pred', 'modeles'], (el, pred, modeles) => {
    const g = P().g, j = jeu(), js = journees(pred, g, j, T.puits(g, P().w)), { a, b, legende } = duo(modeles), qs = d3.range(2, 99, 2);
    const series = modeles.filter((r) => r.groupe === g && r.modele !== 'constante').map((r) => {
      const e = js.map((d) => Math.abs(+d[r.modele] - +d.whp)).filter(isFinite).sort(d3.ascending);
      return { nom: r.nom, accent: r.modele === a.modele || r.modele === b.modele, couleur: T.c(r.modele === a.modele ? 0 : 1), pts: qs.map((q) => [q, d3.quantile(e, q / 100)]) };
    });
    const haut = d3.max(series.filter((s) => s.accent), (s) => s.pts[s.pts.length - 3][1]) * 1.15;
    T.courbes(el, series, { h: 300, points: false, domaineY: [0, haut], xTitre: 'part des journées, %', yTitre: 'erreur absolue, psi', unite: ' psi', titreBulle: (v) => v + ' % des journées ont une erreur inférieure à', legende,
      aria: 'Erreur absolue non dépassée selon la part des journées, par modèle. Regroupement ' + g + ', ' + T.JEUX[j] });
  });
  T.dessin('boites', ['pred', 'modeles'], (el, pred, modeles) => {
    const g = P().g, j = jeu(), js = journees(pred, g, j, T.puits(g, P().w)), choisi = T.modele(modeles).modele;
    const rows = modeles.filter((r) => r.groupe === g && r.modele !== 'constante').map((r) => { const e = js.map((d) => +d[r.modele] - +d.whp).filter(isFinite).sort(d3.ascending); return { r, q: [0.05, 0.25, 0.5, 0.75, 0.95].map((p) => d3.quantile(e, p)) }; }).sort((a, b) => a.q[3] - a.q[1] - (b.q[3] - b.q[1]));
    const pas = 24, m = { h: 8, b: 40, d: 16 }, { svg, w } = T.svg(el, 1, 'Résidus de chaque modèle : médiane, moitié centrale et intervalle de 5 à 95 %. Regroupement ' + g + ', ' + T.JEUX[j]);
    m.g = Math.min(Math.round(w * 0.42), d3.max(rows, (x) => x.r.nom.length) * 6.4 + 16);
    const h = m.h + rows.length * pas + m.b, x = d3.scaleLinear().domain([d3.min(rows, (r) => r.q[0]), d3.max(rows, (r) => r.q[4])]).nice().range([m.g, w - m.d]), bulle = T.bulle(el);
    svg.attr('viewBox', `0 0 ${w} ${h}`).attr('height', h);
    svg.append('g').attr('class', 'tb-axe tb-grille').attr('transform', `translate(0,${h - m.b})`).call(d3.axisBottom(x).ticks(Math.max(3, Math.floor((w - m.g) / 70))).tickSize(-(h - m.b - m.h)).tickSizeOuter(0).tickFormat((v) => T.f(v, 0)));
    svg.append('text').attr('class', 'tb-axe-titre').attr('x', w - m.d).attr('y', h - 6).attr('text-anchor', 'end').text('résidu (prédit moins mesuré), psi');
    svg.append('line').attr('class', 'tb-repere').attr('x1', x(0)).attr('x2', x(0)).attr('y1', m.h).attr('y2', h - m.b);
    const l = svg.selectAll('g.tb-rang').data(rows).join('g').attr('class', (d) => 'tb-rang' + (d.r.modele === choisi ? ' tb-accent' : '')).attr('transform', (d, i) => `translate(0,${m.h + i * pas})`).style('cursor', 'pointer').on('click', (evt, d) => dash.setParams({ m: d.r.modele }));
    l.append('rect').attr('class', 'tb-survol').attr('width', w).attr('height', pas);
    l.append('text').attr('class', 'tb-rang-nom').attr('x', m.g - 10).attr('y', pas / 2 + 4).attr('text-anchor', 'end').text((d) => d.r.nom);
    l.append('line').attr('class', 'tb-lien').attr('x1', (d) => x(d.q[0])).attr('x2', (d) => x(d.q[4])).attr('y1', pas / 2).attr('y2', pas / 2);
    l.append('rect').attr('x', (d) => x(d.q[1])).attr('width', (d) => Math.max(1, x(d.q[3]) - x(d.q[1]))).attr('y', pas / 2 - 6).attr('height', 12).attr('rx', 3).style('fill', T.c(0)).style('fill-opacity', 0.6);
    l.append('line').attr('class', 'tb-moustache').attr('x1', (d) => x(d.q[2])).attr('x2', (d) => x(d.q[2])).attr('y1', pas / 2 - 8).attr('y2', pas / 2 + 8);
    l.on('pointermove', (evt, d) => bulle.montre(evt, [[d.r.nom], ['psi de résidu médian', signe(d.q[2])], ['psi : la moitié des journées, de ' + signe(d.q[1]) + ' à', signe(d.q[3])], ['psi : neuf journées sur dix, de ' + signe(d.q[0]) + ' à', signe(d.q[4])]])).on('pointerleave', () => bulle.cache());
    el.replaceChildren(T.legende([{ nom: 'la moitié centrale des résidus', couleur: T.c(0), forme: 'barre' }, { nom: 'de 5 à 95 %', couleur: 'var(--cds-chart-muted)', forme: 'trait' }, { nom: 'médiane', couleur: 'var(--color-fg)', forme: 'trait' }]), svg.node(), bulle.noeud);
  });

  /* ---------- duel de deux modèles */
  T.dessin('duel-tuiles', ['paires', 'modeles'], (el, pa, modeles) => {
    const g = P().g, j = jeu(), { a, b } = duo(modeles), r = pa.find((p) => p.groupe === g && p.jeu === j && ((p.a === a.modele && p.b === b.modele) || (p.a === b.modele && p.b === a.modele)));
    if (!r) return el.replaceChildren('Le duel porte sur deux des quinze modèles de base : choisissez-en un autre que le mélange ou un repère.');
    const na = r.a === a.modele ? a.nom : b.nom, nb = r.a === a.modele ? b.nom : a.nom, t = (nom, champ, texte, note) => T.tuile(nom, 'paires', champ, r.cle, texte, note);
    el.replaceChildren(t(na, 'mae_a', T.f(r.mae_a), 'psi d’erreur'), t(nb, 'mae_b', T.f(r.mae_b), 'psi d’erreur'), t('Écart', 'ecart', signe(r.ecart), 'psi, de ' + signe(r.ecart_bas) + ' à ' + signe(r.ecart_haut) + ' : ' + r.lecture.replace('a gagne', na + ' gagne').replace('b gagne', nb + ' gagne')),
      t('Journées gagnées', 'part_a', T.f(r.part_a, 0) + ' %', 'par ' + na), t('Résidus corrélés à', 'correlation', T.f(r.correlation, 2), 'plus c’est bas, plus ils se complètent'), t('Leur moyenne', 'mae_duo', T.f(r.mae_duo), 'psi : ' + (r.gain_duo > 0 ? T.f(r.gain_duo) + ' de mieux que le meilleur des deux' : 'pas mieux que le meilleur des deux')));
  });
  T.dessin('duel', ['pred', 'modeles'], (el, pred, modeles) => {
    const g = P().g, j = jeu(), { a, b } = duo(modeles);
    const js = journees(pred, g, j, T.puits(g, P().w)).map((d) => ({ t: new Date(d.date + 'T00:00:00Z'), puits: d.puits, d: Math.abs(+d[b.modele] - +d.whp) - Math.abs(+d[a.modele] - +d.whp) })).filter((d) => isFinite(d.d)).sort((x, y) => x.t - y.t);
    let s = 0; js.forEach((d) => { s += d.d; d.cumul = s; });
    T.nuage(el, js, { h: 280, temps: true, r: 1.8, zero: true, x: (d) => d.t, y: (d) => d.cumul, couleur: () => T.c(0), yTitre: 'avance cumulée de ' + a.nom + ', psi',
      bulle: (d) => [[d.puits + ', ' + d3.utcFormat('%d/%m/%Y')(d.t)], ['psi d’avance cumulée de ' + a.nom, signe(d.cumul)], ['psi ce jour-là', signe(d.d)]], aria: 'Avance cumulée de ' + a.nom + ' sur ' + b.nom + ' au fil du temps, ' + T.JEUX[j] });
  });

  /* ---------- surapprentissage, réglages, robustesse */
  T.dessin('surapprentissage', ['modeles'], (el, modeles) => {
    const g = P().g, rows = modeles.filter((r) => r.groupe === g && r.famille !== 'repère').map((r) => ({ label: r.nom, v: +(r.mae_test - r.mae_train).toFixed(1), r })).sort((x, y) => y.v - x.v);
    T.barresH(el, rows, { xTitre: 'erreur de test moins erreur d’apprentissage, psi', aria: 'Écart entre l’erreur de test et l’erreur d’apprentissage de chaque modèle du regroupement ' + g,
      bulle: (x) => [[x.label], ['psi sur l’apprentissage', T.f(x.r.mae_train)], ['psi sur le test', T.f(x.r.mae_test)], ['psi en régime à venir', T.f(x.r.mae_avant)]] });
  });
  T.dessin('essais', ['essais'], (el, es) => {
    const rows = es.filter((r) => r.groupe === P().g && r.essais > 1).map((r) => ({ label: r.nom, r, points: [{ s: 0, v: r.mae_retenu }, { s: 1, v: r.mae_pire }] })).sort((x, y) => y.r.mae_pire - y.r.mae_retenu - (x.r.mae_pire - x.r.mae_retenu));
    T.rangs(el, rows, { relier: true, xTitre: 'erreur de validation, psi', series: [{ nom: 'réglage retenu', couleur: T.c(0) }, { nom: 'pire réglage essayé', couleur: T.c(1) }], aria: 'Erreur de validation du meilleur et du pire réglage essayé pour chaque modèle',
      bulle: ({ r }) => [[r.nom + ', ' + r.essais + ' réglages essayés'], ['psi avec ' + r.reglage_retenu, T.f(r.mae_retenu)], ['psi avec ' + r.reglage_pire, T.f(r.mae_pire)], ['psi au réglage médian', T.f(r.mae_mediane)]] });
  });
  T.dessin('bruit', ['robustesse', 'modeles'], (el, ro, modeles) => {
    const g = P().g, { a, b, legende } = duo(modeles);
    const series = d3.groups(ro.filter((r) => r.groupe === g && (r.epreuve === 'bruit' || r.epreuve === 'net')), (r) => r.modele).map(([mo, rs]) => ({ nom: rs[0].nom, accent: mo === a.modele || mo === b.modele, couleur: T.c(mo === a.modele ? 0 : 1), pts: rs.sort((x, y) => x.niveau - y.niveau).map((r) => [String(r.niveau), +r.mae]) }));
    if (!series.some((s) => s.accent)) return el.replaceChildren('L’épreuve porte sur les quinze modèles de base : choisissez-en un.');
    T.courbes(el, series, { h: 280, ordinal: ['0', '1', '2', '5', '10'], unite: ' psi', xTitre: 'niveau de bruit ajouté aux capteurs', yTitre: 'erreur de test, psi', titreBulle: (v) => (v === '0' ? 'sans bruit ajouté' : 'bruit de niveau ' + v), legende, aria: 'Erreur de test selon le bruit ajouté aux capteurs, par modèle' });
  });
  T.dessin('pannes', ['robustesse', 'modeles'], (el, ro, modeles) => {
    const g = P().g, du = ro.filter((r) => r.groupe === g && r.epreuve === 'panne'), bruit = new Map(ro.filter((r) => r.groupe === g && r.epreuve === 'bruit_capteur').map((r) => [r.modele + r.capteur, r.hausse]));
    const caps = [...new Set(du.map((r) => r.capteur))], maxi = d3.quantile(du.map((r) => r.hausse).sort(d3.ascending), 0.9) || 1, dans = new Set(du.map((r) => r.modele));
    T.carte(el, du, { lignes: lignesModeles(modeles, g, (r) => dans.has(r.modele), (x, y) => x.mae_test - y.mae_test), colonnes: caps.map((c) => ({ id: c, nom: c.replace('_psig', '').replace('_psia', '') })), lig: (d) => d.modele, col: (d) => d.capteur, large: 64, tete: 56, clic: choisir,
      fond: () => T.c(1), force: (d) => d.hausse / maxi, texte: (d) => (Math.round(d.hausse) > 0 ? '+' : '') + T.f(Math.round(d.hausse), 0), legende: [{ nom: 'psi d’erreur en plus quand le capteur reste figé à sa valeur médiane', couleur: T.c(1), forme: 'barre' }],
      bulle: (d) => [[d.nom + ', capteur ' + d.capteur], ['psi d’erreur capteur figé', T.f(d.mae)], ['psi de plus que capteur sain', signe(d.hausse)], ['psi de plus avec un bruit de niveau 5 sur ce seul capteur', signe(bruit.get(d.modele + d.capteur))]],
      aria: 'Hausse de l’erreur de test quand un capteur reste figé, par modèle et par capteur, regroupement ' + g });
  });

  /* ---------- quatre vues de plus pour le diagnostic d'un modèle */
  const cas = (modeles) => { const p = P(), mo = T.modele(modeles); return { g: p.g, j: jeu(), w: T.puits(p.g, p.w), m: mo.modele, nom: mo.nom }; };
  const titre = (c) => c.nom + ', ' + T.JEUX[c.j] + ', ' + (c.w === 'tous' ? 'tous les puits' : c.w);
  const vue = (nom, fn) => T.dessin(nom, ['pred', 'modeles'], (el, pred, modeles) => {
    const c = cas(modeles);
    fn(el, c, journees(pred, c.g, c.j, c.w).filter((r) => r[c.m] !== '' && r[c.m] != null).map((r) => ({ puits: r.puits, f: r.fenetre, date: r.date, t: new Date(r.date + 'T00:00:00Z'), y: +r.whp, p: +r[c.m], e: +r[c.m] - +r.whp, loin: r.eloignement === '' || r.eloignement == null ? NaN : +r.eloignement })));
  });
  const parPuits = (c) => (c.w === 'tous' && c.g === 'B' ? { couleur: (d) => T.c(COUL_PUITS[d.puits]), legende: Object.entries(COUL_PUITS).map(([w, i]) => ({ nom: w, couleur: T.c(i) })) } : { couleur: () => T.c(0) });
  vue('par-fenetre', (el, c, js) => {
    const rows = d3.groups(js, (d) => d.puits + ' ' + d.f).map(([k, v]) => ({ x: (c.w === 'tous' && c.g === 'B' ? v[0].puits + ' ' : '') + d3.min(v, (d) => d.date).slice(0, 7), v: d3.mean(v, (d) => Math.abs(d.e)), n: v.length, biais: d3.mean(v, (d) => d.e), couleur: parPuits(c).couleur(v[0]), k }));
    T.barresV(el, rows.map((r, i) => ({ ...r, x: r.x + (rows.findIndex((q) => q.x === r.x) === i ? '' : ' ·') })), { h: 260, yTitre: 'erreur absolue moyenne, psi', xTitre: 'fenêtre (mois d’ouverture)', legende: parPuits(c).legende,
      bulle: (r) => [['fenêtre ' + r.k.split(' ')[1] + ' de ' + r.k.split(' ')[0] + ', ouverte en ' + r.x.replace(' ·', '')], ['psi d’erreur moyenne', T.f(r.v)], ['psi de biais', signe(r.biais)], ['journées', T.f(r.n, 0)]], aria: 'Erreur du modèle fenêtre par fenêtre. ' + titre(c) });
  });
  vue('derive', (el, c, js) => {
    const pts = d3.groups(js.sort((a, b) => a.t - b.t), (d) => d.puits).flatMap(([, v]) => { let s = 0; return v.map((d) => ({ ...d, cumul: (s += d.e) })); });
    T.nuage(el, pts, { h: 280, temps: true, r: 1.8, zero: true, x: (d) => d.t, y: (d) => d.cumul, ...parPuits(c), yTitre: 'somme des résidus, psi',
      bulle: (d) => [[d.puits + ', ' + d3.utcFormat('%d/%m/%Y')(d.t)], ['psi de résidus cumulés', signe(d.cumul)], ['psi ce jour-là', signe(d.e)]], aria: 'Somme cumulée des résidus au fil du temps. ' + titre(c) });
  });
  vue('calibration', (el, c, js) => {
    const tri = js.slice().sort((a, b) => a.p - b.p), k = Math.min(10, Math.max(3, Math.floor(tri.length / 20)));
    const pts = d3.range(k).map((i) => tri.slice(Math.floor((i * tri.length) / k), Math.floor(((i + 1) * tri.length) / k))).filter((t) => t.length).map((t) => ({ p: d3.mean(t, (d) => d.p), y: d3.mean(t, (d) => d.y), n: t.length }));
    const dom = d3.extent(pts.flatMap((d) => [d.p, d.y]));
    T.nuage(el, pts, { h: 280, gros: true, rayon: 5, identite: true, domaineX: dom, domaineY: dom, x: (d) => d.p, y: (d) => d.y, couleur: () => T.c(0), xTitre: 'WHP prédite, moyenne de la tranche, psig', yTitre: 'WHP mesurée, psig',
      bulle: (d) => [['tranche de ' + T.f(d.n, 0) + ' journées'], ['psig prédits en moyenne', T.f(d.p)], ['psig mesurés en moyenne', T.f(d.y)], ['psi d’écart', signe(d.p - d.y)]], aria: 'WHP mesurée moyenne contre WHP prédite moyenne, par tranche de WHP prédite. ' + titre(c) });
  });
  vue('eloignement', (el, c, js) => {
    const rows = [[0, 2, 'moins de 2'], [2, 5, '2 à 5'], [5, 10, '5 à 10'], [10, 25, '10 à 25'], [25, Infinity, 'plus de 25']].map(([a, b, x]) => { const t = js.filter((d) => d.loin >= a && d.loin < b); return { x, v: d3.mean(t, (d) => Math.abs(d.e)), n: t.length, couleur: T.c(0) }; }).filter((r) => r.n >= 5);
    T.barresV(el, rows, { h: 260, valeurs: true, yTitre: 'erreur absolue moyenne, psi', xTitre: 'éloignement du domaine d’apprentissage',
      bulle: (r) => [['éloignement ' + r.x], ['psi d’erreur moyenne', T.f(r.v)], ['journées', T.f(r.n, 0)]], aria: 'Erreur absolue moyenne selon l’éloignement du domaine d’apprentissage. ' + titre(c) });
  });
})();
