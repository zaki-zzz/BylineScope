"use strict";
// Only compare a value declared to be a direct quotation. Never infer a
// protocol match from the score, the method name, or a similar paper title.
const BaselineCheck=(M=>{
 const fields={method:"方法与配置",dataset:"数据集",version:"数据版本",split:"评测划分",metric:"指标及口径",protocol:"实验条件"};
 const relations={unknown:"未确认取值来源",quoted:"明确直接转引原表",rerun:"引用论文自行重跑",adapted:"改动、换算或二手转引"};
 const states={exact:"归一化显示值相同",compatible:"舍入区间重叠",boundary:"仅端点接触",outside:"范围不相交",
  skipped:"未作数值对照",invalid:"数值需修正"};
 const scores={ratio:"小数 0–1",percent:"百分数 0–100"};
 const descriptions={
  exact:"两份报告中的数值换算到相同单位后相等。",
  compatible:"区间有重叠，显示精度可能解释差异。",
  boundary:"仅在端点接触，请核对未舍入值和进位规则。",
  outside:"在所填条件和就近舍入假设下，两个区间没有重叠。请回看原表、脚注、版本与引文。"
 };
 const common={method:"Glider Base · 12 层",dataset:"Paper Wind",version:"v2",split:"test A",
  metric:"Macro F1",protocol:"固定阈值 0.5，单次，官方评测器 v2"};
 function sample(){
  return {relation:"quoted",
   original:{...common,source:"虚构研究甲 · 修订版",location:"第 4 页 · 表 1 · Glider",value:"80.1%",scale:"percent"},
   citing:{...common,source:"虚构研究乙 · 终版",location:"第 8 页 · 表 3 · Glider",value:"0.810",scale:"ratio"}}
 }
 const clean=s=>s.trim().replace(/\s+/gu," ");
 function unknown(s){
  return !s||/^(?:[-.。?？~—–/…]+|n[./ ]?a\.?|n[./ ]?r\.?|none|tbd|null|default|same|as above|not reported|not given|not specified|unspecified|unknown|无|默认|原文|同上|相同|一致|不详|不明|不清楚|不知道|不适用|未知|未注明|未说明|未填写|未报告|未提供|未找到|未查到|未确认|待确认)$/iu.test(s)
 }
 // Keep the original text in the report. Normalization only affects comparisons.
 function record(input){
  const row={};
  for(const k of ["source","location",...Object.keys(fields),"value","scale"]){
   const v=input?.[k]??"";
   if(typeof v!=="string"||v.length>500)throw Error("每个字段请使用不超过 500 字符的文本。");
   row[k]=v
  }
  return row
 }
 function check(input,demo=false){
  const original=record(input?.original),citing=record(input?.citing);
  const relation=input?.relation??"unknown";
  if(!Object.hasOwn(relations,relation))throw Error("请确认引用论文中的数值来源。");
  const problems=[],criteria={},errors={},intervals={};
  if(relation==="rerun")problems.push("重跑得到的是另一项实验结果，不能按转引的原数值核对。");
  if(relation==="unknown")problems.push("请从正文、表注或来源标记确认基线的取值方式。");
  if(relation==="adapted")problems.push("请先追溯直接来源、转换规则与中间结果。");
  for(const [key,title,r] of [["original","原论文",original],["citing","引用论文",citing]]){
   if(unknown(clean(r.source))||unknown(clean(r.location)))problems.push(title+"的来源或表格定位不完整。");
   try{intervals[key]=M.scoreInterval(r.value,r.scale)}
   catch(e){errors[key]=title+"　"+e.message}
  }
  if(clean(original.source)&&clean(original.source)===clean(citing.source))
   problems.push("两侧来源相同。请填写能区分两篇论文和所用版本的标识。");
  for(const [key,name] of Object.entries(fields)){
   const a=clean(original[key]),b=clean(citing[key]);
   const v=unknown(a)||unknown(b)?"unknown":a===b?"equal":"different";
   criteria[key]=v;
   if(v==="unknown")problems.push(name+"待确认。");
   if(v==="different")problems.push(name+"的文字记录不同。")
  }
  const invalid=Object.keys(errors).length>0;
  const comparison=problems.length||invalid?null:M.compareScores(original,citing);
  const state=comparison?.state||(invalid?"invalid":"skipped");
  const reason=comparison?descriptions[state]:[...problems,...Object.values(errors)].join(" ");
  return {schema:"baseline-check/1",demo:!!demo||[original,citing].some(r=>r.source.includes("虚构研究")),
   generated:new Date().toISOString(),state,reason,relation,original,citing,criteria,intervals,problems,errors,comparison,
   locator:[original,citing].map(r=>[r.source,r.location].filter(Boolean).join(" · ")).join(" → "),
   assumptions:{unit:"normalized to [0,1]",rounding:"nearest, closed half-step at displayed precision, clipped to [0,1]",
    conditions:"text equality after whitespace normalization, supplied by the reader"}}
 }
 // Endpoints here are terminating decimals, including at nine displayed
 // decimal places in percent units. Do not round away very small gaps.
 function decimal(fraction){
  const [n,d=1n]=fraction.split("/").map(BigInt);
  let out=String(n/d),r=n%d;
  if(r)out+=".";
  for(let i=0;r&&i<12;i++){r*=10n;out+=r/d;r%=d}
  return r?fraction:out
 }
 return {sample,check,decimal,relations,fields,states,scores}
})(typeof module!=="undefined"?require("./metric.js"):MetricCheck);
if(typeof module!=="undefined")module.exports=BaselineCheck;
