"use strict";
const RoleProof=(()=>{
 const kinds=["equal","cofirst","colast","corresponding","cocorresponding"];
 const levels={PDF:"original",LaTeX:"original",JATS:"full_text_annotation",OpenAlex:"aggregated_metadata"};
 const decisions=["pending","confirmed","uncertain","excluded"];
 const key=name=>String(name||"").normalize("NFKC").replace(/\s+/gu," ").trim().toLowerCase();
 const author=name=>String(name||"").trim().slice(0,180);
 const group=role=>role==="cocorresponding"?"corresponding":role;
 const same=(a,b)=>a.length===b.length&&a.every((name,i)=>!!key(name)&&key(name)===key(b[i]));
 function roster(list){
  if(!Array.isArray(list)||list.length>512||list.some(s=>typeof s!=="string"||s.length>180||!s.trim()))throw Error("roster");
  return list.map(author)
 }
 function compare({names,registry=null,tex=null,pdf=null}){
  const order=roster(names),matches=new Map(),items=[],warnings=[],different=new Set();
  for(const [i,n] of order.entries()){
   const norm=key(n);matches.set(norm,matches.has(norm)?null:i+1)
  }
  if([...matches.values()].includes(null))warnings.push("duplicate_names");
  if(registry?.names?.length&&!same(order,registry.names))warnings.push("registry_order");
  if(tex?.names?.length&&!same(order,tex.names))warnings.push("tex_order");
  if(tex?.notes?.length)warnings.push("tex_partial");
  function append(origin,x){
   if(!kinds.includes(x.kind)||!Object.hasOwn(levels,origin))return;
   const upstream=origin==="JATS"||origin==="OpenAlex",name=author(x.name);
   const possible=matches.get(key(name)),position=possible||null;
   const reason=!position?(possible===null?"repeated":"no_name"):
    upstream&&(!registry.names?.length||warnings.includes("registry_order")||x.position!==position)?"order":
    origin==="LaTeX"&&warnings.includes("tex_order")?"order":
    origin==="LaTeX"&&warnings.includes("tex_partial")?"partial":
    upstream&&x.coverage!=="ok"?"partial":"";
   const evidence={id:items.length+1,origin,level:levels[origin],name,kind:x.kind,
    position:reason?null:position,reason,sourcePosition:upstream?x.position:null,
    basis:String(x.basis||"").slice(0,1100)};
   if(upstream)Object.assign(evidence,{source:String(x.source||"").slice(0,1500),coverage:x.coverage||"unknown"});
   else Object.assign(evidence,{line:x.line,end:x.end,authorLine:x.authorLine,marker:String(x.marker||"").slice(0,70)});
   if(origin==="LaTeX")evidence.markerLine=x.markerLine||x.line;
   items.push(evidence)
  }
  for(const e of pdf?.items||[])append("PDF",e);
  for(const e of tex?.items||[])append("LaTeX",e);
  for(const e of registry?.items||[])if(e.origin==="JATS"||e.origin==="OpenAlex")append(e.origin,e);
  // A missing assertion is not a competing list. Compare like roles only.
  const comparisons=[];
  for(const kind of ["corresponding","equal","cofirst","colast"]){
   const sources=[];
   for(const origin of Object.keys(levels)){
    const entries=items.filter(x=>x.origin===origin&&group(x.kind)===kind);
    const positions=[...new Set(entries.map(x=>x.position).filter(Boolean))].sort((a,b)=>a-b);
    const unmatched=origin==="PDF"&&!!pdf?.unbound?.some(x=>group(x.kind)===kind);
    const incomplete=origin==="PDF"&&!!pdf?.notes?.length;
    if(entries.length||unmatched)sources.push({origin,positions,partial:incomplete||unmatched||entries.some(x=>x.reason)})
   }
   const active=sources.filter(s=>s.positions.length&&!s.partial);
   const unequal=new Set(active.map(s=>s.positions.join(","))).size>1;
   if(unequal)different.add(kind);
   comparisons.push({kind,sources,state:unequal?"different":active.length>=2?"same":active.length?"single":sources.length?"unresolved":"unknown"})
  }
  const authors=order.map((name,i)=>{
   const rows=items.filter(x=>x.position===i+1);
   const roles=[...new Set(rows.map(x=>x.kind))];
   return {name,position:i+1,roles:roles.filter(k=>!different.has(group(k))),disputed:roles.filter(k=>different.has(group(k))),entries:rows.map(e=>e.id)}
  });
  const unbound=(pdf?.unbound||[]).map(r=>({line:r.line,kind:r.kind,basis:String(r.basis||"").slice(0,1100),reason:r.reason}));
  return {authors,items,comparisons,warnings,unbound,summary:{authors:authors.length,entries:items.length,
   unresolved:items.filter(r=>!r.position).length+unbound.length,differences:different.size}}
 }
 function canonical(x){
  if(x===null||typeof x!=="object")return JSON.stringify(x);
  if(Array.isArray(x))return "["+x.map(canonical).join(",")+"]";
  return "{"+Object.keys(x).filter(k=>x[k]!==undefined).sort().map(k=>JSON.stringify(k)+":"+canonical(x[k])).join(",")+"}"
 }
 function restore(doc,facts){
  if(!doc||doc.schema!=="authorship/1"||!doc.facts||canonical(doc.facts)!==canonical(facts))throw Error("different");
  if(!Array.isArray(doc.reviews)||doc.reviews.length!==facts.items.length)throw Error("review");
  return doc.reviews.map((r,i)=>{
   if(!r||r.id!==i+1||!decisions.includes(r.state)||typeof r.note!=="string"||r.note.length>700)throw Error("review");
   return {id:i+1,state:r.state,note:r.note}
  })
 }
 return {compare,decisions,canonical,restore,roster}
})();
if(typeof module!=="undefined")module.exports=RoleProof;
