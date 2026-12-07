// decor.js : le site (cinq puits, plateformes, lignes, installation centrale, relief) et la maquette en coupe du puits.
'use strict';
const PUITS = { W01: [-170, 0, 20], W02: [-85, 0, -15], W03: [0, 0, -28], W04: [85, 0, -15], W05: [170, 0, 20] }, NOMS = Object.keys(PUITS);
const USINE = [0, 0, 150], HP = .22;
const PLATS = [...Object.values(PUITS).map(p => [p[0], p[2] - 3.5, 31]), [USINE[0], USINE[2], 52]];
const ROUGE = [.58, .06, .04], ACIER = [.66, .67, .70], SOMBRE = [.20, .21, .23], NOIR = [.03, .03, .035], JAUNE = [.86, .56, .04], BETON = [.50, .48, .45], BLANC = [.74, .73, .70], BLEU = [.07, .20, .46], GRAVIER = [.40, .365, .32], PISTE = [.42, .33, .245];
const versX = M.rz(-Math.PI / 2), versMoinsX = M.rz(Math.PI / 2), versZ = M.rx(Math.PI / 2), TAU = Math.PI * 2;
const hach = (x, z) => { const n = Math.sin(x * 127.1 + z * 311.7) * 43758.5453; return n - Math.floor(n); };
const bruit = (x, z) => { const i = Math.floor(x), j = Math.floor(z), fx = x - i, fz = z - j, u = fx * fx * (3 - 2 * fx), v = fz * fz * (3 - 2 * fz); return mixn(mixn(hach(i, j), hach(i + 1, j), u), mixn(hach(i, j + 1), hach(i + 1, j + 1), u), v); };
const fbm = (x, z, o = 4) => { let a = 0, s = .5; for (let k = 0; k < o; k++) { a += s * bruit(x, z); x = x * 2.03 + 11.3; z = z * 2.03 + 7.1; s *= .5; } return a; };
function haut(x, z) {
  const d = Math.hypot(x, z - 40);
  let h = (fbm(x * .012, z * .012) - .5) * 3.2 * lisse(110, 420, d) + (fbm(x * .004 + 5, z * .004 + 9) - .45) * 30 * lisse(380, 1400, d) + Math.pow(fbm(x * .0008 + 3, z * .0008 + 1, 5), 2.3) * 1050 * lisse(1700, 4600, d) + (bruit(x * .09, z * .09) - .5) * .22;
  let f = 1; for (const p of PLATS) f = Math.min(f, lisse(p[2], p[2] + 34, Math.hypot(x - p[0], z - p[1])));
  return h * f;
}
function atlas() {
  const c = document.createElement('canvas'); c.width = 2048; c.height = 1024; const x = c.getContext('2d'); x.fillStyle = '#222'; x.fillRect(0, 0, 2048, 1024);
  NOMS.forEach((n, i) => { const X = i * 400; x.fillStyle = '#0d3b46'; x.fillRect(X, 0, 400, 200); x.strokeStyle = '#e9e4d6'; x.lineWidth = 8; x.strokeRect(10, 10, 380, 180); x.setTransform(1, 0, 0, 1, X, 0); x.strokeRect(10, 10, 380, 180); x.fillStyle = '#f3eee0'; x.font = '132px Anton'; x.textBaseline = 'middle'; x.fillText(n, 30, 104); x.font = '500 30px "DM Sans"'; x.fillText('Puits', 290, 70); x.fillText('ESP', 290, 112); x.setTransform(1, 0, 0, 1, 0, 0); });
  x.setTransform(1, 0, 0, 1, 0, 256); x.fillStyle = '#f4f2ea'; x.fillRect(0, 0, 256, 256); x.strokeStyle = '#111'; x.fillStyle = '#111';
  for (let k = 0; k <= 30; k++) { const a = Math.PI * .75 + k / 30 * Math.PI * 1.5, r0 = k % 5 ? 98 : 88; x.lineWidth = k % 5 ? 3 : 6; x.beginPath(); x.moveTo(128 + Math.cos(a) * r0, 128 + Math.sin(a) * r0); x.lineTo(128 + Math.cos(a) * 110, 128 + Math.sin(a) * 110); x.stroke(); }
  x.font = '600 22px "DM Sans"'; x.textAlign = 'center'; x.fillText('psi', 128, 200); x.strokeStyle = '#b3180f'; x.lineWidth = 7; x.beginPath(); x.moveTo(128, 128); x.lineTo(128 + Math.cos(-1.0) * 92, 128 + Math.sin(-1.0) * 92); x.stroke(); x.beginPath(); x.arc(128, 128, 11, 0, TAU); x.fill();
  x.setTransform(1, 0, 0, 1, 300, 256); x.fillStyle = '#e9b10c'; x.fillRect(0, 0, 256, 256); x.fillStyle = '#111'; x.beginPath(); x.moveTo(128, 26); x.lineTo(236, 222); x.lineTo(20, 222); x.closePath(); x.fill(); x.fillStyle = '#e9b10c'; x.beginPath(); x.moveTo(128, 62); x.lineTo(206, 204); x.lineTo(50, 204); x.closePath(); x.fill(); x.fillStyle = '#111'; x.beginPath(); x.moveTo(138, 92); x.lineTo(108, 150); x.lineTo(128, 150); x.lineTo(116, 196); x.lineTo(152, 134); x.lineTo(132, 134); x.closePath(); x.fill();
  x.setTransform(1, 0, 0, 1, 0, 0); return c;
}
const UV = (X, Y, w, h) => [X / 2048, 1 - (Y + h) / 1024, (X + w) / 2048, 1 - Y / 1024];

// ---------------------------------------------------------------- pièces de tête de puits
// Les petites pièces (boulons, volants, manomètres, nervures) vont dans un morceau à part, g.fin, qu'on ne dessine que de près.
const fin = g => g.fin ? (g.fin.m = g.m, g.fin) : g;
function joint(g, R, e = .055, nb = 12) {      // deux brides boulonnées, base en y = 0 ; rend la hauteur
  g.tour([[0, 0], [R - .008, 0], [R, .008], [R, e - .004], [R - .006, e], [R - .006, e + .008], [R, e + .012], [R, 2 * e], [R - .008, 2 * e + .008], [0, 2 * e + .008]], 44);
  const c = g.c, m = g.mt, rb = R - .045, d = fin(g); d.mat([.30, .30, .32], .38, 1, 1);
  for (let k = 0; k < nb; k++) { const a = TAU * (k + .5) / nb; d.pousse(M.tr(Math.cos(a) * rb, -.03, Math.sin(a) * rb)); d.cyl(.012, 2 * e + .068, 6); d.prisme(.023, .024); d.pousse(M.tr(0, 2 * e + .044, 0)).prisme(.023, .024).tire(); d.tire(); }
  g.mat(c, m[0], m[1], m[2]); return 2 * e + .008;
}
function volant(g, R) { g.tore(R, R * .085, 36, 8); g.pousse(M.tr(0, -R * .09, 0)).cyl(R * .22, R * .18, 18, R * .03).tire(); for (let k = 0; k < 5; k++) { const a = TAU * k / 5; g.tube([[0, 0, 0], [Math.cos(a) * R, 0, Math.sin(a) * R]], R * .06, 8); } }
function vanne(g, s, coul) {                   // corps centré, écoulement selon y, volant vers +z
  g.mat(coul, .42, 0, 0).boite(.50 * s, .44 * s, .46 * s, .075 * s, 4);
  g.pousse(M.mul(M.tr(0, 0, .225 * s), versZ));
  g.tour([[0, 0], [.15 * s, 0], [.15 * s, .05 * s], [.115 * s, .07 * s], [.115 * s, .19 * s], [.165 * s, .19 * s], [.165 * s, .235 * s], [.07 * s, .255 * s], [.07 * s, .34 * s], [.045 * s, .36 * s], [0, .36 * s]], 36);
  const d = fin(g); d.mat([.3, .3, .32], .38, 1, 1); for (let k = 0; k < 8; k++) { const a = TAU * k / 8; d.pousse(M.tr(Math.cos(a) * .14 * s, .235 * s, Math.sin(a) * .14 * s)).prisme(.016 * s, .02 * s).tire(); }
  d.mat([.78, .78, .80], .22, 1, 1).pousse(M.tr(0, .3 * s, 0)).cyl(.022 * s, .27 * s, 12).tire();
  d.mat(NOIR, .5, 0, 0).pousse(M.tr(0, .55 * s, 0)); volant(d, .21 * s); d.tire(); g.tire();
}
function mano(g0) {                             // manomètre, tige selon y, cadran vers +z
  const g = fin(g0);
  g.mat([.75, .65, .3], .3, 1, 1).cyl(.014, .09, 10); g.pousse(M.tr(0, .09, 0)).prisme(.022, .025).tire();
  g.pousse(M.mul(M.tr(0, .175, -.022), versZ)); g.mat(NOIR, .35, 0, 0).tour([[0, 0], [.066, 0], [.07, .004], [.07, .046], [.064, .05], [.064, .044], [0, .044]], 36); g.tire();
  g.mat(BLANC, .4, 0, 6).pousse(M.tr(0, .175, .0235)).plaque(.094, .094, UV(0, 256, 256, 256)).tire();
}
// Tête de puits complète (arbre de Noël d'un puits à pompe immergée). Origine au sol de la plateforme. Rend les points utiles, en repère local.
function tete(g, bop) {
  const E = 1.0, R = {}, inv0 = M.inv(g.m), loc = p => M.pt(inv0, M.pt(g.m, p)); g.pousse(M.sc(E));
  g.mat(BETON, .9, 0, 2).pousse(M.tr(0, .09, 0)).boite(3.6, .18, 3.6, .03, 2).tire();
  g.mat(SOMBRE, .55, .8, 1).pousse(M.tr(0, .18, 0)).tour([[0, 0], [.40, 0], [.40, .26], [.34, .30], [0, .30]], 44).tire();
  let y = .48; const J = r => { g.pousse(M.tr(0, y, 0)); y += joint(g, r); g.tire(); };
  g.mat(ROUGE, .42, 0, 0).pousse(M.tr(0, y, 0)).tour([[0, 0], [.30, 0], [.30, .06], [.25, .10], [.25, .36], [.30, .40], [.30, .44], [0, .44]], 48).tire();
  for (const sg of [1, -1]) {                   // sorties latérales de la tête de tubage
    g.pousse(M.mul(M.tr(sg * .24, y + .22, 0), sg > 0 ? versX : versMoinsX)); g.mat(ROUGE, .42, 0, 0).cyl(.07, .20, 20); g.pousse(M.tr(0, .2, 0)); const h = joint(g, .13, .028, 6); g.tire();
    g.pousse(M.tr(0, .2 + h + .1, 0)); vanne(g, .42, ROUGE); g.tire(); g.pousse(M.tr(0, .2 + h + .2, 0)); const h2 = joint(g, .13, .028, 6); g.tire();
    if (sg < 0) { g.pousse(M.mul(M.tr(0, .2 + h + .2 + h2, 0), M.sc(.75))); mano(g); g.tire(); } g.tire();
  }
  y += .44; J(.40);
  g.mat(ROUGE, .42, 0, 0).pousse(M.tr(0, y, 0)).tour([[0, 0], [.27, 0], [.27, .05], [.23, .09], [.23, .31], [.27, .35], [.27, .40], [0, .40]], 48).tire(); R.penetrateur = [0, (y + .2) * E, -.22 * E];
  g.pousse(M.mul(M.tr(0, y + .2, -.2), M.rx(-Math.PI / 2 + .7))); g.mat(SOMBRE, .45, .7, 1).tour([[0, 0], [.055, 0], [.055, .22], [.075, .24], [.075, .40], [.05, .44], [0, .44]], 24); R.cable = loc([0, .44, 0]); g.tire();
  y += .40; J(.38);
  if (bop) {                                    // puits en intervention : obturateurs à la place de l'arbre
    const BL = [.09, .20, .40];
    for (let k = 0; k < 2; k++) { g.mat(BL, .45, 0, 0).pousse(M.tr(0, y + .27, 0)).boite(.95, .54, .66, .07, 4).tire(); for (const sg of [1, -1]) { g.pousse(M.mul(M.tr(sg * .47, y + .27, 0), sg > 0 ? versX : versMoinsX)); g.mat(BL, .45, 0, 0).tour([[0, 0], [.2, 0], [.2, .08], [.15, .1], [.15, .5], [.19, .52], [.19, .6], [0, .6]], 28); g.tire(); } y += .54; J(.36); }
    g.mat(BL, .45, 0, 0).pousse(M.tr(0, y, 0)).tour([[0, 0], [.5, 0], [.5, .45], [.42, .72], [.3, .82], [0, .82]], 44).tire(); y += .82; g.tire();
    const q = [0, y * E + 1.4, 0]; return Object.assign(R, { mano: q, jauge: q, duse: q, croix: q, sortie: [1.4, .5, 0], haut: y * E });
  }
  for (let k = 0; k < 2; k++) { g.pousse(M.tr(0, y + .22, 0)); vanne(g, 1, ROUGE); g.tire(); y += .44; J(.34); }
  const yc = y + .21; g.mat(ROUGE, .42, 0, 0).pousse(M.tr(0, yc, 0)).boite(.46, .42, .46, .075, 4).tire(); y += .42; J(.32);
  g.pousse(M.tr(0, y + .22, 0)); vanne(g, 1, ROUGE); g.tire(); y += .44; J(.30);
  g.mat(ROUGE, .42, 0, 0).pousse(M.tr(0, y, 0)).tour([[0, 0], [.22, 0], [.22, .05], [.12, .12], [.09, .22], [.05, .25], [0, .25]], 40).tire(); y += .25;
  g.pousse(M.tr(0, y, 0)); g.mat([.75, .65, .3], .3, 1, 1).cyl(.03, .07, 12); g.pousse(M.mul(M.tr(0, .07, 0), M.sc(1.25))); mano(g); g.tire(); g.tire(); R.mano = [0, (y + .29) * E, .03];
  // transmetteur de pression (la jauge qui parle au système)
  g.pousse(M.mul(M.tr(-.05, y - .08, 0), versMoinsX)); g.mat([.75, .65, .3], .3, 1, 1).cyl(.016, .1, 10); g.mat(BLEU, .35, 0, 0).pousse(M.tr(0, .1, 0)).tour([[0, 0], [.05, 0], [.06, .01], [.06, .15], [.05, .16], [0, .16]], 28).tire(); g.pousse(M.mul(M.tr(0, .18, 0), versMoinsX)); g.mat(BLEU, .35, 0, 0).cyl(.05, .06, 24); g.tire(); R.jauge = loc([0, .18, 0]); g.tire();
  // aile de production : vanne, duse, départ de la ligne
  g.pousse(M.mul(M.tr(.23, yc, 0), versX)); let x = joint(g, .30); g.pousse(M.tr(0, x + .22, 0)); vanne(g, 1, ROUGE); g.tire(); x += .44; g.pousse(M.tr(0, x, 0)); x += joint(g, .30); g.tire();
  g.mat(JAUNE, .42, 0, 0).pousse(M.tr(0, x + .21, 0)).boite(.42, .42, .42, .07, 4).tire(); R.duse = [(.23 + x + .21) * E, yc * E, 0];
  g.pousse(M.tr(0, x + .42, 0)); g.mat(JAUNE, .42, 0, 0).tour([[0, 0], [.14, 0], [.14, .05], [.09, .08], [.09, .30], [.12, .30], [.12, .34], [0, .34]], 32); g.mat([.78, .78, .8], .22, 1, 1).pousse(M.tr(0, .34, 0)).cyl(.02, .2, 10).tire(); g.mat(NOIR, .5, 0, 0).pousse(M.tr(0, .52, 0)); volant(g, .17); g.tire(); g.tire();
  g.pousse(M.mul(M.tr(.21, x + .21, 0), versX)); g.mat(JAUNE, .42, 0, 0); const hs = joint(g, .22, .04, 8); g.tire(); R.sortie = [(.23 + x + .21) * E, (yc - .21 - hs) * E, 0]; g.tire();
  // aile de service : vanne et bride pleine
  g.pousse(M.mul(M.tr(-.23, yc, 0), versMoinsX)); g.mat(ROUGE, .42, 0, 0); x = joint(g, .30); g.pousse(M.tr(0, x + .22, 0)); vanne(g, 1, ROUGE); g.tire(); x += .44; g.pousse(M.tr(0, x, 0)); x += joint(g, .30); g.tire(); g.pousse(M.mul(M.tr(0, x, 0), M.sc(.9))); g.mat([.75, .65, .3], .3, 1, 1).cyl(.02, .05, 10); g.tire(); g.tire();
  g.tire(); R.croix = [0, yc * E, 0]; R.haut = y * E; return R;
}
function poteau(g, x, z, h, r = .05, coul = ACIER) { const met = coul === ACIER || coul === SOMBRE; g.mat(coul, .45, met ? .9 : 0, met ? 1 : 0).pousse(M.tr(x, 0, z)).cyl(r, h, 14).tire(); }
function cabine(g) {                            // local du variateur : origine au centre de la base, porte vers +z
  const L = 6, P = 2.5, Ht = 2.7; g.mat(BETON, .9, 0, 2).pousse(M.tr(0, .1, 0)).boite(L + .5, .2, P + .5, .03, 1).tire();
  g.mat(BLANC, .55, 0, 0).pousse(M.tr(0, .2 + Ht / 2, 0)).boite(L, Ht, P, .04, 2).tire();
  const d = fin(g); d.mat(BLANC, .55, 0, 0); for (let k = 0; k < 40; k++) { const x = -L / 2 + .12 + k * (L - .24) / 39; if (Math.abs(x - 1.6) < .62) continue; for (const sg of [1, -1]) d.pousse(M.tr(x, .2 + Ht / 2, sg * (P / 2 + .012))).boite(.07, Ht - .2, .035, .012, 1).tire(); }
  for (let k = 0; k < 16; k++) for (const sg of [1, -1]) d.pousse(M.tr(sg * (L / 2 + .012), .2 + Ht / 2, -P / 2 + .12 + k * (P - .24) / 15)).boite(.035, Ht - .2, .07, .012, 1).tire();
  g.mat([.25, .32, .38], .5, 0, 0).pousse(M.tr(0, .2 + Ht - .16, 0)).boite(L + .06, .3, P + .06, .03, 1).tire(); g.mat(BLANC, .5, 0, 0).pousse(M.tr(0, .2 + Ht + .05, 0)).boite(L + .2, .1, P + .2, .03, 1).tire();
  g.mat([.30, .33, .36], .5, .2, 0).pousse(M.tr(1.6, .2 + 1.05, P / 2 + .02)).boite(1.0, 2.1, .06, .02, 1).tire(); g.mat(ACIER, .3, 1, 1).pousse(M.tr(1.98, 1.25, P / 2 + .08)).boite(.05, .22, .05, .015, 1).tire();
  g.mat(BLANC, .4, 0, 6).pousse(M.tr(1.6, 1.85, P / 2 + .055)).plaque(.34, .34, UV(300, 256, 256, 256)).tire();
  g.mat([.7, .7, .68], .5, .3, 0).pousse(M.tr(-L / 2 - .38, 1.5, 0)).boite(.7, .9, 1.0, .04, 2).tire(); g.mat(NOIR, .6, 0, 0); for (let k = 0; k < 7; k++) g.pousse(M.tr(-L / 2 - .74, 1.2 + k * .1, 0)).boite(.02, .04, .8, .008, 1).tire();
}
function transfo(g) {
  g.mat(BETON, .9, 0, 2).pousse(M.tr(0, .15, 0)).boite(2.6, .3, 2.2, .03, 1).tire(); g.mat([.34, .40, .38], .5, .2, 0).pousse(M.tr(0, 1.15, 0)).boite(1.7, 1.7, 1.2, .06, 3).tire();
  for (let k = 0; k < 14; k++) for (const sg of [1, -1]) g.pousse(M.tr(-.72 + k * .11, 1.1, sg * .78)).boite(.03, 1.3, .32, .01, 1).tire();
  for (let k = 0; k < 3; k++) { g.pousse(M.tr(-.5 + k * .5, 2.0, 0)); const p = [[0, 0], [.07, 0]]; for (let j = 0; j < 6; j++) p.push([.11, .03 + j * .07], [.055, .06 + j * .07]); p.push([.03, .5], [0, .5]); g.mat([.45, .22, .12], .3, 0, 0).tour(p, 24); g.tire(); }
  g.mat(BLANC, .4, 0, 6).pousse(M.tr(0, 1.3, .605)).plaque(.4, .4, UV(300, 256, 256, 256)).tire();
}
function lampadaire(g, h, lum, lampes) { g.mat(ACIER, .4, 1, 1).tour([[0, 0], [.11, 0], [.09, .3], [.06, h], [0, h]], 16); g.tube(coudes([[0, h - .05, 0], [0, h + .5, 0], [1.2, h + .7, 0]], .4), .04, 10); g.mat(SOMBRE, .5, .5, 0).pousse(M.tr(1.35, h + .68, 0)).boite(.55, .1, .3, .03, 1).tire(); lum.m = g.m; lum.mat([1, .86, .62], .5, 0, 4).pousse(M.tr(1.35, h + .62, 0)).boite(.45, .02, .22, .005, 1).tire(); lampes.push({ p: M.pt(g.m, [1.35, h + .45, 0]), k: .005, c: [1, .80, .52], f: 1 }); }
function echant(P, pas) { const o = [P[0]]; for (let i = 1; i < P.length; i++) { const l = len(sub(P[i], P[i - 1])), n = Math.max(1, Math.round(l / pas)); for (let j = 1; j <= n; j++) o.push(mix3(P[i - 1], P[i], j / n)); } return o; }
function ruban(g, P, larg, dy = .06) { const ch = echant(P, 2.5); let prev = -1; for (let i = 0; i < ch.length; i++) { const a = ch[Math.max(i - 1, 0)], b = ch[Math.min(i + 1, ch.length - 1)], d = norm([b[0] - a[0], 0, b[2] - a[2]]), l = [d[2] * larg / 2, 0, -d[0] * larg / 2]; const A = [ch[i][0] + l[0], 0, ch[i][2] + l[2]], B = [ch[i][0] - l[0], 0, ch[i][2] - l[2]]; A[1] = haut(A[0], A[2]) + dy; B[1] = haut(B[0], B[2]) + dy; const ia = g.pt(A, [0, 1, 0]), ib = g.pt(B, [0, 1, 0]); if (prev >= 0) g.quad(prev, prev + 1, ib, ia); prev = ia; } }
function rocher(g, r, graine, U = 16, Vn = 10) {
  const P = []; for (let j = 0; j <= Vn; j++) for (let i = 0; i <= U; i++) { const a = TAU * (i % U) / U, b = -Math.PI / 2 + Math.PI * j / Vn, d = [Math.cos(b) * Math.cos(a), Math.sin(b), Math.cos(b) * Math.sin(a)], k = r * (.62 + .55 * fbm(d[0] * 1.3 + graine, d[2] * 1.3 + d[1] * 2.1 + graine * 1.7, 3)); P.push([d[0] * k, d[1] * k * .62, d[2] * k]); }
  const base = g.n, at = (i, j) => P[Math.max(0, Math.min(Vn, j)) * (U + 1) + ((i + U) % U)];
  for (let j = 0; j <= Vn; j++) for (let i = 0; i <= U; i++) { let q = cross(sub(at(i, j + 1), at(i, j - 1)), sub(at(i + 1, j), at(i - 1, j))); if (len(q) < 1e-9) q = P[j * (U + 1) + i]; g.pt(P[j * (U + 1) + i], norm(q)); }
  for (let j = 0; j < Vn; j++) for (let i = 0; i < U; i++) { const A = base + j * (U + 1) + i; g.quad(A, A + 1, A + U + 2, A + U + 1); }
}
function touffe(g, s, graine) { const n = 7 + Math.floor(hach(graine, 3) * 6); for (let k = 0; k < n; k++) { const a = TAU * hach(graine, k), h = s * (.5 + .7 * hach(k, graine)), o = .05 + .1 * hach(graine + 1, k), ex = Math.cos(a), ez = Math.sin(a), b = h * (.25 + .5 * hach(k + 5, graine)); g.tube([[ex * o, 0, ez * o], [ex * (o + b * .35), h * .6, ez * (o + b * .35)], [ex * (o + b), h, ez * (o + b)]], i => .014 * s * (1 - i / 2.3), 3); } }


function passerelle(g) {                        // plateforme d'accès aux vannes hautes, derrière l'arbre
  const y = 1.78, x0 = -1.75, x1 = 1.75, z0 = -2.7, z1 = -.66; g.mat(SOMBRE, .6, .8, 1).pousse(M.tr(0, y, (z0 + z1) / 2)).boite(x1 - x0, .06, z1 - z0, .01, 1).tire();
  for (const [x, z] of [[x0 + .06, z0 + .06], [x1 - .06, z0 + .06], [x0 + .06, z1 - .06], [x1 - .06, z1 - .06]]) poteau(g, x, z, y, .045, JAUNE);
  g.mat(JAUNE, .5, 0, 0); const L = [[x0, z1], [x0, z0], [x1, z0], [x1, z1]]; for (const h of [.55, 1.1]) g.tube(coudes(L.map(q => [q[0], y + h, q[1]]), .08), h > 1 ? .026 : .018, 8); for (const q of echant(L.map(q => [q[0], 0, q[1]]), .9)) g.tube([[q[0], y, q[2]], [q[0], y + 1.1, q[2]]], .02, 6);
  g.tube([[x0 + .06, 0, z0 + .06], [x0 + .06, y, z1 - .06]], .025, 6).tube([[x1 - .06, y, z0 + .06], [x1 - .06, 0, z1 - .06]], .025, 6);
  for (const sz of [-.23, .23]) g.tube([[x1 + .1, 0, -1.7 + sz], [x1 + .1, y + 1.15, -1.7 + sz]], .022, 8); for (let k = 1; k < 7; k++) g.tube([[x1 + .1, k * .3, -1.93], [x1 + .1, k * .3, -1.47]], .014, 6);
}
function cloture(g, lx, lz) {
  const hx = lx / 2 - .7, hz = lz / 2 - .7, cotes = [[[-hx, -hz], [hx, -hz]], [[hx, -hz], [hx, hz]], [[hx, hz], [8.4, hz]], [[1.8, hz], [-hx, hz]], [[-hx, hz], [-hx, -hz]]];
  for (const [a, b] of cotes) { for (const q of echant([[a[0], 0, a[1]], [b[0], 0, b[1]]], 3.1)) poteau(g, q[0], q[2], 2.15, .032, ACIER); g.mat(ACIER, .4, 1, 1); for (const h of [.5, 1.1, 1.65]) g.tube([[a[0], h, a[1]], [b[0], h, b[1]]], .013, 4); g.tube([[a[0], 2.12, a[1]], [b[0], 2.12, b[1]]], .024, 6); }
}
function cuve(g) {                              // cuve de produit d'injection dans sa cage, et sa pompe
  g.mat([.35, .28, .2], .8, 0, 2).pousse(M.tr(0, .07, 0)).boite(1.2, .14, 1.0, .02, 1).tire(); g.mat([.88, .89, .86], .3, 0, 3).pousse(M.tr(0, .68, 0)).boite(1.14, 1.05, .94, .08, 3).tire(); g.mat(ACIER, .35, 1, 1);
  for (let k = 0; k <= 6; k++) for (const z of [-.5, .5]) g.tube([[-.6 + k * .2, .14, z], [-.6 + k * .2, 1.24, z]], .012, 5); for (let k = 0; k <= 5; k++) for (const x of [-.6, .6]) g.tube([[x, .14, -.5 + k * .2], [x, 1.24, -.5 + k * .2]], .012, 5);
  for (const h of [.14, .68, 1.24]) g.tube([[-.6, h, -.5], [.6, h, -.5], [.6, h, .5], [-.6, h, .5], [-.6, h, -.5]], .014, 5); g.mat(BLEU, .4, 0, 0).pousse(M.tr(1.15, .3, 0)).boite(.5, .6, .4, .04, 2).tire();
}
function conteneur(g, coul) { const L = 6.06, P = 2.44, Ht = 2.59; g.mat(coul, .55, 0, 0).pousse(M.tr(0, Ht / 2 + .08, 0)).boite(L, Ht, P, .04, 2).tire(); for (let k = 0; k < 34; k++) for (const sg of [1, -1]) g.pousse(M.tr(-L / 2 + .15 + k * (L - .3) / 33, Ht / 2 + .08, sg * (P / 2 + .012))).boite(.08, Ht - .3, .035, .012, 1).tire(); }
function treillis(g, y0, y1, w, d, rl, rb, pas) {  // mât : quatre membrures, croisillons sur trois faces, face avant ouverte
  const X = w / 2, Z = d / 2, C = [[-X, -Z], [X, -Z], [X, Z], [-X, Z]]; for (const c of C) g.tube([[c[0], y0, c[1]], [c[0], y1, c[1]]], rl, 8);
  const n = Math.round((y1 - y0) / pas), h = (y1 - y0) / n;
  for (let k = 0; k < n; k++) for (const [i, j] of [[0, 1], [1, 2], [3, 0]]) { const a = y0 + k * h, b = a + h, p = C[i], q = C[j], s = k % 2; g.tube([[p[0], b, p[1]], [q[0], b, q[1]]], rb, 5); g.tube([[(s ? q : p)[0], a, (s ? q : p)[1]], [(s ? p : q)[0], b, (s ? p : q)[1]]], rb, 5); }
}
