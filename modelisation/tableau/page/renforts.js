/* Renforts : un modèle par un autre, puis un regroupement par un autre. */
(() => {
  const P = () => T.p(), jeu = T.jeu, signe = T.signe;
  const sonde = () => (P().s === 'souple' ? 'souple' : 'rigide');
  const SERIES = () => [{ nom: 'régime connu (test)', couleur: T.c(0) }, { nom: 'régime à venir (marche avant)', couleur: T.c(1) }];
  const pt = (r, s) => r && r.ecart != null && isFinite(r.ecart) && { s, v: +r.ecart, bas: +r.ecart_bas, haut: +r.ecart_haut };
  const lire = (r) => (!r ? '—' : signe(r.ecart) + ' psi, de ' + signe(r.ecart_bas) + ' à ' + signe(r.ecart_haut) + ' : ' + r.lecture);
  /* Une ligne par option : son écart à la référence sur le test et en marche avant, avec son intervalle à 95 %. */
  const foret = (el, rows, nom, o) => {
    const rs = d3.groups(rows, nom).map(([label, v]) => {
      const t = v.find((r) => r.jeu === 'test'), a = v.find((r) => r.jeu === 'avant'), points = [pt(t, 0), pt(a, 1)].filter(Boolean), loin = points.filter((p) => Math.abs(p.v) > o.plafond);
      return { label: label + (loin.length ? ' (' + loin.map((p) => (p.v > 0 ? '+' : '') + T.f(p.v, 0)).join(' et ') + ')' : ''), t, a, points };
    }).filter((r) => r.points.length);
    if (!rs.length) return el.replaceChildren('—');
    const v = rs.flatMap((r) => r.points.flatMap((p) => [p.bas, p.haut]));
    T.rangs(el, rs, { ref: 0, pas: 26, domaine: [Math.max(-o.plafond, Math.min(-2, d3.min(v))), Math.min(o.plafond, Math.max(2, d3.max(v)))], series: SERIES(), xTitre: o.xTitre, aria: o.aria,
      bulle: (r) => [[r.label], ...(o.detail && o.detail(r) ? [[o.detail(r)]] : []), ['psi d’erreur en régime connu', T.f(r.t && r.t.mae)], [lire(r.t)], ['psi d’erreur en régime à venir', T.f(r.a && r.a.mae)], [lire(r.a)]] });
  };
  const seul = (g) => (g === 'B' ? 'tous' : g === 'A' ? 'W01' : 'W04');

  /* ---------- un modèle renforcé par un autre */
  T.dessin('renforts', ['renforts'], (el, re) => {
    const g = P().g, rang = { assemblage: 0, hybride: 1, borne: 2 };
    const du = re.filter((r) => r.groupe === g && r.puits === seul(g) && r.jeu !== 'val' && r.renfort !== 'reference').sort((a, b) => rang[a.type] - rang[b.type]);
    foret(el, du, (r) => r.nom, { plafond: 25, xTitre: 'écart à la référence, psi (à gauche : mieux)', detail: (r) => (r.t || r.a).detail,
      aria: 'Écart de chaque renfort au meilleur modèle seul choisi sur la validation, regroupement ' + g });
  });
  T.dessin('poids', ['poids_empilement'], (el, po) => {
    const rows = po.filter((r) => r.groupe === P().g && r.renfort === 'empilement').sort((a, b) => b.poids - a.poids).map((r) => ({ label: r.nom_modele, v: +r.poids, texte: r.poids + ' %', r }));
    T.barresH(el, rows, { mini: 50, xTitre: 'poids dans l’empilement, %', aria: 'Poids de chaque modèle dans l’empilement du regroupement ' + P().g,
      bulle: (x) => [[x.label], ['% du mélange', x.r.poids], ['psi d’erreur de validation, seul', T.f(x.r.mae_val_modele)]] });
  });
  T.dessin('duos', ['paires', 'modeles'], (el, pa, modeles) => {
    const g = P().g, j = jeu(), cases = T.paires(pa, g, j), nm = T.noms(modeles, g), dans = new Set(cases.map((c) => c.a)), choisi = T.modele(modeles).modele;
    const lg = modeles.filter((r) => r.groupe === g && dans.has(r.modele)).sort((a, b) => a['mae_' + j] - b['mae_' + j]).map((r) => ({ id: r.modele, nom: r.nom, accent: r.modele === choisi }));
    const maxi = d3.max(cases, (c) => c.gain_duo) || 1;
    T.carte(el, cases, { lignes: lg, colonnes: lg.map((l) => ({ id: l.id, nom: T.COURTS[l.id] })), lig: (d) => d.a, col: (d) => d.b, clic: (l) => dash.setParams({ m: l.id }),
      fond: (d) => (d.gain_duo > 0 ? T.c(0) : 'var(--cds-chart-muted)'), force: (d) => (d.gain_duo > 0 ? 0.2 + (0.8 * d.gain_duo) / maxi : 0.1), texte: (d) => (d.gain_duo > 0 ? T.f(d.gain_duo) : ''),
      legende: [{ nom: 'psi gagnés par la moyenne des deux sur le meilleur des deux', couleur: T.c(0), forme: 'barre' }, { nom: 'en gris : la moyenne ne fait pas mieux', couleur: 'var(--cds-chart-muted)', forme: 'barre' }],
      bulle: (d) => [[nm.get(d.a) + ' et ' + nm.get(d.b)], ['psi pour leur moyenne', T.f(d.mae_duo)], ['psi pour l’un, ' + T.f(d.mae_b) + ' pour l’autre', T.f(d.mae_a)], ['de corrélation entre leurs résidus', T.f(d.correlation, 2)]],
      aria: 'Gain de la moyenne de deux modèles sur le meilleur des deux, pour chaque paire, regroupement ' + g + ', ' + T.JEUX[j] });
  });
  T.dessin('diversite', ['paires', 'modeles'], (el, pa, modeles) => {
    const g = P().g, j = jeu(), nm = T.noms(modeles, g), pts = pa.filter((r) => r.groupe === g && r.jeu === j);
    T.nuage(el, pts, { h: 300, zero: true, x: (d) => +d.correlation, y: (d) => +d.gain_duo, couleur: () => 'var(--color-fg)', xTitre: 'corrélation entre les résidus des deux modèles', yTitre: 'gain de leur moyenne, psi',
      bulle: (d) => [[nm.get(d.a) + ' et ' + nm.get(d.b)], ['de corrélation entre leurs résidus', T.f(d.correlation, 2)], ['psi de gain pour leur moyenne', signe(d.gain_duo)]],
      aria: 'Gain de la moyenne de deux modèles selon la corrélation de leurs résidus, regroupement ' + g + ', ' + T.JEUX[j] });
  });
  T.dessin('memoire', ['memoire', 'modeles'], (el, me, modeles) => {
    const g = P().g, j = jeu(), mo = T.modele(modeles), du = me.filter((r) => r.groupe === g && r.jeu === j && r.modele === mo.modele).sort((a, b) => a.retard - b.retard);
    if (!du.length) return el.replaceChildren('La mémoire est mesurée sur les quinze modèles de base : choisissez-en un.');
    T.courbes(el, [{ nom: 'sans mémoire', couleur: T.c(1), pts: du.map((r) => [String(r.retard), +r.mae_sans]) }, { nom: 'corrigé par le résidu mesuré', couleur: T.c(0), pts: du.map((r) => [String(r.retard), +r.mae_avec]) }],
      { h: 280, ordinal: du.map((r) => String(r.retard)), unite: ' psi', xTitre: 'ancienneté de la dernière WHP mesurée, jours', yTitre: 'erreur, psi', titreBulle: (v) => 'dernière WHP mesurée il y a ' + v + ' jour' + (v > 1 ? 's' : ''),
        legende: [{ nom: 'sans mémoire', couleur: T.c(1), forme: 'trait' }, { nom: 'corrigé par le résidu mesuré il y a 1 à 7 jours', couleur: T.c(0), forme: 'trait' }], aria: 'Erreur de ' + mo.nom + ' avec et sans correction par le dernier résidu mesuré, selon son ancienneté. ' + T.JEUX[j] });
  });

  /* ---------- recalage, en marche avant stricte : la dernière WHP mesurée donne le niveau, le modèle donne le mouvement */
  T.dessin('recalage-strict', ['memoire_stricte'], (el, ms) => {
    const g = P().g, du = ms.filter((r) => r.groupe === g), m = du.some((r) => r.modele === P().m) ? P().m : 'huber';
    const d = du.filter((r) => r.modele === m).sort((a, b) => a.retard - b.retard), nom = d[0].nom;
    const S = [{ nom: nom + ', sans aucune mesure', couleur: 'var(--cds-chart-muted)', k: 'mae_sans' }, { nom: 'dernière WHP mesurée, recopiée telle quelle', couleur: T.c(1), k: 'mae_recopie' }, { nom: nom + ', recalé sur la dernière WHP mesurée', couleur: T.c(0), k: 'mae_part_1' }];
    T.courbes(el, S.map((s) => ({ nom: s.nom, couleur: s.couleur, pts: d.map((r) => [String(r.retard), +r[s.k]]) })), { h: 320, ordinal: d.map((r) => String(r.retard)), unite: ' psi',
      domaineY: [0, d3.max(d, (r) => Math.max(r.mae_sans, r.mae_recopie, r.mae_part_1)) * 1.08], xTitre: 'âge de la dernière WHP mesurée, jours', yTitre: 'erreur en régime à venir, psi',
      titreBulle: (v) => 'dernière WHP mesurée il y a ' + v + ' jour' + (v > 1 ? 's' : ''), legende: S.map((s) => ({ nom: s.nom, couleur: s.couleur, forme: 'trait' })),
      aria: 'Erreur en marche avant stricte selon l’âge de la dernière WHP mesurée : ' + nom + ' seul, la mesure recopiée, et ' + nom + ' recalé. Regroupement ' + g });
  });

  /* ---------- un regroupement renforcé par un autre */
  T.dessin('transferts', ['transferts'], (el, tr) => {
    const g = P().g, du = tr.filter((r) => r.cible === g && r.sonde === sonde() && r.puits === 'tous' && r.retenu === 'non');
    foret(el, du, (r) => r.option, { plafond: 40, xTitre: 'écart au regroupement seul, psi (à gauche : aide)', aria: 'Écart de chaque aide d’un autre regroupement au regroupement ' + g + ' seul, modèle ' + sonde() });
  });
  T.dessin('inconnu', ['puits_inconnu'], (el, pi) => {
    const M = ['niveau seul', 'puits seul, 30 journées', 'autres puits + niveau', 'autres puits + 30 journées'], du = pi.filter((r) => r.sonde === sonde() && (r.formule === 'colonne' || r.puits === 'W01'));
    const rows = d3.groups(du, (r) => r.puits).sort((a, b) => d3.ascending(a[0], b[0])).map(([w, v]) => ({ label: w + (w === 'W01' ? ' (duse)' : ' (colonne)'), v, points: M.map((m, s) => ({ s, v: +(v.find((r) => r.methode === m) || {}).mae_100_jours })) }));
    T.rangs(el, rows, { pas: 34, aligne: true, xTitre: 'erreur sur les 100 journées suivantes, psi',
      series: [{ nom: 'son niveau seul', couleur: 'var(--cds-chart-muted)' }, { nom: 'un modèle appris sur ses 30 journées', couleur: T.c(1) }, { nom: 'le modèle des autres puits + son niveau', couleur: T.c(0) }, { nom: 'les autres puits + ses 30 journées', couleur: 'var(--color-fg)' }],
      bulle: (r) => [[r.label], ...M.map((m) => { const x = r.v.find((q) => q.methode === m); return ['psi sur 100 jours, ' + T.f(x.mae) + ' sur toute la suite : ' + m, T.f(x.mae_100_jours)]; })],
      aria: 'Erreur sur un puits jamais vu, avec 30 journées de son historique, selon quatre façons de faire, modèle ' + sonde() });
  });
})();
