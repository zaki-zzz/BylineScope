"use strict";

const test = require("node:test");
const assert = require("node:assert/strict");
const {study,calculate} = require("./docs/compute.js");
const reference = require("./evidence/claim.json").expected.sentence_budget;
const data = calculate();

test("offline browser inputs and totals agree with the Python study", () => {
  for (const field of ["rows", "gold", "edits"]) assert.deepEqual(study[field], reference[field]);
  assert.equal(data.states, reference.costs);
  assert.equal(data.totals, reference.states);
  assert.equal(data.exact[39].best.count, reference.full.orders);
});

test("all 80 budgets agree, including exact tie dates and joint maxima", () => {
  for (const [k, result] of data.exact.entries()) {
    const ties = reference.tie_budgets.find(x => x[0] === k)?.[1] || [];
    assert.deepEqual([...result.ties.keys()].sort(), ties.map(x => x.join("/")).sort());
    assert.equal(result.flips.size, reference.exact_flips[k]);
    assert.equal(result.best.maximum, reference.exact_max[k]);
    const limit = data.upto[k];
    for (const [field,source] of [["flips","first"],["ties","ties"]]) {
      assert.deepEqual([...limit[field].keys()].sort(), reference[source]
        .filter(x => x[2] <= k).map(([i,j]) => i+"/"+j).sort());
    }
    assert.equal(limit.best.maximum, Math.max(...reference.exact_max.slice(0,k+1)));
  }
});

test("cross products verify displayed ranks, pair examples and equalities", () => {
  const records = new Map(study.rows.map(([id,t,n]) => [id,{t,n}]));
  for (const result of [...data.exact,...data.upto]) {
    const {best:s} = result;
    const {order} = s;
    assert.equal(new Set(order.map(([id]) => id)).size, records.size);
    let changes = 0;
    for (const [i,[x,h]] of order.entries()) {
      assert.ok(h >= records.get(x).t-s.r && h <= records.get(x).t+s.a);
      for (const [y,u] of order.slice(i+1)) {
        assert.ok(h*(s.gold+records.get(y).n) > u*(s.gold+records.get(x).n));
        if (x > y) changes++;
      }
    }
    assert.equal(changes, s.maximum);
    for (const kind of ["ties","flips"]) for (const [key,{scenario,hits}] of result[kind]) {
      const [x,y] = key.split("/").map(id => records.get(+id));
      const [p,q] = hits;
      assert.ok(p >= x.t-scenario.r && p <= x.t+scenario.a);
      assert.ok(q >= y.t-scenario.r && q <= y.t+scenario.a);
      const difference = p*(scenario.gold+y.n)-q*(scenario.gold+x.n);
      assert.ok(kind === "ties" ? difference === 0 : difference < 0);
    }
  }
});
