"use strict";

// This function is also serialized as a standalone worker dependency.
// Rows: [ROR, primary name, Chinese name, aliases, types, addresses, parent IDs].
function makeAtlasQuery(rows){
 "use strict";
 const byId=new Map(),byParent=new Map(),cities=new Map(),names=[];
 const cn=new Set(["CN","HK","MO","TW"]);
 const asID=x=>String(x??"").trim().toLowerCase().replace(/^https?:\/\/ror\.org\//,"").replace(/\/$/,"");
 const special={"ß":"ss","æ":"ae","œ":"oe","ø":"o","ł":"l","đ":"d","ð":"d"};
 function fold(value){
  let text=String(value??"").toLowerCase().replace(/臺/g,"台");
  if(/[^\x00-\x7f]/.test(text)){
   // Strip marks on Latin letters only. Marks can be significant in other scripts.
   text=text.normalize("NFKD").replace(/(\p{Script=Latin})\p{M}+/gu,"$1")
    .replace(/[ßæœøłđð]/g,c=>special[c]).normalize("NFC");
  }
  const folded=text.replace(/['’]/g,"").replace(/[^\p{L}\p{N}\p{M}]+/gu," ").trim();
  return /^(?:[a-z] ){1,15}[a-z]$/.test(folded)?folded.replaceAll(" ",""):folded
 }
 function index(row){
  const id=asID(row[0]);
  if(!id||byId.has(id))return;
  byId.set(id,row);
  const labels=[];
  for(const label of [row[1],row[2],...row[3],...(row[7]||[])]){
   if(!label)continue;
   const s=fold(label);
   if(!s)continue;
   labels.push(s);
   // Include a compact alias when CJK words are separated by spaces.
   if(s.includes(" ")&&/[\p{Script=Han}\p{Script=Katakana}\p{Script=Hiragana}]/u.test(s))
    labels.push(s.replaceAll(" ",""))
  }
  // Exact phrases must end at a field boundary. Never join the end of a
  // primary name with the start of a translation to make a new phrase.
  names.push("\0"+labels.join("\0")+"\0");
  for(const address of row[5]){
   const city=address[2];
   if(city&&!cities.has(city))cities.set(city,fold(city))
  }
  for(const rawParent of row[6]){
   const parent=asID(rawParent);
   if(!parent||parent===id)continue;
   if(!byParent.has(parent))byParent.set(parent,[]);
   const children=byParent.get(parent);
   if(children[children.length-1]!==row)children.push(row)
  }
 }
 for(const row of rows)index(row);
 const unique=Array.from(byId.values());
 const get=id=>byId.get(asID(id))||null;
 const children=id=>(byParent.get(asID(id))||[]).slice();
 function at(address,country,region){
  const code=address[0];
  return (!country||country===code||(country==="CN"&&cn.has(code)))&&(!region||address[1]===region)
 }
 function nearby(addresses,country,region){
  if(!country&&!region)return true;
  for(const addr of addresses)if(at(addr,country,region))return true;
  return false
 }
 function find(q,country,region,kind){
  const eligible=row=>(!kind||row[4].includes(kind))&&nearby(row[5],country,region);
  if(!q)return !country&&!region&&!kind?unique:unique.filter(eligible);
  const direct=get(q);
  if(direct)return eligible(direct)?[direct]:[];
  if(/^https?:\/\//i.test(q)||/^0[0-9a-z]{6}[0-9]{2}$/i.test(q))return [];
  const phrase=fold(q).replace(/^the (?=.{4,})/u,"");
  if(!phrase)return [];
  const starts="\0"+phrase,exact=starts+"\0",withArticle="\0the "+phrase+"\0";
  const words=[...new Set(phrase.split(" "))].sort((x,y)=>y.length-x.length);
  const buckets=[[],[],[],[],[],[]];
  for(let i=0;i<unique.length;i++){
   const row=unique[i];
   if(!eligible(row))continue;
   const label=names[i];
   if(label.includes(exact)||label.includes(withArticle)){buckets[0].push(row);continue}
   if(label.includes(starts)){buckets[1].push(row);continue}
   if(label.includes(phrase)){buckets[2].push(row);continue}
   // Match unordered words across names or across a name and ONE eligible city.
   let needed=null;
   for(const word of words){
    if(!label.includes(word))(needed??=[]).push(word)
   }
   if(!needed){buckets[3].push(row);continue}
   for(const addr of row[5]){
    if(!at(addr,country,region))continue;
    const city=cities.get(addr[2]);
    if(!city||!city.includes(needed[0]))continue;
    if(needed.length>1&&!needed.every(x=>city.includes(x)))continue;
    buckets[needed.length===words.length?5:4].push(row);
    break
   }
  }
  return [].concat(...buckets)
 }
 // Keep only the current result for pagination. No persistent or remote state.
 let last=null,hits=[];
 function search({q="",country="",region="",kind="",page=0,size=20}={}){
  q=String(q??"").trim();country=String(country??"").trim().toUpperCase();
  kind=String(kind??"").trim().toLowerCase();region=String(region??"").trim();
  const key=JSON.stringify([q,country,region,kind]);
  if(key!==last){hits=find(q,country,region,kind);last=key}
  size=Number.isSafeInteger(size)&&size>0?size:20;
  const total=hits.length;
  page=Number.isSafeInteger(page)&&page>0?Math.min(page,Math.max(0,Math.ceil(total/size)-1)):0;
  return {total,page,items:hits.slice(page*size,(page+1)*size)}
 }
 return {search,get,children}
}
if(typeof module!=="undefined")module.exports=makeAtlasQuery;
