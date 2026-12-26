"use strict";
// No network, CLI or file-system permissions. All state is scoped to the selected item.
function reviewQuestion58(host,ctx){
 const {t,item,preview,button,el,field,write,addNote}=ctx;
 const d=item.work??={text:"",question:"",raw:"",expanded:false};
 const box=el("details","Task","rvTask"),choices=el("div","","rvRow");
 const ask=el("textarea","Text"),question=el("input","Question");
 ask.maxLength=8000;ask.value=d.text;ask.rows=5;
 question.maxLength=400;question.value=d.question;
 question.placeholder=t("如：这行的均值采用了哪些输入？","Which inputs does this row use for the mean?");
 const out=el("div","Packet"),msg=el("p","TaskStatus","caption");
 msg.setAttribute("role","status");
 box.open=d.expanded;box.ontoggle=()=>{d.expanded=box.open};
 function info(message){msg.textContent=message}
 function fail(err){
  const key=err?.code;
  const messages={
   ticket:t("任务编号不符。请使用对应的任务与回复。","Ticket mismatch. Use the matching task and reply."),
   line:t("引用行号超出原摘录。","A line number falls outside the excerpt."),
   quote:t("引句与指定行不一致。","A quote does not occur on the stated line."),
   limit:t("请缩短输入。摘录限 8,000 字符、150 行，问题限 400 字符，回复限 64 KiB。","Use up to 8,000 characters and 150 lines, a 400-character question and a 64 KiB reply.")
  };
  info(Object.hasOwn(messages,key)?messages[key]:t("请检查摘录、问题或纯 JSON 格式。","Check the excerpt, question or plain JSON format."))
 }
 function reset(){
  d.text=ask.value;d.question=question.value;d.task=null;d.raw="";d.results=null;d.sample=false;
  d.rev=(d.rev||0)+1;out.replaceChildren();info("")
 }
 ask.oninput=question.oninput=reset;
 if(preview)choices.append(button("Use",t("填入选中文字","Use selection"),()=>{
  const s=preview.value.slice(preview.selectionStart,preview.selectionEnd);
  if(!s.trim()){info(t("先在上方原文框中选中文字。","Select text in the attachment above first."));return}
  if(s.length>8000){fail({code:"limit"});return}
  if(ask.value&&ask.value!==s&&!confirm(t("替换当前摘录和任务？","Replace this excerpt and task?")))return;
  ask.value=s;reset()
 }));
 function render(){
  out.replaceChildren();
  if(!d.task)return;
  const task=d.task,raw=el("textarea","Reply"),results=el("div","Quotes");
  raw.maxLength=65536;raw.rows=4;raw.value=d.raw;raw.spellcheck=false;
  const clear=()=>{d.raw=raw.value;d.results=null;d.sample=false;results.replaceChildren();info("")};
  raw.oninput=clear;
  const show=()=>{
   results.replaceChildren();
   if(!d.results)return;
   const lines=d.results.observations;
   results.append(node("p",lines.length?
    t("已定位 "+lines.length+" 条引句。请自行判断解释是否成立。",lines.length+(lines.length===1?" quote":" quotes")+" located. Evaluate the explanations yourself."):
    t("回复没有列出引句，本轮未留下核对意见。","No quotes supplied. No observations recorded."),"rvHighlight"));
   for(const row of lines){
    const card=el("div","","rvQuote");
    const ref="L"+row.line+"  “"+row.quote+"”";
    card.append(node("small",d.sample?t("预设示例　／　原句位置已匹配","SAMPLE REPLY　／　QUOTE LOCATED"):t("助手回复　／　原句位置已匹配","ASSISTANT REPLY　／　QUOTE LOCATED")),
     node("blockquote",ref),node("p",row.comment),
     button("",t("引用到我的笔记","Cite in my notes"),()=>{
      const note=(d.sample?t("预设示例 ","Sample response "):t("助手回执 ","Assistant response "))+task.ticket.slice(0,12)+" · "+ref+" · "+row.comment;
      info(addNote(note)?t("已加入笔记。复核状态保持不变。","Added to notes. Review status unchanged."):
       t("笔记超过 2,000 字符，请精简后再试。","This would exceed 2,000 characters. Shorten the notes first."))
     }));
    results.append(card)
   }
  };
  const verify=()=>{
   const sample=d.sample&&d.raw===raw.value;
   clear();d.sample=sample;
   try{d.results=ReaderTask.parse(task,d.raw);show()}catch(err){fail(err)}
  };
  const details=node("details");
  details.append(node("summary",t("查看完整任务内容","Inspect the full task")),node("pre",JSON.stringify(task,null,2)));
  const download=button("SaveTask",t("保存任务 JSON","Save task JSON"),()=>write("task-"+task.ticket.slice(0,12),task));
  const bar=el("div","","rvRow");
  const file=el("input","ReplyFile");file.type="file";file.accept=".json";file.hidden=true;
  file.onchange=async()=>{
   const f=file.files[0];file.value="";if(!f)return;
   raw.value="";clear();const token=d.fileRev=(d.fileRev||0)+1;
   try{
    if(!f.size||f.size>65536)throw {code:"limit"};
    const input=new TextDecoder("utf-8",{fatal:true}).decode(await f.arrayBuffer());
    if(d.task!==task||!out.isConnected||token!==d.fileRev||raw.value)return;
    raw.value=input;verify()
   }catch(e){if(out.isConnected&&d.task===task)fail(e)}
  };
  bar.append(button("Check",t("核对原句","Match quotes"),verify,"go"),button("ReadReply",t("导入回复文件","Open reply file"),()=>file.click()),file);
  out.append(node("code",task.ticket),details,download,node("p",t(
    "在自己的助手中打开任务，要求它按 prompt 仅返回 JSON。请先确认摘录可以交给该服务。没有自动发送。",
    "Give the task to your own assistant only if you can share the excerpt. Ask it to follow prompt and return JSON only. Nothing is sent automatically."),"caption"),
    field(t("助手回复 JSON","Assistant reply JSON"),raw),bar,results);
  show()
 }
 const prepare=button("Prepare",t("生成任务预览","Prepare task"),async()=>{
  reset();const token=d.rev;
  try{
   const task=await ReaderTask.create(d.text,d.question,document.documentElement.dataset.guide==="en"?"en":"zh");
   if(d.rev!==token||!host.isConnected)return;
   d.task=task;render()
  }catch(e){if(d.rev===token)fail(e)}
 },"go");
 const reopen=el("input","TaskFile");reopen.type="file";reopen.hidden=true;reopen.accept=".json";
 reopen.onchange=async()=>{
  const f=reopen.files[0];reopen.value="";if(!f)return;
  if(d.text&&!confirm(t("替换当前摘录和任务？","Replace this excerpt and task?")))return;
  const token=d.rev=(d.rev||0)+1;
  try{
   if(!f.size||f.size>256*1024)throw {code:"limit"};
   const task=await ReaderTask.reopen(new TextDecoder("utf-8",{fatal:true}).decode(await f.arrayBuffer()));
   if(d.rev!==token||!host.isConnected)return;
   ask.value=task.lines.map(x=>x.text).join("\n");question.value=task.question;
   reset();d.task=task;render();
   info(t("请确认摘录对应当前材料。任务只关联摘录与问题。","Confirm this excerpt belongs here. The task identifies only the excerpt and question."))
  }catch(e){if(d.rev===token)fail(e)}
 };
 choices.append(prepare,button("Reopen",t("重新打开任务","Reopen task"),()=>reopen.click()),reopen);
 if(ctx.demo)choices.append(button("DemoTask",t("试用预设回复 · 不调用 AI","Try sample · no AI call"),async()=>{
  if((d.text||d.raw)&&!confirm(t("用预设示例替换当前摘录和任务？","Replace the current task with a sample?")))return;
  ask.value=preview.value;question.value=t("原文列出了哪些权重？","Which weights appear in the text?");
  reset();const token=d.rev;
  try{
   const task=await ReaderTask.create(d.text,d.question,document.documentElement.dataset.guide==="en"?"en":"zh");
   if(token!==d.rev||!host.isConnected)return;
   d.raw=JSON.stringify({ticket:task.ticket,observations:[
    {line:2,quote:"weight 0.30",comment:t("A 的权重为 30%。","Run A has a 30% weight.")},
    {line:3,quote:"weight 0.70",comment:t("B 的权重为 70%。","Run B has a 70% weight.")}
   ]},null,2);
   d.results=ReaderTask.parse(task,d.raw);d.task=task;d.sample=true;render()
  }catch(e){if(token===d.rev)fail(e)}
 }));
 box.append(node("summary",t("可选　／　请自己的 AI 按行核对原句","Optional　／　Ask your own AI to cite lines")),
   node("p",t("Codex、Claude Code、Antigravity 或 Gemini 均可手动接收任务。只有你放在这里的摘录、问题和任务说明进入文件。","Use Codex, Claude Code, Antigravity or Gemini manually. Only your excerpt, question and task instructions enter the file."),"caption"),
   field(t("摘录　·　最多 8,000 字符、150 行","Excerpt　·　8,000 characters, 150 lines"),ask),
   field(t("核对问题","Question"),question),choices,msg,out);
 host.append(box);render()
}
