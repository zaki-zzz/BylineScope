"use strict";
(()=>{
 const I=FigureInput,P=$("figurePanel");
 const work=node("div"),sides=node("div","","figSides"),result=node("div"),matrix=node("div");
 const status=node("p","","figNotice"),bar=node("div","","figBar"),more=node("div","","figBar");
 const stop=do46("取消处理",()=>controller?.abort()),clear=do46("清空两侧",clearBoth);
 const demo=do46("试用虚构图表",async()=>{
  if(left.items.length||right.items.length){
   if(!confirm("用示例替换两侧材料和框选范围？已加入证据包的快照会保留。"))return
  }
  await processTask(async signal=>{
   const [a,b]=await I.example();signal.throwIfAborted();left.load(a);right.load(b);
   await compare(true,signal)
  })
 },"go");
 const run=do46("比对当前两图",()=>processTask(s=>compare(false,s)),"go");
 const batch=do46("逐对比对",()=>processTask(s=>compare(true,s)));
 let controller=null;
 const set=(el,id)=>{el.id=id;return el};
 const say=t=>{status.textContent=t};
 const row=(...els)=>{const r=node("div","","figBar");r.append(...els);return r};
 const score=n=>Number.isFinite(n)?n.toFixed(3):"—";
 const entry=(item,k)=>item.page?"第 "+item.page+" 页":"图 "+(k+1);
 function invalidate(){
  result.replaceChildren();matrix.replaceChildren();say("");
  const n=left.items.length*right.items.length;
  run.disabled=!n;batch.disabled=n<2;
  batch.textContent=n>1?"逐对比对 · "+n+" 对":"逐对比对";
  clear.disabled=!left.items.length&&!right.items.length
 }
 async function processTask(fn){
  if(controller)return;
  controller=new AbortController();work.inert=true;stop.hidden=false;
  try{await fn(controller.signal)}
  catch(e){say(controller.signal.aborted?"已取消。":e.message||"未能完成，请重新载入。")}
  finally{work.inert=false;stop.hidden=true;controller=null}
 }
 function clearBoth(){
  left.load([]);right.load([]);say("已清空两组材料。要清除另外保存的快照，请前往证据包。")
 }
 function makeSide(letter){
  const part=node("div","","figSide"),name="fig"+letter;
  const range=set(node("input"),name+"Pages"),files=set(node("input"),name+"Files");
  const change=do46("选择图片或 PDF",()=>files.click()),drop=do46("清除",()=>load([]));
  const selected=set(node("select"),name+"List"),note=node("p","","caption");
  const view=node("div","","figView"),stage=set(node("canvas"),name+"Canvas");
  const locator=set(node("input"),name+"Locator"),fields=node("div","","figFields"),crop=node("details");
  const coords=["X","Y","宽","高"].map(s=>{
   const input=node("input");input.type="number";input.min=0;input.step=1;
   input.setAttribute("aria-label",letter+" "+s);
   fields.append(label46(s,input));return input
  });
  const chosen=()=>state.items[state.at];
  const reset=do46("整图",()=>{const it=chosen();it.crop=I.full(it.canvas);changed()});
  const apply=do46("应用范围",()=>{
   const [x,y,width,height]=coords.map(f=>f.valueAsNumber),c=chosen().canvas;
   if(![x,y,width,height].every(Number.isInteger)||x<0||y<0||width<24||height<24||x+width>c.width||y+height>c.height){
    say("请输入图内的整数范围，宽高至少 24 像素。");return
   }
   chosen().crop={x,y,width,height};changed()
  });
  let start=null;
  const state={items:[],at:0,load,choose,chosen};
  function draw(rect){
   const item=chosen(),c=item.canvas,g=stage.getContext("2d");
   g.drawImage(c,0,0);
   if(rect&&!(rect.width===c.width&&rect.height===c.height)){
    const {x,y,width,height}=rect;
    g.fillStyle="rgba(4,30,34,.48)";g.fillRect(0,0,c.width,c.height);
    g.drawImage(c,x,y,width,height,x,y,width,height);
    g.strokeStyle="#ee7b2d";g.lineWidth=Math.max(2,c.width/180);
    g.strokeRect(x,y,width,height)
   }
  }
  function changed(){invalidate();choose(state.at)}
  function choose(i){
   state.at=i;start=null;const it=chosen();
   drop.disabled=selected.hidden=view.hidden=crop.hidden=note.hidden=locator.hidden=!it;
   if(!it){stage.width=stage.height=1;locator.value="";note.textContent="";coords.forEach(f=>f.value="");return}
   selected.selectedIndex=i;locator.value=it.locator;
   const c=it.canvas,b=it.crop;
   stage.width=c.width;stage.height=c.height;draw(b);
   note.textContent=it.localName+"　·　"+c.width+" × "+c.height+"　·　选区 "+b.width+" × "+b.height+
    (it.engine?"　·　"+it.engine:"")+
    (it.demo?"　·　虚构示例":"");
   [b.x,b.y,b.width,b.height].forEach((v,k)=>coords[k].value=v)
  }
  function load(items){
   state.items=items;selected.replaceChildren();crop.open=false;
   items.forEach((it,k)=>selected.add(new Option(letter+(k+1)+"　"+entry(it,k)+" · "+it.localName,k)));
   change.textContent=items.length?"替换本组":"选择图片或 PDF";if(!items.length)range.value="1";changedIndex(0)
  }
  function changedIndex(i){choose(i);invalidate()}
  function point(e){
   const r=stage.getBoundingClientRect();
   return {x:(e.clientX-r.left)*stage.width/r.width,y:(e.clientY-r.top)*stage.height/r.height}
  }
  stage.onpointerdown=e=>{
   if(e.button!==0||!e.isPrimary||controller)return;
   stage.setPointerCapture(e.pointerId);start=point(e)
  };
  stage.onpointermove=e=>{if(start&&e.isPrimary)draw(I.region(start,point(e),stage)||chosen().crop)};
  stage.onpointercancel=()=>{start=null;draw(chosen().crop)};
  stage.onpointerup=e=>{
   if(!start||!e.isPrimary)return;
   const box=I.region(start,point(e),stage);start=null;
   if(!box){draw(chosen().crop);say("选区太小，原范围未改变。请拖动框选至少 24 × 24 像素。");return}
   chosen().crop=box;changed()
  };
  files.type="file";files.hidden=true;files.multiple=true;files.accept=".png,.jpg,.jpeg,.pdf";
  files.onchange=()=>{
   const input=Array.from(files.files);files.value="";
   if(input.length)processTask(async signal=>{
    invalidate();
    let items;
    try{items=await I.read(input,range.value,signal,say)}
    catch(e){throw Error(e.message+(state.items.length?" 本组仍显示原来的材料。":""))}
    signal.throwIfAborted();load(items);say(letter+" 组已载入 "+items.length+" 项。可拖动框选图表。")
   })
  };
  selected.onchange=()=>changedIndex(selected.selectedIndex);
  selected.setAttribute("aria-label",letter+" 组当前材料");
  locator.type="text";locator.placeholder="来源、版本或图号（选填）";locator.maxLength=240;
  locator.setAttribute("aria-label",letter+" 组来源");locator.oninput=()=>{chosen().locator=locator.value;invalidate()};
  range.value="1";range.maxLength=50;range.placeholder="2,4-6";range.autocomplete="off";
  range.oninput=()=>{if(state.items.length)say("页码只用于下一次选择 PDF。当前材料和比对结果没有更换。")};
  stage.setAttribute("aria-label",letter+" 组图像。可拖动框选，也可在下方输入范围。");
  crop.append(node("summary","按像素输入框选范围"),fields,apply,reset);
  view.append(stage);part.append(row(node("h2","材料 "+letter),drop),row(label46("PDF 页码",range),change,files),selected,view,note,crop,locator);
  sides.append(part);return state
 }
 const names={candidate:"外观相似，需看原图",different:"未达到相似阈值",insufficient:"细节不足"};
 const reasons={similar:"请核对图注、原始数据、引用、版本及复用说明。",mismatch:"仍可能存在局部相似，可分别框选同一部分。",aspect:"选区比例差异较大，请核对框选范围。",sparse:"有效细节较少，请尝试更清晰或更完整的选区。",small:"有效区域过小。",low_contrast:"对比度太低，无法可靠比较。"};
 function pose(m){
  return (m.mirror?"左右翻转":"")+(m.rotation?(m.mirror?"后":"")+"顺时针旋转 "+m.rotation+"°":"")||"原方向"
 }
 const later=()=>new Promise(r=>setTimeout(r,0));
 async function compare(all,signal,old=null){
  invalidate();
  const targets=side=>all?side.items.map((_,i)=>i):[side.at];
  const a=targets(left),b=targets(right),pairs=[],generated=new Date().toISOString();
  const A=new Map(),B=new Map();
  async function sample(side,k,cache){
   if(!cache.has(k)){
    const img=I.measure(side.items[k]);
    img.sha256=await BylineBag.hash(img.pixels.data);cache.set(k,img)
   }
   return cache.get(k)
  }
  for(const i of a)for(const j of b){
   say("正在本机比较 "+(pairs.length+1)+" / "+(a.length*b.length)+" …");
   await later();signal.throwIfAborted();
   const l=left.items[i],r=right.items[j],x=await sample(left,i,A),y=await sample(right,j,B);
   signal.throwIfAborted();
   const match=FigureMatch.compare(x.pixels,y.pixels),pair="A"+(i+1)+" × B"+(j+1);
   const orientation=match.status==="insufficient"?"":"材料 B 采用"+pose(match)+"。";
   const observation=names[match.status]+"。"+orientation+reasons[match.reason];
   const data={schema:"figure-pair/1",demo:!!(l.demo||r.demo),generated,pair,i,j,
    left:I.describe(l,x.c),right:I.describe(r,y.c),match,observation,thresholds:FigureMatch.limits};
   data.left.sample.sha256=x.sha256;data.right.sample.sha256=y.sha256;
   if(old)data.replay=I.compareRecord(data,old);
   pairs.push(data)
  }
  const rank={candidate:0,different:1,insufficient:2};
  pairs.sort((x,y)=>rank[x.match.status]-rank[y.match.status]||(y.match.score||0)-(x.match.score||0));
  const batchReport={schema:"figure-batch/1",demo:pairs.some(x=>x.demo),generated,pairs};
  function view(q){
   left.choose(q.i);right.choose(q.j);
   for(const btn of matrix.querySelectorAll("[data-pair]"))btn.setAttribute("aria-pressed",String(btn.dataset.pair===q.pair));
   showPair(q,A.get(q.i).c,B.get(q.j).c)
  }
  if(pairs.length>1){
   const tools=row(node("h2","逐对结果"),do46("全部 JSON",()=>save(batchReport)),
    bundleButton("图像批次",()=>batchReport,batchReport.demo));
   const buttons=node("div","","figGrid");
   for(const p of pairs){
    const btn=do46(p.pair+" · "+score(p.match.score)+"　"+names[p.match.status],()=>view(p));
    btn.dataset.pair=p.pair;buttons.append(btn)
   }
   matrix.append(tools,buttons)
  }
  view(pairs[0]);
  say("已比较 "+pairs.length+" 对，外观相似 "+pairs.filter(p=>p.match.status==="candidate").length+" 对，细节不足 "+
   pairs.filter(p=>p.match.status==="insufficient").length+" 对。"+(batchReport.demo?"含虚构示例。":""))
 }
 function save(doc){
  save46((doc.demo?"example-":"")+"figures-"+(doc.pairs?"batch":"pair")+".json",JSON.stringify(doc,null,2),"application/json")
 }
 function showPair(q,c1,c2){
  result.replaceChildren();const m=q.match;
  result.append(row(node("h2",q.pair+"　·　"+names[m.status]),do46("本对 JSON",()=>save(q)),
   bundleButton("图像对照",()=>q,q.demo)));
  if(q.replay){
   const messages={same:"已复现。输入摘要、分析像素、方向与匹配结果一致。",pixels:"原件相符，但分析像素不同。请核对渲染工具与浏览器版本。",result:"分析像素相符，但比对结果不同。请核对算法版本与记录。"};
   result.append(set(node("p",messages[q.replay],"figCaution"),"figReplayStatus"))
  }
  const same=q.left.sha256===q.right.sha256&&q.left.kind===q.right.kind;
  if(same)result.append(node("p",q.left.kind==="synthetic"?"来自同一幅示例。":"两个输入的文件 SHA-256 相同。请检查是否选到了同一份材料。","figCaution"));
  result.append(node("p",reasons[m.reason]));
  if(m.status==="insufficient")return;
  const metrics=node("dl","","figNumbers");
  for(const [name,n] of [["综合相似度",m.score],["结构相似度",m.structure],["前景重合",m.overlap],["长宽比偏差",m.aspectDelta]]){
   const x=node("div");x.append(node("dt",name),node("dd",score(n)));metrics.append(x)
  }
  const a=I.section(c1,m.a,480),b=I.rotate(I.section(c2,m.b,480),m.mirror,m.rotation);
  const combined=I.canvas(a.width,a.height),g=I.context(combined);
  const ctl=set(node("input"),"figMix");ctl.type="range";ctl.min=0;ctl.max=100;ctl.value=50;
  const detail=node("div","","figLayers"),info=node("div"),mode=do46("看绝对差值",()=>{diff=!diff;paint()});
  const message=node("p","","caption"),gain=set(node("select"),"figGain");let diff=false;
  for(const n of [1,4,16])gain.add(new Option(n+" ×",n));
  gain.value="4";
  const intensity=label46("仅放大显示差异",gain),legend=node("div","","figLegend");
  legend.append(node("span","相同"),node("i"),node("span","高差异"));
  function paint(){
   g.globalAlpha=1;g.globalCompositeOperation="source-over";g.drawImage(a,0,0);
   if(diff)g.globalCompositeOperation="difference";
   else g.globalAlpha=Number(ctl.value)/100;
   g.drawImage(b,0,0,a.width,a.height);
   intensity.hidden=legend.hidden=!diff;
   if(diff){
    const pixels=g.getImageData(0,0,a.width,a.height);
    I.difference(pixels.data,Number(gain.value));g.putImageData(pixels,0,0)
   }
   ctl.disabled=diff;mode.textContent=diff?"返回叠图":"看绝对差值";
   mode.setAttribute("aria-pressed",String(diff));
   message.textContent=diff?"取 RGB 三通道的最大绝对差。相同为黑色，差值达到 "+Math.ceil(255/Number(gain.value))+" 即显示白色。缩放或压缩也会产生亮边。":"叠图　A "+(100-ctl.value)+"%　·　B "+ctl.value+"%"
  }
  ctl.oninput=gain.onchange=paint;paint();
  const png=do46("保存当前视图 PNG",()=>{
   const file=diff?"maxRGB-x"+gain.value:"mix-"+ctl.value;
   combined.toBlob(blob=>{if(blob)save46("figure-"+(q.i+1)+"-"+(q.j+1)+"-"+file+".png",blob)},"image/png")
  });
  info.append(node("small","对齐视图　／　B "+pose(m)),message,label46("从 A 滑到 B",ctl),intensity,legend,row(mode,png),
   node("p","已自动裁去部分边缘并将 B 缩放至 A 的尺寸。分数用于排序，不能推断数据来源、许可或作者意图。","caption"));
  combined.setAttribute("aria-label","A 与变换后的 B 的对齐视图");detail.append(combined,info);
  result.append(metrics,detail);
  if(m.exact)result.append(node("p","两份缩放后的分析样本像素一致。原文件、分辨率或元数据仍可能不同。","caption"))
 }
 const left=makeSide("A"),right=makeSide("B");
 set(demo,"figureDemo");set(run,"figureRun");set(batch,"figureBatch");set(clear,"figureClear");
 set(matrix,"figurePairs");set(result,"figureResult");set(status,"figStatus");status.setAttribute("role","status");
 stop.hidden=true;const help=node("a","操作与限制 ↗");help.href="FIGURES.md";help.target="_blank";help.rel="noreferrer";
 const replay=set(node("input"),"figureReplay");replay.type="file";replay.hidden=true;replay.accept=".json";
 replay.onchange=()=>{
  const file=replay.files[0];replay.value="";
  if(file)processTask(async signal=>{
   invalidate();
   if(!file.size||file.size>256*1024)throw Error("请选择单对 JSON，大小须在 256 KiB 以内。");
   let old;
   try{old=JSON.parse(await file.text())}catch{throw Error("无法解析记录。请用「本对 JSON」导出的文件。")}
   if(old?.schema!=="figure-pair/1")throw Error("请选择「本对 JSON」导出的记录。");
   const a=I.restore(left.items,old.left),b=I.restore(right.items,old.right);
   signal.throwIfAborted();
   left.items[a.index].crop=a.box;right.items[b.index].crop=b.box;
   left.choose(a.index);right.choose(b.index);await compare(false,signal,old)
  })
 };
 bar.append(demo,clear,help);more.append(run,batch,do46("从本对 JSON 复现",()=>replay.click()),replay,node("span","每侧最多 8 项，逐对比较最多 64 对。","caption"));
 work.append(bar,sides,more,matrix,result);
 P.append(node("small","08　／　FIGURE COMPARISON"),node("h1","把两篇论文里的图放在一起看。"),
  node("p","每侧选 PNG、JPEG 或一份 PDF。先填页码再选 PDF，例如 2,4-6。拖动框选图表，或保留整幅图。文件名只在本页显示。"),
  node("p","PDF 可在浏览器内离线读取。复现时请使用原来的渲染引擎。 / Read PDF pages offline. Use the same renderer for replay.","caption"),
  row(status,stop),work);
 left.load([]);right.load([])
})();
