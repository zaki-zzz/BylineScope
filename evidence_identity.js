"use strict";
// Only identifiers explicitly present in a checked bundle are considered.
// No directory lookup, name matching or propagation of unobserved identifiers.
const EvidenceIdentity=(()=>{
 const pidPattern=/^[A-Za-z0-9-]{1,12}\/[A-Za-z0-9_-]{1,100}$/;
 const pidURL=/^https?:\/\/(?:www\.)?dblp\.org\/pid\/([A-Za-z0-9-]{1,12}\/[A-Za-z0-9_-]{1,100})(?:\.html)?$/;
 const orcidPattern=/^(?:https?:\/\/orcid\.org\/)?((?:[0-9]{4}-){3}[0-9]{3}[0-9X])$/i;

 function pid(value){
  if(typeof value!=="string"||value.length>256)return "";
  const id=value.trim();
  // Legacy DBLP profile paths can contain mixed case. Never fold the key.
  return pidPattern.test(id)?id:pidURL.exec(id)?.[1]||""
 }

 function orcid(value){
  if(typeof value!=="string"||value.length>256)return "";
  const match=orcidPattern.exec(value.trim());
  if(!match)return "";
  // ISO 7064 MOD 11-2 as in attribution._orcid. Validity does not establish ownership.
  const id=match[1].toUpperCase(),digits=id.replaceAll("-","");
  let sum=0;
  for(const ch of digits.slice(0,-1))sum=(sum+Number(ch))*2;
  return digits[15]==="0123456789X"[(12-sum%11)%11]?id:""
 }

 function resolve(profiles){
  if(!Array.isArray(profiles)||profiles.length>24)throw new TypeError("invalid evidence profile list");
  const rows=Array.from(profiles,(p,i)=>{
   if(!p||typeof p.sample!=="boolean")throw new TypeError("missing evidence namespace");
   return {group:i,state:"unlinked",pid:pid(p.pid),orcid:orcid(p.orcid)}
  });
  const seen=new Set();
  for(const [first,root] of rows.entries()){
   if(seen.has(first)||(!root.pid&&!root.orcid))continue;
   const pids=new Set(),orcids=new Set(),members=[first];
   seen.add(first);
   // Walk the whole component before assigning any group. A later bridge
   // between two distinct PIDs or ORCIDs invalidates every proposed join.
   for(const i of members){
    const current=rows[i];
    if(current.pid)pids.add(current.pid);
    if(current.orcid)orcids.add(current.orcid);
    for(const [j,next] of rows.entries()){
     if(seen.has(j)||profiles[i].sample!==profiles[j].sample)continue;
     if((current.pid&&current.pid===next.pid)||(current.orcid&&current.orcid===next.orcid)){
      seen.add(j);
      members.push(j)
     }
    }
   }
   const conflict=pids.size>1||orcids.size>1;
   const state=conflict?"conflict":pids.size&&orcids.size?"both":pids.size?"pid":"orcid";
   for(const i of members){
    rows[i].state=state;
    if(!conflict)rows[i].group=first
   }
  }
  return rows
 }
 return Object.freeze({resolve})
})();
if(typeof module!=="undefined")module.exports=EvidenceIdentity;
