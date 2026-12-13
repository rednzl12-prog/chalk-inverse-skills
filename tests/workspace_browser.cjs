// Optional integration test. Use isolated, disposable contexts and public examples only.
const { chromium } = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const base = process.env.CHALK_URL || 'https://chalkinverse.com/';
const folder = path.resolve(__dirname, '../examples/workspaces');
const errors = [];

async function open(browser, width, file, doc) {
  const page = await browser.newPage({ viewport: { width, height: 900 }, hasTouch: width < 600, isMobile: width < 600, serviceWorkers: 'block' });
  page.on('pageerror', e => errors.push(e.message));
  page.setDefaultTimeout(10000);
  await page.goto(base, { waitUntil: 'domcontentloaded', timeout: 40000 });
  await page.waitForSelector('html[data-chalk-ready="true"]', { timeout: 30000 });
  await page.locator('#import-file').setInputFiles(file);
  await page.waitForFunction(t => document.querySelector('#document-title').value === t, doc.title);
  assert.equal(await page.locator('.workspace-tab[data-board-id]').count(), doc.tabs.length);
  return page;
}

async function settled(page) {
  await page.evaluate(async () => {
    await document.fonts.ready;
    await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)));
  });
}

async function check(page, tab, label) {
  await settled(page);
  const state = await page.locator('#note-editor').evaluate(root => {
    const boxes = [...root.children].filter(el => el.matches('.board-object, .inline-math.floating, .guided-block'));
    const rects = boxes.map(el => el.getBoundingClientRect());
    const collisions = [];
    for (let i = 1; i < boxes.length; i++) {
      const overlap = rects[i - 1].bottom - rects[i].top;
      if (overlap > 1) collisions.push([i - 1, i, Math.round(overlap)]);
    }
    const fields = [...root.querySelectorAll('math-field')].map(f => [f.value, f.errors?.length]);
    return { collisions, fields, count: boxes.length, editors: root.querySelectorAll('.text-box-editor[contenteditable="true"]').length };
  });
  assert.deepEqual(state.collisions, [], label + ' overlapping boxes [first, second, pixels]');
  assert.equal(state.count, (tab.html.match(/position:absolute/g) || []).length, label + ' object count');
  assert.equal(state.editors, (tab.html.match(/class="text-box-editor"/g) || []).length, label + ' editable text');
  assert.equal(state.fields.length, (tab.html.match(/<math-field/g) || []).length, label + ' Math fields');
  for (const [latex, problems] of state.fields) {
    assert.ok(latex && !problems, label + ' invalid or empty MathLive field ' + latex);
  }
}

async function inspect(page, doc, width, reveal) {
  for (const tab of doc.tabs) {
    const label = width + 'px / ' + tab.name;
    const selector = '.workspace-tab[data-board-id="' + tab.id + '"]';
    await page.locator(selector).dispatchEvent('click');
    await page.waitForSelector(selector + '.active', { state: 'attached' });
    await page.waitForFunction(() => [...document.querySelectorAll('#note-editor math-field')].every(f => f.value));
    await check(page, tab, label);
    const buttons = page.locator('#note-editor > .guided-block > .guided-reveal');
    assert.equal(await buttons.count(), (tab.html.match(/class="guided-block"/g) || []).length);
    if (reveal) {
      for (const button of await buttons.all()) {
        assert.equal(await button.getAttribute('aria-expanded'), 'false');
        await button.dispatchEvent('click');
        await settled(page);
        assert.equal(await button.getAttribute('aria-expanded'), 'true');
        assert.ok(await button.locator('..').locator('.guided-content').isVisible(), 'missing revealed content');
      }
      await check(page, tab, label + ' revealed');
      for (const button of await buttons.all()) await button.dispatchEvent('click');
      await settled(page);
    }
    console.log('PASS', label, reveal ? 'import and reveals' : 'reimport');
  }
}

async function run(browser, file, width) {
  const doc = JSON.parse(fs.readFileSync(file, 'utf8'));
  const page = await open(browser, width, file, doc);
  console.log(await page.locator('meta[name="chalk-release"]').getAttribute('content'), path.basename(file));
  await inspect(page, doc, width, true);
  if (width >= 1000) {
    await page.locator('.workspace-tab[data-board-id="' + doc.activeTabId + '"]').click();
    const editor = page.locator('#note-editor .text-box-editor').first();
    await editor.focus();
    await page.keyboard.press('Control+End');
    await page.keyboard.insertText(' Saved edit');
    const math = page.locator('#note-editor > .inline-math.floating math-field').first();
    await math.focus();
    await math.evaluate(f => { f.position = f.lastOffset; });
    await page.keyboard.type('37');
    await page.keyboard.press('Tab');
    await settled(page);
    const downloading = page.waitForEvent('download', { timeout: 30000 });
    await page.locator('#export-workspace').dispatchEvent('click');
    const backup = await (await downloading).path();
    const saved = JSON.parse(fs.readFileSync(backup, 'utf8'));
    assert.deepEqual(saved.tabs.map(t => t.id), doc.tabs.map(t => t.id));
    assert.ok(saved.tabs[0].html.includes('Saved edit'), 'text edit was lost');
    const copy = await open(browser, width, backup, doc);
    assert.ok((await copy.locator('#note-editor .text-box-editor').first().innerText()).includes('Saved edit'));
    const latex = await copy.locator('#note-editor > .inline-math.floating math-field').first().evaluate(f => f.value);
    assert.ok(latex.includes('37'), 'math edit was lost: ' + latex);
    await inspect(copy, doc, width, false);
    await copy.close();
  }
  await page.close();
}

(async () => {
  const browser = await chromium.launch({ headless: true, executablePath: process.env.CHROME_PATH });
  try {
    for (const name of fs.readdirSync(folder).filter(n => n.endsWith('.json'))) {
      for (const width of [1280, 375]) await run(browser, path.join(folder, name), width);
    }
    assert.deepEqual(errors, []);
  } finally {
    await browser.close();
  }
})().catch(e => { console.error(e); process.exitCode = 1; });
