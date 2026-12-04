/* Surapprentissage : cinq épreuves sur les mêmes journées de test, puis la marche avant refaite en plus dur (stricte, journées brutes). */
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

  /* ---------- marche avant stricte : réglages et choix refaits à chaque tour avec le passé seul */
  T.dessin('stricte', ['marche_stricte', 'modeles'], (el, ms, modeles) => {
    const g = P().g, choisi = T.modele(modeles).modele;
    const rows = ms.filter((r) => r.groupe === g).sort((a, b) => a.mae_stricte - b.mae_stricte).map((r) => ({ label: r.nom, accent: r.modele === choisi, r, points: [{ s: 0, v: r.mae_ordinaire == null ? NaN : +r.mae_ordinaire }, { s: 1, v: +r.mae_stricte }].filter((p) => isFinite(p.v)) }));
    T.rangs(el, rows, { relier: true, pas: 26, domaine: [0, d3.max(rows, (r) => d3.max(r.points, (p) => p.v)) * 1.05], xTitre: 'erreur en régime à venir, psi',
      series: [{ nom: 'réglages choisis une fois, sur toute la validation', couleur: 'var(--cds-chart-muted)' }, { nom: 'tout rechoisi à chaque tour, avec le passé seul', couleur: T.c(0) }],
      bulle: ({ r }) => [[r.nom], ...(r.mae_ordinaire == null ? [] : [['psi, réglages choisis une fois', T.f(r.mae_ordinaire)]]), ['psi, tout rechoisi avec le passé seul', T.f(r.mae_stricte)], ...(r.ic_stricte ? [['intervalle à 95 %, psi : ' + r.ic_stricte]] : []), ...(r.r2_stricte == null ? [] : [['de R², protocole strict', T.f(r.r2_stricte, 3)]])],
      aria: 'Erreur en marche avant de chaque modèle selon que ses réglages ont été choisis une fois ou rechoisis à chaque tour, regroupement ' + g });
  });

  /* ---------- marche avant sur les journées brutes */
  const REGLES = { E2: 'pompe à l’arrêt', E3: 'cible au plancher', E5: 'WHP sous la pression de ligne', E6: 'veille ou lendemain d’un arrêt', E7: 'marche partielle', E8: 'sortie de pompe hors norme', E9: 'cible aberrante', E10: 'pression de ligne ou d’entrée absente' };
  T.dessin('brute', ['marche_brute', 'modeles'], (el, mb, modeles) => {
    const g = P().g, choisi = T.modele(modeles).modele, POP = ['propres', 'temps réel', 'en marche'];
    const rows = d3.groups(mb.filter((r) => r.groupe === g && POP.includes(r.population)), (r) => r.modele).map(([m, rs]) => ({ label: rs[0].nom, accent: m === choisi, rs, points: POP.map((p, i) => ({ s: i, v: +(rs.find((r) => r.population === p) || {}).mae })) })).sort((a, b) => a.points[1].v - b.points[1].v);
    T.rangs(el, rows, { pas: 30, domaine: [0, d3.max(rows, (r) => d3.max(r.points, (p) => p.v)) * 1.05], xTitre: 'erreur en régime à venir, psi',
      series: [{ nom: 'journées du jeu nettoyé', couleur: 'var(--cds-chart-muted)' }, { nom: 'journées brutes, filtre applicable le jour même', couleur: T.c(0) }, { nom: 'journées brutes, pompe en marche, sans autre filtre', couleur: T.c(1) }],
      bulle: (r) => [[r.label], ...POP.map((p) => { const x = r.rs.find((q) => q.population === p); return ['psi sur ' + T.f(x.journees, 0) + ' journées : ' + p, T.f(x.mae)]; })],
      aria: 'Erreur en marche avant de chaque modèle sur les journées nettoyées et sur les journées brutes, regroupement ' + g });
  });
  T.dessin('brute-regles', ['marche_brute', 'modeles'], (el, mb, modeles) => {
    const g = P().g, m = P().m, du = mb.filter((r) => r.groupe === g), v = du.some((r) => r.modele === m) ? m : 'huber';
    const rows = du.filter((r) => r.modele === v && (r.population === 'propres' || (REGLES[r.population] && r.journees >= 3))).map((r) => ({ label: (REGLES[r.population] || 'journées du jeu nettoyé') + ' · ' + T.f(r.journees, 0) + ' j', v: +r.mae, r, couleur: r.population === 'propres' ? 'var(--cds-chart-muted)' : T.c(1) })).sort((a, b) => a.v - b.v);
    T.barresH(el, rows, { xTitre: 'erreur de ' + du.find((r) => r.modele === v).nom + ', psi', aria: 'Erreur du modèle sur les journées que chaque règle de nettoyage écarte, regroupement ' + g,
      bulle: (x) => [[x.label], ['psi d’erreur moyenne', T.f(x.r.mae)], ['psi d’erreur médiane', T.f(x.r.mediane)], ['journées', T.f(x.r.journees, 0)]] });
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
