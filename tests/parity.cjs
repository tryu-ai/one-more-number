"use strict";
// One JSON input on stdin keeps fixture data out of the package.
const fs = require("node:fs");
const path = require("node:path");
const assert = require("node:assert/strict");
const lib = require("../src/score.js");
const source = JSON.parse(fs.readFileSync(0, "utf8"));
const D = source.data;
const example = fs.readFileSync(path.join(__dirname, "../bench/example.jsonl"), "utf-8");
const requests = fs.readFileSync(path.join(__dirname, "../bench/requests.jsonl"), "utf-8");
assert.equal(lib.encode(D, D.fixtures["next-quick"]), example);
assert.equal(lib.encode(D), requests);
const key = Object.keys(D.tasks)[0];
const valid = JSON.stringify({ id: key, answer: "B" });
const bad = [
  "",
  "\n ",
  "null",
  "1",
  "[]",
  "{",
  requests,
  example + valid + "\n",
  valid.replace("id", "ID"),
  valid.replace("B", "a"),
  valid.replace("B", "missing"),
  valid.replace(key, "__proto__"),
  valid.replace(key, "constructor"),
  valid.replace("B", "A "),
  valid.replace("}", ',"answer":"B"}'),
  valid.replace("}", ',"\\u0061nswer":"A"}'),
  valid.replace("}", ',"text":"never"}'),
  valid.replace('"B"', '["B"]'),
  valid.replace('"B"', '{"a":1}'),
  valid.replace('"B"', "null"),
  " ".repeat(131073) + valid,
];
for (const s of bad) assert.throws(() => lib.read(s, D.tasks));
assert.equal(lib.read("\ufeff " + valid + "\r\n", D.tasks)[key], "B");
assert.equal(lib.read(valid.replace("B", "\\u0042"), D.tasks)[key], "B");
for (const [k, { expected, labels, vs }] of source.examples.entries()) {
  const read = lib.read(labels, D.tasks);
  const got = lib.score(D, read);
  assert.deepStrictEqual(got, expected, "Output " + k);
  const difference = lib.compare(got, source.examples[0].expected);
  assert.deepStrictEqual(difference, vs, "Changes " + k);
}
process.stdout.write(
  source.examples.length +
    " matched scores and comparisons; " +
    bad.length +
    " invalid files rejected.\n",
);
