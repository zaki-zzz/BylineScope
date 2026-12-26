"use strict";
// Local retrieval with explicit feature agreement. Works in a classic browser
// script and in Node. No model, account, network access or persistent index.
const ParallelMatch=(()=>{
 const limits=Object.freeze({paragraphs:240,characters:2000,perLeft:3});
 const demo=Object.freeze({
  left:Object.freeze([
   "在虚构的 RiverLens-7 上，稀疏注意力采用 512 个词元的滑动窗口。缓存命中率为 93.4%，推理延迟为 28 毫秒。记录标识 10.0000/river.demo。",
   "在 MistGraph 上开展图神经网络的对比学习。批大小为 128，学习率为 0.002。消融实验中的召回率从 86.2% 提高到 91.4%。",
   "本文的实验结果表明，该方法在多个数据集上优于现有方法。"
  ]),
  right:Object.freeze([
   "Ablation experiments on MistGraph raised recall from 86.2% to 91.1%. We trained a graph neural network with contrastive learning, a batch size of 128 and a learning rate of 0.002.",
   "Our experimental results show that the proposed method outperforms existing approaches on several datasets.",
   "RiverLens-7 used a sliding window of 512 tokens for sparse attention. Inference latency was 0.028 seconds with a cache hit rate of 0.934. Record 10.0000/river.demo."
  ])
 });
 // Each row denotes ONE concept, even if several aliases appear. Longest
 // phrases win so that "graph neural network" cannot also earn "neural network".
 const glossary=[
  ["稀疏注意力","sparse attention","稀疏注意机制"],
  ["自注意力","self attention","自注意机制"],
  ["多头注意力","multi head attention","multihead attention","多头注意机制"],
  ["交叉注意力","cross attention"],
  ["注意力机制","attention mechanism"],
  ["滑动窗口","sliding window","滑窗"],
  ["缓存命中率","cache hit rate","cache hit ratio","快取命中率"],
  ["推理延迟","inference latency","推理时延","推断延时"],
  ["吞吐量","throughput","吞吐率"],
  ["响应时间","response time"],
  ["尾延迟","tail latency","尾部时延"],
  ["负载均衡","load balancing"],
  ["调度器","scheduler"],
  ["故障恢复","failure recovery","fault recovery"],
  ["拥塞控制","congestion control"],
  ["丢包率","packet loss rate","packet loss ratio"],
  ["网络延迟","network latency","网络时延"],
  ["分布式系统","distributed system","distributed systems"],
  ["嵌入式系统","embedded system","embedded systems"],
  ["内存占用","memory footprint","memory usage","内存消耗"],
  ["峰值内存","peak memory","内存峰值"],
  ["图神经网络","graph neural network","graph neural networks","gnn","gnns"],
  ["图卷积网络","graph convolutional network","graph convolutional networks","gcn"],
  ["卷积神经网络","convolutional neural network","convolutional neural networks","cnn","cnns","卷积网络"],
  ["循环神经网络","recurrent neural network","recurrent neural networks","rnn"],
  ["残差网络","residual network","residual networks"],
  ["神经网络","neural network","neural networks"],
  ["激活函数","activation function","activation functions"],
  ["生成对抗网络","generative adversarial network","generative adversarial networks","gan"],
  ["扩散模型","diffusion model","diffusion models"],
  ["自动编码器","autoencoder","autoencoders","自编码器"],
  ["对比学习","contrastive learning","对照学习"],
  ["迁移学习","transfer learning"],["强化学习","reinforcement learning"],
  ["联邦学习","federated learning","联合学习"],
  ["自监督学习","self supervised learning"],["半监督学习","semi supervised learning"],
  ["小样本学习","few shot learning","少样本学习"],["零样本","zero shot"],
  ["多任务学习","multi task learning","multitask learning"],
  ["域适应","domain adaptation","领域自适应"],["主动学习","active learning"],
  ["图嵌入","graph embedding","graph embeddings"],
  ["知识图谱","knowledge graph","knowledge graphs"],["知识蒸馏","knowledge distillation","模型蒸馏"],
  ["大语言模型","large language model","large language models","llm","llms","大型语言模型"],
  ["视觉语言模型","vision language model","vision language models","vlm"],
  ["检索增强生成","retrieval augmented generation","rag"],
  ["机器翻译","machine translation"],["命名实体识别","named entity recognition","ner"],
  ["上下文窗口","context window","context length","上下文长度"],
  ["词嵌入","word embedding","word embeddings","词向量"],
  ["分词器","tokenizer","tokeniser"],["指令微调","instruction tuning","instruction fine tuning"],
  ["低秩适配","low rank adaptation","lora","低秩自适应"],
  ["微调","fine tuning","finetuning"],["模型量化","model quantization","模型量化压缩"],
  ["模型剪枝","model pruning","网络剪枝"],["提示学习","prompt learning"],
  ["目标检测","object detection","物体检测"],["语义分割","semantic segmentation"],
  ["实例分割","instance segmentation"],["图像分类","image classification"],
  ["图像检索","image retrieval"],["图像去噪","image denoising"],["超分辨率","super resolution","超分辨"],
  ["特征提取","feature extraction"],["特征融合","feature fusion"],["特征选择","feature selection"],
  ["随机森林","random forest","random forests"],["支持向量机","support vector machine","support vector machines","svm"],
  ["决策树","decision tree","decision trees"],["逻辑回归","logistic regression"],
  ["线性回归","linear regression"],["梯度提升","gradient boosting"],
  ["主成分分析","principal component analysis","pca"],["最近邻","nearest neighbor","nearest neighbour","nearest neighbors"],
  ["聚类","clustering"],["异常检测","anomaly detection","离群点检测"],
  ["推荐系统","recommender system","recommendation system","recommender systems"],
  ["学习率","learning rate","学习速率"],["批大小","batch size","批量大小","批次大小","小批量大小"],
  ["梯度下降","gradient descent"],["梯度裁剪","gradient clipping","梯度截断"],
  ["权重衰减","weight decay"],["动量","momentum"],["损失函数","loss function","损失函式"],
  ["交叉熵","cross entropy"],["反向传播","backpropagation","back propagation"],
  ["早停","early stopping","提前停止"],["随机种子","random seed","random seeds"],
  ["数据增强","data augmentation","数据扩增"],["批归一化","batch normalization","批量归一化"],
  ["正则化","regularization","regularisation"],["超参数","hyperparameter","hyperparameters"],
  ["过拟合","overfitting"],["消融实验","ablation study","ablation studies","ablation experiment","ablation experiments","消融研究","消融分析"],
  ["交叉验证","cross validation"],["验证集","validation set"],["测试集","test set"],
  ["精确率","precision","查准率","精准率"],["准确率","accuracy","正确率","分类准确率","准确度"],
  ["召回率","recall","查全率","召回"],["F1 分数","f1 score","f1","f1值","f1分数","f1 得分","f1得分"],
  ["均方根误差","root mean squared error","root mean square error","rmse"],
  ["均方误差","mean squared error","mean square error","mse"],["平均绝对误差","mean absolute error","mae"],
  ["置信区间","confidence interval","confidence intervals"],["标准差","standard deviation"],
  ["假阳性率","false positive rate","误报率"],["混淆矩阵","confusion matrix"],
  ["回归测试","regression testing"],["代码覆盖率","code coverage"],
  ["单元测试","unit test","unit tests","unit testing"],["静态分析","static analysis"],
  ["程序修复","program repair"],["代码生成","code generation"]
 ];
 const aliases=new Map();
 for(const [i,row] of glossary.entries())for(const w of row)aliases.set(w.toLowerCase(),i);
 const phrase=[...aliases.keys()].sort((a,b)=>b.length-a.length);
 const chinese=phrase.filter(s=>/\p{Script=Han}/u.test(s));
 const latin=phrase.filter(s=>!chinese.includes(s));
 const join=words=>words.map(s=>s.replaceAll(" ","[ -]+")).join("|");
 const conceptRE=new RegExp("(?<![a-z0-9])(?:"+join(latin)+")(?![a-z0-9])|"+join(chinese),"giu");
 const stop=new Set(("a an the of we our us and or in on to its for it of be are was were will from by across this that their these those which using used between into when during while with without methods method proposed proposes propose paper work papers approach approaches algorithm algorithms model models network networks learning machine deep data datasets dataset samples sampling training trained train test tests tested experimental experiments experiment results result show shows shown demonstrate demonstrates evaluation evaluate evaluated evaluates performance system systems efficient analysis improved improves improve improvement compared comparison compare baseline different several significant significantly than existing other previous outperforms outperform achieve achieved achieves higher lower best more less multiple standard new also these two three four five table tables figure figures section fig eq equation version description source references citation report reports reported found known can could been such have has each under settings study based studies all well same large small number average better task tasks abstract introduction conclusion conclusions research variables values score scores doi arxiv http https www com chinese english token tokens millisecond milliseconds seconds percent ratio points").split(" "));
 const weak=new Set(["测试集","验证集","准确率","损失函数","神经网络","召回率","精确率","大语言模型"]);
 const timePowers=new Map();
 for(const [power,units] of [
  [3,"s sec secs second seconds 秒"],[0,"ms millisecond milliseconds 毫秒"],
  [-3,"us μs microsecond microseconds 微秒"],[-6,"ns nanosecond nanoseconds 纳秒"]
 ])for(const u of units.split(" "))timePowers.set(u,power);
 // String scaling keeps the last stated digit. Durations are expressed in ms.
 function scale(s,shift=0){
  const sign=s.startsWith("-")?"-":"";
  const [mantissa,e="0"]=s.replace(/^[+-]/,"").split(/e/i);
  const [whole,part=""]=mantissa.replaceAll(",","").split(".");
  const digits=whole+part,pos=whole.length+Number(e)+shift;
  const scaled=pos<=0?"0."+"0".repeat(-pos)+digits:
    pos>=digits.length?digits.padEnd(pos,"0"):digits.slice(0,pos)+"."+digits.slice(pos);
  const [left,right=""]=scaled.split(".");
  const frac=right.replace(/0+$/,""),n=(left.replace(/^0+(?=\d)/,"")||"0")+(frac?"."+frac:"");
  return n==="0"?"0":sign+n
 }
 const numberRE=/(?<![a-z0-9_./+-])([+-]?(?:\d{1,3}(?:,\d{3}){1,4}|\d{1,15})(?:\.\d{1,12})?(?:e[+-]?\d{1,2})?|[+-]?\.\d{1,12})(?:\s*(milliseconds?|microseconds?|nanoseconds?|seconds?|secs?|[mnμu]?s|毫秒|微秒|纳秒|秒|%|倍|[kmgt]i?b|[kmgt]?hz|db|fps|px|瓦|w|分钟|minutes?))?(?![a-z0-9_%])/giu;
 function number(raw,unit=""){
  const u=unit.toLowerCase(),time=timePowers.get(u);
  if(time!==undefined)return scale(raw,time)+" ms";
  if(u&&u!=="%"){
   const suffix=u==="分钟"||/^minutes?$/.test(u)?"min":u==="瓦"?"w":/[kmgt]i?b/i.test(u)?unit:u;
   return scale(raw)+" "+suffix
  }
  const n=scale(raw);
  if(!u&&/^(?:19\d\d|20\d\d|\d)$/.test(n))return null;
  if(u==="%")return n+"%";
  // Only fractional magnitudes are eligible for the optional % bridge.
  return n
 }
 // Preserve UTF-16 positions for original-text highlights. Only mark spans
 // we can locate without changing the length of the source.
 function quantities(text){
  const mask=s=>" ".repeat(s.length);
  const s=text.replace(/[０-９．％＋－]/g,c=>c.normalize("NFKC")).replace(/[‐‑‒–—−]/gu,"-")
   .replace(/\b10\.\d{4,9}\/[a-z0-9._;()/:+-]+|\barxiv\s*:\s*\d{4}\.\d{4,5}(?:v\d+)?|https?:\/\/[^\s，。；]+|\[\d+(?:\s*[,-]\s*\d+)*\]/giu,mask);
  const out=[];
  for(const m of s.matchAll(numberRE)){
   const label=number(m[1],m[2]);
   if(label!==null)out.push({start:m.index,end:m.index+m[0].length,raw:text.slice(m.index,m.index+m[0].length),label})
  }
  return out
 }
 function clean(text){
  return text.normalize("NFKC").replace(/[‐‑‒–—−]/gu,"-").replace(/\s+/gu," ").trim()
 }
 function bibliography(text){
  const led=/^(?:\[\d{1,4}\]|\d{1,4}[.)]\s|参考文献|references?\b)/i.test(text);
  const year=/(?:19|20)\d{2}/.test(text),doi=/(?:\b10\.\d{4,9}\/|arxiv[:.])/i.test(text);
  const publication=/(?:\b(?:vol\.?|pp\.?|proceedings|conference|journal|transactions|press|publisher)\b|学报|期刊|出版社|[JMC]\])/i.test(text);
  const author=/^(?:[A-Z]\.\s+|[A-Z][\p{L}'-]+,\s*[A-Z]\.|[\u3400-\u9fff]{2,4}[,、][\u3400-\u9fff]{2,4})/u.test(text);
  const dated=/^.{1,100}\((?:19|20)\d{2}[a-z]?\)\./i.test(text);
  return (led&&(doi||year||publication))||(year&&publication&&doi)||
   (author&&(year||doi||publication))||(dated&&doi)
 }
 function template(text){
  return /^(?:the authors? (?:declare|report|have no)|(?:this|our) (?:work|research|study|project) (?:is|was|has been) (?:funded|supported)|all rights reserved|published under (?:a |the )?creative commons|作者声明|全体作者声明|本文作者声明|本研究(?:受到|得到|获得).{0,80}资助)/i.test(text)
 }
 const kinds=["concepts","numbers","terms","identifiers"];
 function extract(raw){
  const map=new Map();
  function add(key,kind,label,weight){
   if(!map.has(key))map.set(key,{kind,label,weight})
  }
  let s=clean(raw);
  if(bibliography(s)||template(s))return map;
  s=s.replace(/\b10\.\d{4,9}\/[a-z0-9._;()/:+-]+/gi,m=>{
   let doi=m.toLowerCase().replace(/[.;:,]+$/,"");
   if(doi.endsWith(")")&&doi.split(")").length>doi.split("(").length)doi=doi.slice(0,-1);
   if(/[a-z0-9]$/i.test(doi)||doi.endsWith(")"))add("i"+doi,3,doi,1.9);
   return " "
  }).replace(/\barxiv(?:\s*:\s*|\.org\/(?:abs|pdf)\/)(\d{4}\.\d{4,5})(?:v\d+)?/gi,(_,id)=>{
   add("r"+id,3,"arXiv:"+id,1.9);return " "
  }).replace(/(?:https?:\/\/)?(?:www\.)?(github\.com|huggingface\.co)\/([a-z0-9_.-]+\/[a-z0-9_.-]+)[^\s，。；]*/gi,(_,host,path)=>{
   const key=host.toLowerCase()+"/"+path.replace(/[.]+$/,"").replace(/\.git$/i,"");
   add("u"+(key.startsWith("github.")?key.toLowerCase():key),3,key,1.9);return " "
  }).replace(/https?:\/\/[^\s，。；]+|\[\d+(?:\s*[,-]\s*\d+)*\]/giu," ");
  s=s.replace(conceptRE,m=>{
   const i=aliases.get(m.toLowerCase().replace(/[ -]+/g," "));
   if(i!==undefined){
    const [cn,en]=glossary[i];add("c"+i,0,cn+" / "+en,weak.has(cn)?1.15:2.65)
   }
   return " "
  });
  s=s.replace(numberRE,(_,x,u)=>{
   const n=number(x,u);
   if(n!==null){
    const key=n.endsWith("%")?"p"+scale(n.slice(0,-1),-2):/^-?0\./.test(n)?"p"+n:"n"+n;
    add(key,1,n,1.9)
   }
   return " "
  });
  const words=s.match(/[a-z][a-z0-9]*(?:[._-][a-z0-9]+)*/gi)||[];
  for(const w of words){
   const key=w.toLowerCase();
   if(stop.has(key)||w.length<3||w.length>60)continue;
   const named=/\d|[_.-]|[a-z][A-Z]|^[A-Z]{3,}/.test(w);
   if(!named&&w.length<5)continue;
   add("w"+key,2,w,named?2.45:1.05)
  }
  // A few distinct Chinese character sequences support same-language search.
  // Repeated four-character sequences are counted once per passage.
  const prose=s.replace(/(?:实验结果表明|实验结果显示|我们提出|本文提出|本文使用|所提出的|提出了一种|研究表明|在多个数据集上|优于现有方法|有效性|现有方法|实验结果|实验表明|数据集|模型|学习方法|性能|显著提升|用于|可以|我们的)/g," ");
  let count=0;
  for(const run of prose.match(/[\u3400-\u9fff]{4,}/g)||[]){
   for(let i=0;i+4<=run.length;i++){
    const token=run.slice(i,i+4);
    if(!map.has("z"+token)){
     add("z"+token,2,token,.55);
     if(++count>=96)return map
    }
   }
  }
  return map
 }
 function validate(list,side){
  if(!Array.isArray(list)||!list.length||list.length>limits.paragraphs)throw Error(side+" 侧需有 1 至 "+limits.paragraphs+" 段。");
  for(let i=0;i<list.length;i++){
   if(typeof list[i]!=="string"||list[i].length>limits.characters||!list[i].trim())
    throw Error(side+" 侧第 "+(i+1)+" 段为空或超过 "+limits.characters+" 字符。")
  }
 }
 function index(rows){
  const postings=new Map();
  for(const [i,row] of rows.entries())for(const key of row.keys()){
   let ids=postings.get(key);
   if(!ids){ids=[];postings.set(key,ids)}
   ids.push({i,weight:row.get(key).weight})
  }
  return postings
 }
 function rarity(count,n){
  if(count<2||n<4)return 1;
  if(count/n>(n>=12 ? .4 : .55))return 0;
  return Math.max(.45,Math.log((n+1)/count)/Math.log(n+1))
 }
 // Separate evidence gates prevent a shared DOI, table of numbers, model
 // name or boilerplate passage from acting as a decision on its own.
 function record(row,kind,weight,rarity){
  row.mass+=rarity*weight;
  switch(kind){
   case 0:row.concepts++;if(weight>2)row.specific++;break;
   case 1:row.numbers++;break;
   case 2:if(weight<1)row.han++;else{row.words++;if(weight>2)row.named++}break;
   case 3:row.ids++;break
  }
 }
 function rank({concepts,specific,numbers,words,named,han,ids,mass},total){
  const coverage=2*mass/total;
  const structured=specific>=3||(concepts>=2&&numbers>=2)||
   (concepts>=2&&specific+named>0&&numbers+named+ids>0)||
   (concepts>0&&named>0&&numbers+ids>0)||
   (named>0&&numbers>=2);
  const prose=(words>=5||han>=11||concepts>0&&(words>=3||han>=6))&&coverage>=.25;
  if(mass<4.8||(!structured&&!prose))return 0;
  const breadth=[concepts,numbers,words+han,ids].filter(Boolean).length;
  return Math.min(1,.5*Math.min(1,mass/16)+.36*coverage+.14*Math.min(1,breadth/3))
 }
 function unmatched(row,other){
  const out=[];
  for(const [key,item] of row)if(item.kind===1&&!other.has(key)&&out.length<12)out.push(item.label);
  return out
 }
 function pair(a,b,score,x,y,weights,left,right){
  const row={a,b,score,concepts:[],numbers:[],terms:[],identifiers:[],
   onlyLeftNumbers:unmatched(x,y),onlyRightNumbers:unmatched(y,x)};
  for(const [key,item] of x){
   if(!weights.get(key)||!y.has(key))continue;
   const list=row[kinds[item.kind]];
   const last=list.at(-1);
   if(key[0]==="z"&&last&&last.length<50&&last.slice(-3)===item.label.slice(0,3)){
    const joined=last+item.label[3];
    if(left.includes(joined)&&right.includes(joined)){
     list[list.length-1]=joined;continue
    }
   }
   if(list.length<12)list.push(item.kind===1&&y.get(key).label.endsWith("%")?y.get(key).label:item.label)
  }
  return row
 }
 function compare(left,right){
  validate(left,"A");validate(right,"B");
  const L=left.map(extract),R=right.map(extract);
  const l=index(L),r=index(R),weights=new Map();
  function total(row){
   let sum=0;
   for(const [key,f] of row){
    if(!weights.has(key))weights.set(key,Math.min(
     rarity(l.get(key)?.length||0,L.length),rarity(r.get(key)?.length||0,R.length)));
    sum+=weights.get(key)*f.weight
   }
   return sum
  }
  const leftTotals=L.map(total),rightTotals=R.map(total);
  const pairs=[];
  for(const [a,x] of L.entries()){
   // Accumulate statistics first. Materialise strings only for the final rows.
   const byRight=[];
   for(const [key,f] of x){
    const common=r.get(key),w=weights.get(key);
    if(!common||!w)continue;
    for(const posting of common){
     const b=posting.i;
     const shared=byRight[b]??={concepts:0,specific:0,numbers:0,words:0,named:0,han:0,ids:0,mass:0};
     // Capitalization may differ across languages. Use the weaker weight.
     const weight=Math.min(f.weight,posting.weight);
     record(shared,f.kind,weight,w)
    }
   }
   const candidates=[];
   byRight.forEach((stats,b)=>{
    const score=rank(stats,leftTotals[a]+rightTotals[b]);
    if(score)candidates.push({b,score})
   });
   candidates.sort((x,y)=>y.score-x.score||x.b-y.b);
   for(const c of candidates.slice(0,limits.perLeft))
    pairs.push(pair(a,c.b,Math.round(c.score*1e5)/1e5,x,R[c.b],weights,left[a],right[c.b]))
  }
  pairs.sort((x,y)=>y.score-x.score||x.a-y.a||x.b-y.b);
  return {method:"parallel-match/1",pairs}
 }
 return Object.freeze({compare,demo,limits,quantities})
})();
if(typeof module!=="undefined"&&module.exports)module.exports=ParallelMatch;
