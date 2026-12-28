import { test } from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import * as D from "../../site/js/deck.js";
import { exportCode, importCode, mergeStates, openStore, keyFor, KEY } from "../../site/js/store.js";

const cards = JSON.parse(fs.readFileSync(new URL("../../data/cards.json", import.meta.url))).cards;
const TODAY = "2026-12-28";
const onlyBiceps = (s) => s === "biceps-brachii";

test("bökd meg kártya csak ábrával kerül sorra", () => {
  const taps = D.playable(cards, onlyBiceps).filter((c) => c.type === "tap");
  assert.deepEqual(taps.map((c) => c.id), ["biceps-brachii:tap"]);
});

test("a napi új keret újratöltés után sem indul elölről", () => {
  const st = {}, q = D.todayQueue(cards, st, TODAY);
  assert.equal(q.fresh.length, 20);
  for (const c of q.fresh.slice(0, 15)) st[c.id] = D.answer(c, undefined, 3, TODAY);
  assert.equal(D.todayQueue(cards, st, TODAY).fresh.length, 5);
  assert.equal(D.todayQueue(cards, st, TODAY, 10).fresh.length, 15);
  assert.equal(D.todayQueue(cards, st, "2026-12-29").fresh.length, 20);
});

test("Újra: a kártya később visszajön, különben kiesik", () => {
  const q = cards.slice(0, 10);
  assert.equal(D.advance(q, 1)[6].id, q[0].id);
  assert.equal(D.advance(q, 3).length, 9);
  assert.equal(D.advance(q.slice(0, 1), 1).length, 1);
});

test("napi 20 új kártyával minden sorra kerül a vizsgáig, tétel-kártya is", () => {
  const st = {}, all = D.playable(cards, onlyBiceps);
  let day = TODAY;
  for (let i = 0; i < 14; i++) {
    let q = D.todayQueue(all, st, day), guard = 0;
    while (q.due.length + q.fresh.length && guard++ < 10) {
      for (const c of [...q.due, ...q.fresh]) st[c.id] = D.answer(c, st[c.id], 3, day);
      q = D.todayQueue(all, st, day);
    }
    const d = new Date(day + "T12:00"); d.setDate(d.getDate() + 1); day = d.toLocaleDateString("sv");
  }
  assert.equal(all.filter((c) => !st[c.id]).length, 0);
});

test("a vizsga után nincs időkorlát", () => {
  assert.equal(D.examFor("2027-01-12"), D.EXAM);
  assert.equal(D.examFor("2027-01-13"), null);
});

test("minden izom szerepel az ízület-szűrőben", () => {
  const all = new Set(Object.values(D.JOINTS).flat());
  assert.deepEqual(D.muscleList(cards).filter((m) => !all.has(m.slug)).map((m) => m.slug), []);
});

test("böngészés szűrői", () => {
  const ms = D.muscleList(cards), f = (o) => D.filterMuscles(ms, cards, o).map((m) => m.slug);
  assert.deepEqual(f({ joint: "könyök" }).sort(), ["biceps-brachii", "brachialis", "triceps-brachii"]);
  assert.ok(f({ tetel: "6" }).includes("biceps-brachii") && f({ tetel: "6" }).includes("triceps-brachii"));
  assert.equal(f({ level: "core" }).length + f({ level: "rest" }).length, ms.length);
});

test("haladás átvitele: oda-vissza, a frissebb állapot marad", async () => {
  const a = { states: { x: D.answer({ hash: "1" }, undefined, 3, TODAY, 100), y: D.answer({ hash: "2" }, undefined, 3, TODAY, 500) }, settings: {} };
  const code = await exportCode(a);
  const back = await importCode(code.slice(0, 20) + "\n " + code.slice(20));
  assert.deepEqual(back, a);
  const m = mergeStates({ x: { ...a.states.x, t: 900 }, y: { ...a.states.y, t: 1 } }, back.states);
  assert.equal(m.states.x.t, 900);
  assert.equal(m.states.y.t, 500);
  assert.equal(m.taken, 1);
  await assert.rejects(importCode("valami"), /AD1/);
  await assert.rejects(importCode(code.slice(0, -9)), /sérült/);
});

test("197 kártya haladása is elfér egy üzenetben", async () => {
  const states = Object.fromEntries(cards.map((c, i) => [c.id, D.answer(c, undefined, 1 + (i % 4), TODAY, 1798400000000 + i * 7919)]));
  assert.ok((await exportCode({ states })).length < 12000);
});

test("letiltott tárhelynél memóriában fut; a teszt külön kulcsot használ", () => {
  const s = openStore({ getItem() { throw new Error("x"); }, setItem() { throw new Error("x"); } });
  s.save();
  assert.equal(s.persistent, false);
  assert.notEqual(keyFor("/anatomia-deck/teszt/"), KEY);
  assert.equal(keyFor("/anatomia-deck/"), KEY);
});
