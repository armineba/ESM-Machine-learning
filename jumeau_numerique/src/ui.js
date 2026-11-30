(async function () {
  const $ = id => document.getElementById(id);
  let D;
  try { const r = await fetch('jumeau.json'); if (!r.ok) throw new Error('HTTP ' + r.status); D = await r.json(); }
  catch (e) { const z = $('erreur'); z.hidden = false; z.textContent = 'Les données du modèle (jumeau.json) n’ont pas pu être chargées : ' + e.message + '. Rechargez la page.'; return; }
  Core.init(D);
  const W = Core.puits, NOM = w => 'P-' + (W.indexOf(w) + 1), P = D.preuves;
  const nf = new Intl.NumberFormat('fr-FR', { maximumFractionDigits: 0 }), n1 = new Intl.NumberFormat('fr-FR', { minimumFractionDigits: 1, maximumFractionDigits: 1 });
  const f0 = v => nf.format(Math.round(v)), f1 = v => n1.format(v), sg = v => (v >= 0 ? '+' : '−') + f0(Math.abs(v));
  const calme = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const C = { encre: '#14222d', sourd: '#55646f', trait: '#c7d1d7', craie: '#e8eef1', craie2: '#9fb0ba', filon: '#33414b', mod: '#6b4fe0', modN: '#9b8af5', huile: '#c9860f', huileN: '#d08f25', eau: '#1f87a8', eauN: '#3a9fc0', al: '#d93f45', alN: '#f06a6f' };

  const demo = () => [{ jour: 12, w: 'W05', type: 'derive', vitesse: 2.5 }, { jour: 48, w: 'W02', type: 'depots', vitesse: 2 }, { jour: 96, w: 'W04', type: 'eau', delta: 12, tau: 20 }];
  const S = { cfg: Object.assign({}, Core.DEFAUT, { scen: demo(), cons: [] }), sim: null, jour: 30, lecture: !calme, vit: 0, monde: 'A', sel: 4, plonge: false };
  const VIT = [2, 6, 16];
  const HJ = () => S.sim.H, d = () => Math.min(HJ() - 1, Math.max(0, Math.floor(S.jour)));
  const monde = () => S.sim.puits[W[S.sel]][S.monde];

  /* ---------- petits outils de tracé ---------- */
  const X = (v, a, b, r0, r1) => r0 + ((v - a) / (b - a || 1)) * (r1 - r0);
  function pas(lo, hi, n) { const raw = (hi - lo) / n, p = Math.pow(10, Math.floor(Math.log10(raw))), m = raw / p, st = (m < 1.5 ? 1 : m < 3.5 ? 2 : m < 7.5 ? 5 : 10) * p, out = []; for (let v = Math.ceil(lo / st) * st; v <= hi + 1e-9; v += st) out.push(Math.round(v / st) * st); return out; }
  const larg = (id, max) => Math.max(300, Math.min(max || 720, Math.round($(id).clientWidth || 560)));
  const chemin = (xs, ys) => { let s = '', pen = false; for (let i = 0; i < xs.length; i++) { if (ys[i] === null || Number.isNaN(ys[i])) { pen = false; continue; } s += (pen ? 'L' : 'M') + xs[i].toFixed(1) + ' ' + ys[i].toFixed(1); pen = true; } return s; };
  function bulle(host, svgSel, fn) {               // fn(xRatio) -> {html, x(px ratio), y(px ratio)} ou null
    let b = host.querySelector('.bulle'); if (!b) { b = document.createElement('div'); b.className = 'bulle'; host.appendChild(b); }
    const svg = host.querySelector('svg'); if (!svg) return;
    const mv = e => { const r = svg.getBoundingClientRect(), o = fn((e.clientX - r.left) / r.width, (e.clientY - r.top) / r.height); if (!o) { b.style.opacity = 0; return; } b.innerHTML = o.html; b.style.left = (o.x * r.width) + 'px'; b.style.top = (o.y * r.height) + 'px'; b.style.opacity = 1; };
    svg.addEventListener('pointermove', mv); svg.addEventListener('pointerdown', mv); svg.addEventListener('pointerleave', () => { b.style.opacity = 0; });
  }

  /* ---------- scène 3D ---------- */
  const hote = $('etq'), etqs = [], HAUT = [];
  const scene = Scene3D($('coupe'), { onSelect: i => choisir(i) });
  if (!scene) { $('coupe').style.display = 'none'; $('sans3d').hidden = false; }
  W.forEach((w, i) => { const el = document.createElement('div'); el.className = 'etq'; hote.appendChild(el); etqs.push(el); });
  const pompe = document.createElement('div'); pompe.className = 'etq pompe'; hote.appendChild(pompe);
  if (scene) scene.etiquettes(etqs.map((el, i) => ({ el, pos: () => { const p = scene.puits[i]; return [p.x, p.y0 + 1.45 + (HAUT[i] || 1.5), p.z]; }, si: () => !S.plonge || i === S.sel }))
    .concat([{ el: pompe, pos: () => { const p = scene.puits[S.sel]; return [p.x + 0.9, p.esp1 + 0.5, p.z]; }, si: () => S.plonge }]));

  /* ---------- simulation ---------- */
  function resimuler() { S.sim = Core.simulate(S.cfg); $('curseur').max = HJ() - 1; traceGain(); maj(true); }
  function cumul(arr, t, v) { let n = 0; for (let i = 0; i <= t; i++) if (arr[i] === v) n++; return n; }

  /* ---------- bilan ---------- */
  let gainGeo = null;
  function traceGain() {
    const s = S.sim.site, H = HJ(), Wd = larg('g-gain', 760), etroit = Wd < 480, Hh = etroit ? 250 : 270, l = 40, r = etroit ? 112 : 132, t = 16, b = 30;
    const tot = Array.from(s.cumA, (v, i) => v - s.cumB[i]), series = [['Total', tot, C.craie, 2.8], ['Essais de puits évités', s.cTest, C.modN, 1.8], ['Arrêts intempestifs évités', s.cTrip, C.huileN, 1.8], ['Incidents traités plus tôt', s.cDet, C.eauN, 1.8]];
    let lo = 0, hi = 1; series.forEach(z => { for (const v of z[1]) { if (v < lo) lo = v; if (v > hi) hi = v; } }); hi *= 1.08; lo = lo < 0 ? lo * 1.15 : 0;
    const xs = Array.from({ length: H }, (_, i) => X(i, 0, H - 1, l, Wd - r)), Y = v => X(v, lo, hi, Hh - b, t);
    let g = '';
    pas(lo, hi, 4).forEach(v => { g += `<line x1="${l}" x2="${Wd - r}" y1="${Y(v)}" y2="${Y(v)}" stroke="${C.filon}" stroke-width="${v === 0 ? 1.4 : 0.7}"/><text x="${l - 8}" y="${Y(v) + 4}" text-anchor="end" font-size="11.5" fill="${C.craie2}">${f0(v / 1000)}</text>`; });
    (etroit ? [0, 60, 120, 179] : [0, 30, 60, 90, 120, 150, 179]).forEach(j => { g += `<text x="${xs[j]}" y="${Hh - 9}" text-anchor="middle" font-size="11.5" fill="${C.craie2}">J ${j}</text>`; });
    g += `<text x="${l - 8}" y="${t - 2}" text-anchor="end" font-size="11" fill="${C.craie2}">kbbl</text>`;
    const fins = series.map(z => ({ n: z[0], y: Y(z[1][H - 1]), c: z[2] })).sort((a, b2) => a.y - b2.y);
    for (let i = 1; i < fins.length; i++) if (fins[i].y - fins[i - 1].y < 15) fins[i].y = fins[i - 1].y + 15;
    series.forEach(z => { g += `<path d="${chemin(xs, Array.from(z[1], Y))}" fill="none" stroke="${z[2]}" stroke-width="${z[3]}" stroke-linejoin="round"/>`; });
    fins.forEach(f => { g += `<circle cx="${Wd - r + 8}" cy="${f.y - 4}" r="4" fill="${f.c}"/><text x="${Wd - r + 17}" y="${f.y}" font-size="11.5" fill="${C.craie}">${f.n.replace(' évités', '').replace(' traités plus tôt', ' vus tôt')}</text>`; });
    g += `<g id="gcur"><line id="gcl" y1="${t}" y2="${Hh - b}" stroke="${C.craie2}" stroke-width="1" stroke-dasharray="3 3"/><circle id="gcp" r="5.5" fill="${C.craie}" stroke="#1b242b" stroke-width="2"/></g>`;
    $('g-gain').innerHTML = `<svg viewBox="0 0 ${Wd} ${Hh}" role="img" aria-label="Huile gagnée cumulée avec le modèle, par cause, sur 180 jours">${g}</svg>`;
    gainGeo = { xs, Y, tot, Wd, Hh, l, r };
    bulle($('g-gain'), 'svg', px => { const j = Math.round(X(px * Wd, l, Wd - r, 0, H - 1)); if (j < 0 || j >= H) return null; return { html: `<b>Jour ${j}</b><br>Total ${sg(tot[j])} bbl<br>Essais évités ${sg(s.cTest[j])}<br>Arrêts évités ${sg(s.cTrip[j])}<br>Incidents vus tôt ${sg(s.cDet[j])}`, x: xs[j] / Wd, y: Y(tot[j]) / Hh }; });
  }
  function majBilan() {
    const s = S.sim.site, j = d(), g = s.cumA[j] - s.cumB[j], cfg = S.sim.cfg;
    $('gainlab').textContent = `Huile produite en plus grâce au modèle, au jour ${j}`;
    $('gainbbl').innerHTML = `${sg(g)}<span>bbl</span>`; $('minigain').innerHTML = `${sg(g)} bbl<small>grâce au modèle</small>`;
    $('gaindol').innerHTML = `soit <b>${sg(g * cfg.prix / 1000)} k$</b> à ${cfg.prix} $ le baril, sur ${f0(s.cumA[j] / 1000)} kbbl produits`;
    let tA = 0, tB = 0, aA = 0, sB = 0; W.forEach(w => { const p = S.sim.puits[w]; tA += cumul(p.A.etat, j, 1); tB += cumul(p.B.etat, j, 1); for (let i = 0; i <= j; i++) { aA += p.A.alerte[i]; if (p.B.etat[i] === 2 && (i === 0 || p.B.etat[i - 1] !== 2)) sB++; } });
    $('causes').innerHTML = [[C.modN, 'Essais de puits évités', s.cTest[j], `${tA} essais avec le modèle, ${tB} sans`], [C.huileN, 'Arrêts intempestifs évités', s.cTrip[j], `${sB} arrêt${sB > 1 ? 's' : ''} sans le modèle`], [C.eauN, 'Incidents traités plus tôt', s.cDet[j], `${aA} alerte${aA > 1 ? 's' : ''} du modèle jusqu’ici`]]
      .map(c => `<li><i style="background:${c[0]}"></i><span>${c[1]}<br><span class="petit">${c[3]}</span></span><b>${sg(c[2])} bbl</b></li>`).join('');
    if (gainGeo) { const x = gainGeo.xs[j], y = gainGeo.Y(gainGeo.tot[j]); $('gcl').setAttribute('x1', x); $('gcl').setAttribute('x2', x); $('gcp').setAttribute('cx', x); $('gcp').setAttribute('cy', y); }
    $('gainnote').textContent = `Avec le modèle : un essai tous les ${cfg.T_A} jours et à chaque alerte. Sans : un essai tous les ${cfg.T_B} jours, comme dans l’historique du champ.`;
  }

  /* ---------- étiquettes et état de la scène ---------- */
  function majScene() {
    const j = d(), avec = S.monde === 'A'; let whpMax = 1;
    const etats = W.map((w, i) => {
      const p = S.sim.puits[w], o = p[S.monde], e = D.ancres[w]; let al = false;
      if (avec) for (let k = Math.max(0, j - 4); k <= j; k++) if (o.alerte[k]) al = true;
      const arret = o.etat[j] === 2, mes = o.mes[j], virt = o.virt[j]; whpMax = Math.max(whpMax, p.PSH);
      let drap = arret ? '<span class="drap ar">à l’arrêt</span>' : al ? '<span class="drap al">alerte</span>' : o.etat[j] === 1 ? '<span class="drap es">essai de puits</span>' : o.etat[j] === 3 ? '<span class="drap es">nettoyage</span>' : '';
      etqs[i].className = 'etq' + (i === S.sel ? ' actif' : '');
      etqs[i].innerHTML = `<span class="nom">${NOM(w)}</span><div class="v"><b>${arret ? '—' : f0(mes)}</b> psi<span class="lib"> mesurés</span>${avec ? `<br><span class="mod"><b>${f0(virt)}</b><span class="lib"> attendus</span></span>` : ''}</div>${drap}`;
      HAUT[i] = 2.5 * Math.max(arret ? 0 : mes, avec ? virt : 0) / 420;
      return { debit: Math.min(1, o.q[j] / (1.5 * e.Rate)), bsw: o.bsw[j] / 100, freq: o.f[j], mes, virt, alerte: al, arret };
    });
    const o = monde(), w = W[S.sel];
    pompe.innerHTML = `<span class="nom">Pompe ${NOM(w)}</span><div class="v"><b>${f1(o.f[j])}</b> Hz<br>aspiration <b>${f0(o.pi[j])}</b> psi<br>+<b>${f0(o.dp[j])}</b> psi par la pompe<br>refoulement <b>${f0(o.pd[j])}</b> psi</div>`;
    if (scene) scene.etat({ avec, whpMax: 420, puits: etats });
  }

  /* ---------- fiche du puits ---------- */
  function jauge() {
    const j = d(), w = W[S.sel], p = S.sim.puits[w], o = monde(), avec = S.monde === 'A', Wd = larg('g-jauge'), Hh = 86, l = 14, r = 14;
    const lo = Math.min(o.flp[j], o.virt[j] - p.q80) - 25, hi = p.PSH + 25, Xp = v => X(v, lo, hi, l, Wd - r), y = 44;
    let g = `<line x1="${l}" x2="${Wd - r}" y1="${y}" y2="${y}" stroke="${C.filon}" stroke-width="6" stroke-linecap="round"/>`;
    pas(lo, hi, Wd < 420 ? 4 : 6).forEach(v => { g += `<text x="${Xp(v)}" y="${Hh - 6}" text-anchor="middle" font-size="11" fill="${C.craie2}">${f0(v)}</text><line x1="${Xp(v)}" x2="${Xp(v)}" y1="${y + 8}" y2="${y + 13}" stroke="${C.craie2}" stroke-width="1"/>`; });
    g += `<line x1="${Xp(o.flp[j])}" x2="${Xp(o.flp[j])}" y1="${y - 9}" y2="${y + 9}" stroke="${C.craie2}" stroke-width="2"/><text x="${Xp(o.flp[j])}" y="${y - 14}" text-anchor="middle" font-size="11" fill="${C.craie2}">ligne</text>`;
    g += `<line x1="${Xp(p.PSH)}" x2="${Xp(p.PSH)}" y1="${y - 12}" y2="${y + 12}" stroke="${C.alN}" stroke-width="2.5"/><text x="${Xp(p.PSH)}" y="${y - 17}" text-anchor="end" font-size="11" fill="${C.alN}">sécurité pression haute</text>`;
    if (avec) g += `<rect x="${Xp(o.virt[j] - p.q80)}" y="${y - 7}" width="${Xp(o.virt[j] + p.q80) - Xp(o.virt[j] - p.q80)}" height="14" rx="4" fill="${C.modN}" opacity=".32"/><line x1="${Xp(o.virt[j])}" x2="${Xp(o.virt[j])}" y1="${y - 11}" y2="${y + 11}" stroke="${C.modN}" stroke-width="3"/>`;
    if (!Number.isNaN(o.mes[j])) g += `<circle cx="${Xp(o.mes[j])}" cy="${y}" r="6.5" fill="${C.craie}" stroke="${'#1b242b'}" stroke-width="2"/>`;
    $('g-jauge').innerHTML = `<svg viewBox="0 0 ${Wd} ${Hh}" role="img" aria-label="Pression en tête de puits : mesure, valeur attendue par le modèle, pression de ligne et seuil de sécurité">${g}</svg>`;
  }
  function residu() {
    const j = d(), w = W[S.sel], p = S.sim.puits[w], o = monde(), avec = S.monde === 'A', Wd = larg('g-residu'), Hh = 190, l = 38, r = 12, t = 12, b = 26, N = 90, a = Math.max(0, j - N + 1);
    const js = []; for (let i = a; i <= j; i++) js.push(i);
    const xs = js.map(i => X(i, a, Math.max(a + N - 1, j), l, Wd - r)); let g = '';
    if (avec) {
      let m = p.seuil * 1.7; js.forEach(i => { if (!Number.isNaN(o.res[i])) m = Math.max(m, Math.abs(o.res[i]) * 1.1, Math.abs(o.z[i]) * 1.1); }); m = Math.min(m, p.seuil * 8);
      const Y = v => X(Math.max(-m, Math.min(m, v)), -m, m, Hh - b, t);
      g += `<rect x="${l}" y="${Y(p.seuil)}" width="${Wd - r - l}" height="${Y(-p.seuil) - Y(p.seuil)}" fill="${C.modN}" opacity=".13"/><line x1="${l}" x2="${Wd - r}" y1="${Y(0)}" y2="${Y(0)}" stroke="${C.filon}" stroke-width="1"/>`;
      pas(-m, m, 4).forEach(v => { g += `<text x="${l - 7}" y="${Y(v) + 4}" text-anchor="end" font-size="11" fill="${C.craie2}">${v > 0 ? '+' : ''}${f0(v)}</text>`; });
      g += `<path d="${chemin(xs, js.map(i => Y(o.res[i])))}" fill="none" stroke="${C.craie2}" stroke-width="1" opacity=".8"/><path d="${chemin(xs, js.map(i => Y(o.z[i])))}" fill="none" stroke="${C.modN}" stroke-width="2.2" stroke-linejoin="round"/>`;
      js.forEach((i, k) => { if (o.alerte[i]) g += `<circle cx="${xs[k]}" cy="${Y(o.z[i])}" r="6" fill="${C.alN}" stroke="#1b242b" stroke-width="2"/>`; });
      g += `<text x="${Wd - r}" y="${Y(p.seuil) - 5}" text-anchor="end" font-size="11" fill="${C.modN}">seuil d’alerte ±${f0(p.seuil)} psi</text>`;
      $('fresnote').innerHTML = `Écart entre mesure et attendu sur ${js.length} jours. Trait fin : écart du jour. Trait violet : écart lissé, celui qui déclenche l’alerte. <span class="source d">mesuré</span> Seuil et bruit viennent des erreurs réelles du modèle sur ${NOM(w)} (${w} dans les données).`;
      window.__res = { js, xs, Y, o, Wd, Hh };
    } else {
      let lo = 1e9, hi = -1e9; js.forEach(i => { if (!Number.isNaN(o.mes[i])) { lo = Math.min(lo, o.mes[i]); hi = Math.max(hi, o.mes[i]); } }); lo -= 15; hi += 15; const Y = v => X(v, lo, hi, Hh - b, t);
      pas(lo, hi, 4).forEach(v => { g += `<line x1="${l}" x2="${Wd - r}" y1="${Y(v)}" y2="${Y(v)}" stroke="${C.filon}" stroke-width=".7"/><text x="${l - 7}" y="${Y(v) + 4}" text-anchor="end" font-size="11" fill="${C.craie2}">${f0(v)}</text>`; });
      g += `<path d="${chemin(xs, js.map(i => Y(o.mes[i])))}" fill="none" stroke="${C.craie}" stroke-width="1.8"/>`;
      $('fresnote').textContent = 'Sans modèle, il n’y a que la mesure. Rien ne dit si elle est normale pour les conditions du jour : une dérive lente du capteur ou un tubing qui s’encrasse ressemblent à une journée ordinaire.';
      window.__res = { js, xs, Y, o, Wd, Hh, sans: true };
    }
    [0, Math.floor((js.length - 1) / 2), js.length - 1].forEach(k => { g += `<text x="${xs[k]}" y="${Hh - 7}" text-anchor="${k === 0 ? 'start' : k === js.length - 1 ? 'end' : 'middle'}" font-size="11" fill="${C.craie2}">J ${js[k]}</text>`; });
    $('g-residu').innerHTML = `<svg viewBox="0 0 ${Wd} ${Hh}" role="img" aria-label="${avec ? 'Écart entre la pression mesurée et la pression attendue par le modèle' : 'Pression mesurée en tête de puits'}">${g}</svg>`;
    bulle($('g-residu'), 'svg', px => { const R = window.__res, x = px * R.Wd; let k = 0, bd = 1e9; R.xs.forEach((v, i) => { if (Math.abs(v - x) < bd) { bd = Math.abs(v - x); k = i; } }); const i = R.js[k]; if (Number.isNaN(R.o.mes[i])) return { html: `<b>Jour ${i}</b><br>puits à l’arrêt`, x: R.xs[k] / R.Wd, y: 0.3 };
      return R.sans ? { html: `<b>Jour ${i}</b><br>mesure ${f0(R.o.mes[i])} psi`, x: R.xs[k] / R.Wd, y: R.Y(R.o.mes[i]) / R.Hh } : { html: `<b>Jour ${i}</b><br>mesure ${f0(R.o.mes[i])} psi, attendu ${f0(R.o.virt[i])}<br>écart lissé ${sg(R.o.z[i])} psi`, x: R.xs[k] / R.Wd, y: R.Y(R.o.z[i]) / R.Hh }; });
  }
  function echelle() {
    const j = d(), o = monde(), Wd = larg('g-echelle'), etroit = Wd < 440, Hh = 268, l = 40, r = 4, t = 20, b = 46, arret = o.etat[j] === 2;
    const pi = o.pi[j], dp = o.dp[j], pd = o.pd[j], whp = arret ? o.flp[j] : o.whp[j], flp = o.flp[j];
    const cols = [[etroit ? 'Aspir.' : 'Aspiration', 0, pi, C.craie2, f0(pi)], ['Pompe', pi, pd, C.huileN, '+' + f0(dp)], [etroit ? 'Refoul.' : 'Refoulement', 0, pd, C.craie2, f0(pd)], ['Colonne', whp, pd, '#5d7786', '−' + f0(pd - whp)], [etroit ? 'Tête' : 'Tête de puits', 0, whp, C.craie, f0(whp)], ['Duse', flp, whp, '#5d7786', '−' + f0(whp - flp)], ['Ligne', 0, flp, C.craie2, f0(flp)]];
    const hi = pd * 1.08, Y = v => X(v, 0, hi, Hh - b, t), bw = (Wd - l - r) / cols.length; let g = '';
    pas(0, hi, 4).forEach(v => { g += `<line x1="${l}" x2="${Wd - r}" y1="${Y(v)}" y2="${Y(v)}" stroke="${C.filon}" stroke-width=".7"/><text x="${l - 7}" y="${Y(v) + 4}" text-anchor="end" font-size="11" fill="${C.craie2}">${f0(v)}</text>`; });
    cols.forEach((c, i) => {
      const x = l + i * bw + bw * 0.16, w2 = bw * 0.68, y0 = Y(Math.max(c[1], c[2])), h = Math.max(2.5, Y(Math.min(c[1], c[2])) - y0);
      g += `<rect x="${x}" y="${y0}" width="${w2}" height="${h}" rx="3" fill="${c[3]}"/><text x="${x + w2 / 2}" y="${y0 - 6}" text-anchor="middle" font-size="${etroit ? 11 : 12.5}" font-weight="600" fill="${C.craie}">${c[4]}</text><text x="${x + w2 / 2}" y="${Hh - b + 17}" text-anchor="middle" font-size="${etroit ? 10.5 : 11.5}" fill="${C.craie2}">${c[0]}</text>`;
      if (i < cols.length - 1) { const yy = Y(i % 2 === 0 ? c[2] : cols[i + 1][2]); g += `<line x1="${x + w2}" x2="${x + bw}" y1="${yy}" y2="${yy}" stroke="${C.craie2}" stroke-width="1" stroke-dasharray="2 3"/>`; }
    });
    g += `<text x="${l - 7}" y="${t - 7}" text-anchor="end" font-size="11" fill="${C.craie2}">psi</text>`; $('echnote').textContent = arret ? 'Puits à l’arrêt : pas de débit, la tête de puits est à la pression de ligne.' : `Fréquence ${f1(o.f[j])} Hz, duse ${f0(o.S[j])}, débit ${f0(o.q[j])} bbl/j dont ${f0(o.bsw[j])} % d’eau (ordre de grandeur).`;
    $('g-echelle').innerHTML = `<svg viewBox="0 0 ${Wd} ${Hh}" role="img" aria-label="Bilan de pression du puits, de l’aspiration de la pompe à la ligne de surface">${g}</svg>`;
  }
  function majFiche(tout) {
    const j = d(), w = W[S.sel], p = S.sim.puits[w], o = monde(), avec = S.monde === 'A', e = D.ancres[w], arret = o.etat[j] === 2;
    $('fnom').innerHTML = `Puits ${NOM(w)}<span>calé sur ${w}, état du ${new Date(e.date).toLocaleDateString('fr-FR')}</span>`;
    const dc = avec ? Core.domainClass(o.dom[j]) : 0, pu = [];
    pu.push(`<span class="puce${arret ? ' al' : ''}">${arret ? 'À l’arrêt' : o.etat[j] === 1 ? 'Essai de puits en cours' : o.etat[j] === 3 ? 'Nettoyage en cours' : 'En production'}</span>`);
    if (avec) { pu.push(`<span class="puce mo">Modèle : ${['dans son domaine', 'en limite de domaine', 'hors domaine'][dc]}</span>`); let al = false; for (let k = Math.max(0, j - 4); k <= j; k++) if (o.alerte[k]) al = true; if (al) pu.push('<span class="puce al">Alerte en cours</span>'); }
    pu.push(`<span class="puce">Dernier essai : ${f0(o.qtest[j])} bbl/j, ${f0(o.bswtest[j])} % d’eau</span>`);
    $('fpuces').innerHTML = pu.join('');
    $('ftxt').textContent = avec ? 'La mesure du capteur, et ce que le modèle attend à partir des autres capteurs du puits. La bande violette contient la mesure 8 jours sur 10 quand tout va bien.' : 'Ce que voit l’exploitant sans le modèle : la mesure du capteur, la pression de ligne et le seuil de sécurité.';
    $('ftete').innerHTML = `<div class="tetepuits"><div><div class="lab">mesurée</div><div class="val">${arret ? '—' : f0(o.mes[j])}<small>psi</small></div></div>${avec ? `<div class="mod"><div class="lab">attendue par le modèle</div><div class="val">${f0(o.virt[j])}<small>± ${f0(p.q80)} psi</small></div></div>` : ''}</div>`;
    jauge(); residu(); echelle(); majJournal();
    if (tout) reglages();
  }
  function majJournal() {
    const j = d(), ev = S.sim.journal.filter(x => x.jour <= j && (x.monde === S.monde || x.monde === 'AB')).slice(-8).reverse();
    $('journal').innerHTML = ev.length ? ev.map(x => `<li class="${x.type}"><span class="j">J ${x.jour}</span><span class="p">${NOM(x.w)}</span><span class="t">${x.texte}</span></li>`).join('') : `<li class="vide">Rien à signaler pour l’instant${S.monde === 'B' ? ' : sans modèle, le journal ne se remplit qu’aux essais programmés et aux arrêts' : ''}.</li>`;
  }

  /* ---------- « et si ? » ---------- */
  function reglages() {
    const j = d(), w = W[S.sel], o = monde(), e = D.ancres[w], L = D.limites[w], rf = $('rf'), rs = $('rs');
    rf.min = Math.max(22, Math.floor(Math.min(L.Freq[0], e.Freq - 5))); rf.max = Math.min(64, Math.ceil(Math.max(L.Freq[1], e.Freq + 5)) + 2); rf.value = o.f[j];
    rs.min = Math.max(8, Math.floor(Math.min(L.Choke[0], e.Choke * 0.75))); rs.max = Math.ceil(Math.max(L.Choke[1], e.Choke * 1.25)) + 4; rs.value = o.S[j];
    apercu();
  }
  function apercu() {
    const j = d(), w = W[S.sel], p = S.sim.puits[w], o = monde(), f = +$('rf').value, s = +$('rs').value;
    $('of').textContent = f1(f) + ' Hz'; $('os').textContent = f0(s);
    const a = Core.apercu(w, f, s, o.flp[j], o.bswtest[j], o.qtest[j], o.bswtest[j]), act = Core.apercu(w, o.f[j], o.S[j], o.flp[j], o.bswtest[j], o.qtest[j], o.bswtest[j]);
    const change = Math.abs(f - o.f[j]) > 0.01 || Math.abs(s - o.S[j]) > 0.01; $('appliquer').disabled = !change || !a; $('annuler').disabled = !change;
    if (!a || !act) { $('apercu').innerHTML = '<div>Point de fonctionnement introuvable pour cette consigne.</div>'; return; }
    const dc = Core.domainClass(a.dom), marge = p.PSH - a.modele, dq = a.huile - act.huile;
    $('apercu').innerHTML = `<div><b class="m">${f0(a.modele)} psi</b>pression en tête attendue (± ${f0(p.q80)})</div><div><b>${f0(a.Rate)} bbl/j</b>débit liquide, ordre de grandeur</div><div><b>${change ? sg(dq) : '±0'} bbl/j</b>huile, par rapport à aujourd’hui</div><div><b>${f0(a.DPp)} psi</b>apportés par la pompe</div><div><b class="${marge < 15 ? 'hd' : ''}">${f0(marge)} psi</b>de marge avant la sécurité</div><div><b class="${dc === 2 ? 'hd' : ''}">${['Connu', 'En limite', 'Jamais vu'][dc]}</b>${['le modèle a vu des points proches', 'peu de points proches à l’entraînement', 'hors domaine : prévision à ne pas croire'][dc]}</div>`;
  }

  /* ---------- rafraîchissement ---------- */
  let dernier = -1;
  function maj(tout) {
    const j = d(); dernier = j;
    $('jour').innerHTML = `J ${j}<small>sur ${HJ()}</small>`; $('curseur').value = j;
    $('lecture').textContent = S.lecture ? 'Pause' : j >= HJ() - 1 ? 'Rejouer' : 'Lecture';
    majBilan(); majScene(); majFiche(tout);
  }
  function choisir(i) { S.sel = i; if (scene) scene.choisir(i); document.querySelectorAll('#choix button').forEach((b, k) => b.setAttribute('aria-pressed', k === i)); maj(true); }
  let avant = performance.now();
  function boucle(now) {
    requestAnimationFrame(boucle); const dt = Math.min(0.1, (now - avant) / 1000); avant = now;
    if (S.lecture) { S.jour += dt * VIT[S.vit]; if (S.jour >= HJ() - 1) { S.jour = HJ() - 1; S.lecture = false; maj(false); } }
    if (d() !== dernier) maj(false);
  }

  /* ---------- commandes ---------- */
  $('choix').innerHTML = W.map((w, i) => `<button type="button" aria-pressed="${i === S.sel}">${NOM(w)}</button>`).join('');
  document.querySelectorAll('#choix button').forEach((b, i) => b.addEventListener('click', () => choisir(i)));
  $('plonger').addEventListener('click', () => { S.plonge = !S.plonge; if (scene) scene.plonger(S.plonge); $('plonger').textContent = S.plonge ? 'Remonter en surface' : 'Plonger jusqu’à la pompe'; $('sol').classList.toggle('sous', S.plonge); majScene(); });
  $('tourg').addEventListener('click', () => scene && scene.zoom(0.82)); $('tourd').addEventListener('click', () => scene && scene.zoom(1.22));
  $('plein').addEventListener('click', () => { const el = $('sol'); try { (document.fullscreenElement ? document.exitFullscreen() : el.requestFullscreen()).catch(() => {}); } catch (_) {} });
  document.addEventListener('fullscreenchange', () => { if (scene) setTimeout(scene.resize, 60); });
  $('lecture').addEventListener('click', () => { if (!S.lecture && d() >= HJ() - 1) S.jour = 0; S.lecture = !S.lecture; maj(false); });
  $('vitesse').addEventListener('click', () => { S.vit = (S.vit + 1) % VIT.length; $('vitesse').textContent = 'Vitesse ×' + [1, 3, 8][S.vit]; });
  $('curseur').addEventListener('input', e => { S.jour = +e.target.value; S.lecture = false; maj(true); });
  const mondeBtn = m => { S.monde = m; $('mA').setAttribute('aria-pressed', m === 'A'); $('mB').setAttribute('aria-pressed', m === 'B'); maj(true); };
  $('mA').addEventListener('click', () => mondeBtn('A')); $('mB').addEventListener('click', () => mondeBtn('B'));
  $('rf').addEventListener('input', apercu); $('rs').addEventListener('input', apercu);
  $('annuler').addEventListener('click', reglages);
  $('appliquer').addEventListener('click', () => { const j = d(); S.cfg.cons = S.cfg.cons.filter(c => !(c.w === W[S.sel] && c.jour > j)).concat([{ jour: j + 1, w: W[S.sel], f: +$('rf').value, S: +$('rs').value }]); if (S.jour < HJ() - 2) S.jour = j + 1; resimuler(); });
  document.querySelectorAll('[data-scen]').forEach(b => b.addEventListener('click', () => {
    const j = d(), t = b.dataset.scen, base = { jour: j + 1, w: W[S.sel], type: t };
    S.cfg.scen = S.cfg.scen.concat([t === 'eau' ? Object.assign(base, { delta: 12, tau: 20 }) : Object.assign(base, { vitesse: t === 'derive' ? 2.5 : 2 })]); if (!S.lecture && !calme) S.lecture = true; resimuler();
  }));
  $('raz').addEventListener('click', () => { S.cfg.scen = demo(); S.cfg.cons = []; S.jour = 0; S.lecture = !calme; resimuler(); });
  const HYP = [['prix', 'Prix du baril ($)', 1, 20, 200, 'h'], ['T_B', 'Essais sans le modèle : tous les (jours)', 1, 5, 90, 'd'], ['T_A', 'Essais avec le modèle : tous les (jours)', 1, 7, 180, 'h'], ['h_test', 'Production différée par essai (heures)', 0.5, 0, 24, 'h'], ['d_act', 'Délai d’intervention après diagnostic (jours)', 1, 1, 15, 'h'], ['t_trip', 'Durée d’un arrêt intempestif (jours)', 0.5, 0.5, 7, 'h']];
  $('hyp').innerHTML = HYP.map(h => `<label for="h-${h[0]}"><span>${h[1]}<span class="source ${h[5]}">${h[5] === 'd' ? 'd’après les données' : 'hypothèse'}</span></span><input id="h-${h[0]}" type="number" inputmode="decimal" step="${h[2]}" min="${h[3]}" max="${h[4]}" value="${S.cfg[h[0]]}"></label>`).join('');
  HYP.forEach(h => $('h-' + h[0]).addEventListener('change', e => { const v = Math.min(h[4], Math.max(h[3], +e.target.value || S.cfg[h[0]])); e.target.value = v; S.cfg[h[0]] = v; resimuler(); }));

  /* ---------- preuves ---------- */
  const virg = (v, n) => v.toFixed(n).replace('.', ',');
  function tracePreuves() {
    const Hh = 250;
    { const Wd = larg('p1'), etroit = Wd < 440, pr = etroit ? ['au hasard', '30 j', '90 j', '180 j'] : P.fuite.protocoles.slice(0, 4), l = 42, r = 112, t = 16, b = 34, xs = pr.map((_, i) => X(i, 0, 3, l + 22, Wd - r - 6)), Y = v => X(v, 0.90, 1.0, Hh - b, t);
      const ser = [['M6 mélange lisse', 'modèle retenu', C.modN, 2.6], ['M5 mélange flexible', 'arbres + réseau', C.huileN, 1.8], ['M1 ridge par puits', 'linéaire seul', C.eauN, 1.8]]; let g = '';
      pas(0.90, 1.0, 5).forEach(v => { g += `<line x1="${l}" x2="${Wd - r}" y1="${Y(v)}" y2="${Y(v)}" stroke="${C.filon}" stroke-width=".7"/><text x="${l - 7}" y="${Y(v) + 4}" text-anchor="end" font-size="11" fill="${C.craie2}">${virg(v, 2)}</text>`; });
      pr.forEach((n, i) => { g += `<text x="${xs[i]}" y="${Hh - 12}" text-anchor="middle" font-size="11" fill="${C.craie2}">${n}</text>`; });
      const fins = ser.map(s => ({ s, y: Y(P.fuite.R2[s[0]][3]) })).sort((a, b2) => a.y - b2.y); for (let i = 1; i < fins.length; i++) if (fins[i].y - fins[i - 1].y < 14) fins[i].y = fins[i - 1].y + 14;
      ser.forEach(s => { const ys = P.fuite.R2[s[0]].slice(0, 4).map(Y); g += `<path d="${chemin(xs, ys)}" fill="none" stroke="${s[2]}" stroke-width="${s[3]}"/>` + xs.map((x, i) => `<circle cx="${x}" cy="${ys[i]}" r="4" fill="${s[2]}" stroke="#12191e" stroke-width="2"/>`).join(''); });
      fins.forEach(f => { g += `<circle cx="${Wd - r + 6}" cy="${f.y}" r="4" fill="${f.s[2]}"/><text x="${Wd - r + 15}" y="${f.y + 4}" font-size="11.5" fill="${C.craie}">${f.s[1]}</text>`; });
      $('p1').innerHTML = `<svg viewBox="0 0 ${Wd} ${Hh}" role="img" aria-label="R² hors échantillon selon la longueur des blocs retirés">${g}</svg>`;
      bulle($('p1'), 'svg', px => { let k = 0, bd = 1e9; xs.forEach((v, i) => { if (Math.abs(v - px * Wd) < bd) { bd = Math.abs(v - px * Wd); k = i; } }); return { html: `<b>${P.fuite.protocoles[k]}</b><br>` + ser.map(s => `${s[1]} : R² ${virg(P.fuite.R2[s[0]][k], 3)}`).join('<br>'), x: xs[k] / Wd, y: Y(P.fuite.R2['M6 mélange lisse'][k]) / Hh }; }); }
    { const Wd = larg('p2'), pts = P.test.points, l = 42, r = 12, t = 14, b = 36, lo = 40, hi = 760, Xp = v => X(v, lo, hi, l, Wd - r), Y = v => X(v, lo, hi, Hh - b, t); let g = '';
      pas(100, 700, 4).forEach(v => { g += `<line x1="${l}" x2="${Wd - r}" y1="${Y(v)}" y2="${Y(v)}" stroke="${C.filon}" stroke-width=".7"/><text x="${l - 7}" y="${Y(v) + 4}" text-anchor="end" font-size="11" fill="${C.craie2}">${v}</text><text x="${Xp(v)}" y="${Hh - 19}" text-anchor="middle" font-size="11" fill="${C.craie2}">${v}</text>`; });
      g += `<line x1="${Xp(lo)}" y1="${Y(lo)}" x2="${Xp(hi)}" y2="${Y(hi)}" stroke="${C.craie2}" stroke-width="1"/>` + pts.map(p => `<circle cx="${Xp(p[1]).toFixed(1)}" cy="${Y(Math.max(lo, Math.min(hi, p[2]))).toFixed(1)}" r="2.3" fill="${C.modN}" opacity=".62"/>`).join('');
      g += `<text x="${Wd - r}" y="${Hh - 4}" text-anchor="end" font-size="11" fill="${C.craie2}">pression mesurée (psi)</text><text x="${l + 6}" y="${t + 4}" font-size="11" fill="${C.craie2}">prédite (psi)</text>`;
      $('p2').innerHTML = `<svg viewBox="0 0 ${Wd} ${Hh}" role="img" aria-label="Pression prédite contre pression mesurée sur le jeu de test">${g}</svg>`;
      bulle($('p2'), 'svg', (px, py) => { let k = -1, bd = 14; pts.forEach((p, i) => { const dd = Math.hypot(Xp(p[1]) - px * Wd, Y(p[2]) - py * Hh); if (dd < bd) { bd = dd; k = i; } }); if (k < 0) return null; const p = pts[k]; return { html: `<b>${NOM(p[0])}</b><br>mesurée ${f0(p[1])} psi<br>prédite ${f0(p[2])} psi`, x: Xp(p[1]) / Wd, y: Y(p[2]) / Hh }; }); }
    { const Wd = larg('p3'), A = P.autonomie, l = 36, r = 116, t = 18, b = 34, hmax = Math.max(...A.persistance) * 1.08, xs = A.horizons.map(h => X(Math.log(h), 0, Math.log(90), l + 8, Wd - r - 6)), Y = v => X(v, 0, hmax, Hh - b, t); let g = '';
      pas(0, hmax, 4).forEach(v => { g += `<line x1="${l}" x2="${Wd - r}" y1="${Y(v)}" y2="${Y(v)}" stroke="${C.filon}" stroke-width=".7"/><text x="${l - 7}" y="${Y(v) + 4}" text-anchor="end" font-size="11" fill="${C.craie2}">${f0(v)}</text>`; });
      A.horizons.forEach((h, i) => { g += `<text x="${xs[i]}" y="${Hh - 14}" text-anchor="middle" font-size="11" fill="${C.craie2}">${h} j</text>`; });
      const ser = [['persistance', 'sans modèle', C.craie2, 1.8, '5 4'], ['flexible', 'arbres + réseau', C.huileN, 1.8, ''], ['modele', 'modèle retenu', C.modN, 2.6, '']];
      const fins = ser.map(s => ({ s, y: Y(A[s[0]][6]) })).sort((a, b2) => a.y - b2.y); for (let i = 1; i < fins.length; i++) if (fins[i].y - fins[i - 1].y < 14) fins[i].y = fins[i - 1].y + 14;
      ser.forEach(s => { const ys = A[s[0]].map(Y); g += `<path d="${chemin(xs, ys)}" fill="none" stroke="${s[2]}" stroke-width="${s[3]}" stroke-dasharray="${s[4]}"/>` + xs.map((x, i) => `<circle cx="${x}" cy="${ys[i]}" r="3.6" fill="${s[2]}" stroke="#12191e" stroke-width="1.6"/>`).join(''); });
      fins.forEach(f => { g += `<text x="${Wd - r + 10}" y="${f.y + 4}" font-size="11.5" fill="${C.craie}">${f.s[1]}</text>`; });
      g += `<text x="${l + 8}" y="${t - 5}" font-size="11" fill="${C.craie2}">erreur moyenne (psi)</text>`;
      $('p3').innerHTML = `<svg viewBox="0 0 ${Wd} ${Hh}" role="img" aria-label="Erreur du capteur virtuel selon le nombre de jours depuis la perte du capteur">${g}</svg>`;
      bulle($('p3'), 'svg', px => { let k = 0, bd = 1e9; xs.forEach((v, i) => { if (Math.abs(v - px * Wd) < bd) { bd = Math.abs(v - px * Wd); k = i; } }); return { html: `<b>${A.horizons[k]} jours sans capteur</b><br>modèle retenu ${f1(A.modele[k])} psi<br>arbres + réseau ${f1(A.flexible[k])} psi<br>sans modèle ${f1(A.persistance[k])} psi`, x: xs[k] / Wd, y: Y(A.modele[k]) / Hh }; }); }
    { const Wd = larg('p4'), pts = P.manoeuvres.points, l = 42, r = 12, t = 14, b = 36, lo = -60, hi = 180, Xp = v => X(Math.max(lo, Math.min(hi, v)), lo, hi, l, Wd - r), Y = v => X(Math.max(lo, Math.min(hi, v)), lo, hi, Hh - b, t); let g = '';
      pas(lo, hi, 4).forEach(v => { g += `<line x1="${l}" x2="${Wd - r}" y1="${Y(v)}" y2="${Y(v)}" stroke="${C.filon}" stroke-width="${v === 0 ? 1.2 : 0.7}"/><text x="${l - 7}" y="${Y(v) + 4}" text-anchor="end" font-size="11" fill="${C.craie2}">${v > 0 ? '+' : ''}${v}</text><text x="${Xp(v)}" y="${Hh - 19}" text-anchor="middle" font-size="11" fill="${C.craie2}">${v > 0 ? '+' : ''}${v}</text>`; });
      g += `<line x1="${Xp(lo)}" y1="${Y(lo)}" x2="${Xp(hi)}" y2="${Y(hi)}" stroke="${C.craie2}" stroke-width="1"/>` + pts.map(p => `<circle cx="${Xp(p[2]).toFixed(1)}" cy="${Y(p[3]).toFixed(1)}" r="5" fill="${C.modN}" stroke="#12191e" stroke-width="1.6"/>`).join('');
      g += `<text x="${Wd - r}" y="${Hh - 4}" text-anchor="end" font-size="11" fill="${C.craie2}">variation prévue (psi)</text><text x="${l + 6}" y="${t + 4}" font-size="11" fill="${C.craie2}">variation observée (psi)</text>`;
      $('p4').innerHTML = `<svg viewBox="0 0 ${Wd} ${Hh}" role="img" aria-label="Variation de pression prévue contre variation observée lors des manœuvres réelles">${g}</svg>`;
      bulle($('p4'), 'svg', (px, py) => { let k = -1, bd = 18; pts.forEach((p, i) => { const dd = Math.hypot(Xp(p[2]) - px * Wd, Y(p[3]) - py * Hh); if (dd < bd) { bd = dd; k = i; } }); if (k < 0) return null; const p = pts[k]; return { html: `<b>Manœuvre sur ${p[0]}</b><br>prévue ${sg(p[2])} psi<br>observée ${sg(p[3])} psi`, x: Xp(p[2]) / Wd, y: Y(p[3]) / Hh }; }); }
  }
  function preuves() {
    const out = [], r6 = P.fuite.R2['M6 mélange lisse'], G = P.test.global, A = P.autonomie, B = P.manoeuvres.bilan, Q = P.manoeuvres.debit;
    const kM = Object.keys(B).find(k => k.includes('M6')), kF = Object.keys(B).find(k => k.includes('M5')), kR = Object.keys(B).find(k => k.includes('rien')), kP = Object.keys(B).find(k => k.includes('physique') && !k.includes('M6'));
    out.push(`<article class="preuve"><h3>Le score dépend de la sévérité du test</h3><p>Même modèle, mêmes données : R² de <b>${virg(r6[0], 3)}</b> si l’on tire les jours de test au hasard, <b>${virg(r6[3], 2)}</b> quand on retire des semestres entiers, et <b>${virg(r6[4], 2)}</b> sur le futur sans recalage. Un tirage au hasard mesure surtout la recopie entre jours voisins. <span class="source d">mesuré</span></p><div class="graphe" id="p1"></div><p class="petit">R² en validation croisée sur les données de développement, selon la longueur des blocs retirés. Les arbres apprennent presque par cœur : ${f1(P.fuite.mae_train['M2 gradient boosting'])} psi d’erreur à l’entraînement, ${f1(P.fuite.MAE['M2 gradient boosting'][1])} en validation.</p></article>`);
    const rows = W.map(w => { const s = P.test.puits[w]; return `<tr><td>${NOM(w)} (${w})</td><td>${s.n}</td><td>${f1(s.MAE)}</td><td>${f1(s['erreur médiane'])}</td></tr>`; }).join('');
    out.push(`<article class="preuve"><h3>Sur ${f0(P.test.n)} journées jamais vues</h3><p>Des mois entiers mis de côté avant tout apprentissage, dans tous les régimes de chaque puits. Erreur médiane <b>${f1(G['erreur médiane'])} psi</b>, erreur moyenne ${f1(G.MAE)} psi, R² ${virg(G['R²'], 3)}. <span class="source d">mesuré</span></p><div class="graphe" id="p2"></div><table class="t"><tr><th>Puits</th><th>jours de test</th><th>erreur moyenne (psi)</th><th>médiane (psi)</th></tr>${rows}</table></article>`);
    out.push(`<article class="preuve"><h3>Le capteur tombe en panne : combien de temps tient-on ?</h3><p>Sur des mois futurs, on fige le modèle sur la dernière semaine valide du capteur. Sept jours après, il se trompe de <b>${f1(A.modele[2])} psi</b> en moyenne, contre ${f1(A.persistance[2])} si l’on suppose que rien n’a bougé. Le mélange à base d’arbres, meilleur au tirage au hasard, fait ici ${f1(A.flexible[2])} psi. C’est ce test qui a décidé du modèle retenu. <span class="source d">mesuré</span></p><div class="graphe" id="p3"></div></article>`);
    out.push(`<article class="preuve"><h3>${P.manoeuvres.points.length} manœuvres réelles, rejouées à l’aveugle</h3><p>Dans l’historique, ${P.manoeuvres.points.length} changements francs de fréquence ou de duse. Pour chacun, le moteur physique prévoit le nouvel état du puits et un modèle qui n’a pas vu ce mois-là annonce la variation de pression. Erreur moyenne <b>${f1(B[kM]['MAE (psi)'])} psi</b>, bon sens de variation ${f0(B[kM]['bon sens de variation (%)'])} fois sur 100. En pariant que rien ne change : ${f1(B[kR]['MAE (psi)'])} psi. La physique seule : ${f1(B[kP]['MAE (psi)'])} psi. <span class="source d">mesuré</span></p><div class="graphe" id="p4"></div><p class="petit">Le mélange à base d’arbres fait ${f1(B[kF]['MAE (psi)'])} psi sur ce même test : jeu égal. Sur le débit, en revanche, le moteur physique ne fait pas mieux que « débit inchangé » (${f0(Q.physique)} % d’erreur médiane contre ${f0(Q.rien)} %) : les débits du site simulé sont des ordres de grandeur.</p></article>`);
    const rb = Object.entries(P.banc).map(([n, v]) => `<tr><td>${n.replace('saut', 'Saut de').replace('dérive', 'Dérive de')}</td><td style="width:36%"><span class="barre" style="width:${Math.max(2, v['détectés (%)'])}%"></span></td><td>${f0(v['détectés (%)'])} %</td><td>${v['délai médian (j)'] === null ? '—' : f0(v['délai médian (j)']) + ' j'}</td></tr>`).join('');
    out.push(`<article class="preuve"><h3>Ce que l’alerte voit, et en combien de temps</h3><p>On injecte des défauts dans la mesure réelle, sur des jours non vus, à 300 dates tirées au hasard. Sur les mêmes données sans défaut, le détecteur sonne <b>${f1(D.detecteur.alertes_par_an)} fois par puits et par an</b> : ces fausses alertes coûtent des essais, comptés dans le bilan. <span class="source d">mesuré</span></p><table class="t"><tr><th>Défaut injecté</th><th></th><th>détecté sous 30 j</th><th>délai médian</th></tr>${rb}</table></article>`);
    const E = P.essais_espaces, Dm = P.domaine, dt = P.domaine_test;
    out.push(`<article class="preuve"><h3>Savoir dire « je ne sais pas »</h3><p>Les quatre derniers mois de W03 sont une autre pompe, entre 75 et 99 Hz, écartée de l’apprentissage. Le garde-fou de domaine la classe « hors domaine » <b>${f0(Dm.w03_hors_pct)} jours sur 100</b> ; le modèle s’y trompe de ${f0(Dm.w03_mae)} psi, et le signale. Sur le test, l’erreur passe de ${f1(dt['dans le domaine'].mae)} psi dans le domaine à ${f0(dt['hors domaine'].mae)} psi en dehors. <span class="source d">mesuré</span></p><table class="t"><tr><th>Âge du dernier essai de puits</th>${E.ages.map(a => `<th>${a} j</th>`).join('')}</tr><tr><td>Erreur moyenne (psi)</td>${E.MAE.map(v => `<td>${f1(v)}</td>`).join('')}</tr></table><p class="petit" style="margin-top:8px">Le modèle lit le débit et la teneur en eau du dernier essai. Avec des valeurs vieilles de 60 jours au lieu de 15, il perd ${f1(E.MAE[3] - E.MAE[1])} psi : c’est ce qui autorise à espacer les essais.</p></article>`);
    $('preuves').innerHTML = out.join('');
    $('limites').innerHTML = [
      '<b>Une nouvelle pompe, c’est un nouveau puits.</b> Après une intervention lourde, le niveau de pression change pour des raisons que les capteurs ne voient pas. Sans recalage, le modèle figé perd pied sur le futur lointain ; il faut le ré-ancrer, puis le réentraîner.',
      '<b>Les dérives très lentes passent sous le radar.</b> Le recalage glissant suit une dérive trop lente au lieu de la signaler.',
      '<b>Le débit vient des essais de puits.</b> Il n’est pas mesuré en continu, et le moteur physique ne le prévoit pas mieux que « rien ne change ». Les barils affichés sont des ordres de grandeur.',
      '<b>Cinq puits, un seul champ.</b> Rien ne dit que le modèle se transporte tel quel ailleurs ; la méthode, oui.',
      '<b>Le bilan en barils est une simulation.</b> Il dépend des hypothèses affichées, à commencer par la production différée à chaque essai de puits.'].map(t => `<li>${t}</li>`).join('');
    let mx = 0; D.parite.x.forEach((row, i) => { const v = row.slice(1).map(z => (z === null ? NaN : z)); mx = Math.max(mx, Math.abs(Core.predict(row[0], { Freq: v[0], Choke: v[1], FLP_psig: v[2], Pi_psia: v[3], Pd_psia: v[4], DPp: v[5], Rate: v[6], BSW: v[7] }) - D.parite.y[i])); });
    $('pied').textContent = `Modèle embarqué : moyenne d’une régression ridge par puits et d’un réseau de neurones (2 × 64), 9 variables, entraîné sur ${f0(P.test.n_dev)} journées. Vérification à l’ouverture de la page : ${D.parite.x.length} prédictions recalculées dans le navigateur, écart maximal avec Python ${virg(mx, 3)} psi.`;
    tracePreuves();
  }
  let tr = null;
  window.addEventListener('resize', () => { clearTimeout(tr); tr = setTimeout(() => { tracePreuves(); traceGain(); maj(true); }, 180); });

  preuves(); resimuler(); choisir(S.sel); requestAnimationFrame(boucle);
})();
