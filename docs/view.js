"use strict";

const words = {
  fixed:["Try fixed English predictions on two versions of the test labels →","用已公开的英语预测比较两版参考标注 →"],
  lab:["Paper checks · Interactive study","论文复算 · 交互研究"],
  method:["Method","研究方法"], task:["Named entities","命名实体识别"],
  title:["How many label edits can change a ranking?","换几句标注，排名就可能反转？"],
  intro:["In the Dutch test set, 39 sentences changed between two versions. Switch their labels and see which F1 rankings are possible if each system keeps its predictions fixed.",
    "荷语测试集有 39 句的标注发生了变化。保留每个系统的预测，只切换整句标注，看看汇总 F1 的排名可能怎样改变。"],
  choose:["Set a sentence budget","选择换标句数"], upto:["At most","最多"], exact:["Exactly","恰好"],
  sentences:["sentences","句"], separate:["Pairs that can reverse","分别可能反转的对数"],
  joint:["Most reversals together","同时反转的最大对数"], ties:["Pairs that can tie","可能精确打平的对数"],
  limit:["45 pairs across 10 rows. Original predictions are unavailable. Each example is one possible outcome under the published scores.",
    "10 行共 45 对。原始预测缺失，图中展示与已发表分数相容的一种假设结果。"],
  witness:["One ranking with the most reversals","同时反转最多的一种排名"],
  original:["Old · F1 (%)","旧标注 · F1 (%)"], revised:["Possible · F1 (%)","可能结果 · F1 (%)"],
  first:["First possible reversal by pair","每对排名最早何时能反转"],
  select:["Choose a pair to inspect its first strict reversal. Each bar counts sentences. These examples can use different subsets and predictions.",
    "选一对查看严格反转的最小例子。横条长度表示句数。各对可以使用不同的句子组合和假设预测。"],
  jump:["Set this budget above","用这个句数查看全局排名"],
  replay:["Check the inputs and replay offline","核对输入并离线复算"],
  constraints:["Rows follow the organizer’s table. Ten of twelve have unique counts under the four-class and pooled rounding constraints. Rows 3 and 12 have no solution under these assumptions. We leave their 21 comparisons open.",
    "编号来自主办方原表。按四类分数与汇总分数的舍入约束，12 行中 10 行有唯一计数解。第 3、12 行在这组假设下无解，涉及的 21 对不作判断。"],
  how:["The browser checks 2,242 combinations of cost, removed spans and added spans. F1 is twice the hit count divided by predictions plus gold entities. Calculations use integers. Displayed scores are rounded. No text or predictions are loaded.",
    "浏览器检查 2,242 组句数、移除实体数和新增实体数。F1 等于两倍命中数除以预测数与标注实体数之和。比较用整数，只在显示时舍入。页面无需加载语料或系统预测。"],
  command:["From the repository with Python 3.10 or newer, run","在源码根目录用 Python 3.10 或更新版本运行"],
  table:["Table 1 · original scores","表 1 · 原始分数"], local:["Runs in this browser · Numerical data only","浏览器本机计算 · 仅含数值"]
};

const $ = id => document.getElementById(id);
const data = calculate();
const all = data.upto.at(-1);
const thresholds = [...all.flips.entries()];
const params = new URLSearchParams(location.hash.slice(1));
let zh = params.get("lang") === "zh" || location.hash === "#zh" ||
  (!params.has("lang") && location.hash !== "#en" && navigator.language.startsWith("zh"));
let mode = params.get("mode") === "exact" ? "exact" : "upto";
let selected = all.flips.has(params.get("pair")) ? params.get("pair") : "4/5";
if (params.has("k") && /^\d{1,2}$/.test(params.get("k"))) $("k").value = params.get("k");
const t = (en, cn) => zh ? cn : en;
const row = id => study.rows.find(x => x[0] === id);
const score = (h, d, digits=3) => (200*h/d).toFixed(digits);
const set = (id, value) => { $(id).textContent = value; };
const label = id => "#" + String(id).padStart(2, "0");

function remember() {
  const args = new URLSearchParams({lang:zh?"zh":"en", mode, k:$("k").value, pair:selected});
  history.replaceState(null, "", "#" + args);
}

// Swap disjoint neighbours in rounds so that a three-way reversal
// appears as three distinct crossings, even on a narrow screen.
function stages(order) {
  const target = order.map(([id]) => id);
  const steps = [study.rows.map(([id]) => id)];
  while (true) {
    const next = [...steps.at(-1)];
    let changed = false;
    for (let i=1; i<next.length; i++) {
      if (target.indexOf(next[i-1]) > target.indexOf(next[i])) {
        [next[i-1], next[i]] = [next[i], next[i-1]];
        changed = true;
        i++;
      }
    }
    if (!changed) return steps.length === 1 ? [next,next] : steps;
    steps.push(next);
  }
}

function draw(s) {
  let cells = "", lines = "";
  const steps = stages(s.order);
  const dx = 100 / (steps.length - 1);
  const y = index => 5 + 10 * index;
  for (const [i, [id,h,n]] of study.rows.entries()) {
    let pos = i;
    let path = "M0 " + y(i);
    for (const positions of steps.slice(1)) {
      const next = positions.indexOf(id);
      const diff = y(next) - y(pos);
      path += " c" + dx*.42 + " 0 " + dx*.58 + " " + diff + " " + dx + " " + diff;
      pos = next;
    }
    const moved = steps.some(step => step[i] !== id);
    lines += '<path class="' + (moved ? "changed" : "") + '" d="' + path + '"/>';
    const [other, hits] = s.order[i];
    const shift = study.rows.findIndex(x => x[0] === other) - i;
    const arrow = shift > 0 ? "↑" + shift : shift < 0 ? "↓" + (-shift) : "·";
    cells += '<div class="cell"><b>' + label(id) + '</b>' + score(h,study.gold+n) + '</div>' +
      '<div class="cell ' + (shift ? "changed" : "") + '">' + score(hits,s.gold+row(other)[2]) +
      '<b>' + arrow + ' ' + label(other) + '</b></div>';
  }
  $("plot").innerHTML = cells + '<svg aria-hidden="true" viewBox="0 0 100 100" preserveAspectRatio="none">' + lines + '</svg>';
  set("details", t("Shared edits across all rows · " + s.k + " sentences, " + s.r + " spans removed, " + s.a +
    " added. Each crossing reverses one pair.", "各行共用同一组 " + s.k + " 句，移除 " + s.r + " 个实体，新增 " + s.a + " 个。每两条线交叉一次代表一对排名反转。"));
}

function update() {
  const k = +$("k").value;
  const result = data[mode][k];
  set("value", k);
  set("pairs", result.flips.size);
  set("ties", result.ties.size);
  set("maximum", result.best.maximum);
  for (const name of ["exact","upto"]) $(name).setAttribute("aria-pressed", name === mode);
  for (const btn of $("presets").children) btn.setAttribute("aria-pressed", +btn.textContent === k);
  draw(result.best);
  remember();
}

function inspect() {
  const {scenario:s, hits} = all.flips.get(selected);
  const ids = selected.split("/").map(Number);
  for (const btn of $("bars").children) btn.setAttribute("aria-pressed", btn.dataset.key === selected);
  set("which", t("Rows ", "原表第 ") + ids.join(" / ") + t("", " 行"));
  set("case", t("At " + s.k + " sentences, remove " + s.r + " spans and add " + s.a +
    ". Take the lowest feasible hits for the earlier row and the highest for the next.",
    "换 " + s.k + " 句，移除 " + s.r + " 个实体，新增 " + s.a + " 个。原排名靠前的一行取最低可行命中数，另一行取最高值。"));
  $("math").replaceChildren(...ids.map((id,i) => {
    const line = document.createElement("div");
    const d = s.gold + row(id)[2];
    line.textContent = label(id) + "  " + 2*hits[i] + "/" + d + " = " + score(hits[i],d,5) + "%";
    return line;
  }));
  const tie = all.ties.get(selected);
  set("tie", tie ? t("An exact tie is possible only at 31 or 32 sentences. Both scores can be 46/63.",
    "恰好替换 31 或 32 句时才有可能精确打平。两者的 F1 都能取到 46/63。") :
    t("There is no exact tie for this pair at any budget.", "这两行在任何句数下均无法精确打平。"));
  remember();
}

function render() {
  $("fixed").href = "fixed.html" + t("#en","#zh");
  document.documentElement.lang = t("en","zh-CN");
  document.title = "BylineScope · " + t(...words.title);
  for (const item of document.querySelectorAll("[data-t]")) item.textContent = t(...words[item.dataset.t]);
  $("language").lang = t("zh","en");
  set("language", t("中文","English"));
  $("bars").replaceChildren(...thresholds.map(([key,{scenario:s}]) => {
    const btn = document.createElement("button");
    btn.className = "bar";
    btn.dataset.key = key;
    btn.innerHTML = "<span>" + key + '</span><i><em style="width:' + (100*s.k/39) + '%"></em></i><span>' + s.k + "</span>";
    btn.setAttribute("aria-label", t("Rows " + key + ", " + s.k + " sentences", "第 " + key + " 行，" + s.k + " 句"));
    btn.onclick = () => { selected = key; inspect(); };
    return btn;
  }));
  update();
  inspect();
}

for (const k of [0,5,24,31,35,39]) {
  const btn = document.createElement("button");
  btn.textContent = k;
  btn.onclick = () => { $("k").value = k; update(); };
  $("presets").append(btn);
}
$("language").onclick = () => { zh = !zh; render(); };
$("k").oninput = update;
for (const name of ["exact","upto"]) $(name).onclick = () => { mode = name; update(); };
$("show").onclick = () => {
  $("k").value = all.flips.get(selected).scenario.k;
  update();
  $("k").focus({preventScroll:true});
  document.querySelector(".instrument").scrollIntoView({block:"start"});
};
render();
