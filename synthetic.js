"use strict";
// All records are invented. Do not resolve demo identifiers against live sources.
(()=>{
 const names=["示例甲","示例乙","示例丙","示例丁"],pid="demo/001";
 const rows=[
  ["分布式纸飞机调度的五种策略","Main Track", [0,1,2],["corresponding","",""]],
  ["可折叠图书馆的最短路径","SODA", [1,0,2,3],["cofirst","cofirst","","corresponding"]],
  ["用三枚纽扣测量并行度","Systems Workshop", [2,1,0],["equal","equal",""]],
  ["积木城市的离线地图","Demo", [1,2,3,0],["","","",""]],
  ["一张空白纸的压缩极限","Findings", [0],[""]]
 ];
 const items={},orders={};
 const works=rows.map(([title,venue,list,notes],i)=>{
  const position=list.indexOf(0)+1,count=list.length,key="demo/paper-"+(i+1);
  items[key]={position,count,name:names[0]};
  const authors=list.map((n,j)=>({pid:n===0?pid:"demo/"+(100+n),name:names[n],position:j+1}));
  const byline=authors.map((a,j)=>({...a,roles:notes[j]?[{kind:notes[j],basis:"演示脚注 "+(j+1)}]:[]}));
  orders[key]={order:{key,state:"ok",positions:[position],authors,count,doi:"",openalex:null},
   jats:{state:"ok",items:byline,url:""}};
  return {key,title:"[虚构] "+title,year:"202"+(5-i),venue,kind:"inproceedings",doi:"",paper_url:"",pdf_url:""}
 });
 window.SYNTHETIC_ORDERS=orders;
 window.DEMO49={pid,items,checked:null};
 window.sample={demo:true,pid,name:names[0],aliases:[],affiliations:["纸飞机实验室（虚构）"],works,total:works.length,excluded:0,unassigned:0}
})();
