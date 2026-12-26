"use strict";
// Compact ROR rows stay local to this tab. Only the seven registry fields enter the export.
const AtlasList=(()=>{
 const limit=50;
 const orgUrl=id=>"https://ror.org/"+encodeURIComponent(id);
 const cells=values=>values.map(value=>{
  const text=String(value??"");
  // Check compatibility forms and ignored whitespace, preserving the original spelling.
  const literal=/^[\s\p{Cc}\p{Cf}]*[=+\-@]|^[\t\r\n]/u.test(text.normalize("NFKC"))?"'"+text:text;
  return '"'+literal.replaceAll('"','""')+'"'
 }).join(",");
 function record([id,name,zh,aliases,types,locations,parents]){
  return {id,url:orgUrl(id),name,zh,aliases:[...aliases],types:[...types],
   locations:locations.map(([country,region,city])=>({country,region,city})),parents:[...parents]}
 }
 function snapshot(items,version,doi){
  const key=doi.replace(/^https?:\/\/doi\.org\//i,"");
  return {schema:"institutions/1",source:{
   name:"Research Organization Registry",version,doi:key,url:"https://doi.org/"+key,
   license:"https://creativecommons.org/publicdomain/zero/1.0/",
   locations:"GeoNames via ROR · https://www.geonames.org/ · https://creativecommons.org/licenses/by/4.0/"
  },items}
 }
 function csv({items,source}){
  const rows=[cells(["ror_id","ror_url","name","name_zh","aliases","types","locations","parent_ror_ids",
   "ror_version","source_doi","source_url","license","location_attribution"])];
  for(const r of items){
   const places=r.locations.map(l=>[l.country,l.region,l.city].filter(Boolean).join(" / "));
   rows.push(cells([r.id,r.url,r.name,r.zh,r.aliases.join(" | "),r.types.join(" | "),places.join(" | "),
    r.parents.join(" | "),source.version,source.doi,source.url,source.license,source.locations]))
  }
  return "\uFEFF"+rows.join("\r\n")+"\r\n"
 }
 function mount(root,{version,doi,language,countryLabel,typeLabel,onView,onChange}){
  const selected=new Map();
  const t=(zh,en)=>language()==="en"?en:zh;
  const el=(tag,text="",cls="")=>{
   const n=root.ownerDocument.createElement(tag);
   n.textContent=text;if(cls)n.className=cls;return n
  };
  function button(text,fn,id){
   const b=el("button",text);b.type="button";b.onclick=fn;if(id)b.id=id;return b
  }
  const current=()=>snapshot([...selected.values()],version,doi);
  const has=id=>selected.has(id);
  function changed(){refresh();onChange()}
  function toggle(row){
   const id=row[0];
   if(selected.delete(id)){changed();return false}
   if(selected.size===limit)return false;
   selected.set(id,record(row));changed();return true
  }
  function refresh(){
   root.hidden=selected.size===0;
   root.replaceChildren();
   if(!selected.size)return;
   const frame=el("div","","atlasCompare");
   const head=el("div","","atlasCompareHead");
   const count=el("b",t("机构对比清单","Compare institutions")+" · "+selected.size+" / "+limit);
   count.setAttribute("aria-live","polite");
   const csvButton=button(t("下载 CSV","Save CSV"),()=>save46("institutions.csv",csv(current()),"text/csv;charset=utf-8"),"atlasListCSV");
   const jsonButton=button(t("下载 JSON","Save JSON"),()=>save46("institutions.json",JSON.stringify(current(),null,2),"application/json"),"atlasListJSON");
   const clear=button(t("清空清单","Clear list"),()=>{selected.clear();changed()},"atlasListClear");
   head.append(count,csvButton,jsonButton,clear);
   const tip=selected.size===limit?t("清单已满。请先移除一项。","List full. Remove an entry to add another."):
    t("清单只保留在当前页，刷新前请先下载。","Download your list before refreshing this page.");
   const detail=el("p","ROR "+version+" · "+tip,"caption");detail.setAttribute("role","status");
   const scroll=el("div","","atlasCompareScroll");
   const table=el("table"),titles=el("thead"),row=el("tr"),body=el("tbody");
   table.setAttribute("aria-label",t("已选机构对比","Selected institutions"));
   for(const name of [t("机构与标识","Institution and ID"),t("类型","Type"),t("登记地点","Locations"),t("操作","Actions")]){
    const h=el("th",name);h.scope="col";row.append(h)
   }
   titles.append(row);
   for(const r of selected.values()){
    const line=el("tr"),identity=el("th"),types=el("td"),places=el("td"),actions=el("td");
    const zh=r.zh&&r.zh!==r.name;
    const name=zh?t(r.zh,r.name):r.name;
    identity.scope="row";identity.append(el("b",name));
    if(zh)identity.append(el("span",t(r.name,r.zh),"caption"));
    const external=el("a","ROR "+r.id+" ↗");external.href=r.url;external.target="_blank";external.rel="noreferrer";
    identity.append(external);
    types.textContent=r.types.map(k=>typeLabel(k)||k).join(" · ")||"—";
    for(const {country,region,city} of r.locations){
     const label=country?(countryLabel(country)||country):"";
     const parts=[...new Set([label,region,city].filter(Boolean))];
     if(parts.length)places.append(el("div",parts.join(" · ")))
    }
    if(!places.childElementCount)places.textContent="—";
    const view=button(t("查看","View"),()=>onView(r.id));
    const remove=button(t("移除","Remove"),()=>{if(selected.delete(r.id))changed()});
    for(const b of [view,remove])b.setAttribute("aria-label",b.textContent+" "+name+" "+r.id);
    actions.append(view,remove);
    line.append(identity,types,places,actions);body.append(line)
   }
   table.append(titles,body);scroll.append(table);frame.append(head,detail,scroll);root.append(frame)
  }
  refresh();
  return {toggle,has,refresh}
 }
 return Object.freeze({mount})
})();
if(typeof module!=="undefined")module.exports=AtlasList;
