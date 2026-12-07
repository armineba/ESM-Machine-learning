'use strict';
// Ambiance selon l'heure : 0 fin d'après-midi dorée, 0,5 coucher du soleil, 1 heure bleue (éclairages allumés)
const CLES = [
  { e: 13, couleur: [5.0, 3.0, 1.45], zenith: [.06, .16, .42], milieu: [.34, .42, .56], horizon: [.82, .56, .36], sol: [.18, .13, .09], lueur: [.30, .12, .03], brume: .00024, expo: .56, lampe: .10, lum: .05 },
  { e: 5, couleur: [4.3, 1.9, .62], zenith: [.04, .10, .30], milieu: [.33, .31, .43], horizon: [.88, .42, .20], sol: [.13, .085, .055], lueur: [.9, .33, .07], brume: .00028, expo: .74, lampe: .40, lum: .5 },
  { e: 1.2, couleur: [.55, .20, .07], zenith: [.010, .028, .095], milieu: [.06, .08, .17], horizon: [.34, .19, .15], sol: [.03, .03, .045], lueur: [1.0, .34, .08], brume: .00032, expo: 1.45, lampe: .5, lum: 1 }];
function ambiance(h) {
  const x = sat(h) * 2, i = Math.min(1, Math.floor(x)), t = x - i, a = CLES[i], b = CLES[i + 1], o = {}; for (const k in a) o[k] = typeof a[k] === 'number' ? mixn(a[k], b[k], t) : mix3(a[k], b[k], t);
  const e = o.e * Math.PI / 180; o.soleil = norm([-.87 * Math.cos(e), Math.sin(e), .49 * Math.cos(e)]); o.brumeH = .010; o.halo = .6; o.seuil = 1.5; return o;
}
const STUDIO = { soleil: norm([-.5, .5, .72]), couleur: [3.0, 2.8, 2.55], zenith: [.07, .085, .11], horizon: [.22, .17, .12], sol: [.010, .011, .014], brume: .009, brumeH: 0, expo: .82, halo: .7, studio: true, poussiere: 0, seuil: 1.3 };
const t0 = performance.now(), moteur = creerMoteur(document.getElementById('c'));
moteur.chargerAtlas(atlas());
const site = construireSite(), coupe = construireCoupe();
const OBJ = site.morceaux.filter(m => m.g.n).map(m => ({ maille: moteur.maille(m.g), loin: m.loin }));
const mSol = moteur.maille(site.sol), mFlamme = moteur.maille(site.flamme), mLum = moteur.maille(site.lum), mFeux = {}; for (const n of NOMS) mFeux[n] = moteur.maille(site.feux[n]);
const mBloc = moteur.maille(coupe.bloc), mCoupe = moteur.maille(coupe.g);
window.infos = { ms: moteur.MS, etat: moteur.etat, morceaux: OBJ.length, tris: { site: OBJ.reduce((a, o) => a + o.maille.tris, 0), sol: mSol.tris, coupe: mCoupe.tris }, prep: Math.round(performance.now() - t0) };
const ETATS = { ok: [.15, 1, .3], doute: [1, .62, .05], panne: [1, .08, .04] };
function scene3d(o) {   // o : { pos, cible, fov, focus, ouv, h, t, feux:{W05:'panne'}, centre, rayon, coupe, fige, zoom, fondu, image }
  const t = o.t || 0, cam = { pos: o.pos, cible: o.cible, fov: (o.fov || 40) * Math.PI / 180, focus: o.focus || 30, ouverture: o.ouv || 0 };
  if (o.coupe) return moteur.rendre({ cam, amb: STUDIO, t, scene: 'coupe', objets: [{ maille: mCoupe }], coupe: [{ maille: mBloc }], ombre: { centre: o.centre || o.cible, rayon: o.rayon || 30 }, image: o.image || 0, fondu: o.fondu, fige: o.fige, zoom: o.zoom, sous: o.sous, attendre: true });
  const A = ambiance(o.h || 0), fl = M.mul(M.tr(...site.flammePos), M.sc(1 + .08 * Math.sin(t * 9) + .05 * Math.sin(t * 23), 1 + .12 * Math.sin(t * 13 + 1) + .06 * Math.sin(t * 31), 1 + .08 * Math.sin(t * 11 + 2)));
  const lampes = site.lampes.map(L => ({ p: L.p, k: L.k, c: mul(L.c, L.f * (L.flamme ? .5 + .5 * A.lampe : A.lampe) * (L.flamme ? 1 + .1 * Math.sin(t * 17) : 1)) }));
  const feux = NOMS.map(n => { const e = (o.feux || {})[n] || 'ok', c = ETATS[e], cl = e === 'ok' ? 1 : .55 + .45 * Math.sin(t * 6); return { maille: mFeux[n], teinte: [c[0], c[1], c[2], (.5 + A.lum) * cl], sansOmbre: true }; });
  return moteur.rendre({ cam, amb: A, t, scene: 'site', objets: [...OBJ, ...feux, { maille: mLum, teinte: [1, 1, 1, A.lum], sansOmbre: true }, { maille: mFlamme, m: fl, teinte: [1, 1, 1, 1.3], sansOmbre: true }], sol: [{ maille: mSol }], lampes, ombre: { centre: o.centre || o.cible, rayon: o.rayon || 40 }, image: o.image || 0, fondu: o.fondu, fige: o.fige, zoom: o.zoom, sous: o.sous, attendre: true });
}
