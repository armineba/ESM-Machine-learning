// film_ml.js : la partie « méthode » du film. Regroupements et leurs raisons, entrées, façon de juger, réglages, quinze modèles,
// comparaison regroupement par regroupement, modèle retenu. Tous les chiffres viennent de donnees.py (DONNEES.methode).
'use strict';
const ME = D.methode, GC = { A: '#5eead4', B: '#c4b5fd', C: '#bef264' }, GN = { A: 'W01', B: 'W02, W03, W05', C: 'W04' }, GRP = { W01: 'A', W02: 'B', W03: 'B', W05: 'B', W04: 'C' };
const ENT = { Pi_FLP: 'Pi − FLP', BSW: 'Part d’eau (BSW)', Choke: 'Ouverture de la duse', Freq: 'Fréquence de la pompe', Rate: 'Débit', dP_ligne: 'Pd − FLP', DPp: 'Pd − Pi' };
const CIBLE = { A: 'WHP − FLP', B: 'Pd − WHP', C: 'Pd − WHP' }, pcg = (v, g) => v / ME.groupes[g].ref * 100, psig = (v, g) => psi(v, pcg(v, g));
const REF4 = (D.puits.W02.whp + D.puits.W03.whp + D.puits.W04.whp + D.puits.W05.whp) / 4, psi4 = v => psi(v, v / REF4 * 100);
// image fixe en fond, avec un lent zoom ; sombre : part de lumière gardée derrière un grand panneau
const fixe = (cle, dur, cam, sombre) => u => Object.assign({}, cam, { sous: 8, fige: 'ml-' + cle, zoomP: cam.cible, zoomS: 1 + .06 * e3(u / dur), sombre });
const large = (num, titre, corps) => `<div class="pan large">${bandeau(num, titre)}${corps}</div>`;

// ---------------------------------------------------------------- comparaison des quinze modèles d'un regroupement
function comparaison(g, dur, cam, notes, legende) {
  const G = ME.groupes[g], rangs = G.modeles.map(m => ({ nom: ME.noms[m.cle][0], test: m.test, stricte: m.stricte, huber: m.cle === 'huber' })).concat([{ nom: 'Sans modèle (constante)', test: G.constante.test, stricte: G.constante.stricte, repere: true }]);
  const xmax = Math.ceil(Math.max(...rangs.map(r => Math.max(r.test, r.stricte))) / 10) * 10, grad = []; for (let v = 0; v <= xmax; v += 10) grad.push(v);
  const lignes = rangs.map((r, k) => `<div class="lig${r.huber ? ' retenu' : ''}${r.repere ? ' repere' : ''}" data-k="${k}"><em>${r.nom}</em><div class="piste"><i class="trait" data-a="${Math.min(r.test, r.stricte) / xmax}" data-b="${Math.max(r.test, r.stricte) / xmax}"></i><i class="connu" data-x="${r.test / xmax}"></i><i class="venir" data-x="${r.stricte / xmax}"></i></div><span>${psig(r.stricte, g)}</span></div>`).join('');
  const axe = `<div class="lig axe"><em></em><div class="piste">${grad.map(v => `<b style="left:${v / xmax * 100}%">${v}</b>`).join('')}</div><span>psi d’erreur</span></div>`;
  return {
    id: 'comp' + g, dur, chap: 'Comparaison : ' + GN[g], leg: [[.8, dur - .4, legende]],
    html: large('Quinze modèles comparés', `${GN[g]} : qui tient quand le puits change ?`, `<div class="compare"><div class="graphe"><p class="cle"><i class="connu"></i>régime connu (test)<i class="venir"></i>régime à venir (marche avant stricte)<span>à venir</span></p>${lignes}${axe}</div><ul class="etapes notes" style="--g:${GC[g]}">${notes.map((n, k) => `<li data-t="${3.2 + k * 1.5},${dur}">${n}</li>`).join('')}</ul></div>`),
    vue: fixe('comp' + g, dur, cam, .34),
    maj(u, sec) {
      sec.querySelectorAll('.lig[data-k]').forEach(l => {
        const k = +l.dataset.k, a = e3((u - .7 - .09 * k) / .9); l.style.opacity = sat((u - .5 - .09 * k) / .4);
        l.querySelectorAll('.connu, .venir').forEach(p => p.style.left = (+p.dataset.x * a * 100) + '%');
        const t = l.querySelector('.trait'); t.style.left = (+t.dataset.a * a * 100) + '%'; t.style.width = ((+t.dataset.b - +t.dataset.a) * a * 100) + '%';
      });
    },
  };
}
const meilleur = g => { const m = ME.groupes[g].modeles.slice().sort((a, b) => a.test - b.test)[0]; return [ME.noms[m.cle][0], m.test]; }, hub = g => ME.groupes[g].modeles.find(m => m.cle === 'huber');
const article = n => n === 'Extra-Trees' ? n : (/^[AEIOUÉ]/i.test(n) ? 'l’' : /^(Régression|Forêt)/.test(n) ? 'la ' : 'le ') + n[0].toLowerCase() + n.slice(1);

// ---------------------------------------------------------------- les plans
const famille = (cle, titre) => `<div class="fam"><h3>${titre}</h3>${Object.entries(ME.noms).filter(([, v]) => v[1] === cle).map(([m, v], k) => `<span class="${m === 'huber' ? 'retenu' : ''}">${v[0]}</span>`).join('')}</div>`;
const grilleB = (() => {                           // essais de Huber sur B : seuil (epsilon) en lignes, frein (alpha) en colonnes
  const E = ME.groupes.B.grille.map(e => { const m = e.reglages.match(/epsilon: ([\d.]+), alpha: ([\d.]+)/); return { eps: +m[1], al: +m[2], mae: e.mae, retenu: e.retenu }; }), eps = [...new Set(E.map(e => e.eps))], al = [...new Set(E.map(e => e.al))], mx = Math.max(...E.map(e => e.mae)), mn = Math.min(...E.map(e => e.mae));
  return `<table class="grille"><tr><th></th>${al.map(a => `<th>frein ${String(a).replace('.', ',')}</th>`).join('')}</tr>` + eps.map(e => `<tr><th>seuil ${fr(e, e % 1 ? 2 : 1)}</th>${al.map(a => { const c = E.find(x => x.eps === e && x.al === a); return `<td class="${c.retenu ? 'retenu' : ''}" style="--f:${(.10 + .5 * (c.mae - mn) / (mx - mn)).toFixed(2)}"><b>${fr(c.mae, 2)} psi</b><span>(${fr(pcg(c.mae, 'B'))} %)${c.retenu ? ' retenu' : ''}</span></td>`; }).join('')}</tr>`).join('') + '</table>';
})();
const retenus = 'ABC'.split('').map(g => { const m = ME.groupes[g].grille.find(e => e.retenu).reglages.match(/epsilon: ([\d.]+), alpha: ([\d.]+)/); return `${GN[g]} : seuil ${m[1].replace('.', ',')}, frein ${m[2].replace('.', ',')}`; }).join(' ; ');
const W1 = REP.W01.base, RG = ME.regroupement;
const PLANS_ML = [
  { id: 'groupes', dur: 13, chap: 'Méthode : regrouper les puits', leg: [[.8, 12.6, 'Trois regroupements, décidés sur des essais chiffrés. Un modèle par regroupement.']],
    html: `<p class="chapo" data-t="0.7,12.6">Pour comparer les puits, une grandeur physique : la colonne de fluide, <b>Pd − WHP</b></p>` + NOMS.map((n, k) => `<div class="tag grp${k % 2 ? ' h2' : ''}" style="--g:${GC[GRP[n]]}" data-n="${n}" data-t="${1.4 + k * .3},12.6"><b>${n}</b><span>regroupement ${GRP[n]}</span><i></i></div>`).join('') +
      `<div class="bande"><div class="carte" style="--g:${GC.A}" data-t="2.6,12.6"><h3>A : W01 seul</h3><p>Sa jauge de refoulement (Pd) est en panne depuis octobre 1991. Le modèle prédit la chute de pression à la duse : <b>WHP − FLP</b>.</p></div>
       <div class="carte" style="--g:${GC.B}" data-t="5.2,12.6"><h3>B : W02, W03 et W05 ensemble</h3><p>Le modèle prédit la perte de charge dans la colonne : <b>Pd − WHP</b>. Les regrouper ne coûte rien de mesurable : moins de ${psi4(1).replace('1,0', '1')} d’écart avec un modèle par puits.</p></div>
       <div class="carte" style="--g:${GC.C}" data-t="7.8,12.6"><h3>C : W04 à part</h3><p>Même cible, avec la fréquence et le débit en plus. Le fondre avec les trois autres ferait passer l’erreur d’un modèle linéaire d’essai de ${psi4(RG.retenu)} à ${psi4(RG.un_seul)}.</p></div></div>`,
    vue: fixe('groupes', 13, { pos: [0, 92, 318], cible: [0, 0, 112], fov: 42, h: .3, centre: CENTRE, rayon: 280 }, 1),
    maj(u, sec, vu) { epingles(sec, {}, vu); } },
  { id: 'entrees', dur: 12, chap: 'Méthode : les entrées', leg: [[.8, 11.6, 'Cinq, cinq et sept entrées : la chaîne hydraulique du puits, rien d’autre.']],
    html: large('Les entrées de chaque modèle', 'Peu d’entrées, toutes physiques', `<div class="cols3">` + 'ABC'.split('').map((g, k) => { const G = ME.groupes[g], n = G.n; return `<div class="col" style="--g:${GC[g]}" data-t="${1.0 + k * 1.3},12"><p class="gn"><b>${g}</b>${GN[g]}</p><p class="gros">${G.entrees.length}<span>entrées</span></p><p class="puces">${G.entrees.map(e => `<span>${ENT[e]}</span>`).join('')}</p><p class="cible">Le modèle prédit <b>${CIBLE[g]}</b></p><p class="eff">${mil(n.train + n.val + n.test)} journées : ${mil(n.train)} pour apprendre, ${n.val} pour régler, ${n.test} pour le test</p></div>`; }).join('') +
      `</div><p class="pied" data-t="5.6,12">Les pressions entrent par leurs différences : le décalage propre à chaque puits s’annule.</p><p class="pied" data-t="7.0,12">Sur ${mil(ME.lignes)} lignes brutes, ${mil(ME.gardees)} journées gardées (${fr(ME.gardees / ME.lignes * 100)} %). Arrêts de pompe, veilles et lendemains d’arrêt, mesures aberrantes sont écartés.</p>`),
    vue: fixe('entrees', 12, { pos: add(O5, [5.4, 2.1, 7.0]), cible: add(O5, [0, 2.55, 0]), fov: 36, focus: 4, ouv: 3, h: .3, centre: O5, rayon: 26 }, .36) },
  { id: 'jugement', dur: 11, chap: 'Méthode : juger sans tricher', leg: [[.8, 10.6, 'Un modèle peut briller sur des journées qui ressemblent à celles qu’il a apprises. La marche avant le juge sur la suite.']],
    html: large('Comment chaque modèle est noté', 'Deux notes par modèle', `<div class="deux"><div data-t="1.0,11"><h3>Régime connu</h3><div class="frise">${Array.from({ length: 6 }, () => '<i class="ap"></i><i class="va"></i><i class="te"></i>').join('')}</div><p class="cle2"><i class="ap"></i>apprendre, 70 %<i class="va"></i>régler, 15 %<i class="te"></i>test, 15 %</p><p>Par fenêtres de 200 jours. Le test n’est lu qu’une fois, à la fin : il dit ce que vaut le modèle dans les régimes qu’il connaît.</p></div>
      <div data-t="4.2,11"><h3>Régime à venir : la marche avant stricte</h3><div class="tours">${[0, 1, 2, 3].map(k => `<div class="tour" data-k="${k}"><i class="passe" style="width:${22 + k * 17}%"></i><i class="suite"></i><span>tour ${k + 1}</span></div>`).join('')}</div><p class="cle2"><i class="ap"></i>passé : apprendre et régler<i class="te"></i>200 jours suivants : prédire</p><p>À chaque tour, tout est refait avec le passé seul, réglages compris. C’est la note annoncée : ${mil(ME.groupes.A.predites)} journées prédites ainsi sur W01, ${mil(ME.groupes.B.predites)} sur W02, W03 et W05, ${mil(ME.groupes.C.predites)} sur W04.</p></div></div>`),
    vue: fixe('jugement', 11, { pos: add(O3, [6.5, 1.2, 8.5]), cible: add(O3, [0, 12, -1.5]), fov: 52, h: .55, centre: O3, rayon: 34 }, .34),
    maj(u, sec) { sec.querySelectorAll('.tour').forEach(t => { const a = sat((u - 5.0 - .8 * +t.dataset.k) / .6); t.style.opacity = a; t.querySelector('.suite').style.opacity = sat((u - 5.4 - .8 * +t.dataset.k) / .5); }); } },
  { id: 'reglages', dur: 12, chap: 'Méthode : les réglages', leg: [[.8, 11.6, `Refaite à chaque tour avec le passé seul, la recherche retombe sur un réglage voisin : ${psig(hub('B').ordinaire, 'B')} devient ${psig(hub('B').stricte, 'B')}.`]],
    html: large('Les hyperparamètres', 'Des réglages choisis par grille', `<div class="regl"><ul class="etapes"><li data-t="1.0,12">Une grille de valeurs par modèle, toutes les combinaisons essayées</li><li data-t="2.2,12">${ME.essais} essais par regroupement pour les quinze modèles</li><li data-t="3.4,12">Chaque essai apprend sur les journées d’apprentissage et est noté sur la validation</li><li data-t="4.6,12">Le meilleur est gardé. Le test n’est lu qu’ensuite, une seule fois</li></ul>
      <div data-t="5.6,12"><p class="soustitre">Exemple : les six essais de Huber sur W02, W03 et W05, erreur en validation</p>${grilleB}<p class="pied">Le seuil ne change presque rien, le frein compte.</p><p class="pied">Retenus : ${retenus}.</p></div></div>`),
    vue: fixe('reglages', 12, { pos: [36, 7, 126], cible: [-10, 3.5, 150], fov: 44, h: .5, centre: [0, 0, 145], rayon: 60 }, .34) },
  { id: 'modeles', dur: 9, chap: 'Méthode : quinze modèles', leg: [[.8, 8.6, 'Chaque modèle est essayé seul, sur les mêmes journées, avec le même protocole.']],
    html: large('Les candidats', 'Quinze modèles, du plus simple au plus souple', `<div class="familles">${famille('linéaire', 'Linéaires')}${famille('voisinage', 'Voisinage et noyaux')}${famille('arbres', 'Arbres')}${famille('réseau', 'Réseau de neurones')}${famille('repère', 'Repères sans modèle')}</div>`),
    vue: fixe('modeles', 9, { pos: [-270, 44, 160], cible: [-20, 8, 0], fov: 40, h: .62, centre: CENTRE, rayon: 280 }, .36),
    maj(u, sec) { sec.querySelectorAll('.fam').forEach((f, i) => { f.style.opacity = sat((u - .8 - i * .7) / .5); f.querySelectorAll('span').forEach((s, k) => s.style.opacity = sat((u - 1.1 - i * .7 - k * .16) / .4)); }); } },
  comparaison('A', 9, { pos: add(W1, [8.2, 1.4, 7.2]), cible: add(W1, [0, 7, -1.5]), fov: 48, h: .45, centre: W1, rayon: 34 },
    [`En régime connu, le plus précis est ${article(meilleur('A')[0])} : ${psig(meilleur('A')[1], 'A')}.`, `En régime à venir, Huber arrive en tête : ${psig(hub('A').stricte, 'A')}.`, `Mais sans modèle, on fait ${psig(ME.groupes.A.constante.stricte, 'A')}. Sur W01, aucun modèle n’apporte vraiment.`],
    'W01 : en régime à venir, les quinze modèles se tiennent, et le repère sans modèle aussi.'),
  comparaison('B', 9, { pos: add(O3, [-7.8, 1.5, 7.6]), cible: add(O3, [0, 7, -1.5]), fov: 48, h: .5, centre: O3, rayon: 34 },
    [`En régime connu, le plus précis est ${article(meilleur('B')[0])} : ${psig(meilleur('B')[1], 'B')}.`, `En régime à venir, Huber arrive en tête : ${psig(hub('B').stricte, 'B')}, contre ${psig(ME.groupes.B.constante.stricte, 'B')} sans modèle.`, 'Les modèles souples perdent leur avance dès que le puits change de régime.'],
    'W02, W03, W05 : Huber est celui qui tient le mieux quand le régime change.'),
  comparaison('C', 9, { pos: add(O4, [8.0, 1.5, 7.4]), cible: add(O4, [0, 7, -1.5]), fov: 48, h: .55, centre: O4, rayon: 34 },
    [`En régime connu, le plus précis est ${article(meilleur('C')[0])} : ${psig(meilleur('C')[1], 'C')}.`, `En régime à venir, Huber arrive en tête : ${psig(hub('C').stricte, 'C')}, contre ${psig(ME.groupes.C.constante.stricte, 'C')} sans modèle.`, 'Même constat que sur les autres puits : les modèles linéaires tiennent mieux la distance.'],
    'W04 : même classement, les modèles linéaires devant.'),
  { id: 'retenu', dur: 10, chap: 'Le modèle retenu', leg: [[.8, 9.6, 'Un modèle linéaire par regroupement, sans empilement, noté sur des journées jamais vues.']],
    html: `<div class="pan" style="height:auto;top:230px">${bandeau('Le modèle retenu', 'Huber, un modèle linéaire robuste')}<ul class="etapes"><li data-t="0.9,10">Premier en régime à venir sur les trois regroupements</li><li data-t="1.8,10">Linéaire : chaque entrée a un poids qu’on peut lire</li><li data-t="2.7,10">Robuste : une mesure aberrante pèse peu</li></ul>
      <p class="soustitre" data-t="3.8,10">Erreur moyenne sur la pression de tête, régime à venir</p><div class="barres" data-t="3.8,10">` + 'ABC'.split('').map((g, k) => { const c = ME.groupes[g].constante.stricte; return `<div class="rang"><em>${GN[g]}</em><div><i class="b1" data-k="${k}" data-w="${D.modele[g].mae / 60.4}"></i><span>${psi(D.modele[g].mae, D.modele[g].pc)} avec Huber${g === 'B' ? ', R² 0,979' : ''}</span></div><div><i class="b0" data-k="${k}" data-w="${c / 60.4}"></i><span>${psig(c, g)} sans modèle</span></div></div>`; }).join('') + `</div></div>`,
    vue(u) { const x = e3(u / 10); return { pos: mix3([-152, 6.5, 100], [-108, 9, 94], x), cible: mix3([-152, 12, 0], [-118, 9, -5], x), fov: 40, h: .45, centre: [-140, 0, 20], rayon: 100, sous: 2 }; },
    maj(u, sec) { sec.querySelectorAll('.barres i').forEach(b => b.style.width = 300 * +b.dataset.w * e3((u - 4.2 - .3 * +b.dataset.k) / 1.1) + 'px'); } },
];
