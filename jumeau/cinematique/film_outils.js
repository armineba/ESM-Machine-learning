// film_outils.js : outils communs aux plans du film (formats, tracés, étiquettes épinglées sur la scène).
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
