"use strict";
const assert=require("node:assert/strict");
const test=require("node:test");
const fs=require("node:fs"),vm=require("node:vm");
const P=require("./parallel_match.js");
test("preserve source spans without counting model names, references and DOIs",()=>{
 const s="👓 RiverLens-7 [24] 延迟 0.028 seconds，命中率 ９１．１％，10.0000/river.demo";
 const hits=P.quantities(s);
 assert.deepEqual(hits.map(q=>q.label),["28 ms","91.1%"]);
 assert.deepEqual(hits.map(q=>s.slice(q.start,q.end)),["0.028 seconds","９１．１％"]);
});
const pair=(a,b)=>P.compare([a],[b]).pairs[0];
const left=P.demo.left,right=P.demo.right;
test("offline demo identifies two reordered translation leads, not the boilerplate",()=>{
 const result=P.compare(left,right);
 assert.equal(result.method,"parallel-match/1");
 assert.deepEqual(result.pairs.map(r=>[r.a,r.b]),[[0,2],[1,0]]);
 assert.equal(result.pairs.length,2);
 for(const r of result.pairs){
  assert.ok(r.score>0&&r.score<=1);
  for(const key of ["terms","concepts","numbers","identifiers","onlyLeftNumbers","onlyRightNumbers"]){
   assert.ok(Array.isArray(r[key])&&r[key].every(t=>typeof t==="string"));
  }
 }
 const [a,b]=result.pairs;
 assert.deepEqual(a.identifiers,["10.0000/river.demo"]);
 assert.deepEqual(a.terms,["RiverLens-7"]);
 assert.deepEqual(new Set(a.numbers),new Set(["512","93.4%","28 ms"]));
 assert.deepEqual(b.onlyLeftNumbers,["91.4%"]);
 assert.deepEqual(b.onlyRightNumbers,["91.1%"]);
 assert.deepEqual(b.concepts.filter(x=>x.includes("neural network")),["图神经网络 / graph neural network"]);
 assert.deepEqual(P.compare(left,right),result);
 assert.equal(P.compare(right,left).pairs.find(p=>p.a===0).score,b.score)
});
test("zero dependencies in a classic browser script",()=>{
 const context=vm.createContext({});
 vm.runInContext(fs.readFileSync(require.resolve("./parallel_match.js"),"utf8"),context);
 assert.equal(vm.runInContext("ParallelMatch.compare(ParallelMatch.demo.left, ParallelMatch.demo.right).pairs.length",context),2)
});
test("compatible notation for fractions, grouped counts and time units",()=>{
 const a="推理延迟 32 毫秒，缓存命中率 91.4%，滑动窗口 1,024 个词元，耗时 0.5 微秒。";
 const b="Cache hit rate 0.914. Sliding window of 1024 tokens. Inference latency 0.032 s and time 500 ns.";
 const r=pair(a,b);
 assert.deepEqual(new Set(r.numbers),new Set(["32 ms","91.4%","1024","0.0005 ms"]));
 assert.ok(pair(left[0],right[2].replace("0.934","９３．４％")).numbers.includes("93.4%"));
 assert.ok(pair(left[1],right[0].replace("0.002","2e-3")).numbers.includes("0.002"))
});
test("different units and changes in sign stay separate",()=>{
 const r=pair("在图神经网络的消融实验中采用对比学习，测量值为 -17.25 和 25 秒。",
  "An ablation study of graph neural networks with contrastive learning measured 17.25 and 25 ms.");
 assert.deepEqual(r.numbers,[]);assert.deepEqual(r.onlyLeftNumbers,["-17.25","25000 ms"]);
 assert.deepEqual(r.onlyRightNumbers,["17.25","25 ms"])
});
test("same-language, unfamiliar tokens and reordered phrases",()=>{
 const a="采用图神经网络和对比学习开展消融实验。",b="消融研究考察了对比学习与图神经网络。";
 assert.equal(pair(a,b).concepts.length,3);
 const zh="将细长天线置于透明弧形罩内随后沿着红色刻度缓慢转动";
 const shared=pair("先"+zh+"。","我们每天"+zh+"。").terms;
 assert.ok(shared.length&&shared.every(x=>zh.includes(x)));
 assert.ok(pair("The amber turbine separates velocity bands across rotor rings under lateral drift.",
   "Under lateral drift, the amber turbine separates rotor rings into velocity bands."))
});
test("method names and dataset versions remain intact",()=>{
 const r=pair("在 FogSet-10 测试集上训练 MistNet-50，准确率达到 94.1%。",
  "MistNet-50 reached 0.941 accuracy on the FogSet-10 test set.");
 assert.deepEqual(new Set(r.terms),new Set(["FogSet-10","MistNet-50"]));
 assert.deepEqual(r.numbers,["94.1%"])
});
test("identifiers are separate from vocabulary and numbers",()=>{
 const suffix=" (arXiv:9999.90000v2) https://github.com/fictional/demo. doi:10.0000/FAKE. ";
 const r=pair(left[1]+suffix,right[0]+suffix.replace("v2","v1"));
 assert.deepEqual(new Set(r.identifiers),new Set(["10.0000/fake","arXiv:9999.90000","github.com/fictional/demo"]));
 assert.equal(r.numbers.some(n=>n.includes("9999")),false)
});
test("DOIs, citations, years, venue templates and values alone do not surface",()=>{
 for(const body of [
  "2019 2020 2021 2022 2023 [12] [1,2,3]","1.5 2.5 3.5 4.5 45% 77% 91%",
  "10.0000/fictional-example 10.0000/fictional-paper arXiv:9999.90000",
  "[13] A. Demo. A Reordered Shared Bibliography Example about Sampling Noise. 2024. doi:10.0000/test.",
  "Demo, A. (2024). Finding Multiple Defects Through Numerical Checks. 10.0000/test",
  "本文的实验结果表明，该方法在多个数据集上优于现有方法。",
  "The results show the proposed algorithm outperforms previous approaches across multiple datasets.",
  "accuracy 90% in 2021","Our work was supported by the National Science Foundation.",
  "The authors declare that they have no competing financial interests or personal relationships.",
  "全体作者声明在论文的实验设计和研究分析中不存在任何已知利益冲突。",
  "graph neural networks","We evaluated a large language model on a test set."
 ])assert.equal(pair(body,body),undefined,body);
 assert.equal(pair(left[0],right[0]),undefined)
});
test("repeated content is suppressed, ties break by original index and cap at three",()=>{
 const r=P.compare([left[0]],Array(3).fill(right[2]));
 assert.deepEqual(r.pairs.map(x=>x.b),[0,1,2]);
 assert.equal(P.compare(Array(8).fill(left[0]),Array(8).fill(right[2])).pairs.length,0);
 const variants=Array.from({length:6},(_,i)=>i<4?right[2]:"No shared terms");
 // Four control paragraphs keep the positive features below the DF cap.
 variants.push("Other","Unrelated");
 assert.deepEqual(P.compare([left[0]],variants).pairs.map(x=>x.b),[0,1,2])
});
test("sparse input, malformed arguments, blanks and over-limit rows fail explicitly",()=>{
 for(const v of [null,"test",[],[3],new Array(2),["\t "],Array(241).fill("X"),["Z".repeat(2001)]]){
  assert.throws(()=>P.compare(v,right));assert.throws(()=>P.compare(left,v))
 }
});
test("full 240 by 240 batch retains reordered synthetic examples and stable indices",()=>{
 const n=240;
 const A=Array.from({length:n},(_,i)=>("FogSet-"+i+" 得到 "+(400+i)+" 毫秒与 "+(700+i)+" 秒的记录。").padEnd(2000,"云"));
 const B=Array.from({length:n},(_,i)=>("FogSet-"+i+" measured "+(400+i)+" ms and "+(700+i)+" s.").padEnd(2000,"a")).reverse();
 const result=P.compare(A,B);
 assert.equal(result.pairs.length,n);
 for(const r of result.pairs)assert.equal(r.b,n-1-r.a)
});
