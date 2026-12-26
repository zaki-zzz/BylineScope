"use strict";
(()=>{
 const P=$("parallelPanel"),D=ParallelDocs,M=ParallelMatch;
 const en=()=>document.documentElement.dataset.guide==="en";
 const t=(zh,eng)=>en()?eng:zh;
 const texts=[];
 function copy(el,zh,eng,attr="textContent"){
  const apply=()=>el[attr]=t(zh,eng);texts.push(apply);apply();return el
 }
 function words(tag,zh,eng,cls=""){return copy(node(tag,"",cls),zh,eng)}
 const id=(el,k)=>{el.id="para"+k;return el};
 function button(k,zh,eng,fn,cls=""){return copy(id(do46("",fn,cls),k),zh,eng)}
 function bar(...els){const box=node("div","","paraBar");box.append(...els);return box}
 function label(zh,eng,field){
  const l=node("label");l.append(words("span",zh,eng),field);return l
 }
 function select(k,values){
  const el=id(node("select"),k);
  for(const [key,[zh,eng]] of Object.entries(values)){
   const opt=words("option",zh,eng);opt.value=key;el.append(opt)
  }
  return el
 }
 function guide(name,zh,eng){
  const a=words("a",zh,eng);a.href=name+".md";a.target="_blank";a.rel="noreferrer";return a
 }
 const inputs=node("div","","paraColumns"),controls=node("div"),out=id(node("div"),"Results");
 const status=id(node("p","","paraMessage"),"Status");status.setAttribute("role","status");
 const alerts={empty:["两侧都要有可比对的段落。","Supply at least one segment per side."],
  large:["每侧最多 48 万字符，请缩小范围。","Reduce text to 480,000 characters per side."],
  count:["超过每侧 240 段，请分批或按空行分段。","Over 240 segments per side. Split the input or use blank lines."],
  format:["无法读取材料，请检查文件与分段设置。","Check the file type and segment settings."],
  binding:["段落摘要或顺序不同。请按当前材料重新生成语义结果。","The segment hashes or order have changed. Recompute the semantic results."],
  shape:["语义结果格式不符，请检查文件。","Invalid model result. Check the file."]};
 function problem(err){return err.code&&alerts[err.code]?t(...alerts[err.code]):err.message}
 const reviewStates={pending:["待复核","Pending"],shared:["已找到共同出处","Shared source found"],
  distinct:["内容有别","Different findings"],uncertain:["仍需补证","Need context"]};
 const relation=select("Relation",{unknown:["关系待确认","Unknown relationship"],version:["预印本、修订或正式版","Versions of the same work"],
  translation:["注明翻译或转载","Declared translation or republication"],shared:["共用数据或方法","Shared data or method"],other:["其他关系","Other"]});
 const filter=select("Filter",{all:["全部候选","All candidates"],both:["两路同时找到","Found by both"],lex:["有共同线索","Lexical signals"],model:["仅语义近邻","Model only"],notes:["有人工记录","With review"]});
 let active=null,index=0,busy=false,notice=null;
 const say=(zh,eng)=>{notice=[zh,eng];status.textContent=t(zh,eng)};
 function reset(){
  active=null;index=0;filter.value="all";out.replaceChildren();notice=null;status.textContent=""
 }
 async function task(fn){
  if(busy)return;
  busy=true;controls.inert=true;out.inert=true;
  try{await fn()}
  catch(err){
   const message=problem(err);
   say(message+(active?" 下方保留上一次结果。":""),message+(active?" Previous results are still shown.":""))
  }
  finally{controls.inert=false;out.inert=false;busy=false}
 }
 function side(k){
  const root=node("section","","paraSide"),line=words("h2","材料 "+k,"Document "+k);
  const input=id(node("textarea"),k+"Text"),locator=id(node("input"),k+"Locator"),files=id(node("input"),k+"File");
  const info=node("p","","caption"),mode=select(k+"Mode",{paragraph:["空行分段","Blank lines"],line:["逐行比较","One segment per line"]});
  const omit=id(node("input"),k+"Omit");omit.type="checkbox";omit.checked=true;
  files.type="file";files.accept=".pdf,.txt";files.hidden=true;
  input.rows=7;input.spellcheck=false;locator.maxLength=500;
  copy(input,"粘贴原文。中文和英文均可，段落间留一个空行。","Paste text in either language. Separate paragraphs with a blank line.","placeholder");
  copy(locator,"论文、版本、DOI 或章节（可选）","Title, version, DOI or section (optional)","placeholder");
  let file=null,demo=false;
  function update(){
   const msg=file?(file.kind==="pdf"?t("PDF · "+file.pages.length+" 页","PDF · "+file.pages.length+" pages"):"TXT"):
    (demo?t("含虚构示例","Fictional example"):t("粘贴文本","Pasted text"));
   info.textContent=msg+" · "+input.value.length+t(" 字符"," characters")+
    (file?.truncated?t(" · 只提取了前 160 页"," · Limited to first 160 pages"):"")+
    (input.readOnly?t(" · 只读，清空后可粘贴"," · Read-only. Clear before pasting."):"")
  }
  function replace(data,synthetic=false){
   file=data;demo=synthetic;input.readOnly=!!data;
   input.value=file?file.pages.join("\n\n"):synthetic?(k==="A"?M.demo.left:M.demo.right).join("\n\n"):"";
   if(input.value.length>D.maxChars&&file)input.value=input.value.slice(0,D.maxChars);
   locator.value="";mode.value="paragraph";omit.checked=true;files.value="";reset();update()
  }
  const clear=button(k+"Clear","清空","Clear",()=>replace(null));
  function source(){return {...(file||{pages:[input.value],kind:"text"}),locator:locator.value}}
  const read=button(k+"Read","打开 PDF / TXT","Open PDF / TXT",()=>files.click());
  files.onchange=()=>{
   const raw=files.files[0];files.value="";if(!raw)return;
   task(async()=>{
    say("正在本机读取 "+k+"…","Reading "+k+" locally…");
    let pages,kind,truncated=false;
    if(!raw.size||raw.size>24*1024*1024)throw Error(t("文件为空或超过 24 MiB。","Empty file or larger than 24 MiB."));
    const fileHash=await BylineBag.hash(await raw.arrayBuffer());
    if(/\.pdf$/i.test(raw.name)){
     if(!live)throw Error(t("PDF 需启动本机服务并安装 Poppler。也可直接粘贴文本。","Start the local app with Poppler for PDFs or paste text."));
     const r=await fetch("/api/extract",{method:"POST",headers:{"Content-Type":"application/pdf","X-Study":"1"},body:raw});
     if(!r.ok)throw Error(t("未能提取 PDF，请确认文字层、Poppler 和文件大小。","PDF extraction failed. Check text layer, Poppler and size."));
     const payload=await r.json();pages=payload.pages;kind="pdf";truncated=!!payload.truncated;
     if(payload.sha256!==fileHash)throw Error(t("文件摘要不同。","The original file has changed."))
    }else if(/\.txt$/i.test(raw.name)){
     kind="txt";
     try{pages=[new TextDecoder("utf-8",{fatal:true}).decode(await raw.arrayBuffer())]}
     catch{throw Error(t("请选择 UTF-8 文本。","Choose a UTF-8 text file."))}
    }else throw Error(t(...alerts.format));
    if(pages.join("\n\n").length>D.maxChars)throw Error(t(...alerts.large));
    if(!pages.some(x=>x.trim()))throw Error(t(...alerts.empty));
    replace({kind,pages,fileHash,truncated})
   })
  };
  for(const el of [input,mode,omit,locator])el.oninput=()=>{reset();update()};
  root.append(bar(line,read,files,clear),label("来源与版本","Source and version",locator),label("原文","Source text",input),
   bar(mode,label("略过文末参考文献","Stop at references",omit)),info);
  copy(mode,k+" 分段方式",k+" segmentation","title");mode.setAttribute("aria-label",k+" segmentation / 分段方式");
  inputs.append(root);update();
  return {replace,update,source,isDemo:()=>demo,prepare:()=>D.prepare(source(),{mode:mode.value,omit:omit.checked})}
 }
 const A=side("A"),B=side("B");
 const clear=button("Clear","清空两侧","Clear both",()=>{A.replace(null);B.replace(null);relation.value="unknown"});
 const demo=button("Demo","试用虚构论文","Try examples",()=>{
  if((A.source().pages.some(Boolean)||B.source().pages.some(Boolean))&&!confirm(t("替换两侧文本与当前记录？","Replace both documents and review notes?")))return;
  A.replace(null,true);B.replace(null,true);relation.value="unknown";run("base")
 });
 const start=button("Run","查找共同线索","Match passages",()=>run("base"),"go");
 const local=button("Local","用本机模型补查","Add local model results",()=>run("local"));
 const exporter=button("Input","保存分段输入","Save model input",()=>run("save"));
 const picker=id(node("input"),"File");picker.type="file";picker.accept=".json";picker.hidden=true;
 const importer=button("Import","导入模型结果","Load model results",()=>picker.click());
 picker.onchange=()=>{const file=picker.files[0];picker.value="";if(file)run("import",file)};
 const advanced=node("details"),instructions=words("p",
  "可选。模型只在已配置的本机服务内运行。也可导出完整分段文本，用本机脚本计算后载入 JSON。结果按段落摘要和顺序核对。输入与报告包含原文，请妥善保管。",
  "Optional. Use the configured local server, or save the complete segments, run the local script and load its result. Segment hashes and order must match. Keep text and reports private.");
 advanced.append(words("summary","语义近邻 · 本机模型与离线文件","Semantic neighbours · local model or files"),instructions,
  bar(local,exporter,importer,picker,guide("SEMANTIC","安装与运行 ↗","Setup guide ↗")));
 controls.append(bar(demo,clear,guide("PARALLEL","操作与限制 ↗","How to compare ↗")),inputs,
  bar(label("已知关系","Document relationship",relation),start),advanced);
 P.append(node("small","11　／　TEXT PAIRS"),words("h1","把两种语言的段落放在一起读。","Read two texts side by side."),
  words("p","按术语、数字、方法名和标识符定位候选段落。请核对文献版本、翻译声明和上下文。PDF 只在本机提取文字。","Find passages by shared concepts, numbers, methods and identifiers. Check versions, translations and context. PDF extraction stays local."),
  controls,status,out);
 function download(file,data){save46(file,JSON.stringify(data,null,2),"application/json")}
 function run(method,file){
  task(async()=>{
   const [left,right]=await Promise.all([A.prepare(),B.prepare()]);
   const doc=D.input(left,right);
   if(method==="save"){
    download("paragraphs.json",doc);say("已生成完整分段文本，文件含原文。","The saved input includes all segmented text.");return
   }
   let model=null;
   if(method==="import"||method==="local"){
    let raw;
    if(file){
     if(file.size>1024*1024)throw Error(t(...alerts.shape));
     try{raw=JSON.parse(await file.text())}catch{throw Error(t(...alerts.shape))}
    }else{
     if(!live)throw Error(t("请用启用了语义模型的本机服务，或导入脚本结果。","Start a model-enabled local server or import a result."));
     say("本机模型正在计算语义近邻，请稍候…","Computing semantic neighbours locally…");
     const response=await fetch("/api/semantic",{method:"POST",headers:{"Content-Type":"application/json","X-Study":"1"},body:JSON.stringify(doc)});
     if(!response.ok){
      const error=(await response.json()).error;
      if(error==="not_configured")throw Error(t("服务未配置模型。请参阅安装与运行，或使用基础匹配。","No encoder configured. See Setup guide or use Match passages."));
      throw Error(t("未能取得语义结果。请检查本机依赖、模型与输入长度。","Check model availability, dependencies and input length."))
     }
     raw=await response.json()
    }
    model=D.semantic(raw,left,right);model.provenance=file?"imported":"local"
   }
   if(active?.model&&method==="base"&&!confirm(t("仅保留基础比对？只在语义近邻中的笔记会丢失。","Keep lexical matches only? Notes unique to model pairs will be lost.")))return;
   const lexical=M.compare(left.texts,right.texts);
   const pairs=D.merge(left,right,lexical,model,active?.pairs||[]);
   if(active?.model&&model&&active.pairs.some(x=>(x.review.note||x.review.state!=="pending")&&!pairs.some(p=>p.a===x.a&&p.b===x.b))&&
     !confirm(t("有笔记的候选不在新结果中。继续替换？","Some reviewed pairs would be removed. Replace the previous results?")))return;
   active={left,right,lexical,pairs,model,demo:A.isDemo()||B.isDemo(),generated:new Date().toISOString()};
   index=0;filter.value="all";notice=null;status.textContent="";render()
  })
 }
 function position(d,i){
  const part=d.metadata.segments[i];
  return (d.metadata.kind==="pdf"?t("第 "+part.page+" 页 · ","p. "+part.page+" · "):"")+
   t("行 ","L")+part.from+(part.to===part.from?"":"–"+part.to);
 }
 function snippet(side,key,k,num,wordsOnly,unique=[]){
  const section=node("div","","paraQuote");
  const text=side.texts[num],p=node("p","");let offset=0;
  for(const m of M.quantities(text)){
   if(!unique.includes(m.label))continue;
   p.append(text.slice(offset,m.start),node("mark",m.raw));offset=m.end
  }
  p.append(text.slice(offset));
  const spot=node("small",key+(num+1)+"　·　"+position(side,num));
  const nums=node("p",t("原文数字　","As written　")+(wordsOnly.join(" · ")||"—"),"caption");
  const nearby=node("details");
  nearby.append(node("summary",t("前后段落","Surrounding text")));
  for(const j of [num-1,num,num+1])if(j>=0&&j<side.texts.length){
   nearby.append(node("b",position(side,j)),node("p",side.texts[j],j===num?"paraCurrent":""))
  }
  section.append(spot,p,nums,nearby);
  const cut=active.model?.[k+"Truncated"]?.includes(num);
  if(cut)section.append(node("p",t("模型只读取了本段开头，显示文本仍为整段。","Only the start was embedded. The full segment is shown."),"paraWarning"));
  return section
 }
 function report(){
  const {left,right,pairs,model,generated,demo,lexical}=active;
  return {schema:"paragraph-review/1",demo,generated,relation:relation.value,summary:D.summarize(pairs),
   left:left.metadata,right:right.metadata,lexical:lexical.method,model,pairs}
 }
 function card(q){
  const el=node("article","","paraCard"),v=q.lexical;
  const caption=node("div","","paraBar");
  caption.append(node("b","A"+(q.a+1)+" ↔ B"+(q.b+1)));
  if(v)caption.append(node("span",t("线索分 ","Lexical ")+v.score.toFixed(3),"paraScore"));
  if(q.cosine!==null)caption.append(node("span",t("余弦 ","Cosine ")+q.cosine.toFixed(3),"paraScore"));
  el.append(caption);
  const columns=node("div","","paraColumns");
  columns.append(snippet(active.left,"A","left",q.a,q.rawNumbers[0],v?.onlyLeftNumbers),snippet(active.right,"B","right",q.b,q.rawNumbers[1],v?.onlyRightNumbers));
  el.append(columns);
  if(v){
   for(const [label,values] of [[t("共享术语","Concepts"),v.concepts],[t("同量值","Quantities"),v.numbers],
    [t("共有词","Terms"),v.terms],[t("标识符","Identifiers"),v.identifiers],
    [t("仅 A 有","Only A"),v.onlyLeftNumbers],[t("仅 B 有","Only B"),v.onlyRightNumbers]]){
    if(!values?.length)continue;
    const diff=values===v.onlyLeftNumbers||values===v.onlyRightNumbers;
    const line=node("div","",diff?"paraHits paraDelta":"paraHits");line.append(node("strong",label));
    for(const label of values)line.append(node("span",label));
    el.append(line)
   }
  }else el.append(node("p",t("仅语义近邻。请核对主语、否定、方向、单位与版本。","Model neighbour only. Check the subject, negation, direction, units and version."),"caption"));
  const state=node("select"),note=node("input");
  state.setAttribute("aria-label",t("人工复核","Review"));
  for(const [value,labels] of Object.entries(reviewStates))state.add(new Option(t(...labels),value));
  state.value=q.review.state;state.onchange=()=>{q.review.state=state.value};
  note.value=q.review.note;note.maxLength=700;note.placeholder=t("原文位置、共同出处或需要追问的差异","Source, attribution or a difference to check");
  note.setAttribute("aria-label",t("复核笔记","Review note"));note.oninput=()=>q.review.note=note.value;
  el.append(bar(state,note));return el
 }
 function render(){
  out.replaceChildren();if(!active)return;
  const {pairs,model,left,right}=active;
  const label=(letter,d)=>{
   let text=letter+" "+d.texts.length+t(" 段"," segments");
   if(d.metadata.excluded)text+=t(" · 文末略过"," · references excluded");
   if(d.metadata.truncated)text+=t(" · PDF 截断"," · PDF truncated");
   return text
  };
  out.append(node("h2",t("候选段落　","Candidate pairs　")+pairs.length+(active.demo?t(" · 虚构示例"," · Example"):"")),
   node("p",label("A",left)+"　/　"+label("B",right)));
  if(model){
   const counts=model.leftTruncated.length+model.rightTruncated.length;
   out.append(node("div",(model.provenance==="local"?t("本机推理","Local inference"):t("导入结果，仅核对绑定","Imported, segment binding checked only"))+
    " · "+model.model+" · "+t("截断段数 ","Truncated segments ")+counts,"caption"),
    node("p",t("每个 A 段最多展示三个 B 侧语义近邻，即使没有相关段落也会返回最近结果。两类分数独立，均不表示重复发表概率。",
     "Up to three semantic neighbours per A segment, even for unrelated texts. Scores use different scales and do not estimate duplicate publication."),"paraWarning"))
  }
  const rows=pairs.filter(q=>({all:true,both:q.lexical&&q.cosine!==null,lex:!!q.lexical,model:!q.lexical,
   notes:q.review.note||q.review.state!=="pending"})[filter.value]);
  const json=id(do46(t("全部 JSON","Export all JSON"),()=>download(active.demo?"paragraph-demo.json":"paragraph-review.json",report())),"JSON");
  const bag=bundleButton("中英对照",report,active.demo);if(en())bag.textContent="Add to bundle";
  out.append(bar(filter,json,bag),node("p",t("导出包含全部候选原文和笔记。修改材料或分段设置前，请先导出。",
   "Exports include all candidate excerpts and notes. Save before changing source text or segment settings."),"caption"));
  if(!rows.length){
   out.append(node("p",pairs.length?t("当前筛选没有记录。","No pairs in this view."):
    t("未找到足够的共同线索。可试试语义模型或调整分段。","No strong shared signals. Try semantic retrieval or revise the segments.")));return
  }
  const size=6,pages=Math.ceil(rows.length/size);index=Math.min(index,pages-1);
  function pager(){
   const prev=do46(t("上一页","Previous"),()=>{index--;render();out.scrollIntoView()});
   const next=do46(t("下一页","Next"),()=>{index++;render();out.scrollIntoView()});
   prev.disabled=index===0;next.disabled=index===pages-1;
   return bar(prev,node("span",(index+1)+" / "+pages+" · "+rows.length+t(" 对"," pairs")),next)
  }
  if(pages>1)out.append(pager());
  for(const q of rows.slice(index*size,index*size+size))out.append(card(q));
  if(pages>1)out.append(pager())
 }
 filter.setAttribute("aria-label","筛选 / Filter");filter.onchange=()=>{index=0;render()};
 document.addEventListener("guidechange",()=>{
  texts.forEach(fn=>fn());A.update();B.update();
  if(notice)say(...notice);render()
 })
})();
