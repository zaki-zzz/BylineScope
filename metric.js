"use strict";
// Exact arithmetic for the last-place rounding model. No dependence on a DOM.
const MetricCheck=(()=>{
 const averages={
  unknown:"口径待确认",binary:"同一正类、同一批样本",micro:"先合并计数的微平均",
  macro:"宏平均",weighted:"按类别加权平均",samples:"逐样本平均",runs:"多次运行、折或数据集的均值"
 };
 const states={
  exact:"显示值吻合",compatible:"舍入可解释",boundary:"仅端点相交",outside:"范围不相交",
  undefined:"需确认零分母规则",skipped:"口径不适用",invalid:"输入需修正"
 };
 const keys=["P","R","F1"],maxRows=120,maxChars=32768;
 const sample=[
  "模型 P R F1 TP FP FN",
  "Sail 0.80 0.80 0.80",
  "Pulse 80.0% 60.0% 68.6%",
  "Glider 0.80 0.60 0.75",
  "Dawn 0.80 0.80 0.81",
  "Mica 0.75 0.60 0.67 3 1 2",
  "Cloud 0.00 0.00 0.00 0 0 4"
 ].join("\n");
 function fraction(n,d){
  let a=n,b=d;
  while(b)[a,b]=[b,a%b];
  return {n:n/a,d:d/a}
 }
 const zero=fraction(0n,1n),one=fraction(1n,1n);
 const compare=(x,y)=>x.n*y.d-y.n*x.d;
 const min=(x,y)=>compare(x,y)<0n?x:y;
 const max=(x,y)=>compare(x,y)>0n?x:y;
 function format(x){
  return x.d===1n?String(x.n):x.n+"/"+x.d
 }
 function approx(value){
  const [n,d=1n]=value.split("/").map(BigInt);
  const unit=10n**9n,scaled=(2n*n*unit+d)/(2n*d);
  return String(scaled/unit)+"." + String(scaled%unit).padStart(9,"0").replace(/0{1,5}$/,"")
 }
 function measure(s,unit){
  const token=s.replace(/[%％]$/,"");
  if(!/^(?:\d{1,3}(?:\.\d{1,9})?|\.\d{1,9})$/.test(token))
   throw Error("请保留原表小数位，输入非负十进制数，最多 9 位小数。");
  const digits=(token.split(".")[1]||"").length;
  const n=BigInt(token.replace(".","")),d=10n**BigInt(digits)*(unit==="percent"?100n:1n);
  if(n>d)throw Error(unit==="percent"?"百分数应在 0 至 100 之间。":"小数应在 0 至 1 之间。百分制可整行带 % 或切换单位。");
  return {value:fraction(n,d),lo:n===0n?zero:fraction(2n*n-1n,2n*d),hi:n===d?one:fraction(2n*n+1n,2n*d)}
 }
 // H is monotone separately in P and R. The origin is only used as
 // a conservative lower bound. A 0/0 score convention is never assumed.
 function harmonic(p,r){
  const denom=p.n*r.d+r.n*p.d;
  return denom?fraction(2n*p.n*r.n,denom):zero
 }
 function interval(x){
  return {nominal:format(x.value),lower:format(x.lo),upper:format(x.hi)}
 }
 function assess(a,b){
  const lo=max(a.lo,b.lo),hi=min(a.hi,b.hi);
  if(compare(lo,hi)>0n)return "outside";
  if(compare(a.value,b.value)===0n)return "exact";
  // When a comes from integer counts it is a point, not a rounding cell.
  if(compare(a.hi,b.lo)===0n||compare(a.lo,b.hi)===0n)return "boundary";
  return "compatible"
 }
 function countCheck(counts,values){
  const [tp,fp,fn]=counts.map(BigInt);
  const scores=[[tp,tp+fp],[tp,tp+fn],[2n*tp,2n*tp+fp+fn]];
  const comparisons=scores.map(([n,d],i)=>{
   if(!d)return {metric:keys[i],value:null,state:"undefined"};
   const x=fraction(n,d);
   return {metric:keys[i],value:format(x),state:assess({value:x,lo:x,hi:x},values[i])}
  });
  const state=["outside","undefined","boundary","compatible","exact"].find(s=>comparisons.some(c=>c.state===s));
  const notes=comparisons.map(c=>c.metric+" "+states[c.state]).join("，");
  return {state,comparisons,reason:notes+"。仅对照所填计数。"}
 }
 function infer(values){
  const [p,r,f]=values;
  if(!p.value.n||!r.value.n)return {state:"undefined",reason:"P 或 R 显示为零。请补 TP、FP、FN，核对是否存在空分母或极小值被舍入为零。"};
  const calculated={value:harmonic(p.value,r.value),lo:harmonic(p.lo,r.lo),hi:harmonic(p.hi,r.hi)};
  const state=assess(calculated,f);
  const notes={
   exact:"显示的 P、R 代入公式，结果恰好等于报告的 F1。",
   compatible:"按显示精度放宽后，两段范围有重叠。仍需核准未舍入值。",
   boundary:"两段范围只在舍入边界接触，请核对原始数值和进位规则。",
   outside:"在当前口径和就近舍入假设下没有重叠。请复查取数、公式、平均方式和评测范围。"
  };
  return {state,calculated:interval(calculated),reason:notes[state]}
 }
 function fields(line){
  return /[,，;；]/.test(line)?line.split(/[,，;；]/).map(s=>s.trim()):line.split(/\s+/)
 }
 function header(parts){
  const [p,r,f,...counts]=parts.length===4||parts.length===7?parts.slice(1):parts;
  return /^(?:P|precision|精确率|查准率)$/i.test(p)&&/^(?:R|recall|召回率|查全率)$/i.test(r)&&/^F-?1$/i.test(f)
    &&(!counts.length||counts.join(" ").toUpperCase()==="TP FP FN")
 }
 function inspect(text,line,average,scale){
  const row={line,input:text,label:""};
  try{
   const tokens=fields(text);
   if(tokens.length===4||tokens.length===7){
    const label=tokens.shift();
    if(!label||label.length>100||/^[+\-.\d％%]+$/.test(label))throw Error("首列标签应包含文字，最多 100 字。请检查列数。");
    row.label=label
   }
   if(tokens.length!==3&&tokens.length!==6)throw Error("请按 P、R、F1 顺序输入。可选填一组完整的 TP、FP、FN。");
   const scores=tokens.slice(0,3),counts=tokens.slice(3);
   const percent=scores.filter(t=>/[%％]$/.test(t)).length;
   if(percent&&percent!==3)throw Error("同一行的三个指标请统一使用百分号，或统一省略。");
   row.scale=percent?"percent":scale;
   const values=scores.map(s=>measure(s,row.scale));
   row.reported=Object.fromEntries(values.map((v,i)=>[keys[i],{raw:scores[i],...interval(v)}]));
   if(counts.length){
    if(!counts.every(s=>/^\d{1,18}$/.test(s)))throw Error("TP、FP、FN 应为最多 18 位的非负整数。");
    row.counts={TP:counts[0],FP:counts[1],FN:counts[2]}
   }
   if(average==="unknown")return {...row,state:"skipped",reason:"尚未确认三个指标是否基于同一类别或同一组合并计数。"};
   if(!["binary","micro"].includes(average)||/(?:\b(?:macro|weighted|samples|folds|runs|average|mean)\b|宏平均|加权平均|跨折|多次均值)/i.test(row.label))
    return {...row,state:"skipped",reason:"逐项求 F1 再平均通常不能从平均的 P、R 直接还原。请改用同一类别、同一折或同一组合并计数。"};
   return {...row,...(counts.length?countCheck(counts,values):infer(values))}
  }catch(e){
   return {...row,state:"invalid",reason:e.message}
  }
 }
 function check(input,{average="unknown",scale="ratio",locator="",demo=false}={}){
  if(typeof input!=="string"||input.length>maxChars)throw Error("一次最多输入 32,768 个字符。");
  if(!Object.hasOwn(averages,average)||!["ratio","percent"].includes(scale))throw Error("请检查核对口径和单位。");
  const rows=[];
  let skippedHeader=false;
  for(const [i,raw] of input.split(/\r\n?|\n/).entries()){
   const line=raw.trim();
   if(!line)continue;
   if(!rows.length&&!skippedHeader&&header(fields(line))){skippedHeader=true;continue}
   if(rows.length>=maxRows)throw Error("一次最多核对 120 行，请分批输入。");
   rows.push(inspect(line,i+1,average,scale))
  }
  if(!rows.length)throw Error("请至少输入一行指标。");
  const summary={total:rows.length,...Object.fromEntries(Object.keys(states).map(k=>[k,0]))};
  for(const row of rows)summary[row.state]++;
  return {schema:"metric-check/1",demo:!!demo||input.trim()===sample,generated:new Date().toISOString(),
   average,scale,locator:String(locator).trim().slice(0,500),summary,rows,
   assumptions:{unit:"normalized to [0,1]",rounding:"nearest, closed half-step at displayed precision, clipped to [0,1]",
    formula:"F1 = 2PR/(P+R)",counts:"P = TP/(TP+FP), R = TP/(TP+FN), F1 = 2TP/(2TP+FP+FN)"}}
 }
 // Standalone scalar checks share the same unit and half-step model.
 function scalar(value,scale){
  if(typeof value!=="string"||!["ratio","percent"].includes(scale))throw Error("请指定单位。");
  const token=value.trim();
  if(scale==="ratio"&&/[%％]$/.test(token))throw Error("带百分号的值请选百分数。");
  return measure(token,scale)
 }
 const scoreInterval=(value,scale)=>interval(scalar(value,scale));
 function compareScores(a,b){
  const x=scalar(a.value,a.scale),y=scalar(b.value,b.scale);
  const lo=max(x.lo,y.lo),hi=min(x.hi,y.hi);
  const overlap=compare(lo,hi)<=0n;
  return {state:assess(x,y),intersection:overlap?{lower:format(lo),upper:format(hi)}:null,
   gap:overlap?"0":format(fraction(lo.n*hi.d-hi.n*lo.d,lo.d*hi.d))}
 }
 return {check,approx,averages,states,sample,maxRows,maxChars,scoreInterval,compareScores}
})();
if(typeof module!=="undefined")module.exports=MetricCheck;
