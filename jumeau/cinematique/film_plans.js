// film_plans.js : le déroulé. Chaque plan donne sa caméra (vue), ses textes et ses tracés ; frame(t) dessine l'image de l'instant t.
'use strict';
const FPS = 30, W = 1920, HH = 804, TOP = 138, D = DONNEES, SC = D.scenarios, REP = site.reperes;
const fr = (v, d = 1) => v.toFixed(d).replace('.', ','), mil = v => String(Math.round(v)).replace(/\B(?=(\d{3})+(?!\d))/g, ' '), psi = (v, pc) => `${fr(v)} psi (${fr(pc)} %)`;
const e3 = x => lisse(0, 1, x), bez = (a, c, b, x) => add(add(mul(a, (1 - x) * (1 - x)), mul(c, 2 * x * (1 - x))), mul(b, x * x)), rel = (n, v) => add(REP[n].base, v);
SC.s2.ecart = SC.s2.ecart.map((v, i) => i < 13 ? null : v);
const hud = document.getElementById('hud'), COUL = { vraie: '#f3ede1', figee: '#ff6f91', regle: '#6cb6ff', virtuel: '#ffc53d', mesure: '#ff6f91', temoin: '#ffc53d', ecart: '#ff6f91' };
const NOMSERIE = { vraie: 'Pression réelle', figee: 'Dernière valeur gardée', regle: 'Règle physique simple', virtuel: 'Capteur virtuel', mesure: 'Ce que dit la jauge', temoin: 'Témoin (modèle)' };

// ---------------------------------------------------------------- tracés
function chemin(v, X, Y) { let d = '', on = false; v.forEach((y, i) => { if (y == null) { on = false; return; } d += (on ? 'L' : 'M') + X(i).toFixed(1) + ' ' + Y(y).toFixed(1); on = true; }); return d; }
function cadre(id, s, series, o) {                 // un tracé au fil des jours ; rend le SVG et les échelles
  const w = 732, h = o.h || 318, ml = 54, mr = 14, mt = o.mt === undefined ? 30 : o.mt, mb = o.mb === undefined ? 30 : o.mb, n = s.jours, tous = series.flatMap(k => s[k].filter(v => v != null));
  const pas = o.pas || 10, y0 = Math.floor((Math.min(...tous) - 3) / pas) * pas, y1 = Math.ceil((Math.max(...tous) + 3) / pas) * pas, X = i => ml + (w - ml - mr) * i / (n - 1), Y = v => mt + (h - mt - mb) * (1 - (v - y0) / (y1 - y0));
  let g = `<svg id="${id}" viewBox="0 0 ${w} ${h}" width="${w}" height="${h}"><defs><clipPath id="c-${id}"><rect x="0" y="0" width="${ml}" height="${h}"/></clipPath></defs>`;
  if (o.zone) g += `<rect x="${X(o.zone[0] - .5)}" y="${mt}" width="${X(o.zone[1] - .5) - X(o.zone[0] - .5)}" height="${h - mt - mb}" fill="${o.zoneC || 'rgba(255,81,72,.10)'}"/><text x="${X(o.zone[0] - .5) + 8}" y="${h - mb - 9}" class="petit" fill="${o.zoneT || '#ff8f88'}">${o.zoneN}</text>`;
  for (let v = y0; v <= y1 + 1e-6; v += o.grad || pas) g += `<line x1="${ml}" x2="${w - mr}" y1="${Y(v)}" y2="${Y(v)}" stroke="rgba(255,255,255,${v === 0 && o.zero ? .45 : .10})"/><text x="${ml - 9}" y="${Y(v) + 5}" text-anchor="end" class="axe">${v}</text>`;
  if (!o.sansUnite) g += `<text x="${ml - 9}" y="${mt - 12}" text-anchor="end" class="axe">psi</text>`;
  for (const [i, t] of o.jours || []) g += `<line x1="${X(i)}" x2="${X(i)}" y1="${h - mb}" y2="${h - mb + 5}" stroke="rgba(255,255,255,.4)"/><text x="${X(i)}" y="${h - mb + 21}" text-anchor="middle" class="axe">${t}</text>`;
  (o.evenements || []).forEach((e, k) => { g += `<g class="ev" data-j="${e.jour}"><line x1="${X(e.jour)}" x2="${X(e.jour)}" y1="${mt + 4}" y2="${h - mb}" stroke="rgba(255,255,255,.35)" stroke-dasharray="3 5"/><text x="${X(e.jour) + (e.gauche ? -7 : 7)}" y="${mt + 16 + (k % 2) * 19}" class="petit" ${e.gauche ? 'text-anchor="end"' : ''}>${e.texte}</text></g>`; });
  for (const [v, t] of o.seuils || []) g += `<line x1="${ml}" x2="${w - mr}" y1="${Y(v)}" y2="${Y(v)}" stroke="#ffc53d" stroke-dasharray="7 6" stroke-width="1.5" opacity=".8"/>` + (t ? `<text x="${ml + 8}" y="${Y(v) - 7}" class="petit" fill="#ffc53d">${t}</text>` : '');
  g += `<g clip-path="url(#c-${id})">`;
  for (const k of series) g += k === 'mesurePts' ? '' : `<path d="${chemin(s[k], X, Y)}" fill="none" stroke="${COUL[k]}" stroke-width="${k === 'vraie' ? 2.2 : 3}" ${k === 'figee' ? 'stroke-dasharray="9 7"' : ''} stroke-linejoin="round" stroke-linecap="round"/>`;
  if (o.points) g += s[o.points].map((v, i) => v == null ? '' : `<circle cx="${X(i)}" cy="${Y(v)}" r="2.6" fill="#f3ede1"/>`).join('');
  g += `</g><line class="cur" x1="0" x2="0" y1="${mt}" y2="${h - mb}" stroke="rgba(255,255,255,.55)"/>` + series.map(k => `<circle class="pt" data-k="${k}" r="5" fill="${COUL[k]}" stroke="#0b0f14" stroke-width="2"/>`).join('') + '</svg>';
  return { svg: g, X, Y, ml, w, id, series, s };
}
function avance(c, jour) {                          // révèle le tracé jusqu'au jour donné
  const el = document.getElementById(c.id), i = Math.max(0, Math.min(c.s.jours - 1, jour)), x = c.X(i); el.querySelector('clipPath rect').setAttribute('width', x + 1.5);
  const cur = el.querySelector('.cur'); cur.setAttribute('x1', x); cur.setAttribute('x2', x);
  const j0 = Math.floor(i), f = i - j0;
  el.querySelectorAll('.pt').forEach(p => { const v = c.s[p.dataset.k], a = v[j0], b = v[Math.min(j0 + 1, v.length - 1)]; if (a == null) { p.style.display = 'none'; return; } const y = b == null ? a : a + (b - a) * f; p.style.display = ''; p.setAttribute('cx', x); p.setAttribute('cy', c.Y(y)); });
  el.querySelectorAll('.ev').forEach(g => g.style.opacity = sat((i - +g.dataset.j + .6) * 1.5));
  return j0;
}
const legende = (id, series) => `<div class="leg" id="${id}">` + series.map(k => `<span><i style="background:${COUL[k]}${k === 'figee' ? ';background:repeating-linear-gradient(90deg,' + COUL[k] + ' 0 8px,transparent 8px 13px)' : ''}"></i>${NOMSERIE[k]} <b data-k="${k}"></b></span>`).join('') + '</div>';
function valeurs(id, s, j) { document.getElementById(id).querySelectorAll('b').forEach(b => { const v = s[b.dataset.k][j]; b.textContent = v == null ? '' : Math.round(v) + ' psi'; }); }

// ---------------------------------------------------------------- éléments épinglés sur la scène
function proj(p, o) { const [x, y, ok] = moteur.ecran(p), z = o.zoomE || [W / 2, HH / 2, 1]; return [(x - z[0]) * z[2] + z[0], (y - z[1]) * z[2] + z[1] + TOP, ok && x > -200 && x < W + 200]; }
const etiquette = (n, t, extra = '', haut = 0) => `<div class="tag${haut ? ' h2' : ''}" data-n="${n}" data-t="${t}"><b>${n}</b>${extra}<i></i></div>`;
const rappel = (cle, t, dx, dy, texte, c = '') => `<div class="cal ${c}" data-p="${cle}" data-t="${t}" data-d="${dx},${dy}"><svg width="1" height="1" overflow="visible"><line x1="0" y1="0" x2="${dx}" y2="${dy}" stroke="currentColor" stroke-width="1.5"/><circle r="5" fill="currentColor"/></svg><span style="left:${dx}px;top:${dy}px" class="${dx < 0 ? 'g' : 'd'}">${texte}</span></div>`;
function epingles(sec, pts, o) {
  sec.querySelectorAll('.tag').forEach(el => { const r = REP[el.dataset.n], [x, y, ok] = proj([r.base[0], r.haut + 2.2, r.base[2]], o); el.style.left = x + 'px'; el.style.top = y + 'px'; el.style.visibility = ok ? '' : 'hidden'; });
  sec.querySelectorAll('.cal, .halo').forEach(el => { const [x, y, ok] = proj(pts[el.dataset.p], o); el.style.left = x + 'px'; el.style.top = y + 'px'; el.style.visibility = ok && y > TOP + 6 && y < TOP + HH - 6 ? '' : 'hidden'; });
}

// ---------------------------------------------------------------- les plans
const O5 = REP.W05.base, O3 = REP.W03.base, O4 = REP.W04.base, CENTRE = [0, 0, 40];
const bandeau = (num, titre) => `<p class="num">${num}</p><h2>${titre}</h2>`;
const chiffre = (c, v, t) => `<div class="chi"><b style="color:${c}">${v}</b><span>${t}</span></div>`;
function scenario(o) {                              // plan de scénario : arrivée sur le puits, puis image fixe et tracé qui avance
  const s = SC[o.cle], B = REP[s.puits].base, fin = o.arr, C = o.graphe(s);
  return {
    id: o.cle, dur: o.dur, chap: o.chap, leg: o.leg,
    html: `<div class="pan">${bandeau(o.chap, o.titre)}<p class="jour" id="j-${o.cle}"></p>${C.map(c => c.avant || '').join('')}${C.map(c => (c.titre ? `<p class="soustitre">${c.titre}</p>` : '') + c.c.svg).join('')}<div class="res" data-t="${o.tRes},${o.dur}">${o.res}</div></div><div class="halo" data-p="feu"></div>` + rappel('jauge', `${o.tJ},${o.dur}`, -150, -70, o.alerte, 'alerte'),
    etat: u => { const j = (s.jours - 1) * sat((u - fin) / (o.tFin - fin)); return [j, o.etat(j, s)]; },
    vue(u) {
      const x = e3(u / fin), pos = mix3(add(B, o.de), add(B, o.a), x), cible = add(B, o.cible), [j, et] = this.etat(u), base = { pos, cible, fov: 38, focus: len(sub(pos, add(B, [0, 2.5, 0]))), ouv: 1.1, h: o.h, centre: B, rayon: 24, feux: { [s.puits]: et } };
      if (u < fin) return Object.assign(base, { sous: 2 });
      const z = 1 + .055 * e3((u - fin) / (o.dur - fin)); return Object.assign(base, { sous: 8, fige: o.cle + et, zoomP: REP[s.puits].croix, zoomS: z });
    },
    maj(u, sec, vu) {
      const [j, et] = this.etat(u); let j0 = 0; for (const c of C) j0 = avance(c.c, j); for (const c of C) if (c.leg) valeurs(c.leg, s, j0);
      document.getElementById('j-' + o.cle).innerHTML = o.jour(j0, s);
      const h = sec.querySelector('.halo'); h.style.background = `radial-gradient(circle, ${et === 'ok' ? 'rgba(60,255,120,.55)' : et === 'doute' ? 'rgba(255,170,30,.75)' : 'rgba(255,60,40,.8)'} 0%, transparent 62%)`; h.style.opacity = et === 'ok' ? .35 : .55 + .45 * Math.sin(u * 7);
      sec.querySelector('.alerte').style.opacity = et === 'ok' ? 0 : lisse(0, .5, u - fin);
      epingles(sec, REP[s.puits], vu);
    },
  };
}
const J = (s, pas) => { const o = []; for (let k = -Math.floor((s.debut - 1) / pas) * pas; s.debut - 1 + k < s.jours; k += pas) o.push([s.debut - 1 + k, k === 0 ? 'J' : (k > 0 ? 'J+' : 'J−') + Math.abs(k)]); return o; };
const PLANS = [
  { id: 'titre', dur: 7, chap: '', leg: [],
    html: `<div class="titre" data-t="0.9,6.5"><h1>Cinq puits.<br>Une pression<br>à ne jamais<br>perdre de vue.</h1><p>Prédire la pression de tête de puits à pompe immergée,<br>par apprentissage automatique. Projet ESM 2026.</p></div>`,
    vue(u) { const x = e3(u / 7), pos = mix3(add(O5, [9.6, 1.0, 6.5]), add(O5, [8.1, 1.55, 5.3]), x); return { pos, cible: add(O5, [-3.6, 3.0, -.6]), fov: 36, focus: len(sub(pos, add(O5, [0, 2.5, 0]))), ouv: 1.5, h: .15, centre: O5, rayon: 26, sous: 2 }; } },
  { id: 'champ', dur: 13, chap: 'Le champ', leg: [[.8, 6.2, 'Cinq puits de pétrole, chacun équipé d’une pompe électrique immergée (ESP)'], [6.6, 12.6, '9 469 journées de mesures, de 1986 à 1996, servent à entraîner puis à juger le modèle']],
    html: NOMS.map((n, k) => etiquette(n, `${2.2 + k * .55},12.6`, `<span>WHP ${D.puits[n].whp} psi</span><span>${mil(D.puits[n].huile)} barils/jour</span>`, k % 2)).join('') + `<p class="note" data-t="2.4,12.6">Pression de tête et débit d’huile : médianes de l’historique</p>`,
    vue(u) { const x = e3(u / 13); return { pos: bez([330, 72, 300], [70, 100, 390], [-215, 56, 245], x), cible: mix3([70, 0, 5], [-55, 0, 5], x), fov: 40, h: .18, centre: CENTRE, rayon: 280, sous: 2 }; },
    maj(u, sec, vu) { epingles(sec, {}, vu); } },
  { id: 'tete', dur: 11, chap: 'Le puits', leg: [[.6, 5.2, 'En surface, un puits ESP tient en un arbre de vannes. Sa pression en tête, la WHP, sert à le piloter.'], [5.6, 10.6, 'Une seule jauge la mesure. Si elle se tait ou dérive, l’exploitant pilote à l’aveugle.']],
    html: rappel('jauge', '1.4,10.6', -170, -60, 'Jauge de pression de tête : WHP') + rappel('duse', '2.8,10.6', 150, -110, 'Duse : règle le débit') + rappel('ligne', '4.0,10.6', -150, 78, 'Ligne de production : pression FLP') + rappel('cable', '5.2,10.6', -190, 60, 'Câble électrique de la pompe de fond'),
    vue(u) { const x = e3(u / 11), a = mixn(-.62, .66, x), pos = add(O5, [Math.sin(a) * 8.8, 1.25 + .9 * x, Math.cos(a) * 8.8]); return { pos, cible: add(O5, [0, 2.55, 0]), fov: 36, focus: 8.8, ouv: 1.1, h: .3, centre: O5, rayon: 18, sous: 2 }; },
    maj(u, sec, vu) { epingles(sec, REP.W05, vu); } },
  { id: 'descente', dur: 13, chap: 'Au fond du puits', leg: [[.6, 6, 'La pompe travaille au fond du puits, au bout du tube de production.'], [6.4, 12.6, 'Sur quatre puits, WHP = Pd − perte de charge dans la colonne. Le modèle apprend cette perte de charge.']],
    html: rappel('mano', '.5,2.4', 190, -40, 'WHP, en tête de puits') + rappel('pd', '8.6,12.7', 220, -50, 'Refoulement : pression Pd') + rappel('pompe', '9.2,12.7', 230, 0, 'Pompe à étages') + rappel('pi', '9.8,12.7', -220, 20, 'Aspiration : pression Pi') + rappel('moteur', '10.4,12.7', 230, 30, 'Moteur électrique') + `<p class="note" data-t="1,12.6">Échelle non respectée</p>`,
    vue(u) { const q = lisse(1.4, 8.4, u), r = lisse(8.4, 13, u), y = 3.6 - 107.9 * q - .1 * r; return { coupe: 1, pos: [mixn(12, 6.5, q) - 1.0 * r, y + 1.4 * (1 - q) + .3, mixn(22, 15.8, q) - 1.4 * r], cible: [0, y, 0], fov: 40, rayon: 30, sous: 2 }; },
    maj(u, sec, vu) { epingles(sec, coupe.reperes, vu); } },
  { id: 'modele', dur: 12, chap: 'Le modèle', leg: [[.8, 5.6, 'Quinze modèles comparés, un seul retenu par regroupement de puits. Pas d’empilement.'], [6, 11.6, 'Les notes viennent de journées que le modèle n’a jamais vues, réglages compris.']],
    html: `<div class="pan">${bandeau('Le modèle', 'Un modèle simple, jugé sévèrement')}<ul class="etapes"><li data-t="1.0,12">15 modèles essayés, du plus simple au plus souple</li><li data-t="2.0,12">Réglages choisis par grille, sur des journées de validation</li><li data-t="3.0,12">Note finale sur des journées à venir, jamais vues</li><li data-t="4.0,12">Retenu : Huber, un modèle linéaire robuste aux mesures aberrantes</li></ul>
      <p class="soustitre" data-t="5.4,12">Erreur moyenne sur la pression de tête</p><div class="barres" data-t="5.4,12">` + [['W01', 'A', 20.4], ['W02, W03, W05', 'B', 29.5], ['W04', 'C', 60.4]].map(([n, g, c], k) => `<div class="rang"><em>${n}</em><div><i class="b1" data-k="${k}" data-w="${D.modele[g].mae / 60.4}"></i><span>${psi(D.modele[g].mae, D.modele[g].pc)} avec Huber${g === 'B' ? ', R² 0,979' : ''}</span></div><div><i class="b0" data-k="${k}" data-w="${c / 60.4}"></i><span>${psi(c, c / { A: 198.5, B: 271.5, C: 392.4 }[g] * 100)} sans modèle</span></div></div>`).join('') + `</div></div>`,
    vue(u) { const x = e3(u / 12); return { pos: mix3([-152, 6.5, 100], [-100, 9, 94], x), cible: mix3([-152, 11, 0], [-112, 8, -5], x), fov: 40, h: .4, centre: [-140, 0, 20], rayon: 100, sous: 2 }; },
    maj(u, sec) { sec.querySelectorAll('.barres i').forEach(b => b.style.width = 300 * +b.dataset.w * e3((u - 5.8 - .35 * +b.dataset.k) / 1.2) + 'px'); } },
  scenario({ cle: 's1', dur: 15, chap: 'Scénario 1', titre: 'La jauge de W05 se tait pendant 21 jours', h: .55, arr: 3.5, tFin: 10.4, tRes: 10.9, tJ: 3.5, alerte: 'Jauge muette',
    de: [15, 3.6, 13], a: [7.6, 1.45, 6.6], cible: [1.97, 2.6, -2.26],
    leg: [[.8, 6, 'La jauge se tait. Garder sa dernière valeur ne suit pas les manœuvres sur le puits.'], [6.4, 10.5, 'Le capteur virtuel, recalé sur la dernière mesure, continue de suivre la pression.'], [10.9, 14.6, 'Écarts moyens mesurés sur l’historique, sur des journées jamais vues. Courbes : scénario simulé.']],
    graphe: s => [{ leg: 'l-s1', avant: legende('l-s1', ['vraie', 'virtuel', 'figee']), c: cadre('g-s1', s, ['vraie', 'figee', 'virtuel'], { zone: [s.debut, s.fin], zoneN: 'jauge muette', jours: J(s, 7), evenements: s.evenements, points: 'mesure' }) }],
    etat: (j, s) => j >= s.debut && j < s.fin ? 'panne' : 'ok', jour: (j, s) => j < s.debut ? 'Jauge en service' : j < s.fin ? `Jour ${j - s.debut + 1} sans jauge` : 'Jauge réparée',
    res: `<p>Après 21 jours sans jauge</p>` + chiffre(COUL.virtuel, psi(SC.s1.mesure_virtuel, SC.s1.pc_virtuel), 'd’écart avec le capteur virtuel') + chiffre(COUL.figee, psi(SC.s1.mesure_fige, SC.s1.pc_fige), 'en gardant la dernière valeur') }),
  scenario({ cle: 's2', dur: 13, chap: 'Scénario 2', titre: 'La jauge de W03 dérive de 5 psi par jour (1,8 %)', h: .75, arr: 3.2, tFin: 9.0, tRes: 9.4, tJ: 5.2, alerte: 'Jauge en dérive',
    de: [-9, 3.4, 17], a: [-1.5, 1.4, 10.5], cible: [3.0, 2.65, .4],
    leg: [[.8, 5.6, 'La jauge ne tombe pas en panne : elle ment un peu plus chaque jour.'], [6.0, 9.2, 'Le modèle sert de témoin. Deux jours de suite hors seuil, et le doute est levé.'], [9.6, 12.6, 'Délai médian et fausses alertes mesurés sur l’historique. Courbes : scénario simulé.']],
    graphe: s => [{ leg: 'l-s2', avant: legende('l-s2', ['mesure', 'temoin']), c: cadre('g-s2', s, ['mesure', 'temoin'], { h: 188, mb: 10, pas: 20, zone: [s.debut, s.jours], zoneN: 'la jauge dérive', zoneC: 'rgba(255,170,30,.09)', zoneT: '#ffc56a' }) },
      { titre: 'Écart entre la jauge et le témoin', c: cadre('g-s2b', s, ['ecart'], { h: 150, mt: 14, pas: 20, zero: true, sansUnite: true, jours: [[s.debut - 21, 'J−21'], [s.debut - 14, 'J−14'], [s.debut - 7, 'J−7'], [s.debut, 'J'], [s.debut + 7, 'J+7'], [s.debut + 14, 'J+14']], seuils: [[15, 'seuil : 15 psi (5,5 %)'], [-15, '']], evenements: [{ jour: s.vu, texte: 'doute levé', gauche: true }] }) }],
    etat: (j, s) => j >= s.vu ? 'doute' : 'ok', jour: (j, s) => j < s.debut ? 'Jauge juste' : j < s.vu ? `Jour ${j - s.debut + 1} de dérive` : 'Capteur virtuel en relais',
    res: `<p>Dérive repérée en</p>` + chiffre(COUL.virtuel, `${SC.s2.delai} jours`, 'délai médian, seuil de 15 psi (5,5 %) deux jours de suite') + chiffre('#f3ede1', `${fr(SC.s2.fausses_alertes)} par an`, 'fausses alertes') }),
  scenario({ cle: 's3', dur: 15, chap: 'Scénario 3', titre: 'La jauge de W04 se tait pendant 100 jours', h: .95, arr: 3.5, tFin: 10.6, tRes: 11.0, tJ: 3.5, alerte: 'Jauge muette',
    de: [13, 4.2, 12], a: [6.2, 1.35, 7.4], cible: [2.3, 2.7, -1.9],
    leg: [[.8, 6, 'Fréquence de la pompe, arrivée d’eau, réglage de duse : en cent jours, le puits change.'], [6.4, 10.7, 'Une règle physique simple tient quelques jours. Le modèle appris tient la distance.'], [11.1, 14.6, `Sans estimation fiable : piloter à l’aveugle, ou arrêter un puits de ${mil(D.puits.W04.huile)} barils par jour (débit médian de W04).`]],
    graphe: s => [{ leg: 'l-s3', avant: legende('l-s3', ['vraie', 'virtuel', 'regle', 'figee']), c: cadre('g-s3', s, ['vraie', 'figee', 'regle', 'virtuel'], { pas: 20, zone: [s.debut, s.fin], zoneN: 'jauge muette', jours: J(s, 20), evenements: s.evenements, points: 'mesure' }) }],
    etat: (j, s) => j >= s.debut && j < s.fin ? 'panne' : 'ok', jour: (j, s) => j < s.debut ? 'Jauge en service' : j < s.fin ? `Jour ${j - s.debut + 1} sans jauge` : 'Jauge réparée',
    res: `<p>Après 100 jours sans jauge</p>` + chiffre(COUL.virtuel, psi(SC.s3.mesure_virtuel, SC.s3.pc_virtuel), 'capteur virtuel') + chiffre(COUL.regle, psi(SC.s3.mesure_regle, SC.s3.pc_regle), 'règle physique simple') + chiffre(COUL.figee, psi(SC.s3.mesure_fige, SC.s3.pc_fige), 'dernière valeur gardée') }),
  { id: 'bilan', dur: 14, chap: 'Bilan', leg: [[.8, 13.4, 'Un modèle linéaire, vérifié sur des journées jamais vues, utile là où il a été mesuré utile.']],
    html: NOMS.map((n, k) => etiquette(n, '1.5,14', '', k % 2)).join('') + `<div class="pan gauche" data-t="1.4,14"><h2>Ce que le modèle apporte</h2><ul class="etapes"><li data-t="2.0,14">Un témoin pour chaque jauge : une dérive de 5 psi par jour (1,3 à 2,5 %) est repérée en 6 à 8 jours</li><li data-t="3.4,14">Une pression estimée quand la jauge se tait : ${psi(SC.s1.mesure_virtuel, SC.s1.pc_virtuel)} d’écart après 21 jours, ${psi(SC.s3.mesure_virtuel, SC.s3.pc_virtuel)} après 100 jours sur W04</li><li data-t="4.8,14">Sans aucune mesure récente : ${psi(D.sans_mesure.B[0], D.modele.B.pc)} d’erreur au lieu de ${psi(29.5, 10.9)} sur W02, W03 et W05</li></ul></div>
      <div class="pan droite" data-t="6.0,14"><h2>Ses limites</h2><ul class="etapes"><li data-t="6.6,14">Sur W01, W02, W03 et W05, une règle physique simple fait aussi bien pendant la panne. L’apprentissage fait la différence sur W04.</li><li data-t="8.0,14">Une jauge figée reste difficile à repérer tant que le puits ne bouge pas : 3 à 7 fois sur 10 en 28 jours</li><li data-t="9.4,14">Sur W01, le modèle fait à peine mieux que sans modèle : ${psi(D.modele.A.mae, D.modele.A.pc)} contre ${psi(20.4, 10.3)}</li></ul></div>`,
    vue(u) { const x = e3(u / 6), o = { pos: mix3([25, 30, 205], [62, 60, 322], x), cible: [0, 2, 62], fov: 42, h: 1, centre: CENTRE, rayon: 280, fondu: lisse(0, .5, u) }; return u < 6 ? Object.assign(o, { sous: 2 }) : Object.assign(o, { sous: 8, fige: 'bilan', zoomP: [0, 2, 62], zoomS: 1 + .04 * e3((u - 6) / 12) }); },
    maj(u, sec, vu) { epingles(sec, {}, vu); } },
  { id: 'fin', dur: 4, chap: '', leg: [],
    html: `<div class="fin" data-t="0.5,3.7"><h1>Projet ESM 2026</h1><p>Pression de tête de cinq puits ESP : modèle, vérifications et scénarios</p><p class="petit">Décor et scénarios simulés. Chiffres mesurés sur l’historique des puits, sur des journées jamais vues.</p></div>`,
    vue(u) { return { pos: [62, 60, 322], cible: [0, 2, 62], fov: 42, h: 1, centre: CENTRE, rayon: 280, sous: 8, fige: 'bilan', zoomP: [0, 2, 62], zoomS: 1 + .04 * e3((8 + u) / 12), fondu: mixn(1, .22, lisse(0, .9, u)) * (1 - lisse(3.4, 4, u)) }; } },
];
const DUREE = PLANS.reduce((a, p) => a + p.dur, 0); window.DUREE = DUREE; window.PLANS = PLANS.map(p => [p.id, p.dur]);
hud.innerHTML = `<div id="haut"><span>Projet ESM 2026</span><span id="chap"></span></div>` + PLANS.map(p => `<section id="p-${p.id}">${p.html}${p.leg.map(l => `<p class="bas" data-t="${l[0]},${l[1]}">${l[2]}</p>`).join('')}</section>`).join('');
const SEC = PLANS.map(p => document.getElementById('p-' + p.id)), TEMPS = SEC.map(s => [...s.querySelectorAll('[data-t]')].map(el => [el, ...el.dataset.t.split(',').map(Number)]));
window.frame = t => {
  const d0 = performance.now(); let i = 0, a = 0; while (i < PLANS.length - 1 && t >= a + PLANS[i].dur) a += PLANS[i++].dur;
  const P = PLANS[i], u = t - a, o = P.vue(u); o.t = t; o.image = Math.round(t * FPS); if (o.fondu === undefined) o.fondu = lisse(0, .5, u) * (1 - lisse(P.dur - .4, P.dur, u));
  if (o.zoomS) { moteur.viser({ pos: o.pos, cible: o.cible, fov: (o.fov || 40) * Math.PI / 180 }); const [x, y] = moteur.ecran(o.zoomP); o.zoomE = [x, y, o.zoomS]; o.zoom = [x / W, 1 - y / HH, o.zoomS]; }
  scene3d(o);
  SEC.forEach((s, k) => s.style.display = k === i ? '' : 'none'); const voile = P.id === 'fin' ? 1 : o.fondu; SEC[i].style.opacity = voile; document.getElementById('haut').style.opacity = P.chap ? Math.min(voile, 1 - lisse(P.dur - .4, P.dur, u)) * .9 : 0; document.getElementById('chap').textContent = P.chap;
  for (const [el, t0, t1] of TEMPS[i]) { const x = lisse(t0, t0 + .55, u), y = 1 - lisse(t1 - .4, t1, u); el.style.opacity = x * y; el.style.setProperty('--dy', (1 - x) * 14 + 'px'); }
  if (P.maj) P.maj(u, SEC[i], o);
  return Math.round(performance.now() - d0);
};
window.vue = o => { const d0 = performance.now(); scene3d(o); return Math.round(performance.now() - d0) + ' ms, ' + JSON.stringify(moteur.compte()); };
window.pret = true;
