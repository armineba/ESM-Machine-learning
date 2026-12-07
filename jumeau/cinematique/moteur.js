// moteur.js : petit moteur de rendu WebGL2 écrit à la main, sans bibliothèque.
// Géométrie (tours, tubes, boîtes arrondies), éclairage physique simplifié, ombres portées, ciel, brume,
// occlusion ambiante, profondeur de champ, halo, étalonnage. Tout est déterministe : une image par appel.
'use strict';
const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]], add = (a, b) => [a[0] + b[0], a[1] + b[1], a[2] + b[2]], mul = (a, s) => [a[0] * s, a[1] * s, a[2] * s];
const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2], cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
const len = a => Math.hypot(a[0], a[1], a[2]), norm = a => { const l = len(a) || 1; return [a[0] / l, a[1] / l, a[2] / l]; };
const mix3 = (a, b, t) => [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t];
const sat = x => Math.max(0, Math.min(1, x)), lisse = (a, b, x) => { const t = sat((x - a) / (b - a)); return t * t * (3 - 2 * t); }, mixn = (a, b, t) => a + (b - a) * t;
const M = {
  id: () => new Float32Array([1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]),
  mul(a, b) { const o = new Float32Array(16); for (let c = 0; c < 4; c++) for (let r = 0; r < 4; r++) o[c * 4 + r] = a[r] * b[c * 4] + a[4 + r] * b[c * 4 + 1] + a[8 + r] * b[c * 4 + 2] + a[12 + r] * b[c * 4 + 3]; return o; },
  tr: (x, y, z) => { const m = M.id(); m[12] = x; m[13] = y; m[14] = z; return m; },
  sc: (x, y, z) => { const m = M.id(); m[0] = x; m[5] = y === undefined ? x : y; m[10] = z === undefined ? x : z; return m; },
  ry: a => { const m = M.id(), c = Math.cos(a), s = Math.sin(a); m[0] = c; m[2] = -s; m[8] = s; m[10] = c; return m; },
  rx: a => { const m = M.id(), c = Math.cos(a), s = Math.sin(a); m[5] = c; m[6] = s; m[9] = -s; m[10] = c; return m; },
  rz: a => { const m = M.id(), c = Math.cos(a), s = Math.sin(a); m[0] = c; m[1] = s; m[4] = -s; m[5] = c; return m; },
  persp(fov, asp, n, f) { const t = 1 / Math.tan(fov / 2), m = new Float32Array(16); m[0] = t / asp; m[5] = t; m[10] = (f + n) / (n - f); m[11] = -1; m[14] = 2 * f * n / (n - f); return m; },
  ortho(l, r, b, t, n, f) { const m = M.id(); m[0] = 2 / (r - l); m[5] = 2 / (t - b); m[10] = -2 / (f - n); m[12] = -(r + l) / (r - l); m[13] = -(t + b) / (t - b); m[14] = -(f + n) / (f - n); return m; },
  look(e, c, u) { const z = norm(sub(e, c)), x = norm(cross(u, z)), y = cross(z, x); return new Float32Array([x[0], y[0], z[0], 0, x[1], y[1], z[1], 0, x[2], y[2], z[2], 0, -dot(x, e), -dot(y, e), -dot(z, e), 1]); },
  inv(m) {
    const a = m, o = new Float32Array(16), b00 = a[0] * a[5] - a[1] * a[4], b01 = a[0] * a[6] - a[2] * a[4], b02 = a[0] * a[7] - a[3] * a[4], b03 = a[1] * a[6] - a[2] * a[5], b04 = a[1] * a[7] - a[3] * a[5], b05 = a[2] * a[7] - a[3] * a[6],
      b06 = a[8] * a[13] - a[9] * a[12], b07 = a[8] * a[14] - a[10] * a[12], b08 = a[8] * a[15] - a[11] * a[12], b09 = a[9] * a[14] - a[10] * a[13], b10 = a[9] * a[15] - a[11] * a[13], b11 = a[10] * a[15] - a[11] * a[14];
    const d = 1 / (b00 * b11 - b01 * b10 + b02 * b09 + b03 * b08 - b04 * b07 + b05 * b06);
    o[0] = (a[5] * b11 - a[6] * b10 + a[7] * b09) * d; o[1] = (a[2] * b10 - a[1] * b11 - a[3] * b09) * d; o[2] = (a[13] * b05 - a[14] * b04 + a[15] * b03) * d; o[3] = (a[10] * b04 - a[9] * b05 - a[11] * b03) * d;
    o[4] = (a[6] * b08 - a[4] * b11 - a[7] * b07) * d; o[5] = (a[0] * b11 - a[2] * b08 + a[3] * b07) * d; o[6] = (a[14] * b02 - a[12] * b05 - a[15] * b01) * d; o[7] = (a[8] * b05 - a[10] * b02 + a[11] * b01) * d;
    o[8] = (a[4] * b10 - a[5] * b08 + a[7] * b06) * d; o[9] = (a[1] * b08 - a[0] * b10 - a[3] * b06) * d; o[10] = (a[12] * b04 - a[13] * b02 + a[15] * b00) * d; o[11] = (a[9] * b02 - a[8] * b04 - a[11] * b00) * d;
    o[12] = (a[5] * b07 - a[4] * b09 - a[6] * b06) * d; o[13] = (a[0] * b09 - a[1] * b07 + a[2] * b06) * d; o[14] = (a[13] * b01 - a[12] * b03 - a[14] * b00) * d; o[15] = (a[8] * b03 - a[9] * b01 + a[10] * b00) * d; return o;
  },
  pt: (m, p) => [m[0] * p[0] + m[4] * p[1] + m[8] * p[2] + m[12], m[1] * p[0] + m[5] * p[1] + m[9] * p[2] + m[13], m[2] * p[0] + m[6] * p[1] + m[10] * p[2] + m[14]],
  clip: (m, p) => [m[0] * p[0] + m[4] * p[1] + m[8] * p[2] + m[12], m[1] * p[0] + m[5] * p[1] + m[9] * p[2] + m[13], m[2] * p[0] + m[6] * p[1] + m[10] * p[2] + m[14], m[3] * p[0] + m[7] * p[1] + m[11] * p[2] + m[15]],
};

// ---------------------------------------------------------------- géométrie
// Sommet : position 3, normale 3, couleur 3, matière 3 (rugosité, métal, genre), uv 2.
// Genres : 0 peinture, 1 métal nu, 2 béton, 3 caoutchouc ou plastique, 4 lumineux, 5 gravier, 6 plaque à texture, 7 fluide animé, 8 roche en coupe.
class Geo {
  constructor() { this.cap = 1 << 15; this.v = new Float32Array(this.cap * 14); this.n = 0; this.ic = 1 << 17; this.i = new Uint32Array(this.ic); this.ni = 0; this.m = M.id(); this.pile = []; this.c = [.8, .8, .8]; this.mt = [.5, 0, 0]; }
  mat(c, r = .5, met = 0, g = 0) { this.c = c; this.mt = [r, met, g]; return this; }
  pousse(m) { this.pile.push(this.m); this.m = M.mul(this.m, m); return this; }
  tire() { this.m = this.pile.pop(); return this; }
  pt(p, q, u = 0, w = 0) {
    if (this.n >= this.cap) { this.cap *= 2; const v = new Float32Array(this.cap * 14); v.set(this.v); this.v = v; }
    const m = this.m, o = this.n * 14, v = this.v;
    v[o] = m[0] * p[0] + m[4] * p[1] + m[8] * p[2] + m[12]; v[o + 1] = m[1] * p[0] + m[5] * p[1] + m[9] * p[2] + m[13]; v[o + 2] = m[2] * p[0] + m[6] * p[1] + m[10] * p[2] + m[14];
    const x = m[0] * q[0] + m[4] * q[1] + m[8] * q[2], y = m[1] * q[0] + m[5] * q[1] + m[9] * q[2], z = m[2] * q[0] + m[6] * q[1] + m[10] * q[2], l = Math.hypot(x, y, z) || 1;
    v[o + 3] = x / l; v[o + 4] = y / l; v[o + 5] = z / l; v[o + 6] = this.c[0]; v[o + 7] = this.c[1]; v[o + 8] = this.c[2]; v[o + 9] = this.mt[0]; v[o + 10] = this.mt[1]; v[o + 11] = this.mt[2]; v[o + 12] = u; v[o + 13] = w;
    return this.n++;
  }
  tri(a, b, c) { if (this.ni + 3 > this.ic) { this.ic *= 2; const i = new Uint32Array(this.ic); i.set(this.i); this.i = i; } this.i[this.ni++] = a; this.i[this.ni++] = b; this.i[this.ni++] = c; }
  quad(a, b, c, d) { this.tri(a, b, c); this.tri(a, c, d); }
  // Solide de révolution autour de y. pr : suite de [rayon, hauteur], du bas-centre vers l'extérieur puis vers le haut. Les angles vifs restent vifs.
  tour(pr, seg = 40, a0 = 0, a1 = Math.PI * 2) {
    const R = [], ns = i => { const dr = pr[i + 1][0] - pr[i][0], dy = pr[i + 1][1] - pr[i][1], l = Math.hypot(dr, dy) || 1; return [dy / l, -dr / l]; };
    for (let i = 0; i < pr.length; i++) {
      const a = i > 0 ? ns(i - 1) : null, b = i < pr.length - 1 ? ns(i) : null;
      if (a && b && a[0] * b[0] + a[1] * b[1] > .8) { const l = Math.hypot(a[0] + b[0], a[1] + b[1]); R.push([pr[i], [(a[0] + b[0]) / l, (a[1] + b[1]) / l], 1]); }
      else { if (a) R.push([pr[i], a, 1]); if (b) R.push([pr[i], b, a ? 0 : 1]); }
    }
    let prev = -1;
    for (const [p, q, lie] of R) {
      const base = this.n;
      for (let s = 0; s <= seg; s++) { const t = a0 + (a1 - a0) * s / seg, c = Math.cos(t), si = Math.sin(t); this.pt([p[0] * c, p[1], p[0] * si], [q[0] * c, q[1], q[0] * si]); }
      if (prev >= 0 && lie) for (let s = 0; s < seg; s++) this.quad(prev + s, prev + s + 1, base + s + 1, base + s);
      prev = base;
    }
    return this;
  }
  cyl(r, h, seg = 32, b = 0) { return this.tour(b ? [[0, 0], [r - b, 0], [r, b], [r, h - b], [r - b, h], [0, h]] : [[0, 0], [r, 0], [r, h], [0, h]], seg); }
  sphere(r, seg = 24) { const p = []; for (let i = 0; i <= seg / 2; i++) { const a = -Math.PI / 2 + Math.PI * i / (seg / 2); p.push([Math.max(0, r * Math.cos(a)), r * Math.sin(a)]); } return this.tour(p, seg); }
  // Tube le long d'un chemin. r : rayon ou fonction de l'indice.
  tube(ch, r, seg = 16, bouts = false) {
    const n = ch.length; let t0 = norm(sub(ch[1], ch[0])), nr = norm(cross(cross(t0, Math.abs(t0[1]) < .9 ? [0, 1, 0] : [1, 0, 0]), t0)), prev = -1;
    for (let i = 0; i < n; i++) {
      const t = norm(sub(ch[Math.min(i + 1, n - 1)], ch[Math.max(i - 1, 0)])); nr = norm(sub(nr, mul(t, dot(nr, t)))); const b = cross(t, nr), base = this.n, rr = typeof r === 'function' ? r(i) : r;
      for (let s = 0; s <= seg; s++) { const a = 2 * Math.PI * s / seg, c = Math.cos(a), si = Math.sin(a), d = [nr[0] * c + b[0] * si, nr[1] * c + b[1] * si, nr[2] * c + b[2] * si]; this.pt(add(ch[i], mul(d, rr)), d); }
      if (prev >= 0) for (let s = 0; s < seg; s++) this.quad(prev + s, base + s, base + s + 1, prev + s + 1);
      prev = base;
      if (bouts && (i === 0 || i === n - 1)) { const sg = i === 0 ? -1 : 1, q = mul(t, sg), c0 = this.pt(ch[i], q), b0 = this.n; for (let s = 0; s <= seg; s++) { const a = 2 * Math.PI * s / seg, d = [nr[0] * Math.cos(a) + b[0] * Math.sin(a), nr[1] * Math.cos(a) + b[1] * Math.sin(a), nr[2] * Math.cos(a) + b[2] * Math.sin(a)]; this.pt(add(ch[i], mul(d, rr)), q); } for (let s = 0; s < seg; s++) this.tri(c0, b0 + s, b0 + s + 1); }
    }
    return this;
  }
  tore(R, r, sR = 48, sr = 14) { const ch = []; for (let i = 0; i <= sR; i++) { const a = 2 * Math.PI * i / sR; ch.push([R * Math.cos(a), 0, R * Math.sin(a)]); } return this.tube(ch, r, sr); }
  // Boîte aux arêtes arrondies, centrée.
  boite(sx, sy, sz, r = .02, k = 3) {
    const h = [sx / 2, sy / 2, sz / 2]; r = Math.min(r, h[0], h[1], h[2]) * .999;
    const L = a => { const e = r / h[a], o = []; for (let j = 0; j <= k; j++) o.push(-1 + e * j / k); for (let j = k; j >= 0; j--) o.push(1 - e * j / k); return o; }, ax = [L(0), L(1), L(2)];
    for (let f = 0; f < 6; f++) {
      const a = f >> 1, sg = f & 1 ? 1 : -1, u = (a + 1) % 3, w = (a + 2) % 3, U = ax[u], W = ax[w], base = this.n, nw = W.length;
      for (const cu of U) for (const cw of W) { const p = [0, 0, 0]; p[a] = sg * h[a]; p[u] = cu * h[u]; p[w] = cw * h[w]; const q = p.map((x, j) => Math.max(-(h[j] - r), Math.min(h[j] - r, x))); let d = sub(p, q); const l = len(d); if (l > 1e-9) d = mul(d, 1 / l); else { d = [0, 0, 0]; d[a] = sg; } this.pt(add(q, mul(d, r)), d); }
      for (let i = 0; i < U.length - 1; i++) for (let j = 0; j < nw - 1; j++) { const A = base + i * nw + j; this.quad(A, A + nw, A + nw + 1, A + 1); }
    }
    return this;
  }
  // Prisme à n pans, facettes franches (écrous, têtes de boulons).
  prisme(r, h, n = 6) {
    for (let s = 0; s < n; s++) { const a = 2 * Math.PI * s / n, b = 2 * Math.PI * (s + 1) / n, m = (a + b) / 2, q = [Math.cos(m), 0, Math.sin(m)], A = this.pt([r * Math.cos(a), 0, r * Math.sin(a)], q), B = this.pt([r * Math.cos(b), 0, r * Math.sin(b)], q), C = this.pt([r * Math.cos(b), h, r * Math.sin(b)], q), D = this.pt([r * Math.cos(a), h, r * Math.sin(a)], q); this.quad(A, B, C, D); }
    for (const [y, q] of [[0, [0, -1, 0]], [h, [0, 1, 0]]]) { const c = this.pt([0, y, 0], q), b0 = this.n; for (let s = 0; s <= n; s++) { const a = 2 * Math.PI * s / n; this.pt([r * Math.cos(a), y, r * Math.sin(a)], q); } for (let s = 0; s < n; s++) this.tri(c, b0 + s, b0 + s + 1); }
    return this;
  }
  // Rectangle à texture (plaque) dans le plan xy, normale +z. uv : [u0, v0, u1, v1] dans l'atlas.
  plaque(w, h, uv) { const q = [0, 0, 1], a = this.pt([-w / 2, -h / 2, 0], q, uv[0], uv[1]), b = this.pt([w / 2, -h / 2, 0], q, uv[2], uv[1]), c = this.pt([w / 2, h / 2, 0], q, uv[2], uv[3]), d = this.pt([-w / 2, h / 2, 0], q, uv[0], uv[3]); this.quad(a, b, c, d); return this; }
}
// Arrondit les angles d'une ligne brisée (coudes de tuyau). Rend un chemin dense.
function coudes(P, R = .3, k = 8) {
  const o = [P[0]];
  for (let i = 1; i < P.length - 1; i++) {
    const a = norm(sub(P[i], P[i - 1])), b = norm(sub(P[i + 1], P[i])), c = dot(a, b);
    if (c > .9999) { o.push(P[i]); continue; }
    const d = Math.min(R * Math.tan(Math.acos(Math.max(-1, c)) / 2), len(sub(P[i], P[i - 1])) * .49, len(sub(P[i + 1], P[i])) * .49), A = sub(P[i], mul(a, d)), B = add(P[i], mul(b, d));
    for (let j = 0; j <= k; j++) { const t = j / k; o.push(add(add(mul(A, (1 - t) * (1 - t)), mul(P[i], 2 * t * (1 - t))), mul(B, t * t))); }
  }
  o.push(P[P.length - 1]);
  const dense = [o[0]];                                      // ré-échantillonnage des longs tronçons droits
  for (let i = 1; i < o.length; i++) { const l = len(sub(o[i], o[i - 1])), n = Math.max(1, Math.ceil(l / 4)); for (let j = 1; j <= n; j++) dense.push(mix3(o[i - 1], o[i], j / n)); }
  return dense;
}

// ---------------------------------------------------------------- nuanceurs
const COMMUN = `#version 300 es
precision highp float;precision highp sampler2DShadow;
uniform vec3 uCam,uSun,uSunCol,uZen,uHor,uGnd,uGlow,uMid;uniform float uTime,uFogD,uFogH,uStudio;uniform vec4 uLP[10];uniform vec3 uLC[10];uniform mat4 uSVP;uniform sampler2DShadow uShadow;
float h3(vec3 p){p=fract(p*.3183099+.1);p*=17.;return fract(p.x*p.y*p.z*(p.x+p.y+p.z));}
float vn(vec3 x){vec3 i=floor(x),f=fract(x);f=f*f*(3.-2.*f);return mix(mix(mix(h3(i),h3(i+vec3(1,0,0)),f.x),mix(h3(i+vec3(0,1,0)),h3(i+vec3(1,1,0)),f.x),f.y),mix(mix(h3(i+vec3(0,0,1)),h3(i+vec3(1,0,1)),f.x),mix(h3(i+vec3(0,1,1)),h3(i+vec3(1,1,1)),f.x),f.y),f.z);}
float h2(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
float n2(vec2 x){vec2 i=floor(x),f=fract(x);f=f*f*(3.-2.*f);return mix(mix(h2(i),h2(i+vec2(1,0)),f.x),mix(h2(i+vec2(0,1)),h2(i+vec2(1,1)),f.x),f.y);}
vec3 sky(vec3 d){
  if(uStudio>.5){float g=smoothstep(-1.,1.,d.y);return mix(uGnd,uZen,g)+uHor*pow(max(dot(d,uSun),0.),6.)*.6;}
  float h=max(d.y,0.);vec3 c=mix(mix(uHor,uMid,smoothstep(0.,.16,h)),uZen,smoothstep(.08,.85,h));float s=max(dot(d,uSun),0.);
  c+=uSunCol*(pow(s,6.)*.035+pow(s,48.)*.09+pow(s,400.)*.5);
  float az=max(dot(normalize(d.xz+1e-5),normalize(uSun.xz)),0.);c+=uGlow*(pow(az,2.5)*.85+.15)*exp(-h*7.);
  if(d.y<0.)c=mix(c,uGnd,clamp(-d.y*5.,0.,1.));return c;}
vec3 sain(vec3 c){return (c.r==c.r&&c.g==c.g&&c.b==c.b&&c.r+c.g+c.b<1e6)?max(c,vec3(0.)):vec3(0.);}
vec3 amb(vec3 n){return mix(uGnd*.55,mix(uMid,uZen,.4)*.9+uHor*.1,n.y*.5+.5);}
float ombre(vec3 p,float nl){vec4 s=uSVP*vec4(p,1.);vec3 c=s.xyz*.5+.5;if(c.x<0.||c.x>1.||c.y<0.||c.y>1.||c.z>1.)return 1.;
  float b=mix(.0030,.0008,nl),e=.85/2048.;return (texture(uShadow,vec3(c.xy+vec2(e,e*.4),c.z-b))+texture(uShadow,vec3(c.xy+vec2(-e*.4,e),c.z-b))+texture(uShadow,vec3(c.xy+vec2(-e,-e*.4),c.z-b))+texture(uShadow,vec3(c.xy+vec2(e*.4,-e),c.z-b)))*.25;}
vec3 lampes(vec3 p,vec3 N){vec3 s=vec3(0.);for(int i=0;i<10;i++){vec3 d=uLP[i].xyz-p;float d2=dot(d,d);s+=uLC[i]*max(dot(N,d)*inversesqrt(d2+1e-4)*.85+.15,0.)/(1.+d2*uLP[i].w);}return s;}
vec3 eclaire(vec3 N,vec3 V,vec3 alb,float rough,float metal,float sh,float occ){
  vec3 L=uSun,H=normalize(V+L+vec3(0.,1e-5,0.));float nl=max(dot(N,L),0.),nv=max(dot(N,V),1e-3),nh=max(dot(N,H),0.),vh=max(dot(V,H),0.);
  float a=max(rough*rough,.004),a2=a*a,dd=nh*nh*(a2-1.)+1.,D=a2/max(dd*dd,1e-7),k=(rough+1.)*(rough+1.)/8.,G=(nl/(nl*(1.-k)+k))*(nv/(nv*(1.-k)+k));
  vec3 F0=mix(vec3(.04),alb,metal),F=F0+(1.-F0)*pow(clamp(1.-vh,0.,1.),5.);
  vec3 c=(alb*(1.-metal)*(1.-F)+min(D*G/(4.*nl*nv+1e-3),40.)*F)*uSunCol*nl*sh;
  vec3 Fr=F0+(max(vec3(1.-rough),F0)-F0)*pow(clamp(1.-nv,0.,1.),5.),R=reflect(-V,N);
  c+=alb*(1.-metal)*amb(N)*occ+mix(sky(R),amb(R),clamp(rough*1.15,0.,1.))*Fr*occ*mix(.45,1.,sh);return c;}
vec3 eclaireMat(vec3 N,vec3 alb,float sh){return alb*(uSunCol*max(dot(N,uSun),0.)*sh+amb(N));}
vec3 brume(vec3 c,vec3 p){vec3 v=p-uCam;float d=length(v);float f=1.-exp(-d*uFogD*exp(-max(.5*(p.y+uCam.y),0.)*uFogH));
  vec3 fc=sky(normalize(vec3(v.x,abs(v.y)*.15+.03*d,v.z)));return mix(c,fc,clamp(f,0.,1.));}
`;
const VS = `#version 300 es
layout(location=0)in vec3 aP;layout(location=1)in vec3 aN;layout(location=2)in vec3 aC;layout(location=3)in vec3 aM;layout(location=4)in vec2 aU;
uniform mat4 uVP,uM;out vec3 vP,vN,vC,vM,vL;out vec2 vU;
void main(){vec4 w=uM*vec4(aP,1.);vP=w.xyz;vL=aP;vN=mat3(uM)*aN;vC=aC;vM=aM;vU=aU;gl_Position=uVP*w;}`;
const FS_VIDE = `#version 300 es
precision highp float;out vec4 o;void main(){o=vec4(1.);}`;
const FS_OBJET = COMMUN + `
in vec3 vP,vN,vC,vM,vL;in vec2 vU;uniform sampler2D uAtlas;uniform vec4 uTint;uniform float uDust;out vec4 o;
void main(){
  vec3 N=normalize(vN+vec3(0.,1e-6,0.)),V=normalize(uCam-vP);if(dot(N,V)<0.)N=-N;float g=vM.z;vec3 p=vL;
  if(g>3.5&&g<4.5){o=vec4(vC*uTint.rgb*uTint.a*vM.x*24.,1.);return;}
  float fw=length(fwidth(vP)),a1=vn(p*2.1),a2=mix(.5,vn(p*13.),clamp(2.-fw*32.,0.,1.)),a3=mix(.5,vn(p*47.),clamp(2.-fw*118.,0.,1.));vec3 alb=vC;float rough=vM.x,metal=vM.y;
  if(g>5.5&&g<6.5){vec4 t=texture(uAtlas,vU);alb=t.rgb;rough=.45;}
  if(g>6.5&&g<7.5){float f=fract(p.y*.35-uTime*.9+vn(p*13.)*.25);float b=smoothstep(0.,.12,f)*smoothstep(.55,.2,f);alb=vC*(.55+.9*b);o=vec4(sain(brume(alb*(1.2+3.*b)*uTint.rgb,vP)),1.);return;}
  alb*=.80+.34*a1;
  float chip=smoothstep(.80,.86,a2*.6+a3*.4+(1.-a1)*.10)*(1.-step(.5,g));alb=mix(alb,vec3(.20,.10,.06),chip*.85);rough=mix(rough,.9,chip);
  if(g>.5&&g<1.5){rough=clamp(rough+(a2-.5)*.25,.12,1.);alb*=.9+.2*a3;}
  if(g>1.5&&g<2.5){alb*=.86+.28*a3;float st=smoothstep(.55,.8,vn(vec3(p.x*3.,p.y*.4,p.z*3.)));alb=mix(alb,alb*vec3(.72,.66,.6),st*.5);}
  if(g>4.5&&g<5.5){alb*=.60+.5*a3+.35*a2;}
  float bump=g>1.5&&g<2.5?.22:(g>4.5&&g<5.5?.55:.07);N=normalize(N+(vec3(a3,fract(a3*7.13+a2*3.7),fract(a2*5.71+a3*9.3))-.5)*bump);
  float dust=smoothstep(.15,.95,N.y)*(.2+.6*a2)*uDust*(g>4.5&&g<5.5?0.:1.);alb=mix(alb,vec3(.56,.44,.31),dust*.55);rough=mix(rough,.92,dust*.8);
  float nl=max(dot(N,uSun),0.),sh=ombre(vP,nl);
  vec3 c=eclaire(N,V,alb*uTint.rgb,rough,metal,sh,1.)+alb*(1.-metal*.7)*lampes(vP,N);o=vec4(sain(brume(c,vP)),1.);}`;
const FS_SOL = COMMUN + `
in vec3 vP,vN,vC,vM,vL;out vec4 o;
float relief(vec2 q){return n2(q*1.9)*.62+n2(q*11.)*.38;}
void main(){
  vec3 V=normalize(uCam-vP);float d=length(uCam-vP);vec2 q=vP.xz;
  float fw=length(fwidth(q)),m1=n2(q*.013),m2=n2(q*.11+17.),m3=mix(.5,n2(q*.9),clamp(2.-fw*2.2,0.,1.)),m4=mix(.5,n2(q*6.5),clamp(2.-fw*16.,0.,1.));
  vec3 sable=mix(vec3(.40,.265,.16),vec3(.60,.43,.27),m1),terre=vec3(.27,.19,.13),alb=mix(sable,terre,smoothstep(.40,.85,m2*.6+n2(q*.031+5.)*.4)*.34);
  alb*=.74+.34*m3+.2*m4;float cail=smoothstep(.80,.88,n2(q*3.3)*.6+m4*.4)*clamp(2.-fw*8.,0.,1.);alb=mix(alb,vec3(.30,.27,.24),cail*.7);
  float pente=1.-clamp(normalize(vN).y,0.,1.);alb=mix(alb,vec3(.42,.33,.27),smoothstep(.12,.45,pente));
  float f=clamp(1.6-fw*14.,0.,1.),e=.06;float r0=relief(q),rx=relief(q+vec2(e,0.)),rz=relief(q+vec2(0.,e));
  vec3 N=normalize(normalize(vN)+vec3(r0-rx,0.,r0-rz)*(1.4*f+.25)/e*.06);
  float rid=sin((q.x*.8+q.y*.35+n2(q*.35)*6.)*2.4);N=normalize(N+vec3(.8,0.,.35)*rid*.045*clamp(2.-fw*5.,0.,1.)*(1.-smoothstep(.3,.7,m2)));
  float nl=max(dot(N,uSun),0.),sh=ombre(vP,nl);
  vec3 c=eclaireMat(N,alb,sh)+alb*lampes(vP,N);o=vec4(sain(brume(c,vP)),1.);}`;
const FS_COUPE = COMMUN + `
in vec3 vP,vN,vC,vM,vL;out vec4 o;uniform vec4 uTint;
void main(){
  vec3 N=normalize(vN),V=normalize(uCam-vP);if(dot(N,V)<0.)N=-N;vec3 p=vP;float fw=length(fwidth(vP));
  float w=vn(vec3(p.x*.045,p.y*.02,p.z*.045))*6.+vn(p*.3)*1.3-3.6,y=p.y+w,band=y*.27,fb=fract(band),ib=floor(band),hh=h2(vec2(ib,3.7)),h1=h2(vec2(ib,9.1));
  vec3 a=mix(vec3(.25,.17,.11),vec3(.15,.125,.11),hh);a=mix(a,vec3(.30,.25,.19),step(.72,h1));a=mix(a,vec3(.075,.07,.075),step(.88,hh));
  float gr=mix(.5,vn(p*23.),clamp(2.-fw*58.,0.,1.));a*=.74+.34*vn(p*vec3(1.2,6.,1.2))+.26*gr;a*=mix(.55,1.,smoothstep(0.,.07,fb)*smoothstep(1.,.93,fb));
  a*=mix(1.,.6,clamp(-p.y/130.,0.,1.));
  float res=smoothstep(-109.5,-112.,y)*smoothstep(-131.,-128.,y);vec3 ar=vec3(.10,.065,.03)*(.7+.6*vn(p*9.))+vec3(.20,.11,.015)*smoothstep(.6,.9,vn(p*27.));a=mix(a,ar,res);
  float sol=smoothstep(-2.4,-.3,p.y);a=mix(a,vec3(.40,.30,.19)*(.8+.3*gr),sol);
  N=normalize(N+(vec3(vn(p*15.),vn(p*15.+5.1),gr)-.5)*.55*clamp(2.-fw*30.,0.,1.));
  float nl=max(dot(N,uSun),0.),sh=ombre(vP,nl);vec3 c=eclaire(N,V,a,.88,0.,sh,1.);
  c+=vec3(1.,.50,.10)*res*smoothstep(13.,1.,abs(p.x))*(.25+.75*smoothstep(.45,.95,vn(vec3(abs(p.x)*1.1+uTime*1.5,p.y*1.8,p.z))))*.75*uTint.a;
  o=vec4(sain(brume(c,vP)),1.);}`;
const VS_ECRAN = `#version 300 es
layout(location=0)in vec2 aP;out vec2 vU;void main(){vU=aP*.5+.5;gl_Position=vec4(aP,0.,1.);}`;
const VS_FOND = `#version 300 es
layout(location=0)in vec2 aP;out vec2 vU;void main(){vU=aP*.5+.5;gl_Position=vec4(aP,1.,1.);}`;
const FS_CIEL = COMMUN + `
in vec2 vU;uniform mat4 uIVP;out vec4 o;
float fbm(vec2 q){float a=0.,s=.5;for(int i=0;i<4;i++){a+=s*n2(q);q=q*2.03+vec2(11.3,7.1);s*=.5;}return a;}
void main(){vec4 f=uIVP*vec4(vU*2.-1.,1.,1.);vec3 d=normalize(f.xyz/f.w-uCam);vec3 c=sky(d);
  if(uStudio<.5){float s=max(dot(d,uSun),0.);c+=uSunCol*(smoothstep(.99955,.99985,s)*6.+pow(s,1800.)*1.5);
    if(d.y>.006){vec2 q=d.xz/(d.y+.11);float n=fbm(q*vec2(.55,1.25)+vec2(uTime*.006,2.3)),k=smoothstep(.50,.78,n)*smoothstep(.006,.12,d.y);
      float n3=fbm(q*vec2(.55,1.25)+vec2(uTime*.006,2.3)+uSun.xz*.22);float lit=clamp((n-n3)*3.+.55,0.,1.);
      vec3 cc=mix(uZen*.55+uHor*.25,uSunCol*.20+uHor*.75,lit)+uSunCol*pow(s,5.)*.22;c=mix(c,cc,k*.9);}}
  o=vec4(sain(c),1.);}`;
const FS_COPIE = `#version 300 es
precision highp float;in vec2 vU;uniform sampler2D uT;uniform float uSeuil,uGain;out vec4 o;
void main(){vec3 c=texture(uT,vU).rgb;if(!(c.r==c.r&&c.g==c.g&&c.b==c.b&&c.r+c.g+c.b<1e6))c=vec3(0.);if(uSeuil>0.){float l=max(c.r,max(c.g,c.b));c*=smoothstep(uSeuil,uSeuil*2.2,l);c=min(c,vec3(30.));}o=vec4(c*uGain,1.);}`;
const FS_MOY = `#version 300 es
precision highp float;in vec2 vU;uniform sampler2D uA,uB;out vec4 o;void main(){o=vec4((texture(uA,vU).rgb+texture(uB,vU).rgb)*.5,1.);}`;
const FS_FLOU = `#version 300 es
precision highp float;in vec2 vU;uniform sampler2D uT;uniform vec2 uD;out vec4 o;
void main(){vec3 c=texture(uT,vU).rgb*.227;c+=(texture(uT,vU+uD*1.385).rgb+texture(uT,vU-uD*1.385).rgb)*.316;c+=(texture(uT,vU+uD*3.231).rgb+texture(uT,vU-uD*3.231).rgb)*.0703;o=vec4(c,1.);}`;
const FS_AO = `#version 300 es
precision highp float;in vec2 vU;uniform sampler2D uZ;uniform mat4 uIP,uPm;uniform vec2 uRes;out vec4 o;
float h2(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
vec3 vp(vec2 u){float z=texture(uZ,u).r;vec4 p=uIP*vec4(u*2.-1.,z*2.-1.,1.);return p.xyz/p.w;}
void main(){float z=texture(uZ,vU).r;if(z>=.99999){o=vec4(1.);return;}vec3 p=vp(vU);vec3 n=normalize(cross(dFdx(p),dFdy(p)));
  float rad=clamp(-p.z*.05,.12,2.5),rpx=rad*uPm[1][1]/(-p.z)*.5,occ=0.,rnd=h2(gl_FragCoord.xy)*6.2832;
  for(int i=0;i<8;i++){float a=rnd+float(i)*2.39996,r=sqrt((float(i)+.5)/8.);vec2 du=vec2(cos(a),sin(a))*r*rpx*vec2(uRes.y/uRes.x,1.);
    vec3 v=vp(vU+du)-p;float d2=dot(v,v);occ+=max(dot(v,n)-.04*rad,0.)/(d2+.0006*rad*rad+1e-6)*rad*smoothstep(rad*rad*4.,rad*rad*.5,d2);}
  o=vec4(vec3(clamp(1.-occ*.105,0.,1.)),1.);}`;
const FS_FINAL = `#version 300 es
precision highp float;in vec2 vU;uniform sampler2D uS,uD1,uD2,uB1,uB2,uB3,uAO,uZ;uniform float uExp,uFocus,uAper,uNear,uFar,uSeed,uFade,uBloom;uniform vec2 uRes;uniform vec3 uZoom;out vec4 o;
float h2(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
float lin(float z){return 2.*uNear*uFar/(uFar+uNear-(2.*z-1.)*(uFar-uNear));}
float lu(vec3 c){c=c/(1.+c);return dot(c,vec3(.299,.587,.114));}
void main(){vec2 w=(vU-uZoom.xy)/uZoom.z+uZoom.xy;float z=lin(texture(uZ,w).r),coc=clamp(abs(1./uFocus-1./z)*uAper,0.,1.);
  vec2 px=1./uRes;vec3 cM=texture(uS,w).rgb,cNW=texture(uS,w+vec2(-px.x,px.y)).rgb,cNE=texture(uS,w+px).rgb,cSW=texture(uS,w-px).rgb,cSE=texture(uS,w+vec2(px.x,-px.y)).rgb;
  float lM=lu(cM),lNW=lu(cNW),lNE=lu(cNE),lSW=lu(cSW),lSE=lu(cSE),lmin=min(lM,min(min(lNW,lNE),min(lSW,lSE))),lmax=max(lM,max(max(lNW,lNE),max(lSW,lSE)));
  vec2 dir=vec2(-((lNW+lNE)-(lSW+lSE)),(lNW+lSW)-(lNE+lSE));float red=max((lNW+lNE+lSW+lSE)*.03125,.0078),rc=1./(min(abs(dir.x),abs(dir.y))+red);dir=clamp(dir*rc,-6.,6.)*px;
  vec3 rA=.5*(texture(uS,w+dir*(1./3.-.5)).rgb+texture(uS,w+dir*(2./3.-.5)).rgb),rB=rA*.5+.25*(texture(uS,w-dir*.5).rgb+texture(uS,w+dir*.5).rgb);float lB=lu(rB);vec3 c=(lB<lmin||lB>lmax)?rA:rB;
  c=mix(c,texture(uD1,w).rgb,smoothstep(.02,.5,coc));c=mix(c,texture(uD2,w).rgb,smoothstep(.5,1.,coc));
  c*=mix(1.,texture(uAO,w).r,.85);
  c+=(texture(uB1,w).rgb*.45+texture(uB2,w).rgb*.35+texture(uB3,w).rgb*.30)*uBloom;
  c*=uExp;c=clamp((c*(2.51*c+.03))/(c*(2.43*c+.59)+.14),0.,1.);
  float l=dot(c,vec3(.2126,.7152,.0722));c=mix(vec3(l),c,1.10);c=pow(c,vec3(1./2.2));
  c+=mix(vec3(-.014,.002,.020),vec3(.018,.006,-.016),smoothstep(.1,.85,l));c=mix(c,c*c*(3.-2.*c),.22);
  vec2 q=(vU-.5)*vec2(1.,.62);c*=1.-.42*pow(length(q)*1.28,2.4);
  c+=(h2(vU*uRes+uSeed)+h2(vU*uRes*1.7-uSeed)-1.)*.018;
  o=vec4(clamp(c,0.,1.)*uFade,1.);}`;

// ---------------------------------------------------------------- GL
function creerMoteur(canvas) {
  const gl = canvas.getContext('webgl2', { antialias: false, preserveDrawingBuffer: true, alpha: false });
  gl.getExtension('EXT_color_buffer_float'); gl.getExtension('OES_texture_float_linear'); gl.getExtension('EXT_color_buffer_half_float');
  const W = canvas.width, H = canvas.height, QS = new URLSearchParams(location.search), MS = Math.min(QS.has('ms') ? +QS.get('ms') : 4, gl.getParameter(gl.MAX_SAMPLES)), OMB = 2048;
  const prog = (vs, fs) => {
    const p = gl.createProgram(); for (const [t, s] of [[gl.VERTEX_SHADER, vs], [gl.FRAGMENT_SHADER, fs]]) { const x = gl.createShader(t); gl.shaderSource(x, s); gl.compileShader(x); if (!gl.getShaderParameter(x, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(x) + '\n' + s.split('\n').slice(0, 3).join('\n')); gl.attachShader(p, x); }
    gl.linkProgram(p); if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(p));
    const u = {}, n = gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS); for (let i = 0; i < n; i++) { const a = gl.getActiveUniform(p, i); u[a.name] = gl.getUniformLocation(p, a.name); } return { p, u };
  };
  const P = { objet: prog(VS, FS_OBJET), sol: prog(VS, FS_SOL), coupe: prog(VS, FS_COUPE), vide: prog(VS, FS_VIDE), ciel: prog(VS_FOND, FS_CIEL), copie: prog(VS_ECRAN, FS_COPIE), moy: prog(VS_ECRAN, FS_MOY), flou: prog(VS_ECRAN, FS_FLOU), ao: prog(VS_ECRAN, FS_AO), fin: prog(VS_ECRAN, FS_FINAL) };
  const tex = (w, h, fi, f, t, lin = true) => { const x = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, x); gl.texImage2D(gl.TEXTURE_2D, 0, fi, w, h, 0, f, t, null); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, lin ? gl.LINEAR : gl.NEAREST); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, lin ? gl.LINEAR : gl.NEAREST); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE); return x; };
  const cible = (w, h) => { const t = tex(w, h, gl.RGBA16F, gl.RGBA, gl.HALF_FLOAT), f = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, f); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, t, 0); return { f, t, w, h }; };
  // ombres
  const omb = { t: tex(OMB, OMB, gl.DEPTH_COMPONENT24, gl.DEPTH_COMPONENT, gl.UNSIGNED_INT), f: gl.createFramebuffer() };
  gl.bindTexture(gl.TEXTURE_2D, omb.t); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_COMPARE_MODE, gl.COMPARE_REF_TO_TEXTURE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_COMPARE_FUNC, gl.LEQUAL);
  gl.bindFramebuffer(gl.FRAMEBUFFER, omb.f); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.TEXTURE_2D, omb.t, 0); gl.drawBuffers([gl.NONE]); gl.readBuffer(gl.NONE);
  // scène : rendu direct ; l'anticrénelage se fait en accumulant des sous-images décalées d'une fraction de pixel
  const sc = cible(W, H); sc.z = tex(W, H, gl.DEPTH_COMPONENT24, gl.DEPTH_COMPONENT, gl.UNSIGNED_INT, false); gl.bindFramebuffer(gl.FRAMEBUFFER, sc.f); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.TEXTURE_2D, sc.z, 0);
  const etat = gl.checkFramebufferStatus(gl.FRAMEBUFFER) === gl.FRAMEBUFFER_COMPLETE, ac = cible(W, H);
  const sc2 = cible(W, H), rb2 = gl.createRenderbuffer(); gl.bindRenderbuffer(gl.RENDERBUFFER, rb2); gl.renderbufferStorage(gl.RENDERBUFFER, gl.DEPTH_COMPONENT24, W, H); gl.bindFramebuffer(gl.FRAMEBUFFER, sc2.f); gl.framebufferRenderbuffer(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.RENDERBUFFER, rb2);
  const DEC = { 1: [[0, 0]], 2: [[.25, .25], [-.25, -.25]], 4: [[.125, .375], [-.375, .125], [.375, -.125], [-.125, -.375]], 8: [[.0625, -.1875], [-.0625, .1875], [.3125, .0625], [-.1875, -.3125], [-.3125, .3125], [-.4375, -.0625], [.1875, .4375], [.4375, -.4375]] };
  const h1 = cible(W >> 1, H >> 1), d1a = cible(W >> 1, H >> 1), d1 = cible(W >> 1, H >> 1), d2a = cible(W >> 2, H >> 2), d2 = cible(W >> 2, H >> 2), b1a = cible(W >> 2, H >> 2), b1 = cible(W >> 2, H >> 2), b2a = cible(W >> 3, H >> 3), b2 = cible(W >> 3, H >> 3), b3a = cible(W >> 4, H >> 4), b3 = cible(W >> 4, H >> 4), aoa = cible(W >> 1, H >> 1), ao = cible(W >> 1, H >> 1);
  const tri = gl.createVertexArray(); gl.bindVertexArray(tri); const tb = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, tb); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
  const maille = (g, dyn = false) => {
    const va = gl.createVertexArray(); gl.bindVertexArray(va); const vb = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, vb); gl.bufferData(gl.ARRAY_BUFFER, g.v.subarray(0, g.n * 14), dyn ? gl.DYNAMIC_DRAW : gl.STATIC_DRAW);
    [[0, 3, 0], [1, 3, 12], [2, 3, 24], [3, 3, 36], [4, 2, 48]].forEach(([l, s, o]) => { gl.enableVertexAttribArray(l); gl.vertexAttribPointer(l, s, gl.FLOAT, false, 56, o); });
    const ib = gl.createBuffer(); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, ib); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, g.i.subarray(0, g.ni), dyn ? gl.DYNAMIC_DRAW : gl.STATIC_DRAW);
    let lo = [1e9, 1e9, 1e9], hi = [-1e9, -1e9, -1e9]; for (let k = 0; k < g.n; k++) for (let a = 0; a < 3; a++) { const x = g.v[k * 14 + a]; if (x < lo[a]) lo[a] = x; if (x > hi[a]) hi[a] = x; }
    const c = [(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, (lo[2] + hi[2]) / 2], r = len(sub(hi, lo)) / 2;
    return { va, vb, ib, c, r, n: g.ni, tris: g.ni / 3, maj(g2) { gl.bindVertexArray(va); gl.bindBuffer(gl.ARRAY_BUFFER, vb); gl.bufferData(gl.ARRAY_BUFFER, g2.v.subarray(0, g2.n * 14), gl.DYNAMIC_DRAW); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, ib); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, g2.i.subarray(0, g2.ni), gl.DYNAMIC_DRAW); this.n = g2.ni; } };
  };
  let atlas = tex(4, 4, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE);
  const chargerAtlas = cv => { atlas = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, atlas); gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, true); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, cv); gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false); gl.generateMipmap(gl.TEXTURE_2D); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR); };
  const ID = M.id(), LP = new Float32Array(40), LC = new Float32Array(30); let vus = [], img = null, VP, PM, cam, svp, cleOmbre = '', cleFige = null, plans = [], compte = {};
  const communs = (p, A, t) => {
    gl.useProgram(p.p); const u = p.u;
    gl.uniformMatrix4fv(u.uVP, false, VP); gl.uniform3fv(u.uCam, cam.pos); gl.uniform3fv(u.uSun, A.soleil); gl.uniform3fv(u.uSunCol, A.couleur); gl.uniform3fv(u.uZen, A.zenith); gl.uniform3fv(u.uHor, A.horizon); gl.uniform3fv(u.uGnd, A.sol); gl.uniform3fv(u.uGlow, A.lueur || [0, 0, 0]); gl.uniform3fv(u.uMid, A.milieu || mix3(A.horizon, A.zenith, .5)); if (u['uLP[0]']) { gl.uniform4fv(u['uLP[0]'], LP); gl.uniform3fv(u['uLC[0]'], LC); }
    gl.uniform1f(u.uTime, t); gl.uniform1f(u.uFogD, A.brume); gl.uniform1f(u.uFogH, A.brumeH); gl.uniform1f(u.uStudio, A.studio ? 1 : 0); gl.uniformMatrix4fv(u.uSVP, false, svp);
    gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, omb.t); gl.uniform1i(u.uShadow, 0);
    if (u.uAtlas) { gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, atlas); gl.uniform1i(u.uAtlas, 1); }
    if (u.uDust) gl.uniform1f(u.uDust, A.poussiere === undefined ? 1 : A.poussiere);
    if (u.uTint) gl.uniform4f(u.uTint, 1, 1, 1, 1); if (u.uM) gl.uniformMatrix4fv(u.uM, false, ID);
  };
  const visible = o => { if (o.m || !o.maille.r) return true; const c = o.maille.c, r = o.maille.r; if (o.loin && len(sub(c, cam.pos)) - r > o.loin) return false; for (const q of plans) if (q[0] * c[0] + q[1] * c[1] + q[2] * c[2] + q[3] < -r) return false; return true; };
  const dessine = (p, liste) => { for (const o of liste) { if (!o.maille.n) continue; compte.n = (compte.n || 0) + o.maille.tris; gl.uniformMatrix4fv(p.u.uM, false, o.m || ID); if (p.u.uTint) { const t = o.teinte || [1, 1, 1, 1]; gl.uniform4f(p.u.uTint, t[0], t[1], t[2], t[3]); } gl.bindVertexArray(o.maille.va); gl.drawElements(gl.TRIANGLES, o.maille.n, gl.UNSIGNED_INT, 0); } };
  const passe = (p, dst, src, f) => { gl.bindFramebuffer(gl.FRAMEBUFFER, dst ? dst.f : null); gl.viewport(0, 0, dst ? dst.w : W, dst ? dst.h : H); gl.useProgram(p.p); if (src) { gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, src); gl.uniform1i(p.u.uT, 0); } if (f) f(p.u); gl.bindVertexArray(tri); gl.drawArrays(gl.TRIANGLES, 0, 3); };
  const flou = (src, tmp, dst, k = 1) => { passe(P.flou, tmp, src.t, u => gl.uniform2f(u.uD, k / src.w, 0)); passe(P.flou, dst, tmp.t, u => gl.uniform2f(u.uD, 0, k / src.h)); };
  // S : { cam:{pos,cible,fov,focus,ouverture,proche,loin}, amb, t, sol:[...], objets:[...], coupe:[...], ombre:{centre,rayon}, fondu, expo }
  function rendre(S) {
    const camAv = cam; cam = S.cam; const A = S.amb, near = cam.proche || .25, far = cam.loin || 9000;
    PM = M.persp(cam.fov, W / H, near, far); const VM = cam.VM = M.look(cam.pos, cam.cible, cam.haut || [0, 1, 0]); VP = M.mul(PM, VM);
    plans = []; for (const [i, sg] of [[0, 1], [0, -1], [1, 1], [1, -1], [2, 1], [2, -1]]) { const q = [VP[3] + sg * VP[i], VP[7] + sg * VP[4 + i], VP[11] + sg * VP[8 + i], VP[15] + sg * VP[12 + i]], l = Math.hypot(q[0], q[1], q[2]); plans.push(q.map(x => x / l)); }
    for (let k = 0; k < 10; k++) { const L = (S.lampes || [])[k]; LP.set(L ? [L.p[0], L.p[1], L.p[2], L.k] : [0, 0, 0, 1], k * 4); LC.set(L ? L.c : [0, 0, 0], k * 3); }
    compte = {}; const fige = S.fige && cleFige === S.fige; cleFige = S.fige || null;
    if (!fige) {
    // ombres : boîte orthographique autour du centre d'intérêt, calée sur une grille grossière ; refaite seulement quand elle change
    const oc = S.ombre && S.ombre.centre || cam.cible, R = S.ombre && S.ombre.rayon || 40, Dl = Math.max(4 * R, 300), lv0 = M.look(A.soleil, [0, 0, 0], [0, 1, 0]);
    const ax = [lv0[0], lv0[4], lv0[8]], ay = [lv0[1], lv0[5], lv0[9]], az = A.soleil, q = 2 * R / OMB * 128, ca = Math.round(dot(oc, ax) / q) * q, cb = Math.round(dot(oc, ay) / q) * q, cc = Math.round(dot(oc, az) / 16) * 16;
    const oc2 = add(add(mul(ax, ca), mul(ay, cb)), mul(az, cc)), lv = M.look(add(oc2, mul(A.soleil, Dl)), oc2, [0, 1, 0]); svp = M.mul(M.ortho(-R, R, -R, R, 1, 2 * Dl + R), lv);
    const cle = [ca, cb, cc, R, A.soleil.join(), S.scene || ''].join('|');
    if (cle !== cleOmbre) { cleOmbre = cle;
      gl.bindFramebuffer(gl.FRAMEBUFFER, omb.f); gl.viewport(0, 0, OMB, OMB); gl.enable(gl.DEPTH_TEST); gl.depthMask(true); gl.clearDepth(1); gl.clear(gl.DEPTH_BUFFER_BIT); gl.disable(gl.CULL_FACE);
      gl.enable(gl.POLYGON_OFFSET_FILL); gl.polygonOffset(1.5, 2); gl.useProgram(P.vide.p); gl.uniformMatrix4fv(P.vide.u.uVP, false, svp);
      const dans = o => { if (o.sansOmbre) return false; if (o.m || !o.maille.r) return true; const c = M.pt(lv, o.maille.c), r = o.maille.r; return Math.abs(c[0]) < R + r && Math.abs(c[1]) < R + r; };
      dessine(P.vide, (S.objets || []).filter(dans)); dessine(P.vide, (S.coupe || [])); gl.disable(gl.POLYGON_OFFSET_FILL); compte.ombre = compte.n; compte.n = 0; }
    // scène, en une ou plusieurs sous-images
    const dec = DEC[S.sous || 1], VP0 = VP;
    for (let k = 0; k < dec.length; k++) {
      const Pj = new Float32Array(PM); Pj[8] = -2 * dec[k][0] / W; Pj[9] = -2 * dec[k][1] / H; VP = M.mul(Pj, VM);
      gl.bindFramebuffer(gl.FRAMEBUFFER, dec.length === 2 && k ? sc2.f : sc.f); gl.viewport(0, 0, W, H); gl.enable(gl.DEPTH_TEST); gl.depthMask(true); gl.depthFunc(gl.LESS); gl.disable(gl.CULL_FACE); gl.disable(gl.BLEND); gl.clearColor(0, 0, 0, 1); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
      const D = window.DBG || {};
      if (S.objets && S.objets.length && !D.o) { communs(P.objet, A, S.t); dessine(P.objet, k ? vus : (vus = S.objets.filter(visible))); }
      if (S.coupe && S.coupe.length) { communs(P.coupe, A, S.t); dessine(P.coupe, S.coupe); }
      if (S.sol && S.sol.length && !D.s) { communs(P.sol, A, S.t); dessine(P.sol, S.sol); }
      if (!D.c) { gl.depthFunc(gl.LEQUAL); gl.depthMask(false); communs(P.ciel, A, S.t); gl.uniformMatrix4fv(P.ciel.u.uIVP, false, M.inv(VP)); gl.bindVertexArray(tri); gl.drawArrays(gl.TRIANGLES, 0, 3); gl.depthMask(true); gl.depthFunc(gl.LESS); }
      if (dec.length > 2) { gl.disable(gl.DEPTH_TEST); if (k) { gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE); } passe(P.copie, ac, sc.t, u => { gl.uniform1f(u.uSeuil, 0); gl.uniform1f(u.uGain, 1 / dec.length); }); gl.disable(gl.BLEND); }
    }
    if (dec.length === 2) { gl.disable(gl.DEPTH_TEST); passe(P.moy, ac, null, u => { gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, sc.t); gl.uniform1i(u.uA, 0); gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, sc2.t); gl.uniform1i(u.uB, 1); }); }
    VP = VP0; img = dec.length > 1 ? ac.t : sc.t;
    // suite d'effets
    gl.disable(gl.DEPTH_TEST); gl.depthMask(false);
    passe(P.ao, aoa, null, u => { gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, sc.z); gl.uniform1i(u.uZ, 0); gl.uniformMatrix4fv(u.uIP, false, M.inv(PM)); gl.uniformMatrix4fv(u.uPm, false, PM); gl.uniform2f(u.uRes, aoa.w, aoa.h); });
    flou(aoa, d1a, ao, 1);
    gl.useProgram(P.copie.p); gl.uniform1f(P.copie.u.uGain, 1); passe(P.copie, h1, img, u => gl.uniform1f(u.uSeuil, 0)); flou(h1, d1a, d1, 1.6);
    passe(P.copie, d2a, d1.t, u => gl.uniform1f(u.uSeuil, 0)); flou(d2a, b1a, d2, 1.8);
    passe(P.copie, b1a, h1.t, u => gl.uniform1f(u.uSeuil, A.seuil || 1.6)); flou(b1a, d2a, b1, 1.4);
    passe(P.copie, b2a, b1.t, u => gl.uniform1f(u.uSeuil, 0)); flou(b2a, b2x, b2, 1.4);
    passe(P.copie, b3a, b2.t, u => gl.uniform1f(u.uSeuil, 0)); flou(b3a, b3x, b3, 1.4);
    }
    gl.disable(gl.DEPTH_TEST); gl.depthMask(false);
    passe(P.fin, null, null, u => {
      [[img, 'uS'], [d1.t, 'uD1'], [d2.t, 'uD2'], [b1.t, 'uB1'], [b2.t, 'uB2'], [b3.t, 'uB3'], [ao.t, 'uAO'], [sc.z, 'uZ']].forEach(([t, n], i) => { gl.activeTexture(gl.TEXTURE0 + i); gl.bindTexture(gl.TEXTURE_2D, t); gl.uniform1i(u[n], i); });
      gl.uniform1f(u.uExp, (S.expo || 1) * (A.expo || 1)); gl.uniform1f(u.uFocus, cam.focus || 30); gl.uniform1f(u.uAper, cam.ouverture || 0); gl.uniform1f(u.uNear, near); gl.uniform1f(u.uFar, far); gl.uniform1f(u.uSeed, (S.image || 0) * 17.13 % 289); gl.uniform1f(u.uFade, S.fondu === undefined ? 1 : S.fondu); gl.uniform1f(u.uBloom, A.halo === undefined ? .6 : A.halo); gl.uniform2f(u.uRes, W, H); const z = S.zoom || [.5, .5, 1]; gl.uniform3f(u.uZoom, z[0], z[1], z[2]);
    });
    if (S.attendre) { const px = new Uint8Array(4); gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px); }
  }
  const b2x = cible(W >> 3, H >> 3), b3x = cible(W >> 4, H >> 4);
  const ecran = p => { const c = M.clip(VP, p); return [(c[0] / c[3] * .5 + .5) * W, (1 - (c[1] / c[3] * .5 + .5)) * H, c[3] > 0]; };
  const viser = c => { PM = M.persp(c.fov, W / H, c.proche || .25, c.loin || 9000); VP = M.mul(PM, M.look(c.pos, c.cible, [0, 1, 0])); };
  return { gl, W, H, MS, etat, maille, chargerAtlas, rendre, ecran, viser, compte: () => compte };
}
