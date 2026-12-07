// decor_site.js : le site. Cinq plateformes de puits, un appareil de reprise sur W01, lignes, installation centrale, relief, végétation.
// Le décor est découpé en morceaux (une plateforme, l'installation, des cases de rochers et d'herbe) pour ne dessiner que ce qui se voit.
'use strict';
function appareil(g, lum, lampes) {             // appareil de reprise : camion porteur, mât de 30 m, plancher de travail, parc à tiges
  const RV = [.72, .07, .05], JA = [.88, .62, .05], TG = [.42, .36, .30];
  g.mat(SOMBRE, .55, .6, 1).pousse(M.tr(0, 1.25, -9.2)).boite(2.5, .4, 12.6, .05, 1).tire();
  for (const z of [-3.9, -5.4, -6.9, -12.4, -13.9]) for (const sx of [1, -1]) { g.pousse(M.mul(M.tr(sx * 1.02, .62, z), sx > 0 ? versX : versMoinsX)); g.mat([.03, .03, .032], .85, 0, 3).tour([[.3, 0], [.54, 0], [.62, .08], [.62, .34], [.54, .42], [.3, .42]], 28); g.mat([.6, .6, .62], .4, 1, 1).tour([[0, .3], [.3, .3], [.3, .36], [.12, .40], [0, .40]], 20); g.tire(); }
  g.mat(BLANC, .45, 0, 0).pousse(M.tr(0, 2.45, -14.4)).boite(2.5, 2.0, 2.1, .12, 3).tire(); g.mat([.04, .06, .08], .08, 0, 0).pousse(M.tr(0, 2.85, -15.46)).boite(2.1, .85, .04, .01, 1).tire(); for (const sx of [1, -1]) g.pousse(M.tr(sx * 1.255, 2.85, -14.5)).boite(.03, .8, 1.3, .01, 1).tire();
  g.mat(JA, .45, 0, 0).pousse(M.tr(0, 2.35, -11.2)).boite(2.4, 1.8, 3.4, .08, 3).tire(); g.mat(SOMBRE, .5, .7, 1); for (const sx of [-.8, .8]) g.pousse(M.tr(sx, 3.25, -12.2)).cyl(.075, 1.5, 12).tire();
  g.mat(SOMBRE, .5, .8, 1).pousse(M.mul(M.tr(-.75, 2.25, -7.2), versX)).tour([[0, 0], [.75, 0], [.75, .06], [.5, .06], [.5, 1.44], [.75, 1.44], [.75, 1.5], [0, 1.5]], 36).tire(); g.mat(JA, .45, 0, 0); for (const sx of [-.95, .95]) g.pousse(M.tr(sx, 2.1, -7.2)).boite(.18, 1.7, 2.0, .04, 1).tire();
  for (const [x, z] of [[1.75, -4.4], [-1.75, -4.4], [1.75, -12.6], [-1.75, -12.6]]) { g.mat(JA, .45, 0, 0).pousse(M.tr(x, .85, z)).boite(.3, 1.2, .3, .04, 1).tire(); g.mat(SOMBRE, .6, .8, 1).pousse(M.tr(x, 0, z)).cyl(.34, .12, 20).tire(); g.pousse(M.tr(x * .78, 1.25, z)).boite(.9, .2, .25, .03, 1).tire(); }
  // mât incliné au-dessus du puits
  const MT = M.mul(M.tr(0, 1.8, -2.95), M.rx(.092)), mt = p => M.pt(MT, p);
  g.pousse(MT); g.mat(BLANC, .45, 0, 0); treillis(g, 0, 16.5, 2.0, 1.5, .078, .032, 1.5); g.mat(RV, .45, 0, 0); treillis(g, 15.2, 30.6, 1.56, 1.14, .062, .028, 1.4);
  g.mat(JA, .45, 0, 0).pousse(M.tr(0, 30.75, .1)).boite(2.3, .3, 1.9, .04, 1).tire(); g.mat(SOMBRE, .45, .8, 1); for (const sx of [-.3, .3]) g.pousse(M.mul(M.tr(sx - .06, 31.45, .55), versX)).cyl(.52, .12, 32, .02).tire();
  g.mat(JA, .5, 0, 0).tube(coudes([[-1.1, 31.9, -.8], [1.1, 31.9, -.8], [1.1, 31.9, 1.0], [-1.1, 31.9, 1.0], [-1.1, 31.9, -.8]], .1), .025, 6); for (const [x, z] of [[-1.1, -.8], [1.1, -.8], [1.1, 1.0], [-1.1, 1.0]]) g.tube([[x, 30.9, z], [x, 31.9, z]], .025, 6);
  g.mat(SOMBRE, .6, .8, 1).pousse(M.tr(0, 17.6, 1.55)).boite(2.0, .07, 1.7, .01, 1).tire(); g.mat(JA, .5, 0, 0).tube(coudes([[-1, 18.7, .75], [-1, 18.7, 2.4], [1, 18.7, 2.4], [1, 18.7, .75]], .1), .025, 6); for (const [x, z] of [[-1, 2.4], [1, 2.4], [-1, 1.5], [1, 1.5]]) g.tube([[x, 17.6, z], [x, 18.7, z]], .022, 6);
  g.tube([[0, 30.9, -.5], [0, 33.0, -.5]], .03, 6);
  for (const yy of [11, 23]) g.mat(SOMBRE, .5, .5, 0).pousse(M.tr(0, yy, .8)).boite(.7, .22, .3, .03, 1).tire();
  g.tire();
  lum.m = M.mul(g.m, MT); lum.mat([1, .06, .03], .5, 0, 4).pousse(M.tr(0, 33.1, -.5)).sphere(.14, 16).tire(); for (const yy of [11, 23]) lum.mat([.9, .95, 1], .45, 0, 4).pousse(M.tr(0, yy - .12, .82)).boite(.6, .02, .24, .004, 1).tire();
  lampes.push({ p: M.pt(g.m, mt([0, 11, 1.2])), k: .006, c: [.85, .92, 1.0], f: 2.2 });
  g.mat([.75, .75, .78], .25, 1, 1); for (const sx of [-.9, .9]) g.tube([[sx, 1.7, -5.6], mt([sx, 7, -.75])], .09, 12);
  // moufle, crochet, tige en cours de remontée, câbles
  const B = [0, 13.5, .25]; g.mat(JA, .45, 0, 0).pousse(M.tr(B[0], B[1], B[2])).boite(.6, 1.3, .4, .08, 2).tire(); g.mat(SOMBRE, .45, .8, 1).pousse(M.tr(0, B[1] - 1.0, B[2])).tour([[0, 0], [.12, 0], [.16, .2], [.1, .4], [0, .4]], 20).tire(); for (const sx of [-.22, .22]) g.tube([[sx, B[1] - .9, B[2]], [sx * .7, B[1] - 2.6, B[2]]], .03, 8);
  g.mat(SOMBRE, .45, .8, 1).pousse(M.tr(0, B[1] - 2.85, B[2])).boite(.5, .3, .32, .05, 1).tire(); g.mat(TG, .5, .8, 1).tube([[0, B[1] - 2.8, B[2]], [0, 3.2, 0]], .05, 12);
  g.mat(NOIR, .5, .6, 3); const cr = mt([0, 31.4, .55]); for (let k = 0; k < 6; k++) { const dx = -.25 + k * .1; g.tube([[cr[0] + dx, cr[1], cr[2]], [B[0] + dx, B[1] + .65, B[2]]], .011, 5); } g.tube([mt([0, 31.4, -.2]), [0, 2.9, -7.0]], .011, 5);
  g.mat(TG, .5, .8, 1); for (let k = 0; k < 9; k++) for (const sx of [1, -1]) for (const r of [0, 1]) g.tube([[sx * (.38 + k * .1), 3.95, 1.0 + r * .12], [sx * (.38 + k * .095), 19.9, .55 + r * .12]], .042, 8, true);
  // plancher de travail, escalier, glissière et passerelle à tiges
  const PY = 3.9; g.mat(SOMBRE, .6, .8, 1).pousse(M.tr(0, PY, .35)).boite(4.6, .12, 4.4, .02, 1).tire(); g.pousse(M.tr(0, PY + .06, 0)).cyl(.5, .06, 28).tire();
  for (const [x, z] of [[-2.2, -1.75], [2.2, -1.75], [-2.2, 2.45], [2.2, 2.45]]) poteau(g, x, z, PY, .09, JA);
  g.mat(JA, .5, 0, 0); for (const [a, b] of [[[-2.2, 0, -1.75], [-2.2, PY, 2.45]], [[2.2, PY, -1.75], [2.2, 0, 2.45]], [[-2.2, 0, -1.75], [2.2, PY, -1.75]]]) g.tube([a, b], .04, 6);
  for (const L of [[[2.3, -1.85], [-2.3, -1.85], [-2.3, 2.55], [-.6, 2.55]], [[.6, 2.55], [2.3, 2.55], [2.3, .9]]]) { for (const h of [.55, 1.1]) g.tube(coudes(L.map(q => [q[0], PY + h, q[1]]), .08), h > 1 ? .028 : .02, 6); for (const q of echant(L.map(q => [q[0], 0, q[1]]), 1.1)) g.tube([[q[0], PY, q[2]], [q[0], PY + 1.1, q[2]]], .022, 6); }
  for (const sz of [-.45, .45]) g.tube([[2.3, PY, -.9 + sz], [6.2, .1, -.9 + sz]], .04, 6).tube([[2.3, PY + 1.0, -.9 + sz], [6.2, 1.1, -.9 + sz]], .025, 6); g.mat(SOMBRE, .6, .8, 1); for (let k = 1; k < 14; k++) g.pousse(M.tr(2.3 + k * .28, PY - k * .272, -.9)).boite(.26, .03, .9, .008, 1).tire();
  g.mat(SOMBRE, .55, .8, 1).pousse(M.mul(M.tr(0, PY / 2 + .45, 4.75), M.rx(.72))).boite(.9, .08, 5.6, .02, 1).tire(); g.pousse(M.tr(0, .95, 11.3)).boite(1.3, .1, 9, .02, 1).tire(); for (const z of [7.6, 11.3, 15]) for (const sx of [-.5, .5]) poteau(g, sx, z, .95, .045, SOMBRE);
  for (const x of [-13, -8]) g.mat(SOMBRE, .55, .8, 1).pousse(M.tr(x, .45, 8)).boite(.25, .9, 6.2, .03, 1).tire(); g.mat(TG, .5, .8, 1); for (let c = 0; c < 2; c++) for (let k = 0; k < 18 - c; k++) g.tube([[-15.4, .97 + c * .115, 5.3 + k * .3 + c * .15], [-5.6, .97 + c * .115, 5.3 + k * .3 + c * .15]], .058, 10, true);
  const top = mt([0, 30.6, 0]); for (const [x, z] of [[15.5, 13], [-15.5, 13.5], [15.5, -14.5], [-16.5, -14.5]]) { g.mat(NOIR, .5, .6, 3).tube([[top[0] + Math.sign(x) * .8, top[1], top[2]], [x, .3, z]], .016, 5); g.mat(BETON, .9, 0, 2).pousse(M.tr(x, .2, z)).boite(.8, .5, .8, .04, 1).tire(); }
  return { sommet: M.pt(g.m, mt([0, 33.5, 0])), plancher: M.pt(g.m, [0, PY + 1.5, 0]) };
}

function construireSite() {
  const morceaux = [], nouveau = loin => { const g = new Geo(); morceaux.push({ g, loin }); return g; };
  const sol = new Geo(), lum = new Geo(), feux = {}, reperes = {}, lampes = [], RZ = 64;
  // relief : grille serrée au centre, lâche vers l'horizon
  const N = 290, X = u => Math.sign(u) * (Math.pow(Math.abs(u), 2.3) * 6400 + Math.abs(u) * 185), xs = []; for (let i = 0; i <= N; i++) xs.push(X(i / N * 2 - 1));
  for (let j = 0; j <= N; j++) for (let i = 0; i <= N; i++) { const x = xs[i], z = xs[j] + 40, e = Math.max(1.2, Math.hypot(x, z - 40) * .012); sol.pt([x, haut(x, z), z], norm([haut(x - e, z) - haut(x + e, z), 2 * e, haut(x, z - e) - haut(x, z + e)])); }
  for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) { const A = j * (N + 1) + i; sol.quad(A, A + N + 1, A + N + 2, A + 1); }
  // réseau : pistes, lignes de production, ligne électrique
  const rz = nouveau(); rz.mat(PISTE, .95, 0, 5); ruban(rz, [[-1500, 0, RZ + 40], [-700, 0, RZ + 6], [-300, 0, RZ], [300, 0, RZ], [700, 0, RZ - 10], [1500, 0, RZ - 60]], 7.5);
  for (const p of Object.values(PUITS)) ruban(rz, [[p[0] + 5, 0, p[2] + 13], [p[0] + 5, 0, RZ]], 5.5, .07); ruban(rz, [[-32, 0, RZ], [-32, 0, 122]], 6.5, .07);
  for (const n of NOMS) {
    const g = nouveau(), p = PUITS[n], O = [p[0], HP, p[2]], rig = n === 'W01', k = NOMS.indexOf(n); g.fin = nouveau(120); g.mat(GRAVIER, .95, 0, 5).pousse(M.tr(p[0], -.03, p[2])).boite(38, .5, 34, .22, 3).tire();
    g.pousse(M.tr(O[0], O[1], O[2])); const R = tete(g, rig); let A = null;
    if (rig) A = appareil(g, lum, lampes);
    else {
      for (const [bx, bz] of [[2.1, 2.1], [-2.1, 2.1]]) { g.mat(JAUNE, .5, 0, 0).pousse(M.tr(bx, 0, bz)).tour([[0, 0], [.07, 0], [.07, 1.0], [.05, 1.05], [0, 1.05]], 16).tire(); g.mat(NOIR, .5, 0, 0).pousse(M.tr(bx, .55, bz)).cyl(.072, .14, 16).tire(); }
      passerelle(g); g.pousse(M.tr(5.2, 0, -5.2)); cuve(g); g.tire();
      // boîte de jonction, chemin de câbles, câble de la pompe, liaison de la jauge
      poteau(g, -3.0, -3.4, 1.3, .04); g.mat([.72, .72, .70], .45, .3, 0).pousse(M.tr(-3.0, 1.35, -3.4)).boite(.5, .6, .25, .03, 2).tire();
      for (let j = 0; j < 3; j++) poteau(g, -6.4 + j * 1.3, -6.3 + j * 1.05, .55, .03); g.mat(ACIER, .4, 1, 1).tube([[-7, .6, -6.7], [-3.0, .6, -3.6]], .09, 4);
      g.mat(NOIR, .6, 0, 3).tube(coudes([[-7, 1.0, -6.8], [-7, .68, -6.7], [-3.1, .68, -3.6], [-3.0, 1.1, -3.45]], .2), .035, 10).tube(coudes([[-3.0, 1.1, -3.3], [-2.9, .12, -3.0], [-.6, .12, -3.0], [0, .12, R.cable[2] - .9], [0, R.cable[1] + .25, R.cable[2] - .35], R.cable], .22), .032, 10);
      g.mat([.5, .5, .52], .4, 1, 1).tube(coudes([R.jauge, [R.jauge[0] - .3, R.jauge[1] - .1, R.jauge[2] - .5], [-.9, 1.95, -1.2], [-1.6, 1.95, -2.9], [-2.9, 1.5, -3.3]], .15), .012, 6);
    }
    g.pousse(M.tr(-10, 0, -8)); cabine(g); g.tire(); g.pousse(M.tr(-16.2, 0, -8)); transfo(g); g.tire(); g.pousse(M.mul(M.tr(13, 0, -11), M.ry(2.4))); lampadaire(g, 7, lum, lampes); g.tire();
    // feu d'état de la jauge
    const F = rig ? [-3.6, 3.6] : [-2.3, 2.3]; poteau(g, F[0], F[1], 2.9, .035); g.mat(SOMBRE, .5, .5, 0).pousse(M.tr(F[0], 2.9, F[1])).cyl(.07, .06, 16).tire(); const fg = new Geo(); fg.mat([1, 1, 1], .1, 0, 4).pousse(M.tr(O[0] + F[0], O[1] + 2.96, O[2] + F[1])).tour([[0, 0], [.06, 0], [.06, .16], [.045, .19], [0, .19]], 20).tire(); feux[n] = fg;
    for (const sx of [-.8, .8]) poteau(g, 11 + sx, 15.6, 2.0, .035); g.mat(BLANC, .5, 0, 6).pousse(M.tr(11, 1.55, 15.65)).plaque(1.9, .95, UV(k * 400, 0, 400, 200)).tire(); g.mat(SOMBRE, .5, .5, 0).pousse(M.tr(11, 1.55, 15.62)).boite(1.96, 1.01, .03, .01, 1).tire();
    g.tire();
    // ligne de production : descente de la duse, départ vers le collecteur
    const xm = (k - 2) * 1.1, zc = 40 + k * .9, S = R.sortie, deb = rig ? [S] : [S, [S[0], .5, S[2]]];
    const ch = coudes([...deb, [9, .5, 0], [9, .5, 15.5], [9, .5, zc - p[2]], [xm - p[0], .5, zc - p[2]], [xm - p[0], .5, RZ - 7 - p[2]], [xm - p[0], -.9, RZ - 5 - p[2]], [xm - p[0], -.9, RZ + 5 - p[2]], [xm - p[0], .5, RZ + 7 - p[2]], [xm - p[0], .5, 126.5 - p[2]], [xm - p[0], 1.15, 127.5 - p[2]]], .35);
    rz.pousse(M.tr(O[0], O[1], O[2])); rz.mat(ACIER, .34, 1, 1).tube(ch, .085, 14, true); rz.pousse(M.tr(S[0] + 2.0, .5, 0)); rz.pousse(versX); joint(rz, .15, .03, 8); rz.tire(); rz.pousse(M.mul(M.tr(.5, 0, 0), M.sc(.8))); mano(rz); rz.tire(); rz.tire();
    rz.mat(BETON, .9, 0, 2); let acc = 0; for (let i = 1; i < ch.length; i++) { acc += len(sub(ch[i], ch[i - 1])); if (acc > 6.5 && Math.abs(ch[i][1] - .5) < .01) { acc = 0; rz.pousse(M.tr(ch[i][0], -.04, ch[i][2])).boite(.5, .9, .5, .03, 1).tire(); } }
    rz.tire();
    reperes[n] = { base: O, mano: add(O, R.mano), duse: add(O, R.duse), jauge: add(O, R.jauge), croix: add(O, R.croix), ligne: add(O, [S[0] + 2.5, .62, 0]), cable: add(O, R.cable), feu: add(O, [F[0], 3.07, F[1]]), haut: O[1] + R.haut, appareil: A };
  }
  // ligne électrique
  const pts = []; for (let k = -6; k <= 6; k++) { const x = k * 58, z = -48 - 14 * Math.cos(k * .28); pts.push([x, haut(x, z), z]); }
  for (const p of pts) { rz.pousse(M.tr(p[0], p[1], p[2])); rz.mat([.32, .24, .17], .9, 0, 2).tour([[0, 0], [.17, 0], [.12, 10.5], [0, 10.5]], 14); rz.pousse(M.tr(0, 9.6, 0)).boite(2.6, .14, .14, .02, 1).tire(); for (const sx of [-1.15, 0, 1.15]) rz.mat([.5, .6, .62], .25, 0, 0).pousse(M.tr(sx, sx ? 9.67 : 10.5, 0)).tour([[0, 0], [.06, 0], [.09, .06], [.05, .1], [.09, .16], [.04, .22], [0, .22]], 12).tire(); rz.tire(); }
  rz.mat(NOIR, .5, .6, 3); for (let i = 1; i < pts.length; i++) for (const sx of [-1.15, 0, 1.15]) { const a = add(pts[i - 1], [sx, sx ? 9.9 : 10.72, 0]), b = add(pts[i], [sx, sx ? 9.9 : 10.72, 0]), ch = []; for (let j = 0; j <= 14; j++) { const t = j / 14, q = mix3(a, b, t); q[1] -= 1.5 * 4 * t * (1 - t); ch.push(q); } rz.tube(ch, .024, 5); }
  // installation centrale : collecteur, séparateur, bacs, bâtiment, conteneurs
  const g = nouveau(), U0 = [USINE[0], HP, USINE[2]]; g.mat(GRAVIER, .95, 0, 5).pousse(M.tr(USINE[0], -.03, USINE[2])).boite(98, .5, 66, .22, 3).tire();
  g.pousse(M.tr(U0[0], U0[1], U0[2]));
  g.mat(ACIER, .34, 1, 1).pousse(M.mul(M.tr(-5, 1.15, -22.5), versX)).cyl(.17, 10, 24, .02).tire(); for (const x2 of [-4, 0, 4]) g.mat(BETON, .9, 0, 2).pousse(M.tr(x2, .45, -22.5)).boite(.6, .9, .6, .03, 1).tire();
  for (let k = 0; k < 5; k++) { g.pousse(M.tr((k - 2) * 1.1, .93, -22.5)); vanne(g, .55, JAUNE); g.tire(); }
  g.mat(ACIER, .34, 1, 1).tube(coudes([[5, 1.15, -22.5], [8, 1.15, -22.5], [8, 1.15, -12], [-6, 1.15, -12], [-6, 2.6, -8], [-9, 3.4, -5.3]], .5), .13, 16);
  g.pousse(M.tr(-14, 0, -4)); {
    const r = 1.45, L = 9, p = []; for (let j = 0; j <= 10; j++) { const a = Math.PI / 2 * j / 10; p.push([r * Math.sin(a), -.7 * Math.cos(a)]); } p.push([r, L]); for (let j = 1; j <= 10; j++) { const a = Math.PI / 2 * j / 10; p.push([r * Math.cos(a), L + .7 * Math.sin(a)]); }
    g.mat([.78, .79, .76], .42, 0, 0).pousse(M.mul(M.tr(-L / 2, 2.55, 0), versX)).tour(p, 56); for (const yy of [.9, 3.2, 5.5, 7.8]) g.pousse(M.tr(0, yy, 0)).tour([[r, 0], [r + .015, .01], [r + .015, .05], [r, .06]], 56).tire(); g.tire();
    for (const sx of [-2.8, 2.8]) { g.mat(BETON, .9, 0, 2).pousse(M.tr(sx, .5, 0)).boite(.6, 1.0, 2.6, .04, 1).tire(); g.mat(SOMBRE, .5, .6, 1).pousse(M.tr(sx, 1.25, 0)).boite(.4, .7, 2.3, .04, 1).tire(); }
    for (const [sx, h, rr] of [[-3, .7, .16], [-.6, 1.1, .13], [1.4, .6, .2], [3.3, .9, .12]]) { g.mat([.78, .79, .76], .42, 0, 0).pousse(M.tr(sx, 3.9, 0)).cyl(rr, h, 20).tire(); g.pousse(M.tr(sx, 3.9 + h, 0)); joint(g, rr + .09, .03, 8); g.tire(); }
    g.mat(JAUNE, .5, 0, 0); for (const sz of [-1.2, 1.2]) g.tube([[-4, 4.9, sz], [4, 4.9, sz]], .025, 8).tube([[-4, 4.35, sz], [4, 4.35, sz]], .02, 8); for (let k = 0; k <= 8; k++) for (const sz of [-1.2, 1.2]) g.tube([[-4 + k, 3.8, sz], [-4 + k, 4.9, sz]], .022, 8);
    g.mat(SOMBRE, .6, .7, 1).pousse(M.tr(0, 3.82, 0)).boite(8.2, .06, 2.5, .01, 1).tire(); g.mat(JAUNE, .5, 0, 0); for (const sz of [-.25, .25]) g.tube([[4.6, 0, sz], [4.25, 3.9, sz]], .025, 8); for (let k = 1; k < 13; k++) g.tube([[4.6 - k * .027, k * .3, -.25], [4.6 - k * .027, k * .3, .25]], .016, 6);
  } g.tire();
  for (const [bx, bz, r, h] of [[20, 2, 7, 9.5], [37, -10, 5.5, 8]]) {
    g.pousse(M.tr(bx, 0, bz)); const p = [[0, 0], [r + .25, 0], [r + .25, .12], [r, .12]]; for (let yy = 1.9; yy < h; yy += 1.9) p.push([r, yy - .02], [r + .012, yy], [r, yy + .02]); p.push([r, h], [r + .08, h], [r + .08, h + .1], [r - .05, h + .1], [.4, h + r * .09], [0, h + r * .09]);
    g.mat([.80, .79, .74], .5, 0, 0).tour(p, 72); g.mat([.24, .27, .30], .5, 0, 0).tour([[r + .004, .12], [r + .004, 1.2]], 72);
    g.mat(JAUNE, .5, 0, 0); const he = [], ri = []; for (let k = 0; k <= 44; k++) { const a = -.6 + k / 44 * 2.3, yy = .3 + k / 44 * (h - .1); he.push([Math.cos(a) * (r + 1.0), yy + 1.05, Math.sin(a) * (r + 1.0)]); ri.push([Math.cos(a) * (r + 1.0), yy, Math.sin(a) * (r + 1.0)]); if (k % 4 === 0) g.tube([ri[k], he[k]], .02, 6); g.pousse(M.mul(M.tr(Math.cos(a) * (r + .55), yy, Math.sin(a) * (r + .55)), M.ry(-a))).boite(.9, .04, .3, .01, 1).tire(); }
    g.tube(he, .025, 8); const rg = []; for (let k = 0; k <= 60; k++) { const a = TAU * k / 60; rg.push([Math.cos(a) * (r - .1), h + 1.15, Math.sin(a) * (r - .1)]); if (k % 4 === 0) g.tube([[Math.cos(a) * (r - .1), h + .1, Math.sin(a) * (r - .1)], rg[k]], .02, 6); } g.tube(rg, .025, 8); g.tire();
  }
  g.pousse(M.tr(-33, 0, 16)); g.mat([.74, .70, .62], .7, 0, 2).pousse(M.tr(0, 1.7, 0)).boite(11, 3.4, 6.5, .04, 2).tire(); g.mat([.30, .30, .32], .6, 0, 0).pousse(M.tr(0, 3.5, 0)).boite(11.8, .22, 7.3, .04, 1).tire();
  g.mat([.05, .07, .09], .08, 0, 0); for (const wx of [-3.4, -.6]) g.pousse(M.tr(wx, 2.0, -3.27)).boite(1.8, 1.1, .06, .01, 1).tire(); g.mat([.25, .30, .34], .5, .2, 0).pousse(M.tr(3.2, 1.1, -3.27)).boite(1.1, 2.2, .07, .02, 1).tire(); g.tire();
  g.mat(ACIER, .34, 1, 1).tube(coudes([[-9, 2.55, -4], [-7, 2.55, 6], [6, 1.2, 8], [12.6, 1.2, 4]], .6), .11, 14).tube(coudes([[-12, 3.9, -4], [-12, 5.4, -4], [-12, 5.4, 12], [-40, 5.4, 12], [-40, .4, 12], [-47, .4, 22]], .6), .09, 12);
  for (const px of [-18, -26, -34]) { for (const pz of [11.2, 12.8]) poteau(g, px, pz, 5.3, .06, SOMBRE); g.mat(SOMBRE, .5, .7, 1).tube([[px, 5.3, 11.2], [px, 5.3, 12.8]], .06, 8); }
  for (const [lx, lz, a] of [[-44, -28, .8], [44, -26, 2.4], [40, 28, 3.9]]) { g.pousse(M.mul(M.tr(lx, 0, lz), M.ry(a))); lampadaire(g, 9, lum, lampes); g.tire(); }
  g.pousse(M.mul(M.tr(8, 0, 24), M.ry(.12))); conteneur(g, [.10, .24, .40]); g.tire(); g.pousse(M.mul(M.tr(15.5, 0, 25), M.ry(-.05))); conteneur(g, [.48, .16, .08]); g.tire();
  g.tire();
  // torche
  const tr = nouveau(), T0 = [-78, haut(-78, 196), 196]; tr.pousse(M.tr(T0[0], T0[1], T0[2])); tr.mat(BETON, .9, 0, 2).pousse(M.tr(0, .2, 0)).boite(3, .4, 3, .04, 1).tire(); tr.mat([.42, .40, .38], .5, .8, 1).tour([[0, 0], [.34, 0], [.30, .5], [.2, 2], [.2, 26.5], [.3, 27], [.32, 28.2], [.26, 28.2], [.26, 27.2], [0, 27.2]], 28);
  tr.mat(NOIR, .5, .6, 3); for (let k = 0; k < 3; k++) { const a = TAU * k / 3 + .5; tr.tube([[0, 19, 0], [Math.cos(a) * 15, 0, Math.sin(a) * 15]], .022, 5); } tr.tire();
  const flamme = new Geo(); { const p = []; for (let j = 0; j <= 18; j++) { const t = j / 18; p.push([Math.sin(Math.PI * Math.pow(t, .62)) * 1.05 * (1 - t * .2), t * 6.2]); } flamme.mat([1, .46, .10], .5, 0, 4).tour(p, 24); }
  lampes.push({ p: [T0[0], T0[1] + 31, T0[2]], k: .0006, c: [1, .45, .12], f: 3.2, flamme: true });
  // rochers et touffes d'herbe sèche, rangés par cases
  const cases = {}, kase = (x, z, t) => { const c = t + Math.floor(x / 90) + '_' + Math.floor(z / 90); return cases[c] || (cases[c] = nouveau(t === 'h' ? 210 : 1100)); };
  let nr = 0, nt = 0; const libre = (x, z, m) => { for (const p of PLATS) if (Math.hypot(x - p[0], z - p[1]) < p[2] + m) return false; if (Math.abs(z - RZ) < 8 + m * .3 && Math.abs(x) < 320) return false; for (const p of Object.values(PUITS)) if (Math.abs(x - p[0] - 5) < 6 && z > p[2] && z < RZ) return false; return !(Math.abs(x + 32) < 6 && z > RZ && z < 125) && !(Math.abs(x) < 6 && z > 30 && z < 130); };
  for (let k = 0; k < 3200 && nr < 520; k++) { const a = TAU * hach(k, 1.3), d = 25 + 480 * Math.pow(hach(k, 7.7), 1.4), x = Math.cos(a) * d, z = 40 + Math.sin(a) * d; if (!libre(x, z, -2) || bruit(x * .03, z * .03) < .42) continue; const r = .15 + Math.pow(hach(k, 4.1), 3) * 1.9, gg = kase(x, z, 'r'); gg.mat(mix3([.30, .25, .21], [.46, .37, .28], hach(k, 9.9)), .92, 0, 2).pousse(M.mul(M.tr(x, haut(x, z) + r * .12, z), M.ry(a * 3))); rocher(gg, r, k * 1.37, r < .7 ? 10 : 16, r < .7 ? 6 : 10); gg.tire(); nr++; }
  for (let k = 0; k < 12000 && nt < 1500; k++) { const a = TAU * hach(k, 21.3), d = 20 + 340 * Math.pow(hach(k, 17.7), 1.15), x = Math.cos(a) * d, z = 40 + Math.sin(a) * d; if (!libre(x, z, 1) || bruit(x * .045 + 9, z * .045) < .5) continue; const gg = kase(x, z, 'h'); gg.mat(mix3([.50, .43, .22], [.26, .29, .15], hach(k, 5.5)), .9, 0, 3).pousse(M.tr(x, haut(x, z) - .02, z)); touffe(gg, .6 + hach(k, 8.8) * 1.1, k + .5); gg.tire(); nt++; }
  return { morceaux, sol, lum, feux, flamme, flammePos: [T0[0], T0[1] + 27.7, T0[2]], reperes, lampes };
}
