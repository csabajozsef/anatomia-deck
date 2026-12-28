// A kis egész alakos figura: pálcikaember, ugyanazzal a mozgással, mint a nagy ábra. Nem anatómiai rajz.
const rad = (d) => (d * Math.PI) / 180;
const SIDE = ["sh_flex", "elbow", "hip_flex", "knee", "plantar", "spine_flex"];

// A szögek egy t (0…1) pillanatban. angles: {név: [kezdet, vég]}
export const anglesAt = (angles, t) => Object.fromEntries(Object.entries(angles).map(([k, [a, b]]) => [k, a + (b - a) * t]));

export const viewOf = (angles) => ("sh_ext" in angles ? "front" : SIDE.some((k) => k in angles) ? "side" : "front");

// Testpontok: oldalnézetben jobbra néz, szemből a jobb oldala a kép bal felén van.
export function body(view, a) {
  const g = (k) => a[k] || 0;
  const add = (p, len, deg, fx = 1) => [p[0] + Math.sin(rad(deg)) * len * fx, p[1] + Math.cos(rad(deg)) * len];
  const hip = [0, 0], P = { hip };
  if (view === "side") {
    const tr = 180 - g("spine_flex");
    P.neck = add(hip, 50, tr); P.sh = add(hip, 45, tr); P.head = add(P.neck, 11, tr);
    P.chest = add(P.sh, 13, tr + 180 + 18); P.belly = add(hip, 14, tr - 14);
    P.elb = add(P.sh, 24, g("sh_flex")); P.hand = add(P.elb, 24, g("sh_flex") + g("elbow"));
    P.knee = add(hip, 32, g("hip_flex")); P.ank = add(P.knee, 32, g("hip_flex") - g("knee"));
    P.toe = add(P.ank, 11, g("hip_flex") - g("knee") + 90 - g("plantar"));
    P.knee2 = [0, 32]; P.ank2 = [0, 64]; P.toe2 = [11, 64];
  } else {
    const tr = 180 + g("spine_lat"), tw = Math.cos(rad(g("spine_rot"))), up = g("scap_elev") * 0.25;
    P.neck = add(hip, 50, tr); P.head = add(P.neck, 11, tr);
    const mid = add(hip, 45, tr), c = Math.cos(rad(g("spine_lat"))), s = Math.sin(rad(g("spine_lat")));
    P.sh = [mid[0] - 13 * c * tw + g("scap_pro") * 0.12, mid[1] + 13 * s - up]; P.sh2 = [mid[0] + 13 * c * tw, mid[1] - 13 * s];
    P.elb = add(P.sh, 24, -(6 + g("sh_abd") + g("scap_up")), Math.cos(rad(g("sh_hor"))));
    P.hand = g("elbow") ? [P.elb[0] - Math.sin(rad(g("sh_ext"))) * 22, P.elb[1] + 5] : add(P.elb, 24, -(4 + g("sh_abd") + g("scap_up")), Math.cos(rad(g("sh_hor"))));
    P.elb2 = add(P.sh2, 24, 6); P.hand2 = add(P.elb2, 24, 4);
    P.hipR = [-7, 2]; P.hipL = [7, 2];
    P.knee = add(P.hipR, 32, -g("hip_abd")); P.ank = add(P.knee, 32, -g("hip_abd")); P.toe = add(P.ank, 5, -40);
    P.knee2 = [7, 34]; P.ank2 = [7, 66]; P.toe2 = [10, 70];
    P.chest = [mid[0] - 2 * tw, mid[1] + 11]; P.belly = add(hip, 12, tr);
  }
  return P;
}

const mix = (p, q, t) => [p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t];
// hol legyen a színes izom a figurán
const ON = {
  shoulder: (P) => [mix(P.sh, P.neck, 0.25), mix(P.sh, P.elb, 0.55)], chest: (P) => [P.chest, mix(P.sh, P.elb, 0.25)],
  back: (P) => [mix(P.hip, P.neck, 0.3), mix(P.sh, P.elb, 0.2)], spine: (P) => [mix(P.hip, P.neck, 0.05), mix(P.hip, P.neck, 0.95)],
  scapula: (P) => [mix(P.hip, P.neck, 0.8), P.sh], neck: (P) => [P.head, P.sh], belly: (P) => [mix(P.hip, P.belly, 0.2), P.chest],
  upperarm: (P) => [mix(P.sh, P.elb, 0.08), mix(P.sh, P.elb, 0.98)], hip: (P) => [mix(P.hip, P.neck, 0.22), mix(P.hipR || P.hip, P.knee, 0.2)],
  thigh: (P) => [mix(P.hipR || P.hip, P.knee, 0.08), mix(P.hipR || P.hip, P.knee, 0.95)], shank: (P) => [mix(P.knee, P.ank, 0.05), mix(P.knee, P.ank, 0.95)],
};

export function miniSVG(m, t) {
  const a = anglesAt(m.angles, t), view = viewOf(m.angles), P = body(view, a);
  const line = (w, ...k) => k.map((n) => P[n]).filter(Boolean).map((p, i) => (i ? "L" : "M") + p[0].toFixed(1) + " " + p[1].toFixed(1)).join("") && [w, k.map((n) => P[n]).filter(Boolean)];
  const limbs = [line(8, "hipL", "knee2", "ank2", "toe2"), view === "side" && line(8, "hip", "knee2", "ank2", "toe2"), view === "front" && line(7, "sh2", "elb2", "hand2"), line(view === "side" ? 14 : 19, "hip", view === "side" ? "sh" : "neck"),
    view === "front" && line(8, "sh", "sh2"), line(8, view === "side" ? "hip" : "hipR", "knee", "ank", "toe"), line(7, "sh", "elb", "hand")].filter(Boolean);
  const d = (pts) => pts.map((p, i) => (i ? "L" : "M") + p[0].toFixed(1) + " " + p[1].toFixed(1)).join("");
  const head = `<circle cx="${P.head[0].toFixed(1)}" cy="${P.head[1].toFixed(1)}" r="8" fill="#f3f1eb" stroke="#7a8188" stroke-width="1.4"/>`;
  const seg = (ON[m.on] || ON.belly)(P);
  return head + limbs.map(([w, p]) => `<path d="${d(p)}" stroke="#7a8188" stroke-width="${w}"/><path d="${d(p)}" stroke="#f3f1eb" stroke-width="${w - 2.6}"/>`).join("") + (m.bare ? "" : `<path d="${d(seg)}" stroke="#c64536" stroke-width="4.5"/>`);
}
