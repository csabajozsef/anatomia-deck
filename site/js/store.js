// A haladás mentése és átvitele. A tárhely lehet localStorage vagy (ha az nem elérhető) memória.
export const KEY = "anatomia-deck-v1";
const PREFIX = "AD1.";

// A /teszt/ (lab ág) ugyanazon a címen fut: külön kulcs kell, hogy a próbálgatás ne írja át az éles haladást.
export const keyFor = (pathname) => (/\/teszt(\/|$)/.test(pathname) ? KEY + "-teszt" : KEY);

const clean = (d) => ({
  states: d && typeof d.states === "object" && d.states && !Array.isArray(d.states) ? d.states : {},
  settings: d && typeof d.settings === "object" && d.settings && !Array.isArray(d.settings) ? d.settings : {},
});

export function openStore(storage, key = KEY) {
  let mem = clean(null), persistent = true;
  try { mem = clean(JSON.parse(storage.getItem(key) || "{}")); storage.setItem(key, JSON.stringify(mem)); } catch { persistent = false; }
  return {
    data: mem,
    get persistent() { return persistent; },
    save() { try { storage.setItem(key, JSON.stringify(mem)); persistent = true; } catch { persistent = false; } },
  };
}

const pipe = async (bytes, stream) => new Uint8Array(await new Response(new Blob([bytes]).stream().pipeThrough(stream)).arrayBuffer());

export async function exportCode(data) {
  const z = await pipe(new TextEncoder().encode(JSON.stringify(clean(data))), new CompressionStream("deflate-raw"));
  let s = "";
  for (const b of z) s += String.fromCharCode(b);
  return PREFIX + btoa(s).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
}

const DATE = /^\d{4}-\d{2}-\d{2}$/;
const validState = (s) => s && typeof s === "object" && ["reps", "ease", "ivl", "lapses"].every((k) => Number.isFinite(s[k])) && DATE.test(s.due || "") && DATE.test(s.last || "");

export async function importCode(code) {
  const c = code.replace(/\s+/g, "");
  if (!c.startsWith(PREFIX)) throw new Error("Ez nem haladáskód (AD1. kezdetű szöveg kell).");
  let d;
  try {
    const bin = atob(c.slice(PREFIX.length).replace(/-/g, "+").replace(/_/g, "/"));
    d = clean(JSON.parse(new TextDecoder().decode(await pipe(Uint8Array.from(bin, (x) => x.charCodeAt(0)), new DecompressionStream("deflate-raw")))));
  } catch { throw new Error("A kód hiányos vagy sérült. Másold ki újra az egészet."); }
  d.states = Object.fromEntries(Object.entries(d.states).filter(([, s]) => validState(s)));
  return d;
}

// Kártyánként a később értékelt állapot marad meg, így egyik eszköz haladása sem vész el.
export function mergeStates(mine, theirs) {
  const out = { ...mine };
  let taken = 0;
  for (const [id, s] of Object.entries(theirs)) {
    if (!out[id] || (s.t || 0) > (out[id].t || 0)) { out[id] = s; taken++; }
  }
  return { states: out, taken };
}
