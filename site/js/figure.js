// Ábramotor (a kártyalabor motorjából): 3D-s képkockás ábra, ennek híján vázlat; feliratok, jelölők, animáció.
// A 3D-s ábra adatai: frames/<slug>/figure.json + f00…fNN.webp + bare.webp; a kész izmok listája: frames/index.json.
import { miniSVG } from "./mini.js";
import { place, wrap } from "./layout.js";

const f1 = (n) => (+n).toFixed(1);
const f2 = (p) => f1(p[0]) + "," + f1(p[1]);
const R=(p,a)=>{const r=a*Math.PI/180,c=Math.cos(r),s=Math.sin(r);return[p[0]*c-p[1]*s,p[0]*s+p[1]*c]};

const RIGS={
 arm:{piv:[150,244],
  fixed:`<path class="b" d="M118 28 L162 46 L158 66 L134 142 L110 118 Z"/><path class="b" d="M160 52 q16 -9 23 3 q-6 3 -11 7 Z"/><rect class="b" x="143" y="72" width="14" height="168" rx="7"/><circle class="b" cx="150" cy="72" r="15"/><ellipse class="b" cx="150" cy="242" rx="15" ry="9"/>`,
  moving:`<rect class="b" x="-7" y="-2" width="9" height="128" rx="4.5"/><rect class="b" x="0" y="4" width="8" height="122" rx="4"/><circle class="b" cx="-10" cy="-6" r="7"/><ellipse class="b" cx="0" cy="140" rx="11" ry="15"/>`,
  bar:`<circle class="bar" cx="0" cy="140" r="14"/><circle class="barc" cx="0" cy="140" r="4"/>`,
  arcR:104,miniT:'translate(-30,105) scale(.75)',
  labels:[{hu:'lapocka',la:'scapula',at:[120,108],pos:[104,112]},{hu:'hollócsőrnyúlvány',la:'processus coracoideus',at:[178,50],pos:[196,20]},
   {hu:'felkarcsont feje',la:'caput humeri',at:[140,64],pos:[112,46]},{hu:'felkarcsont',la:'humerus',at:[143,186],pos:[132,192]},
   {hu:'singcsont',la:'ulna',loc:[-4,62],d:[18,0]},{hu:'orsócsont',la:'radius',loc:[5,104],d:[14,0]},
   {hu:'könyöknyúlvány',la:'olecranon',loc:[-14,-8],d:[-18,-4],skip:'triceps'},{hu:'kéz',la:'manus',loc:[0,140],d:[16,-6]}],
  parts:[['lapocka','scapula'],['hollócsőrnyúlvány','processus coracoideus'],['felkarcsont','humerus'],['felkarcsont feje','caput humeri'],['orsócsont','radius'],['singcsont','ulna'],['könyöknyúlvány','olecranon'],['kéz','manus']],
  mini:{piv:[64.5,313],
   fixed:`<g class="mini"><rect x="51" y="322" width="10" height="66" rx="5"/><rect x="63" y="322" width="10" height="66" rx="5"/><rect x="50" y="270" width="24" height="56" rx="10"/><circle cx="62" cy="258" r="9"/><rect x="60" y="274" width="9" height="42" rx="4.5"/></g>`,
   moving:`<rect x="-4.5" y="-2" width="9" height="34" rx="4.5"/><circle cx="0" cy="36" r="5"/>`}},
 leg:{piv:[150,236],
  fixed:`<path class="b" d="M96 30 Q138 10 166 30 L176 56 Q172 66 162 70 L156 92 Q136 114 114 92 Q103 66 96 30 Z"/><circle class="b" cx="150" cy="88" r="13"/><rect class="b" x="143" y="92" width="14" height="136" rx="7"/><ellipse class="b" cx="150" cy="232" rx="16" ry="10"/>`,
  moving:`<rect class="b" x="-14" y="10" width="5" height="118" rx="2.5"/><rect class="b" x="-8" y="0" width="15" height="132" rx="7"/><circle class="b" cx="8" cy="20" r="4"/><path class="b" d="M-8 130 L-10 148 L38 152 Q44 144 28 138 L8 130 Z"/>`,
  bar:'',arcR:108,miniT:'translate(72,102) scale(.75)',
  labels:[{hu:'medence',la:'pelvis',at:[112,58],pos:[94,56]},{hu:'combcsont feje',la:'caput femoris',at:[140,92],pos:[120,112]},
   {hu:'combcsont',la:'femur',at:[143,168],pos:[132,176]},{hu:'térdkalács',la:'patella',patella:true,d:[12,-12]},
   {hu:'sípcsont',la:'tibia',loc:[7,80],d:[12,0]},{hu:'szárkapocscsont',la:'fibula',loc:[-14,72],d:[-12,0]},{hu:'lábfej',la:'pes',loc:[24,146],d:[26,-14]}],
  parts:[['medence','pelvis'],['combcsont','femur'],['combcsont feje','caput femoris'],['térdkalács','patella'],['sípcsont','tibia'],['sípcsont érdessége','tuberositas tibiae'],['szárkapocscsont','fibula'],['lábfej','pes']],
  mini:{piv:[256,370],
   fixed:`<g class="mini"><rect x="240" y="344" width="10" height="50" rx="5"/><rect x="251" y="344" width="10" height="28" rx="5"/><rect x="239" y="302" width="22" height="46" rx="9"/><circle cx="250" cy="292" r="8"/><rect x="247" y="306" width="8" height="36" rx="4"/></g>`,
   moving:`<rect x="-5" y="-1" width="10" height="24" rx="5"/><rect x="-5" y="20" width="15" height="5" rx="2"/>`}}
};
const ICON={
 org:'<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="9" fill="var(--org)"/><text x="12" y="16" text-anchor="middle" font-size="11" font-weight="700" fill="#fff">E</text></svg>',
 ins:'<svg viewBox="0 0 24 24"><rect x="3" y="3" width="18" height="18" rx="4" fill="var(--ins)"/><text x="12" y="16" text-anchor="middle" font-size="11" font-weight="700" fill="#1a1a1a">T</text></svg>',
 mus:'<svg viewBox="0 0 24 24"><path d="M4 12 C6 3 18 3 20 12 C18 20 6 20 4 12Z" fill="var(--mus)"/></svg>',
 ant:'<svg viewBox="0 0 24 24"><path d="M4 12 C6 3 18 3 20 12 C18 20 6 20 4 12Z" fill="var(--ant)"/></svg>',
 ten:'<svg viewBox="0 0 24 24"><path d="M3 12 H21" stroke="#dfa192" stroke-width="5" stroke-linecap="round"/></svg>',
 bone:'<svg viewBox="0 0 24 24"><rect x="3" y="8" width="18" height="8" rx="4" fill="var(--bone)" stroke="var(--bl)" stroke-width="1.5"/></svg>',
 arc:'<svg viewBox="0 0 24 24"><path d="M4 18 A14 14 0 0 1 18 5" fill="none" stroke="var(--ink)" stroke-width="1.6" stroke-dasharray="3 3"/><path d="M15 3 L20 5 L16 9Z" fill="var(--ink)"/></svg>',
 gh:'<svg viewBox="0 0 24 24"><rect x="3" y="8" width="18" height="8" rx="4" fill="var(--bone)" stroke="var(--bl)" stroke-width="1.5" opacity=".35"/></svg>',
 mini:'<svg viewBox="0 0 24 24"><circle cx="12" cy="5" r="3" fill="var(--bone)" stroke="var(--bl)"/><rect x="9" y="9" width="6" height="8" rx="2" fill="var(--bone)" stroke="var(--bl)"/><rect x="9" y="17" width="2.5" height="6" rx="1" fill="var(--bone)" stroke="var(--bl)"/><rect x="12.5" y="17" width="2.5" height="6" rx="1" fill="var(--bone)" stroke="var(--bl)"/><path d="M15 10 L15 15" stroke="var(--mus)" stroke-width="2"/></svg>',
 lbl:'<svg viewBox="0 0 24 24"><circle cx="5" cy="17" r="2.2" fill="var(--bl)"/><path d="M5 17 L14 8" stroke="var(--bl)"/><path d="M14 8 H22" stroke="var(--ink)" stroke-width="2"/></svg>',
 strip:'<svg viewBox="0 0 24 24"><rect x="2" y="6" width="6" height="12" rx="1.5" fill="none" stroke="var(--bl)"/><rect x="9" y="6" width="6" height="12" rx="1.5" fill="none" stroke="var(--bl)"/><rect x="16" y="6" width="6" height="12" rx="1.5" fill="none" stroke="var(--bl)"/></svg>'
};

// A vázlatok csak ehhez a három izomhoz készültek el a kártyalaborban; másikhoz nem rajzolunk.
const SK = {
  "biceps-brachii": { hu: "kétfejű karizom", la: "m. biceps brachii", rig: "arm", p0: [165, 70], side: 1, w0: 12, tl: 30, nm: [[69, 279], [69, 309]], ins: [7, 26], il: [12, 4], ia: "start", anim: [0, -120],
    org: [[157, 56, "hosszú fej", 157, 40, "middle"], [179, 57, "rövid fej", 191, 61, "start"]], td: [[157, 56], [179, 57]], insL: "orsócsont érdessége", insLa: "tuberositas radii", heads: [["hosszú fej", "caput longum"], ["rövid fej", "caput breve"]], motion: "könyökhajlítás" },
  "triceps-brachii": { hu: "háromfejű karizom", la: "m. triceps brachii", rig: "arm", p0: [139, 90], side: -1, w0: 12, tl: 22, nm: [[60, 279], [60, 309]], ins: [-10, -6], il: [-12, 4], ia: "end", anim: [-120, 0], skip: "olecranon",
    org: [[138, 82, "hosszú fej", 126, 86, "end"], [140, 150, "külső és belső fej", 128, 154, "end"]], td: [[138, 82]], insL: "könyöknyúlvány", insLa: "olecranon", heads: [["hosszú fej", "caput longum"], ["külső fej", "caput laterale"], ["belső fej", "caput mediale"]], motion: "könyökfeszítés" },
  "quadriceps-femoris": { hu: "négyfejű combizom", la: "m. quadriceps femoris", rig: "leg", p0: [166, 72], side: 1, w0: 11, tl: 0, nm: [[261.5, 350], [261.5, 369]], ins: [8, 20], il: [12, 4], ia: "start", anim: [70, 0],
    org: [[173, 60, "egyenes combizom", 185, 54, "start"], [158, 140, "vaskos izmok", 196, 144, "start"]], td: [[173, 60]], insL: "sípcsont érdessége", insLa: "tuberositas tibiae", heads: [["egyenes combizom", "m. rectus femoris"], ["belső, középső, külső vaskos izom", "m. vastus medialis, intermedius, lateralis"]], motion: "térdfeszítés" },
};

const W = (rig, loc, a) => { const q = R(loc, a); return [rig.piv[0] + q[0], rig.piv[1] + q[1]]; };
const pat = (a) => W(RIGS.leg, [17, -9], a / 2);
const endP = (m, a) => (m.rig === "leg" ? pat(a) : W(RIGS[m.rig], m.ins, a));
const dist = (p, q) => Math.hypot(q[0] - p[0], q[1] - p[1]);
for (const m of Object.values(SK)) m.Lb0 = dist(m.p0, endP(m, 0)) - m.tl;

const at = (pts, i) => pts[Math.min(i, pts.length - 1)];
const D3 = {}; // slug -> figure.json
let ready3 = [];

export async function loadFigures(base = "frames/") {
  try {
    ready3 = await (await fetch(base + "index.json")).json();
    await Promise.all(ready3.map(async (s) => { D3[s] = { ...(await (await fetch(`${base}${s}/figure.json`)).json()), base: `${base}${s}/` }; }));
  } catch (e) {
    console.warn("A 3D-s ábrák nem töltődtek be, a vázlat marad.", e);
  }
}
export const has3D = (slug) => !!D3[slug];
export const hasFigure = (slug) => !!(D3[slug] || SK[slug]);
export const hasSketch = (slug) => !!SK[slug];

// --- vázlat --------------------------------------------------------------
// izomhas: orsó alak; rnd = gömbölyűség, a rostok a has alakját követik
function spin(p, q, w, side, rnd) {
  const dx = q[0] - p[0], dy = q[1] - p[1], L = Math.hypot(dx, dy), nx = side * dy / L, ny = -side * dx / L;
  const P = (t, k) => [p[0] + dx * t + nx * w * k, p[1] + dy * t + ny * w * k];
  const fib = [-0.28, 0.2, 0.62, 1].map((k) => { const kk = k * rnd / 1.35; return "M" + f2(P(0.06, kk * 0.18)) + "Q" + f2(P(0.48, kk * 0.98)) + " " + f2(P(0.94, kk * 0.18)); }).join("");
  return ["M" + f2(p) + "C" + f2(P(0.22, rnd)) + " " + f2(P(0.72, rnd)) + " " + f2(q) + "C" + f2(P(0.72, -0.55)) + " " + f2(P(0.22, -0.55)) + " " + f2(p) + "Z", fib];
}
// az ín hossza állandó, csak az izomhas rövidül és vastagszik
function muscleShape(m, a) {
  const q = endP(m, a), L = dist(m.p0, q), Lb = L - m.tl;
  const b = m.tl ? [m.p0[0] + (q[0] - m.p0[0]) * Lb / L, m.p0[1] + (q[1] - m.p0[1]) * Lb / L] : q;
  const r = m.Lb0 / Lb, w = m.w0 * Math.pow(r, 1.8), rnd = Math.min(1.95, 1.35 * Math.pow(r, 0.9));
  const [belly, fib] = spin(m.p0, b, w, m.side, rnd);
  return { belly, fib, tendon: "M" + f2(b) + "L" + f2(q), r };
}
function arcD(rig, a0, a1) {
  const r = rig.arcR, s = W(rig, [0, r], a0), e = W(rig, [0, r], a1);
  return "M" + f2(s) + "A" + r + " " + r + " 0 " + (Math.abs(a1 - a0) > 180 ? 1 : 0) + " " + (a1 > a0 ? 1 : 0) + " " + f2(e);
}
const labelsSVG = (list, r) => `<g class="lbls">${list.map((l, j) => `<g data-l="${j}" class="lb"><line class="ld"/><circle class="lp" r="${r}"/><text class="bl"><tspan>${l.hu}</tspan><tspan class="lt">${l.la}</tspan></text></g>`).join("")}</g>`;
const thin = (r) => f1(Math.max(1.5, Math.min(7, 3.5 * Math.pow(r, 1.6))));
const miniLine = (cls, m, c) => `<line class="${cls} nmu${c}" x1="${m.nm[0][0]}" y1="${m.nm[0][1]}" x2="${m.nm[1][0]}" y2="${m.nm[1][1]}" stroke-width="3.5"/>`;

function sketchHTML(slug, o) {
  const m = SK[slug], rig = RIGS[m.rig], ant = o.ant && SK[o.ant], tf = (a) => `translate(${rig.piv}) rotate(${a})`;
  let s = `<div class="fig${o.bare ? " tapme" : ""}"><svg class="stage" viewBox="0 0 300 400" role="img" aria-label="${m.hu}: vázlatos oldalnézeti ábra">`;
  s += `<defs><marker id="ah" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path class="ah" d="M0 0 L10 5 L0 10 Z"/></marker></defs>`;
  if (o.ghost) s += m.anim.map((a) => `<g class="gh" transform="${tf(a)}">${rig.moving}</g>`).join("");
  if (o.anim) s += `<path class="arc" d="${arcD(rig, m.anim[0], m.anim[1])}" marker-end="url(#ah)"/>`;
  s += `<g transform="${rig.miniT}">${rig.mini.fixed}<g class="mf mini">${rig.mini.moving}</g>${ant ? miniLine("nA", ant, " ant") : ""}${o.bare ? "" : miniLine("nF", m, "")}</g>`;
  s += rig.fixed + `<g class="mv">${rig.moving}${o.bar ? rig.bar : ""}</g>`;
  if (m.rig === "leg") s += `<ellipse class="pat b" rx="5" ry="9"/>`;
  if (ant) s += `<path class="tA td"/><path class="mA mu ant"/>`;
  if (!o.bare) {
    s += m.td.map((p) => `<path class="td" d="M${p[0]} ${p[1]}L${m.p0[0]} ${m.p0[1]}"/>`).join("") + `<path class="tF td"/><path class="mF mu"/><path class="fF fib"/>`;
    if (m.rig === "leg") s += `<path class="lig td"/>`;
  }
  if (o.marks) {
    s += m.org.map((g) => `<g class="mk org"><circle cx="${g[0]}" cy="${g[1]}" r="7.5"/><text x="${g[0]}" y="${g[1]}">E</text></g><text class="ml" x="${g[3]}" y="${g[4]}" text-anchor="${g[5]}">${g[2]}</text>`).join("");
    s += `<g class="mk ins"><rect x="-7" y="-7" width="14" height="14" rx="3"/><text x="0" y="0">T</text></g><text class="ml insl" text-anchor="${m.ia}"><tspan>${m.insL}</tspan><tspan class="lt" dy="10.5">${m.insLa}</tspan></text>`;
  }
  if (!o.bare) s += labelsSVG(skLabels(m), 1.8);
  return s + tapDot(o.tapped, 7) + "</svg></div>";
}
const skLabels = (m) => RIGS[m.rig].labels.filter((l) => !m.skip || l.la !== m.skip);
const tapDot = (p, r) => (p ? `<circle class="tapd" cx="${f1(p[0])}" cy="${f1(p[1])}" r="${r}"/>` : "");

function poseSketch(root, slug, o, a) {
  const m = SK[slug], rig = RIGS[m.rig], q = (c) => root.querySelector(c), set = (c, k, v) => q(c)?.setAttribute(k, v);
  set(".mv", "transform", `translate(${rig.piv}) rotate(${f1(a)})`);
  set(".mf", "transform", `translate(${rig.mini.piv}) rotate(${f1(a)})`);
  if (m.rig === "leg") { set(".pat", "transform", `translate(${f2(pat(a))}) rotate(${f1(a / 2)})`); set(".lig", "d", "M" + f2(pat(a)) + "L" + f2(W(rig, m.ins, a))); }
  const sh = muscleShape(m, a);
  set(".mF", "d", sh.belly); set(".fF", "d", sh.fib); set(".tF", "d", sh.tendon); set(".nF", "stroke-width", thin(sh.r));
  if (o.ant && SK[o.ant]) { const h = muscleShape(SK[o.ant], a); set(".mA", "d", h.belly); set(".tA", "d", h.tendon); set(".nA", "stroke-width", thin(h.r)); }
  if (o.marks) insMark(root, W(rig, m.ins, a), m.il);
  const used = markBoxes(root);
  skLabels(m).forEach((l, j) => {
    let p, pos;
    if (l.at) { p = l.at; pos = l.pos; }
    else if (l.patella) { p = pat(a); pos = [p[0] + l.d[0], p[1] + l.d[1]]; }
    else { p = W(rig, l.loc, a); pos = W(rig, [l.loc[0] + l.d[0], l.loc[1] + l.d[1]], a); }
    placeLabel(root, j, p, pos, 300, 400, 10.5, used);
  });
}
function insMark(root, p, off) {
  root.querySelector(".ins")?.setAttribute("transform", `translate(${f2(p)})`);
  const l = root.querySelector(".insl");
  if (!l) return;
  l.setAttribute("y", f1(p[1] + off[1]));
  l.querySelectorAll("tspan").forEach((t) => t.setAttribute("x", f1(p[0] + off[0])));
}
// felirat: magyar név, alatta a latin, bekötővonallal
// Az `used` a már elfoglalt téglalapok listája: ha a felirat ütközne, függőlegesen a legközelebbi szabad helyre kerül.
const hits = (a, b) => a[0] < b[2] && b[0] < a[2] && a[1] < b[3] && b[1] < a[3];
function markBoxes(root) {
  const used = [];
  root.querySelectorAll(".pl, .ml").forEach((t) => {
    const b = t.getBBox();
    used.push([b.x, b.y, b.x + b.width, b.y + b.height]);
  });
  root.querySelectorAll(".mk").forEach((g) => {
    const b = g.getBBox(), m = g.transform.baseVal.consolidate()?.matrix, dx = m?.e || 0, dy = m?.f || 0;
    used.push([b.x + dx, b.y + dy, b.x + b.width + dx, b.y + b.height + dy]);
  });
  return used;
}
function placeLabel(root, j, p, pos, vb, vh, lh, used) {
  const g = root.querySelector(`[data-l="${j}"]`);
  if (!g) return;
  const out = p[0] < 0 || p[1] < 0 || p[0] > vb || p[1] > vh;
  g.style.display = out ? "none" : "";
  if (out) return;
  const t = g.querySelector("text"), ts = t.querySelectorAll("tspan"), w = Math.max(ts[0].getComputedTextLength(), ts[1].getComputedTextLength()) + 3;
  let [x, y] = pos, anc = x < p[0] ? "end" : "start";
  if (anc === "end" && x - w < 2) { anc = "start"; x = Math.max(2, p[0] + Math.abs(pos[0] - p[0])); }
  if (anc === "start" && x + w > vb - 2) { anc = "end"; x = Math.min(vb - 2, p[0] - Math.abs(pos[0] - p[0])); }
  const box = (yy) => (anc === "end" ? [x - w, yy - lh * 0.85, x, yy + lh * 1.15] : [x, yy - lh * 0.85, x + w, yy + lh * 1.15]);
  const lim = (yy) => Math.max(lh, Math.min(vh - lh * 1.2, yy));
  y = lim(y);
  for (let k = 0, y0 = y; k < 24; k++) {
    const yy = lim(y0 + (k % 2 ? 1 : -1) * Math.ceil(k / 2) * lh * 0.5);
    if (!used.some((u) => hits(u, box(yy)))) { y = yy; break; }
  }
  used.push(box(y));
  t.setAttribute("text-anchor", anc);
  ts.forEach((n, i) => { n.setAttribute("x", f1(x)); n.setAttribute("y", f1(y + i * lh * 0.95)); });
  const ln = g.querySelector("line"), c = g.querySelector("circle");
  ln.setAttribute("x1", f1(p[0])); ln.setAttribute("y1", f1(p[1])); ln.setAttribute("x2", f1(x + (anc === "end" ? 1 : -1) * lh * 0.25)); ln.setAttribute("y2", f1(y - lh * 0.3));
  c.setAttribute("cx", f1(p[0])); c.setAttribute("cy", f1(p[1]));
}

// --- 3D-s képkockás ábra ---------------------------------------------------
const src3 = (d, i) => `${d.base}f${String(i).padStart(2, "0")}.webp`;
function imgHTML(slug, o) {
  const d = D3[slug];
  let s = `<div class="pf${o.bare ? " tapme" : ""}">`;
  if (o.ghost) s += `<img class="gst" src="${src3(d, 0)}" alt=""><img class="gst" src="${src3(d, d.n - 1)}" alt="">`;
  s += `<img class="cur" src="${o.bare ? d.base + "bare.webp" : src3(d, 0)}" alt="${o.bare ? "Csontváz izom nélkül" : d.hu + " a csontvázon"}, ${d.view || "3/4-es nézet"}"><svg class="ov stage" viewBox="0 0 ${d.res} ${d.res}">`;
  if (d.mini) s += `<g class="mini3" fill="none" stroke-linecap="round" stroke-linejoin="round" transform="translate(${d.mini.x},${d.mini.y}) scale(1.15)"></g>`;
  // jelölők és feliratok: a helyüket a poseImg számolja; azonos szövegű jelölők közül csak az első kap feliratot
  const mk = o.marks ? [...d.origin.map((g) => ["org", g]), ...d.insertion.map((g) => ["ins", g])] : [];
  const seen = new Set();
  s += mk.map(([c, g], j) => {
    const dup = seen.has(c + g.hu); seen.add(c + g.hu);
    return dup ? "" : `<g class="tx" data-t="m${j}"><line class="ld"/><text class="pl">${wrap(g.hu).map((l) => `<tspan>${l}</tspan>`).join("")}<tspan class="lt">${g.la}</tspan></text></g>`;
  }).join("");
  if (!o.bare) s += d.labels.map((l, j) => `<g class="tx" data-t="l${j}"><line class="ld"/><circle class="lp" r="3.5"/><text class="bl"><tspan>${l.hu}</tspan><tspan class="lt">${l.la}</tspan></text></g>`).join("");
  s += mk.map(([c], j) => `<g class="mk ${c}" data-m="${j}">${c === "org" ? `<circle r="14"/><text>E</text>` : `<rect x="-13" y="-13" width="26" height="26" rx="5"/><text>T</text>`}</g>`).join("");
  return s + tapDot(o.tapped, 12) + "</svg></div>";
}
function poseImg(root, slug, o, t) {
  const d = D3[slug], i = Math.round(t * (d.n - 1));
  const im = root.querySelector(".cur");
  if (!o.bare && im.getAttribute("src") !== src3(d, i)) im.src = src3(d, i);
  const mini = root.querySelector(".mini3");
  if (mini) mini.innerHTML = miniSVG({ ...d.mini, bare: o.bare }, t);
  const R = d.res, used = d.mini ? [[d.mini.x - 62, d.mini.y - 85, d.mini.x + 62, d.mini.y + 90]] : [], items = [];
  const add = (key, p, want, dot) => {
    const g = root.querySelector(`[data-t="${key}"]`);
    if (!g) return;
    const vis = p[0] >= 0 && p[1] >= 0 && p[0] <= R && p[1] <= R;
    g.style.display = vis ? "" : "none";
    if (!vis) return;
    const ts = [...g.querySelectorAll("tspan")], fs = ts.map((n) => parseFloat(getComputedStyle(n).fontSize));
    if (g._f !== fontGen) { g._f = fontGen; g._w = Math.max(...ts.map((n) => n.getComputedTextLength())) + 4; }
    items.push({ g, ts, fs, p, want, dot, w: g._w, h: fs.reduce((x, y) => x + y, 0) * 1.06 + 4, last: g._d });
  };
  if (o.marks) [...d.origin, ...d.insertion].forEach((g, j) => {
    const p = at(g.pts, i);
    root.querySelector(`[data-m="${j}"]`).setAttribute("transform", `translate(${f2(p)})`);
    used.push([p[0] - 15, p[1] - 15, p[0] + 15, p[1] + 15]);
    add("m" + j, p, [p[0] < R / 2 ? -26 : 26, -14], false);
  });
  if (!o.bare) d.labels.forEach((l, j) => { const p = at(l.pts, i); add("l" + j, p, l.pos ? [l.pos[0] - p[0], l.pos[1] - p[1]] : l.d, true); });
  place(items, used, R, R).forEach((b, k) => {
    const it = items[k], x = b.left ? b.x1 - 2 : b.x0 + 2;
    it.g._d = b.d;
    it.g.querySelector("text").setAttribute("text-anchor", b.left ? "end" : "start");
    let y = b.y0;
    it.ts.forEach((n, j) => { y += it.fs[j] * 1.06; n.setAttribute("x", f1(x)); n.setAttribute("y", f1(y - it.fs[j] * 0.18)); });
    const far = Math.hypot(b.d[0], b.d[1]) > 45, ln = it.g.querySelector("line");
    ln.style.display = it.dot || far ? "" : "none";
    for (const [k2, v] of Object.entries({ x1: it.p[0], y1: it.p[1], x2: b.left ? b.x1 + 3 : b.x0 - 3, y2: (b.y0 + b.y1) / 2 })) ln.setAttribute(k2, f1(v));
    const c = it.g.querySelector("circle");
    if (c) { c.setAttribute("cx", f1(it.p[0])); c.setAttribute("cy", f1(it.p[1])); }
  });
}

// --- közös -----------------------------------------------------------------
const RM = matchMedia("(prefers-reduced-motion: reduce)");
const T = 2600;
const ease = (x) => 0.5 - 0.5 * Math.cos(Math.PI * x);
let live = null; // egyszerre egy élő ábra van
// a később megérkező betűtípus más széles: a feliratokat újra kell mérni és rendezni
let fontGen = 0;
document.fonts?.addEventListener("loadingdone", () => { fontGen++; live?.show(live.ph); });

export function unmountFigure() {
  if (live?.raf) cancelAnimationFrame(live.raf);
  live = null;
}

// o: {t (0…1, állókép fázisa), marks, anim, ghost, ant, bar, bare, tapped, onTap, sketch}
export function mountFigure(root, slug, o = {}) {
  unmountFigure();
  const img = !!D3[slug] && !(o.sketch && SK[slug]);
  if (!img && !SK[slug]) return null;
  if (img && D3[slug].static) o = { ...o, anim: false, ghost: false };
  const ctl = o.anim ? `<div class="ctl"><button type="button" class="pp"></button><input type="range" class="sl" min="0" max="100" value="0" aria-label="Mozgás fázisa"></div>` : "";
  root.innerHTML = (img ? imgHTML(slug, o) : sketchHTML(slug, o)) + ctl;
  const me = (live = { raf: 0, ph: 0, playing: false });
  const show = (t) => { me.ph = t; if (img) poseImg(root, slug, o, t); else { const [a0, a1] = SK[slug].anim; poseSketch(root, slug, o, o.anim ? a0 + (a1 - a0) * t : 0); } };
  me.show = show;
  show(o.t || 0);
  if (o.anim) {
    if (img) for (let i = 0; i < D3[slug].n; i++) new Image().src = src3(D3[slug], i);
    const pp = root.querySelector(".pp"), sl = root.querySelector(".sl");
    let t0 = null;
    const frame = (ts) => {
      if (live !== me || !me.playing) return;
      if (t0 === null) t0 = ts - (Math.acos(1 - 2 * me.ph) / Math.PI) * T;
      const p = ((ts - t0) % (2 * T)) / (2 * T);
      show(ease(p < 0.5 ? p * 2 : 2 - p * 2));
      sl.value = Math.round(me.ph * 100);
      me.raf = requestAnimationFrame(frame);
    };
    const play = (v) => { me.playing = v; pp.textContent = v ? "Szünet" : "Lejátszás"; t0 = null; cancelAnimationFrame(me.raf); if (v) me.raf = requestAnimationFrame(frame); };
    pp.onclick = () => play(!me.playing);
    sl.oninput = () => { play(false); show(sl.value / 100); };
    play(!RM.matches);
  }
  if (o.onTap) {
    const svg = root.querySelector(".stage");
    svg.addEventListener("click", (ev) => {
      const ctm = svg.getScreenCTM();
      if (!ctm) return;
      const pt = new DOMPoint(ev.clientX, ev.clientY).matrixTransform(ctm.inverse());
      // 3D-nél a teljes eredési folt számít (area), a vázlatnál a jelölt pontok
      const pts = img ? D3[slug].origin.flatMap((g) => [at(g.pts, 0), ...(g.area || [])].map((p) => [...p, g.hu])) : SK[slug].org;
      const best = pts.map((g) => ({ d: dist([pt.x, pt.y], g), label: g[2] })).sort((a, b) => a.d - b.d)[0];
      o.onTap({ p: [pt.x, pt.y], ok: best.d <= (img ? (D3[slug].origin[0].area ? 30 : 48) : 22), label: best.label });
    });
  }
  return { sketch: !img, motion: img ? D3[slug].motion : SK[slug].motion, static: img && !!D3[slug].static };
}

const moves = (gs) => gs.some((g) => g.pts.length > 1);

// „Mit látsz az ábrán?” – jelek, színek és az ábra részei
export function legendHTML(slug, o = {}, open = false) {
  const img = !!D3[slug] && !(o.sketch && SK[slug]), d = D3[slug], m = SK[slug];
  const hu = img ? d.hu.toLowerCase() : m.hu, la = img ? d.muscle : m.la;
  if (img && d.static) o = { ...o, anim: false, ghost: false };
  const li = (ic, t) => `<div class="li">${ICON[ic]}<span>${t}</span></div>`;
  let s = "";
  if (o.marks || img) s += li("org", `<b>E – eredés</b> (<i>origo</i>): innen indul az izom.${img && !d.static && !moves(d.origin) || !img ? " Mozgás közben helyben marad." : ""}`) + li("ins", `<b>T – tapadás</b> (<i>insertio</i>): ide tapad az izom.${!img || moves(d.insertion) ? " A mozgó csonttal együtt mozog." : ""}`);
  s += li("mus", `<b>Piros: ${o.tetel ? "agonista" : "a kártya izma"}</b> – ${hu} (<i>${la}</i>). Összehúzódáskor rövidül és vastagszik.`);
  if (o.ant && SK[o.ant]) s += li("ant", `<b>Lila: antagonista</b> – ${SK[o.ant].hu} (<i>${SK[o.ant].la}</i>). A mozgás közben megnyúlik.`);
  if (!img || d.tendon !== false) s += li("ten", "<b>Világos rózsaszín: ín</b> (<i>tendo</i>). A hossza nem változik, csak az izomhas rövidül.");
  s += li("bone", img ? "<b>Szürke, árnyalt: csont</b>, valódi formában (BodyParts3D-modell), " + (d.view || "3/4-es nézet") + "." : "<b>Szürke: csont</b>, egyszerűsített rúdként (vázlat, nem valódi forma).");
  if (o.anim && !img) s += li("arc", "<b>Szaggatott ív nyíllal</b>: a mozgás iránya.");
  if (o.ghost) s += li("gh", "<b>Halvány alak</b>: a kiinduló és a véghelyzet állóképe.");
  if (!img || d.mini) s += li("mini", "<b>Kis egész alakos figura</b>: ugyanaz a mozgás az egész testen; rajta is csak a vizsgált izom színes.");
  s += li("lbl", "<b>Bekötött felirat</b>: felül a magyar, alatta dőlten a latin név.");
  const parts = img ? d.parts : [...m.heads.map((h) => [`${m.hu}: ${h[0]}`, h[1]]), ...RIGS[m.rig].parts];
  return `<details class="leg"${open ? " open" : ""}><summary>Mit látsz az ábrán?</summary><div class="lg"><h4>Jelek és színek</h4>${s}<h4>Az ábra részei</h4><ul class="pp-list">${parts.map((p) => `<li>${p[0]} / <i>${p[1]}</i></li>`).join("")}</ul></div></details>`;
}
