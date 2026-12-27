"use strict";
// Build only from ReceivedBag.open's checked bytes. No reader notes or decisions.
const EvidenceMap=(()=>{
 const common=typeof module!=="undefined"&&module.exports;
 const json=common?require("./received_bag.js"):ReceivedBag;
 const identity=common?require("./evidence_identity.js"):EvidenceIdentity;
 const MAX=256, bytes=2*1024*1024;
 const clean=(s,n=220)=>typeof s==="string"?s.replace(/[\u0000-\u001f\u007f-\u009f\u202a-\u202e\u2066-\u2069]/g," ").trim().slice(0,n):"";
 const object=x=>x&&typeof x==="object"&&!Array.isArray(x);
 function doi(s){
  if(typeof s!=="string"||s.length>300)return "";
  const raw=s.trim().replace(/^https?:\/\/(?:dx\.)?doi\.org\//i,"");
  return /^10\.\d{4,9}\/[!-~]+$/.test(raw)&&!/[<>"?#]/.test(raw)?raw.toLowerCase():""
 }
 function hash(s){return typeof s==="string"&&/^[0-9a-f]{64}$/.test(s)?s:""}
 function parse(bag,i){
  const file=bag.files.get(bag.review.items[i].path);
  return json.parseJSON(new TextDecoder("utf-8",{fatal:true}).decode(file))
 }
 function build(bag){
  const nodes=[],edges=[],profiles=[],owners=new Map(),ids=new Map();
  const items=bag.review.items.map(({path,sha256,origin},i)=>{
   const item={path,sha256,sample:origin==="example",status:"opaque"};
   if(!path.endsWith(".json"))return item;
   if(bag.files.get(path).length>bytes){item.status="limit";return item}
   try{
    const d=parse(bag,i);
    if(!object(d))return item;
    item.sample ||= d.demo===true||d.synthetic===true||d.source==="synthetic"||d.facts?.example===true||d.includes_examples===true||d.catalog?.synthetic===true;
    if(d.schema==="works/1"&&Array.isArray(d.works)&&d.works.length&&clean(d.profile)){
     owners.set(i,profiles.length);
     profiles.push({sample:item.sample,name:clean(d.profile),pid:d.pid,
      orcid:d.orcid??(d.directory?.basis==="CSRankings + DBLP ORCID"?d.directory.orcid:"")})
    }
    if(["works/1","authorship/1","metric-check/1","figure-pair/1","figure-batch/1"].includes(d.schema)||
       (!d.schema&&Array.isArray(d.works)&&Array.isArray(d.review_queue)&&object(d.summary)))item.status="indexed"
   }catch{item.status="invalid"}
   return item
  });
  const people=identity.resolve(profiles);
  for(const [i,item] of items.entries()){
   if(item.status!=="indexed")continue;
   const d=parse(bag,i),start=edges.length;
   const keyPrefix=item.sample?"demo/":"file/";
   function node(kind,key,label,detail=""){
    const id=keyPrefix+kind+"/"+key;
    if(!ids.has(id)){
     const v={id:"n"+(nodes.length+1),kind,label:clean(label)||("#"+(i+1)),detail:clean(detail,340),sample:item.sample};
     nodes.push(v);ids.set(id,v)
    }
    return ids.get(id).id
   }
   function edge(from,to,layer,relation,pointer,detail=""){
    edges.push({from,to,layer,relation,detail:clean(detail),item:i,pointer})
   }
   const attachment=()=>node("attachment",i,"#"+(i+1)+" · "+item.path.split("/").pop(),item.sha256);
   function paper(raw,title,pointer){
    const id=doi(raw);
    return node("paper",id||("local/"+i+pointer),clean(title)||id||("#"+(i+1)+" "+pointer),id)
   }
   function entries(rows,visit){
    if(!Array.isArray(rows)||!rows.length){item.status="invalid";return}
    for(const [k,r] of rows.entries()){
     if(edges.length-start>=MAX||k>=MAX){item.status="limit";break}
     if(!object(r)){item.status="invalid";continue}
     visit(r,k)
    }
   }
   if(d.schema==="works/1"){
    const idx=owners.get(i);
    if(idx===undefined){item.status="invalid";continue}
    const p=profiles[idx],r=people[idx];
    const who=node("person",r.group,p.name,[r.pid,r.orcid].filter(Boolean).join(" · ")||("#"+(i+1)));
    if(r.state==="conflict"||r.state==="unlinked"){
     edge(attachment(),who,"lead",r.state==="conflict"?"conflict":"unresolved","/profile",p.name)
    }
    entries(d.works,(w,k)=>{
     const ptr="/works/"+k;
     if(!clean(w.title)&&!doi(w.doi)){item.status="invalid";return}
     edge(who,paper(w.doi,w.title,ptr),"fact","authored",ptr,p.name)
    })
   }else if(d.schema==="authorship/1"){
    const f=d.facts;
    if(!object(f)||!Array.isArray(f.authors)||(!clean(f.title)&&!doi(f.doi))){item.status="invalid";continue}
    const work=paper(f.doi,f.title,"/facts");
    edge(work,attachment(),"fact","byline","/facts/authors",String(f.authors.length));
    for(const name of ["pdf","tex"]){
     const sha=hash(f[name]?.sha256);
     if(sha)edge(work,node("attachment","hash/"+sha,name.toUpperCase()+" · "+sha.slice(0,12),sha),
               "fact","source","/facts/"+name+"/sha256")
    }
   }else if(d.schema==="metric-check/1"){
    const m=common?require("./metric.js"):MetricCheck;
    const anchor=doi(d.locator);
    const left=()=>anchor?paper(anchor,"","/locator"):attachment();
    entries(d.rows,(row,k)=>{
     const ptr="/rows/"+k;
     if(!Number.isSafeInteger(row.line)||row.line<1||typeof row.input!=="string"||
        /[\r\n]/.test(row.input)||row.input.length>m.maxChars){item.status="invalid";return}
     let fresh;
     try{
      const v=m.check(row.input,{average:d.average,scale:d.scale});
      if(v.rows.length!==1||!d.average||!d.scale)throw Error();
      fresh=v.rows[0]
     }catch{item.status="invalid";return}
     const state=fresh.state;
     const label=(fresh.label?clean(fresh.label,90)+" · ":"")+"L"+row.line;
     const value=node("measure",i+"/"+k,label,clean(fresh.input));
     const differs=state!==row.state;
     const layer=differs||["undefined","invalid","skipped"].includes(state)?"lead":state==="outside"?"difference":"fact";
     edge(left(),value,layer,differs?"conflict":"metric",ptr,state)
    })
   }else if(d.schema==="figure-pair/1"||d.schema==="figure-batch/1"){
    const batch=d.schema==="figure-batch/1";
    entries(batch?d.pairs:[d],(pair,k)=>{
     const ptr=batch?"/pairs/"+k:"";
     if(pair.match?.status!=="candidate")return;
     const a=hash(pair.left?.sha256),b=hash(pair.right?.sha256);
     if(!a||!b){item.status="invalid";return}
     if(edges.length-start>MAX-3){item.status="limit";return}
     const part=(side,sha)=>node("candidate",i+ptr+"/"+side,sha.slice(0,12)+" · "+side,sha);
     edge(part("left",a),part("right",b),"lead","similarity",ptr+"/match/status");
     for(const [side,sha] of [["left",a],["right",b]]){
      edge(part(side,sha),node("attachment","hash/"+sha,sha.slice(0,12),sha),"fact","source",ptr+"/"+side+"/sha256")
     }
    })
   }else{
    entries(d.works,(row,k)=>{
     const base="/works/"+k,subject=doi(row.doi);
     if(!Array.isArray(row.events)){item.status="invalid";return}
     if(!row.events.length)return;
     entries(row.events,(event,j)=>{
      const ptr=base+"/events/"+j,other=doi(event.doi);
      if(!subject||!other||subject===other||!["updated-by","update-to"].includes(event.direction)){
       item.status="invalid";return
      }
      const forward=event.direction==="updated-by";
      const from=paper(forward?subject:other,forward?row.title:"",base);
      const target=forward?other:subject;
      const type=typeof event.type==="string"&&/^[a-z_]{1,48}$/.test(event.type)?event.type:"";
      edge(from,node("notice",target,target),"fact","updated",ptr,type)
     })
    })
   }
   if(edges.length===start&&item.status==="indexed")item.status="opaque"
  }
  return {schema:"evidence-map/1",sha256:bag.sha256,items,nodes,edges}
 }
 async function sample(zip){
  const B=common?require("./bundle.js"):BylineBag;
  const metric=common?require("./metric.js"):MetricCheck;
  const date=new Date("2026-01-05T08:00:00.000Z");
  const doi="10.0000/orbit-demo",title="Orbit · Table 2";
  const metrics=metric.check("Orbit 0.80 0.60 0.75\nComet 0.80 0.80 0.80",
   {average:"binary",scale:"ratio",locator:doi,demo:true});
  metrics.generated=date.toISOString();
  const works=(pid,title,doi)=>({schema:"works/1",profile:"Lin Q. · 示例",pid,
   source:"synthetic",partial:true,works:[{title,doi}]});
  const docs=[
   ["Orbit · A",works("lab/Example_A",title,doi)],
   ["Orbit · B",works("lab/Example_B","Orbit · Appendix","10.0000/orbit-appendix")],
   ["Orbit · DOI",{demo:true,summary:{checked:1},review_queue:[doi],
    works:[{doi,title,events:[{direction:"updated-by",type:"correction",doi:"10.0000/orbit-update"}]}]}],
   ["Orbit · F1",metrics],
   ["Orbit · Byline",{schema:"authorship/1",demo:true,
    facts:{title,doi,authors:["Lin Q. · 示例","Example M."]}}],
   ["Orbit · F1 ?",{...metric.check("Orbit 0.80 0.60 0.75",
    {average:"unknown",scale:"ratio",locator:doi,demo:true}),generated:date.toISOString()}]
  ];
  const entries=docs.map(([label,doc])=>({label,data:B.bytes(JSON.stringify(doc,null,2)+"\n"),
    ext:"json",origin:"example",added:date,status:"pending"}));
  return B.build(entries,"Orbit · 虚构材料 / Synthetic records","",zip,date)
 }
 return Object.freeze({build,sample})
})();
if(typeof module!=="undefined")module.exports=EvidenceMap;
