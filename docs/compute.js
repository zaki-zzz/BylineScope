"use strict";

// Anonymous [row, old hits, predictions] and [removed, added, multiplicity].
// The offline evidence gate checks these inputs against the Python replay.
const study = {
  gold: 3939,
  rows: [[1,3005,3861],[2,2908,3779],[4,2854,3926],[5,2821,3863],[6,2714,3667],
         [7,2713,3739],[8,2728,3891],[9,2580,3640],[10,2561,4467],[11,2491,4431]],
  edits: [[0,1,10],[1,0,5],[1,1,22],[2,0,1],[2,1,1]]
};

function combinationsOfEdits() {
  // Add one sentence at a time. Equal cost, losses and gains give equal domains.
  const seen = new Map([["0,0,0", [0,0,0]]]);
  for (const [loss, gain, count] of study.edits) {
    for (let i = 0; i < count; i++) {
      for (const [k, r, a] of Array.from(seen.values())) {
        const next = [k + 1, r + loss, a + gain];
        seen.set(next.join(), next);
      }
    }
  }
  return Array.from(seen.values()).sort((x,y) => x[0]-y[0] || x[1]-y[1] || x[2]-y[2]);
}

function solve(r, a) {
  // All cross products are below 10^8 for the fixed study. Only display rounds.
  const gold = study.gold - r + a;
  const rows = study.rows.map(([id,t,n]) => ({id, lo:t-r, hi:t+a, d:n+gold}));
  const flips = new Map(), ties = new Map();
  for (const x of rows) for (const y of rows) {
    if (x.id >= y.id || x.lo*y.d > y.hi*x.d) continue;
    const key = x.id + "/" + y.id;
    if (x.lo*y.d < y.hi*x.d) flips.set(key, [x.lo, y.hi]);
    for (let h = x.lo; h <= x.hi; h++) {
      const other = h*y.d/x.d;
      if (Number.isInteger(other) && other >= y.lo && other <= y.hi) {
        ties.set(key, [h, other]);
        break;
      }
    }
  }

  // Build from last place up. The smallest feasible numerator leaves
  // maximum room above it, the dual of the Python top-down search.
  let maximum = -1, order, count = 0;
  function visit(left, suffix, h, d, inversions) {
    if (!left.length) {
      count++;
      if (inversions > maximum) {
        maximum = inversions;
        order = suffix;
      }
      return;
    }
    for (const x of left) {
      const n = Math.max(x.lo, Math.floor(h*x.d/d) + 1);
      if (n > x.hi || left.some(y => y !== x && y.hi*x.d <= n*y.d)) continue;
      const extra = suffix.filter(([id]) => id < x.id).length;
      visit(left.filter(y => y !== x), [[x.id,n], ...suffix], n, x.d, inversions + extra);
    }
  }
  visit(rows, [], -1, 1, 0);
  if (!order) throw Error("No strict order");
  return {r, a, gold, flips, ties, order, count, maximum};
}

function calculate() {
  const states = combinationsOfEdits();
  const cache = new Map(), exact = [], upto = [];
  function include(target, scenario) {
    for (const field of ["flips", "ties"]) {
      for (const [key, hits] of scenario[field]) {
        if (!target[field].has(key)) target[field].set(key, {scenario,hits});
      }
    }
    if (!target.best || scenario.maximum > target.best.maximum) target.best = scenario;
    return target;
  }
  for (const [k,r,a] of states) {
    const key = r + "/" + a;
    if (!cache.has(key)) cache.set(key, solve(r,a));
    const item = {k, ...cache.get(key)};
    if (!exact[k]) {
      exact[k] = {flips:new Map(), ties:new Map()};
      const prev = upto[k-1];
      upto[k] = {flips:new Map(prev?.flips), ties:new Map(prev?.ties), best:prev?.best};
    }
    include(exact[k], item);
    include(upto[k], item);
  }
  return {exact, upto, totals:cache.size, states:states.length};
}

if (typeof module !== "undefined") module.exports = {study, calculate, solve};
