"use strict";

const words = {
  lab:["Named entities · English", "英语命名实体识别"],
  previous:["Dutch study", "荷语研究"],
  title:["Can two sentences change the winner?", "只换两句标注，排名会反转吗？"],
  intro:["Two versions of the same English test set differ on 186 sentences. Keep both systems’ predictions fixed. Change the reference labels for the same sentences on both sides.",
    "同一份英语测试集有 186 句的标注发生变化。保留两套系统的公开预测，让它们用完全相同的句子和标注重新计分。"],
  choose:["Compare two output files", "选择两份预测文件"],
  one:["One sentence", "替换一句"], two:["Two sentences", "替换两句"],
  witness:["Replay a minimum reversal", "回放最少替换方案"],
  keep:["Keep 5,648 reference entities", "保持 5,648 个参考实体"],
  flips:["Strict reversals / eligible subsets", "严格反转数 / 符合条件的组合数"],
  reset:["Reset to 02 and 09", "还原 02 与 09 的示例"],
  rank:["Who leads? · F1 (%)", "谁的分数更高？ · F1 (%)"],
  population:["How many pairs can change order?", "有多少对可以交换名次？"],
  point:["Ten files with non-overlapping entities give 45 pairs. Ask whether the old order can reverse under each rule.",
    "先看 10 份实体不重叠的输出，共 45 对。换三种规则，看看有多少对能颠倒原先的顺序。"],
  full:["Replace all 186 sentences", "替换全部 186 句"],
  shared:["Any shared subset", "任意一组共同替换"],
  unpaired:["Separate subsets per system", "双方分别挑选替换句"],
  methods:["Only the middle rule checks every possible revision applied equally to both systems. Select a pair below to see the fewest sentences needed.",
    "中间一列穷尽双方使用同一版标注的情况。右列允许双方各挑不同的句子，放宽了条件。下方的数字给出反转至少需要的句数。"],
  more:["Sources, assumptions and exact counts", "来源、假设与精确复算"],
  limits:["The first and last columns use the two published reference sets. The middle shows either a minimum reversal or the worst case for the old leader at one or two edits. If checked, the entity-count filter applies only to that column. Counts describe possible edits, not their likelihood.",
    "左右两列来自两版公开参考标注。中间一列展示最少替换反例，或一两句限制下对原赢家最不利的一组。实体总数限制只作用于中间一列。组合数不代表实际发生概率。"],
  file:["Files 11 and 12 contain overlapping predictions. Their embedded references differ from the original in 26 sentences each. All 12 use the same two references here. Exact typed spans determine hits. Run the command from the repository for all 66 pairs.",
    "11、12 含重叠预测，各有 26 句自带标注与公共旧版不同。这里所有输出统一使用同两版标注。类型与边界都一致才算命中。可在仓库根目录复算全部 66 对。"],
  doc:["Method and file list", "方法与文件列表"],
  offline:["Local replay · Published predictions", "本地复算 · 使用公开预测"]
};
const id = name => document.getElementById(name);
const write = (key, value) => { id(key).textContent = value; };
const fmt = x => x.toLocaleString("en-US");
const tag = x => String(x).padStart(2, "0");
let zh = location.hash === "#zh" || (!location.hash && navigator.language.startsWith("zh"));
let cost = 2;
const t = (en, cn) => zh ? cn : en;
const buttons = [];
function element(type, text, cls="") {
  const node = document.createElement(type);
  node.className = cls;
  node.textContent = text;
  return node;
}

function stage(title, scores, result, left, right) {
  const box = element("div", "", "stage");
  box.append(element("h3", title), element("p", t("Gold ", "实体 ")+fmt(scores.gold)));
  const values = [[left, scores.x, result.p], [right, scores.y, result.q]];
  if (scores.delta * result.direction < 0) values.reverse();
  values.forEach(([k, hits, count], i) => {
    const changed = scores.delta < 0 && i === 0;
    const row = element("div", "", changed ? "slot switched" : "slot");
    row.append(element("span", tag(k)), element("b", (200*hits/(scores.gold+count)).toFixed(4)));
    box.append(row);
  });
  box.append(element("small", scores.delta ? t("Lead ", "领先 ")+tag(values[0][0]) : t("Tie", "平局")));
  return box;
}

function render() {
  document.documentElement.lang = zh ? "zh-CN" : "en";
  document.title = "BylineScope · " + words.title[Number(zh)];
  document.querySelectorAll("[data-t]").forEach(node => {
    node.textContent = words[node.dataset.t][Number(zh)];
  });
  write("language", t("中文", "English"));
  id("language").lang = t("zh", "en");
  id("previous").href = t("./#en", "./#zh");
  const key = id("pair").value;
  const [left, right] = key.split("/").map(Number);
  const result = compare(numbers, left, right, cost, id("keep").checked);
  const {total, example, original, revised} = result;
  const showing = cost === 0;
  const [least, tie] = numbers.minima[key];
  id("witness").disabled = least === null;
  id("witness").setAttribute("aria-pressed", String(showing));
  id("keep").disabled = showing;
  if (showing) write("cases", t("Sentences replaced / all edits", "替换句数 / 全部改动句数"));
  write("count", fmt(showing ? result.used : total.flips));
  write("combinations", fmt(showing ? 186 : total.cases));
  id("one").setAttribute("aria-pressed", String(cost === 1));
  id("two").setAttribute("aria-pressed", String(cost === 2));
  let limit = least === null ? t("No shared subset reverses this pair.", "共同换标无法使这一对反转。") :
    t("Minimum edits without the count filter · " + least + ".", "不限实体数时，最少换 "+least+" 句可反转。");
  if (tie) limit += t(" First exact tie at "+tie+"."," 最少换 "+tie+" 句可打平。");
  if (right > 10) limit += t(" Includes overlapping predictions.", " 含重叠预测。");
  write("sentence", limit);
  id("paths").replaceChildren(
    stage(t("Original","旧标注"), original, result, left, right),
    stage(t("Selected","部分替换"), example, result, left, right),
    stage(t("All 186","全换 186 句"), revised, result, left, right)
  );
  const label = example.delta === 0 ? t("Tie","平局") : example.delta < 0 ?
    t("Reversal", "反转") : t("Same order", "顺序保持");
  write("finding", label + (showing ? t(" · A minimum witness", " · 一组最少替换方案") :
    t(" · Worst case for the old leader"," · 对原赢家最不利的一组")));
  id("fraction").replaceChildren(
    element("span",tag(left)+"　"+2*example.x+" / "+(example.gold+result.p)),
    element("span",tag(right)+"　"+2*example.y+" / "+(example.gold+result.q)));
  write("why", t("F1 is twice the hits divided by the sum of predicted and reference entities. Both files face the same "+(result.used || cost)+"-sentence update.",
    "F1 用两倍命中数除以预测实体数与参考实体数之和。两份预测使用相同的 "+(result.used || cost)+" 句替换。"));
  for (const [key2, button] of buttons) {
    const minimum = numbers.minima[key2][0];
    button.textContent = key2.split("/").map(tag).join(" / ") + " · " + minimum +
      t(minimum === 1 ? " edit" : " edits", " 句");
    button.setAttribute("aria-pressed", String(key2 === key));
  }
}

for (const key of Object.keys(numbers.minima)) {
  id("pair").add(new Option(key.split("/").map(tag).join("  /  "), key));
  if (Number(key.split("/")[1]) <= 10 && numbers.minima[key][0]) {
    const b = element("button", "");
    b.onclick = () => {
      id("pair").value = key;
      id("keep").checked = false;
      cost = 0;
      render();
      id("pair").focus();
    };
    id("picks").append(b);
    buttons.push([key, b]);
  }
}
function reset() {
  id("pair").value = "2/9";
  id("keep").checked = false;
  cost = 2;
  render();
}
id("default").onclick = reset;
id("pair").onchange = () => { if (!cost) cost = 2; render(); };
id("witness").onclick = () => { cost = 0; id("keep").checked = false; render(); };
id("keep").onchange = render;
id("one").onclick = () => { cost = 1; render(); };
id("two").onclick = () => { cost = 2; render(); };
id("language").onclick = () => { zh = !zh; render(); };
reset();
