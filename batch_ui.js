"use strict";
(() => {
  const panel = $("batchPanel");
  if (!panel) return;
  const text = node("textarea"), file = node("input"), count = node("select");
  const status = node("p", "", "caption"), output = node("div");
  const controls = node("div", "", "batchControls");
  const run = do46("核对公开记录", () => runBatch(), "go");
  const demo = do46("查看离线示例", () => render(offlineDemo()));
  const reset = do46("清空", () => {
    file.value = text.value = "";
    count.value = "0";
    clearReport();
    text.focus();
  });
  const bind = (title, field) => {
    const label = node("label", title);
    label.append(field);
    return label;
  };
  let pending = false;
  text.id = "batchCsv";
  text.spellcheck = false;
  text.autocomplete = "off";
  text.rows = 5;
  text.placeholder = "tag,pid,doi\n批次代号,,论文 DOI\n批次代号,DBLP 编号,";
  file.type = "file";
  file.accept = ".csv,text/csv";
  file.autocomplete = "off";
  count.append(new Option("仅查清单里的 DOI", "0"));
  for (let i = 1; i <= 5; i++) count.append(new Option("每个 PID 取前 " + i + " 篇", String(i)));
  status.setAttribute("role", "status");
  controls.append(run, demo, reset);
  const fields = node("div", "", "batchFields");
  fields.append(bind("导入 UTF-8 文件", file), bind("仅填 PID 的行", count));
  const input = node("article");
  input.append(bind("粘贴 CSV 清单", text), fields,
    node("p", "表头可用 tag、pid、doi，至少包含 pid 或 doi 一列。两个编号都有时仅查 DOI，署名关系需另行核对。每批最多 4 KiB，展开后最多 8 条。", "caption"),
    controls, status);
  panel.append(node("small", "BYLINESCOPE　/　BATCH REVIEW"), node("h1", "批量核对出版更新"),
    node("p", "按 DOI 查看更正、撤稿、关注声明和恢复记录。只有点击核对才会向 DBLP 或 Crossref 查询公开编号。分组代号留在本机，清单和结果仅在本页临时使用。"),
    input, output);

  function busy(on) {
    pending = on;
    for (const field of [file, text, count, demo, reset]) field.disabled = on;
    run.disabled = on || !live || !text.value.trim();
    input.setAttribute("aria-busy", String(on));
  }
  function clearReport() {
    output.replaceChildren();
    status.textContent = live ? "" : "当前为静态预览。可查看离线示例，查询真实清单需启动本机服务。";
    busy(false);
  }
  text.oninput = () => { file.value = ""; clearReport(); };
  count.onchange = clearReport;
  file.onchange = async () => {
    const selected = file.files[0];
    if (!selected || pending) return;
    clearReport();
    text.value = "";
    busy(true);
    try {
      if (selected.size > 4096) throw Error("size");
      text.value = new TextDecoder("utf-8", {fatal: true}).decode(await selected.arrayBuffer());
      status.textContent = text.value.trim() ? "已在本页读取，尚未查询。" : "文件内容为空。";
    } catch (err) {
      file.value = "";
      status.textContent = err.message === "size" ? "文件超出 4 KiB，请拆成小批次。" : "读取失败，请使用 UTF-8 编码的 CSV。";
    } finally { busy(false); }
  };
  clearReport();

  async function runBatch() {
    if (pending || !live || !text.value.trim()) return;
    output.replaceChildren();
    if (new TextEncoder().encode(text.value).length > 4096) {
      status.textContent = "正文超出 4 KiB，请分批核对。";
      return;
    }
    busy(true);
    status.textContent = "正在逐条核对公开编号。为控制请求频率，各次查询间会稍作等待。";
    try {
      render(await request47("screen", {csv: text.value, per_pid: Number(count.value)}));
    } catch (err) {
      status.textContent = err.message === "busy" ? "上一批仍在运行，请稍后核对。" :
        err.message === "invalid" ? "请检查表头、编号及行数。使用纯编号，去掉网址前缀。展开后最多 8 条。" :
        "未收到完整结果，请检查本机服务。";
    } finally { busy(false); }
  }

  const reasons = {
    "profile-error": "DBLP 目录查询失败", "profile-empty": "目录无可选作品",
    "pid-disabled": "未启用 PID 展开", "batch-stopped": "批次已停止",
    "missing-doi": "缺少可查 DOI", "not-indexed": "Crossref 未收录该 DOI",
    network: "请求失败或服务限流", "invalid-response": "响应无法核验"
  };
  function workCard(row, sample) {
    const card = node("article");
    const label = row.incoming ? "待复核 " + row.priority : row.outgoing ? "更新通知" :
      row.state === "none" ? "未返回更新链接" : reasons[row.reason] || "信息不足";
    card.append(node("small", label + "　/　第 " + row.line + " 行" + (row.tag ? "　·　" + row.tag : "")),
      node("h2", row.title || row.doi || row.pid || "缺少标识符"));
    const sources = node("div", "", "batchControls");
    if (row.doi && !sample) {
      const url = "https://doi.org/" + row.doi.split("/").map(encodeURIComponent).join("/");
      sources.append(link(url, row.doi));
    } else if (row.doi) sources.append(node("code", row.doi));
    if (row.profile_source) sources.append(link(row.profile_source, "DBLP 目录"));
    if (!sample && row.source) sources.append(link(row.source, "Crossref 原始记录"));
    card.append(sources);
    if (row.events.length) {
      for (const event of row.events) {
        const line = node("div", "", "batchEvent");
        const inbound = event.direction === "updated-by";
        line.append(node("strong", inbound ? "本篇收到更新" : "本篇更新了其他作品"),
          node("span", event.type_zh + " · " + event.type + " · " + (event.date || "日期缺失")));
        const target = node("div");
        target.append(node("span", inbound ? "通知　" : "所涉作品　"));
        if (event.doi && !sample) {
          const url = "https://doi.org/" + event.doi.split("/").map(encodeURIComponent).join("/");
          target.append(link(url, event.doi));
        } else target.append(node("code", event.doi || "缺少关联 DOI"));
        target.append(node("span", "　·　" + event.source + "　/　" + event.direction, "caption"));
        line.append(target);
        card.append(line);
      }
    }
    const level = sample ? "合成演示" : row.events.length ? "Crossref 更新关系，待核对通知原文" :
      row.state === "none" ? "Crossref 元数据，当前无更新关系" : "证据不足，未完成查询";
    card.append(node("p", "证据范围　" + level + (row.checked_at ? "　·　" + row.checked_at : ""), "caption"));
    return card;
  }

  function render(data) {
    const {csv, ...report} = data;
    const s = report.summary;
    const prefix = report.demo ? "demo-" : "batch-";
    output.replaceChildren();
    status.textContent = report.demo ? "离线示例 · 全部为虚构记录，未读取或查询你的清单。" :
      report.stopped ? "批次中止，已保留本页取得的结果。" : "本批处理结束。";
    const tools = node("div", "", "batchControls");
    tools.append(bundleButton("批量核对",()=>report,report.demo),do46("导出 JSON", () => save46(prefix+"report.json", JSON.stringify(report,null,2), "application/json")),
      do46("作品 CSV", () => save46(prefix+"works.csv", "\uFEFF"+csv.works, "text/csv;charset=utf-8")),
      do46("更新 CSV", () => save46(prefix+"events.csv", "\uFEFF"+csv.events, "text/csv;charset=utf-8")));
    output.append(node("h2", (report.demo ? "示例　·　" : "")+"已核对 "+s.checked+" / "+s.units+"　·　收到更新 "+s.updated_works+" 篇"),
      node("p", "缺失 "+s.missing+"　失败 "+s.failed+"　跳过 "+s.skipped+"　重复 DOI "+s.duplicates+
        "。统计按 DOI 去重，每条无 DOI 记录保留一个位置。下方逐行展示，收到更新的作品按不同通知数降序排列。", "caption"), tools);
    if (Object.values(report.profiles).some(p => p.partial)) {
      output.append(node("p", "DBLP 仅返回了部分目录，样本覆盖有限。"));
    }
    for (const row of [...report.works].sort((a,b) => (a.priority || 99) - (b.priority || 99))) {
      output.append(workCard(row, report.demo));
    }
  }
  function offlineDemo() {
    // Generated from screen.web({"demo": True}). This fixture never issues a fetch.
    const stamp = new Date().toISOString();
    return {
      generated: stamp,
      demo: true,
      per_pid: 0,
      stopped: false,
      summary: {"slots":3,"units":3,"duplicates":0,"checked":3,"updated_works":1,"notices":1,"updated_fraction":0.3333333333333333,"incoming_links":1,"links_per_checked":0.3333333333333333,"missing":0,"failed":0,"skipped":0,"none":1},
      review_queue: ["10.0000/mock-work"],
      groups: {"demo":{"slots":3,"units":3,"duplicates":0,"checked":3,"updated_works":1,"notices":1,"updated_fraction":0.3333333333333333,"incoming_links":1,"links_per_checked":0.3333333333333333,"missing":0,"failed":0,"skipped":0,"none":1}},
      profiles: {},
      works: [
        {"line":2,"tag":"demo","pid":"","doi":"10.0000/mock-work","title":"示例研究 · 三种虚构路径的测量","key":"","profile_source":"","source":"synthetic","checked_at":stamp,"events":[{"direction":"updated-by","type":"correction","doi":"10.0000/mock-update","date":"2000-01-02","source":"synthetic","type_zh":"更正","linked_doi_missing":false}],"state":"incoming","reason":"","incoming":1,"outgoing":0,"priority":1},
        {"line":3,"tag":"demo","pid":"","doi":"10.0000/mock-update","title":"示例更正 · 表二单位修订","key":"","profile_source":"","source":"synthetic","checked_at":stamp,"events":[{"direction":"update-to","type":"correction","doi":"10.0000/mock-work","date":"2000-01-02","source":"synthetic","type_zh":"更正","linked_doi_missing":false}],"state":"notice","reason":"","incoming":0,"outgoing":1,"priority":null},
        {"line":4,"tag":"demo","pid":"","doi":"10.0000/mock-other","title":"示例研究 · 另一组模拟记录","key":"","profile_source":"","source":"synthetic","checked_at":stamp,"events":[],"state":"none","reason":"","incoming":0,"outgoing":0,"priority":null}
      ],
      csv: {"works":"\"priority\",\"line\",\"tag\",\"pid\",\"doi\",\"title\",\"key\",\"profile_source\",\"state\",\"reason\",\"incoming\",\"outgoing\",\"source\",\"checked_at\"\r\n\"1\",\"2\",\"demo\",\"\",\"10.0000/mock-work\",\"示例研究 · 三种虚构路径的测量\",\"\",\"\",\"incoming\",\"\",\"1\",\"0\",\"synthetic\",\"" + stamp + "\"\r\n\"\",\"3\",\"demo\",\"\",\"10.0000/mock-update\",\"示例更正 · 表二单位修订\",\"\",\"\",\"notice\",\"\",\"0\",\"1\",\"synthetic\",\"" + stamp + "\"\r\n\"\",\"4\",\"demo\",\"\",\"10.0000/mock-other\",\"示例研究 · 另一组模拟记录\",\"\",\"\",\"none\",\"\",\"0\",\"0\",\"synthetic\",\"" + stamp + "\"\r\n","events":"\"line\",\"doi\",\"source\",\"checked_at\",\"event_direction\",\"event_type\",\"event_type_zh\",\"event_doi\",\"event_date\",\"event_source\",\"event_linked_doi_missing\"\r\n\"2\",\"10.0000/mock-work\",\"synthetic\",\"" + stamp + "\",\"updated-by\",\"correction\",\"更正\",\"10.0000/mock-update\",\"2000-01-02\",\"synthetic\",\"False\"\r\n\"3\",\"10.0000/mock-update\",\"synthetic\",\"" + stamp + "\",\"update-to\",\"correction\",\"更正\",\"10.0000/mock-work\",\"2000-01-02\",\"synthetic\",\"False\"\r\n"}
    };
  }
})();
