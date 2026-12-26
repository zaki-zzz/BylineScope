"use strict";
(()=>{
 const B=BaselineCheck,desk=node("details"),intro=node("p","核对原论文中的一项指标，查看另一篇论文如何引用这个数值。请从两张表分别填写，一次对照一组。");
 desk.id="baselineDesk";
 const controls=node("div","","baseActions"),relation=node("select"),grid=node("div","","basePair");
 const output=node("div"),msg=node("p","","caption"),fields={};
 let demoActive=false;
 const hints={source:"论文标题与版本、DOI 或其他标识",location:"页码、表号、行名与脚注",
  method:"模型规模、训练方式和配置",dataset:"数据集全名",version:"数据发布版本",
  split:"训练与评测划分，如 test A",metric:"例如 Macro F1 或 Top-1 Accuracy",
  protocol:"阈值、种子、平均方式、评测代码版本",value:"保留原表最后一位零"};
 function invalidate(){output.replaceChildren();msg.textContent=demoActive?"虚构示例已编辑，导出仍保留示例标记。请清空后开始自己的核对。":""}
 function options(el,values){
  for(const [key,title] of Object.entries(values))el.add(new Option(title,key))
 }
 function upper(key){return key[0].toUpperCase()+key.slice(1)}
 for(const [side,title] of [["original","原论文"],["citing","引用论文"]]){
  const group=node("fieldset");group.append(node("legend",title));fields[side]={};
  const scores=node("div","","baseScores");
  for(const [key,name] of Object.entries({source:"来源",location:"原表定位",...B.fields,value:"报告值",scale:"数值单位"})){
   const el=node(key==="scale"?"select":key==="protocol"?"textarea":"input");
   if(key==="scale")options(el,B.scores);
   else{el.maxLength=500;el.placeholder=hints[key]}
   el.id="baseline"+upper(side)+upper(key);el.setAttribute("aria-label",title+" · "+name);
   el.oninput=invalidate;fields[side][key]=el;
   const dest=key==="value"||key==="scale"?scores:group;
   dest.append(label46(name,el))
  }
  group.append(scores);grid.append(group)
 }
 relation.id="baselineRelation";options(relation,B.relations);relation.oninput=invalidate;
 output.id="baselineResult";msg.id="baselineStatus";msg.setAttribute("role","status");
 function set(input){
  relation.value=input?.relation||"unknown";
  for(const [side,controls] of Object.entries(fields)){
   for(const [key,el] of Object.entries(controls))el.value=input?.[side]?.[key]??(key==="scale"?"ratio":"")
  }
  invalidate()
 }
 const sample=do46("试用虚构对照",()=>{demoActive=true;set(B.sample());calculate()});
 sample.id="baselineDemo";
 const clear=do46("清空对照",()=>{demoActive=false;set(null);relation.focus()});
 clear.id="baselineClear";
 const run=do46("对照基线",calculate,"go");run.id="baselineRun";
 const guide=node("a","对照说明 ↗");guide.href="BASELINES.md";guide.target="_blank";guide.rel="noreferrer";
 controls.append(run,clear,guide);
 const head=node("div","","baseActions");head.append(sample);
 desk.append(node("summary","基线对照　·　核对两篇论文中的同一行"),intro,head,
   label46("引用论文如何取得该值？",relation),
   node("p","仅对照明确转引的 0 至 1 比例或百分数。逐项核准方法、数据与条件，未知处留空。各字段须文字一致，空白会合并。","caption"),
   grid,controls,msg,output);
 $("metricPanel").append(desk);
 function get(side){return Object.fromEntries(Object.entries(fields[side]).map(([key,el])=>[key,el.value]))}
 function range(i){return "["+B.decimal(i.lower)+", "+B.decimal(i.upper)+"]"}
 function calculate(){
  invalidate();
  let report;
  try{report=B.check({original:get("original"),citing:get("citing"),relation:relation.value},demoActive)}
  catch(e){msg.textContent=e.message;return}
  const box=node("article"),summary=node("div","","baseActions"),bar=node("div","","baseActions");
  box.dataset.state=report.state;
  const checks=Object.values(report.criteria).filter(k=>k==="equal").length;
  msg.textContent=(report.demo?"含虚构示例　·　":"")+B.relations[report.relation]+"　·　"+checks+" / "+Object.keys(B.fields).length+" 项文字相同";
  summary.append(node("h3",B.states[report.state]));
  box.append(summary,node("p",report.reason));
  if(report.comparison){
   const pair=node("div","","basePair");
   for(const [key,heading] of [["original","原表"],["citing","引用表"]]){
    const line=node("div"),v=report.intervals[key];
    line.append(node("span",heading+"　"+report[key].value+"　·　"+B.scores[report[key].scale],"caption"),
     node("strong",B.decimal(v.nominal)),node("span",range(v),"caption"));
    pair.append(line)
   }
   const c=report.comparison;
   box.append(pair,node("p",c.intersection?"交集　"+range(c.intersection):"两个区间的最小距离　"+B.decimal(c.gap)),
    node("p","换算为 0 至 1 的比例后，按就近舍入保留两侧半个末位单位。请核实原文的取值方式、表注和所有实验条件。","caption"))
  }
  const details=node("details");details.append(node("summary","逐项查看所填条件"));
  const labels={equal:"文字相同",different:"文字不同",unknown:"待确认"};
  for(const [key,title] of Object.entries(B.fields)){
   const line=node("p");line.append(node("b",title+" · "+labels[report.criteria[key]]+"　"),
    document.createTextNode((report.original[key]||"未填")+"　／　"+(report.citing[key]||"未填")));
   details.append(line)
  }
  const json=do46("导出对照 JSON",()=>save46(report.demo?"baseline-example.json":"baseline-check.json",JSON.stringify(report,null,2),"application/json"));
  json.id="baselineJSON";
  bar.append(json,bundleButton("基线对照",()=>report,report.demo));
  box.append(details,bar,node("p","结果只依据所填记录。导出包含两篇论文的全部输入，文件保存在本机。","caption"));
  output.append(box)
 }
})();
