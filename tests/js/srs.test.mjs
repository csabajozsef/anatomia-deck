import { test } from "node:test";
import assert from "node:assert/strict";
import { rate, RATING, newState, buildQueue, addDays, daysBetween, isUnlocked, isExamMode } from "../../site/js/srs.js";

const EXAM = "2027-01-12";

test("dátumszámítás helyi naptár szerint", () => {
  assert.equal(addDays("2026-12-31", 1), "2027-01-01");
  assert.equal(daysBetween("2026-12-28", EXAM), 15);
});

test("Újra: ma visszajön, a könnyűség csökken", () => {
  const s = rate(newState(), RATING.AGAIN, "2026-12-28", EXAM);
  assert.equal(s.due, "2026-12-28");
  assert.equal(s.lapses, 1);
  assert.ok(s.ease < 2.5);
});

test("Jó: 1, 3 nap, aztán szorzóval nő", () => {
  let s = rate(newState(), RATING.GOOD, "2026-12-20", null);
  assert.equal(s.ivl, 1);
  s = rate(s, RATING.GOOD, s.due, null);
  assert.equal(s.ivl, 3);
  s = rate(s, RATING.GOOD, s.due, null);
  assert.equal(s.ivl, Math.round(3 * 2.5));
});

test("semmi nem esik a vizsga utánra (legkésőbb 2 nappal előtte)", () => {
  let s = { ...newState(), reps: 5, ivl: 40, ease: 2.8 };
  s = rate(s, RATING.EASY, "2026-12-28", EXAM);
  assert.ok(s.due <= addDays(EXAM, -2), s.due);
});

test("a vizsga előtti utolsó napokban naponta jön", () => {
  const s = rate({ ...newState(), reps: 4, ivl: 10 }, RATING.GOOD, "2027-01-11", EXAM);
  assert.equal(s.ivl, 1);
});

test("nem életbevágó kártya ritkábban jön elő", () => {
  const a = rate(newState(), RATING.EASY, "2026-12-01", null, 1);
  const b = rate(newState(), RATING.EASY, "2026-12-01", null, 0.5);
  assert.ok(b.ivl > a.ivl);
});

const cards = [
  { id: "biceps-brachii:origin", type: "origin", muscle: "m. biceps brachii", weight: 1, hash: "a" },
  { id: "biceps-brachii:insertion", type: "insertion", muscle: "m. biceps brachii", weight: 1, hash: "b" },
  { id: "biceps-brachii:function", type: "function", muscle: "m. biceps brachii", weight: 1, hash: "c" },
  { id: "tetel:06", type: "tetel", muscles: ["m. biceps brachii"], weight: 1, hash: "d" },
  { id: "levator-scapulae:origin", type: "origin", muscle: "m. levator scapulae", weight: 0.25, hash: "e" },
];

test("a tétel-kártya zárva, amíg az izom kártyái nem mennek", () => {
  assert.equal(isUnlocked(cards[3], cards, {}), false);
  const st = {};
  for (const c of cards.slice(0, 3)) st[c.id] = rate(newState(), RATING.GOOD, "2026-12-28", EXAM);
  assert.equal(isUnlocked(cards[3], cards, st), true);
});

test("napi sor: új kártyák limittel, a fontosak elöl", () => {
  const q = buildQueue(cards, {}, "2026-12-28", EXAM, 2);
  assert.equal(q.fresh.length, 2);
  assert.ok(q.fresh.every((c) => c.weight === 1));
  assert.ok(!q.fresh.some((c) => c.type === "tetel"));
});

test("módosult kártya ma újra előjön", () => {
  const st = { "biceps-brachii:origin": { ...rate(newState(), RATING.EASY, "2026-12-28", EXAM), hash: "régi" } };
  const q = buildQueue(cards, st, "2026-12-29", EXAM);
  const d = q.due.find((c) => c.id === "biceps-brachii:origin");
  assert.ok(d && d.changed);
});

test("vizsga mód az utolsó 3 napban", () => {
  assert.equal(isExamMode("2027-01-09", EXAM), true);
  assert.equal(isExamMode("2027-01-08", EXAM), false);
});

test("vizsga mód: minden kártya egyszer előjön, értékelés után nem ismétlődik újra", () => {
  const c = [cards[0]];
  const st = { [c[0].id]: { ...rate(newState(), RATING.EASY, "2027-01-05", EXAM), due: "2027-01-12", hash: "a" } };
  assert.equal(buildQueue(c, st, "2027-01-10", EXAM).due.length, 1);
  st[c[0].id] = { ...rate(st[c[0].id], RATING.GOOD, "2027-01-10", EXAM, 1, "a"), due: "2027-01-12" };
  assert.equal(buildQueue(c, st, "2027-01-11", EXAM).due.length, 0);
});
