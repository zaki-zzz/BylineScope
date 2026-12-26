"use strict";
function mountAtlas57(host,lookup){
 const meta=AtlasInfo57,root=node("section");root.id="atlas57";
 host.prepend(root);
 const language=()=>document.documentElement.dataset.guide==="en"?"en":"zh";
 const t=(zh,en)=>language()==="en"?en:zh;
 const n=num=>num.toLocaleString("en-US");
 const codes={HK:["中国香港","Hong Kong, China"],MO:["中国澳门","Macao, China"],TW:["中国台湾","Taiwan, China"]};
 const labels={education:["教育机构","Education"],government:["政府机构","Government"],facility:["研究设施","Facility"],
  company:["企业","Company"],nonprofit:["非营利","Nonprofit"],healthcare:["医疗机构","Healthcare"],
  archive:["档案馆","Archive"],funder:["资助方","Funder"],other:["其他","Other"]};
 const locales={zh:new Intl.DisplayNames(["zh-CN"],{type:"region"}),en:new Intl.DisplayNames(["en"],{type:"region"})};
 const countryLabel=code=>codes[code]?t(...codes[code]):locales[language()].of(code)||code;
 const typeLabel=kind=>labels[kind]?t(...labels[kind]):kind;
 const regionLabel=key=>language()==="en"?meta.cn[key]||key:key;
 const place=([code,region,city])=>[countryLabel(code),...(!codes[code]&&region?[regionLabel(region)]:[]),city].filter(Boolean).join(" · ");
 const make=(tag,key,cls="")=>{const el=node(tag,"",cls);el.id="atlas"+key;return el};
 const btn=(title,fn,cls="")=>{const el=node("button",title,cls);el.type="button";el.onclick=fn;return el};
 const anchor=(href,title)=>{const el=node("a",title);el.href=href;el.target="_blank";el.rel="noreferrer";return el};
 const local=node("div","","atlasTop"),intro=node("div"),source=node("div","","atlasSource");
 local.append(intro,source);
 const form=make("form","Form"),q=make("input","Q"),country=make("select","Country"),region=make("select","Region"),kind=make("select","Kind");
 q.maxLength=140;q.autocomplete="off";q.type="search";
 const submit=make("button","Go","go");submit.type="submit";
 const clear=make("button","Clear");clear.type="button";
 const chips=node("div","","atlasChips"),label=node("p","","caption");
 const field=(el)=>{const l=node("label");l.htmlFor=el.id;l.append(node("span"),el);form.append(l);return l.firstChild};
 const fields=[q,country,region,kind].map(field);
 form.append(submit,clear);
 const note=make("p","Status","caption"),detail=make("div","Detail"),results=make("div","Rows"),saved=make("div","Saved");
 const pager=node("div","","atlasPager"),hint=node("p","","caption"),sleep=make("button","Sleep");
 note.setAttribute("role","status");detail.tabIndex=-1;
 const bottom=node("div","","atlasBottom");bottom.append(hint,sleep);
 root.append(local,form,chips,label,note,saved,detail,results,pager,bottom);
 let geo=null,current=null,focus=null,state={},request=0,view=0,started=false;
 const selected=AtlasList.mount(saved,{language,version:meta.version,doi:meta.doi,countryLabel,typeLabel,
  onView:key=>inspect(key,0,true),onChange:sync});
 function sync(){
  for(const el of root.querySelectorAll("[data-bookmark]")){
   const active=selected.has(el.dataset.bookmark);
   el.textContent=active?t("移出清单","Remove"):t("＋ 加入清单","+ Compare");
   el.setAttribute("aria-pressed",String(active))
  }
 }
 function bookmark(row){
  const el=btn("",()=>{
   const already=selected.has(row[0]);
   const added=selected.toggle(row);
   if(!already&&!added)note.textContent=t("清单已满，最多 50 家。","List full. Remove an item first.")
  });
  el.dataset.bookmark=row[0];return el
 }
 function options(el,choices,empty){
  const last=el.value;el.replaceChildren(new Option(empty,""));
  for(const [key,title] of choices)el.add(new Option(title,key));
  if(choices.some(([k])=>k===last))el.value=last
 }
 function subdivisions(){
  const key=country.value;
  const list=key==="CN"?Object.keys(meta.cn):[...(geo?.[key]||[])].sort((a,b)=>a.localeCompare(b));
  options(region,list.map(x=>[x,regionLabel(x)]),t("全部地区","All regions"));
  region.disabled=!key||!list.length
 }
 function titleOf(r){return language()==="zh"?(r[2]||r[7]?.[0]||r[1]):r[1]}
 function fieldsFor(row){
  const [id,name,zh,,types,addresses]=row;
  const secondary=titleOf(row)===name?zh||row[7]?.[0]||"":name;
  const text=node("div","","atlasText");
  if(secondary&&secondary!==titleOf(row))text.append(node("p",secondary,"atlasAlt"));
  text.append(node("p",addresses.map(place).join(" / "),"caption"),
   node("p",types.map(typeLabel).join(" · ")+"　/　"+id,"caption"));
  return text
 }
 function actions(row){
  const line=node("div","","atlasActions");line.append(bookmark(row),anchor("https://ror.org/"+row[0],"ROR ↗"));
  if(live)line.append(btn(t("查关联署名","Find bylines"),()=>lookup({id:row[0],name:row[1]})));
  return line
 }
 function nodeLink(r){return btn(titleOf(r),()=>inspect(r[0],0,true),"atlasLink")}
 function renderDetail(scroll=false){
  detail.replaceChildren();detail.hidden=!focus;
  results.hidden=!!focus&&current?.total===1&&current.items[0]?.[0]===focus.row[0];
  if(!focus)return;
  const {row,parents,children,total,offset}=focus;
  const close=btn(t("关闭详情","Close"),()=>{++view;focus=null;renderDetail()});
  const header=node("div","","atlasHead");
  header.append(node("small",t("机构关系　／　ROR","RELATIONSHIPS　／　ROR")),close);
  detail.append(header,node("h2",titleOf(row)),fieldsFor(row),actions(row));
  if(row[3].length)detail.append(node("p","ROR · "+row[3].join(" / "),"caption"));
  if(row[7]?.length){
   const extra=node("p","","caption");
   extra.append(anchor("https://www.wikidata.org/wiki/"+row[8],"Wikidata ↗"),"　"+row[7].join(" / "));
   detail.append(extra)
  }
  const tree=node("div","","atlasTree");
  for(const [heading,items] of [[t("上级机构","Parents")+" · "+parents.length,parents],[t("下级机构","Children")+" · "+total,children]]){
   const section=node("div");
   section.append(node("b",heading));
   for(const r of items)section.append(nodeLink(r));
   if(!items.length)section.append(node("p",t("当前目录未列明","No record in this snapshot"),"caption"));
   tree.append(section)
  }
  detail.append(tree);
  if(total>10){
   const bar=node("div","","atlasActions");
   if(offset)bar.append(btn(t("上一组","Previous"),()=>inspect(row[0],offset-10)));
   bar.append(node("span",(offset+1)+"–"+(offset+children.length)+" / "+total));
   if(offset+children.length<total)bar.append(btn(t("下一组","Next"),()=>inspect(row[0],offset+10)));
   detail.append(bar)
  }
  detail.append(node("p",t("关系来自此版 ROR。论文署名可能早于当前机构关系。","These are registry links. A paper may predate them."),"caption"));
  sync();if(scroll)detail.focus()
 }
 function renderResults(){
  results.replaceChildren();pager.replaceChildren();if(!current)return;
  const {items,page,total}=current,pages=Math.ceil(total/12);
  note.textContent=t("找到 "+n(total)+" 家机构",n(total)+" institutions")+
   (total?"　·　"+(page*12+1)+"–"+(page*12+items.length):t("。试试原文名称、缩写或 ROR 编号。",". Try the original spelling, abbreviation or ROR ID."));
  for(const row of items){
   const card=node("article");card.dataset.org=row[0];
   card.append(nodeLink(row),fieldsFor(row),actions(row));results.append(card)
  }
  if(pages>1){
   const step=i=>search(i,true);
   const prev=btn(t("上一页","Previous"),()=>step(page-1)),next=btn(t("下一页","Next"),()=>step(page+1));
   prev.disabled=!page;next.disabled=page>=pages-1;prev.id="atlasPrev";next.id="atlasNext";
   const jump=make("input","Page");jump.type="number";jump.min=1;jump.max=pages;jump.value=page+1;
   jump.setAttribute("aria-label",t("页码","Page"));
   const go=()=>{if(jump.value&&jump.checkValidity())step(+jump.value-1)};
   jump.onkeydown=e=>{if(e.key==="Enter")go()};
   pager.append(prev,jump," / "+n(pages),btn(t("跳转","Go"),go),next)
  }
  sync()
 }
 function fill(){
  intro.replaceChildren(node("small",t("机构目录　／　离线","ORGANIZATIONS　／　OFFLINE")),
    node("h2",n(meta.status.active)+t(" 家机构"," active institutions")),
    node("p",meta.date+"　·　"+Object.keys(meta.locations).length+t(" 个 ROR 地区代码"," ROR area codes")));
  source.replaceChildren(anchor("https://doi.org/"+meta.doi,"ROR "+meta.version+" ↗"),anchor("ATLAS.md",t("范围与来源 ↗","Coverage ↗")));
  const names=[t("名称、城市或 ROR","Name, city or ROR"),t("国家或地区","Country or area"),t("省级地区","Region"),t("机构类型","Type")];
  fields.forEach((el,i)=>el.textContent=names[i]);q.placeholder=t("如 清华大学、HKU、Inria","e.g. HKU, Inria, Cambridge");
  submit.textContent=t("检索","Search");clear.textContent=t("重置","Reset");
  const countries=[...new Set(Object.keys(meta.locations).map(c=>codes[c]?"CN":c))];
  countries.sort((a,b)=>countryLabel(a).localeCompare(countryLabel(b),language()));
  options(country,countries.map(c=>[c,countryLabel(c)]),t("全球","Worldwide"));subdivisions();
  options(kind,Object.keys(meta.types).map(k=>[k,typeLabel(k)]),t("全部类型","All types"));
  chips.replaceChildren();
  for(const [r,z,e] of [["","中国","China"],["中国香港","中国香港","Hong Kong, China"],["中国澳门","中国澳门","Macao, China"],["中国台湾","中国台湾","Taiwan, China"]]){
   const b=btn(t(z,e),()=>preset("",r,"CN"));b.dataset.region=r;chips.append(b)
  }
  for(const [z,e,s] of [["微软亚洲研究院","MSR Asia","0300m5276"],["DeepMind","DeepMind","00971b260"],["Inria","Inria","02kvxyf05"],["马普信息所","MPI-INF","01w19ak89"],["FAIR · Meta","FAIR · Meta","01zbnvs85"]]){
   chips.append(btn(t(z,e),()=>preset(s)))
  }
  label.textContent=t("点机构名称查看上下级与别名。FAIR 链接到 Meta 母机构。机构类型不限于计算机。",
   "Select a name for relationships and aliases. FAIR opens its parent Meta. All disciplines are included.");
  hint.textContent=t("机构与地点来自 ROR 和 GeoNames，部分检索名来自 Wikidata。","ROR organizations, GeoNames locations and selected Wikidata search labels.")+
   (live?t(" 只有点击查关联署名才会查询 DBLP。"," Select Find bylines to query DBLP."):
    t(" 查作者请启动 start.cmd 或 sh start.sh。"," For author lookups run start.cmd or sh start.sh."));
  sleep.textContent=t("释放目录内存","Unload directory");
  selected.refresh();renderResults();renderDetail()
 }
 function fail(){
  note.textContent=t("无法读取目录。请完整解压，在新版浏览器中重试。","Cannot read index. Extract all files and try a current browser.")
 }
 async function ready(){
  if(!geo){
   note.textContent=t("正在本机核对目录并建立索引…","Checking local data and indexing…");
   const data=await LocalAtlas.open();
   if(!geo){geo=data;subdivisions()}
  }
 }
 async function inspect(key,offset=0,scroll=false){
  const token=++view;
  try{
   await ready();const found=await LocalAtlas.get(key,offset);
   if(token!==view)return;
   focus=found;renderDetail(scroll)
  }catch{if(token===view)fail()}
 }
 async function search(page=0,scroll=false){
  started=true;
  const token=++request;view++;focus=null;renderDetail();
  if(!scroll)state={country:country.value,region:region.value,kind:kind.value,q:q.value.trim()};
  current=null;renderResults();
  try{
   await ready();if(token!==request)return;
   const d=await LocalAtlas.search({...state,page,size:12});
   if(token!==request)return;
   current=d;renderResults();if(scroll)note.scrollIntoView({block:"center"})
  }catch{if(token===request)fail()}
 }
 function preset(text="",area="",code=""){
  q.value=text;country.value=code;subdivisions();region.value=area;kind.value="";search()
 }
 function activate(){
  if(!started){started=true;search()}
 }
 sleep.onclick=()=>{
  if(!geo)return;
  LocalAtlas.close();++request;++view;geo=null;focus=null;current=null;started=false;
  renderDetail();renderResults();note.textContent=t("目录已卸载。再次检索会重新加载。","Directory unloaded. Search to reload.")
 };
 clear.onclick=()=>preset();
 form.onsubmit=e=>{e.preventDefault();search()};
 q.onsearch=()=>{if(!q.value)search()};
 country.onchange=()=>{region.value="";subdivisions();search()};
 region.onchange=kind.onchange=()=>search();
 document.addEventListener("guidechange",fill);
 fill();
 return {activate}
}
