"use strict";
(() => {
  const panel = $("referencePanel");
  if (!panel) return;
  const MAX = 12;
  const labels = {doi:"DOI", title:"题名", author:"一位作者的姓或署名", year:"年份"};
  const limits = {doi:512, title:1000, author:240, year:4};
  const fields = Object.keys(labels);
  const compare = ["title","author","year"];
  const states = {
    matched:"所查字段相符", different:"有字段差异", partial:"部分可核对", not_indexed:"本次未收录",
    invalid:"格式待核", unavailable:"来源不可用", skipped:"未查询", candidate:"题名候选",
    ambiguous:"多个候选", no_candidate:"未找到候选"
  };
  const checks = {match:"相符",different:"有差异",unknown:"未查到",omitted:"未提供"};
  function pin(id,el){el.id=id;return el}
  function label(caption,el){const l=node("label",caption);l.append(el);return l}
  function bar(...children){const el=node("div","","refActions");el.append(...children);return el}
  const text=pin("refPaste",node("textarea")), file=pin("refFile",node("input"));
  const parse=pin("refParse",do46("提取条目",()=>ingest(text.value,false),"go"));
  const add=pin("refAdd",do46("手动添加",()=>addEntry()));
  const demo=pin("refDemo",do46("查看离线示例",()=>submit(true)));
  const clear=pin("refClear",do46("清空",()=>reset()));
  const rows=pin("refRows",node("div")), preview=pin("refPreview",node("div"));
  const status=pin("refStatus",node("p","","caption")), report=pin("refReport",node("div"));
  const opt=pin("refTitles",node("input")), run=pin("refRun",do46("核对本批文献",()=>submit(false),"go"));
  const next=do46("下一批",()=>move(1)), prev=do46("上一批",()=>move(-1)), count=node("b");
  const paging=bar(prev,count,next), notes=node("p","","caption"), workspace=node("div"), rules=node("article");
  let batches=[], at=0, ticket=0, working=false, original=null, reading=null;
  const current=()=>batches[at] || [];

  text.placeholder="每行一条，或粘贴含 [1]、[2] 等编号的参考文献。\n也支持四列，用制表符分隔 DOI、题名、作者、年份。";
  text.rows=4;
  text.spellcheck=false;
  text.autocomplete="off";
  file.type="file";
  file.accept=".txt,.tsv,.pdf,text/plain,text/tab-separated-values,application/pdf";
  opt.type="checkbox";
  opt.autocomplete="off";
  status.setAttribute("role","status");
  const box=node("article");
  box.append(label("粘贴参考文献",text),label("导入本机文件（PDF、TXT、TSV）",file),
    bar(parse,add,demo,clear),notes);
  const consent=label("",opt);
  consent.className="refConsent";
  consent.append("允许把缺少 DOI 的题名发到 Crossref 查候选");
  rules.append(consent,preview,run);
  workspace.append(paging,rows,rules);
  panel.append(node("h1","参考文献字段核对"),
    node("p","先在本机提取并校对条目，确认后再向 Crossref 查询（默认仅发送 DOI）。"),
    box,workspace,status,report);

  // Preserve explicit TSV fields. Free text is a draft, not a resolved citation.
  const marker=/^\s*(?:\[\s*\d{1,4}\s*\]|【\d{1,4}】|\(\d{1,3}\)|\d{1,3}[.、)](?=\s|\p{L}))\s*/u;
  const heading=/^\s*(?:\d{1,2}[.]?\s*)?(?:references(?:\s+cited)?|bibliography|参\s*考\s*文\s*[献獻])\s*[:：]?\s*$/i;
  const sectionEnd=/^\s*(?:appendix(?:\s+[A-Z])?|acknowledg(?:e)?ments?|附录[一二三四A-Z]?|致谢)\s*[:：]?\s*$/i;
  function entry(row,raw=""){
    return {data:{doi:"",title:"",author:"",year:"",...row},raw}
  }
  function draft(raw,positions){
    const unmarked=raw.replace(marker,"").trimStart(), clean=unmarked.trimEnd();
    const skipped=positions?raw.slice(0,raw.length-unmarked.length).split("\n").length-1:0;
    // A rejected token can look like a valid shorter DOI. Never promote
    // its printed value to a lookup key. Scan unrelated lines separately.
    const found=[], tails=[], places=[];
    const lines=clean.split("\n");
    for(let i=0;i<lines.length;i++){
      const start=i;
      while(i+1<lines.length&&CitationDoi.continues(lines[i].trimEnd(),lines[i+1].trim()))i++;
      const parsed=CitationDoi.scan(lines.slice(start,i+1).join("\n"));
      const gap=lines[i+1]===""&&CitationDoi.continues(lines[i].trimEnd(),lines[i+2]?.trim());
      for(const token of parsed.tokens){
        const doi=gap?"":token.doi;
        found.push(doi);
        if(!doi&&positions){
          const lines=positions.slice(start+skipped,i+skipped+(gap?3:1)).filter(Boolean);
          places[found.length-1]=lines
        }
      }
      // A standalone numeric continuation is not evidence of publication year.
      tails.push(parsed.tokens.some(t=>!t.doi)&&start<i?CitationDoi.scan(lines[start]).tail:parsed.tail);
      if(gap)i+=2
    }
    if(found.length>1)return found.map((doi,i)=>doi?entry({doi},raw):
      {...entry({},raw),review:true,places:places[i]});
    const tail=tails.join(" ").replace(/\s+/g," ").trim();
    const date=tail.match(/\b(?:18|19|20)\d{2}(?=[a-z]?[).,;:\s]|$)/i);
    const quoted=tail.match(/["“《]([^"”》]+)["”》]/);
    let title=quoted?.[1]||"";
    if(!title && date){
      const before=tail.slice(0,date.index).trim();
      const after=tail.slice(date.index+4).replace(/^[a-z]?[).:，,。;\s]+/i,"");
      if(after && /[.。(]$/.test(before))title=after.split(/[。]|[.]\s+|\s+In:\s+/)[0];
    }
    if(!title && !date && !found.length)title=tail;
    const result=entry({doi:found[0]||"",title:title.trim(),year:date?.[0]||""},raw);
    if(found[0]===""){result.review=true;result.places=places[0]}
    return [result]
  }
  function parseText(s,pdf,positions){
    const lines=s.replace(/^\uFEFF/,"").replace(/\u00ad/g,"").replace(/\f/g,"\n\n").split(/\r\n?|\n/);
    const start=lines.findIndex(l=>heading.test(l));
    const body=lines.slice(start+1);
    const end=start>=0?body.findIndex(l=>sectionEnd.test(l)):-1;
    const section=body.slice(0,end<0?body.length:end);
    const linesOnly=section.filter(l=>l.trim());
    if(!pdf && linesOnly.length && linesOnly.every(l=>l.split("\t").length===4)){
      if(/^doi\t(?:title|题名)\t/i.test(linesOnly[0]))linesOnly.shift();
      return {items:linesOnly.map(l=>{
        const [doi,title,author,year]=l.split("\t").map(v=>v.trim());
        return entry({doi,title,author,year},l)
      }),hint:"已按四列 TSV 读入。"}
    }
    const grouped=[], numbered=linesOnly.some(l=>marker.test(l));
    let gap=false;
    for(const [offset,line] of section.entries()){
      if(!line.trim()){gap=true;continue}
      const pos=positions?.[start+1+offset];
      const previous=grouped.at(-1);
      if(previous&&(numbered?!marker.test(line):CitationDoi.continues(previous.text.at(-1).trimEnd(),line.trim()))){
        if(gap){previous.text.push("");previous.positions?.push(null)}
        previous.text.push(line);
        previous.positions?.push(pos)
      }else if(!numbered||marker.test(line)||/10\.\d{4,9}(?:\/|%2f)/i.test(line)){
        grouped.push({text:[line],positions:positions?[pos]:null})
      }
      gap=false
    }
    let items=grouped.flatMap(g=>draft(g.text.join("\n"),g.positions));
    let hint=start>=0?"从参考文献标题后提取。":"未找到独立的参考文献标题。";
    if(pdf && !numbered){
      items=items.filter(x=>x.data.doi||x.review);
      hint+=" PDF 未识别到编号，暂取含 DOI 的行，请手动补充其他文献。"
    }else if(!pdf && !numbered)hint+=" 按非空行提取。";
    else hint+=" 按编号合并续行。";
    return {items,hint}
  }

  function payload(){
    return {search_titles:opt.checked,rows:current().map(({data,review})=>{
      // Retain the local metadata for a corrected DOI. Never switch a held
      // line to an inferred title search when another row opts in.
      if(review&&!data.doi.trim())return {doi:"",title:"",author:"",year:""};
      const item={};
      for(const k of fields)item[k]=data[k].trim().replace(/\s+/g," ");
      item.doi=CitationDoi.key(item.doi)||item.doi;
      return item
    })}
  }
  function refresh(){
    workspace.hidden=!current().length;
    prev.disabled=at===0; next.disabled=at+1>=batches.length;
    prev.hidden=next.hidden=batches.length<2;
    count.textContent="第 "+(at+1)+" / "+batches.length+" 批　·　本批 "+current().length+" / "+MAX+" 条";
    add.disabled=working||current().length>=MAX;
    parse.disabled=working||!text.value.trim();
    demo.disabled=working;
    file.disabled=working;
    text.disabled=working;
    workspace.inert=working;
    const lines=node("ol"), planned=payload();
    let valid=true, n=0;
    for(const [index,item] of planned.rows.entries()){
      const bad=fields.find(k=>Array.from(item[k]).length>limits[k]||/[\x00-\x1f\x7f]/.test(item[k]));
      let msg;
      if(bad){
        valid=false;msg=labels[bad]+"超长或含控制符，请编辑（最多 "+limits[bad]+" 字符）"
      }else if(item.year&&!/^[1-9]\d{3}$/.test(item.year)){
        msg="请检查四位年份";valid=false
      }else if(item.doi&&!CitationDoi.key(item.doi)){
        msg="DOI 格式待核，请修改或移除该编号";valid=false
      }else if(!item.doi&&!item.title&&current()[index].review){
        msg="不发送 · 请对照原文补全 DOI / Check the printed DOI before lookup."
      }else if(item.doi){
        msg="DOI　"+item.doi;n++
      }else if(item.title&&opt.checked&&(/[@＠]|https?:\/\//i.test(item.title)||!/[\p{L}\p{N}]/u.test(item.title))){
        msg="请填写不含邮箱和网址的纯题名。";valid=false
      }else if(item.title&&opt.checked){
        msg="题名　"+item.title;n++
      }else msg=item.title?"不发送 · 缺少 DOI":"不发送 · 请补充 DOI 或题名";
      lines.append(node("li",msg))
    }
    preview.replaceChildren(node("b","将向 Crossref 查询的字段"),lines);
    preview.append(node("p","重复查询可能合并。未提供的题名、作者或年份无法对照。","caption"));
    if(!live)preview.append(node("p","可离线提取和编辑条目；查询 Crossref 需启动本机服务。","caption"));
    run.disabled=working||!live||!valid||!n;
    run.textContent="核对本批文献（"+n+" 条可查询）"
  }
  function closeSource(){
    if(!reading)return;
    const {controller,sheet}=reading;
    reading=null;
    controller.abort();
    sheet.close();
    sheet.remove()
  }
  function linkEvidence(result,total){
    const item=node("div","","refTarget");
    if(result?.doi){
      item.dataset.covered=String(result.covered);
      const count=result.covered+"/"+total;
      item.append(node("b","PDF 链接目标 / PDF link target"),
        node("span","覆盖 "+count+" 行 / "+count+" lines"),
        node("code",result.doi),
        node("small","请对照原文，链接可能有误。 / Compare with the print. A link can be wrong."))
    }else{
      const hint={
        multiple:"标记行有多个 DOI 链接，请核对原页。 / Multiple DOI targets. Check the page.",
        absent:"标记行未找到可读的 DOI 链接。 / No readable DOI link on these lines."
      };
      item.append(node("span",hint[result?.state]||"无法读取链接。 / Links unavailable."))
    }
    return item
  }
  async function inspect(n,marks){
    closeSource();
    const source=original, controller=new AbortController();
    const sheet=pin("refSheet",node("dialog")), content=node("div");
    const title=node("b","原文第 "+n+" 页 / Page "+n);
    sheet.setAttribute("aria-label",title.textContent);
    const close=do46("关闭 / Close",closeSource);
    const actions=bar(title,close);
    const info=node("p","正在本机渲染… / Rendering locally…","caption");
    info.setAttribute("role","status");
    sheet.append(actions,info,content,node("p","SHA-256 "+source.sha256,"refDigest"));
    panel.append(sheet);
    reading={controller,sheet};
    sheet.addEventListener("close",()=>{if(reading?.sheet===sheet)closeSource()});
    sheet.showModal();
    try{
      const page=await BrowserPdf.raster(source.file,n,controller.signal,true,marks);
      if(controller.signal.aborted)return;
      if(page.sha256!==source.sha256||page.page!==n){
        info.textContent="文件或页码不一致，请重新导入。 / File or page changed. Import again.";
        return
      }
      const image=new Image();
      image.src=page.image;
      await image.decode();
      if(controller.signal.aborted)return;
      const boxes=marks.map(m=>page.lines[m.index]);
      const aligned=boxes.length>0&&boxes.every((box,i)=>box&&box.text===marks[i].text);
      const canvas=node("canvas");
      canvas.setAttribute("aria-label",title.textContent);
      content.className="refViewport";
      content.tabIndex=0;
      content.setAttribute("role","region");
      content.setAttribute("aria-label","原页图像 / Source image");
      const ctx=canvas.getContext("2d");
      let whole=!aligned, marked=aligned;
      function draw(){
        // Keep detail at its native raster size even on narrow screens.
        const left=whole?0:Math.max(0,Math.min(...boxes.map(b=>b.x))-18);
        const right=whole?page.width:Math.min(page.width,Math.max(...boxes.map(b=>b.x+b.w))+18);
        const top=whole?0:Math.max(0,Math.min(...boxes.map(b=>b.y))-36);
        const end=whole?page.height:Math.min(page.height,Math.max(...boxes.map(b=>b.y+b.h))+36);
        content.classList.toggle("refDetail",!whole);
        canvas.width=right-left;canvas.height=end-top;
        ctx.drawImage(image,-left,-top);
        if(marked)for(const b of boxes){
          ctx.strokeStyle="#155e4b";ctx.lineWidth=3;
          ctx.strokeRect(b.x-left-2,b.y-top-2,b.w+4,b.h+4)
        }
      }
      if(aligned){
        const toggle=do46("整页 / Full page",()=>{
          whole=!whole;toggle.textContent=whole?"局部 / Detail":"整页 / Full page";draw()
        });
        const mark=do46("隐藏标框 / Hide marks",()=>{
          marked=!marked;mark.textContent=marked?"隐藏标框 / Hide marks":"显示标框 / Show marks";draw()
        });
        actions.append(toggle,mark);
        content.before(linkEvidence(page.destination,boxes.length));
        info.textContent="已定位 "+boxes.length+" 行，标框仅指示原行。 / "+boxes.length+(boxes.length===1?" line":" lines")+" marked for review."
      }else info.textContent="行位置未对齐，请核对整页。 / Lines differ. Check the full page.";
      draw();content.append(canvas)
    }catch{
      if(!controller.signal.aborted)info.textContent="无法显示此页，请核对原文件。 / Open the original file to check this page."
    }
  }
  function invalidate(){
    closeSource();
    ++ticket;working=false;
    status.textContent="";report.replaceChildren()
  }
  function redraw(){
    rows.replaceChildren();
    current().forEach(({data,raw,review,places},i)=>{
      const row=node("article"), grid=node("div","","refGrid");
      const remove=do46("移除",()=>{
        invalidate();opt.checked=false;
        current().splice(i,1);
        if(!current().length){batches.splice(at,1);at=Math.max(0,at-1)}
        redraw()
      });
      remove.setAttribute("aria-label","移除第 "+(i+1)+" 条");
      const buttons=bar(node("b","文献 "+(i+1)),remove);
      if(original&&places)for(const n of new Set(places.map(m=>m.page))){
          const marks=places.filter(m=>m.page===n);
          const button=do46("查看第 "+n+" 页 / Page "+n,()=>inspect(n,marks),"refOrigin");
          button.title=marks.map(m=>m.text).join("\n");
          buttons.append(button)
      }
      row.append(buttons);
      if(raw)row.append(node("p",raw,"refSource"));
      for(const k of fields){
        const field=node("input");
        field.name=k;field.spellcheck=false;field.autocomplete="off";
        field.value=data[k];
        field.placeholder=k==="doi"?"缺少 DOI":k==="year"?"四位年份":"未提取，可补充";
        if(k==="year")field.inputMode="numeric";
        field.oninput=()=>{
          data[k]=field.value;
          if(k==="title")current()[i].review=false;
          if(k==="title"||k==="doi")opt.checked=false;
          invalidate();refresh()
        };
        grid.append(label(k==="doi"&&review?"DOI · 核对原文 / Review source":labels[k],field))
      }
      row.append(grid);rows.append(row)
    });
    refresh()
  }

  function move(by){
    if(working||!batches[at+by])return;
    invalidate();at+=by;opt.checked=false;redraw()
  }
  function addEntry(){
    if(working||current().length>=MAX)return;
    invalidate();opt.checked=false;
    if(!batches.length)batches.push([]);
    current().push(entry({}));redraw();
    rows.lastChild.querySelector("input").focus()
  }
  function reset(keepText=false){
    invalidate();batches=[];at=0;opt.checked=false;original=null;
    if(!keepText)text.value="";
    file.value="";
    notes.textContent="每批至多 12 条，带文字层的 PDF 可离线读取。切换批次或编辑条目前请先保存已有报告。 Open a searchable PDF offline. Review up to 12 entries per batch.";
    redraw()
  }
  function ingest(source,pdf,truncated=false,partial=false,doc=null){
    reset(true);
    if(source.length>4400000){notes.textContent="内容过长。请仅粘贴文末参考文献。";return}
    // Keep a parallel map through the two newlines at each page boundary.
    // Do not locate references by searching for their text after grouping.
    let positions=null;
    if(doc&&/^[a-f0-9]{64}$/.test(doc.sha256)&&doc.pages.every(p=>!p.includes("\f")&&!p.endsWith("\r"))){
      original={file:doc.file,sha256:doc.sha256};
      positions=[];
      doc.pages.forEach((page,i)=>{
        if(i)positions.push(null);
        page.split(/\r\n?|\n/).forEach((text,index)=>positions.push({page:i+1,index,text}))
      })
    }
    const {items,hint}=parseText(source,pdf,positions);
    for(let i=0;i<items.length;i+=MAX)batches.push(items.slice(i,i+MAX));
    notes.textContent=hint+" 共提取 "+items.length+" 条。"+
      (truncated?"PDF 提取达到页数上限，文末可能缺失。":"")+(partial?"文字框不完整，请检查原件。 Check original layout. ":"")+
      (items.length>MAX?"已分为 "+batches.length+" 批，每批至多 12 条。切换前请先导出报告。":"")+
      (items.length?"请逐行校对，尤其是分栏、断行、数字和作者。":"请粘贴参考文献或手动添加。");
    redraw()
  }
  opt.onchange=()=>{invalidate();refresh()};
  text.oninput=()=>reset(true);
  file.onchange=async()=>{
    const f=file.files[0];
    if(!f||working)return;
    reset();
    const code=ticket;
    working=true;refresh();
    const pdf=f.type==="application/pdf"||/\.pdf$/i.test(f.name);
    try{
      if(!f.size||f.size>(pdf?24:1)*1024*1024){notes.textContent="文件为空或过大。 Empty file or over the limit (PDF 24 MiB, TXT/TSV 1 MiB).";return}
      notes.textContent="正在本机提取… / Extracting locally…";
      if(pdf){
        const result=await window.extractText50(f);
        if(code===ticket)ingest(result.pages.join("\f"),true,result.truncated,result.layoutPartial,
          {file:f,pages:result.pages,sha256:result.sha256})
      }else{
        const source=await f.text();
        if(code===ticket){text.value=source;ingest(source,false)}
      }
    }catch(e){
      if(code===ticket)notes.textContent=(pdf&&e.message?e.message+" ":"")+"请检查 PDF 文字层或文本编码，也可粘贴。 Check the text layer or encoding, or paste the references."
    }finally{if(code===ticket){working=false;refresh()}}
  };

  function csv(data){
    const records=[["demo","checked_at","line",...fields,"state","reason","source","candidate","indexed_doi",
      "indexed_title","indexed_authors","indexed_years","url","title_check","author_check","year_check","year_sources"]];
    for(const row of data.rows){
      (row.candidates.length?row.candidates:[null]).forEach((c,i)=>{
        records.push([data.demo,data.checked_at,row.line,...fields.map(k=>row.input[k]),row.state,row.reason,row.source,
          c?i+1:"",c?.doi,c?.title,c?.authors.join(" | "),c?.years.join(" | "),c?.url,
          ...compare.map(k=>(c?.checks||row.checks)[k]),c?.dates?JSON.stringify(c.dates):""])
      })
    }
    return "\uFEFF"+records.map(r=>r.map(clean46).join(",")).join("\r\n")
  }
  function render(data){
    const prefix=data.demo?"references-demo":"references-batch-"+(at+1);
    const json=pin("refJSON",do46("导出 JSON",()=>save46(prefix+".json",JSON.stringify(data,null,2),"application/json")));
    const table=pin("refCSV",do46("导出 CSV",()=>save46(prefix+".csv",csv(data),"text/csv;charset=utf-8")));
    const title=data.demo?"虚构示例 · 未访问外部服务":"第 "+(at+1)+" 批核对结果";
    status.textContent=title+"　·　"+data.summary.total+" 条记录，"+data.summary.requests+" 次外部请求。";
    report.append(bar(node("h2","逐条对照"),json,table,bundleButton("参考文献",()=>data,data.demo)),
      node("p","查无记录时请另查注册机构、论文版本和出版页。题名候选需核实 DOI。每个候选在 CSV 中占一行。","caption"));
    for(const row of data.rows){
      const card=node("article");
      const h=bar(node("b","文献 "+row.line),node("b",states[row.state]||row.state,"refBadge"));
      if(!data.demo&&row.source.startsWith("https://api.crossref.org/works"))h.append(link(row.source,"Crossref 记录 ↗"));
      card.append(h,node("p",row.reason));
      const source=fields.map(k=>row.input[k]).filter(Boolean).join(" · ");
      card.append(node("p","填写内容　"+source,"refSource"));
      for(const [i,c] of row.candidates.entries()){
        const r=node("div","","refResult");
        const caption=row.input.doi?"DOI 记录":"题名候选 "+(i+1);
        r.append(node("b",caption+"　"),!data.demo&&c.url.startsWith("https://doi.org/")?link(c.url,c.doi+" ↗"):node("span",c.doi));
        const dateTypes={"published-print":"印刷版","published-online":"网络版","published":"发表","issued":"发行"};
        const dates=Object.entries(c.dates||{}).map(([key,year])=>(dateTypes[key]||key)+" "+year);
        const values={title:c.title,author:c.authors.join(" · "),year:(dates.length?dates:c.years).join("、")};
        for(const k of compare){
          const detail=node("div","","refDetails");
          const state=(row.input.doi?row.checks:c.checks)[k];
          detail.append(node("b",k==="author"?"作者":labels[k]),
            node("span",checks[state]||"未提供",state==="different"?"refDiff":"caption"),
            node("span","填写　"+(row.input[k]||"未提供")+"　·　来源　"+(values[k]||"未列出")));
          r.append(detail)
        }
        if(c.authors_incomplete||c.title_truncated)r.append(node("p","来源字段不全或被截取，请查看原始记录。","caption"));
        card.append(r)
      }
      report.append(card)
    }
    status.scrollIntoView({block:"nearest"})
  }
  function staticDemo(){
    const input={doi:"10.0000/fold",title:"Folding a calendar",author:"Fixture",year:"2015"};
    const checks={title:"different",author:"different",year:"different"};
    const candidate={doi:input.doi,title:"Folding a clock",authors:["A. Example"],years:["2020","2021"],url:"",checks};
    const row={line:1,input,state:"different",reason:"题名、作者和年份存在差异。请对照出版页面。",source:"",checks,candidates:[candidate]};
    return {schema:"references/1",demo:true,search_titles:false,checked_at:"",rows:[row],summary:{total:1,requests:0,counts:{different:1}}}
  }
  async function submit(example){
    if(working||(!example&&run.disabled))return;
    invalidate();working=true;
    const seq=ticket;
    if(example)opt.checked=false;
    refresh();
    status.textContent=example?"正在读取虚构示例…":"正在核对本批文献…";
    try{
      const data=example&&!live?staticDemo():await request47("references",example?{demo:true}:payload());
      if(ticket===seq)render(data)
    }catch(e){
      if(ticket!==seq)return;
      report.replaceChildren();
      status.textContent=e.message==="busy"?"本机服务繁忙，请稍后重试。":"未取得核对结果。请检查本机服务、字段格式和网络。"
    }finally{if(ticket===seq){working=false;refresh()}}
  }
  reset()
})();
