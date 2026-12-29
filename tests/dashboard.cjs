// Run with Node, playwright-core and Chrome. Uses only fictional records.
const {chromium} = require("playwright-core");
const assert = require("node:assert/strict");
const {execFileSync} = require("node:child_process");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const {pathToFileURL} = require("node:url");

async function test() {
  const skill = path.resolve(__dirname, "../skills/job-search");
  const sample = path.join(skill,"assets/example-dashboard.json");
  const home = fs.mkdtempSync(path.join(os.tmpdir(),"job-search-"));
  const browser = await chromium.launch({channel:"chrome"});
  try {
    execFileSync(process.env.PYTHON || "python3", [path.join(skill,"scripts/tracker.py"),
      "render","--input",sample,"--home",home]);
    const page = await browser.newPage({timezoneId:"America/Toronto",offline:true});
    page.setDefaultTimeout(5000);
    const errors = [];
    page.on("pageerror",e => errors.push(e.message));
    page.on("request",r => { if (!r.url().startsWith("file:")) errors.push(r.url()); });
    const tab = name => page.getByRole("button",{name:new RegExp(name)}).click();
    const rows = page.locator("article");
    const open = data => page.locator("#file").setInputFiles({
      name:"tracker.json", mimeType:"application/json", buffer:Buffer.from(JSON.stringify(data))
    });
    for (const width of [1160,320]) {
      await page.setViewportSize({width,height:1100});
      await page.goto(pathToFileURL(path.join(home,"dashboard.html")).href);
      await page.reload();
      assert.equal(await rows.count(),3);
      assert.equal(await page.evaluate(() => document.documentElement.scrollWidth),width);
      assert.match(await rows.first().innerText(),/Jan 22, 2027/);
      if (width === 1160 && process.env.DASHBOARD_SCREENSHOT) {
        await page.screenshot({path:process.env.DASHBOARD_SCREENSHOT,fullPage:true});
      }
      await tab("Upcoming");
      assert.equal(await rows.count(),4);
      assert.match(await rows.nth(0).innerText(),/Follow-up .*Jan 5/);
      assert.match(await rows.nth(1).innerText(),/Interview .*Jan 6/);
      assert.match(await rows.nth(1).innerText(),/Sent CV · backend-en/);
    }
    const data = JSON.parse(fs.readFileSync(sample));
    data.applications[0].status = "dismissed";
    Object.assign(data.postings[3],{status:"unknown",fit:null,official_url:null});
    await open(data);
    await page.getByText("2 results",{exact:true}).waitFor();
    await tab("Archive");
    assert.match(await rows.allTextContents().then(a=>a.join(" ")),/dismissed/);
    await tab("Applications");
    assert.equal(await rows.count(),2);
    assert.equal(await rows.first().locator("a").count(),0);
    data.applications[0].submitted_at = "2026-12-08";
    await open(data);
    await page.getByText(/Check submission status/).waitFor();
    assert.equal(await rows.count(),2);
    data.applications[0].submitted_at = null;
    data.applications[2].job_id = "unknown";
    await open(data);
    await page.getByText(/no matching posting/).waitFor();
    assert.equal(await rows.count(),2);
    const html = fs.readFileSync(path.join(home,"dashboard.html"),"utf8");
    fs.writeFileSync(path.join(home,"bad.html"),html.replace("2027-01-05","2027-01-05T10Z"));
    await page.goto(pathToFileURL(path.join(home,"bad.html")).href);
    assert.match(await page.locator("#error").innerText(),/follow_up_at/);
    assert.deepEqual(errors,[]);
    console.log("Dashboard checks passed");
  } finally {
    await browser.close();
    fs.rmSync(home,{recursive:true,force:true});
  }
}

test().catch(error => {console.error(error); process.exitCode = 1;});
