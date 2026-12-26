"use strict";
(()=>{
 const M=MetricCheck,panel=$("metricPanel");
 const average=node("select"),unit=node("select"),where=node("input"),rows=node("textarea");
 const line=node("div","","metricActions"),setup=node("div","","metricPair");
 const status=node("p","","caption"),out=node("div");
 let sampleActive=false;
 function options(select,id,items){
  select.id=id;
  for(const [key,text] of Object.entries(items))select.add(new Option(text,key))
 }
 options(average,"metricAverage",M.averages);
 options(unit,"metricScale",{ratio:"小数（0 至 1）",percent:"百分数（0 至 100）"});
 where.id="metricLocator";where.maxLength=500;where.placeholder="论文标题、表 2、第 5 页或实验版本";
 rows.id="metricRows";rows.rows=6;rows.spellcheck=false;rows.wrap="soft";
 rows.placeholder="P R F1\n0.80 0.60 0.69\n模型甲 75% 60% 67% 3 1 2";
 status.setAttribute("role","status");status.id="metricStatus";out.id="metricResult";
 const guide=node("a","核对说明 ↗");guide.href="METRICS.md";guide.target="_blank";guide.rel="noreferrer";
 const run=do46("核对指标",calculate,"go"),demo=do46("试用虚构示例",()=>{
  sampleActive=true;average.value="binary";unit.value="ratio";where.value="虚构实验 · 表 2";
  rows.value=M.sample;calculate()
 });
 run.id="metricRun";demo.id="metricDemo";
 const clear=do46("清空",()=>{
  sampleActive=false;average.value="unknown";unit.value="ratio";where.value=rows.value="";
  invalidate();rows.focus()
 });
 clear.id="metricClear";
 function invalidate(){
  out.replaceChildren();
  status.textContent=sampleActive?"正在编辑虚构示例，导出会保留示例标记。开始新核对前请清空。":""
 }
 for(const field of [average,unit,rows,where])field.addEventListener("input",invalidate);
 line.append(run,demo,clear,guide);
 setup.append(label46("指标口径",average),label46("未写百分号的数值",unit));
 panel.append(node("small","P　／　R　／　F1　·　LOCAL"),
  node("h1","核对精确率、召回率与 F1。"),
  node("p","把同一实验的三列数值粘贴进来，核对显示精度能否解释差异。计算只在本页进行。"),
  setup,label46("来源或定位（可选）",where),
  label46("每行填写 P　R　F1，可在末尾补 TP　FP　FN",rows),
  node("p","可在首列加文字标签。用空格、制表符或逗号分列，保留原表末尾的零。三个指标都带 % 时按百分数读取。每批最多 120 行。","caption"),
  line,status,out);
 function interval(x){return "["+M.approx(x.lower)+", "+M.approx(x.upper)+"]"}
 function describe(box,r){
  const d=node("details");
  d.append(node("summary","查看输入、算式与精确区间"));
  d.append(node("p","原始行　"+r.input));
  if(r.reported){
   d.append(node("p","以下数值统一换算为 0 至 1 的比例。上下限包含半个末位单位，端点按 0 和 1 截取。","caption"));
   for(const [k,v] of Object.entries(r.reported)){
    d.append(node("p",k+"　"+v.nominal+"　∈　["+v.lower+", "+v.upper+"]"))
   }
  }
  if(r.calculated){
   const x=r.calculated;
   d.append(node("p","H(P,R) = 2PR / (P+R)　→　"+x.nominal),
    node("p","计算下限用 P、R 的下限，计算上限用 P、R 的上限。"),
    node("p","H 的范围　["+x.lower+", "+x.upper+"]"))
  }
  if(r.comparisons){
   d.append(node("p","TP = "+r.counts.TP+"　FP = "+r.counts.FP+"　FN = "+r.counts.FN));
   const formulas={P:"TP / (TP+FP)",R:"TP / (TP+FN)",F1:"2TP / (2TP+FP+FN)"};
   for(const c of r.comparisons)d.append(node("p",c.metric+" = "+formulas[c.metric]+"　→　"+(c.value??"分母为零")+"　·　"+M.states[c.state]))
  }
  box.append(d)
 }
 function card(r){
  const box=node("article"),top=node("div","","metricActions");
  box.dataset.state=r.state;
  top.append(node("h3","第 "+r.line+" 行"+(r.label?"　·　"+r.label:"")),
   node("strong",M.states[r.state],"metricState"));
  box.append(top);
  if(r.reported){
   const x=r.reported;
   box.append(node("p","P　"+x.P.raw+"　　 R　"+x.R.raw+"　　 F1　"+x.F1.raw+"　·　"+(r.scale==="percent"?"百分数":"小数")));
   if(r.calculated){
    const grid=node("div","","metricPair");
    for(const [caption,v] of [["由 P、R 算出的 F1",r.calculated],["原表 F1",x.F1]]){
     const col=node("div");
     col.append(node("span",caption,"caption"),node("b","≈ "+M.approx(v.nominal)),node("span","范围约 "+interval(v),"caption"));
     grid.append(col)
    }
    box.append(grid)
   }else if(r.comparisons){
    const s=r.comparisons.map(c=>c.metric+" "+(c.value===null?"分母为零":"≈ "+M.approx(c.value))).join("　·　");
    box.append(node("p","按计数复算　"+s))
   }
  }
  box.append(node("p",r.reason));describe(box,r);return box
 }
 function calculate(){
  invalidate();
  let report;
  try{
   report=M.check(rows.value,{average:average.value,scale:unit.value,locator:where.value,demo:sampleActive})
  }catch(e){status.textContent=e.message;return}
  const s=report.summary;
  status.textContent=(report.demo?"含虚构示例　·　":"")+M.averages[report.average]+"　·　"+s.total+" 行　·　"+s.outside+" 行范围不相交";
  const bar=node("div","","metricActions"),list=node("div");
  const pick=node("select");pick.id="metricFilter";pick.setAttribute("aria-label","按核对结果筛选");
  pick.add(new Option("全部 "+s.total+" 行",""));
  for(const [k,v] of Object.entries(M.states))if(s[k])pick.add(new Option(v+"　"+s[k],k));
  pick.onchange=()=>list.replaceChildren(...report.rows.filter(r=>!pick.value||r.state===pick.value).map(card));
  const json=do46("导出 JSON",()=>save46(report.demo?"metric-example.json":"metric-check.json",JSON.stringify(report,null,2),"application/json"));
  json.id="metricJSON";
  bar.append(pick,json,bundleButton("指标核对",()=>report,report.demo));
  out.append(bar,node("p","比较采用精确分数和就近舍入假设。卡片中的近似值保留至多 9 位小数。导出包含全部输入行和定位信息。","caption"),list);
  pick.onchange()
 }
})();
