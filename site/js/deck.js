// A deck böngészőfüggetlen része: napi sor, szűrők, összesítések. Tesztek: tests/js/deck.test.mjs
import { buildQueue, rate, RATING, daysBetween } from "./srs.js";

export const EXAM = "2027-01-12";
export const NEW_PER_DAY = 20;

export const slugOf = (card) => card.id.split(":")[0];

// Mely ízületekre hat az izom (csak a böngészés szűrőjéhez).
export const JOINTS = {
  "váll": ["pectoralis-major", "latissimus-dorsi", "triceps-brachii", "biceps-brachii", "deltoideus", "supraspinatus", "infraspinatus", "teres-minor", "subscapularis", "teres-major", "coracobrachialis"],
  "lapocka és kulcscsont": ["trapezius", "rhomboideus", "levator-scapulae", "pectoralis-minor", "subclavius", "serratus-anterior"],
  "könyök": ["triceps-brachii", "biceps-brachii", "brachialis"],
  "törzs": ["transversus-abdominis", "obliquus-internus-abdominis", "obliquus-externus-abdominis", "rectus-abdominis", "erector-spinae", "quadratus-lumborum", "iliopsoas"],
  "csípő": ["quadriceps-femoris", "gluteus-maximus", "gluteus-medius", "gluteus-minimus", "tensor-fasciae-latae", "iliopsoas", "semitendinosus", "semimembranosus", "biceps-femoris", "pectineus", "adductor-longus", "adductor-brevis", "adductor-magnus", "gracilis", "sartorius", "kis-csipokoruli-izmok"],
  "térd": ["quadriceps-femoris", "semitendinosus", "semimembranosus", "biceps-femoris", "gracilis", "sartorius", "tensor-fasciae-latae", "triceps-surae"],
  "boka": ["triceps-surae", "tibialis-anterior", "peroneus-longus", "peroneus-brevis"],
};

// A vizsga után nincs mihez igazítani az időközöket.
export const examFor = (today) => (daysBetween(today, EXAM) >= 0 ? EXAM : null);

// A „bökd meg” kártyához ábra kell: amíg nincs, a kártya nem kerül sorra.
export const playable = (cards, hasFigure) => cards.filter((c) => !c.needs_figure || hasFigure(slugOf(c)));

export const introducedToday = (states, today) => Object.values(states).filter((s) => s.first === today).length;

export function todayQueue(cards, states, today, extra = 0) {
  const left = Math.max(0, NEW_PER_DAY + extra - introducedToday(states, today));
  return buildQueue(cards, states, today, examFor(today), left);
}

export function answer(card, prev, rating, today, now = Date.now()) {
  const s = rate(prev, rating, today, examFor(today), card.weight ?? 1, card.hash);
  return { ...s, first: prev?.first || today, t: now };
}

export const nextLabel = (card, prev, rating, today) => {
  const n = answer(card, prev, rating, today).ivl;
  return n === 0 ? "még ma" : `${n} nap`;
};

// Az „Újra” kártya pár kártyával később visszajön.
export function advance(queue, rating, gap = 6) {
  const [c, ...rest] = queue;
  if (rating === RATING.AGAIN) rest.splice(Math.min(gap, rest.length), 0, { ...c, changed: false });
  return rest;
}

export function isChanged(card, state) {
  return !!(state && state.hash && card.hash && state.hash !== card.hash);
}

export const known = (s) => (s?.reps || 0) >= 1;

export function progress(cards, states) {
  const seen = cards.filter((c) => states[c.id]).length, ok = cards.filter((c) => known(states[c.id])).length;
  return { total: cards.length, seen, known: ok };
}

export function tetelCards(cards, tetel) {
  return cards.filter((c) => c.id === tetel.id || (c.muscle && tetel.muscles.includes(c.muscle)));
}

const mentions = (tetel, hu) => [...tetel.back.synergists, ...tetel.back.antagonists].join(" ").toLowerCase().includes(hu.toLowerCase());

export function filterMuscles(muscles, cards, { tetel = "", joint = "", level = "" } = {}) {
  const t = tetel && cards.find((c) => c.type === "tetel" && String(c.tetel) === String(tetel));
  return muscles.filter((m) => (!t || t.muscles.includes(m.la) || mentions(t, m.hu)) && (!joint || JOINTS[joint].includes(m.slug)) && (!level || (level === "core") === (m.level === "core")));
}

export function muscleList(cards) {
  const out = new Map();
  for (const c of cards) {
    if (!c.muscle) continue;
    const slug = slugOf(c);
    if (!out.has(slug)) out.set(slug, { slug, hu: c.front.hu, la: c.muscle, level: c.level, cards: [] });
    out.get(slug).cards.push(c);
  }
  return [...out.values()].sort((a, b) => a.hu.localeCompare(b.hu, "hu"));
}
