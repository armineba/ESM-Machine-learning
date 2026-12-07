/* Réglages : tout ce qui a été essayé pour un modèle, et l'erreur de validation de chaque essai. */
(() => {
  const P = () => T.p();
  T.dessin('grille', ['essais_detail'], (el, ed) => {
    const g = P().g, tous = ed.filter((r) => r.groupe === g), m = tous.some((r) => r.modele === P().m) ? P().m : 'huber';
    const d = tous.filter((r) => r.modele === m).sort((a, b) => a.mae_val - b.mae_val);
    if (!d.length) return el.replaceChildren('Ce modèle n’a aucun réglage à choisir.');
    const rows = d.map((r) => ({ label: r.reglages, accent: r.retenu === 'oui', r, points: [{ s: r.retenu === 'oui' ? 1 : 0, v: +r.mae_val }] }));
    T.rangs(el, rows, { pas: 24, domaine: [0, d3.max(d, (r) => r.mae_val) * 1.05], xTitre: 'erreur sur la validation, psi — ' + d[0].nom,
      series: [{ nom: 'réglage essayé', couleur: 'var(--cds-chart-muted)' }, { nom: 'réglage retenu', couleur: T.c(0) }],
      bulle: ({ r }) => [[r.nom], [r.reglages], ['psi d’erreur sur la validation', T.f(r.mae_val, 2)], ['s pour apprendre', T.f(r.temps_s, 2)]],
      aria: 'Erreur de validation de chaque réglage essayé pour ' + d[0].nom + ', regroupement ' + g });
  });
})();
