"use strict";
// Read declarations as text. Never expand a macro, follow a path or run a TeX engine.
const TexRoles=(()=>{
 const demo=[
  "\\author{Ada Demo}",
  "\\authornote{These authors contributed equally.}",
  "\\author{Bo Example}",
  "\\authornotemark[1]",
  "\\author{Cy Fixture}",
  "\\authornote{Corresponding author.}"
 ].join("\n");
 const MAX=512*1024,DEPTH=40,NODES=80000;
 const problems={
  limit:"输入过于复杂。请仅保留署名区。 / Input too complex. Select a shorter header.",
  braces:"括号或环境未闭合。 / Unbalanced group or environment.",
  unsupported:"有复合姓名、复杂命令或不明确的标注，未自动绑定。 / Complex names, commands or ambiguous notes skipped.",
  conditional:"已跳过条件区块。 / Conditional content skipped.",
  redefined:"源码改写了署名命令，请查看编译结果。 / Byline command redefined. Check the rendered version.",
  duplicate:"有重名，已暂停关联这些署名。 / Duplicate names left unlinked.",
  marker:"存在未解析、重复或编号不确定的标记。请回看原件。 / Check unresolved, repeated or ambiguous markers.",
  empty:"未读到可确定的作者声明。 / No supported author declaration found."
 };
 const literalEnvs=new Set(["comment","verbatim","verbatim*","Verbatim","lstlisting","minted","filecontents","filecontents*"]);
 const roles=[
  ["cofirst",/^(?:(?:co|joint|shared)[ -]?first authors?(?:hip)?|share(?:d)? (?:the )?first authorship|共同(?:第一作者|一作)|共同首位作者)$/iu],
  ["colast",/^(?:(?:co|joint|shared)[ -]?last authors?(?:hip)?|share(?:d)? (?:the )?last authorship|共同(?:末位|最后)作者)$/iu],
  ["cocorresponding",/^(?:(?:co|joint)[ -]?corresponding authors?|共同(?:通讯|通信)作者|共同通訊作者)$/iu],
  ["corresponding",/^(?:corresponding authors?|authors? for correspondence|correspondence|(?:通讯|通信|通訊)作者)$/iu],
  ["equal",/^(?:equal contribut(?:ion|ions|ors?)|contribut(?:ed|e) equally(?: to (?:this|the) (?:work|paper|study|article|research))?|(?:these|both|all) authors contributed equally(?: to (?:this|the) (?:work|paper|study|article|research))?|(?:同等|相等|等同|同样)(?:的)?贡献|贡献相同|同等貢獻|(?:作者|两位作者|这些作者|上述作者)(?:对本(?:文|工作|研究))?(?:作出|做出|具有|有)?(?:了)?同等(?:的)?贡献)$/iu]
 ];
 function phrases(raw){
  // Accept complete short statements. Remove only a trailing email, not a named person.
  if(!raw||raw.length>512||/\b(?:no|not|never|neither|without|except|nor|non)\b|[不非未无無否]|[?？]/iu.test(raw))return [];
  const cleaned=raw.trim().replace(/(?:[,:：，]\s*|\s+)(?:e-?mail\s*[:：]\s*)?(?:\\(?:texttt|email)\{)?[-.\w+]+@[\w.-]+\}?[.。]?\s*$/iu,"");
  const parts=cleaned.replace(/[.。;；]+$/u,"").split(/\s*(?:[.;；。]|,? and |和|及)\s*/iu);
  const found=[];
  for(let term of parts){
   term=term.trim().replace(/\s+/gu," ");
   const match=roles.find(([,rx])=>rx.test(term));
   if(!match)return [];
   found.push({kind:match[0],basis:term.slice(0,140)})
  }
  return found
 }
 function parse(text,warn){
  // Keep physical line numbers across comments. Each character is consumed once.
  let pos=0,line=1,nodes=0;
  const whitespace=()=>{while(pos<text.length&&/\s/.test(text[pos]))if(text[pos++]==="\n")line++};
  const advance=to=>{while(pos<to)if(text[pos++]==="\n")line++};
  const cmd=/\\([a-zA-Z@]+|[^\n])/y;
  const begin=/\s*\{([A-Za-z]+\*?)\}/y;
  function read(){
   cmd.lastIndex=pos;
   const m=cmd.exec(text);
   pos= m?cmd.lastIndex:pos+1;
   return m?m[1]:" "
  }
  function comment(){
   const end=text.indexOf("\n",pos);advance(end<0?text.length:end+1)
  }
  function skipIf(){
   let level=1;
   while(pos<text.length){
    if(text[pos]==="%"){comment();continue}
    if(text[pos]!=="\\"){advance(pos+1);continue}
    const op=read();
    if(op.startsWith("if"))level++;
    if(op==="fi"&&!--level)return
   }
   throw Error("braces")
  }
  function block(depth){
   if(depth>DEPTH)throw Error("limit");
   const out=[];
   while(pos<text.length){
    const start=line,ch=text[pos];
    if(ch==="%"){comment();continue}
    if(/\s/.test(ch)){whitespace();continue}
    if(++nodes>NODES)throw Error("limit");
    if(ch==="}"){
     if(!depth)throw Error("braces");
     pos++;return out
    }
    if(ch==="{"){
     pos++;
     const args=block(depth+1);
     out.push({t:"group",args,line:start,end:line});continue
    }
    if(ch==="\\"){
     const name=read();
     if(name==="verb"){
      if(text[pos]==="*")pos++;
      const delimiter=text[pos],end=text.indexOf(delimiter,pos+1);
      if(!delimiter||end<0)throw Error("braces");
      advance(end+1);out.push({t:"cmd",name:"verb",line:start});continue
     }
     if(/^if/.test(name)){
      warn("conditional");skipIf();out.push({t:"cmd",name:"conditional",line:start});continue
     }
     if(name==="begin"||name==="end"){
      begin.lastIndex=pos;const m=begin.exec(text);
      if(m){
       const env=m[1];
       if(!depth&&(name==="end"&&env==="document"||name==="begin"&&env==="abstract"))return out;
       if(name==="begin"&&literalEnvs.has(env)){
        const end="\\end{"+env+"}",at=text.indexOf(end,begin.lastIndex);
        if(at<0)throw Error("braces");
        advance(at+end.length);continue
       }
      }
     }
     if(!depth&&["maketitle","section","endinput"].includes(name))return out;
     out.push({t:"cmd",name,line:start});continue
    }
    const at=pos++;
    if(ch!=="["&&ch!=="]"){
     while(pos<text.length&&!/[{}%\\\[\]\s]/.test(text[pos]))pos++
    }
    out.push({t:"text",value:text.slice(at,pos),line:start})
   }
   if(depth)throw Error("braces");
   return out
  }
  return block(0)
 }

 function scan(source){
  if(typeof source!=="string")throw TypeError("Expected TeX source text");
  if(source.length>MAX)throw RangeError("LaTeX 输入最多 512 Ki 字符 / At most 524288 UTF-16 units");
  const notes=new Set(),warn=k=>notes.add(problems[k]);
  let tokens;
  try{tokens=parse(source.replace(/^\uFEFF/,"").replace(/\r\n?/g,"\n"),warn)}
  catch(e){if(!Object.hasOwn(problems,e.message))throw e;return {names:[],items:[],notes:[problems[e.message]]}}
  const text=seq=>seq.every(t=>t.t==="text")?seq.map(t=>t.value).join(" "):"";
  const authors=[],declarations=[],labels=new Map(),refs=[];
  const byIndex=[];
  let owner=null,uncertainCount=false,hasCorrespondence=false;
  function note(subject,command,group,marker){
   if(!subject||!group){warn("unsupported");return null}
   const raw=text(group.args),hits=phrases(raw);
   if(!hits.length){
    if(!raw||/correspon|equal|first|last|通[信讯訊]|贡献|貢獻|共同/iu.test(raw))warn("unsupported");
    return null
   }
   return {subject,hits,line:command.line,end:group.end,marker}
  }
  function direct(a,cmd,group){
   const n=note(a,cmd,group,cmd.name);
   if(n)declarations.push(n);
   if(cmd.name==="authornote"){
    byIndex.push(n);
    if(n?.hits.some(x=>x.kind.includes("corresponding")))hasCorrespondence=true
   }else uncertainCount=true
  }
  function bracket(seq,k){
   if(seq[k]?.value!=="[")return null;
   let j=k+1;
   while(j<seq.length&&j-k<24&&seq[j].value!=="]")j++;
   if(seq[j]?.value!=="]")return null;
   return {value:text(seq.slice(k+1,j)),end:j}
  }
  const isLabel=s=>/^[A-Za-z0-9_:.-]{1,54}$/.test(s);
  function reference(a,cmd,group){
   const label=group&&text(group.args);
   if(!a||!label||!isLabel(label)){warn("marker");return}
   refs.push({a,label,markerLine:cmd.line,key:(cmd.name==="corref"?"cor:":"fn:")+label})
  }
  function shared(a,b,markerLine){
   const index=b?.value;
   if(!a||!index||!/^[1-9][0-9]{0,2}$/.test(index)||uncertainCount||hasCorrespondence){
    warn("marker");return
   }
   const n=byIndex[Number(index)-1];
   if(!n){warn("marker");return}
   declarations.push({...n,subject:a,markerLine,marker:"authornotemark["+index+"]"})
  }
  function group(seq,i){return seq[i]?.t==="group"?seq[i]:null}
  function namePart(seq){
   let j=0;
   while(j<seq.length&&seq[j].t==="text")j++;
   const raw=text(seq.slice(0,j)),first=seq[0];
   // Do not split prose, affiliation lists, multiple names or custom commands.
   if(!raw||raw.length>140||!/\p{L}/u.test(raw)||/\band\b|\bor\b/iu.test(raw)||
      !/^[\p{L}\p{M} .'’·‐‑-]+$/u.test(raw)){
    warn("unsupported");return null
   }
   const a={name:raw,line:first.line};
   const actions=[];
   while(j<seq.length){
    const c=seq[j++],arg=group(seq,j);
    if(["thanks","authornote","fnref","corref"].includes(c.name)&&arg){
     j++;actions.push(()=>["thanks","authornote"].includes(c.name)?direct(a,c,arg):reference(a,c,arg))
    }else if(c.name==="authornotemark"){
     const b=bracket(seq,j);
     if(!b){warn("marker");return null}
     j=b.end+1;actions.push(()=>shared(a,b,c.line))
    }else if(c.name==="orcid"&&arg){j++}
    else {warn("unsupported");return null}
   }
   authors.push(a);
   for(const action of actions)action();
   return a
  }
  for(let i=0;i<tokens.length;i++){
   const cmd=tokens[i],name=cmd.name;
   if(!name){owner=null;continue}
   if(["newcommand","renewcommand","providecommand","DeclareRobustCommand","def","edef","gdef","xdef","let"].includes(name)){
    owner=null;
    if(tokens[i+1]?.value==="*")i++;
    const next=tokens[i+1],defined=next?.name||next?.args?.[0]?.name;
    if(["author","authornote","authornotemark","thanks","and","fnref","fntext","corref","cortext"].includes(defined)){
     return {names:[],items:[],notes:[problems.redefined]}
    }
    if(name==="let"){warn("unsupported");break}
    if(tokens[i+1]?.name)i++;
    continue
   }
   if(["titlenote","subtitlenote","thanks","footnote","setcounter","addtocounter","footnotemark","footnotetext"].includes(name))uncertainCount=true;
   const optional=bracket(tokens,i+1);
   if(optional)i=optional.end;
   const arg=group(tokens,i+1);
   if(name==="author"){
    owner=null;
    if(!arg){warn("unsupported");uncertainCount=true;continue}
    i++;
    let from=0;
    for(let j=0;j<=arg.args.length;j++){
     if(j===arg.args.length||arg.args[j].name==="and"){
      const a=namePart(arg.args.slice(from,j));
      if(!a)uncertainCount=true;
      owner=from===0?a:null;
      from=j+1
     }
    }
   }else if(name==="authornote"){
    if(arg)i++;
    direct(owner,cmd,arg)
   }else if(name==="authornotemark"){
    shared(owner,optional,cmd.line)
   }else if(name==="fntext"||name==="cortext"){
    if(arg)i++;
    if(!optional||!isLabel(optional.value)||!arg){warn("marker");continue}
    const k=(name==="cortext"?"cor:":"fn:")+optional.value;
    if(labels.has(k)){labels.set(k,null);warn("marker")}
    else labels.set(k,{cmd,arg})
   }else if(["email","affiliation","orcid","authorversion"].includes(name)&&arg)i++;
   else owner=null
   if(authors.length>512||declarations.length+refs.length>1024){
    return {names:[],items:[],notes:[problems.limit]}
   }
  }
  const linked=new Map();
  for(const {a,label,key,markerLine} of refs){
   if(!linked.has(key)){
    const t=labels.get(key);
    const hit=t?note(a,t.cmd,t.arg,label):null;
    linked.set(key,hit)
   }
   const hit=linked.get(key);
   if(!hit){warn("marker");continue}
   declarations.push({...hit,subject:a,markerLine})
  }
  if(!authors.length)warn("empty");
  const counts=new Map();
  for(const a of authors){
   a.key=a.name.normalize("NFKC").toLowerCase().replace(/[ .·'’‐‑-]/gu,"");
   counts.set(a.key,(counts.get(a.key)||0)+1)
  }
  if([...counts.values()].some(n=>n>1))warn("duplicate");
  const items=[],seen=new Set();
  for(const {subject:a,hits,line,end,marker,markerLine} of declarations){
   if(counts.get(a.key)!==1)continue;
   for(const {kind,basis} of hits){
    const id=[a.key,kind,line,marker].join("/");
    if(seen.has(id))continue;
    seen.add(id);
    if(items.length>=2048)return {names:[],items:[],notes:[problems.limit]};
    items.push({name:a.name,kind,line,end,authorLine:a.line,basis,marker,markerLine:markerLine||line})
   }
  }
  return {names:authors.map(a=>a.name),items,notes:[...notes]}
 }
 return {scan,demo}
})();
if(typeof module!=="undefined"&&module.exports)module.exports=TexRoles;
