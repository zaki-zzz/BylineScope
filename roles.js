"use strict";
const labels49={corresponding:"通讯作者",equal:"同等贡献",cofirst:"共同一作",colast:"共同末位",cocorresponding:"共同通讯"};
const ordinal49=i=>["","第一作者","第二作者","第三作者"][i]||"第 "+i+" 作者";
const name49=x=>String(x||"").normalize("NFKC").toLowerCase().replace(/\s+[0-9]{4}$/,"").replace(/[^\p{L}\p{N}]/gu,"");
function track49(w){
 const v=w.venue||"",key=w.key||"",doi=w.doi||"";
 const alpha=/(?:^|[ /.(])(?:STOC|FOCS|SODA|CRYPTO)(?:$|[ /.)])/i.test(v+" "+key);
 let track="未标明";
 if(/\bfindings\b/i.test(v)||/^10\.18653\/v1\/\d{4}\.findings-/.test(doi))track="Findings";
 else if(/\b(workshops?|wkshp)\b/i.test(v))track="Workshop";
 else if(/\b(demos?|demonstrations?)\b/i.test(v)||/^10\.18653\/v1\/\d{4}\.[a-z]+-demo\./.test(doi))track="Demo";
 else if(/\bmain (?:track|conference)\b/i.test(v)||/^10\.18653\/v1\/\d{4}\.[a-z]+-main\./.test(doi))track="Main";
 else if(key.startsWith("journals/corr/")||/^10\.48550\/arxiv\./i.test(doi))track="预印本";
 return {track,alpha}
}
function role49(w,p){
 const d=p.credit49?.get(w.key)||{},order=d.order,a=p.base49?.[w.key];
 const valid=order?.state==="ok"&&order.positions.length===1;
 const inconsistent=valid&&a&&(a.position!==order.positions[0]||a.count!==order.count);
 const index=inconsistent?null:valid?order.positions[0]:order?null:a?.position;
 const count=index?(valid?order.count:a.count):null;
 const who=index?(valid?order.authors[index-1].name:a.name):"";
 const ranks=order?.authors||[];
 const evidence=[];
 for(const [origin,source] of [["JATS",d.jats],["OpenAlex",order?.openalex]]){
  if(!source)continue;
  const complete=source.state==="ok"&&(source.count??source.items.length)===count;
  for(const item of source.items){
   const target=complete&&index===item.position&&!!name49(who)&&name49(item.name)===name49(who)&&
    ranks.filter(x=>name49(x.name)===name49(who)).length===1&&
    source.items.filter(x=>name49(x.name)===name49(who)).length===1;
   for(const note of item.roles||[])evidence.push({origin,
    tier:p.demo?"synthetic":origin==="JATS"?"full_text_annotation":"aggregated_metadata",coverage:source.state,source:source.url,position:item.position,
    name:item.name||"署名未列",kind:note.kind,basis:note.basis,target:!!target})
  }
 }
 // An explicit correspondence list in one source can omit people listed in another.
 const contacts=origin=>new Set(evidence.filter(e=>e.origin===origin&&e.kind.includes("corresponding")&&e.coverage==="ok").map(e=>e.position));
 const a1=contacts("JATS"),a2=contacts("OpenAlex");
 const conflict=!!(a1.size&&a2.size&&(a1.size!==a2.size||[...a1].some(i=>!a2.has(i))));
 if(conflict)for(const e of evidence)if(e.kind.includes("corresponding"))e.target=false;
 const role= index?ordinal49(index)+(count===1?" · 独著":" / "+count):inconsistent?"来源顺序不同":"序位未核准";
 const data=track49(w);
 return {correspondenceDiffers:conflict,position:index||null,count,role,authors:ranks,checked:p.checked49||null,
  basis:p.demo?"虚构示例":valid&&!inconsistent?"DBLP 完整署名":index?"DBLP 署名位置":order?.reason||"待核对",
  evidence,jats:d.jats?.state||"未查询",openalex:order?.openalex?.state||"未查询",
  updates:lookups.get(w.doi)||null,...data}
}
function roleSummary49(x){
 return (x.correspondenceDiffers?"通讯位置来源不一致 | ":"")+x.evidence.map(e=>[e.origin,e.tier,e.coverage,ordinal49(e.position),e.name,labels49[e.kind],e.basis,e.source].join(" · ")).join(" | ")
}
function bind49(w,card,p){
 const view=node("section","","role49");
 card.append(view);
 function render(){
  const x=role49(w,p),state=p.credit49.get(w.key)||{},order=state.order;
  const top=node("div","","chips49");
  if(p.demo)top.append(node("b",x.role));
  else if(live&&(w.doi||w.pdf_url))top.append(do46(x.role+" · 看首页",()=>showPage49(w.pdf_url||w.doi,[p.name,...x.authors.map(a=>a.name)])));
  else top.append(link("https://dblp.org/rec/"+w.key,x.role+" ↗"));
  if(x.track!=="未标明")top.append(node("span",x.track));
  if(x.alpha)top.append(node("span","留意字母序 · 顺序不代表贡献比例","alpha49"));
  const shown=new Set();
  for(const e of x.evidence){
   const name=labels49[e.kind]+" · "+e.name+"　"+e.origin+(e.coverage==="ok"?"":" · 待核");
   if(shown.has(name+"#"+e.position))continue;
   shown.add(name+"#"+e.position);
   const a=p.demo?node("b",name+" · 示例"):link(e.source,name+" ↗");if(e.target)a.className="me49";top.append(a)
  }
  view.replaceChildren(top);
  if(x.correspondenceDiffers)view.append(node("p","原文注释和聚合记录列出的通讯位置不同。请逐人核对原文，暂不归入本人筛选。","caution48"));
  const list=node("div","","by49");
  for(const a of x.authors){
   const item=p.demo||!a.pid?node("span",ordinal49(a.position)+" "+a.name):link("https://dblp.org/pid/"+a.pid+".html",ordinal49(a.position)+" "+a.name);
   if(a.pid===p.pid)item.className="me49";
   list.append(item)
  }
  if(x.authors.length>6){
   const block=node("details");block.append(node("summary","展开全部 "+x.authors.length+" 个作者署名"),list);view.append(block)
  }else if(x.authors.length)view.append(list);
  const hints=[];
  if(!x.evidence.some(e=>["corresponding","cocorresponding"].includes(e.kind)))hints.push("通讯作者");
  if(!x.evidence.some(e=>e.kind==="cofirst"))hints.push("共同一作");
  if(hints.length)view.append(node("p",hints.join("、")+" · "+(state.pending?"读取中":x.jats==="ok"||x.openalex==="ok"?"已查来源未列明":"暂无已核实记录"),"caption"));
  if(order&&order.state!=="ok")view.append(node("p",order.reason,"caption"));
  const actions=node("div","","ops49");
  if(typeof openProof55==="function"){
   actions.append(do46("对照署名证据",()=>{
    const items=x.evidence.map(e=>{
     const source=e.origin==="JATS"?state.jats:order?.openalex;
     const count=source?.count??source?.items?.length;
     const aligned=count===x.authors.length&&source?.items?.filter(r=>name49(r.name)===name49(e.name)).length===1;
     return {...e,coverage:aligned?e.coverage:"partial"}
    });
    openProof55({title:w.title,identifier:p.demo?"":w.pdf_url||w.doi||"",demo:!!p.demo,alpha:x.alpha,
     names:x.authors.map(a=>a.name),items,doi:w.doi||"",key:w.key})
   }))
  }
  if(live&&w.doi)actions.append(do46(state.checking?"读取中…":"查原文署名注释",()=>getJats49(w,p)));
  if(w.doi)actions.append(link("https://pubpeer.com/search?q="+encodeURIComponent(w.doi),"查 PubPeer ↗"));
  const detail=node("details");
  detail.append(node("summary","署名依据与覆盖"),node("p",x.basis+"。JATS 公开全文　"+x.jats+"　·　OpenAlex　"+x.openalex));
  detail.append(node("p","JATS 读取公开论文中的作者注释。OpenAlex 是聚合数据库，所列通讯信息需对照原文。仅当同一作品的人数、姓名与位置一致且无重名时才加亮对应标签。未标共同一作的同等贡献单列。","caption"));
  for(const e of x.evidence)detail.append(p.demo?node("span","示例 · "+e.basis):link(e.source,e.origin+" · "+e.name+" · "+e.basis+" ↗"),node("br"));
  actions.append(detail);view.append(actions)
 }
 p.render49.set(w.key,render);render()
}

function refresh49(p){
 if(person!==p)return;
 let first=0,known=0,full=0;
 for(const w of p.works){
  const a=p.credit49.get(w.key)?.order,b=p.base49?.[w.key];
  if(a?.state==="ok")full++;
  if(a?a.state==="ok":b){
   if(a&&b&&(a.positions[0]!==b.position||a.count!==b.count))continue;
   known++;if((a?.positions[0]??b?.position)===1)first++
  }
 }
 $("summary49").textContent="署名顺序 "+known+" / "+p.works.length+"　·　排第一 "+first+"　·　完整作者表 "+full;
 for(const render of p.render49.values())render()
}
async function getJats49(w,p){
 const s=p.credit49.get(w.key)||{};
 if(s.checking||!w.doi)return;
 p.credit49.set(w.key,s);s.checking=true;p.render49.get(w.key)?.();
 try{
  const j=await query("credit-source",w.doi);
  if(j.doi!==w.doi.toLowerCase())throw Error();
  s.jats=j
 }catch{s.jats={state:"error",items:[]}}
 finally{s.checking=false;if(p===person){if($("filter49").selectedIndex>=7)filterWorks();else p.render49.get(w.key)?.()}}
}
async function load49(rows,p){
 rows=rows.filter(w=>!p.credit49.get(w.key)?.pending&&p.credit49.get(w.key)?.order?.state!=="ok");
 if(!rows.length)return true;
 for(const w of rows){
  const s=p.credit49.get(w.key)||{};s.pending=true;p.credit49.set(w.key,s)
 }
 refresh49(p);
 let ok=true;
 try{
  const d=await request47("orders",{pid:p.pid,keys:rows.map(w=>w.key)});
  if(d.items.length!==rows.length||d.items.some((o,i)=>o.key!==rows[i].key))throw Error();
  d.items.forEach((o,i)=>{
   if(rows[i].doi&&o.doi!==rows[i].doi.toLowerCase())o.openalex=null;
   p.credit49.get(o.key).order=o
  });
  if(d.items.every(o=>o.state==="error"))ok=false
 }catch{ok=false}
 finally{for(const w of rows)p.credit49.get(w.key).pending=false;refresh49(p)}
 return ok
}
function init49(p,demo){
 p.credit49=new Map(Object.entries(demo?window.SYNTHETIC_ORDERS:{}));p.render49=new Map();p.base49={};p.checked49=null;
 const note=node("p","","caption");note.id="summary49";note.setAttribute("role","status");
 const scope=node("div","","ops49"),feedback=node("p","","caption");
 const choices=options46(["所有署名","排第一（含独著）","排第二","排第三","第四及以后","独著","序位待核","有通讯标注的作品","有共同贡献标注的作品","本人有明确通讯标注","本人有明确共同一作标注"]);
 choices.id="filter49";choices.setAttribute("aria-label","按署名筛选");choices.onchange=filterWorks;
 let busy=false,cancel=false;
 const run=do46("补齐所选范围的作者与通讯标注",async()=>{
  if(busy){cancel=true;feedback.textContent="本批结束后停止。";return}
  const rows=scope46().slice();if(!rows.length)return;
  busy=true;cancel=false;run.textContent="停止后续批次";
  let i=0,fail=false;
  try{
   while(p===person&&!cancel&&i<rows.length){
    const batch=rows.slice(i,i+40);
    feedback.textContent="正在查 DBLP 和 OpenAlex　"+i+" / "+rows.length;
    if(!await load49(batch,p)){fail=true;break}
    i+=batch.length;
    if(i<rows.length)await new Promise(resolve=>setTimeout(resolve,600))
   }
   feedback.textContent=(fail?"查询未完成，保留现有记录。":cancel?"已停止。":"查询结束。")+"处理 "+i+" / "+rows.length+" 篇。缺项见每篇来源说明。"
  }finally{busy=false;run.textContent="补齐所选范围的作者与通讯标注";if(p===person&&choices.selectedIndex)filterWorks()}
 });
 scope.append(choices);if(live&&!demo)scope.append(run);
 $("orderDesk").replaceChildren(scope,note,feedback,node("p",demo?"五篇虚构论文。筛选「排第二」，查看共同一作说明，再试试导出 JSON。":"顺序取自 DBLP。通讯标注先查 OpenAlex，逐篇可查公开全文 JATS。字母序和同等贡献需看原文。按下方导出范围批量查询，每批至多 40 篇。","caption"));
 function apply(d){
  if(p!==person||d.pid!==p.pid)return;
  p.base49=d.items;p.checked49=d.checked;refresh49(p);
  if(d.partial)feedback.textContent="署名查询达到条数上限，未加载的条目可按批补查。";
  if(choices.selectedIndex)filterWorks()
 }
 if(demo&&window.DEMO49)apply(window.DEMO49);
 else if(live)query("positions",p.pid).then(apply).catch(()=>{feedback.textContent="未取得全档案顺序，可按批核对。"})
}
function accept49(w,p){
 const mode=$("filter49")?.selectedIndex||0;if(!mode)return true;
 const r=role49(w,p);
 return [true,r.position===1,r.position===2,r.position===3,r.position>=4,r.count===1,!r.position,
  r.evidence.some(e=>e.kind.includes("corresponding")),r.evidence.some(e=>["cofirst","colast","equal"].includes(e.kind)),
  r.evidence.some(e=>e.target&&e.kind.includes("corresponding")),
  r.evidence.some(e=>e.target&&e.kind==="cofirst")][mode]
}
function view49(rows,p){
 if(!live||p.demo||!rows.length)return;
 const token=drawId;
 window.setTimeout(()=>{if(token===drawId&&p===person)load49(rows,p)},500)
}
