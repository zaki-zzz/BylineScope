"use strict";
const test=require("node:test"),assert=require("node:assert/strict");
const AtlasList=require("./atlas_list.js");
const fs=require("node:fs"),vm=require("node:vm");
// Exercise the same event callbacks without a browser or third-party test framework.
class Element{
 constructor(ownerDocument,tag){
  this.ownerDocument=ownerDocument;this.tag=tag;this.nodes=[];this.textContent="";this.attributes={}
 }
 setAttribute(name,value){this.attributes[name]=value}
 get childElementCount(){return this.nodes.length}
 append(...nodes){this.nodes.push(...nodes)}
 replaceChildren(...nodes){this.nodes=nodes}
 all(){return [this,...this.nodes.flatMap(x=>x.all())]}
}
function org(n=1,name="Fictional Laboratory"){
 return ["0mock0"+String(n).padStart(3,"0"),name,"虚构研究所",["Mock, example","演示"],["facility","education"],
  [["AA","East","Section 1"],["BB","West","Section 2"]],["0mock0999"]]
}
function setup(factory=AtlasList){
 const doc={createElement:tag=>new Element(doc,tag)};
 const root=doc.createElement("div"),saved=[],views=[];
 let changes=0,lang="zh";
 const save=(name,text,type)=>saved.push({name,text,type});
 const tools=factory.mount(root,{
  version:"test release",doi:"https://doi.org/10.0000/fiction",language:()=>lang,
  countryLabel:k=>lang==="zh"?"地区"+k:"Region "+k,typeLabel:k=>lang==="zh"?"测试"+k:"Example "+k,
  onView:id=>views.push(id),onChange:()=>changes++
 });
 const find=id=>root.all().find(n=>n.id===id);
 const click=key=>find(key).onclick();
 function download(type){
  const old=global.save46;
  try{global.save46=save;click("atlasList"+type);return saved.at(-1)}
  finally{if(old===undefined)delete global.save46;else global.save46=old}
 }
 return {root,views,tools,click,download,
  rows:()=>root.all().filter(n=>n.scope==="row"),
  button:label=>root.all().find(n=>n.tag==="button"&&n.textContent===label),
  read:()=>root.all().map(n=>n.textContent).join(" "),
  lang:value=>{lang=value;tools.refresh()},changes:()=>changes}
}
test("the tab starts empty, keeps same-name organizations distinct, and releases its rows",()=>{
 const a=setup(),r=org(),s=org(2);
 assert(a.root.hidden);assert.equal(a.root.childElementCount,0);
 assert.equal(a.tools.toggle(r),true);assert(!a.root.hidden);assert(a.tools.has(r[0]));
 a.tools.toggle(s);assert.equal(a.rows().length,2);
 assert.equal(a.tools.toggle(r),false);assert(!a.tools.has(r[0]));assert(a.tools.has(s[0]));
 a.button("查看").onclick();assert.deepEqual(a.views,[s[0]]);
 a.button("移除").onclick();assert(a.root.hidden);assert.equal(a.changes(),4)
});
test("changing locale keeps the same selected IDs and re-renders all locations, types and names",()=>{
 const a=setup(),r=org();a.tools.toggle(r);
 assert.equal(a.rows()[0].nodes[0].textContent,r[2]);
 assert.match(a.read(),/地区AA · East · Section 1/);
 assert.match(a.read(),/测试facility · 测试education/);
 a.lang("en");assert.equal(a.rows()[0].nodes[0].textContent,r[1]);
 assert.match(a.read(),/Region BB · West · Section 2/);assert.match(a.read(),/Example facility · Example education/);
 assert.equal(a.changes(),1);assert(a.tools.has(r[0]));
 const link=a.root.all().find(x=>x.tag==="a");assert.equal(link.href,"https://ror.org/"+r[0]);
 assert.equal(link.rel,"noreferrer");
 a.button("Remove").onclick();assert(a.root.hidden)
});
test("the 50-item limit does not silently evict an earlier choice and clearing frees all slots",()=>{
 const a=setup();
 for(let n=1;n<=50;n++)assert(a.tools.toggle(org(n)));
 assert.equal(a.tools.toggle(org(51)),false);assert(!a.tools.has(org(51)[0]));
 assert(a.tools.has(org(1)[0]));assert.equal(a.rows().length,50);assert.equal(a.changes(),50);
 a.lang("en");assert.match(a.read(),/List full/);
 a.tools.toggle(org(3));assert(a.tools.toggle(org(51)));
 a.click("atlasListClear");assert(a.root.hidden);assert(!a.tools.has(org(51)[0]));
 assert(a.tools.toggle(org(1)));assert.equal(a.rows().length,1)
});
test("JSON exports a source-linked snapshot without callbacks, labels or unrelated fields",()=>{
 const a=setup(),r=org();r.push({extra:"ignored"});a.tools.toggle(r);
 r[3].push("added later");r[5][0][2]="mutated";r[6].length=0;
 const f=a.download("JSON"),d=JSON.parse(f.text);
 assert.equal(f.name,"institutions.json");assert.equal(f.type,"application/json");
 assert.equal(d.schema,"institutions/1");assert.equal(d.source.version,"test release");
 assert.equal(d.source.doi,"10.0000/fiction");assert.equal(d.source.url,"https://doi.org/10.0000/fiction");
 assert.match(d.source.locations,/GeoNames/);assert.match(d.source.license,/zero/);
 assert.equal(d.items.length,1);assert.equal(d.items[0].url,"https://ror.org/"+r[0]);
 assert.deepEqual(d.items[0].parents,["0mock0999"]);assert.equal(d.items[0].locations[0].city,"Section 1");
 assert(!/ignored|added later|mutated/.test(f.text));
 a.lang("en");assert.equal(a.download("JSON").text,f.text)
});
test("CSV quotes line breaks, commas and quotes, adds a BOM and neutralizes spreadsheet formulas",()=>{
 const a=setup();
 for(const [i,prefix] of ["=","+","-","@","　＝","\t","\r","\n","\u200b+"].entries()){
  const r=org(i,prefix+'test,"value"\nnext');r[2]="   @word";a.tools.toggle(r)
 }
 const f=a.download("CSV");
 assert.equal(f.name,"institutions.csv");assert.match(f.type,/^text\/csv/);
 assert.ok(f.text.startsWith('\uFEFF"ror_id","ror_url"'));
 assert.match(f.text,/"https:\/\/ror\.org\/0mock0000"/);
 assert.match(f.text,/"Mock, example \| 演示"/);
 assert.match(f.text,/"AA \/ East \/ Section 1 \| BB \/ West \/ Section 2"/);
 assert.match(f.text,/"10.0000\/fiction"/);assert.match(f.text,/GeoNames via ROR/);
 assert.equal((f.text.match(/"'.*?test,""value""\nnext"/gs)||[]).length,9);
 assert.equal((f.text.match(/"'   @word"/g)||[]).length,9);
 assert.equal(JSON.parse(a.download("JSON").text).items[0].name,'=test,"value"\nnext')
});
test("classic script supports missing optional values and renders names as plain text",()=>{
 const src=fs.readFileSync(require.resolve("./atlas_list.js"),"utf8");
 const scope=vm.createContext({});
 vm.runInContext(src,scope);
 const a=setup(vm.runInContext("AtlasList",scope));
 a.tools.toggle(["0mock0441","<example>", "",[],[],[],[]]);
 assert.match(a.read(),/<example>/);assert.match(a.read(),/—/);assert.equal(a.rows().length,1)
});
