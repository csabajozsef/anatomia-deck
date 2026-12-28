// Feliratok elhelyezése a 3D-s ábrán: minden szöveg szabad helyre kerül, a jelölőkre és egymásra nem lóg rá.
export const over = (a, b) => Math.max(0, Math.min(a[2], b[2]) - Math.max(a[0], b[0])) * Math.max(0, Math.min(a[3], b[3]) - Math.max(a[1], b[1]));

// hosszú felirat több, nagyjából egyforma sorba (sorokként legfeljebb kb. `max` betű)
export function wrap(s, max = 24) {
  const n = Math.ceil(s.length / max);
  if (n < 2) return [s];
  const goal = s.length / n, out = [""];
  for (const w of s.split(" ")) {
    const cur = out[out.length - 1], next = cur ? cur + " " + w : w;
    if (cur && out.length < n && Math.abs(next.length - goal) > Math.abs(cur.length - goal)) out.push(w);
    else out[out.length - 1] = next;
  }
  return out;
}

const RINGS = [];
for (const r of [30, 48, 70, 95, 125, 160, 200, 250, 310, 380]) for (let k = 0; k < 20; k++) RINGS.push([Math.cos(k * Math.PI / 10) * r, Math.sin(k * Math.PI / 10) * r, r]);

// items: [{p:[x,y] jelölt pont, w, h, want:[dx,dy] kívánt eltolás, last?: [dx,dy] az előző képkockán}] fontossági sorrendben
// used: foglalt téglalapok [x0,y0,x1,y1]. Eredmény: [{x0,y0,x1,y1,left,d}] (d = a választott eltolás)
export function place(items, used, W, H, pad = 3) {
  used = used.slice();
  return items.map((it) => {
    const box = ([dx, dy]) => {
      const y = it.p[1] + dy, x = it.p[0] + dx - (dx < 0 ? it.w : 0);
      const x0 = Math.max(pad, Math.min(W - pad - it.w, x));   // ami oldalt nem fér ki, a jelölő fölé vagy alá csúszik
      return [x0, y - it.h / 2, x0 + it.w, y + it.h / 2];
    };
    const inside = (b) => b[0] >= pad && b[1] >= pad && b[2] <= W - pad && b[3] <= H - pad;
    const hit = (b) => used.reduce((s, u) => s + over([b[0] - 2, b[1] - 2, b[2] + 2, b[3] + 2], u), 0);
    let best = null;
    const test = (d, cost) => {
      if (best && cost >= best.cost) return;
      let b = box(d), out = 0;
      if (!inside(b)) out = 1e5;
      const c = cost + out + hit(b) * 50;
      if (!best || c < best.cost) best = { cost: c, b, d };
    };
    if (it.last) test(it.last, -1e3);          // mozgás közben a felirat a jelölt ponthoz képest a helyén marad, amíg elfér
    if (!it.last || best.cost > -1e3) {
      best = null;
      test(it.want, 0);
      for (const [dx, dy, r] of RINGS) test([dx, dy], 10 + r * 0.6 + Math.hypot(dx - it.want[0], dy - it.want[1]) * 0.5);
    }
    used.push(best.b);
    return { x0: best.b[0], y0: best.b[1], x1: best.b[2], y1: best.b[3], left: best.d[0] < 0, d: best.d };
  });
}
