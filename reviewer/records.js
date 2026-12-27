/* Bare CSV fields only. This module preserves participant choices, including mistakes. */
(() => {
  "use strict";

  const header = "packet,case,decision,row_line,result_column";
  const bom = "\uFEFF";

  function check(ok) {
    if (!ok) throw new Error("Invalid review packet or response");
  }

  function fields(value, keys) {
    check(value && typeof value === "object" && !Array.isArray(value) &&
          Object.keys(value).length === keys.length &&
          keys.every(key => Object.hasOwn(value, key)));
  }

  function list(value, size) {
    check(Array.isArray(value) && value.length === size && Object.keys(value).length === size);
    for (let i = 0; i < size; i++) check(Object.hasOwn(value, i));
  }

  function method(token) {
    check(typeof token === "string" && /^[A-Za-z][A-Za-z0-9_-]{0,31}$/.test(token));
  }

  function validatePacket(packet) {
    fields(packet, ["packet", "tasks"]);
    check(typeof packet.packet === "string" && /^(?:DEMO|P(?:0[1-9]|[1-9][0-9]))$/.test(packet.packet));
    const tasks = packet.tasks;
    check(Array.isArray(tasks) && tasks.length > 0 && tasks.length <= 99);
    list(tasks, tasks.length);
    tasks.forEach((task, index) => {
      fields(task, ["id", "target", "headers", "rows", "hint"]);
      check(task.id === "T" + String(index + 1).padStart(2, "0"));
      method(task.target);
      check(typeof task.hint === "string" && !/[\x00-\x1f\x7f-\x9f\u2028\u2029]/.test(task.hint));
      list(task.headers, 4);
      check(task.headers[0] === "Method" &&
            ["Left", "Right", "Result"].every(label => task.headers.includes(label)));
      list(task.rows, 3);
      for (const row of task.rows) {
        list(row, 4);
        method(row[0]);
        for (const cell of row.slice(1)) {
          check(typeof cell === "string" && /^(?:[+-]?[0-9]+|NA)$/.test(cell));
        }
      }
    });
    return packet;
  }

  function blank(packet) {
    return validatePacket(packet).tasks.map(() => ({decision: "", line: "", column: ""}));
  }

  function validateAnswer(answer) {
    fields(answer, ["decision", "line", "column"]);
    const {decision, line, column} = answer;
    if (decision === "C" || decision === "D") {
      check(["3", "4", "5"].includes(line) && ["2", "3", "4"].includes(column));
    } else {
      check((decision === "U" || decision === "") && line === "" && column === "");
    }
  }

  function checkSize(text) {
    check(typeof text === "string" && text.length < 8192 && new TextEncoder().encode(text).length < 8192);
  }

  function encode(packet, answers) {
    const {tasks} = validatePacket(packet);
    list(answers, tasks.length);
    const lines = [header];
    answers.forEach((answer, i) => {
      validateAnswer(answer);
      lines.push([packet.packet, tasks[i].id, answer.decision, answer.line, answer.column].join(","));
    });
    const text = bom + lines.join("\n") + "\n";
    checkSize(text);
    return text;
  }

  function decode(packet, text) {
    const {tasks} = validatePacket(packet);
    checkSize(text);
    const lines = text.replace(/^\uFEFF/, "").split(/\r?\n/);
    if (lines.at(-1) === "") lines.pop();
    check(lines.length === tasks.length + 1 && lines.shift() === header);
    const byId = new Map();
    for (const line of lines) {
      const cells = line.split(",");
      const [name, id, decision, row, column] = cells;
      check(cells.length === 5 && name === packet.packet && !byId.has(id));
      const answer = {decision, line: row, column};
      validateAnswer(answer);
      byId.set(id, answer);
    }
    return tasks.map(({id}) => {
      check(byId.has(id));
      return byId.get(id);
    });
  }

  const api = Object.freeze({validatePacket, blank, encode, decode});
  if (typeof module === "object" && module.exports) module.exports = api;
  else globalThis.ReviewRecords = api;
})();
