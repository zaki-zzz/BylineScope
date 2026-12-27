/* Responses live only in this tab. All packet text is data. */
(() => {
  "use strict";
  const $ = id => document.getElementById(id);
  const R = globalThis.ReviewRecords;
  let packet;
  try {
    packet = R.validatePacket(JSON.parse($("packet-data").textContent));
  } catch {
    $("error").hidden = false;
    $("error").textContent = "Cannot read the packet. Extract the full ZIP. 无法读取题包，请完整解压。";
    return;
  }
  const {tasks} = packet;
  const choices = document.querySelectorAll("[data-choice]");
  let zh = navigator.language.startsWith("zh");
  let current = 0, answers = R.blank(packet), revision = 0;
  const t = (en, cn) => zh ? cn : en;
  const cellLabel = (line, column) => t(`Line ${line} · Column ${column}`, `第 ${line} 行 · 第 ${column} 列`);
  const element = (tag, text) => {
    const el = document.createElement(tag);
    el.textContent = text;
    return el;
  };
  function notify(text, error = false) {
    $("notice").toggleAttribute("data-error", error);
    $("notice").textContent = text;
  }
  function state(a) {
    if (!a.line && !a.decision) return "blank";
    if (a.decision === "U" || (a.line && a.decision)) return "done";
    return "partial";
  }

  const nav = tasks.map((task,i) => {
    const button = element("button","");
    button.addEventListener("click", () => go(i));
    $("list").append(button);
    return button;
  });
  function refresh() {
    const a = answers[current];
    for (const b of $("rows").querySelectorAll("button")) {
      const selected = b.dataset.line === a.line && b.dataset.column === a.column;
      b.setAttribute("aria-pressed", String(selected));
    }
    for (const b of choices) b.setAttribute("aria-pressed", String(b.dataset.choice === a.decision));
    $("location").textContent = a.line ? cellLabel(a.line, a.column) :
      (a.decision === "U" ? t("No cell needed","无需坐标") : t("None","未选"));
    const status = state(a);
    $("status").toggleAttribute("data-error", status === "partial");
    $("status").textContent = status === "done" ? t("✓ Answer recorded in this tab","✓ 当前页已记录")
      : status === "blank" ? t("Blank · You can skip this item","尚未作答，可跳过")
      : a.line ? t("Choose a decision to finish.","请选择判断。") :
                  t("Select the Result cell to finish.","请在表内点选 Result 单元格。");
    let done = 0;
    nav.forEach((button,i) => {
      const kind = state(answers[i]);
      if (kind === "done") done++;
      const label = kind === "done" ? t("Answered","已作答")
        : kind === "partial" ? t("Incomplete","待补全") : t("Blank","空白");
      button.dataset.state = kind;
      button.setAttribute("aria-current", i === current ? "step" : "false");
      button.setAttribute("aria-label", tasks[i].id+" · "+label);
      button.textContent = tasks[i].id+" "+({done:"✓",partial:"!",blank:"·"})[kind];
    });
    $("count").textContent = done+" / "+tasks.length+t(" answered"," 已作答");
    $("prev").disabled = current === 0;
    $("next").textContent = current === tasks.length-1 ? t("Save CSV","保存 CSV")
      : status === "blank" ? t("Skip →","跳过 →") : t("Next →","下一题 →");
  }

  function edit(decision, line="", column="") {
    revision++;
    answers[current] = {decision,line,column};
    notify("");
    refresh();
  }
  function decide(key) {
    const a = answers[current];
    if (key === "U") edit("U");
    else edit(key,a.line,a.column);
  }
  function render() {
    const task = tasks[current];
    const label = packet.packet === "DEMO" ? t("Practice","公开练习") : t("Review packet","复核题包");
    $("packet").textContent = `${label} / ${packet.packet}   ·   ${current+1} / ${tasks.length}`;
    $("case").textContent = task.id;
    $("challenge").textContent = t(`Check the mean for ${task.target}`,`核对 ${task.target} 的均值`);
    const head = document.createElement("tr");
    head.append(element("th",t("Line","行号")));
    task.headers.forEach((name,j) => {
      const th = element("th",name+" ");
      th.scope = "col";
      th.append(element("span","#"+(j+1)));
      head.append(th);
    });
    $("columns").replaceChildren(head);
    $("rows").replaceChildren();
    task.rows.forEach((values,i) => {
      const row = document.createElement("tr");
      const line = String(i+3);
      row.append(element("th",line));
      const name = element("th",values[0]);
      name.scope = "row";
      row.append(name);
      for (let j=1;j<4;j++) {
        const column = String(j+1);
        const cell = document.createElement("td");
        const button = element("button",values[j]);
        button.dataset.line = line;
        button.dataset.column = column;
        button.setAttribute("aria-label", [cellLabel(line,column),values[0],task.headers[j],values[j]].join(" · "));
        button.addEventListener("click", () => {
          const a = answers[current];
          const choice = a.decision === "U" ? "" : a.decision;
          if (line === a.line && column === a.column) edit(choice);
          else edit(choice,line,column);
        });
        cell.append(button);
        row.append(cell);
      }
      $("rows").append(row);
    });
    $("hint").hidden = !task.hint;
    $("reading").textContent = task.hint;
    refresh();
  }
  function go(index) {
    current = index;
    render();
    $("challenge").focus({preventScroll:true});
    if (window.scrollY > $("work").offsetTop) $("work").scrollIntoView({block:"start"});
  }
  function translate() {
    document.documentElement.lang = zh ? "zh" : "en";
    document.title = t("Table review","表格复核")+" · BylineScope";
    for (const node of document.querySelectorAll("[data-zh]")) {
      node.dataset.en ??= node.textContent;
      node.textContent = t(node.dataset.en,node.dataset.zh);
    }
    $("language").textContent = t("中文","English");
    $("language").lang = t("zh","en");
    render();
  }
  $("language").onclick = () => { zh = !zh; translate(); };
  choices.forEach(b => b.onclick = () => decide(b.dataset.choice));
  $("clear").onclick = () => edit("");
  $("prev").onclick = () => go(current-1);
  $("next").onclick = () => current === tasks.length-1 ? save() : go(current+1);
  document.addEventListener("keydown",event => {
    if (event.metaKey || event.ctrlKey || event.altKey || event.repeat || event.isComposing || $("confirm").open) return;
    if (/^[cdu]$/i.test(event.key)) decide(event.key.toUpperCase());
  });

  function message(text,error=false) {
    notify(text,error);
    $("notice").scrollIntoView({block:"nearest"});
  }
  async function save() {
    const partial = answers.findIndex(a => state(a) === "partial");
    if (partial !== -1) {
      go(partial);
      message(t("Finish or clear this item before saving.","请补全或清空本题后再保存。"),true);
      return;
    }
    const version = revision;
    try {
      const bytes = new TextEncoder().encode(R.encode(packet,answers));
      const hash = await crypto.subtle.digest("SHA-256",bytes);
      if (revision !== version) {
        message(t("Answers changed. Save again.","答卷已变更，请重新保存。"),true);
        return;
      }
      const digest = Array.from(new Uint8Array(hash),b => b.toString(16).padStart(2,"0")).join("");
      const a = document.createElement("a");
      a.download = packet.packet+".csv";
      a.href = URL.createObjectURL(new Blob([bytes],{type:"text/csv;charset=utf-8"}));
      document.body.append(a);
      a.click();
      a.remove();
      setTimeout(() => URL.revokeObjectURL(a.href),30000);
      const skipped = answers.filter(v => state(v)==="blank").length;
      message(`${a.download} · ${skipped} ${t("skipped","题跳过")} · SHA-256 ${digest}`);
    } catch {
      message(t("Could not prepare the CSV. Open the extracted page in a current browser.",
        "无法生成 CSV，请用新版浏览器打开解压后的页面。"),true);
    }
  }
  $("save").onclick = save;
  $("restore").onclick = () => $("upload").click();
  function restore(data) {
    revision++;
    answers = data;
    const first = data.findIndex(a => !a.decision);
    go(first < 0 ? 0 : first);
    message(t("CSV loaded. Check the choices before returning it.","已载入答卷，请核对后再交回。"));
  }
  let pending = null;
  $("cancel").onclick = () => $("confirm").close();
  $("confirm").onclose = () => { pending = null; };
  $("replace").onclick = () => {
    const data = pending;
    $("confirm").close();
    if (data) restore(data);
  };
  $("upload").onchange = async () => {
    const file = $("upload").files[0];
    $("upload").value = "";
    if (!file) return;
    $("restore").disabled = true;
    try {
      if (file.size >= 8192) throw Error("size");
      const text = new TextDecoder("utf-8",{fatal:true,ignoreBOM:true}).decode(await file.arrayBuffer());
      const data = R.decode(packet,text);
      if (answers.some(a => state(a)!=="blank")) {
        pending = data;
        $("confirm").showModal();
      } else restore(data);
    } catch {
      message(t("Invalid CSV or wrong packet. Current answers kept.","CSV 格式有误或题包不匹配，已保留当前答卷。"),true);
    } finally {
      $("restore").disabled = false;
    }
  };
  translate();
  $("work").hidden = false;
})();
