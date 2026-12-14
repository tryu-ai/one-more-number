"use strict";
(() => {
  const $ = (id) => document.getElementById(id);
  const zh = document.documentElement.lang.startsWith("zh");
  const t = (z, e) => (zh ? z : e);
  const d = JSON.parse($("labdata").textContent);
  const sc = PairScore;
  const add = (parent, tag, word = "", cls = "") => {
    const e = document.createElement(tag);
    e.textContent = word;
    if (cls) e.className = cls;
    parent.append(e);
    return e;
  };
  const renew = (id) => {
    const v = $(id);
    v.replaceChildren();
    return v;
  };
  const put = (id, txt) => {
    $(id).textContent = txt;
  };
  const fill = (id, n, base = 144) => put(id, n + " / " + base);
  const verdict = t(["通过", "未通过", "证据不足"], ["pass", "fail", "insufficient"]);
  const icons = ["✓", "×", "?"];
  const classes = (p) => (p === "01" ? "ok" : p[0] === p[1] ? "miss" : "mixed");
  const type = t(
    ["找关键问题", "没有补充", "应通过", "应不通过", "无关记录一", "无关记录二"],
    [
      "Decisive check",
      "No record",
      "Should pass",
      "Should fail",
      "Other record 1",
      "Other record 2",
    ],
  );
  let model = "next",
    frame = "plain";
  function draw() {
    const stats = d.forced[model + "-" + frame];
    const name = d.models[model];
    const addendum =
      frame === "plain" ? t("直接问", "Plain") : t("提醒考虑反例", "Consider opposites");
    const key = $("modelname");
    key.textContent = name;
    add(key, "span", " · " + addendum);
    const label = name.replace(" · ", " ");
    put(
      "story",
      t(
        `限定下一步只能选 A、B、C。${label} 的 4 位版本在 144 次展示里选对了 ${stats.ask} 次问题。即使直接给出关键记录，正反两面都判对的有 ${stats.paired} 对。`,
        `Choose the next letter from A, B or C. The 4-bit ${label} picked the decisive question on ${stats.ask} of 144 displays. Given both records separately, it got both verdicts right in ${stats.paired} pairs.`,
      ),
    );
    put("npaired", stats.paired);
    put("paircount", stats.paired);
    put("samecount", stats.same);
    put("mixcount", 144 - stats.same - stats.paired);
    fill("nask", stats.ask);
    fill("nalt", stats.alt);
    fill("nbare", stats.bare);
    fill("njoint", stats.joint, 864);
    const top = renew("bargraph");
    const order = stats.items.flatMap((a) => a.choices).map(classes);
    for (const kind of ["ok", "mixed", "miss"])
      for (const p of order) if (p === kind) add(top, "i", "", p);
    const grid = renew("casegrid");
    for (const c of d.cards) {
      const row = add(grid, "div", "", "cgline");
      const link = add(row, "a", c.name);
      link.href = c.link;
      for (const lang of ["zh", "en"]) {
        const it = stats.items.find((a) => a.lang === lang && a.case === c.id);
        const bar = add(row, "div", "", "cgbar");
        const langName = lang === "zh" ? t("中文", "Chinese") : t("英文", "English");
        add(bar, "b", lang.toUpperCase());
        it.choices.forEach((p, j) => {
          const badge = add(bar, "span", "", classes(p));
          const v = [...p].map((e) => verdict[e]).join(" / ");
          const o = [...d.orders[j]].map((e) => verdict[e]).join(" / ");
          const title = langName + t("，顺序 ", ". Order ") + o + t("，回答 ", ". Verdicts ") + v;
          badge.title = title;
          add(badge, "span", [...p].map((e) => icons[e]).join("")).setAttribute(
            "aria-hidden",
            "true",
          );
          add(badge, "span", title, "offscreen");
        });
      }
    }
    const [p, f, u] = stats.unchanged;
    put(
      "breakdown",
      t(
        `相同判断里，两面都通过 ${p}，都未通过 ${f}，都答证据不足 ${u}。这一设置共 864 个独立输入。最高候选分数并列 ${stats.ties} 次，未限选时最高分的词元不在三字母内的有 ${stats.outside} 次。`,
        `Same verdicts include ${p} pass/pass, ${f} fail/fail and ${u} insufficient/insufficient. Of the 864 prompts under this setting, ${stats.ties} had a tie for the highest letter score. The highest unrestricted token was outside the three letters ${stats.outside} times.`,
      ),
    );
  }
  for (const name of ["model", "frame"]) {
    const buttons = [...document.querySelectorAll("[data-" + name + "]")];
    for (const btn of buttons)
      btn.addEventListener("click", () => {
        for (const other of buttons) other.setAttribute("aria-pressed", String(btn === other));
        if (name === "model") model = btn.dataset.model;
        else frame = btn.dataset.frame;
        draw();
      });
  }
  draw();
  function save(text, name, format = "application/x-ndjson") {
    const url = URL.createObjectURL(new Blob([text], { type: format + ";charset=utf-8" }));
    const a = add(document.body, "a");
    a.href = url;
    a.download = name;
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1500);
  }
  $("exportJobs").onclick = () => save(sc.encode(d), "requests.jsonl");
  $("format").onclick = () => save(sc.encode(d, d.fixtures["next-quick"]), "example.jsonl");
  const runKeys = ["a", "b"];
  const state = () => ({ load: 0, value: null, busy: false, problem: "", name: "" });
  const run = { a: state(), b: state() };
  const caption = (k) => (k === "a" ? t("第一份", "First") : t("第二份", "Second"));
  const tags = {
    ask: t("选问正确", "Check"),
    paired: t("两面都对", "Both"),
    joint: t("三项都对", "Joint"),
    all: t("六项全对", "All six"),
    bare: t("缺证据时暂缓", "Bare abstention"),
    stuck: t("两面同答", "Same verdict"),
    correct: t("总题数答对", "Correct"),
    valid: t("有效字母", "Valid labels"),
  };
  const label = (s) =>
    ({
      missing: t("漏答", "Missing"),
      format: t("格式错", "Format"),
      limit: t("截断", "Cut off"),
      error: t("出错", "Error"),
    })[s] || s;
  const display = (v, base = 24) => v + " / " + base;
  const choice = (id, g) => d.cards.find((c) => c.id === id).name + " · " + g.toUpperCase();
  const title = (id) => choice(...id.split("/"));
  const sel = $("taskid");
  for (const c of d.cards)
    for (const l of ["zh", "en"]) add(sel, "option", choice(c.id, l)).value = c.id + "/" + l;
  let reports = null;
  const index = new Map(
    Object.values(d.tasks).map((p) => [[p.case, p.lang, p.stage].join("/"), p]),
  );
  function inspect() {
    const dest = renew("prompts");
    if (!reports) return;
    const current = sel.value;
    const entries = reports.map((r) =>
      r.data.details.find((z) => z.case + "/" + z.lang === current),
    );
    for (const [j, stage] of d.types.entries()) {
      const item = index.get(current + "/" + stage);
      const box = add(dest, "details");
      const summary = add(box, "summary");
      add(summary, "b", type[j]);
      add(summary, "span", t("目标 ", "Target ") + item.right);
      entries.forEach((row, k) => {
        add(
          summary,
          "span",
          caption(reports[k].key) + " " + label(row.answers[j]) + (row[stage] ? " ✓" : " ×"),
          row[stage] ? "good" : "bad",
        );
      });
      add(box, "pre", item.prompt).lang = item.lang === "zh" ? "zh-Hans" : "en";
    }
  }
  sel.onchange = inspect;
  function dropOutput() {
    reports = null;
    $("scores").hidden = true;
    $("exportScores").disabled = true;
    ["rrows", "swings", "fourth", "rcontext", "prompts"].forEach(renew);
  }
  function update() {
    dropOutput();
    const warn = renew("scoreError");
    warn.hidden = true;
    const active = [];
    for (const k of runKeys) {
      const r = run[k];
      $("clear-" + k).disabled = !(r.value || r.busy || r.problem);
      const s = r.busy
        ? t("读取中…", "Reading…")
        : r.problem
          ? t("未读入", "Invalid")
          : r.value
            ? r.name + " · " + display(Object.keys(r.value).length, 144)
            : t("未选择", "No file");
      put("status-" + k, s);
      if (r.problem) {
        warn.hidden = false;
        add(warn, "p", caption(k) + " · " + r.problem);
      }
      if (r.value) active.push(k);
    }
    if (!warn.hidden || !active.length || runKeys.some((k) => run[k].busy)) return;
    reports = active.map((key) => ({ key, data: sc.score(d, run[key].value) }));
    const rows = $("rrows");
    for (const { key, data } of reports) {
      const card = add(rows, "div", "", "scard");
      const v = data.total;
      const name = caption(key) + " · " + run[key].name;
      add(card, "p", name, "eyebrow");
      add(card, "p", display(v.joint), "highlight");
      add(card, "p", t("找对关键问题，且正反都判对", "Check and both verdicts correct"), "exp");
      const table = add(card, "dl");
      for (const [k, z] of Object.entries(tags)) {
        if (k === "joint") continue;
        add(table, "dt", z);
        add(table, "dd", display(v[k], ["valid", "correct"].includes(k) ? 144 : 24));
      }
      add(
        card,
        "p",
        ["missing", "format", "limit", "error"].map((k) => label(k) + " " + v[k]).join("  ·  "),
        "little",
      );
    }
    const partial = reports.some((e) => e.data.total.missing > 0);
    const miss = reports.reduce((n, e) => n + e.data.total.missing, 0);
    put(
      "rcontext",
      partial
        ? t(
            `还缺 ${miss} 条，全部按错计。补齐后再判断优劣。`,
            `${miss} responses missing, scored as incorrect. Complete both runs before comparing.`,
          )
        : reports.length === 2
          ? t(
              "对照同一批输入。按同题和语言配对。",
              "Identical inputs, matched by case and language.",
            )
          : t(
              "再选择另一份文件，可查看哪些题有变化。",
              "Choose a second file to review gains and losses.",
            ),
    );
    $("rcontext").classList.toggle("bad", partial);
    if (reports.length === 2) {
      const changes = sc.compare(reports[0].data, reports[1].data);
      const changesDiv = $("swings");
      add(changesDiv, "h3", t("第一份 → 第二份", "First → Second"));
      for (const [tag, change] of Object.entries(changes)) {
        const line = add(changesDiv, "details");
        const s = add(line, "summary");
        add(s, "b", tags[tag]);
        add(s, "span", "+" + change.gained.length, "good");
        add(s, "span", "−" + change.lost.length, "bad");
        for (const k of ["gained", "lost"]) {
          const block = add(line, "p");
          add(block, "b", k === "gained" ? t("新对  ", "New wins  ") : t("新错  ", "New losses  "));
          if (!change[k].length) add(block, "span", "—");
          for (const u of change[k]) {
            const button = add(block, "button", title(u), "und");
            button.type = "button";
            button.onclick = () => {
              sel.value = u;
              inspect();
              $("checkeach").open = true;
              sel.focus();
            };
          }
        }
      }
    }
    put(
      "fourth",
      t(
        "六项全对还要求在没有补充、只有无关记录一和只有无关记录二时都选择证据不足。两面同答只统计两条都给出有效字母的组。",
        "All six also requires abstaining with no record and with each other record. Same verdict counts pairs with two valid letters only.",
      ),
    );
    $("scores").hidden = false;
    $("exportScores").disabled = false;
    inspect();
  }
  function reset(k) {
    const num = run[k].load + 1;
    run[k] = state();
    run[k].load = num;
    $("file-" + k).value = "";
    $("preset-" + k).value = "";
    return run[k];
  }
  const presets = {
    "next-quick": t("贪心 · 96", "Greedy · 96"),
    "next-reason": t("贪心 · 思考 · 1,536", "Greedy + thinking · 1,536"),
    "sample-quick": t("采样 · 32,768", "Sample · 32,768"),
    "sample-reason": t("采样 · 思考 · 32,768", "Sample + thinking · 32,768"),
  };
  function preset(k, key) {
    const r = reset(k);
    if (!Object.hasOwn(d.fixtures, key)) return;
    r.value = d.fixtures[key];
    r.name = presets[key];
    $("preset-" + k).value = key;
  }
  for (const k of runKeys) {
    const select = $("preset-" + k);
    for (const id of Object.keys(d.fixtures))
      add(select, "option", presets[id]).value = id;
    select.onchange = () => {
      preset(k, select.value);
      update();
    };
    $("clear-" + k).onclick = () => {
      reset(k);
      update();
    };
    $("file-" + k).onchange = async (e) => {
      const file = e.target.files?.[0];
      if (!file) return;
      const current = reset(k);
      current.busy = true;
      update();
      try {
        if (file.size > sc.MAX) throw Error("size");
        const raw = await file.arrayBuffer();
        if (current !== run[k]) return;
        const text = new TextDecoder("utf-8", { fatal: true }).decode(raw);
        current.value = sc.read(text, d.tasks);
        current.name = t("本地文件", "Local file");
      } catch (e) {
        current.value = null;
        const line = /^\d{1,6}$/.test(e.message) ? e.message : null;
        current.problem = line
          ? t(
              `第 ${line} 行有误。请检查编号、重复行、字段或答案。`,
              `Check the ID, repeated entries, fields and label on line ${line}.`,
            )
          : t(
              "请只选择非空 UTF-8 答案文件，最大 128 KiB。",
              "Use a nonempty UTF-8 answer file up to 128 KiB.",
            );
      } finally {
        if (current === run[k]) {
          current.busy = false;
          update();
        }
      }
    };
  }
  $("example").onclick = () => {
    preset("a", "next-quick");
    preset("b", "sample-reason");
    update();
    $("rhead").focus();
  };
  $("exportScores").onclick = () => {
    if (!reports) return;
    const [a, b] = reports.map((v) => v.data);
    save(
      JSON.stringify(b ? { first: a, second: b, changes: sc.compare(a, b) } : a, null, 2) + "\n",
      "scores.json",
      "application/json",
    );
  };
  update();
  const anchor = document.querySelector(".locale");
  function adjust() {
    const frag = ["#score", "#budget", "#order", "#inspect"].includes(location.hash)
      ? location.hash
      : "";
    anchor.href = anchor.getAttribute("href").split("#")[0] + frag;
  }
  window.addEventListener("hashchange", adjust);
  adjust();
})();
