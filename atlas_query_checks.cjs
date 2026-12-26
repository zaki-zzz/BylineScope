"use strict";
const {test}=require("node:test");
const assert=require("node:assert/strict");
const vm=require("node:vm"),fs=require("node:fs");
const make=require("./atlas_query.js");

// All examples below are invented. No registry, author query or network is used.
const row=(n,name,{zh="",aliases=[],types=["education"],locations=[],parents=[]}={})=>
 ["0demo"+String(n).padStart(4,"0"),name,zh,aliases,types,locations,parents];
const hub=row(1,"École des Nuages",{
 zh:"云端 研究院",aliases:["N. S. C.","L'École des Nuages","Wolkenstraße","NSC"],
 types:["education","facility"],locations:[["FR","Centre","Cité du Lac"]]});
const left=row(2,"Mosaic Institute",{zh:"样本学院",aliases:["Mosaic University","MSI"],
 locations:[["CN","示例省","云港"],["US","Far West","Mirror Lake"]],parents:[hub[0],hub[0]]});
const right=row(3,"Mosaic Institute",{aliases:["MSI"],locations:[["CN","示例市","河港"]],parents:[hub[0]]});
const lab=row(4,"The Glass Laboratory",{types:["company"],locations:[["TW","中国台湾","虚构镇"]],parents:[left[0]]});
const shop=row(5,"Paper Research",{locations:[["HK","中国香港","叶城"]]});
const space=row(6,"Sky Observatory",{locations:[["MO","中国澳门","风港"]]});
const blank=row(7,"A Room Without Coordinates");
const all=[hub,left,right,lab,shop,space,blank];
test("supplemental names are searchable without changing registry fields",()=>{
 const campus=[...lab,["臺北云端研究站"],"Q123"];
 const engine=make([left,campus]);
 for(const phrase of ["台北云端研究站","臺北云端研究站","Glass Laboratory","The Glass Laboratory"]){
  assert.deepEqual(engine.search({q:phrase}).items,[campus])
 }
 assert.deepEqual(campus.slice(0,7),lab);
 assert.equal(engine.search({q:"台北云端研究站",country:"US"}).total,0)
});
const q=make(all);
const find=(s,options)=>q.search({q:s,...options}).items;

test("display names, translated names, user aliases and abbreviated queries",()=>{
 for(const s of ["  ECOLE   des nuages ","云端研究院","云端 研究院","L’Ecole des Nuages",
  "wolkenstrasse","nsc","ＮＳＣ","N.S.C.","n s c","nuages ecole","cité du lac","LAC nuages"]){
  assert.deepEqual(find(s),[hub],s)
 }
 assert.equal(find("样本")[0],left);
 assert.deepEqual(find("M.S.I."),[left,right])
});
test("two identities with the same name survive, repeated identifiers do not",()=>{
 const index=make([right,left,left.slice(),right]);
 const result=index.search({q:"mosaic institute"});
 assert.deepEqual(result.items,[right,left]);
 assert.equal(result.total,2);
 assert.equal(result.items[1],left)
});
test("exact names and aliases precede prefixes, containment and city-only hits",()=>{
 const city=row(8,"Cave",{locations:[["US","West","Ripple"]]}),
  partial=row(9,"The Ripple Lab"),prefix=row(10,"Ripple Group"),
  exact=row(11,"Ripple"),short=row(12,"Zither",{aliases:["Ripple"]});
 const index=make([city,partial,prefix,short,exact]);
 assert.deepEqual(index.search({q:"Ripple"}).items,[short,exact,prefix,partial,city])
});
test("bare and URL identifiers, no approximate matches for unknown links",()=>{
 for(const id of [left[0],"https://ror.org/"+left[0]+"/","HTTP://ROR.ORG/"+left[0].toUpperCase()]){
  assert.equal(q.get(id),left);
  assert.deepEqual(find(id),[left]);
  assert.equal(find(id,{kind:"facility"}).length,0)
 }
 assert.equal(q.get("0missing0"),null);
 assert.deepEqual(find("https://example.invalid/Mosaic"),[]);
 assert.deepEqual(find(".*"),[]);
 assert.deepEqual(find("0missing0"),[])
});
test("country, region and city are tested together on each address",()=>{
 assert.deepEqual(find("mirror mosaic",{country:"us",region:"Far West"}),[left]);
 for(const options of [{country:"US",region:"示例省"},{country:"CN",region:"Far West"}]){
  assert.deepEqual(find("mosaic",options),[])
 }
 assert.deepEqual(find("mirror",{country:"CN"}),[]);
 assert.deepEqual(find("云港",{country:"US"}),[]);
 assert.deepEqual(find("云港 mirror"),[]);
 assert.deepEqual(find("",{region:"示例市"}),[right]);
 assert.deepEqual(find("room"),[blank]);
 assert.deepEqual(find("room",{country:"CN"}),[])
});
test("country grouping includes all three selectors without double counting",()=>{
 assert.deepEqual(find("",{country:"CN"}),[left,right,lab,shop,space]);
 for(const entry of [lab,shop,space]){
  const [country,region]=entry[5][0];
  assert.deepEqual(find("",{country:"CN",region}),[entry]);
  assert.deepEqual(find("",{country}),[entry])
 }
 assert.deepEqual(find("",{country:"CN",kind:"company"}),[lab]);
 assert.deepEqual(find("",{kind:"facility"}),[hub])
});
test("parent lookups show direct distinct children and return independent lists",()=>{
 const list=q.children(hub[0]);
 assert.deepEqual(list,[left,right]);
 list.length=0;
 assert.deepEqual(q.children("https://ror.org/"+hub[0]),[left,right]);
 assert.deepEqual(q.children(left[0]),[lab]);
 assert.deepEqual(q.children("unknown"),[]);
 const self=row(13,"Circle");self[6]=[self[0]];
 assert.deepEqual(make([self]).children(self[0]),[])
});
test("page boundaries, empty results and changes to a cached query",()=>{
 assert.deepEqual(q.search({page:999,size:3}),{total:7,page:2,items:[blank]});
 const first=q.search({size:2,page:-1});
 assert.deepEqual(first,{total:7,page:0,items:[hub,left]});
 first.items.pop();
 assert.deepEqual(q.search({size:2}).items,[hub,left]);
 assert.deepEqual(q.search({q:"msi",page:1,size:1}),{total:2,page:1,items:[right]});
 assert.deepEqual(q.search({q:"msi",page:1,size:1,country:"FR"}),{total:0,page:0,items:[]});
 assert.deepEqual(q.search({size:0}).items,all);
 assert.deepEqual(make([]).search(),{total:0,page:0,items:[]})
});
test("standalone function source and classic script both run without imports",()=>{
 const classic=fs.readFileSync(require.resolve("./atlas_query.js"),"utf8");
 for(const script of [classic,make.toString()]){
  const result=vm.runInNewContext(script+"\nmakeAtlasQuery(rows).search({q:'云端研究院'}).items[0][0]",{rows:all},
   {timeout:2000,contextCodeGeneration:{strings:false,wasm:false}});
  assert.equal(result,hub[0])
 }
});
