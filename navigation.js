"use strict";
(()=>{
 const toggle=$("language53"),guide=$("languageGuide53");
 const entries={
  people:["Authors","Read a local PDF directly, or launch the server to look up authors. Try 试用虚构示例 (fictional profile), then select a byline position and export a works list. Check identity and dates before interpreting affiliation.","README"],
  proof:["Byline evidence","Check an author label against the first page, TeX notes or linked metadata. Choose Demo, then open any evidence row to see the source. A shared contribution need not imply joint first authorship.","PROOF"],
  paper:["PDF arithmetic","With the local server and Poppler, choose 试算虚构论文 → Preview → No AI call to try a saved proposal. Send layout uses the selected assistant. Review the coordinates before saving a replay ZIP.","BLIND"],
  versions:["Versions","Compare named arXiv versions and optionally supply a separate publication DOI. 试用合成示例 shows possible changes and ambiguous names without contacting a catalog.","VERSIONS"],
  batch:["Batch lookup","Enter a short list of DBLP identifiers or DOIs. Inspect coverage and the direction of publication updates. Try the fictional batch using 离线示例.","SCREEN"],
  cv:["CV comparison","Import a publications list and compare it with your CV. 试用虚构简历 loads a sample. Review the candidates, note differences and export before leaving.","CV"],
  references:["References","Check which fields will go to Crossref before requesting a lookup. Start with an offline sample, or edit the parsed list first. Missing records can reflect limited coverage.","REFERENCES"],
  artifact:["Repositories","Enter a public GitHub or Hugging Face repository homepage and an optional acceptance date. 查看离线示例 shows a fictional repository. Creation time alone cannot date code.","ARTIFACTS"],
  figures:["Figures","Select two images or PDF pages. Drag to select a panel, try 试用虚构图表 (sample charts), then compare the overlay and grayscale difference. Reopen a single-pair JSON with the same originals to replay.","FIGURES"],
  metrics:["Metrics","Enter precision, recall and F1 with their original precision. Select a compatible averaging method. Expand 基线对照 below to check a directly quoted baseline against its original table.","METRICS"],
  "cite-map":["Citation map","Match numbered citations to bibliography entries. Click a location on either side to read the passage in context. Inspect the cited work before deciding whether it supports the statement.","CITE-MAP"],
  parallel:["Chinese ↔ English","Compare passages offline. Amber highlights show quantities found on only one side. Check units, negation and attribution. The optional model runs locally on request.","PARALLEL"],
  bundle:["Bundle","Collect snapshots with 加入证据包 (add to bundle). Add observations before exporting the ZIP and saving a separate SHA-256 receipt. Attachments stay unencrypted. Refreshing clears this tab.","BUNDLE"]
 };
 const labels=views50.map(([,,b])=>$(b).textContent.split(" · ")[0]);
 function draw(){
  const en=document.documentElement.dataset.guide==="en";
  toggle.textContent=en?"中文导航":"English navigation";toggle.setAttribute("aria-pressed",String(en));
  toggle.title=en?"Switch navigation and text comparison back to Chinese":"英文导航与各页导读。部分工具保留中文。";
  document.querySelector("header b").lastChild.nodeValue=en?" BylineScope　/　Publication review":" BylineScope　/　学者与论文观察台";
  const foot=document.querySelector("footer");
  foot.querySelector("a").textContent=en?"Review criteria":"学术诚信核查标准";
  foot.querySelector("a:last-of-type").textContent=en?"User guide":"使用说明";
  foot.lastChild.nodeValue=en?"　·　BylineScope　/　Academic metadata and public evidence":"　·　BylineScope　/　学术元数据与公开证据";
  guide.hidden=!en;guide.replaceChildren();
  for(const [i,[route,,id]] of views50.entries()){
   const button=$(id),label=entries[route][0],receiving=route==="bundle"&&location.hash==="#receive";
   const number=id==="bundleTab"?(button.textContent.match(/ · [0-9]+$/)?.[0]||""):"";
   button.textContent=(en?label:labels[i])+number;
   button.title=en?labels[i]:label;
   if(en&&button.classList.contains("on")){
    const a=node("a","Read the guide ↗");a.href=entries[route][2]+".md";a.target="_blank";a.rel="noreferrer";
    if(receiving)a.href="REVIEW.md";
    guide.append(node("b",label),node("span",receiving?"Open a local evidence ZIP. Record your observations, then compare with an earlier review or a second sheet. Save your sheet before refreshing.":entries[route][1]),a)
   }
  }
 }
 toggle.onclick=()=>{
  document.documentElement.dataset.guide=document.documentElement.dataset.guide==="en"?"zh":"en";
  draw();document.dispatchEvent(new Event("guidechange"))
 };
 guide.lang="en";window.addEventListener("hashchange",draw);draw()
})();
