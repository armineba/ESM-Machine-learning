// decor_coupe.js : la maquette en coupe du puits. Les diamètres sont grossis (échelle non respectée) pour que la pompe se lise à l'écran.
'use strict';
function demiCoque(g, ri, ro, y0, y1, seg = 32) { g.tour([[ri, y0], [ro, y0], [ro, y1], [ri, y1], [ri, y0]], seg, Math.PI, TAU); for (const sg of [1, -1]) { const q = [0, 0, 1], a = g.pt([sg * ri, y0, 0], q), b = g.pt([sg * ro, y0, 0], q), c = g.pt([sg * ro, y1, 0], q), d = g.pt([sg * ri, y1, 0], q); g.quad(a, b, c, d); } }
function construireCoupe() {
  const b = new Geo(), g = new Geo(), F = -134, Lx = 70, Pz = -90, K = 1.6, RT = .62 * K, FD = -124, Q = [0, 0, 1], rep = {};
  const face = (x0, x1, y0, y1) => { const A = b.pt([x0, y0, 0], Q), B = b.pt([x1, y0, 0], Q), C = b.pt([x1, y1, 0], Q), D2 = b.pt([x0, y1, 0], Q); b.quad(A, B, C, D2); };
  face(-Lx, -RT, F, 0); face(RT, Lx, F, 0); face(-RT, RT, F, FD); b.tour([[RT, FD], [RT, 0]], 32, Math.PI, TAU); b.tour([[0, FD], [RT, FD]], 32, Math.PI, TAU);
  { const q = [0, 1, 0], A = b.pt([-Lx, 0, Pz], q), B = b.pt([Lx, 0, Pz], q), C = b.pt([Lx, 0, 0], q), D2 = b.pt([-Lx, 0, 0], q); b.quad(A, B, C, D2); for (const sx of [-1, 1]) { const n = [sx, 0, 0], a = b.pt([sx * Lx, F, Pz], n), c = b.pt([sx * Lx, F, 0], n), d = b.pt([sx * Lx, 0, 0], n), e = b.pt([sx * Lx, 0, Pz], n); b.quad(a, c, d, e); } }
  // tête de puits, en surface
  g.pousse(M.sc(K)); const R = tete(g); g.tire(); rep.mano = mul(R.mano, K);
  g.mat(GRAVIER, .95, 0, 5).pousse(M.tr(0, 0, -14)).boite(46, .06, 28, .02, 1).tire();
  // ciment, tubage, tube de production, fluide qui monte
  g.mat(BETON, .9, 0, 2); demiCoque(g, .575 * K, RT - .004, FD + 2, -.02, 36); g.mat([.34, .35, .38], .42, .9, 1); demiCoque(g, .535 * K, .575 * K, FD + 2, .02, 36);
  for (let y = -11; y > FD + 3; y -= 12) demiCoque(g, .575 * K, .605 * K, y - .3, y + .3, 36);
  const YT = -99.3; g.mat([.52, .53, .56], .36, 1, 1); demiCoque(g, .172 * K, .205 * K, YT, .3, 28); for (let y = -8.5; y > YT + 2; y -= 9) demiCoque(g, .205 * K, .245 * K, y - .22, y + .22, 28);
  g.mat([.66, .32, .05], 1, 0, 7).pousse(M.tr(0, YT, 0)).cyl(.168 * K, -YT + .3, 28).tire();
  g.mat(NOIR, .55, 0, 3).tube(echant([[-.26 * K, .2, 0], [-.26 * K, YT - .6, 0], [-.66, YT - 1.6, 0], [-.66, -106.0, 0]], 3), .06, 10); g.mat([.7, .7, .72], .3, 1, 1); for (let y = -4; y > YT; y -= 4.5) g.pousse(M.tr(-.19, y, 0)).boite(.58, .14, .2, .03, 1).tire();
  // la pompe immergée : refoulement, étages, aspiration, protecteur, moteur, capteur de fond
  const CP = [.16, .24, .36], CM = [.13, .14, .16], rp = .55;
  g.mat(CP, .40, .5, 0).tour([[0, -100], [rp, -100], [rp, -99.8], [.42, -99.45], [.335, -99.3], [.335, -99.0], [0, -99.0]], 44); rep.pd = [rp * .8, -99.6, .5];
  { const p = [[0, -103.4], [rp, -103.4]]; for (let k = 0; k < 8; k++) { const y = -103.4 + k * .425; p.push([rp, y + .05], [rp - .03, y + .09], [rp - .03, y + .34], [rp, y + .38]); } p.push([rp, -100], [0, -100]); g.mat(CP, .36, .5, 0).tour(p, 52); } rep.pompe = [rp * .95, -101.7, .4];
  g.mat(CM, .5, .6, 1).tour([[0, -104.3], [.48, -104.3], [.48, -103.4], [0, -103.4]], 44); g.mat([.015, .015, .015], .9, 0, 3); for (let r = 0; r < 3; r++) for (let k = 0; k < 14; k++) { const a = TAU * (k + (r % 2) * .5) / 14; g.pousse(M.mul(M.tr(Math.cos(a) * .465, -104.1 + r * .25, Math.sin(a) * .465), M.mul(M.ry(-a), versX))).tour([[0, 0], [.065, 0], [.065, .03], [0, .03]], 12).tire(); } rep.pi = [-.42, -103.85, .45];
  g.mat(CP, .40, .5, 0).tour([[0, -106.1], [.51, -106.1], [.51, -105.3], [.40, -105.2], [.40, -105.1], [.51, -105.0], [.51, -104.3], [0, -104.3]], 44);
  { const p = [[0, -108.9], [.58, -108.9], [.58, -108.75]]; for (let k = 0; k < 3; k++) { const y = -108.6 + k * .8; p.push([.58, y], [.555, y + .04], [.555, y + .1], [.58, y + .14]); } p.push([.58, -106.25], [.53, -106.1], [0, -106.1]); g.mat(CM, .42, .6, 0).tour(p, 52); } rep.moteur = [.56, -107.6, .4];
  g.mat([.55, .56, .58], .3, 1, 1).tour([[0, -109.75], [.16, -109.7], [.32, -109.5], [.35, -109.2], [.35, -108.9], [0, -108.9]], 40); rep.capteur = [-.33, -109.3, .4];
  g.mat([.3, .9, 1], .5, 0, 4).pousse(M.tr(0, -109.25, 0)).tour([[.352, 0], [.362, .04], [.352, .08]], 40).tire();
  // perforations vers le réservoir
  g.mat([1, .55, .12], .18, 0, 4); for (let k = 0; k < 6; k++) for (const sx of [-1, 1]) { const y = -112.5 - k * 1.5 - (sx > 0 ? .7 : 0); g.tube([[sx * .56 * K, y, -.04], [sx * (2.4 + .8 * hach(k, sx)), y, -.04]], i => i ? .03 : .09, 8); } rep.reservoir = [4.5, -116, .3];
  g.mat(BETON, .9, 0, 2).pousse(M.tr(0, FD, 0)); demiCoque(g, .001, .535 * K, 0, 2.2, 30); g.tire();
  return { bloc: b, g, reperes: rep };
}
