"use strict";
// One column per source, directed branches to its neighbors. All text comes from
// the index or fixed labels; the view never opens files or reads reviewers' notes.
const EvidenceView = (() => {
 const pageSize = 6;
 function el(tag, cls = "", text = "") {
  const n = document.createElement(tag);
  if (cls) n.className = cls;
  if (text) n.textContent = text;
  return n;
 }
 function button(cls, text, click) {
  const b = el("button", cls, text);
  b.type = "button";
  b.addEventListener("click", click);
  return b;
 }
 const fold = value => String(value ?? "").normalize("NFKC").toLowerCase();

 function render(host, model, lang, selectItem) {
  const en = lang === "en";
  const t = (zh, english) => en ? english : zh;
  const layers = {
   all:t("全部","All"), fact:t("记录事实","Facts"),
   difference:t("确定性差异","Discrepancies"), lead:t("待核线索","Review leads")
  };
  const kinds = {
   person:t("档案","Profile"), paper:t("论文","Paper"), notice:t("通告","Notice"),
   attachment:t("材料","Attachment"), measure:t("测量","Measure"), candidate:t("候选","Candidate")
  };
  const relations = {
   authored:t("署名","Listed on"), byline:t("署名记录","Byline"),
   updated:t("出版更新","Publication update"), metric:t("数值检查","Metric check"),
   similarity:t("相似候选","Possible match"), source:t("来源","Source"),
   unresolved:t("待确认","Unresolved"), conflict:t("标识冲突","Identifier conflict")
  };
  const omissions = {
   opaque:t("未索引此格式","Format not indexed"),
   invalid:t("内容无法解析","Invalid content"),
   limit:t("超过索引上限","Index limit reached")
  };
  const sample = t("示例","Sample");
  const metrics = {
   exact:t("精确相等","Exact"), compatible:t("区间相容","Compatible"),
   boundary:t("边界相交","Boundary"), outside:t("区间不相交","Disjoint"),
   undefined:t("核对零分母","Check denominator"), skipped:t("口径不适用","Not applicable"),
   invalid:t("需核对输入","Check input")
  };
  const nodes = new Map(model.nodes.map(n => [n.id,n]));
  function describe(edge) {
   const metric = nodes.get(edge.to).kind==="measure";
   const relation = metric && edge.relation==="conflict"
    ? t("复算冲突","Result conflict") : relations[edge.relation];
   let detail = edge.detail;
   if (edge.relation==="byline" && detail) detail = t("署名人数 ","Names ")+detail;
   if (metric && Object.hasOwn(metrics,detail)) detail = t("复算","Replay")+" · "+metrics[detail];
   return {relation,detail};
  }
  const anchor = n => [kinds[n.kind], n.sample ? sample : ""].filter(Boolean).join(" · ");
  const nodeText = new Map(model.nodes.map(n => [n.id,fold([anchor(n), n.label, n.detail].join(" "))]));
  const counts = {all:model.edges.length,fact:0,difference:0,lead:0};
  const edges = model.edges.map(edge => {
   const item = model.items[edge.item];
   const {relation,detail} = describe(edge);
   counts[edge.layer]++;
   return {edge, text:fold([relation, detail, layers[edge.layer], edge.detail,
                          item.path, item.sha256, edge.pointer].join(" "))};
  });
  let layer = "all", focus = null, start = 0;
  const root = el("div","evMap"), toolbar = el("div","evTools");
  root.lang = t("zh-CN","en");
  root.setAttribute("role","region");
  root.setAttribute("aria-label",t("材料关系图","Evidence relationships"));
  const buttons = el("div","evFilters");
  buttons.setAttribute("role","group");
  buttons.setAttribute("aria-label",t("筛选关系","Filter connections"));
  for (const [key,caption] of Object.entries(layers)) {
   const b = button("evFilter","",() => {
    layer = key;
    start = 0;
    refresh();
   });
   b.dataset.layer = key;
   b.append(el("span","",caption),el("span","evNumber",String(counts[key])));
   buttons.append(b);
  }
  const search = el("input","evSearch");
  search.type = "search";
  search.maxLength = 200;
  search.placeholder = t("搜索标题、标识或位置","Find title, ID or location");
  search.setAttribute("aria-label",search.placeholder);
  search.addEventListener("input",() => {start=0;refresh()});
  toolbar.append(buttons,search);
  const caption = el("div","evCaption"), summary = el("span","evSummary");
  summary.setAttribute("role","status");
  const reset = button("evReset",t("重置筛选","Clear filters"),() => {
   layer = "all";
   focus = null;
   search.value = "";
   start = 0;
   refresh();
   search.focus();
  });
  caption.append(summary,reset);
  const selected = el("div","evSelected");
  const graph = el("div","evGraph"), pages = el("div","evPages");
  const prev = button("",t("← 上一页","← Previous"),() => page(-1));
  const next = button("",t("下一页 →","Next →"),() => page(1));
  const number = el("span","evNumber");
  pages.append(prev,number,next);
  root.append(toolbar,caption,selected,graph,pages);
  const skipped = model.items.map((item,i) => ({item,i})).filter(({item})=>item.status!=="indexed");
  if (skipped.length) {
   const panel = el("details","evOmitted");
   panel.append(el("summary","",t("未完整索引的材料","Items outside the full index")+" · "+skipped.length));
   for (const {item,i} of skipped) {
    const row = el("div","evOmission");
    row.append(sourceButton(i,false),el("span","",item.path),el("span","",omissions[item.status]));
    panel.append(row);
   }
   root.append(panel);
  }
  host.replaceChildren(root);
  refresh();

  function page(delta) {
   start += pageSize * delta;
   refresh();
   summary.tabIndex = -1;
   summary.focus();
  }
  function choose(id) {
   focus = focus===id ? null : id;
   start = 0;
   refresh();
   if (focus!==null) selected.querySelector("button").focus();
   else search.focus();
  }
  function sourceButton(index, edge) {
   const item = model.items[index];
   const label = t("材料","Item")+" #"+(index+1);
   const link = button("evJump",label+" →",()=>selectItem(index,edge?.pointer));
   if (edge) link.dataset.item = index;
   else link.dataset.omitted = index;
   link.setAttribute("aria-label",t("查看原文","View source")+" · "+label+" · "+item.path);
   link.title = item.path+"\nSHA-256 "+item.sha256;
   return link;
  }
  function endpoint(id) {
   const n = nodes.get(id);
   const b = button("evNode","",()=>choose(id));
   b.dataset.node = id;
   b.setAttribute("aria-pressed",String(focus===id));
   b.append(el("span","evKind",anchor(n)),el("bdi","evLabel",n.label));
   if (n.detail && n.detail!==n.label) b.append(el("bdi","evSub",n.detail));
   b.title = [n.label,n.detail].filter(Boolean).join("\n");
   return b;
  }
  function branch(e) {
   const {relation,detail} = describe(e);
   const row = el("div","evLink");
   row.dataset.edge = e.layer;
   const edge = el("div","evArrow"), line = el("span","evLine");
   line.setAttribute("aria-hidden","true");
   edge.append(el("span","evLayer",layers[e.layer]),line,el("span","evRelation",relation));
   const target = el("div","evTarget"), source = el("div","evSource");
   source.append(sourceButton(e.item,e),el("bdi","evPointer",e.pointer||"/"));
   if (detail) source.append(el("bdi","evEdgeText",detail));
   target.append(endpoint(e.to),source);
   row.append(edge,target);
   return row;
  }
  function refresh() {
   const term = fold(search.value.trim());
   const matches = edges.filter(({edge:e,text}) =>
    (layer==="all" || layer===e.layer) &&
    (focus===null || focus===e.from || focus===e.to) &&
    (!term || text.includes(term) || nodeText.get(e.from).includes(term) || nodeText.get(e.to).includes(term))
   );
   for (const b of buttons.children) b.setAttribute("aria-pressed",String(b.dataset.layer===layer));
   reset.hidden = !term && focus===null && layer==="all";
   selected.replaceChildren();
   selected.hidden = focus===null;
   if (focus!==null) {
    const n = nodes.get(focus);
    const info = el("div");
    info.append(el("span","evKind",anchor(n)),el("bdi","evLabel",n.label));
    if (n.detail) info.append(el("bdi","evSub",n.detail));
    selected.append(info,button("evReset",t("取消节点筛选","Clear node"),()=>choose(focus)));
   }
   const end = Math.min(matches.length,start+pageSize);
   const range = matches.length ? (start+1)+"–"+end+" / "+matches.length : "0";
   summary.textContent = t("关系 ","Connections ")+range+"  ·  "+
    t("选节点查看相邻关系，选材料回到原文。","Select a node to isolate its links or an item to inspect the source.");
   graph.replaceChildren();
   if (!matches.length) {
    graph.append(el("p","evEmpty",edges.length ?
     t("未匹配到关系。可清除筛选再查。","No matching links. Clear filters to see all connections.") :
     t("这份证据包没有可显示的关系。仍可逐项查看原始材料。","No indexed links in this bundle. Its original items remain available.")));
   }
   const groups = new Map();
   for (const {edge} of matches.slice(start,end)) {
    if (!groups.has(edge.from)) {
     const group = el("div","evGroup"), origin = el("div","evOrigin"), list = el("div","evBranches");
     origin.append(endpoint(edge.from));
     group.append(origin,list);
     graph.append(group);
     groups.set(edge.from,list);
    }
    groups.get(edge.from).append(branch(edge));
   }
   pages.hidden = matches.length<=pageSize;
   number.textContent = (1+start/pageSize)+" / "+Math.ceil(matches.length/pageSize);
   prev.disabled = start===0;
   next.disabled = end===matches.length;
  }
 }
 return Object.freeze({render});
})();
