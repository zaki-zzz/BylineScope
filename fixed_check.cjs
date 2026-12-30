"use strict";
const assert = require("node:assert/strict");
const input = require("./docs/fixed_data.js");
const compare = require("./docs/fixed_compute.js");
const cases = {};
for (const [key, [minimum]] of Object.entries(input.minima)) {
  const [i, j] = key.split("/").map(Number);
  if (minimum !== null) {
    const {example, used} = compare(input, i, j, 0, false);
    assert.equal(used, minimum);
    assert(example.delta < 0);
  }
  cases[key] = [1, 2].flatMap(k => [false, true].map(fixed => {
    const {total, example} = compare(input, i, j, k, fixed);
    assert.equal(example.delta < 0, total.flips > 0);
    if (fixed) assert.equal(example.gold, input.gold[0]);
    return total;
  }));
}
console.log(JSON.stringify({input, cases}));
