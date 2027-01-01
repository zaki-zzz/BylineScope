"use strict";
(()=>{
 const $=id=>document.getElementById(id);
 const sample=doiSample;
 const {rows,annotations,transform,width,height}=sample;
 const view={transform};
 const text={
  en:{
   context:"REFERENCE WORKBENCH",title:"Where does the DOI point?",
   intro:"Compare the print with the links embedded in five fictional references.",
   download:"Get the offline reader",paper:"Printed page",boxes:"Link boxes",full:"Full page",detail:"Close-up",
   target:"Embedded destination",note:"The reader leaves the DOI field empty. No link is visited.",
   legend:"PDF link area",covered:"lines linked",empty:"No DOI link",group:"Select a reference",
   how:"How the check works",pdf:"View the example PDF",code:"Inspect the matching rule",
   method:"PDF.js recorded this page and its seven link rectangles. Your browser runs the offline reader’s geometry check on those coordinates. A box can overlap a different word on the same line. The printed label and link may both need verification.",
   evidence:"In a separate check of 59 JOSS papers, 46 had references flagged for review. The browser and PyMuPDF agreed on the target and line coverage for 135 of 139 flags. Two had conflicting links and two had invalid boxes. Agreement alone cannot establish that a DOI is correct.",
   report:"Read the comparison",cases:["Line break","Last digit","Two links","Plain text","Page number"],
   verdicts:["One link across two lines","The last digit differs","Two destinations","Text only","The 1 is a page number"],
   why:["Both parts of the printed DOI point to the same destination. The line break splits the text only.",
   "The page says 2025. Both link boxes point to 2026. Check the intended paper before changing the reference.",
   "The first line and the year point to different DOIs. This demo shows both. The offline reader flags the conflict without choosing a target.",
   "The page prints a DOI, but the PDF has no link here. The text alone says nothing about registration.",
   "Only the first line has a link. Joining the digit below the rule to the text would change the identifier."]
  },
  zh:{
   context:"参考文献核查",title:"DOI 链接指向哪里？",
   intro:"选五条合成引用中的任意一条，对照印刷原文与 PDF 内嵌链接。",
   download:"下载离线阅读器",paper:"原文",boxes:"链接框",full:"整页",detail:"局部",
   target:"内嵌链接目标",note:"离线阅读器保留空白 DOI 栏，不访问链接。",legend:"PDF 链接区域",covered:"行有链接",
   empty:"此处没有 DOI 链接",group:"选择引用",how:"如何核对？",pdf:"查看样例 PDF",code:"查看匹配规则",
   method:"PDF.js 记录了示例页和七个链接框。浏览器使用离线版的几何匹配规则核对坐标。框内也可能包含同一行的其他词。原文和链接都需要结合上下文判断。",
   evidence:"另测 59 篇 JOSS 论文，其中 46 篇有待核引用。139 条中，浏览器和 PyMuPDF 对 135 条读出的目标和覆盖行数一致。另有 2 条链接冲突、2 条坐标无效。两套工具读数一致也不能证明 DOI 正确。",
   report:"查看对照记录",cases:["跨行","末位不同","双链接","纯文本","页码"],
   verdicts:["跨行，目标相同","最后一位不同","有两个目标","这里只有文字","数字 1 是页码"],
   why:["上下两段文字指向同一个 DOI。换行只改变了排版。",
    "原文印着 2025，两个链接框却都指向 2026。修改引用前，先确认作者想引哪篇论文。",
    "首行和年份指向不同的 DOI。演示列出两者，离线阅读器会提示冲突，留待人工核查。",
    "纸面印出了 DOI，文件里却没有对应链接。仅凭这点无法判断 DOI 是否注册。",
    "链接只覆盖横线上方的第一行。若把下方页码接到末尾，就会拼出另一个编号。"]
  }
 };
 const buttons=rows.map((_,i)=>{
  const b=document.createElement("button");
  b.type="button";b.dataset.row=String(i+1);
  const n=document.createElement("span"),label=document.createElement("strong");
  n.textContent=String(i+1).padStart(2,"0");
  b.append(n,label);$("cases").append(b);
  b.onclick=()=>navigate(lang,i);
  b.onkeydown=e=>{
   if(e.key!=="ArrowLeft"&&e.key!=="ArrowRight")return;
   e.preventDefault();
   const idx=(i+(e.key==="ArrowLeft"?-1:1)+rows.length)%rows.length;
   buttons[idx].focus();
   navigate(lang,idx)
  };
  return b
 });
 let lang="en",index=1,marks=true,whole=false;
 function navigate(language,idx){location.hash=language+"/"+(idx+1)}
 function place(){
  const box=$("viewport"),lines=rows[index];
  const x=whole?0:40,y=whole?0:lines[0].y-94;
  const w=whole?width:550,h=whole?height:lines[1].y-y+74;
  $("preview").style.aspectRatio=w+"/"+h;
  box.style.width=100*width/w+"%";box.style.left=-100*x/w+"%";box.style.top=-100*y/h+"%";
  $("pageMode").textContent=whole?text[lang].detail:text[lang].full;
  $("pageMode").setAttribute("aria-pressed",String(whole));
  $("overlay").setAttribute("aria-pressed",String(marks));
  $("ink").style.display=marks?"block":"none"
 }
 function paint(){
  const parsed=/^#(en|zh)(?:\/([1-5]))?$/.exec(location.hash);
  lang=parsed?.[1]||"en";index=Number(parsed?.[2]||2)-1;
  const t=text[lang],lines=rows[index],zh=lang==="zh";
  document.documentElement.lang=zh?"zh-CN":"en";document.title=t.title+" · BylineScope";
  document.querySelectorAll("[data-t]").forEach(e=>e.textContent=t[e.dataset.t]);
  $("language").textContent=zh?"English":"中文";$("language").lang=zh?"en":"zh";
  $("cases").setAttribute("aria-label",t.group);
  buttons.forEach((b,i)=>{
   b.lastChild.textContent=t.cases[i];
   b.setAttribute("aria-current",String(index===i))
  });
  $("targets").replaceChildren();$("ink").replaceChildren();
  const covered=new Set(),targets=new Set();
  for(const link of annotations){
   const result=BrowserLines.destination([link],view,lines);
   if(!result.doi)continue;
   targets.add(result.doi);
   for(const line of lines)if(BrowserLines.destination([link],view,[line]).doi)covered.add(line);
   const [x,y,u,v]=link.rect,[a,, ,d,e,f]=transform;
   const rect=document.createElementNS("http://www.w3.org/2000/svg","rect");
   for(const [name,value] of Object.entries({x:a*x+e,y:d*v+f,width:a*(u-x),height:d*(y-v)}))rect.setAttribute(name,String(value));
   $("ink").append(rect)
  }
  for(const name of targets){
   const code=document.createElement("code");code.textContent=name;
   $("targets").append(code)
  }
  if(!targets.size)$("targets").textContent=t.empty;
  $("coverage").textContent=covered.size+"/2 "+t.covered;
  $("finding").textContent=t.verdicts[index];$("why").textContent=t.why[index];
  $("verdict").classList.toggle("review",index===1||index===2);
  $("digest").textContent=sample.engine+"  ·  SHA-256  "+sample.sha256;
  $("viewport").querySelector("img").alt=t.paper+" "+(index+1)+" — "+lines.map(l=>l.text).join(" / ");
  place()
 }
 $("language").onclick=()=>navigate(lang==="en"?"zh":"en",index);
 $("pageMode").onclick=()=>{whole=!whole;place()};
 $("overlay").onclick=()=>{marks=!marks;place()};
 window.addEventListener("hashchange",paint);paint()
})();
