"use strict";
// Drive the public controls with synthetic data. No network or author lookups.
const { chromium } = require("playwright-core");
const assert = require("node:assert/strict");
const { createHash } = require("node:crypto");
const { readFileSync } = require("node:fs");
const path = require("node:path");
const { pathToFileURL } = require("node:url");
const { unzipSync } = require("./fflate.min.js");
const channel = process.env.BYLINE_BROWSER || (process.platform === "win32" ? "msedge" : "chrome");
const base = process.argv[2] || pathToFileURL(path.join(__dirname, "index.html")).href;
const local = base.startsWith("file:");
if (!local && !/^http:\/\/127\.0\.0\.1:\d+\/$/.test(base)) throw Error("Expected a loopback URL");
const digest = bytes => createHash("sha256").update(bytes).digest("hex");
const layers = ["fact", "difference", "lead"];
const privateNote = "Local-only test note / 私有笔记 82";
const privateSummary = "Local-only summary / 不进入图谱 82";

function verify(model, zip) {
  assert.equal(model.schema, "evidence-map/1");
  assert.equal(model.sha256, digest(zip));
  // Independently check attachment bytes instead of trusting a printed manifest.
  const entries = unzipSync(zip);
  const original = JSON.parse(new TextDecoder().decode(entries["data/review.json"]));
  assert.ok(original.includes_examples);
  assert.equal(model.items.length, original.items.length);
  for (const [i, item] of model.items.entries()) {
    assert.equal(item.path, original.items[i].path);
    assert.equal(item.sha256, digest(entries[item.path]));
  }
  const ids = new Set(model.nodes.map(n => n.id));
  assert.equal(ids.size, model.nodes.length);
  assert.deepEqual(new Set(model.edges.map(e => e.layer)), new Set(layers));
  for (const edge of model.edges) {
    assert.ok(ids.has(edge.from) && ids.has(edge.to), "Missing edge endpoint");
    assert.ok(Number.isInteger(edge.item) && model.items[edge.item], "Missing source item");
    assert.equal(typeof edge.pointer, "string");
  }
}

async function smoke() {
  const browser = await chromium.launch({channel});
  try {
    const context = await browser.newContext({viewport:{width:1280, height:900}, offline:local});
    const requests = [], errors = [];
    await context.route(/^https?:/i, route => {
      const request = route.request(), url = request.url();
      if (!local && url.startsWith(base) && !url.startsWith(base+"api/") && request.method() === "GET")
        return route.continue();
      requests.push(url);
      return route.abort();
    });
    const page = await context.newPage();
    page.setDefaultTimeout(13500);
    page.on("pageerror", e => errors.push(e.stack));
    page.on("dialog", d => d.accept());
    const find = sel => page.locator(sel);
    const host = find("#evHost");
    const layer = name => host.locator('[data-layer="'+name+'"]');
    const search = host.locator('input[type="search"]');
    const jump = host.locator("[data-edge] [data-item]:visible");
    const download = async selector => {
      const [file] = await Promise.all([page.waitForEvent("download"), find(selector).click()]);
      return readFileSync(await file.path());
    };
    async function receipt(zip) {
      const bytes = await download("#evDownload");
      await find("#evChecksum").filter({hasText:digest(bytes)}).waitFor();
      const text = new TextDecoder("utf-8", {fatal:true}).decode(bytes);
      assert.ok(!text.includes(privateNote) && !text.includes(privateSummary), "Private text exported");
      const model = JSON.parse(text);
      verify(model, zip);
      return model;
    }
    async function layout(lang) {
      assert.equal(await find("html").getAttribute("lang"), lang);
      await host.waitFor();
      const title = await layer("difference").innerText();
      assert.match(title, lang === "en" ? /[a-z]/i : /[\u3400-\u9fff]/);
      for (const width of [390,1280]) {
        await page.setViewportSize({width, height:900});
        await search.waitFor();
        const over = await page.evaluate(() => document.documentElement.scrollWidth - innerWidth);
        assert.ok(over <= 0, lang+" overflow at "+width+"px by "+over+"px");
        if (process.env.BYLINE_QA_DIR) {
          await host.screenshot({path:path.join(process.env.BYLINE_QA_DIR,"map-"+lang+"-"+width+".png")});
        }
      }
    }
    await page.goto(base+"#receive");
    await find("#rvMapDemo").click();
    await host.waitFor();
    await layout("zh-CN");
    const sample = await download("#rvExampleZip");
    const first = await receipt(sample);
    for (const mode of [...layers,"all"]) {
      await layer(mode).click();
      assert.equal(await layer(mode).getAttribute("aria-pressed"), "true");
      assert.equal(await host.locator('[data-layer][aria-pressed="true"]').count(), 1);
      await jump.first().waitFor();
      const shown = await host.locator("[data-edge]:visible").evaluateAll(rows => rows.map(row => row.dataset.edge));
      if (mode !== "all") assert.deepEqual([...new Set(shown)], [mode]);
      assert.ok(shown.length && shown.every(value => layers.includes(value)));
    }
    await search.fill("NoSuchEvidence-98df821");
    await jump.first().waitFor({state:"hidden"});
    await search.fill("Orbit");
    await jump.first().waitFor();
    assert.match(await host.innerText(), /orbit/i);
    await search.fill("");
    await search.focus();
    await page.keyboard.press("Tab");
    assert.ok(await page.evaluate(() => {
      const el = document.activeElement, css = getComputedStyle(el);
      return el.matches(":focus-visible") && css.outlineStyle !== "none" && parseFloat(css.outlineWidth) >= 2;
    }), "Missing keyboard focus indicator");

    await layer("difference").click();
    const source = await jump.first().getAttribute("data-item");
    assert.ok(first.edges.some(edge => edge.layer === "difference" && String(edge.item) === source));
    await jump.first().click();
    await host.waitFor({state:"hidden"});
    const selected = find('.rvItem[aria-pressed="true"]');
    assert.equal(await selected.getAttribute("data-pos"), source);
    await find("#rvLocation summary").click();
    assert.equal(await find("#rvPointer").innerText(),"/rows/0");
    assert.match(await find("#rvExcerpt").innerText(),/0\.75/);
    await find("#rvNote").fill(privateNote);
    await find("#rvState").selectOption("uncertain");
    await find("#rvSummary").fill(privateSummary);
    await find("#evToggle").click();
    await host.waitFor();
    await find("#language53").click();
    await layout("en");
    // Review state and UI locale must not alter the data projected from the bag.
    assert.deepEqual(await receipt(sample), first);
    await find("#evToggle").click();
    await host.waitFor({state:"hidden"});
    assert.equal(await selected.getAttribute("data-pos"), source);
    assert.equal(await find("#rvNote").inputValue(), privateNote);
    assert.equal(await find("#rvState").inputValue(), "uncertain");
    assert.equal(await find("#rvSummary").inputValue(), privateSummary);

    await find("#rvClose").click();
    const file = path.join(__dirname,"evidence","map-example.zip");
    const zip = readFileSync(file);
    await find("#rvZip").setInputFiles(file);
    await find("#rvDigest").fill("0".repeat(64));
    await find("#rvCheckZip").click();
    await find("#rvStatus.rvError").waitFor();
    assert.equal(await find("#evToggle").isVisible(), false, "Invalid ZIP reached map");
    await find("#rvDigest").fill(digest(zip));
    await find("#rvCheckZip").click();
    await find("#evToggle").waitFor();
    if (!await host.isVisible()) await find("#evToggle").click();
    await host.waitFor();
    await receipt(zip);
    await page.reload();
    await find("#rvZip").waitFor();
    assert.equal(await host.isVisible(), false);
    assert.deepEqual(requests, []);
    assert.deepEqual(errors, []);
    console.log(local?"offline file":"loopback browser","map layers, verified sources, keyboard, private notes and SHA-256 OK");
  } finally {
    await browser.close();
  }
}
smoke().catch(e => { console.error(e); process.exitCode = 1; });
