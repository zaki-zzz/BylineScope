"use strict";
// Only bundled code goes into the worker. Registry strings are message data.
const LocalAtlas=(()=>{
 const labelHash="4aecc2b563a4f6f299286040e1259a91c190e7abad153d14b3b218ba753f8d8d";
 function boot(){
  let query;
  async function decode(encoded,hash){
   const text=atob(encoded),bytes=new Uint8Array(text.length);
   for(let i=0;i<text.length;i++)bytes[i]=text.charCodeAt(i);
   const stream=new Blob([bytes]).stream().pipeThrough(new DecompressionStream("gzip"));
   const raw=await new Response(stream).arrayBuffer();
   const digest=await crypto.subtle.digest("SHA-256",raw);
   if(Array.from(new Uint8Array(digest),n=>n.toString(16).padStart(2,"0")).join("")!==hash)throw Error("hash");
   return JSON.parse(new TextDecoder("utf-8",{fatal:true}).decode(raw))
  }
  self.onmessage=async({data:m})=>{
   const {id,op}=m;
   try{
    let result;
    if(op==="load"){
     const rows=await decode(m.payload,m.meta.sha256);
     const extras=await decode(m.labels,m.hash);
     if(rows.length!==m.meta.status.active)throw Error("count");
     const labels=new Map(extras.map(([key,qid,names])=>[key,[names,qid]]));
     const geo=new Map();
     for(const row of rows){
      const alt=labels.get(row[0]);
      if(alt)row.push(...alt);
      for(const [key,region] of row[5]){
       const country=["HK","MO","TW"].includes(key)?"CN":key;
       if(!geo.has(country))geo.set(country,new Set());
       if(region)geo.get(country).add(region)
      }
     }
     query=makeAtlasQuery(rows);
     result=Object.fromEntries(Array.from(geo,([k,v])=>[k,[...v]]))
    }else if(op==="search"){
     result=query.search(m.opts)
    }else if(op==="get"){
     const row=query.get(m.key);
     if(!row){result=null}
     else{
      const children=query.children(m.key);
      const offset=m.offset||0;
      result={row,parents:row[6].map(key=>query.get(key)).filter(Boolean),
       children:children.slice(offset,offset+10),total:children.length,offset}
     }
    }else throw Error("operation");
    postMessage({id,result})
   }catch(e){postMessage({id,error:e.message||"read"})}
  }
 }
 let worker=null,seq=0,loading=null;
 const waiting=new Map();
 function script(src){
  return new Promise((resolve,reject)=>{
   const s=document.createElement("script");s.src=src;
   s.onload=()=>{s.remove();resolve()};s.onerror=()=>{s.remove();reject(Error("asset"))};
   document.head.append(s)
  })
 }
 function close(){
  worker?.terminate();worker=null;loading=null;
  for(const job of waiting.values())job.reject(Error("closed"));
  waiting.clear()
 }
 function run(op,data){
  if(!worker)return Promise.reject(Error("closed"));
  const id=++seq;
  return new Promise((resolve,reject)=>{
   waiting.set(id,{resolve,reject});
   try{worker.postMessage({id,op,...data})}
   catch(e){waiting.delete(id);reject(e)}
  })
 }
 async function start(){
  const code='"use strict";\n'+makeAtlasQuery.toString()+"\n("+boot.toString()+")();";
  const url=URL.createObjectURL(new Blob([code],{type:"text/javascript"}));
  let instance;
  try{instance=new Worker(url,{name:"BylineScope institutions"})}finally{URL.revokeObjectURL(url)}
  worker=instance;
  instance.onmessage=({data})=>{
   const job=waiting.get(data.id);if(!job)return;
   waiting.delete(data.id);
   if(data.error)job.reject(Error(data.error));else job.resolve(data.result)
  };
  instance.onerror=()=>{if(worker===instance)close()};
  try{
   await Promise.all([script("atlas_data.min.js"),script("atlas_labels.min.js")]);
   if(worker!==instance)throw Error("closed");
   return await run("load",{meta:AtlasInfo57,payload:globalThis.AtlasSnapshot57,labels:globalThis.AtlasLabels57,hash:labelHash})
  }finally{delete globalThis.AtlasSnapshot57;delete globalThis.AtlasLabels57}
 }
 function open(){
  return loading??=start().catch(err=>{close();throw err})
 }
 return Object.freeze({open,close,search:opts=>run("search",{opts}),get:(key,offset=0)=>run("get",{key,offset})})
})();
