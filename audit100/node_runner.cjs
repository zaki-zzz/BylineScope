"use strict";
// Only the bundled production parsers are loaded. Inputs are data.
const fs = require("node:fs");
const metric = require("../metric.js");
const notices = require("../notices.js");
if (!globalThis.crypto) globalThis.crypto = require("node:crypto").webcrypto;

async function main() {
  const cases = JSON.parse(fs.readFileSync(0, "utf8"));
  const idx = await notices.build(fs.readFileSync(require.resolve("./corrections.csv")));
  const results = cases.map(({id,task,input}) => {
    if (task === "metric") {
      const {line,average} = input;
      const rows = metric.check(line,{average}).rows;
      if (rows.length !== 1) throw Error("one metric row required");
      const {state} = rows[0];
      const decision = state === "outside" ? "difference" :
        ["boundary","compatible","exact"].includes(state) ? "compatible" : "unverified";
      return {id,decision,reason:state};
    }
    if (task !== "notice") throw Error("unexpected task");
    const {original,notice} = input;
    const forward = notices.lookup(idx,original);
    const reverse = notices.lookup(idx,notice);
    const hit = forward.events.filter(e=>e.kind==="Correction" && e.notice===notice);
    const reversed = reverse.events.some(e=>e.notice===original && e.kind==="Correction");
    if (hit.length !== 1 || reversed) return {id,decision:"unverified",reason:"missing_or_ambiguous_link"};
    return {id,decision:"linked",coordinate:[forward.original,hit[0].notice],
            reason:"one_way_correction",record:hit[0].id};
  });
  process.stdout.write(JSON.stringify(results));
}
main().catch(err => { console.error(err.message); process.exitCode=1; });
