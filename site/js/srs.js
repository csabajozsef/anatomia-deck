// Ismétlési algoritmus (SM-2-szerű), a vizsga dátumához igazítva.
// Böngészőben és Node-ban is fut (ES modul), a tesztek: tests/js/srs.test.mjs

export const TYPE_ORDER = ["origin", "insertion", "tap", "function", "list", "reverse", "tetel"];
export const RATING = { AGAIN: 1, HARD: 2, GOOD: 3, EASY: 4 };

const DAY = 86400000;

// "YYYY-MM-DD" a helyi naptár szerint (nem UTC)
export function ymd(d) {
  const x = typeof d === "string" ? parseYmd(d) : d;
  const m = String(x.getMonth() + 1).padStart(2, "0");
  const day = String(x.getDate()).padStart(2, "0");
  return `${x.getFullYear()}-${m}-${day}`;
}
export function parseYmd(s) {
  const [y, m, d] = s.split("-").map(Number);
  return new Date(y, m - 1, d);
}
export function addDays(s, n) {
  const d = parseYmd(s);
  d.setDate(d.getDate() + n);
  return ymd(d);
}
export function daysBetween(a, b) {
  return Math.round((parseYmd(b) - parseYmd(a)) / DAY);
}

export function newState() {
  return { reps: 0, ease: 2.5, ivl: 0, due: null, lapses: 0, last: null, hash: null };
}

// Egy értékelés után az új állapot.
// weight < 1: „nem életbevágó” kártya, hosszabb időközökkel jön elő.
export function rate(state, rating, today, exam, weight = 1, hash = null) {
  const s = { ...newState(), ...state };
  let ivl;
  if (rating === RATING.AGAIN) {
    s.lapses += 1;
    s.reps = 0;
    s.ease = Math.max(1.3, s.ease - 0.2);
    ivl = 0;
  } else {
    if (rating === RATING.HARD) {
      ivl = Math.max(1, Math.round(Math.max(1, s.ivl) * 1.2));
      s.ease = Math.max(1.3, s.ease - 0.15);
    } else if (rating === RATING.GOOD) {
      ivl = s.reps === 0 ? 1 : s.reps === 1 ? 3 : Math.round(s.ivl * s.ease);
    } else {
      ivl = s.reps === 0 ? 3 : Math.round(Math.max(1, s.ivl) * s.ease * 1.3);
      s.ease += 0.15;
    }
    s.reps += 1;
    ivl = Math.max(1, Math.round(ivl / Math.max(0.1, weight)));
    if (exam) {
      const left = daysBetween(today, exam);
      // semmi ne essen a vizsga utánra: legkésőbb a vizsga előtti 2. napra
      if (left > 2) ivl = Math.min(ivl, left - 2);
      else ivl = 1;
    }
  }
  s.ivl = ivl;
  s.due = addDays(today, ivl);
  s.last = today;
  if (isExamMode(today, exam)) s.examSeen = exam; // a vizsga előtti teljes körben már sorra került
  if (hash) s.hash = hash;
  return s;
}

export function isExamMode(today, exam, days = 3) {
  if (!exam) return false;
  const left = daysBetween(today, exam);
  return left >= 0 && left <= days;
}

// Egy izom „megy”, ha az eredés/tapadás/funkció kártyáit már legalább egyszer „Jó”-ra értékelted.
function muscleKnown(muscle, cards, states) {
  const own = cards.filter((c) => c.muscle === muscle && ["origin", "insertion", "function"].includes(c.type));
  if (!own.length) return true; // nincs anatómiai kártyája: nem blokkol
  return own.every((c) => (states[c.id]?.reps || 0) >= 1);
}

export function isUnlocked(card, cards, states) {
  if (card.type !== "tetel") return true;
  return (card.muscles || []).every((m) => muscleKnown(m, cards, states));
}

// A mai sor: esedékes kártyák + legfeljebb newLimit új kártya.
// A módosult tartalmú kártya (hash eltér) ma újra előjön.
export function buildQueue(cards, states, today, exam, newLimit = 20) {
  const due = [];
  const fresh = [];
  const exam_mode = isExamMode(today, exam);
  for (const c of cards) {
    const st = states[c.id];
    if (!st || !st.due) {
      if (isUnlocked(c, cards, states)) fresh.push(c);
      continue;
    }
    const changed = st.hash && c.hash && st.hash !== c.hash;
    const examPass = exam_mode && (!st.last || daysBetween(st.last, today) >= 1) && st.examSeen !== exam;
    if (st.due <= today || changed || examPass) due.push({ card: c, changed: !!changed });
  }
  const order = (c) => TYPE_ORDER.indexOf(c.type);
  fresh.sort((a, b) => (b.weight ?? 1) - (a.weight ?? 1) || order(a) - order(b) || a.id.localeCompare(b.id));
  due.sort((a, b) => (states[a.card.id].due || "").localeCompare(states[b.card.id].due || "") || order(a.card) - order(b.card));
  return {
    due: due.map((d) => ({ ...d.card, changed: d.changed })),
    fresh: fresh.slice(0, newLimit),
    examMode: exam_mode,
    daysLeft: exam ? daysBetween(today, exam) : null,
  };
}
