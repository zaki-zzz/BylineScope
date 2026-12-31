'use strict';
const $ = id => document.getElementById(id);
const core = [2,9,6,12,11,1,7];
const idText = i => String(i).padStart(2, '0');
let zh = location.hash === '#zh';
const T = (a,b) => zh ? b : a;
let chosen = new Set(core.slice(1));
let page = -1;
const panels = [];
for (let mask=0;mask<4096;mask++) {
  const selection = target.filter(x=>mask & (1<<(x-1)));
  if (selection.length===6) panels.push(selection);
}
function set(id,a,b){$(id).textContent=T(a,b)}
function change(sequence) {chosen=new Set(sequence);draw()}
function ids(id,order) {
  $(id).replaceChildren(...order.map(i=>{
    const span=document.createElement('span');
    span.textContent=idText(i);
    span.className=chosen.has(i)?'chosen':'omit';
    return span;
  }));
}
for(const id of target) {
  const b=document.createElement('button');
  b.type='button'; b.className='file'; b.dataset.file=String(id);
  b.textContent=idText(id);
  b.onclick=()=>{if(chosen.has(id)) chosen.delete(id); else chosen.add(id);draw()};
  $('files').append(b);
}
function draw() {
  const i=$('case').selectedIndex;
  const current=records[i];
  document.documentElement.lang=zh?'zh':'en';
  document.title=T('BylineScope · 924 panels','BylineScope · 924 个子榜');
  set('header','Named entity recognition  /  CoNLL-2003','命名实体识别  /  CoNLL-2003');
  set('language','中文','English');
  set('title','Can 924 checks miss one impossible ranking?','924 次检查都通过，整张排名就可行吗？');
  set('sub','Keep the 12 predictions fixed. Choose one label version per sentence. Start with the default six, then add file 02.','固定 12 份预测，每句选一个标注版本。先看默认选中的六份，再加上 02 号。');
  set('rule','Reference labels','参考标注');
  const choices=zh?['原版起点 · 固定 5,648 个实体','原版起点 · 允许实体数改变','新版起点 · 固定 5,702 个实体','新版起点 · 允许实体数改变']:['Original · keep 5,648 entities','Original · allow count to vary','Revised · keep 5,702 entities','Revised · allow count to vary'];
  Array.from($('case').options).forEach((o,j)=>{o.textContent=choices[j];o.value=String(j)});
  set('choose','Select files in the target order','按目标排名选择文件');
  $('count').textContent=chosen.size+' / 12';
  Array.from($('files').children).forEach(b=>{
    const x=Number(b.dataset.file);
    b.setAttribute('aria-pressed',String(chosen.has(x)));
    b.setAttribute('aria-label',T('File ','文件 ')+idText(x));
  });
  const plus=!chosen.has(2);
  set('toggle',plus?'Add 02':'Remove 02',plus?'加入 02':'移除 02');
  set('first','Reset six','重置为初始六份');
  set('all','Select all','选择全部');
  set('next','Next group of six','下一组六份');
  set('status','Minimum sentence edits','最少需要修改的句子');
  set('wanted','Target among selected files','选中文件的目标顺序');
  ids('selection',target.filter(x=>chosen.has(x)));
  const hit=solve(i,chosen);
  const empty=chosen.size<2;
  $('cost').classList.toggle('stop',!empty&&!hit);
  $('reference').hidden=empty||!hit;
  if(empty) {
    set('cost','Select at least two files','至少选择两份文件');
    set('explain','A comparison needs two files. Use Reset six to return to the example.','比较至少需要两份文件。点击“重置为初始六份”可回到示例。');
  } else if (hit) {
    const [cost,order,row]=hit;
    set('cost',cost+' edit'+(cost===1?'':'s')+' · feasible',cost+' 句 · 可达');
    set('actual','One full ranking · certificate '+row,'一种可行的完整排名 · 证书第 '+row+' 行');
    ids('full',order);
    if(chosen.size===12) set('explain','Every file is included. One revision produces the entire target order.','全部文件都已选中。一份共同改法能实现完整的目标顺序。');
    else set('explain','Read the solid boxes in order. The dashed files are outside this check. Another subset may need different edits.','按顺序读实线框。虚线框中的文件不参与本次检查。换一个小组，可能就要换一份改法。');
  } else {
    set('cost','Impossible','不可达');
    set('explain','All seven files that can change places are present. At the original entity count the ranking needs at least 496 weighted units. At most 495 are available.','能改变相对顺序的七份文件已经全部选中。固定原版实体总数时，这个顺序至少需要 496 个加权单位，最多只能取得 495 个。');
  }
  set('other','What if we check every group?','如果检查同一规模的所有小组呢？');
  set('axis','Largest minimum edit count for each group size. The bound stays fixed from k=7 to 12.','每组各自选最省的改法，再取同规模小组中的最大值。7 至 12 份的结果相同。');
  const make=x=>document.createElement(x);
  $('bars').replaceChildren(...current.bounds.map((v,j)=>{
    const k=j+2,r=make('div'),name=make('span'),track=make('i'),bar=make('b'),value=make('em');
    r.className='bar'+(chosen.size===k?' selected':'');
    name.textContent='k='+k;
    if(v===null)bar.className='na';else bar.style.width=(100*v/49)+'%';
    value.textContent=v===null?T('No fit','无解'):String(v);
    track.append(bar);r.append(name,track,value);return r
  }));
  set('fact',i===0?'Each group of six fits in 49 edits or fewer. One group of seven has no solution.':'With six files the bound is '+current.bounds[4]+'. The full order takes '+current.bounds[5]+' edits.',i===0?'924 个六份小组各自最多需要 49 句。至少有一个七份小组无解。':'六份下界为 '+current.bounds[4]+' 句，完整排名需要 '+current.bounds[5]+' 句。');
  set('whyTitle','Why the original fixed-size order fails','为什么固定原版实体数时无解？');
  $('proof').textContent='2×(−3) + 18×(−1) + 19×28 + 12×(−1) = 496 > 495';
  set('reason','The target imposes four bounds on changes in hit differences for 02/09, 06/12, 11/01 and 01/07. Weight those bounds and subtract 12 times the change in reference size, which must be zero. Even taking every positive sentence contribution gives at most 495.','目标顺序对 02/09、06/12、11/01 和 01/07 的命中数差变化给出四个下界。将下界加权相加，再减去参考实体总数变化的 12 倍，该变化必须为零。把每一句的正贡献全部取出也只有 495。');
  set('scope','Hypothetical whole-sentence substitutions across 186 differing sentences. Ties retain the starting order. Files 11 and 12 contain overlapping spans. This page queries the verified costs offline. The linked Python code checks the underlying proofs.','仅允许在 186 个标注有差异的句子中按整句替换。平局保留起点顺序。11 和 12 号包含重叠实体。网页在本地查询已核验的成本表，链接中的 Python 代码可复核底层证明。');
  set('source','Local data · '+current.rows.length+' feasible orders / 246 candidates','本地数据 · '+current.rows.length+' 种可达排名 / 246 种候选排名');
  set('doc','Study ↗','研究说明 ↗');set('code','Proof checker ↗','核验代码 ↗');
  $('doc').hash=zh?'中文':'';
}
window.addEventListener('hashchange',()=>{
  zh=location.hash==='#zh';
  draw();
});
$('language').onclick=()=>{
  history.replaceState(null,'',zh?'#en':'#zh');
  zh=!zh;
  draw();
};
$('case').onchange=draw;
$('first').onclick=()=>{page=-1;$('case').selectedIndex=0;change(core.slice(1))};
$('all').onclick=()=>change(target);
$('next').onclick=()=>{page=(page+1)%panels.length;change(panels[page])};
$('toggle').onclick=()=>$('files').querySelector('[data-file="2"]').click();
draw();
