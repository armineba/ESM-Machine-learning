/* Scène 3D du site (WebGL brut, sans bibliothèque) : bloc de terrain en écorché, strates, réservoir,
   cinq puits ESP, fluides, jauges de pression, caméra orbitale et plongée dans un puits. */
function Scene3D(canvas, opts) {
  const gl = canvas.getContext('webgl', { antialias: true, alpha: false }) || canvas.getContext('experimental-webgl');
  if (!gl) return null;
  const BX = 11, BZ = 6.5, FOND = -12.6, OWC = -8.9, NP = 56, NR = 14;
  const POS = [{ x: -8.0, z: -1.6 }, { x: -4.0, z: 1.7 }, { x: 0.0, z: -0.5 }, { x: 4.0, z: 2.0 }, { x: 8.0, z: -1.3 }];
  const dome = (x, z) => 1.3 * Math.exp(-(x * x / 70 + z * z / 34));
  const wave = (x, z) => 0.16 * Math.sin(x * 0.55 + z * 0.4) + 0.08 * Math.sin(x * 1.3 - z * 0.9);
  const hz = (b, x, z) => b + dome(x, z) * Math.min(1.25, Math.max(0, -b / 7)) + wave(x, z) * Math.min(1, -b / 3);
  const terrain = (x, z) => 0.2 * Math.sin(x * 0.35 + 1.0) * Math.cos(z * 0.45) + 0.09 * Math.sin(x * 0.9 + z * 0.7);
  const ZC = -4.7, XSEP = 9.1;                         // collecteur et séparateur
  const puits = POS.map(p => {
    const y0 = terrain(p.x, p.z), top = hz(-7.9, p.x, p.z), perf = Math.max(top - 1.15, OWC + 0.3);
    return { x: p.x, z: p.z, y0, perf, esp0: perf + 0.75, esp1: perf + 2.15, fond: perf - 0.35 };
  });

  /* ---------- géométrie ---------- */
  const V = [], T = [];                                 // opaque, translucide : pos(3) nrm(3) col(4) kind(1)
  const push = (A, p, n, c, k) => A.push(p[0], p[1], p[2], n[0], n[1], n[2], c[0], c[1], c[2], c[3], k);
  const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]], cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
  const norm = a => { const l = Math.hypot(a[0], a[1], a[2]) || 1; return [a[0] / l, a[1] / l, a[2] / l]; };
  function quad(A, a, b, c, d, col, k, n) { n = n || norm(cross(sub(b, a), sub(d, a))); [a, b, c, a, c, d].forEach(p => push(A, p, n, col, k)); }
  function box(A, cx, cy, cz, sx, sy, sz, col, k) {
    const x0 = cx - sx / 2, x1 = cx + sx / 2, y0 = cy - sy / 2, y1 = cy + sy / 2, z0 = cz - sz / 2, z1 = cz + sz / 2;
    quad(A, [x0, y0, z1], [x1, y0, z1], [x1, y1, z1], [x0, y1, z1], col, k); quad(A, [x1, y0, z0], [x0, y0, z0], [x0, y1, z0], [x1, y1, z0], col, k);
    quad(A, [x1, y0, z1], [x1, y0, z0], [x1, y1, z0], [x1, y1, z1], col, k); quad(A, [x0, y0, z0], [x0, y0, z1], [x0, y1, z1], [x0, y1, z0], col, k);
    quad(A, [x0, y1, z1], [x1, y1, z1], [x1, y1, z0], [x0, y1, z0], col, k); quad(A, [x0, y0, z0], [x1, y0, z0], [x1, y0, z1], [x0, y0, z1], col, k);
  }
  function cyl(A, a, b, r, col, k, seg = 12, caps = true) {
    const ax = norm(sub(b, a)), up = Math.abs(ax[1]) > 0.9 ? [1, 0, 0] : [0, 1, 0], u = norm(cross(up, ax)), v = cross(ax, u);
    for (let i = 0; i < seg; i++) {
      const t0 = (i / seg) * 6.2832, t1 = ((i + 1) / seg) * 6.2832;
      const n0 = [u[0] * Math.cos(t0) + v[0] * Math.sin(t0), u[1] * Math.cos(t0) + v[1] * Math.sin(t0), u[2] * Math.cos(t0) + v[2] * Math.sin(t0)];
      const n1 = [u[0] * Math.cos(t1) + v[0] * Math.sin(t1), u[1] * Math.cos(t1) + v[1] * Math.sin(t1), u[2] * Math.cos(t1) + v[2] * Math.sin(t1)];
      const p = (c, n) => [c[0] + n[0] * r, c[1] + n[1] * r, c[2] + n[2] * r];
      const a0 = p(a, n0), a1 = p(a, n1), b0 = p(b, n0), b1 = p(b, n1);
      [[a0, n0], [a1, n1], [b1, n1], [a0, n0], [b1, n1], [b0, n0]].forEach(q => push(A, q[0], q[1], col, k));
      if (caps) { [[b, ax], [b0, ax], [b1, ax]].forEach(q => push(A, q[0], q[1], col, k)); [[a, [-ax[0], -ax[1], -ax[2]]], [a1, [-ax[0], -ax[1], -ax[2]]], [a0, [-ax[0], -ax[1], -ax[2]]]].forEach(q => push(A, q[0], q[1], col, k)); }
    }
  }
  function nappe(A, f, nx, nz, col, k) {
    const P = (i, j) => { const x = -BX + (2 * BX * i) / nx, z = -BZ + (2 * BZ * j) / nz; return [x, f(x, z), z]; };
    for (let i = 0; i < nx; i++) for (let j = 0; j < nz; j++) {
      const a = P(i, j + 1), b = P(i + 1, j + 1), c = P(i + 1, j), d = P(i, j);
      quad(A, a, b, c, d, col, k);
    }
  }
  // sol du bloc, parois (dedans : opaques ; dehors : verre teinté), terrain
  quad(V, [-BX, FOND, BZ], [BX, FOND, BZ], [BX, FOND, -BZ], [-BX, FOND, -BZ], [0.07, 0.09, 0.11, 1], 0);
  const NW = 36;
  function paroi(x0, z0, x1, z1) {
    for (let i = 0; i < NW; i++) {
      const a = i / NW, b = (i + 1) / NW, xa = x0 + (x1 - x0) * a, za = z0 + (z1 - z0) * a, xb = x0 + (x1 - x0) * b, zb = z0 + (z1 - z0) * b;
      const p0 = [xa, FOND, za], p1 = [xb, FOND, zb], p2 = [xb, terrain(xb, zb), zb], p3 = [xa, terrain(xa, za), za];
      quad(V, p0, p1, p2, p3, [1, 1, 1, 1], 1);                       // face tournée vers l'intérieur
      quad(T, p1, p0, p3, p2, [1, 1, 1, 0.2], 5);                      // même paroi vue de dehors
    }
  }
  paroi(-BX, -BZ, BX, -BZ); paroi(BX, -BZ, BX, BZ); paroi(BX, BZ, -BX, BZ); paroi(-BX, BZ, -BX, -BZ);
  const nTW = T.length / 11;                             // parois vitrées : dessinées en dernier, faces avant seulement
  nappe(V, terrain, 44, 26, [0.62, 0.6, 0.53, 1], 2);
  // horizons translucides : toit du réservoir, contact huile-eau, deux limites de couches
  nappe(T, (x, z) => hz(-7.9, x, z), 30, 18, [0.85, 0.58, 0.16, 0.2], 3);
  nappe(T, () => OWC, 16, 10, [0.23, 0.62, 0.75, 0.26], 4);
  nappe(T, (x, z) => hz(-3.6, x, z), 22, 14, [0.75, 0.82, 0.88, 0.05], 3);
  // équipements de surface
  const ACIER = [0.33, 0.39, 0.44, 1], SOMBRE = [0.16, 0.21, 0.25, 1], CLAIR = [0.72, 0.74, 0.72, 1];
  puits.forEach((p, i) => {
    const k = 10 + i;
    box(V, p.x, p.y0 + 0.04, p.z, 1.9, 0.08, 1.9, [0.72, 0.7, 0.63, 1], 2);                           // dalle
    cyl(T, [p.x, p.fond, p.z], [p.x, p.y0 + 0.1, p.z], 0.15, [0.62, 0.7, 0.76, 0.3], k, 12, false);     // tubing vitré : on voit le fluide
    cyl(V, [p.x, p.esp0, p.z], [p.x, p.esp1, p.z], 0.3, [0.62, 0.44, 0.14, 1], k, 14);                // pompe
    for (let s = 1; s < 6; s++) cyl(V, [p.x, p.esp0 + (s * (p.esp1 - p.esp0)) / 6 - 0.015, p.z], [p.x, p.esp0 + (s * (p.esp1 - p.esp0)) / 6 + 0.015, p.z], 0.325, SOMBRE, 0, 14, false);
    cyl(V, [p.x, p.esp0 - 0.62, p.z], [p.x, p.esp0 - 0.06, p.z], 0.25, [0.23, 0.28, 0.33, 1], k, 12);  // moteur
    cyl(V, [p.x, p.y0, p.z], [p.x, p.y0 + 0.95, p.z], 0.15, ACIER, k, 10);                             // tête de puits
    box(V, p.x, p.y0 + 0.62, p.z, 0.9, 0.16, 0.16, ACIER, k); box(V, p.x, p.y0 + 1.02, p.z, 0.34, 0.12, 0.34, SOMBRE, 0);
    box(V, p.x - 0.5, p.y0 + 0.62, p.z, 0.08, 0.3, 0.3, [0.7, 0.2, 0.18, 1], 0);                       // volant de duse
    cyl(V, [p.x + 0.45, p.y0 + 0.62, p.z], [p.x + 0.45, p.y0 + 0.14, p.z], 0.07, ACIER, 0, 8, false);  // ligne de production
    cyl(V, [p.x + 0.45, terrain(p.x, p.z) + 0.14, p.z], [p.x + 0.45, terrain(p.x, ZC) + 0.14, ZC], 0.07, ACIER, 0, 8, false);
  });
  cyl(V, [puits[0].x + 0.45, 0.14, ZC], [XSEP - 1.2, 0.14, ZC], 0.1, ACIER, 0, 8);                    // collecteur
  cyl(V, [XSEP - 1.25, 0.72, ZC], [XSEP + 1.25, 0.72, ZC], 0.52, CLAIR, 0, 18);                       // séparateur
  box(V, XSEP - 0.8, 0.22, ZC, 0.2, 0.44, 0.8, SOMBRE, 0); box(V, XSEP + 0.8, 0.22, ZC, 0.2, 0.44, 0.8, SOMBRE, 0);
  cyl(V, [XSEP + 1.2, 0.2, ZC + 1.0], [XSEP + 1.2, 2.6, ZC + 1.0], 0.05, SOMBRE, 0, 6);               // torche
  box(V, -9.2, 0.5, 4.7, 1.9, 0.9, 1.1, [0.5, 0.56, 0.6, 1], 0); box(V, -6.9, 0.5, 4.7, 1.9, 0.9, 1.1, [0.5, 0.56, 0.6, 1], 0);   // groupes électrogènes
  box(V, -4.4, 0.62, 4.7, 1.5, 1.15, 1.2, [0.84, 0.85, 0.83, 1], 0);                                   // local variateurs

  /* ---------- programmes ---------- */
  function prog(vs, fs) {
    const mk = (t, s) => { const sh = gl.createShader(t); gl.shaderSource(sh, s); gl.compileShader(sh); if (!gl.getShaderParameter(sh, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(sh)); return sh; };
    const p = gl.createProgram(); gl.attachShader(p, mk(gl.VERTEX_SHADER, vs)); gl.attachShader(p, mk(gl.FRAGMENT_SHADER, fs)); gl.linkProgram(p);
    if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(p)); return p;
  }
  const GEO = `float dome(vec2 p){return 1.3*exp(-(p.x*p.x/70.0+p.y*p.y/34.0));}
float wave(vec2 p){return 0.16*sin(p.x*0.55+p.y*0.4)+0.08*sin(p.x*1.3-p.y*0.9);}
float hz(float b,vec2 p){return b+dome(p)*min(1.25,max(0.0,-b/7.0))+wave(p)*min(1.0,-b/3.0);}
float hash(vec2 p){return fract(sin(dot(p,vec2(12.9898,78.233)))*437.585);}`;
  const pMesh = prog(`attribute vec3 aPos;attribute vec3 aNrm;attribute vec4 aCol;attribute float aKind;uniform mat4 uMVP;
varying vec3 vPos;varying vec3 vNrm;varying vec4 vCol;varying float vKind;
void main(){vPos=aPos;vNrm=aNrm;vCol=aCol;vKind=aKind;gl_Position=uMVP*vec4(aPos,1.0);}`,
    `precision highp float;varying vec3 vPos;varying vec3 vNrm;varying vec4 vCol;varying float vKind;uniform vec3 uCam;uniform float uSel;
${GEO}
vec3 strata(vec3 p){vec2 q=p.xz;float y=p.y;vec3 c;
 float h1=hz(-1.3,q),h2=hz(-3.6,q),h3=hz(-5.9,q),h4=hz(-7.9,q),h5=hz(-10.2,q);
 if(y>h1)c=vec3(.31,.30,.27);else if(y>h2)c=vec3(.235,.262,.285);else if(y>h3)c=vec3(.186,.218,.246);
 else if(y>h4)c=vec3(.128,.152,.178);else if(y>h5)c=(y>${OWC.toFixed(1)})?vec3(.46,.31,.10):vec3(.10,.29,.36);else c=vec3(.072,.092,.112);
 c*=0.93+0.07*sin((y-dome(q)*0.8)*9.0+wave(q)*6.0);
 c*=0.96+0.08*hash(floor(vec2(p.x+p.z,p.y)*9.0));
 float e=min(min(abs(y-h1),abs(y-h2)),min(min(abs(y-h3),abs(y-h4)),abs(y-h5)));
 c+=vec3(.09)*smoothstep(.05,.0,e);return c;}
void main(){vec3 n=normalize(vNrm);float diff=max(dot(n,normalize(vec3(.42,.82,.38))),0.0);
 vec3 base=vCol.rgb;float a=vCol.a;float lit=.52+.58*diff;
 if(vKind>0.5&&vKind<1.5){base=strata(vPos);lit=.86+.2*diff;}
 else if(vKind>1.5&&vKind<2.5){base*=.93+.12*hash(floor(vPos.xz*5.0));}
 else if(vKind>2.5&&vKind<3.5){lit=1.0;}
 else if(vKind>3.5&&vKind<4.5){if(vPos.y>hz(-7.9,vPos.xz))discard;lit=1.0;}
 else if(vKind>4.5&&vKind<5.5){base=strata(vPos);lit=1.0;}
 else if(vKind>9.5){float s=1.0-step(.5,abs(vKind-10.0-uSel));base=mix(base,vec3(.97,.98,1.0),s*.34);lit=mix(lit,1.12,s*.8);}
 vec3 c=base*lit;float d=distance(vPos,uCam);float f=clamp((d-24.0)/80.0,0.0,.5)*step(vPos.y,-0.5);
 c=mix(c,vec3(.085,.115,.14),f);gl_FragColor=vec4(c*a,a);}`);
  const pPts = prog(`attribute vec3 aPos;attribute vec4 aCol;attribute vec2 aSz;uniform mat4 uMVP;uniform float uScale;varying vec4 vCol;varying float vShape;
void main(){vCol=aCol;vShape=aSz.y;gl_Position=uMVP*vec4(aPos,1.0);gl_PointSize=min(aSz.x*uScale/gl_Position.w,256.0);}`,
    `precision mediump float;varying vec4 vCol;varying float vShape;
void main(){float d=length(gl_PointCoord-vec2(0.5))*2.0;float a;
 if(vShape<0.5)a=smoothstep(1.0,0.25,d);else if(vShape<1.5)a=smoothstep(0.2,0.0,abs(d-0.78))*step(d,1.0);else a=pow(max(1.0-d,0.0),2.2);
 gl_FragColor=vec4(vCol.rgb*vCol.a*a,(vShape>0.5&&vShape<1.5)?vCol.a*a:0.0);}`);
  const pBg = prog(`attribute vec2 aP;varying float vy;void main(){vy=aP.y*.5+.5;gl_Position=vec4(aP,0.999,1.0);}`,
    `precision mediump float;varying float vy;void main(){vec3 ciel=vec3(.914,.933,.945),brume=vec3(.74,.80,.84),terre=vec3(.106,.141,.169);
 vec3 c=mix(brume,ciel,smoothstep(.42,.95,vy));c=mix(terre,c,smoothstep(.02,.4,vy));gl_FragColor=vec4(c,1.0);}`);

  const buf = (data, usage) => { const b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, data, usage || gl.STATIC_DRAW); return b; };
  const bV = buf(new Float32Array(V)), nV = V.length / 11, bT = buf(new Float32Array(T)), nT = T.length / 11;
  const bBg = buf(new Float32Array([-1, -1, 1, -1, 1, 1, -1, -1, 1, 1, -1, 1]));
  const dynMesh = new Float32Array(5 * 2 * 36 * 11), bD = buf(dynMesh, gl.DYNAMIC_DRAW);
  const NPT = 5 * (NP + NR + 6) + 16, dynPts = new Float32Array(NPT * 9), bP = buf(dynPts, gl.DYNAMIC_DRAW);
  const loc = (p, names, f) => Object.fromEntries(names.map(n => [n, f.call(gl, p, n)]));
  const aM = loc(pMesh, ['aPos', 'aNrm', 'aCol', 'aKind'], gl.getAttribLocation), uM = loc(pMesh, ['uMVP', 'uCam', 'uSel'], gl.getUniformLocation);
  const aP = loc(pPts, ['aPos', 'aCol', 'aSz'], gl.getAttribLocation), uP = loc(pPts, ['uMVP', 'uScale'], gl.getUniformLocation);
  const aB = gl.getAttribLocation(pBg, 'aP');

  /* ---------- caméra ---------- */
  const persp = (fy, as, n, f) => { const t = 1 / Math.tan(fy / 2), nf = 1 / (n - f); return [t / as, 0, 0, 0, 0, t, 0, 0, 0, 0, (f + n) * nf, -1, 0, 0, 2 * f * n * nf, 0]; };
  const lookAt = (e, c) => { const z = norm(sub(e, c)), x = norm(cross([0, 1, 0], z)), y = cross(z, x); return [x[0], y[0], z[0], 0, x[1], y[1], z[1], 0, x[2], y[2], z[2], 0, -(x[0] * e[0] + x[1] * e[1] + x[2] * e[2]), -(y[0] * e[0] + y[1] * e[1] + y[2] * e[2]), -(z[0] * e[0] + z[1] * e[1] + z[2] * e[2]), 1]; };
  const mul = (a, b) => { const o = new Array(16); for (let c = 0; c < 4; c++) for (let r = 0; r < 4; r++) o[c * 4 + r] = a[r] * b[c * 4] + a[4 + r] * b[c * 4 + 1] + a[8 + r] * b[c * 4 + 2] + a[12 + r] * b[c * 4 + 3]; return o; };
  const FOV = 0.62;
  let W = 1, H = 1, dpr = 1, mvp = null, oeil = [0, 0, 30];
  const cam = { az: -0.42, el: 0.3, dist: 34, t: [0, -4.6, 0] }, but = { az: -0.42, el: 0.3, dist: 34, t: [0, -4.6, 0] };
  let mode = 'site', sel = 4, libre = false, t0 = performance.now(), visible = true, etat = null, labels = [], mort = false;
  const calme = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  function cadrage() {
    const as = W / H, dw = (BX + (as < 0.9 ? 0.4 : 2.2)) / (Math.tan(FOV / 2) * as), dh = 11.6 / Math.tan(FOV / 2);
    if (mode === 'site') { but.dist = Math.max(dw, dh) * 1.02; but.t = [0, -4.9, 0]; but.el = Math.min(Math.max(but.el, 0.1), 1.0); }
    else { const p = puits[sel]; but.dist = as < 0.9 ? 12 : 9.5; but.t = [p.x, (p.esp0 + p.esp1) / 2 + 0.7, p.z]; but.el = 0.1; }
  }
  function resize() {
    const r = canvas.getBoundingClientRect(); dpr = Math.min(window.devicePixelRatio || 1, 2);
    W = Math.max(1, Math.round(r.width * dpr)); H = Math.max(1, Math.round(r.height * dpr));
    if (canvas.width !== W || canvas.height !== H) { canvas.width = W; canvas.height = H; }
    cadrage();
  }
  function projeter(p) {
    const m = mvp, w = m[3] * p[0] + m[7] * p[1] + m[11] * p[2] + m[15];
    if (w <= 0.01) return null;
    return [((m[0] * p[0] + m[4] * p[1] + m[8] * p[2] + m[12]) / w * 0.5 + 0.5) * W / dpr, (1 - ((m[1] * p[0] + m[5] * p[1] + m[9] * p[2] + m[13]) / w * 0.5 + 0.5)) * H / dpr, w];
  }

  /* ---------- trajet des fluides ---------- */
  function trajet(i, s) {                                // s de 0 (perforations) à 1 (séparateur)
    const p = puits[i], L1 = p.y0 + 0.62 - p.perf, L2 = Math.abs(p.z - ZC) + 0.5, L3 = XSEP - 1.2 - p.x, L = L1 + L2 + L3, d = s * L;
    if (d < L1) return [p.x, p.perf + d, p.z, 0];
    if (d < L1 + L2) { const u = (d - L1) / L2; return [p.x + 0.45, terrain(p.x, p.z) + 0.24, p.z + (ZC - p.z) * u, 1]; }
    return [p.x + 0.45 + (d - L1 - L2), 0.3, ZC, 1];
  }

  /* ---------- rendu ---------- */
  function bind(b, A, stride, spec) { gl.bindBuffer(gl.ARRAY_BUFFER, b); spec.forEach(([n, sz, off]) => { if (A[n] < 0) return; gl.enableVertexAttribArray(A[n]); gl.vertexAttribPointer(A[n], sz, gl.FLOAT, false, stride * 4, off * 4); }); }
  const MESH = [['aPos', 3, 0], ['aNrm', 3, 3], ['aCol', 4, 6], ['aKind', 1, 10]];
  function frame(now) {
    if (mort) return; requestAnimationFrame(frame);
    if (!visible || !etat) return;
    const t = (now - t0) / 1000, k = calme ? 1 : 0.075;
    if (!libre && mode === 'site' && !calme) but.az = -0.42 + 0.3 * Math.sin(t * 0.11);
    cam.az += (but.az - cam.az) * k; cam.el += (but.el - cam.el) * k; cam.dist += (but.dist - cam.dist) * k;
    for (let j = 0; j < 3; j++) cam.t[j] += (but.t[j] - cam.t[j]) * k;
    oeil = [cam.t[0] + cam.dist * Math.cos(cam.el) * Math.sin(cam.az), cam.t[1] + cam.dist * Math.sin(cam.el), cam.t[2] + cam.dist * Math.cos(cam.el) * Math.cos(cam.az)];
    const PR = persp(FOV, W / H, 0.5, 220); PR[9] = mode === 'site' ? (W / H < 0.9 ? 0.46 : 0.5) : 0.0; mvp = mul(PR, lookAt(oeil, cam.t));
    gl.viewport(0, 0, W, H); gl.disable(gl.BLEND); gl.disable(gl.DEPTH_TEST); gl.disable(gl.CULL_FACE);
    gl.useProgram(pBg); gl.bindBuffer(gl.ARRAY_BUFFER, bBg); gl.enableVertexAttribArray(aB); gl.vertexAttribPointer(aB, 2, gl.FLOAT, false, 0, 0); gl.drawArrays(gl.TRIANGLES, 0, 6);
    gl.clear(gl.DEPTH_BUFFER_BIT); gl.enable(gl.DEPTH_TEST); gl.depthMask(true); gl.enable(gl.CULL_FACE); gl.cullFace(gl.BACK);
    gl.useProgram(pMesh); gl.uniformMatrix4fv(uM.uMVP, false, new Float32Array(mvp)); gl.uniform3f(uM.uCam, oeil[0], oeil[1], oeil[2]); gl.uniform1f(uM.uSel, sel);
    bind(bV, aM, 11, MESH); gl.drawArrays(gl.TRIANGLES, 0, nV);
    // jauges au-dessus des têtes de puits : mesure (clair) et valeur attendue par le modèle (violet)
    let o = 0; const D = dynMesh, tmp = [];
    etat.puits.forEach((e, i) => {
      const p = puits[i], y = p.y0 + 1.25, h1 = e.arret || !(e.mes > 0) ? 0.02 : (e.mes / etat.whpMax) * 2.5, h2 = (e.virt / etat.whpMax) * 2.5;
      tmp.length = 0; box(tmp, p.x + (etat.avec ? 0.17 : 0), y + h1 / 2, p.z, 0.24, h1, 0.24, [0.08, 0.13, 0.18, 1], 3);
      if (etat.avec && e.virt > 0) box(tmp, p.x - 0.17, y + h2 / 2, p.z, 0.24, h2, 0.24, [0.42, 0.31, 0.88, 1], 3);
      D.set(tmp, o); o += tmp.length;
    });
    gl.bindBuffer(gl.ARRAY_BUFFER, bD); gl.bufferSubData(gl.ARRAY_BUFFER, 0, D.subarray(0, o)); bind(bD, aM, 11, MESH); gl.drawArrays(gl.TRIANGLES, 0, o / 11);
    // translucides
    gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA); gl.depthMask(false);
    bind(bT, aM, 11, MESH); gl.disable(gl.CULL_FACE); gl.drawArrays(gl.TRIANGLES, nTW, nT - nTW); gl.enable(gl.CULL_FACE); gl.drawArrays(gl.TRIANGLES, 0, nTW);
    // particules, halos, alertes (additif)
    const P = dynPts; let q = 0;
    const pt = (x, y, z, r, g, b, a, sz, sh) => { P[q++] = x; P[q++] = y; P[q++] = z; P[q++] = r; P[q++] = g; P[q++] = b; P[q++] = a; P[q++] = sz; P[q++] = sh; };
    etat.puits.forEach((e, i) => {
      const p = puits[i], v = e.arret ? 0 : 0.035 + 0.075 * e.debit;
      for (let j = 0; j < NP; j++) {
        const ph = ((j * 0.61803 + i * 0.37) % 1 + (calme ? 0 : t * v)) % 1, c = trajet(i, ph), eau = ((j * 7 + i * 3) % NP) / NP < e.bsw;
        const fade = Math.min(1, ph * 14, (1 - ph) * 10) * (e.arret ? 0.12 : 1) * (c[3] ? 0.75 : 1);
        if (eau) pt(c[0], c[1], c[2], 0.25, 0.68, 0.86, 0.95 * fade, c[3] ? 0.26 : 0.5, 0); else pt(c[0], c[1], c[2], 0.96, 0.64, 0.14, 0.95 * fade, c[3] ? 0.26 : 0.5, 0);
      }
      for (let j = 0; j < NR; j++) {
        const ph = ((j * 0.37 + i * 0.21) % 1 + (calme ? 0 : t * v * 1.6)) % 1, ang = j * 2.399 + i, rad = 2.3 * (1 - ph) + 0.12, eau = ((j * 5 + i) % NR) / NR < e.bsw, a = Math.min(1, ph * 6) * (e.arret ? 0.1 : 0.8);
        pt(p.x + rad * Math.cos(ang), p.perf + 0.25 * Math.sin(ang * 1.7) * (1 - ph), p.z + rad * Math.sin(ang) * 0.8, eau ? 0.25 : 0.93, eau ? 0.68 : 0.62, eau ? 0.86 : 0.14, a, 0.32, 0);
      }
      const pul = e.arret ? 0.08 : 0.5 + 0.22 * Math.sin(t * (2 + e.freq / 12) + i);
      pt(p.x, (p.esp0 + p.esp1) / 2, p.z, 1.0, 0.62, 0.16, pul, 2.8, 2);
      pt(p.x, p.perf, p.z, 0.95, 0.55, 0.12, e.arret ? 0.05 : 0.35, 2.2, 2);
      if (e.alerte) { const s = 1 + (calme ? 0 : 0.22 * Math.sin(t * 4)); pt(p.x, p.y0 + 0.7, p.z, 0.85, 0.25, 0.27, 0.95, 3.4 * s, 1); }
      if (e.arret) pt(p.x, p.y0 + 0.7, p.z, 0.85, 0.25, 0.27, 0.9, 2.4, 1);
      
    });
    gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA); gl.useProgram(pPts); gl.uniformMatrix4fv(uP.uMVP, false, new Float32Array(mvp)); gl.uniform1f(uP.uScale, H * 0.9);
    gl.bindBuffer(gl.ARRAY_BUFFER, bP); gl.bufferSubData(gl.ARRAY_BUFFER, 0, P.subarray(0, q)); bind(bP, aP, 9, [['aPos', 3, 0], ['aCol', 4, 3], ['aSz', 2, 7]]);
    gl.drawArrays(gl.POINTS, 0, q / 9); gl.depthMask(true);
    // étiquettes HTML accrochées aux points 3D
    for (const l of labels) {
      const s = projeter(l.pos()); const ok = s && s[0] > -60 && s[0] < W / dpr + 60 && s[1] > -40 && s[1] < H / dpr + 40 && (!l.si || l.si());
      l.el.style.display = ok ? '' : 'none';
      if (ok) l.el.style.transform = `translate(${s[0].toFixed(1)}px,${s[1].toFixed(1)}px) translate(-50%,-100%)`;
    }
  }

  /* ---------- interaction ---------- */
  let drag = null;
  canvas.style.touchAction = 'pan-y';
  canvas.addEventListener('pointerdown', e => { drag = { x: e.clientX, y: e.clientY, az: but.az, el: but.el, d: 0, souris: e.pointerType === 'mouse' }; try { canvas.setPointerCapture(e.pointerId); } catch (_) {} });
  canvas.addEventListener('pointermove', e => {
    if (!drag) return; const dx = e.clientX - drag.x, dy = e.clientY - drag.y; drag.d = Math.max(drag.d, Math.hypot(dx, dy));
    if (drag.d > 5) { libre = true; but.az = drag.az - dx * 0.0065; if (drag.souris) but.el = Math.min(1.05, Math.max(0.05, drag.el + dy * 0.005)); }
  });
  const fin = e => {
    if (!drag) return; const clic = drag.d <= 5; drag = null;
    if (clic && mvp) {
      const r = canvas.getBoundingClientRect(), x = e.clientX - r.left, y = e.clientY - r.top; let best = -1, bd = 46;
      puits.forEach((p, i) => { for (let s = 0; s <= 10; s++) { const c = projeter([p.x, p.fond + (p.y0 + 2.4 - p.fond) * s / 10, p.z]); if (c) { const d = Math.hypot(c[0] - x, c[1] - y); if (d < bd) { bd = d; best = i; } } } });
      if (best >= 0 && opts.onSelect) opts.onSelect(best);
    }
  };
  canvas.addEventListener('pointerup', fin); canvas.addEventListener('pointercancel', () => { drag = null; });
  if (window.IntersectionObserver) new IntersectionObserver(es => { visible = es[0].isIntersecting; }).observe(canvas);
  window.addEventListener('resize', resize);
  resize(); requestAnimationFrame(frame);

  return {
    puits, resize,
    etat(e) { etat = e; },
    etiquettes(l) { labels = l; },
    choisir(i) { sel = i; cadrage(); },
    plonger(on) { mode = on ? 'puits' : 'site'; if (on) libre = true; cadrage(); },
    zoom(f) { but.dist = Math.min(80, Math.max(5, but.dist * f)); },
    get mode() { return mode; },
    arreter() { mort = true; },
  };
}
