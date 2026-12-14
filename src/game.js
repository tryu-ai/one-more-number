(() => {
  "use strict";
  const byId = (id) => document.getElementById(id);
  const { z, deck, lang, initial, title, site, up, hero } = JSON.parse(byId("config").textContent);
  const base = new URL(up, location.href);
  const file = location.protocol === "file:";
  const text = (s) =>
    String(s).replace(
      /[&<>"']/g,
      (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c],
    );
  const all = (sel) => [...document.querySelectorAll(sel)];
  const url = (n, locale = lang) => locale + "/" + deck[n].id + "/";
  const remote = (p) => new URL(p, site).href;
  const here = (p) => (file ? remote(p) : new URL(p, base).href);
  const zones = ["step1", "step2", "step3"];
  const params = new URL(location.href).searchParams;
  const validSeed = (s) => s && /^[1-9]\d{5}$/.test(s);
  function newSeed() {
    const value =
      typeof crypto !== "undefined" && crypto.getRandomValues
        ? crypto.getRandomValues(new Uint32Array(1))[0]
        : (Math.random() * 4294967296) >>> 0;
    return String(100000 + (value % 900000));
  }
  let seed = validSeed(params.get("round")) ? params.get("round") : newSeed();
  let view = initial,
    phase = 0,
    check = -1,
    active = -1;
  const scores = new Map();
  let toastId;
  const toast = (s) => {
    clearTimeout(toastId);
    byId("toast").textContent = s;
    byId("toast").classList.add("visible");
    toastId = setTimeout(() => byId("toast").classList.remove("visible"), 2600);
  };
  async function copy(s, done) {
    try {
      if (!navigator.clipboard?.writeText) throw Error();
      await navigator.clipboard.writeText(s);
      toast(done);
    } catch (_) {
      window.prompt(z.copy, s);
    }
  }
  function order(n) {
    let k = (Number(seed) ^ Math.imul(n + 7, 0x9e3779b1)) >>> 0;
    const next = () => {
      k ^= k << 13;
      k ^= k >>> 17;
      k ^= k << 5;
      return k >>> 0;
    };
    next();
    next();
    let positions = [0, 1, 2];
    for (let i = 2; i > 0; --i) {
      const j = next() % (i + 1);
      [positions[i], positions[j]] = [positions[j], positions[i]];
    }
    return { positions, world: (next() >>> 13) & 1 };
  }
  const current = () => deck[view];
  const world = () => order(view).world;
  const total = () => [...scores.values()].reduce((a, b) => a + b.ask + b.judge, 0);
  const shared = () => remote(url(view)) + "?round=" + seed;
  const labels = [z.yes, z.no, z.unable];
  function syncAnchors() {
    byId("seed").textContent = z.round + " " + seed;
    byId("perma").href = here(url(view));
    const card = byId("poster");
    card.href = here(url(view) + "pair.png");
    if (file) {
      card.removeAttribute("download");
      card.target = "_blank";
      card.querySelector("span").textContent = "↗";
    } else {
      card.download = `one-more-${current().id}-${lang}.png`;
    }
    document.querySelector(".locale").href =
      here(url(view, lang === "en" ? "zh" : "en")) + "?round=" + seed;
    all(".casepick").forEach((a, n) => {
      a.setAttribute("aria-current", n === view ? "true" : "false");
      a.href = here(url(n));
      const s = scores.get(n);
      a.querySelector(".scorebadge").textContent = s ? s.ask + s.judge + "/2" : "↗";
      a.classList.toggle("solved", !!s);
    });
    byId("tally").textContent = total();
    byId("num").textContent = current().number;
    byId("dots").innerHTML = deck
      .map((_, i) => `<i class="${i === view ? "now " : ""}${scores.has(i) ? "done" : ""}"></i>`)
      .join("");
  }
  function prepare() {
    for (const a of all(".file-link")) {
      const target = new URL(a.href);
      const local = target.href.slice(base.href.length).replace(/index\.html$/, "");
      a.href = file ? remote(local) : target.href;
      if (file && a.hasAttribute("download")) {
        a.removeAttribute("href");
        a.removeAttribute("download");
        a.textContent = z.offline;
      }
    }
    if (file) for (const a of all(".casepick")) a.href = "#play";
    if (!file) {
      const state = { n: initial, seed };
      try {
        history.replaceState(state, "", location.href);
      } catch (_) {}
    }
  }
  function focusAt(node, scroll = true) {
    node.setAttribute("tabindex", "-1");
    node.focus({ preventScroll: true });
    if (scroll) {
      const rect = node.getBoundingClientRect();
      if (rect.top < 0 || rect.bottom > innerHeight - 16)
        node.scrollIntoView({ block: "start", behavior: "instant" });
    }
  }
  function renderIntro() {
    const c = current();
    byId("brief").innerHTML =
      `<div class="tagrow"><span class="eyebrow topic ${c.theme}">${c.topic}</span><span>${c.tag}</span></div>
    <h1 class="case-title" tabindex="-1">${text(c.title)}</h1>
    <div class="plate"><div><div class="mass">${text(c.stat)}</div><div class="unit">${text(c.caption)}</div></div>${c.art}</div>
    <p class="setup">${text(c.head)}</p>
    <p class="rule"><b>${z.context}</b><span>${text(c.rule)}</span></p>`;
  }
  function steps() {
    return `<div class="steps">${zones.map((q, i) => `<span class="${i === phase ? "on" : i < phase ? "was" : ""}" ${i === phase ? 'aria-current="step"' : ""}><b>${i < phase ? "✓" : i + 1}</b>${z[q]}</span>`).join("")}</div>`;
  }
  function menu(values) {
    return `<div class="menu">${values.map((v, i) => `<button type="button" class="option" data-pick="${i}"><kbd>${i + 1}</kbd><span>${text(v)}</span><span class="arrow" aria-hidden="true">↗</span></button>`).join("")}</div>`;
  }
  function ask() {
    const c = current();
    const values = order(view).positions.map((n) => c.choices[n]);
    return `<h2 id="question">${z.pick}</h2><p class="prompt">${z.hint}</p>${menu(values)}
        <div class="asidehint"><span>${scores.has(view) ? z.firstOnly : z.logic}</span></div>`;
  }
  function evidence() {
    const c = current();
    return `<div class="sheet"><small>${z.record}</small><b>${text(c.q[check])}</b><p>${text(c.answers[check][world()])}</p></div>`;
  }
  function judge() {
    return `${evidence()}<h2 id="question">${z.judge}</h2>
        <p class="prompt">${z.limited}</p><div class="recap"><strong>${z.context} · </strong>${text(current().rule)}</div>${menu(labels)}`;
  }
  function grade() {
    return { ask: Number(check === 0), judge: Number(active === (check === 0 ? world() : 2)) };
  }
  function nextButton() {
    return `<button class="go" data-act="continue">${scores.size === 12 ? z.wrap : z.next} <span aria-hidden="true">→</span></button>`;
  }
  function explain() {
    const g = grade();
    const summary = g.ask ? (g.judge ? z.full : z.half) : g.judge ? z.wise : z.guess;
    return `<div class="points"><strong>${g.ask + g.judge}</strong> / 2</div><h2 id="question">${summary}</h2>
        <p>${z.yourChoice} · ${labels[active]}<br>${z.correct} · ${labels[check === 0 ? world() : 2]}</p>
        ${evidence()}
        <div class="readrow"><a class="go" href="#compare">${z.debrief} <span aria-hidden="true">↓</span></a>
        <button class="quiet" data-act="continue">${scores.size === 12 ? z.wrap : z.next} →</button></div>`;
  }
  function debrief() {
    const c = current();
    const boxes = [world(), 1 - world()]
      .map((v, k) => {
        const meta = Number.isInteger(c.real) && c.real === v ? z.noted : z.invent;
        return `<section class="world w${v}"><div class="kind"><b>${k ? z.other : z.yours}</b><small>${meta}</small></div>
       <span class="seal">${labels[v]}</span>
       <h3>${text(c.results[v])}</h3><p class="muted">${text(c.label)}</p>
       <p>${text(c.answers[0][v])}</p>${c.charts[v]}<p class="arithmetic">${text(c.math[v])}</p></section>`;
      })
      .join("");
    const target = c.source
      ? `<a class="go small" href="${c.source}" target="_blank" rel="noopener noreferrer">${z.open} ↗</a>`
      : "";
    return `<section id="compare" class="debrief">
      <span class="eyebrow">${z.key}</span><h2>${text(c.q[0])}</h2><div class="worlds">${boxes}</div>
      <div class="lesson"><div><b>${z.explain}</b><p>${text(c.why)}</p>
       <details class="otherfacts"><summary>${z.answered} · ${z.record}</summary>${[1, 2].map((i) => `<p><b>${text(c.q[i])}</b><br>${text(c.answers[i][0])}</p>`).join("")}</details></div>
       <div><b>${z.tip}</b><p class="takeaway">${text(c.tip)}</p>${target}</div></div>
      <div class="readrow">${nextButton()}<button class="quiet" data-act="practice">${z.try}</button></div>
      <aside class="origin"><b>${z.credit}</b><p>${text(c.credit)}</p>${c.refs}</aside></section>`;
  }
  function paint(start = false) {
    if (start) renderIntro();
    byId("station").innerHTML =
      `<div class="askbox" data-phase="${phase}">${steps()}${[ask, judge, explain][phase]()}</div>`;
    byId("reveal").innerHTML = phase === 2 ? debrief() : "";
    syncAnchors();
  }
  function show(n, navigate = true, force = false) {
    view = n;
    const score = scores.get(view);
    phase = !force && score ? 2 : 0;
    check = phase === 2 ? score.check : -1;
    active = phase === 2 ? score.answer : -1;
    if (!file && navigate) {
      try {
        history.pushState({ n, seed }, "", here(url(n)) + "?round=" + seed);
      } catch (_) {}
    }
    document.title = current().title + " · " + title;
    paint(true);
    focusAt(document.querySelector(".case-title"), false);
    window.scrollTo({ top: 0, behavior: "instant" });
  }
  function choose(n) {
    if (phase === 0) {
      check = order(view).positions[n];
      phase = 1;
    } else if (phase === 1) {
      active = n;
      phase = 2;
      if (!scores.has(view)) scores.set(view, { ...grade(), check, answer: n });
    } else return;
    paint();
    focusAt(byId("question"), false);
    const box = byId("station");
    if (
      box.getBoundingClientRect().bottom > innerHeight - 16 ||
      box.getBoundingClientRect().top < 0
    )
      box.scrollIntoView({ block: "start", behavior: "instant" });
  }
  function resume() {
    const indexes = Array.from({ length: 12 }, (_, i) => (view + i + 1) % 12);
    const j = indexes.find((i) => !scores.has(i));
    if (j === undefined) results();
    else show(j);
  }
  function results() {
    const host = byId("results");
    const stats = ["ask", "judge"].map((k) => [...scores.values()].filter((x) => x[k]).length);
    host.innerHTML = `<div class="kind"><span>${z.report} · ${scores.size}/12</span><button class="close" data-act="close" aria-label="${z.close}">×</button></div>
      <h2 id="rtitle">${z.roundDone}</h2><div class="points"><strong>${total()}</strong> / 24</div>
      <div class="scrow"><span>${z.qtotal}</span><b>${stats[0]} / ${scores.size || "–"}</b></div>
      <div class="scrow"><span>${z.jtotal}</span><b>${stats[1]} / ${scores.size || "–"}</b></div>
      <p>${z.point}</p><p class="muted">${z.memory}</p>
      <div class="readrow"><button class="go" data-act="${scores.size < 12 ? "close" : "refresh"}">${scores.size < 12 ? z.replay : z.more}</button>
      <button class="quiet" data-act="share-score">${z.scorecopy}</button></div>
      <p id="ack" role="status"></p>`;
    host.showModal();
  }
  async function shareScore() {
    const s =
      title +
      " · " +
      z.score +
      " " +
      total() +
      "/24 · " +
      z.checkdone +
      " " +
      scores.size +
      "/12\n" +
      shared();
    try {
      await navigator.clipboard.writeText(s);
      byId("ack").textContent = z.scorecopied;
    } catch (_) {
      byId("ack").textContent = s;
    }
  }
  function handleAction(a) {
    switch (a) {
      case "continue":
        resume();
        break;
      case "practice":
        show(view, false, true);
        break;
      case "close":
        byId("results").close();
        break;
      case "share-score":
        shareScore();
        break;
      case "refresh":
        if (!window.confirm(z.newConfirm)) break;
        byId("results").close();
        scores.clear();
        seed = newSeed();
        show(0);
        break;
    }
  }
  document.addEventListener("click", (e) => {
    const b = e.target.closest("button,a");
    if (!b || e.ctrlKey || e.metaKey || e.shiftKey || e.altKey) return;
    if (b.dataset.pick !== undefined) choose(Number(b.dataset.pick));
    if (b.dataset.case !== undefined) {
      e.preventDefault();
      show(Number(b.dataset.case));
    }
    if (b.dataset.act) handleAction(b.dataset.act);
  });
  document.addEventListener("keydown", (e) => {
    if (
      !/^[1-3]$/.test(e.key) ||
      e.repeat ||
      e.altKey ||
      e.metaKey ||
      e.ctrlKey ||
      e.shiftKey ||
      document.querySelector("dialog[open]") ||
      phase === 2
    )
      return;
    const rect = byId("station").getBoundingClientRect();
    if (rect.bottom <= 0 || rect.top > innerHeight) return;
    e.preventDefault();
    choose(Number(e.key) - 1);
  });
  byId("balance").addEventListener("click", results);
  byId("how").addEventListener("click", () => byId("help").showModal());
  byId("copy").addEventListener("click", () => copy(shared(), z.copied));
  addEventListener("popstate", (e) => {
    const state = e.state;
    if (
      state &&
      Number.isInteger(state.n) &&
      state.n >= 0 &&
      state.n < 12 &&
      validSeed(state.seed)
    ) {
      if (state.seed !== seed) {
        seed = state.seed;
        scores.clear();
      }
      show(state.n, false);
    }
  });
  prepare();
  paint();
  document.body.classList.add("enhanced");
})();
