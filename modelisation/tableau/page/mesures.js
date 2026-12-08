/* RMSE et R² ajusté : par modèle et par puits (Classement), puis selon la façon de regrouper les puits (Nos choix à l'épreuve). */
(() => {
  const P = () => T.p();
  const NOTES = { stricte: 'régime à venir, protocole strict', avant: 'régime à venir, réglages vus une fois', test: 'régime connu (test)', train: 'apprentissage' };
  const PUITS = { A: ['W01'], B: ['W02', 'W03', 'W05'], C: ['W04'] }, QUATRE = ['W02', 'W03', 'W04', 'W05'];
  const SONDES = { huber: 'Huber, le modèle retenu', rigide: 'rigide (régression ridge)', souple: 'souple (arbres boostés)' };
  /* Trois choix propres à ces vues : ils ne changent rien ailleurs dans la page. */
  const etat = { note: 'stricte', sonde: 'huber', jeu: 'avant' };
  const lier = (id, cle, vues) => document.querySelectorAll('#' + id).forEach((s) => { s.value = etat[cle]; s.addEventListener('change', () => { etat[cle] = s.value; vues.forEach((n) => dash.draw(n)); }); });
  lier('f-note', 'note', ['rmse-graphe', 'rmse-table', 'r2-table', 'rmse-note']);
  lier('f-rg-sonde', 'sonde', ['regroupements']);
  lier('f-rg-jeu', 'jeu', ['regroupements']);

  const th = (t, num) => T.el('th', num ? { class: 'tb-num', text: t } : { text: t });
  const td = (t, num) => T.el('td', num ? { class: 'tb-num', text: t } : { text: t });
  const signe = (v) => (v > 0 ? '+' : '') + T.f(v);
  const ecart = (v, bas, haut, lecture) => (v == null ? '—' : signe(v) + ' psi, de ' + signe(bas) + ' à ' + signe(haut) + ' : ' + lecture);
  const table = (el, tete, lignes) => el.replaceChildren(T.el('table', { class: 'tb-table tb-serre' }, T.el('thead', {}, T.el('tr', {}, ...tete)), T.el('tbody', {}, ...lignes)));

  /* ---------- Classement : une ligne par modèle, RMSE de chaque puits et du regroupement, R² et R² ajusté */
  const cas = (mc, g) => [...d3.group(mc.filter((r) => r.groupe === g && r.jeu === etat.note), (r) => r.modele)].map(([modele, rs]) => {
    const de = (w) => rs.find((r) => r.puits === w) || {};
    return { modele, nom: rs[0].nom, de, tous: de('tous'), egal: de('tous_egal') };
  }).sort((a, b) => a.tous.rmse - b.tous.rmse);

  T.dessin('rmse-table', ['mesures_completes', 'modeles'], (el, mc, modeles) => {
    const g = P().g, puits = PUITS[g], multi = puits.length > 1, choisi = T.modele(modeles).modele, psi = (v) => T.f(v) + T.pc(v, g);
    const tete = [th('Modèle'), th(multi ? 'Erreur absolue moyenne, chaque puits pesant autant' : 'Erreur absolue moyenne', 1),
      ...(multi ? [...puits.map((w) => th('RMSE ' + w, 1)), th('RMSE, toutes journées réunies', 1), th('RMSE, chaque puits pesant autant', 1)] : [th('RMSE', 1)]),
      th('RMSE moins celle de Huber' + (multi ? ', toutes journées réunies' : ''))];
    table(el, tete, cas(mc, g).map((c) => {
      const t = c.tous, lu = t.ecart_bas > 0 ? 'fait pire que Huber' : t.ecart_haut < 0 ? 'fait mieux que Huber' : 'écart non établi';
      const dernier = td(c.modele === 'huber' ? 'modèle retenu' : ecart(t.ecart_rmse_huber, t.ecart_bas, t.ecart_haut, lu)); dernier.className = 'tb-ecart';
      const tr = T.el('tr', { 'data-key': t.cle }, td(c.nom), td(psi(multi ? c.egal.mae : t.mae), 1),
        ...(multi ? [...puits.map((w) => td(psi(c.de(w).rmse), 1)), td(psi(t.rmse), 1), td(psi(c.egal.rmse), 1)] : [td(psi(t.rmse), 1)]), dernier);
      if (c.modele === choisi) tr.className = 'tb-ligne-accent';
      return tr;
    }));
  });

  T.dessin('r2-table', ['mesures_completes', 'modeles'], (el, mc, modeles) => {
    const g = P().g, puits = PUITS[g], multi = puits.length > 1, choisi = T.modele(modeles).modele, r2 = (v) => T.f(v, 3);
    const tete = [th('Modèle'), th(multi ? 'R², toutes journées réunies' : 'R²', 1), th(multi ? 'R² ajusté, toutes journées réunies' : 'R² ajusté', 1), ...(multi ? puits.flatMap((w) => [th('R² ' + w, 1), th('R² ajusté ' + w, 1)]) : [])];
    table(el, tete, cas(mc, g).map((c) => {
      const tr = T.el('tr', { 'data-key': c.tous.cle }, td(c.nom), td(r2(c.tous.r2), 1), td(r2(c.tous.r2_ajuste), 1), ...(multi ? puits.flatMap((w) => [td(r2(c.de(w).r2), 1), td(r2(c.de(w).r2_ajuste), 1)]) : []));
      if (c.modele === choisi) tr.className = 'tb-ligne-accent';
      return tr;
    }));
  });

  T.dessin('rmse-note', ['mesures_completes'], (el, mc) => {
    const g = P().g, puits = PUITS[g], h = mc.filter((r) => r.groupe === g && r.jeu === etat.note && r.modele === 'huber'), de = (w) => h.find((r) => r.puits === w) || {};
    el.textContent = 'Note : ' + NOTES[etat.note] + '. ' + T.f(de('tous').n, 0) + ' journées notées' + (puits.length > 1 ? ' (' + puits.map((w) => w + ' : ' + T.f(de(w).n, 0)).join(', ') + ')' : '') +
      '. R² ajusté calculé avec p = ' + T.f(de('tous').p, 0) + ' colonnes ; sans objet pour les deux repères, qui n’en ont aucune. Modèles rangés par RMSE croissante. Pourcentages : part de la WHP médiane du regroupement.';
  });

  T.dessin('rmse-graphe', ['mesures_completes', 'modeles'], (el, mc, modeles) => {
    const g = P().g, choisi = T.modele(modeles).modele, cs = cas(mc, g), plafond = 2.2 * d3.median(cs, (c) => c.tous.rmse);
    T.rangs(el, cs.map((c) => ({ label: c.nom + (c.tous.rmse > plafond ? ' · hors axe' : ''), accent: c.modele === choisi, c, points: [{ s: 0, v: +c.tous.mae }, { s: 1, v: +c.tous.rmse }] })), {
      relier: true, pas: 26, domaine: [0, Math.min(plafond, d3.max(cs, (c) => c.tous.rmse) * 1.05)], xTitre: 'psi, toutes journées réunies', clic: (x) => dash.setParams({ m: x.c.modele }),
      series: [{ nom: 'erreur absolue moyenne', couleur: T.c(0) }, { nom: 'RMSE', couleur: T.c(1) }],
      bulle: ({ c }) => [[c.nom], ['psi d’erreur absolue moyenne' + T.pc(c.tous.mae, g), T.f(c.tous.mae)], ['psi de RMSE' + T.pc(c.tous.rmse, g), T.f(c.tous.rmse)], ['RMSE divisée par l’erreur absolue moyenne', T.f(c.tous.rmse / c.tous.mae, 2)], ['R²', T.f(c.tous.r2, 3)], ['R² ajusté', T.f(c.tous.r2_ajuste, 3)]],
      aria: 'Erreur absolue moyenne et RMSE de chaque modèle du regroupement ' + g + ', ' + NOTES[etat.note] + ', toutes journées réunies',
    });
  });

  /* ---------- Nos choix à l'épreuve : la RMSE de chaque puits selon la façon de regrouper W02 à W05 */
  const ref4 = () => T.ref('W02-W05');
  const pc = (v, ref) => (v == null || !isFinite(v) || !isFinite(ref) ? '' : ' (' + T.f((100 * Math.abs(v)) / ref, 1) + ' %)');
  T.dessin('regroupements', ['regroupements', 'niveaux'], (tb, rg) => {
    const ref = ref4(), psi = (v) => T.f(v) + pc(v, ref);
    const rows = [...d3.group(rg.filter((r) => r.perimetre === 'W02 à W05' && r.sonde === etat.sonde && r.jeu === etat.jeu), (r) => r.partition)]
      .map(([p, rs]) => ({ p, de: (w) => rs.find((r) => r.puits === w) || {} })).sort((a, b) => a.de('tous').rmse - b.de('tous').rmse);
    tb.replaceChildren(...rows.map(({ p, de }) => {
      const t = de('tous'), retenu = t.retenu === 'oui';
      const tr = T.el('tr', { 'data-key': t.cle }, T.el('td', { class: 'tb-fixe', text: p + (retenu ? ' (retenu)' : '') }), ...QUATRE.map((w) => td(psi(de(w).rmse), 1)), td(psi(t.rmse), 1), td(psi(de('tous_egal').rmse), 1),
        td(retenu ? 'regroupement retenu' : ecart(t.ecart_rmse, t.ecart_bas, t.ecart_haut, t.lecture)));
      tr.lastChild.className = 'tb-ecart';
      if (retenu) tr.className = 'tb-ligne-accent';
      return tr;
    }));
  });

  /* W01 : seul, ou appris avec les quatre autres puits (cible WHP − FLP, la seule qu'il puisse partager). */
  T.dessin('regroupements-w01', ['regroupements', 'niveaux'], (tb, rg) => {
    const du = rg.filter((r) => r.perimetre === 'W01' && r.puits === 'W01'), psi = (v) => T.f(v) + T.pc(v, 'A');
    const lignes = [];
    for (const s of Object.keys(SONDES)) for (const j of ['test', 'avant']) {
      const seul = du.find((r) => r.sonde === s && r.jeu === j && r.retenu === 'oui'), avec = du.find((r) => r.sonde === s && r.jeu === j && r.retenu === 'non');
      if (seul && avec) lignes.push(T.el('tr', { 'data-key': avec.cle }, td(SONDES[s]), td(T.JEUX[j]), td(psi(seul.rmse), 1), td(psi(avec.rmse), 1), T.el('td', { class: 'tb-ecart', text: ecart(avec.ecart_rmse, avec.ecart_bas, avec.ecart_haut, avec.lecture.replace('le regroupement retenu', 'W01 seul')) })));
    }
    tb.replaceChildren(...lignes);
  });
})();
