"use strict";
(()=>{
 const toggle=$("language53"),soundBtn=$("soundToggle"),guide=$("languageGuide53");
 let audioCtx=null,noiseBuf=null,soundOn=false,lastTick=0;
 const reduceMotion=()=>Boolean(window.matchMedia?.("(prefers-reduced-motion: reduce)")?.matches);
 function ensureAudio(){
  if(audioCtx)return audioCtx;
  const Ctx=window.AudioContext||window.webkitAudioContext;
  if(!Ctx)return null;
  audioCtx=new Ctx();
  const len=Math.max(1,Math.floor(audioCtx.sampleRate*0.014));
  noiseBuf=audioCtx.createBuffer(1,len,audioCtx.sampleRate);
  const ch=noiseBuf.getChannelData(0);
  for(let i=0;i<len;i++)ch[i]=(Math.random()*2-1)*(1-i/len);
  return audioCtx
 }
 function playTone(kind){
  if(!soundOn||reduceMotion())return;
  const nowPerf=performance.now();
  if(kind==="tick"&&nowPerf-lastTick<60)return;
  lastTick=nowPerf;
  const ctx=ensureAudio();
  if(!ctx)return;
  if(ctx.state==="suspended")ctx.resume().catch(()=>{});
  const t=ctx.currentTime;
  const osc=ctx.createOscillator(),gain=ctx.createGain();
  osc.type="triangle";
  if(kind==="toggle"){
   osc.frequency.setValueAtTime(440,t);
   osc.frequency.setValueAtTime(587.33,t+0.026);
   gain.gain.setValueAtTime(0.001,t);
   gain.gain.exponentialRampToValueAtTime(0.16,t+0.006);
   gain.gain.exponentialRampToValueAtTime(0.001,t+0.062);
   osc.connect(gain);gain.connect(ctx.destination);
   osc.start(t);osc.stop(t+0.065);
   return
  }
  osc.frequency.setValueAtTime(680,t);
  osc.frequency.exponentialRampToValueAtTime(320,t+0.013);
  gain.gain.setValueAtTime(0.14,t);
  gain.gain.exponentialRampToValueAtTime(0.001,t+0.015);
  osc.connect(gain);gain.connect(ctx.destination);
  osc.start(t);osc.stop(t+0.016);
  if(noiseBuf){
   const src=ctx.createBufferSource(),flt=ctx.createBiquadFilter(),ng=ctx.createGain();
   src.buffer=noiseBuf;flt.type="bandpass";flt.frequency.value=1800;flt.Q.value=1.8;
   ng.gain.setValueAtTime(0.06,t);ng.gain.exponentialRampToValueAtTime(0.001,t+0.012);
   src.connect(flt);flt.connect(ng);ng.connect(ctx.destination);src.start(t)
  }
 }
 const navNames={
  people:"Authors",proof:"Byline evidence",paper:"Table check",versions:"Versions",
  batch:"Batch lookup",cv:"CV check",references:"References",artifact:"Repositories",
  figures:"Figures",metrics:"Metrics","cite-map":"Citation map",parallel:"Parallel text",bundle:"Bundle"
 };
 const pageCopy=[
  ["#authorIntro h1","作者与论文核查","Authors and publications"],
  ["#authorIntro p","检索学者公开书目、按作者序位筛选论文，或在下方直接读取本机 PDF 首页。","Search public bibliographies, filter papers by byline position, or inspect a local PDF first page below."],
  ["#search button.go","查找作者","Find author"],
  ["#demo","试用虚构示例","Try sample profile"],
  ["#paper > h1","论文表格复算","Table arithmetic check"],
  ["#paper > p:first-of-type","输入 DOI、arXiv 编号或打开本机 PDF，选取表内数字核对算术与舍入范围。","Open a paper by DOI/arXiv or select a local PDF to verify table calculations within rounding bounds."],
  ["#paperSearch","查找论文","Open paper"],
  ["#examplePDF","试算虚构论文","Try sample PDF"],
  ["#pickPDF","选择本机 PDF","Open local PDF"],
  ["#onlyPage","仅看 PDF 首页","First page only"],
  ["#clearPDF","关闭并清除","Close and clear"],
  ["#walkthrough54","下载离线自测包","Download self-test ZIP"],
  ["#walkGuide54","自测说明 ↗","Self-test guide ↗"],
  ["#versions > h1","投稿版本署名比对","Submission version comparison"],
  ["#versions > p","输入 arXiv 编号比较首版与目标版署名变化，选填出版 DOI 对照 Crossref 记录。","Compare arXiv first and target version bylines, with optional Crossref DOI check."],
  ["#versionsForm button.go","比对版本","Compare versions"],
  ["#batchPanel > h1","批量核对出版更新","Batch publication updates"],
  ["#batchPanel > p","按 DOI 或 DBLP 编号集中检查更正、撤稿、关注声明与恢复记录。","Check lists of DOIs or DBLP IDs for corrections, retractions and expressions of concern."],
  ["#cvPanel > h1","简历与书目对账","CV and catalog comparison"],
  ["#cvPanel > p","使用本机书目核对署名序位、会议类别和出版更新，简历仅在本机处理。","Compare a CV publication list against a local author catalog offline."],
  ["#cvDemo","试用虚构简历","Try sample CV"],
  ["#cvClear","清空本页","Clear"],
  ["#cvUse","读取当前档案","Use open profile"],
  ["#cvLoad","导入书目 JSON","Load catalog JSON"],
  ["#cvRun","开始本机对账","Compare locally"],
  ["#referencePanel > h1","参考文献字段核对","Reference field check"],
  ["#referencePanel > p","先在本机提取并校对条目，确认后再向 Crossref 查询（默认仅发送 DOI）。","Extract and review entries locally before querying Crossref (DOIs only by default)."],
  ["#refParse","提取条目","Extract entries"],
  ["#refAdd","手动添加","Add row"],
  ["#refDemo","查看离线示例","Try sample"],
  ["#refClear","清空","Clear"],
  ["#artifactPanel > h1","论文仓库元数据核查","Repository metadata check"],
  ["#artifactPanel > p:first-of-type","查询 GitHub 或 Hugging Face 仓库公开创建与最近更新时间，可与论文录用日期对照。","Inspect public GitHub or Hugging Face repository timestamps against an optional acceptance date."],
  ["#artifactQuery","查询公开记录","Check repository"],
  ["#artifactDemo","查看离线示例","Try sample"],
  ["#artifactClear","清空","Clear"],
  ["#figurePanel > h1","论文图像对照","Figure comparison"],
  ["#figurePanel > p:first-of-type","选择两侧 PNG、JPEG 或 PDF 页面，拖动框选子图，对比叠图与灰度绝对差值（PDF 可在浏览器内离线渲染）。","Select PNG, JPEG or PDF pages on each side, crop panels, and inspect overlay and grayscale differences offline."],
  ["#figureDemo","试用虚构图表","Try sample figures"],
  ["#figureClear","清空两侧","Clear both"],
  ["#figureRun","比对当前两图","Compare pair"],
  ["#metricPanel > h1","精确率、召回率与 F1 核对","Precision, recall and F1 check"],
  ["#metricPanel > p:first-of-type","粘贴同一实验的 P、R、F1（及可选 TP、FP、FN），在本机核对显示精度能否解释差异。","Paste P, R, F1 (and optional TP, FP, FN) to check consistency within rounding precision locally."],
  ["#metricRun","核对指标","Check metrics"],
  ["#metricDemo","试用虚构示例","Try sample"],
  ["#metricClear","清空","Clear"],
  ["#bundleHead > h1","证据包打包与校验","Evidence bundle"],
  ["#bundlePanel > p:first-of-type","汇总各页保存的核对快照或本机附件，导出带 SHA-256 清单的 ZIP（关闭或刷新标签页前请先导出）。","Collect snapshots and local files into a manifest-checked SHA-256 ZIP before refreshing."],
  ["#bagDemo","加入虚构示例","Add sample"],
  ["#bagClear","清空材料","Clear"],
  ["#bagExport","导出证据包 ZIP","Export bundle ZIP"]
 ];
 const placeholders=[
  ["#name","中文名、英文署名、DBLP 编号或 ORCID","Name, DBLP PID or ORCID"],
  ["#paperId","输入 DOI、arXiv 编号或对应链接","Enter DOI, arXiv ID or URL"],
  ["#arxiv","arXiv ID 或版本链接（如 2401.00001v2）","arXiv ID or version URL (e.g. 2401.00001v2)"],
  ["#finalDOI","选填正式出版 DOI","Optional published DOI"]
 ];
 const labels=views50.map(([,,b])=>$(b).textContent.split(" · ")[0]);
 function draw(){
  const en=document.documentElement.dataset.guide==="en";
  document.documentElement.lang=en?"en":"zh-CN";
  document.title=en?"BylineScope · Publication review":"BylineScope · 学者与论文核查";
  toggle.textContent=en?"中文":"English";toggle.setAttribute("aria-pressed",String(en));
  toggle.title=en?"切换回中文界面":"Switch interface to English";
  if(soundBtn){
   soundBtn.textContent=en?(soundOn?"Sound: On":"Sound: Off"):(soundOn?"音效: 开":"音效: 关");
   soundBtn.setAttribute("aria-pressed",String(soundOn));
   soundBtn.title=en?"Toggle procedural tactile UI audio (zero external assets)":"切换零素材程序化触感微声效"
  }
  document.querySelector("header b").textContent=en?"BylineScope · Publication review":"BylineScope · 学者与论文核查";
  const foot=document.querySelector("footer");
  foot.querySelector("a").textContent=en?"Review criteria":"核查标准";
  foot.querySelector("a:last-of-type").textContent=en?"User guide":"使用说明";
  if($("privacy")&&!live)$("privacy").textContent=en?"Offline mode: inspect local files directly, or run start.cmd / sh start.sh for live lookups.":"本地文件可直接核对。实时检索需启动 start.cmd 或 sh start.sh。";
  for(const [sel,zh,eng] of pageCopy){
   const el=document.querySelector(sel);if(el)el.textContent=en?eng:zh
  }
  for(const [sel,zh,eng] of placeholders){
   const el=document.querySelector(sel);if(el)el.placeholder=en?eng:zh
  }
  guide.hidden=true;guide.replaceChildren();
  for(const [i,[route,,id]] of views50.entries()){
   const button=$(id),label=navNames[route];
   const number=id==="bundleTab"?(button.textContent.match(/ · [0-9]+$/)?.[0]||""):"";
   button.textContent=(en?label:labels[i])+number;
   button.title=en?label:labels[i]
  }
 }
 toggle.onclick=()=>{
  document.documentElement.dataset.guide=document.documentElement.dataset.guide==="en"?"zh":"en";
  draw();playTone("toggle");document.dispatchEvent(new Event("guidechange"))
 };
 if(soundBtn){
  soundBtn.onclick=()=>{
   soundOn=!soundOn&&!reduceMotion();
   draw();if(soundOn)playTone("toggle")
  }
 }
 document.addEventListener("click",e=>{
  if(!soundOn)return;
  const hit=e.target?.closest?.("button,summary");
  if(hit&&hit!==soundBtn&&hit!==toggle&&!hit.disabled)playTone("tick")
 });
 guide.lang="en";window.addEventListener("hashchange",draw);
 window.addEventListener("DOMContentLoaded",()=>{draw();BylineCopy.install()},{once:true});draw()
})();
