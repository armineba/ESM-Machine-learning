/* Panne de jauge : ce que vaut Huber quand la mesure de WHP manque, face à la dernière valeur gardée telle quelle. */
(() => {
  const P = () => T.p();
  T.dessin('panne', ['bascule_pannes'], (el, bp) => {
    const g = P().g, d = bp.filter((r) => r.groupe === g).sort((a, b) => a.jours - b.jours);
    const S = [{ nom: 'dernière WHP gardée', couleur: 'var(--cds-chart-muted)', k: 'figee' }, { nom: 'Huber seul', couleur: T.c(2), k: 'modele' }, { nom: 'dernière perte de charge gardée, sans apprentissage', couleur: T.c(1), k: 'physique' }, { nom: 'Huber recalé au jour de la panne', couleur: T.c(0), k: 'recale' }];
    T.courbes(el, S.map((s) => ({ nom: s.nom, couleur: s.couleur, pts: d.map((r) => [String(r.jours), +r[s.k]]) })), { h: 320, ordinal: d.map((r) => String(r.jours)), unite: ' psi',
      domaineY: [0, d3.max(d, (r) => Math.max(r.figee, r.modele, r.physique, r.recale)) * 1.08], xTitre: 'jours écoulés depuis la panne de la jauge', yTitre: 'erreur sur la WHP, psi',
      titreBulle: (v) => v + ' jour' + (v > 1 ? 's' : '') + ' après la panne', legende: S.map((s) => ({ nom: s.nom, couleur: s.couleur, forme: 'trait' })),
      aria: 'Erreur sur la WHP selon le nombre de jours écoulés depuis la panne de la jauge : dernière WHP gardée, dernière perte de charge gardée, Huber seul, Huber recalé. Regroupement ' + g });
  });
})();
