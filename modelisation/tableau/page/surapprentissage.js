/* Surapprentissage : cinq épreuves sur les mêmes journées de test, de la plus indulgente à la plus sévère. */
(() => {
  const P = () => T.p();
  const ETAPES = [['apprentissage', 0, 'appris'], ['hasard', 0, 'hasard'], ['test', 0, 'test'], ['embargo', 30, 'embargo 30 j'], ['marche avant', 0, 'marche avant']];
  const du = (su) => su.filter((r) => r.groupe === P().g);
  /* Le modèle mis en avant : celui choisi s'il fait partie des sept éprouvés, sinon k plus proches voisins. */
  const vedette = (su, modeles) => { const m = T.modele(modeles).modele; return du(su).some((r) => r.modele === m) ? m : 'knn'; };
  const noms = (su) => new Map(du(su).map((r) => [r.modele, r.nom]));
  const plafond = (series) => d3.max(series.filter((s) => s.accent !== false), (s) => d3.max(s.pts, (p) => p[1]));

  T.dessin('echelle', ['surapprentissage', 'modeles'], (el, su, modeles) => {
    const v = vedette(su, modeles), nm = noms(su);
    const series = d3.groups(du(su), (r) => r.modele).map(([m, rs]) => ({ nom: nm.get(m), accent: m === v, couleur: T.c(0), pts: ETAPES.map(([e, k, lib]) => [lib, +(rs.find((r) => r.epreuve === e && r.embargo === k) || {}).mae]) }));
    T.courbes(el, series, { h: 320, ordinal: ETAPES.map((e) => e[2]), valeurs: true, unite: ' psi', yTitre: 'erreur, psi', domaineY: [0, plafond(series) * 1.6],
      legende: [{ nom: nm.get(v), couleur: T.c(0), forme: 'trait' }, { nom: 'les six autres modèles', couleur: 'var(--cds-chart-muted)', forme: 'trait' }],
      aria: 'Erreur de ' + nm.get(v) + ' selon la sévérité de l’évaluation, regroupement ' + P().g });
  });

  T.dessin('brouille', ['surapprentissage'], (el, su) => {
    const rows = d3.groups(du(su), (r) => r.modele).map(([m, rs]) => { const b = rs.find((r) => r.epreuve === 'permutation'), t = rs.find((r) => r.epreuve === 'test'); return { label: t.nom, b, t, points: [{ s: 0, v: +b.r2 }, { s: 1, v: +t.r2 }] }; });
    const bas = Math.max(-0.2, Math.floor(d3.min(rows, (r) => r.points[0].v) * 10 - 1) / 10);
    T.rangs(el, rows.map((r) => ({ ...r, label: r.label + (r.points[0].v < bas ? ' (' + T.f(r.points[0].v, 2) + ')' : '') })), { relier: true, domaine: [bas, 1], format: (v) => T.f(v, 2), xTitre: 'R² sur la WHP, journées de test',
      series: [{ nom: 'cible brouillée : plus rien à apprendre', couleur: T.c(1) }, { nom: 'vraie cible', couleur: T.c(0) }],
      bulle: (r) => [[r.t.nom], ['de R² avec la cible brouillée', T.f(r.b.r2, 3)], ['de R² avec la vraie cible', T.f(r.t.r2, 3)], ['psi d’erreur, cible brouillée', T.f(r.b.mae)], ['psi d’erreur, vraie cible', T.f(r.t.mae)], ['de R² au-delà de la constante, cible brouillée', T.f(r.b.r2_net, 2)], ['de R² au-delà de la constante, vraie cible', T.f(r.t.r2_net, 2)]],
      aria: 'R² de test de chaque modèle avec la vraie cible et avec une cible brouillée, regroupement ' + P().g });
  });

  T.dessin('embargo', ['surapprentissage', 'modeles'], (el, su, modeles) => {
    const v = vedette(su, modeles), nm = noms(su), X = ['0', '3', '7', '15', '30', '60'], d = du(su);
    const courbe = (m, ep) => X.map((k) => { const r = d.find((q) => q.modele === m && (k === '0' ? q.epreuve === 'test' : q.epreuve === ep && q.embargo === +k)); return [k, r ? +r.mae : NaN]; });
    const series = [...nm.keys()].filter((m) => m !== v).map((m) => ({ nom: nm.get(m), accent: false, pts: courbe(m, 'embargo') }))
      .concat([{ nom: 'autant de journées retirées, mais au hasard', couleur: T.c(1), pts: courbe(v, 'temoin') }, { nom: nm.get(v) + ', sans ses journées voisines', couleur: T.c(0), pts: courbe(v, 'embargo') }]);
    T.courbes(el, series, { h: 300, ordinal: X, unite: ' psi', xTitre: 'jours retirés de part et d’autre de chaque journée de test', yTitre: 'erreur de test, psi', domaineY: [0, plafond(series) * 1.25],
      titreBulle: (k) => (k === '0' ? 'rien de retiré' : 'à moins de ' + k + ' jours : retiré'),
      legende: [{ nom: nm.get(v) + ', sans ses journées voisines', couleur: T.c(0), forme: 'trait' }, { nom: 'autant de journées retirées, mais au hasard', couleur: T.c(1), forme: 'trait' }, { nom: 'les autres modèles, sans leurs voisines', couleur: 'var(--cds-chart-muted)', forme: 'trait' }],
      aria: 'Erreur de test de ' + nm.get(v) + ' quand on retire de l’apprentissage les journées proches des journées de test, regroupement ' + P().g });
  });

  /* Une courbe par modèle : le HTML dit lequel par data-modele. */
  dash.draw('complexite', (el) => {
    const s = dash.data('complexite');
    el.classList.toggle('dash-skeleton', s.status === 'loading');
    if (s.status !== 'ok') return el.replaceChildren(...(s.status === 'loading' ? [] : ['—']));
    const d = s.data.filter((r) => r.groupe === P().g && r.modele === el.dataset.modele).sort((a, b) => a.rang - b.rang), X = [...new Set(d.map((r) => r.valeur))];
    const J = [['apprentissage', 'var(--cds-chart-muted)'], ['validation', T.c(2)], ['test', T.c(0)], ['marche avant', T.c(1)]];
    T.courbes(el, J.map(([j, couleur]) => ({ nom: j, couleur, pts: d.filter((r) => r.jeu === j).map((r) => [r.valeur, +r.mae]) })), { h: 250, ordinal: X, unite: ' psi', yTitre: 'erreur, psi', ticksY: 4,
      legende: J.map(([nom, couleur]) => ({ nom, couleur, forme: 'trait' })), aria: 'Erreur d’apprentissage, de validation, de test et de marche avant selon la souplesse du modèle ' + el.dataset.modele + ', regroupement ' + P().g });
  });
})();
