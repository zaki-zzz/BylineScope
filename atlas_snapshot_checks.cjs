"use strict";
// Inspect both bundled indexes. No requests to a registry or a person endpoint.
const {test}=require("node:test"),assert=require("node:assert/strict");
const {createHash}=require("node:crypto"),{gunzipSync}=require("node:zlib");
const read=file=>require("node:fs").readFileSync(require.resolve("./"+file),"utf8").trim();
const meta=JSON.parse(read("atlas_meta.js").slice("const AtlasInfo57=".length,-1));
function decode(name,field,digest){
 const src=read(name),prefix="globalThis."+field+'="';
 assert(src.startsWith(prefix)&&src.endsWith('";'));
 const raw=gunzipSync(Buffer.from(src.slice(prefix.length,-2),"base64"));
 assert.equal(createHash("sha256").update(raw).digest("hex"),digest);
 return JSON.parse(raw)
}
test("bundled registry, supplement and query index agree across all locations",()=>{
 assert.equal(meta.sha256,"0474bb894c5fb6db82a434e3bf1cdd0e27eb26c1a7ceb41bbd0cd8e9c59e85f3");
 const rows=decode("atlas_data.min.js","AtlasSnapshot57",meta.sha256);
 const digest="4aecc2b563a4f6f299286040e1259a91c190e7abad153d14b3b218ba753f8d8d";
 assert(read("atlas_engine.js").includes(digest));
 const labels=decode("atlas_labels.min.js","AtlasLabels57",digest);
 assert.deepEqual(meta.status,{active:149903,inactive:2488,withdrawn:1467});
 assert.equal(rows.length,meta.status.active);
 const byId=new Map(rows.map(row=>[row[0],row]));
 assert.equal(rows.length,byId.size);
 const places={},types={},china=new Set(),grouped=new Set(),cn=new Set(["CN","HK","MO","TW"]);
 let withParent=0,multi=0;
 for(const [id,name,,aliases,kinds,locations,parents] of rows){
  assert.match(id,/^0[a-z0-9]{6}\d\d$/);
  assert(name&&Array.isArray(aliases)&&kinds.length&&locations.length);
  if(parents.length)withParent++;
  for(const parent of parents)assert(parent!==id&&byId.has(parent));
  if(locations.length>1)multi++;
  for(const k of new Set(kinds))types[k]=(types[k]||0)+1;
  for(const code of new Set(locations.map(a=>a[0]))){
   places[code]=(places[code]||0)+1;
   grouped.add(cn.has(code)?"CN":code)
  }
  for(const [code,region] of locations)if(cn.has(code))china.add(region)
 }
 assert.deepEqual(types,meta.types);assert.deepEqual(places,meta.locations);
 assert.equal(Object.keys(places).length,232);assert.equal(grouped.size,229);
 assert.equal(places.CN,7890);assert.equal(china.size,34);
 assert.deepEqual(china,new Set(Object.keys(meta.cn)));
 assert.equal(withParent,25715);assert.equal(multi,146);
 assert.equal(labels.length,17137);
 assert.equal(new Set(labels.map(r=>r[0])).size,labels.length);
 assert.equal(new Set(labels.map(r=>r[1])).size,labels.length);
 let supplemental=0;
 for(const [id,qid,names] of labels){
  assert(byId.has(id));assert.match(qid,/^Q[0-9]+$/);
  assert(names.length&&names.length===new Set(names).size);
  for(const s of names)assert.match(s,/[\u3400-\u9fff]/);
  byId.get(id).push(names,qid);supplemental+=names.length
 }
 assert.equal(supplemental,26124);
 const api=require("./atlas_query.js")(rows);
 assert.equal(api.search({country:"CN"}).total,8946);
 for(const region of china)assert(api.search({country:"CN",region}).total>0);
 for(const [q,id] of [["香港大学","02zhqgq86"],["澳门大学","01r4q9n85"],["台湾大学","05bqach95"],
  ["北京大学","02v51f717"],["清华大学","03cve4549"],["微软亚洲研究院","0300m5276"]])
  assert.equal(api.search({q,country:"CN"}).items[0]?.[0],id,q);
 assert.equal(api.children("02kvxyf05").length,46);
 assert(api.children("034t30j35").some(r=>r[0]==="0090r4d87"));
 assert.equal(api.search({q:"00971b260",country:"GB"}).total,1);
 assert.equal(api.search({q:"00971b260",country:"CN"}).total,0)
});
