import { ymd, daysBetween } from "./srs.js";
import * as D from "./deck.js";
import { keyFor, openStore, exportCode, importCode, mergeStates } from "./store.js";
import { loadFigures, hasFigure, hasSketch, has3D, mountFigure, unmountFigure, legendHTML } from "./figure.js";

const $ = (s) => document.querySelector(s);
const esc = (s) => String(s).replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
const txt = (s) => esc(s).replace(/\*([^*]+)\*/g, "<i>$1</i>");
const now = () => ymd(new Date());
const TYPE = { origin: "Eredés", insertion: "Tapadás", tap: "Bökd meg", function: "Funkció", tetel: "Tétel", reverse: "Fordított", list: "Felsoroló" };
const LEVEL = { core: "Alap", mid: "Középső", low: "Kiegészítő" };

let storage = null;
try { storage = window.localStorage; } catch { /* letiltott tárhely: memóriában tartjuk */ }
const store = openStore(storage, keyFor(location.pathname));
let CARDS = [], PLAY = [];
let legendOpen = null;
const S = { view: "ma", mode: "ph", queue: null, side: "front", tap: null, detail: null, filter: { tetel: "", joint: "", level: "" }, done: 0, msg: "" };
const states = () => store.data.states;
const extraToday = () => (store.data.settings.extra?.day === now() ? store.data.settings.extra.n : 0);

// --- szövegrészek -----------------------------------------------------------
function list(items) {
  const rows = items.map((x) => x.replace(/\s*·\s*$/, ""));
  return "<ul>" + rows.map((x) => (/^[^:]{1,30}:$/.test(x) ? `<li class="hd">${txt(x)}</li>` : `<li>${txt(x)}</li>`)).join("") + "</ul>";
}
const sect = (cls, sign, title, items) => `<h3>${sign ? `<span class="sw ${cls}">${sign}</span>` : ""}${title}</h3>${list(items)}`;
function body(c) {
  if (c.type === "tetel") {
    const b = c.back;
    return sect("a", "A", "Agonista", [b.agonists]) + sect("s", "+", "Szinergisták", b.synergists) + sect("n", "↔", "Antagonisták", b.antagonists);
  }
  if (c.type === "origin" || c.type === "tap") return sect("o", "E", "Eredés", c.back.items);
  if (c.type === "insertion") return sect("i", "T", "Tapadás", c.back.items);
  return sect("", "", c.type === "function" ? "Funkció" : "Válasz", c.back.items);
}
function remarks(c) {
  let s = "";
  if (c.deviation) s += `<p class="flag"><b>A tankönyv szerint:</b> ${txt(c.deviation.text)} <span class="src">Forrás: ${c.deviation.url ? `<a href="${esc(c.deviation.url)}" target="_blank" rel="noopener">${esc(c.deviation.source)}</a>` : esc(c.deviation.source)}. A vizsgán az IWI-alakot mondd.</span></p>`;
  if (c.check) s += `<p class="flag"><b>Ellenőrizendő a doksiban:</b> ${[...new Set(c.check)].map(txt).join(" ")}</p>`;
  const tips = (c.tips || []).filter((t) => /\p{L}/u.test(t));
  if (tips.length) s += `<details class="tips"><summary>Órai megjegyzések (${tips.length})</summary>${list(tips)}</details>`;
  return s;
}
function tags(c, changed) {
  const t = [`<span class="tag">${TYPE[c.type]}</span>`];
  if (changed) t.push('<span class="tag w">Változott</span>');
  if (c.check || c.deviation) t.push('<span class="tag w">Ellenőrizendő</span>');
  if (c.level !== "core") t.push('<span class="tag">Nem életbevágó</span>');
  return `<div class="top">${t.join("")}</div>`;
}

// --- melyik ábra tartozik a kártyához ----------------------------------------
function figureFor(c, side) {
  if (c.type === "tetel") {
    if (side === "front") return null;
    const slug = c.muscles.map((m) => m.replace("m. ", "").replace(/ /g, "-")).find(hasFigure);
    if (!slug) return null;
    const anta = c.back.antagonists.join(" "), ant = slug === "biceps-brachii" && anta.includes("háromfejű karizom") ? "triceps-brachii" : slug === "triceps-brachii" && anta.includes("kétfejű karizom") ? "biceps-brachii" : null;
    return { slug, o: { anim: true, marks: true, ghost: true, tetel: true, ant, bar: /rúddal/.test(c.front.q), sketch: !!ant && hasSketch(slug) } };
  }
  if (!c.muscle) return null;
  const slug = D.slugOf(c);
  if (!hasFigure(slug)) return null;
  if (side === "back") return { slug, o: c.type === "function" ? { anim: true, marks: true, ghost: true } : { marks: true, tapped: S.tap?.p } };
  // elöl az ábra ne árulja el a választ: az eredés és a tapadás kérdésénél nincs kép
  if (c.type === "tap") return { slug, o: { bare: true } };
  if (c.type === "function") return { slug, o: {} };
  return null;
}
function putFigure(fig) {
  if (!fig) return unmountFigure();
  const info = mountFigure($("#fig"), fig.slug, fig.o);
  const src = info.sketch ? "Vázlat: a csontok egyszerűsített rudak, nem anatómiai rajzok." : "Csont- és izommodell: BodyParts3D, © DBCLS, CC BY-SA 2.1 JP. Az izom alakváltozása egyszerűsített modell.";
  $("#figsrc").textContent = (fig.o.anim && info.motion && !info.static ? `Mozgás: ${info.motion}. ` : "") + src;
  const lg = $(".leg");
  if (lg) lg.ontoggle = () => { legendOpen = lg.open; };
}
const figBox = (fig) => (fig ? `<div class="figbox"><div id="fig"></div><p id="figsrc" class="figsrc"></p>${fig.o.bare ? "" : legendHTML(fig.slug, fig.o, legendOpen ?? S.mode === "dt")}</div>` : "");

// --- képernyők --------------------------------------------------------------
function viewToday() {
  const today = now(), q = D.todayQueue(PLAY, states(), today, extraToday()), left = daysBetween(today, D.EXAM), n = q.due.length + q.fresh.length;
  const cd = left > 0 ? `<b>${left}</b> nap a vizsgáig` : left === 0 ? "<b>Ma</b> van a vizsga" : "A vizsga lezajlott";
  const p = D.progress(PLAY, states());
  return `<h1>Ma</h1><p class="count">${cd}</p>
  ${q.examMode ? '<p class="exam">Vizsga mód: az utolsó napokban minden már látott kártya még egyszer sorra kerül.</p>' : ""}
  ${S.msg ? `<p class="done" role="status">${esc(S.msg)}</p>` : ""}
  <div class="nums"><div><b id="nDue">${q.due.length}</b>ismétlés</div><div><b id="nNew">${q.fresh.length}</b>új kártya</div><div><b id="nKnown">${p.known}<small> / ${p.total}</small></b>már ment</div></div>
  ${n ? `<button type="button" class="big" id="start">Kezdjük (${n} kártya)</button>` : `<p class="lede">Mára végeztél. ${p.seen < p.total ? "Ha van még kedved, kérhetsz új kártyákat, de a holnapi ismétlés többet ér." : ""}</p>${p.seen < p.total ? '<button type="button" class="ghost" id="more">Még 10 új kártya</button>' : ""}`}
  ${store.persistent ? "" : '<p class="flag">A böngésző nem engedi a mentést: a haladásod az oldal bezárásakor elvész. A Haladás oldalon kimásolhatod kódként.</p>'}`;
}
function viewCard() {
  const c = S.queue[0], back = S.side === "back", fig = figureFor(c, S.side), st = states()[c.id];
  const hint = { tap: "Koppints az ábrára. Elég az egyik eredést eltalálni.", function: "Milyen ízületi mozgást hoz létre?", tetel: "Agonista, szinergisták, antagonisták?" }[c.type] || "Mondd ki, aztán fordíts.";
  let t = "";
  if (back) {
    if (c.type === "tap" && S.tap) t += `<p class="res ${S.tap.ok ? "ok" : "no"}">${S.tap.ok ? "Talált" : "Mellé ment. A legközelebbi eredés"}: ${esc(S.tap.label)}</p>`;
    t += c.front.hu ? `<p class="nm">${esc(c.front.hu)}</p>${c.front.la.startsWith("m.") ? `<p class="la">${esc(c.front.la)}</p>` : ""}` : `<p class="nm">${txt(c.front.q)}</p>`;
    t += `<div class="ans">${body(c)}</div>${remarks(c)}<p class="srcl">${esc(c.source)}</p>`;
  } else t = `<h2 class="q">${txt(c.front.q)}</h2>${c.front.la?.startsWith("m.") ? `<p class="la">${esc(c.front.la)}</p>` : ""}<p class="sub">${hint}</p>`;
  const foot = back
    ? `<div class="rate">${["Újra", "Nehéz", "Jó", "Könnyű"].map((l, i) => `<button type="button" class="r${i + 1}" data-r="${i + 1}">${l}<small>${D.nextLabel(c, st, i + 1, now())}</small></button>`).join("")}</div>`
    : `<button type="button" class="flip" id="flip">${c.type === "tap" ? "Nem tudom, mutasd" : "Megfordítás"}</button>`;
  return `<div class="bar"><button type="button" class="link" id="quit">Vége</button><span id="left">Még ${S.queue.length} kártya</span></div>
  <article class="card${fig ? " withfig" : ""}" data-id="${esc(c.id)}" data-side="${S.side}">${tags(c, c.changed || D.isChanged(c, st))}<div class="cols">${figBox(fig)}<div class="txt">${t}</div></div>${foot}</article>`;
}
const opt = (v, l, cur) => `<option value="${esc(v)}"${String(cur) === String(v) ? " selected" : ""}>${esc(l)}</option>`;
function viewBrowse() {
  if (S.detail) return viewDetail();
  const f = S.filter, tet = CARDS.filter((c) => c.type === "tetel"), ms = D.filterMuscles(D.muscleList(CARDS), CARDS, f);
  const dot = (cards) => { const p = D.progress(cards.filter((c) => PLAY.includes(c)), states()); return `<span class="pr">${p.known} / ${p.total}</span>`; };
  return `<h1>Böngészés</h1>
  <div class="filters"><label>Tétel<select data-f="tetel">${opt("", "Mind", f.tetel)}${tet.map((c) => opt(c.tetel, c.tetel + ". tétel", f.tetel)).join("")}</select></label>
  <label>Ízület<select data-f="joint">${opt("", "Mind", f.joint)}${Object.keys(D.JOINTS).map((j) => opt(j, j, f.joint)).join("")}</select></label>
  <label>Szint<select data-f="level">${opt("", "Mind", f.level)}${opt("core", "Életbevágó", f.level)}${opt("rest", "Nem életbevágó", f.level)}</select></label></div>
  <h2>Izmok <small id="nMus">${ms.length}</small></h2><ul class="rows">${ms.map((m) => `<li><button type="button" data-m="${m.slug}"><span><b>${esc(m.hu)}</b>${m.la.startsWith("m.") ? `<i>${esc(m.la)}</i>` : ""}</span>${has3D(m.slug) ? '<span class="tag">3D</span>' : ""}${dot(m.cards)}</button></li>`).join("") || "<li class=empty>Erre a szűrőre nincs izom.</li>"}</ul>
  ${f.joint || f.level ? "" : `<h2>Tételek</h2><ul class="rows">${tet.filter((c) => !f.tetel || String(c.tetel) === f.tetel).map((c) => `<li><button type="button" data-t="${c.id}"><span><b>${txt(c.front.q)}</b></span>${dot([c])}</button></li>`).join("")}</ul>`}`;
}
let detailFig = null;
function viewDetail() {
  const back = '<div class="bar"><button type="button" class="link" id="up">Vissza a listához</button></div>';
  const t = CARDS.find((c) => c.id === S.detail && c.type === "tetel");
  if (t) {
    detailFig = figureFor(t, "back");
    return `${back}<article class="card${detailFig ? " withfig" : ""}">${tags(t)}<div class="cols">${figBox(detailFig)}<div class="txt"><p class="nm">${txt(t.front.q)}</p><div class="ans">${body(t)}</div>${remarks(t)}<p class="srcl">${esc(t.source)}</p></div></div></article>`;
  }
  const m = D.muscleList(CARDS).find((x) => x.slug === S.detail), cs = ["origin", "insertion", "function"].map((k) => m.cards.find((c) => c.type === k)).filter(Boolean);
  detailFig = hasFigure(m.slug) ? { slug: m.slug, o: { anim: true, marks: true, ghost: true } } : null;
  const all = { type: "function", level: m.level, check: cs.flatMap((c) => c.check || []), tips: cs[0].tips };
  if (!all.check.length) delete all.check;
  const dev = cs.filter((c) => c.deviation).map((c) => remarks({ deviation: c.deviation })).join("");
  return `${back}<article class="card${detailFig ? " withfig" : ""}"><div class="top">${all.check || dev ? '<span class="tag w">Ellenőrizendő</span>' : ""}${m.level !== "core" ? '<span class="tag">Nem életbevágó</span>' : ""}</div><div class="cols">${figBox(detailFig)}<div class="txt"><p class="nm">${esc(m.hu)}</p>${m.la.startsWith("m.") ? `<p class="la">${esc(m.la)}</p>` : ""}<div class="ans">${cs.map(body).join("")}</div>${dev}${remarks(all)}<p class="srcl">${esc(cs[0].source)}</p></div></div></article>`;
}
function viewProgress() {
  const row = (label, cards) => { const p = D.progress(cards, states()); return `<li><div><span>${label}</span><span class="pr">${p.known} / ${p.total}</span></div><div class="meter"><i style="width:${p.total ? (100 * p.known) / p.total : 0}%"></i></div></li>`; };
  return `<h1>Haladás</h1><p class="lede">Egy kártya akkor számít késznek, ha a legutóbbi értékelése nem „Újra” volt.</p>
  <h2>Szintenként</h2><ul class="prog">${Object.entries(LEVEL).map(([k, l]) => row(l, PLAY.filter((c) => c.level === k))).join("")}</ul>
  <h2>Tételenként</h2><p class="lede">A tétel kártyája és az agonista izmainak kártyái együtt.</p><ul class="prog">${CARDS.filter((c) => c.type === "tetel").map((c) => row(txt(c.front.q), D.tetelCards(PLAY, c))).join("")}</ul>
  <h2>Haladás átvitele</h2><p class="lede">Telefon és gép között nincs automatikus szinkron. Másold ki a kódot az egyik eszközön, és illeszd be a másikon. Kártyánként a frissebb értékelés marad meg.</p>
  <button type="button" class="ghost" id="exp">Haladáskód másolása</button>
  <textarea id="code" rows="4" aria-label="Haladáskód" placeholder="Ide illeszd be a másik eszközről másolt kódot (AD1. …)" spellcheck="false"></textarea>
  <button type="button" class="ghost" id="imp">Kód betöltése</button><p id="xmsg" class="lede" role="status"></p>`;
}

function render(top = true) {
  unmountFigure();
  const inCard = S.view === "ma" && S.queue;
  $("#main").innerHTML = inCard ? viewCard() : { ma: viewToday, bong: viewBrowse, hal: viewProgress }[S.view]();
  document.querySelectorAll("#nav button").forEach((b) => (b.dataset.v === S.view ? b.setAttribute("aria-current", "page") : b.removeAttribute("aria-current")));
  if (inCard) {
    const fig = figureFor(S.queue[0], S.side);
    if (fig?.o.bare) fig.o.onTap = (r) => { S.tap = r; flip(); };
    putFigure(fig);
  } else if (S.view === "bong" && S.detail) putFigure(detailFig);
  if (top) { $("#screen").scrollTop = 0; scrollTo(0, 0); }
  scaleIt();
}

// --- műveletek --------------------------------------------------------------
function start() {
  const q = D.todayQueue(PLAY, states(), now(), extraToday());
  S.queue = [...q.due, ...q.fresh]; S.side = "front"; S.tap = null; S.done = 0; S.msg = "";
  if (!S.queue.length) S.queue = null;
  render();
}
function flip() { if (S.queue && S.side === "front") { S.side = "back"; render(); } }
function doRate(r) {
  if (!S.queue || S.side !== "back") return;
  const c = S.queue[0];
  states()[c.id] = D.answer(c, states()[c.id], r, now());
  store.save();
  S.done++;
  S.queue = D.advance(S.queue, r); S.side = "front"; S.tap = null;
  if (!S.queue.length) {        // közben kinyílhatott egy tétel-kártya
    const q = D.todayQueue(PLAY, states(), now(), extraToday());
    S.queue = [...q.due, ...q.fresh];
    if (!S.queue.length) { S.queue = null; S.msg = `Kész, ${S.done} értékelés ebben a körben.`; }
  }
  render();
}
$("#main").addEventListener("click", async (ev) => {
  const b = ev.target.closest("button");
  if (!b) return;
  if (b.id === "start") start();
  else if (b.id === "flip") flip();
  else if (b.dataset.r) doRate(+b.dataset.r);
  else if (b.id === "quit") { S.queue = null; render(); }
  else if (b.id === "more") { store.data.settings.extra = { day: now(), n: extraToday() + 10 }; store.save(); start(); }
  else if (b.dataset.m || b.dataset.t) { S.detail = b.dataset.m || b.dataset.t; render(); }
  else if (b.id === "up") { S.detail = null; render(); }
  else if (b.id === "exp") {
    const code = await exportCode(store.data);
    $("#code").value = code;
    try { await navigator.clipboard.writeText(code); $("#xmsg").textContent = "A kód a vágólapon van."; } catch { $("#code").select(); $("#xmsg").textContent = "Másold ki a fenti kódot."; }
  } else if (b.id === "imp") {
    try {
      const d = await importCode($("#code").value), m = mergeStates(states(), d.states);
      store.data.states = m.states; store.save(); S.queue = null; render(false);
      $("#xmsg").textContent = m.taken ? `Betöltve: ${m.taken} kártya állapota frissült.` : "Itt már minden ugyanolyan friss vagy frissebb.";
    } catch (e) { $("#xmsg").textContent = e.message; }
  }
});
$("#main").addEventListener("change", (ev) => { const f = ev.target.dataset.f; if (f) { S.filter[f] = ev.target.value; render(false); $(`[data-f=${f}]`).focus(); } });
$("#nav").addEventListener("click", (ev) => { const v = ev.target.closest("button")?.dataset.v; if (v) { S.view = v; S.queue = null; S.detail = null; S.msg = ""; render(); } });
document.addEventListener("keydown", (e) => {
  if (e.metaKey || e.ctrlKey || e.altKey || !S.queue || S.view !== "ma" || /^(INPUT|TEXTAREA|SELECT|SUMMARY)$/.test(e.target.tagName)) return;
  if (e.key === " " && S.side === "front") { e.preventDefault(); flip(); }
  else if (/^[1-4]$/.test(e.key) && S.side === "back") { e.preventDefault(); doRate(+e.key); }
});

// --- telefonos / asztali nézet, egy kódbázis -----------------------------------
const WIDE = 1040;
function scaleIt() {
  const vw = $("#view"), sc = $("#screen");
  if (!vw.classList.contains("scaled")) return;
  const k = vw.clientWidth / WIDE;
  sc.style.transform = `scale(${k})`;
  vw.style.height = Math.ceil(sc.offsetHeight * k) + "px";
}
function applyMode() {
  const vw = $("#view"), sc = $("#screen"), w = document.documentElement.clientWidth;
  sc.className = S.mode; sc.style.transform = ""; vw.style.height = "";
  vw.className = S.mode === "ph" && w >= 560 ? "framed" : S.mode === "dt" && w < 900 ? "scaled" : "";
  $("#mode").textContent = S.mode === "ph" ? "Asztali nézet" : "Telefonos nézet";
  scaleIt();
}
$("#mode").onclick = () => { S.mode = S.mode === "ph" ? "dt" : "ph"; store.data.settings.mode = S.mode; store.save(); applyMode(); render(); };
new ResizeObserver(scaleIt).observe($("#screen"));
let rz = 0;
addEventListener("resize", () => { clearTimeout(rz); rz = setTimeout(applyMode, 120); });
let day = now();
document.addEventListener("visibilitychange", () => { if (!document.hidden && now() !== day) { day = now(); if (!S.queue) render(false); } });

async function boot() {
  const small = matchMedia("(max-width: 760px)").matches || (matchMedia("(pointer: coarse)").matches && innerWidth < 1000);
  S.mode = store.data.settings.mode || (small ? "ph" : "dt");
  applyMode();
  try {
    const [r] = await Promise.all([fetch("data/cards.json", { cache: "no-cache" }), loadFigures()]);
    if (!r.ok) throw new Error("HTTP " + r.status);
    CARDS = (await r.json()).cards;
  } catch (e) {
    $("#main").innerHTML = '<h1>Nem töltődtek be a kártyák</h1><p class="lede">Ellenőrizd az internetkapcsolatot, aztán töltsd újra az oldalt. A haladásod megvan.</p>';
    console.error(e);
    return;
  }
  PLAY = D.playable(CARDS, hasFigure);
  render();
}
boot();
