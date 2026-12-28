// A 3D-s ábra feliratelrendezése és a kis figura.
import test from "node:test";
import assert from "node:assert/strict";
import { place, wrap, over } from "../../site/js/layout.js";
import { body, viewOf, anglesAt, miniSVG } from "../../site/js/mini.js";

test("a zsúfolt feliratok nem fedik egymást, és a képen maradnak", () => {
  const items = Array.from({ length: 14 }, (_, i) => ({ p: [340 + (i % 3) * 12, 300 + i * 6], w: 170, h: 44, want: [26, -14] }));
  const marks = items.slice(0, 4).map(({ p }) => [p[0] - 15, p[1] - 15, p[0] + 15, p[1] + 15]);
  const b = place(items, marks, 720, 720).map((r) => [r.x0, r.y0, r.x1, r.y1]);
  b.forEach((r, i) => {
    assert.ok(r[0] >= 0 && r[1] >= 0 && r[2] <= 720 && r[3] <= 720);
    [...b.slice(i + 1), ...marks].forEach((q) => assert.equal(over(r, q), 0));
  });
});

test("a kép közepén a széles felirat is a képen marad, és nem takarja a jelölőt", () => {
  const mark = [345, 345, 375, 375], [b] = place([{ p: [360, 360], w: 520, h: 50, want: [26, -14] }], [mark], 720, 720);
  assert.ok(b.x0 >= 0 && b.x1 <= 720);
  assert.equal(over([b.x0, b.y0, b.x1, b.y1], mark), 0);
});

test("mozgás közben a felirat a jelölt ponttal együtt mozog, nem ugrál", () => {
  const it = { p: [300, 300], w: 100, h: 40, want: [30, 0] };
  const a = place([it], [], 720, 720)[0], c = place([{ ...it, p: [310, 305], last: a.d }], [], 720, 720)[0];
  assert.deepEqual([c.x0 - a.x0, c.y0 - a.y0], [10, 5]);
});

test("a hosszú felirat több sorba törik", () => {
  assert.deepEqual(wrap("rövid"), ["rövid"]);
  const w = wrap("keresztcsont, ágyékcsigolyák");
  assert.equal(w.length, 2);
  assert.equal(w.join(" "), "keresztcsont, ágyékcsigolyák");
  const l = wrap("belső ékcsont, I. lábközépcsont (a talp alatt, takarásban)");
  assert.equal(l.length, 3);
  assert.ok(l.every((x) => x.length <= 26), l.join("|"));
});

test("a kis figura ugyanazt a mozgást végzi", () => {
  assert.equal(viewOf({ knee: [90, 0] }), "side");
  assert.equal(viewOf({ sh_abd: [0, 80] }), "front");
  const k = (t) => body("side", anglesAt({ knee: [90, 0] }, t));
  assert.ok(k(0).ank[0] < k(0).knee[0] - 20, "hajlított térdnél a boka hátul van");
  assert.ok(Math.abs(k(1).ank[0] - k(1).knee[0]) < 0.01);
  const s = (t) => body("front", anglesAt({ sh_abd: [0, 80] }, t));
  assert.ok(s(1).hand[1] < s(0).hand[1], "távolításnál a kéz emelkedik");
  assert.ok(!miniSVG({ on: "thigh", angles: { knee: [90, 0] } }, 0.5).includes("NaN"));
});
