/* Cœur du jumeau : modèle ML embarqué, domaine de validité, moteur nodal, simulation Avec / Sans.
   Aucune dépendance au DOM : testé sous Node contre les prédictions Python. */
const Core = (() => {
  let D, W;                       // données exportées par le notebook, liste des puits
  const F = ['Freq', 'Choke', 'FLP_psig', 'Pi_psia', 'Pd_psia', 'DPp', 'Rate', 'BSW', 'Q2'];
  const nan = v => v === null || v === undefined || Number.isNaN(v);

  function init(data) { D = data; W = data.modele.puits; return api; }

  /* ---------- modèle : ½ ridge par puits + ½ réseau de neurones (3 graines) ---------- */
  function vec(x) { return [x.Freq, x.Choke, x.FLP_psig, x.Pi_psia, x.Pd_psia, x.DPp, x.Rate, x.BSW, nan(x.Rate) ? NaN : (x.Rate / 1000) ** 2]; }
  function ridge(w, v) {
    const m = D.modele.ridge[w], n = v.length; let y = m.b;
    for (let i = 0; i < n; i++) y += m.coef[i] * ((nan(v[i]) ? m.med[i] : v[i]) - m.mean[i]) / m.scale[i];
    for (let j = 0; j < m.ind.length; j++) y += m.coef[n + j] * ((nan(v[m.ind[j]]) ? 1 : 0) - m.mean[n + j]) / m.scale[n + j];
    return y;
  }
  function mlp(w, v) {
    const m = D.modele.mlp, wi = W.indexOf(w), raw = v.concat(W.map((_, i) => (i === wi ? 1 : 0))), n = raw.length;
    const z = new Float64Array(n + m.ind.length);
    for (let i = 0; i < n; i++) z[i] = ((nan(raw[i]) ? m.med[i] : raw[i]) - m.mean[i]) / m.scale[i];
    for (let j = 0; j < m.ind.length; j++) z[n + j] = ((nan(raw[m.ind[j]]) ? 1 : 0) - m.mean[n + j]) / m.scale[n + j];
    let s = 0;
    for (const net of m.nets) {
      let a = z;
      for (let l = 0; l < net.W.length; l++) {
        const Wl = net.W[l], bl = net.b[l], out = new Float64Array(Wl.length), last = l === net.W.length - 1;
        for (let j = 0; j < Wl.length; j++) {
          let t = bl[j]; const row = Wl[j];
          for (let i = 0; i < row.length; i++) t += row[i] * a[i];
          out[j] = last || t > 0 ? t : 0;
        }
        a = out;
      }
      s += a[0];
    }
    return (s / m.nets.length) * m.ys + m.ym;
  }
  function predict(w, x) { const v = vec(x); return 0.5 * ridge(w, v) + 0.5 * mlp(w, v); }

  /* ---------- domaine de validité : distance aux 5 plus proches voisins d'entraînement ---------- */
  function domain(w, x) {
    const r = D.domaine.ref[w], f = D.domaine.feats, n = f.length, z = new Float64Array(n), best = [1e9, 1e9, 1e9, 1e9, 1e9];
    for (let i = 0; i < n; i++) z[i] = nan(x[f[i]]) ? 0 : (x[f[i]] - r.med[i]) / r.ect[i];
    for (const p of r.X) {
      let d = 0; for (let i = 0; i < n; i++) { const e = z[i] - p[i]; d += e * e; }
      d = Math.sqrt(d / n);
      if (d < best[4]) { best[4] = d; best.sort((a, b) => a - b); }
    }
    return (best[0] + best[1] + best[2] + best[3] + best[4]) / 5;
  }
  function domainClass(s) { return s > D.domaine.hors ? 2 : s > D.domaine.limite ? 1 : 0; }

  /* ---------- moteur nodal au nœud « tête de puits », ancré sur un jour réel du jeu de test ---------- */
  function nodal(w, f1, S1, flp1, bsw1, kx = 0) {
    const e = D.ancres[w], p = D.physique[w];
    const f0 = e.Freq, S0 = e.Choke, Q0 = e.Rate, DP0 = e.DPp, perte0 = e.Pd_psia - e.whp, duse0 = Math.max(e.whp - e.FLP_psig, 3);
    const hc0 = DP0 / (f0 / 50) ** 2, fc0 = Q0 / (f0 / 50) / 1000, c = Math.min(Math.max(p.c_pompe, 0.10 * hc0 / fc0 ** 2), 0.5 * hc0 / fc0 ** 2);
    const dbsw = nan(bsw1) ? 0 : bsw1 - e.BSW;
    const etat = Q => {
      const DPp = Math.max(hc0 - c * ((Q / (f1 / 50) / 1000) ** 2 - fc0 ** 2), 0) * (f1 / 50) ** 2;
      const Pi = e.Pi_psia - (Q - Q0) / p.J, Pd = Pi + DPp;
      const perte = perte0 + p.b_bsw * dbsw + (p.k_frot + kx) * (Q / 1000) ** 2 - p.k_frot * (Q0 / 1000) ** 2;
      return { Rate: Q, DPp, Pi_psia: Pi, Pd_psia: Pd, WHP: Pd - perte, perte, duse: Pd - perte - flp1 };
    };
    const g = Q => etat(Q).WHP - (flp1 + duse0 * (Q / Q0) ** 2 * (S0 / S1) ** 4);
    let a = 0.15 * Q0, b = 3.2 * Q0, ga = g(a), gb = g(b);
    if (!(ga > 0 && gb < 0)) return null;
    for (let i = 0; i < 48; i++) { const m = 0.5 * (a + b), gm = g(m); if (gm > 0) a = m; else b = m; }
    return etat(0.5 * (a + b));
  }

  /* ---------- simulation ---------- */
  function rng(seed) { let a = seed >>> 0; return () => { a |= 0; a = (a + 0x6D2B79F5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
  function gauss(r) { let u = 0, v = 0; while (u === 0) u = r(); v = r(); return Math.sqrt(-2 * Math.log(u)) * Math.cos(2 * Math.PI * v); }
  const median = a => { const s = a.slice().sort((x, y) => x - y), n = s.length; return n % 2 ? s[(n - 1) / 2] : 0.5 * (s[n / 2 - 1] + s[n / 2]); };

  const DEFAUT = { H: 180, pre: 30, seed: 11, T_B: 14, T_A: 42, h_test: 4, d_act: 3, t_trip: 1, h_clean: 12, prix: 70, scen: [], cons: [] };

  function psh(w) { const e = D.ancres[w]; return e.whp + Math.max(90, 0.3 * e.whp); }

  function simulate(cfg0) {
    const cfg = Object.assign({}, DEFAUT, cfg0), H = cfg.H, pre = cfg.pre, N = H + pre, r0 = rng(cfg.seed);
    const out = { cfg, H, puits: {}, journal: [], site: { A: new Float64Array(H), B: new Float64Array(H), gTest: new Float64Array(H), gTrip: new Float64Array(H), gDet: new Float64Array(H) } };
    const log = (jour, w, monde, type, texte) => { if (jour >= 0) out.journal.push({ jour, w, monde, type, texte }); };
    W.forEach((w, wi) => {
      const e = D.ancres[w], rr = rng(cfg.seed * 97 + wi * 13 + 5);
      // entrées exogènes communes aux deux mondes : bruit de ligne, erreur réelle du modèle (résidus hors échantillon)
      const pool = []; D.residus[w].res.forEach((v, i) => { if (!nan(v) && D.residus[w].stable[i]) pool.push(v); });
      const off = Math.floor(rr() * pool.length), eta = new Float64Array(N), nf = new Float64Array(N);
      const sf = 1.58 * D.bruit_flp[w]; let n = 0;
      for (let t = 0; t < N; t++) { eta[t] = pool[(off + t) % pool.length]; n = 0.8 * n + 0.6 * sf * gauss(rr); nf[t] = n; }
      const eta0 = median(Array.from(eta.slice(0, 14)));           // le modèle est ancré à la mise en service
      const b0 = e.whp - predict(w, e), seuil = D.detecteur.seuils[w], lam = D.detecteur.lam, PSH = psh(w);
      const scen = cfg.scen.filter(s => s.w === w), cons = cfg.cons.filter(c => c.w === w).sort((a, b) => a.jour - b.jour);
      const mk = () => ({ f: new Float32Array(H), S: new Float32Array(H), flp: new Float32Array(H), pi: new Float32Array(H), dp: new Float32Array(H), pd: new Float32Array(H),
        whp: new Float32Array(H), mes: new Float32Array(H), virt: new Float32Array(H), res: new Float32Array(H), z: new Float32Array(H), q: new Float32Array(H), bsw: new Float32Array(H),
        huile: new Float32Array(H), pot: new Float32Array(H), etat: new Uint8Array(H), alerte: new Uint8Array(H), dom: new Float32Array(H), qtest: new Float32Array(H), bswtest: new Float32Array(H),
        lTest: new Float32Array(H), lTrip: new Float32Array(H), tests: 0, alertes: 0, arrets: 0 });
      const res = { A: mk(), B: mk(), PSH, seuil, q80: D.intervalles[w].q80 };
      for (const monde of ['A', 'B']) {
        const o = res[monde], avec = monde === 'A', Tt = avec ? cfg.T_A : cfg.T_B;
        let f = e.Freq, S = e.Choke, qtest = e.Rate, bswtest = e.BSW, prochain = -pre + 3 + wi * 3, arretJusqua = -1e9, ci = 0, dernierChgt = -1e9;
        const fautes = scen.map(s => Object.assign({ fin: 1e9 }, s)), actions = [];
        let buf = [], z = 0, suite = 0, enquete = false;
        for (let t = -pre; t < H; t++) {
          const k = t + pre;
          while (ci < cons.length && cons[ci].jour <= t) { f = cons[ci].f; S = cons[ci].S; dernierChgt = t; buf = []; z = 0; suite = 0; ci++; if (avec) log(t, w, 'AB', 'consigne', `Consigne appliquée : ${f.toFixed(1)} Hz, duse ${S.toFixed(0)}`); }
          // défauts actifs
          let kx = 0, g = 0, bsw = e.BSW;
          for (const s of fautes) {
            if (t < s.jour) continue; const dt = Math.min(t, s.fin) - s.jour;
            if (s.type === 'depots' && t < s.fin) kx += (s.vitesse * dt) / (e.Rate / 1000) ** 2;
            if (s.type === 'derive' && t < s.fin) g += s.vitesse * dt;
            if (s.type === 'eau') bsw += s.delta * Math.min(1, (t - s.jour) / s.tau);
          }
          const flp = e.FLP_psig + nf[k];
          const st = nodal(w, f, S, flp, bsw, kx) || nodal(w, e.Freq, e.Choke, e.FLP_psig, e.BSW, 0);
          // actions planifiées (nettoyage, recalibrage)
          let fracTest = 0, fracNet = 0;
          for (const a of actions) if (a.jour === t && !a.fait && a.type !== 'essai') {
            a.fait = true;
            if (a.type === 'nettoyage') { fautes.forEach(s => { if (s.type === 'depots' && s.fin > t) s.fin = t; }); fracNet = cfg.h_clean / 24; buf = []; z = 0; suite = 0; enquete = false; log(t, w, monde, 'action', 'Nettoyage du tubing : pertes de charge revenues à la normale'); }
            if (a.type === 'recal') {
              const reel = fautes.some(s => s.type === 'derive' && s.fin > t); fautes.forEach(s => { if (s.type === 'derive' && s.fin > t) s.fin = t; });
              if (reel) { buf = []; z = 0; suite = 0; enquete = false; log(t, w, monde, 'action', 'Capteur WHP recalibré : il dérivait, corrigé sans arrêter le puits'); }
              else if (Math.abs(z) > seuil) { actions.push({ jour: t + 7, type: 'essai', suivi: true }); log(t, w, monde, 'action', 'Capteur WHP conforme, l’écart persiste : essai de contrôle dans 7 jours'); }
              else { buf = []; z = 0; suite = 0; enquete = false; log(t, w, monde, 'action', 'Capteur WHP conforme, l’écart s’est résorbé : alerte close'); }
            }
            if (a.type === 'maj') { buf = []; z = 0; suite = 0; enquete = false; }
          }
          const enArret = t < arretJusqua;
          // essai de puits : calendrier, ou déclenché par une alerte
          let essai = false;
          if (!enArret && (t >= prochain || actions.some(a => a.type === 'essai' && a.jour === t && !a.fait))) {
            essai = true;
            const sain = nodal(w, f, S, flp, bswtest, 0) || st, dQ = (st.Rate - sain.Rate) / sain.Rate, dB = bsw - bswtest, declenche = t < prochain;
            const suivi = actions.some(a => a.type === 'essai' && a.jour === t && a.suivi);
            actions.forEach(a => { if (a.type === 'essai' && a.jour === t) a.fait = true; });
            if (t >= prochain) prochain = t + Tt; else prochain = Math.max(prochain, t + Math.round(Tt / 2));
            fracTest = cfg.h_test / 24; o.tests += t >= 0 ? 1 : 0;
            if (dB >= 3) { log(t, w, monde, 'diag', `Essai${declenche ? ' déclenché par l’alerte' : ' programmé'} : BSW ${bswtest.toFixed(0)} → ${bsw.toFixed(0)} %, percée d’eau confirmée`); actions.push({ jour: t + 1, type: 'maj' }); }
            else if (dQ <= -0.03) { log(t, w, monde, 'diag', `Essai${declenche ? ' déclenché par l’alerte' : ' programmé'} : débit ${(100 * dQ).toFixed(0)} % sous l’attendu, dépôts dans le tubing`); if (!actions.some(a => a.type === 'nettoyage' && !a.fait)) actions.push({ jour: t + cfg.d_act, type: 'nettoyage' }); }
            else if (declenche && suivi) { log(t, w, monde, 'diag', 'Essai de contrôle : débit et BSW toujours conformes, alerte close'); actions.push({ jour: t + 1, type: 'maj' }); }
            else if (declenche) { log(t, w, monde, 'diag', 'Essai déclenché par l’alerte : débit et BSW conformes, on vérifie le capteur'); actions.push({ jour: t + cfg.d_act, type: 'recal' }); }
            qtest = st.Rate; bswtest = bsw;
          }
          // mesure, capteur virtuel, résidu
          const x = { Freq: f, Choke: S, FLP_psig: flp, Pi_psia: st.Pi_psia, Pd_psia: st.Pd_psia, DPp: st.DPp, Rate: qtest, BSW: bswtest };
          const mod = predict(w, x) + b0;
          const vrai = predict(w, Object.assign({}, x, { Rate: st.Rate, BSW: bsw })) + b0 - kx * (st.Rate / 1000) ** 2;   // colonne réelle : modèle sur l'état vrai, moins les dépôts
          st.WHP = vrai;
          let mes = vrai + (eta[k] - eta0) + g, etat = 0;
          // déclenchement de sécurité sur pression haute mesurée
          if (!enArret && mes > PSH) {
            arretJusqua = t + cfg.t_trip; o.arrets += t >= 0 ? 1 : 0; fautes.forEach(s => { if (s.type === 'derive' && s.fin > t) s.fin = t + cfg.t_trip; });
            log(t, w, monde, 'arret', `Déclenchement pression haute (${mes.toFixed(0)} psi lus pour ${st.WHP.toFixed(0)} réels) : puits arrêté`); buf = []; z = 0; suite = 0; enquete = false;
          }
          const arret = t < arretJusqua, fracArret = arret ? Math.min(1, arretJusqua - t) : 0;
          if (arret) etat = 2; else if (fracNet) etat = 3; else if (essai) etat = 1;
          // détecteur (monde Avec uniquement)
          const stable = !arret && t - dernierChgt >= 2 && !fracNet;
          const r = mes - mod; let base = NaN, al = 0;
          const ref = buf.slice(Math.max(0, buf.length - 21), Math.max(0, buf.length - 6)).filter(v => !nan(v));
          if (ref.length >= 7) base = median(ref);
          if (stable && !nan(base)) { z = lam * (r - base) + (1 - lam) * z; suite = Math.abs(z) > seuil ? suite + 1 : 0; }
          if (avec && t >= 0 && suite >= 2 && !enquete && stable) {
            al = 1; enquete = true; o.alertes += t >= 0 ? 1 : 0; actions.push({ jour: t + 1, type: 'essai' });
            log(t, w, 'A', 'alerte', `Alerte : WHP mesurée ${z > 0 ? 'au-dessus' : 'en dessous'} de l’attendu de ${Math.abs(z).toFixed(0)} psi (seuil ${seuil.toFixed(0)})`);
          }
          buf.push(stable ? r : NaN);
          if (t >= 0) {
            const up = Math.max(0, 1 - fracArret - fracTest - fracNet), pot = st.Rate * (1 - bsw / 100);
            o.f[t] = f; o.S[t] = S; o.flp[t] = flp; o.pi[t] = st.Pi_psia; o.dp[t] = st.DPp; o.pd[t] = st.Pd_psia; o.whp[t] = arret ? NaN : st.WHP; o.mes[t] = arret ? NaN : mes;
            o.virt[t] = mod + (nan(base) ? 0 : base); o.res[t] = arret ? NaN : r - (nan(base) ? 0 : base); o.z[t] = z; o.q[t] = arret ? 0 : st.Rate; o.bsw[t] = bsw; o.huile[t] = pot * up; o.pot[t] = pot;
            o.etat[t] = etat; o.alerte[t] = al; o.qtest[t] = qtest; o.bswtest[t] = bswtest; o.dom[t] = avec ? domain(w, x) : 0;
            o.lTest[t] = pot * fracTest; o.lTrip[t] = pot * fracArret;
          }
        }
        o.fautes = fautes;
      }
      out.puits[w] = res;
      for (let t = 0; t < H; t++) {
        out.site.A[t] += res.A.huile[t]; out.site.B[t] += res.B.huile[t];
        out.site.gTest[t] += res.B.lTest[t] - res.A.lTest[t]; out.site.gTrip[t] += res.B.lTrip[t] - res.A.lTrip[t];
      }
    });
    const s = out.site; s.cumA = new Float64Array(H); s.cumB = new Float64Array(H); s.cTest = new Float64Array(H); s.cTrip = new Float64Array(H); s.cDet = new Float64Array(H);
    let a = 0, b = 0, ct = 0, cp = 0;
    for (let t = 0; t < H; t++) { a += s.A[t]; b += s.B[t]; ct += s.gTest[t]; cp += s.gTrip[t]; s.cumA[t] = a; s.cumB[t] = b; s.cTest[t] = ct; s.cTrip[t] = cp; s.cDet[t] = a - b - ct - cp; }
    out.journal.sort((x, y) => x.jour - y.jour);
    return out;
  }

  function apercu(w, f, S, flp, bswVrai, qtest, bswtest, kx = 0) {
    const e = D.ancres[w], st = nodal(w, f, S, flp, bswVrai, kx); if (!st) return null;
    const b0 = e.whp - predict(w, e), x = { Freq: f, Choke: S, FLP_psig: flp, Pi_psia: st.Pi_psia, Pd_psia: st.Pd_psia, DPp: st.DPp, Rate: qtest, BSW: bswtest };
    return Object.assign({ physique: st.WHP, modele: predict(w, x) + b0, dom: domain(w, x), huile: st.Rate * (1 - bswVrai / 100) }, st);
  }
  const api = { init, apercu, predict, domain, domainClass, nodal, simulate, psh, DEFAUT, get data() { return D; }, get puits() { return W; }, F };
  return api;
})();
if (typeof module !== 'undefined') module.exports = Core;
