/* Nos choix à l'épreuve : chaque décision contre ses alternatives, à modèle de référence égal. */
(() => {
  const P = () => T.p();
  const sonde = () => (P().s === 'souple' ? 'souple' : 'rigide');
  const SERIES = () => [{ nom: 'régime connu (test)', couleur: T.c(0) }, { nom: 'régime à venir (marche avant)', couleur: T.c(1) }];
  const ecart = (r) => ({ v: +r.ecart, bas: +r.ecart_bas, haut: +r.ecart_haut });
  const signe = (v) => (v > 0 ? '+' : '') + T.f(v);
  const lecture = (r) => r.lecture || (r.retenu === 'oui' ? 'choix retenu' : r.ecart_bas > 0 ? 'fait pire que le choix retenu' : r.ecart_haut < 0 ? 'fait mieux que le choix retenu' : 'écart non établi');
  const lire = (r) => (!r ? '—' : r.retenu === 'oui' ? 'choix retenu' : signe(r.ecart) + ' psi, de ' + signe(r.ecart_bas) + ' à ' + signe(r.ecart_haut) + ' : ' + lecture(r));
  /* L'axe couvre les intervalles, sans dépasser le plafond, et jamais moins de 2 psi de part et d'autre de zéro. */
  const etendue = (rs, plafond) => { const v = rs.flatMap((r) => r.points.flatMap((p) => [p.bas, p.haut])); return [Math.max(-plafond, Math.min(-2, d3.min(v))), Math.min(plafond, Math.max(2, d3.max(v)))]; };
  /* Une ligne par option : son écart au choix retenu sur le test et en marche avant. */
  const lignes = (rows, nom) => d3.groups(rows, nom).map(([label, rs]) => {
    const t = rs.find((r) => r.jeu === 'test'), a = rs.find((r) => r.jeu === 'avant');
    return { label, t, a, accent: (t || a).retenu === 'oui', points: [t && { s: 0, ...ecart(t) }, a && { s: 1, ...ecart(a) }].filter(Boolean) };
  });
  const foret = (el, rs, aria, plafond) => T.rangs(el, rs, { ref: 0, domaine: etendue(rs, plafond), series: SERIES(), xTitre: 'écart au choix retenu, psi (à droite : fait pire)', aria,
    bulle: (r) => [[r.label], ['psi d’erreur en régime connu', T.f(r.t && r.t.mae)], [lire(r.t)], ['psi d’erreur en régime à venir', T.f(r.a && r.a.mae)], [lire(r.a)]] });

  T.dessin('etapes', ['preuves'], (el, pr) => {
    const g = P().g, du = pr.filter((r) => r.preuve === 'etapes' && r.perimetre === g && r.sonde === sonde() && r.puits === 'tous');
    const courts = { 1: 'WHP brute', 2: '+ cible physique', 3: '+ différences', 4: '+ constante' }, x = (r) => courts[r.option[0]];
    T.courbes(el, ['test', 'avant'].map((j, i) => ({ nom: T.JEUX[j], couleur: T.c(i), pts: du.filter((r) => r.jeu === j).map((r) => [x(r), +r.mae]) })), { h: 270, ordinal: Object.values(courts), valeurs: true, yTitre: 'erreur, psi', unite: ' psi',
      legende: SERIES().map((s) => ({ ...s, forme: 'trait' })), aria: 'Erreur du modèle ' + sonde() + ' du regroupement ' + g + ' à chaque étape, de la WHP brute au choix retenu' });
  });

  dash.draw('foret', (el) => {
    const s = dash.data('preuves');
    el.classList.toggle('dash-skeleton', s.status === 'loading');
    if (s.status !== 'ok') return el.replaceChildren(...(s.status === 'loading' ? [] : ['—']));
    const g = P().g, preuve = el.dataset.preuve, du = s.data.filter((r) => r.preuve === preuve && r.perimetre === g && r.sonde === sonde() && r.puits === 'tous' && r.retenu === 'non');
    if (!du.length) return el.replaceChildren(preuve === 'cible' ? 'Sans objet pour W01 : sans Pd fiable, la colonne ne se calcule pas.' : 'Sans objet pour W01 : un seul puits, une seule installation.');
    const rs = lignes(du, (r) => r.option), maxi = d3.max(rs.flatMap((r) => r.points), (p) => Math.abs(p.v)) || 1;
    foret(el, rs, 'Écart de chaque option au choix retenu, épreuve « ' + preuve + ' », regroupement ' + g + ', modèle ' + sonde(), Math.max(4, maxi * 1.5));
  });

  T.dessin('partitions', ['partitions'], (el, pa) => {
    const du = pa.filter((r) => r.sonde === sonde() && r.puits === 'tous');
    const rs = lignes(du, (r) => r.partition).sort((a, b) => a.t.ecart - b.t.ecart);
    foret(el, rs.map((r) => ({ ...r, label: r.label + (r.accent ? ' (retenu)' : '') })), 'Écart de chacune des quinze partitions de W02 à W05 au regroupement retenu, modèle ' + sonde(), 12);
  });

  T.dessin('ecartees', ['journees_ecartees'], (el, je) => {
    const g = P().g, du = je.filter((r) => r.groupe === g && r.sonde === sonde());
    const rows = du.map((r) => ({ label: (g === 'B' ? r.puits + ' · ' : '') + (r.regle.startsWith('journées') ? 'gardées (test)' : 'écartées par ' + r.regle), v: +r.mae, n: +r.n, med: +r.mediane, couleur: r.regle.startsWith('journées') ? 'var(--cds-chart-muted)' : T.c(0) }));
    T.barresH(el, rows, { xTitre: 'erreur absolue moyenne, psi', aria: 'Erreur du modèle ' + sonde() + ' appris sur le jeu net, sur les journées gardées et sur les journées écartées par chaque règle, regroupement ' + g,
      bulle: (r) => [[r.label], ['psi d’erreur moyenne', T.f(r.v)], ['psi d’erreur médiane', T.f(r.med)], ['journées', T.f(r.n, 0)]] });
  });

  T.dessin('w03', ['installation_w03'], (tb, iw) =>
    T.table(tb, iw.filter((r) => r.sonde === sonde()), [{ k: 'sonde' }, { k: 'lecture' }, { k: 'journees', num: 1, f: (v) => T.f(v, 0) }, { k: 'mae', num: 1, f: (v) => T.f(v) }, { k: 'mediane', num: 1, f: (v) => T.f(v) }, { k: 'biais', num: 1, f: (v) => T.f(v) }]));

  /* Sur l'ensemble des modèles : combien de fois chaque hypothèse classique est-elle rejetée ? */
  dash.calc('bilan_tests', {
    inputs: ['tests'], title: 'Hypothèses rejetées, tous modèles', description: 'Part des cas (un modèle ou un repère, un regroupement, tous ses puits, régime connu) où le test de chaque hypothèse est rejeté à 1 %.',
    fn: (tests) => [['Résidus gaussiens', 'shapiro', 'Shapiro-Wilk'], ['Dispersion constante', 'breusch_pagan', 'Breusch-Pagan'], ['Résidus indépendants', 'ljung_box', 'Ljung-Box'], ['Pas de biais', 'moyenne_nulle', 'Moyenne nulle']].map(([hypothese, test, nom]) => {
      const cas = tests.filter((r) => r.test === test && r.jeu === 'test' && r.puits === 'tous'), rejetees = cas.filter((r) => r.lecture === 'rejetée').length;
      return { cle: test, hypothese, test: nom, cas: cas.length, rejetees, part: cas.length ? Math.round((100 * rejetees) / cas.length) : 0 };
    }),
  });
  T.dessin('hypotheses', ['bilan_tests'], (tb, rows) => T.table(tb, rows, [{ k: 'hypothese' }, { k: 'test' }, { k: 'cas', num: 1 }, { k: 'rejetees', num: 1 }, { k: 'part', num: 1 }]));

  T.dessin('decoupage', ['decoupage'], (el, dc) => {
    const rows = dc.map((r) => ({ label: r.decoupage + (r.retenu === 'oui' ? ' (retenu)' : ''), accent: r.retenu === 'oui', r, points: [{ s: 0, v: +r.souple_val }, { s: 1, v: +r.souple_test }] }));
    T.rangs(el, rows, { relier: true, domaine: [0, 40], xTitre: 'erreur du modèle souple, psi', series: [{ nom: 'validation', couleur: 'var(--cds-chart-muted)' }, { nom: 'test', couleur: T.c(0) }],
      bulle: ({ r }) => [[r.decoupage], ['psi en validation', T.f(r.souple_val)], ['psi en test', T.f(r.souple_test)], ['psi d’écart moyen entre validation et test, sur huit modèles', T.f(r.ecart_val_test)]], aria: 'Erreur de validation et de test du modèle souple selon le découpage' });
  });

  T.dessin('recalage', ['recalage', 'modeles'], (el, rc, modeles) => {
    const g = P().g, choisi = T.modele(modeles).modele, noms = new Map(modeles.filter((r) => r.groupe === g).map((r) => [r.modele, r.nom]));
    const rows = rc.filter((r) => r.groupe === g && r.puits === 'tous').sort((a, b) => a.mae_recale - b.mae_recale).map((r) => ({ label: noms.get(r.modele) || r.modele, accent: r.modele === choisi, r, points: [{ s: 0, v: +r.mae_sans }, { s: 1, v: +r.mae_recale }] }));
    T.rangs(el, rows, { relier: true, domaine: [0, d3.max(rows, (r) => r.points[0].v) * 1.05], xTitre: 'erreur en régime à venir, psi', series: [{ nom: 'sans recalage', couleur: T.c(1) }, { nom: 'niveau recalé sur 7 jours', couleur: 'var(--color-fg)' }],
      bulle: ({ label, r }) => [[label], ['psi sans recalage', T.f(r.mae_sans)], ['psi après recalage du niveau', T.f(r.mae_recale)], ['journées, hors les 7 premières de chaque fenêtre', T.f(r.journees, 0)]], aria: 'Erreur en marche avant de chaque modèle du regroupement ' + g + ', avant et après recalage du niveau' });
  });
})();
