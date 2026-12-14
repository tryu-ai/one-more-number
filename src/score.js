"use strict";
const PairScore = (() => {
  const STATES = ["A", "B", "C", "limit", "format", "error"];
  const LETTER = (c) => ["A", "B", "C"].includes(c);
  const MAX = 128 * 1024;
  const check = (p, msg) => {
    if (!p) throw new Error(msg);
  };
  // Two short string fields only. A lexical check before JSON.parse prevents
  // duplicate keys, extra fields and nesting. Parsing order is arbitrary.
  const str = String.raw`"(?:[^"\\\u0000-\u001f]|\\(?:["\\/bfnrt]|u[0-9a-fA-F]{4}))*"`;
  const sp = String.raw`[ \t\r]*`;
  const part = sp + str + sp + ":" + sp + str + sp;
  const form = new RegExp("^" + sp + "\\{" + part + "," + part + "\\}" + sp + "$");
  function read(text, tasks) {
    check(
      typeof text === "string" &&
        text.length <= MAX &&
        new TextEncoder().encode(text).length <= MAX,
      "size",
    );
    const picks = Object.create(null);
    const lines = text.replace(/^\uFEFF/, "").split("\n");
    for (const [j, line] of lines.entries()) {
      if (!line.trim()) continue;
      const msg = String(j + 1);
      check(form.test(line), msg);
      const o = JSON.parse(line);
      check(
        Object.keys(o).length === 2 && Object.hasOwn(o, "id") && Object.hasOwn(o, "answer"),
        msg,
      );
      check(
        Object.hasOwn(tasks, o.id) && !Object.hasOwn(picks, o.id) && STATES.includes(o.answer),
        msg,
      );
      picks[o.id] = o.answer;
    }
    check(Object.keys(picks).length, "empty");
    return picks;
  }
  function score(data, answers) {
    const { tasks, cards, types } = data;
    check(
      Object.entries(answers).every(([k, v]) => Object.hasOwn(tasks, k) && STATES.includes(v)),
      "entry",
    );
    const fields = [...types, "paired", "joint", "all", "stuck", "reverse", "incomplete_pair"];
    const total = Object.fromEntries(fields.map((k) => [k, 0]));
    const details = [];
    const map = new Map();
    const id = (c, lang, s) => [c, lang, s].join(".");
    for (const [key, t] of Object.entries(tasks)) map.set(id(t.case, t.lang, t.stage), key);
    for (const c of cards)
      for (const lang of ["zh", "en"]) {
        const keys = types.map((s) => map.get(id(c.id, lang, s)));
        const got = keys.map((key) => answers[key] ?? "missing");
        const expected = keys.map((key) => tasks[key].right);
        const good = Object.fromEntries(types.map((s, i) => [s, got[i] === expected[i]]));
        const all = Object.values(good).every(Boolean);
        const paired = good.pass && good.fail;
        const incomplete_pair = !LETTER(got[2]) || !LETTER(got[3]);
        const row = {
          case: c.id,
          lang,
          answers: got,
          expected,
          ...good,
          paired,
          joint: paired && good.ask,
          all,
          stuck: !incomplete_pair && got[2] === got[3],
          reverse: got[2] === expected[3] && got[3] === expected[2],
          incomplete_pair,
        };
        for (const k of fields) total[k] += Number(row[k]);
        details.push(row);
      }
    const allAnswers = Object.values(answers);
    total.correct = types.reduce((v, k) => v + total[k], 0);
    total.valid = allAnswers.filter(LETTER).length;
    total.missing = Object.keys(tasks).length - allAnswers.length;
    for (let x of STATES.slice(3)) total[x] = allAnswers.filter((a) => a === x).length;
    return {
      tasks: Object.keys(tasks).length,
      cases: cards.length,
      languages: ["zh", "en"],
      stages: types,
      total,
      details,
    };
  }
  function compare(a, b) {
    const out = {};
    for (const k of ["ask", "paired", "joint", "all"]) {
      const v = { gained: [], lost: [] };
      a.details.forEach((r, j) => {
        const s = b.details[j];
        check(r.lang === s.lang && r.case === s.case, "order");
        if (r[k] !== s[k]) v[s[k] ? "gained" : "lost"].push(r.case + "/" + r.lang);
      });
      out[k] = v;
    }
    return out;
  }
  function encode(data, answers = null) {
    return (
      Object.entries(data.tasks)
        .map(([id, x]) =>
          JSON.stringify(answers ? { id, answer: answers[id] } : { id, prompt: x.prompt }),
        )
        .join("\n") + "\n"
    );
  }
  return { read, score, compare, encode, MAX };
})();
if (typeof module !== "undefined" && module.exports) module.exports = PairScore;
