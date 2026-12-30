"use strict";

// Each copy in a bin is one distinct editable sentence, even for a zero effect.
function compare(data, left, right, cost, keepGold) {
  const [g, g2] = data.gold;
  const [p, a, a2] = data.systems[left - 1];
  const [q, b, b2] = data.systems[right - 1];
  const direction = Math.sign(a * (q + g) - b * (p + g));
  if (!direction || ![0, 1, 2].includes(cost)) throw Error("Expected strict initial order and valid mode");
  const rows = data.effects.map(row => [row[0], row[left], row[right], row.at(-1)]);
  const total = {cases:0, flips:0, ties:0};
  function score(gold, x, y) {
    const delta = direction * (x * (q + gold) - y * (p + gold));
    return {gold, x, y, delta, denominator:(p + gold) * (q + gold)};
  }
  const original = score(g, a, b), revised = score(g2, a2, b2);
  // A minimum witness is a specific subset. It carries no frequency estimate.
  if (cost === 0) {
    const key = left + "/" + right;
    let gold = g, x = a, y = b, used = 0;
    for (const [dg, dx, dy, m] of data.examples[key]) {
      const available = rows.filter(r => r[0] === dg && r[1] === dx && r[2] === dy)
        .reduce((s, r) => s + r[3], 0);
      if (m > available) throw Error("Unavailable effect");
      gold += dg*m;
      x += dx*m;
      y += dy*m;
      used += m;
    }
    const example = score(gold, x, y);
    if (used !== data.minima[key][0] || example.delta >= 0) throw Error("Bad minimum");
    return {original, example, revised, used, p, q, direction};
  }
  let example;
  function add(dg, dx, dy, ways) {
    if (!ways || (keepGold && dg)) return;
    const row = score(g + dg, a + dx, b + dy);
    total.cases += ways;
    if (row.delta < 0) total.flips += ways;
    if (row.delta === 0) total.ties += ways;
    if (!example || BigInt(row.delta) * BigInt(example.denominator) <
                    BigInt(example.delta) * BigInt(row.denominator)) example = row;
  }
  rows.forEach(([dg, dx, dy, n], i) => {
    if (cost === 1) return add(dg, dx, dy, n);
    add(2*dg, 2*dx, 2*dy, n*(n-1)/2);
    for (let j = 0; j < i; j++) {
      const [ag, ax, ay, m] = rows[j];
      add(dg + ag, dx + ax, dy + ay, n*m);
    }
  });
  if (!example) throw Error("No eligible choices");
  return {original, example, revised, total, p, q, direction};
}
if (typeof module !== "undefined") module.exports = compare;
