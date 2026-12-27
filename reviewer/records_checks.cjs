"use strict";

const test = require("node:test");
const assert = require("node:assert/strict");
const {readFileSync} = require("node:fs");
const vm = require("node:vm");
const {validatePacket, blank, encode, decode} = require("./records.js");

const header = "packet,case,decision,row_line,result_column";
function sample(count = 3, packet = "DEMO") {
  return {packet, tasks: Array.from({length: count}, (_, i) => ({
    id: "T" + String(i + 1).padStart(2, "0"),
    target: "Grid_2",
    headers: ["Method", "Right", "Result", "Left"],
    rows: [["Grid_2", "-4", "1", "+6"], ["A", "NA", "4", "3"], ["A", "5", "4", "3"]],
    hint: i % 2 ? "Printed reading · 合成表格" : ""
  }))};
}

const skip = {decision: "", line: "", column: ""};
const answers = [
  {decision: "C", line: "3", column: "3"},
  {decision: "U", line: "", column: ""},
  skip
];
const rows = ["DEMO,T01,C,3,3", "DEMO,T02,U,,", "DEMO,T03,,,"];
const text = [header, ...rows].join("\n");

test("bare CSV roundtrip on Node and the browser global", () => {
  const packet = sample();
  const sandbox = {TextEncoder};
  vm.runInNewContext(readFileSync(require.resolve("./records.js"), "utf8"), sandbox);
  assert.equal(validatePacket(packet), packet);
  const initial = blank(packet);
  assert.deepEqual(initial, [skip, skip, skip]);
  initial[0].decision = "U";
  assert.equal(initial[1].decision, "");
  assert.equal(encode(packet, answers), "\uFEFF" + text + "\n");
  assert.equal(sandbox.ReviewRecords.encode(packet, answers), encode(packet, answers));
  for (const prefix of ["", "\uFEFF"]) {
    for (const eol of ["\n", "\r\n"]) {
      for (const suffix of ["", eol]) {
        const csv = prefix + [header, ...rows.slice().reverse()].join(eol) + suffix;
        assert.deepEqual(decode(packet, csv), answers);
      }
    }
  }
});

test("all positions survive, including a wrong column and a missing value", () => {
  const packet = sample(1, "P01");
  for (const decision of ["C", "D"]) {
    for (const line of ["3", "4", "5"]) {
      for (const column of ["2", "3", "4"]) {
        const response = [{decision, line, column}];
        assert.deepEqual(decode(packet, encode(packet, response)), response);
      }
    }
  }
});

test("sequential IDs up to 99 and repeated method names", () => {
  const packet = sample(99, "P99");
  packet.tasks[98].target = "A";
  const csv = encode(packet, blank(packet));
  assert.ok(Buffer.byteLength(csv) < 8192);
  assert.match(csv, /P99,T99,,,\n$/);
  assert.deepEqual(decode(packet, csv), blank(packet));
});

test("unknown structure, invalid tokens and accidental answer keys never pass validation", () => {
  for (const packet of [null, {}, sample(0), sample(100), sample(1, "P00"),
                        sample(1, "P100"), sample(1, "P1"), sample(1, "=1+1"),
                        {...sample(), key: "hidden"}]) {
    assert.throws(() => validatePacket(packet));
  }
  for (const mutate of [
    t => { t.gold = "C"; }, t => { t.id = "T02"; }, t => { delete t.hint; },
    t => { t.target = "=1+2"; }, t => { t.headers[1] = "Left"; },
    t => { t.headers.reverse(); }, t => { t.rows.pop(); }, t => { delete t.rows[1]; },
    t => { t.rows[1][0] = "A,B"; }, t => { t.rows[1][2] = 1; },
    t => { t.rows[1][2] = "-1+1"; }, t => { t.rows[1][2] = "2.1"; },
    t => { t.rows[1][3] = ["1"]; }, t => { t.hint = "line\nbreak"; }
  ]) {
    const packet = sample();
    mutate(packet.tasks[0]);
    assert.throws(() => validatePacket(packet));
  }
});

test("incomplete and out-of-range answers are rejected in both directions", () => {
  const packet = sample(1);
  for (const [decision, line, column] of [
    ["U", "5", ""], ["", "", "2"], ["C", "", ""], ["D", "2", "3"],
    ["D", "5", "1"], ["C", "03", "4"], ["c", "3", "4"], ["=123", "", ""]
  ]) {
    assert.throws(() => encode(packet, [{decision, line, column}]));
    const row = ["DEMO", "T01", decision, line, column].join(",");
    assert.throws(() => decode(packet, header + "\n" + row));
  }
  for (const invalid of [[], new Array(1), [{...answers[0], line: 3}], [{...skip, extra: true}]]) {
    assert.throws(() => encode(packet, invalid));
  }
});

test("malformed files, foreign cases, duplicates and oversized input fail as a whole", () => {
  const packet = sample();
  const before = structuredClone(packet);
  for (const invalid of [
    "", null, text.replace("row_line", "row"), text.replace("T02", "T01"),
    text.replace("T03", "T09"), text.replace("T03", '"T03"'), text.replace("DEMO", "P01"),
    text.replace("T01", "__proto__"), text.replace("U", "=1+2"),
    text.replace("U", "U "), text.replaceAll("\n", "\r"), text + "\n\n", text + "\r",
    "\uFEFF\uFEFF" + text, text + ",", text + "\n" + rows[0], [header, ...rows.slice(1)].join("\n"),
    "a".repeat(8192), "字".repeat(4000)
  ]) {
    assert.throws(() => decode(packet, invalid), {message: "Invalid review packet or response"});
  }
  assert.deepEqual(packet, before);
  assert.deepEqual(decode(packet, text), answers);
});
