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
    const backup = await exportedFile(page);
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

async function exportedFile(page) {
  const downloading = page.waitForEvent('download', { timeout: 30000 });
  await page.locator('#export-workspace').dispatchEvent('click');
  return (await downloading).path();
}

function card(page, id) {
  return page.locator('#note-editor > [data-object-id="' + id + '"]');
}

async function config(page, id) {
  return card(page, id).evaluate(el => JSON.parse(el.dataset.config));
}

async function inspectCards(page, doc, width, edited = false) {
  await page.waitForSelector('#note-editor [data-object-id="values"] tbody tr');
  await page.waitForSelector('#note-editor [data-object-id="rose"] svg path.graph-curve', { state: 'attached' });
  await check(page, doc.tabs[0], width + 'px / native cards');
  const reports = await page.locator('#note-editor > [data-kind="graph"]').evaluateAll(graphs =>
    graphs.map(el => {
      const cfg = JSON.parse(el.dataset.config);
      const validation = window.ChalkGraphs.validate(cfg, window.ChalkScience.math);
      const paths = [...el.querySelectorAll('svg path.graph-curve')].filter(path => path.getAttribute('d'));
      return [el.dataset.objectId, validation.errors || [], paths.length, el.querySelectorAll('svg circle.graph-data-point').length];
    }));
  assert.equal(reports.length, 5);
  for (const [id, errors, paths, points] of reports) {
    assert.deepEqual(errors, [], id + ' rejected by Chalk');
    if (id === 'points') assert.equal(points, 3, 'empty cells must stay gaps');
    assert.ok(paths >= (['curves', 'slope'].includes(id) ? 2 : 1), id + ' missing drawn curve');
  }
  const live = await config(page, 'values');
  assert.equal(live.sourceMode, 'live');
  assert.equal(live.rawRows.length, 5);
  assert.deepEqual(live.rawRows[0], [-1, edited ? -2 : 1, -1]);
  assert.equal(live.rawRows[2][2], null, '1/x at x = 0 must be undefined');
  assert.equal((await config(page, 'slope')).parameters[0].value, edited ? 1.5 : 1);
  assert.equal((await config(page, 'points')).dataSeries[0].points[1][1], edited ? 2 : 1);
  assert.equal(await card(page, 'data').locator('tbody tr').first().locator('td').last().innerText(), '0.00');
  assert.equal(await card(page, 'data').locator('tbody tr').nth(1).locator('td').last().innerText(), edited ? '2' : '1');
  console.log('PASS', width, edited ? 'native edits persisted' : 'drawn curves, data series, numeric sampling and gaps');
}

async function testCards(browser, file, width) {
  const doc = JSON.parse(fs.readFileSync(file, 'utf8'));
  const page = await open(browser, width, file, doc);
  await inspectCards(page, doc, width);
  if (width >= 1000) {
    const curves = card(page, 'curves');
    await curves.locator('button.graph-legend-math').first().click();
    const input = curves.locator('.graph-legend-field');
    await input.press('Control+a');
    await page.keyboard.type('2x');
    await input.press('Enter');
    await input.waitFor({ state: 'detached' });
    await settled(page);
    assert.equal((await config(page, 'values')).rawRows[0][1], -2, 'formula edit did not propagate');
    const tangent = card(page, 'slope').locator('path.graph-curve-1').first();
    const originalPath = await tangent.getAttribute('d');
    await card(page, 'slope').getByRole('slider').press('ArrowRight');
    await settled(page);
    assert.equal((await config(page, 'slope')).parameters[0].value, 1.5);
    assert.notEqual(await tangent.getAttribute('d'), originalPath, 'slider did not move tangent');
    const cell = card(page, 'data').locator('tbody tr').nth(1).locator('td').last();
    await cell.fill('2');
    await cell.press('Tab');
    await settled(page);
    assert.equal((await config(page, 'points')).dataSeries[0].points[1][1], 1, 'snapshot must stay fixed until refreshed');
    await card(page, 'points').locator('.object-edit').dispatchEvent('click');
    const studio = page.locator('.graph-studio');
    await studio.getByRole('button', { name: 'Refresh from source Table' }).click();
    await studio.getByRole('button', { name: 'Save changes' }).click();
    await studio.waitFor({ state: 'detached' });
    assert.equal((await config(page, 'points')).dataSeries[0].points[1][1], 2, 'snapshot did not refresh');
    const copy = await open(browser, width, await exportedFile(page), doc);
    await inspectCards(copy, doc, width, true);
    await copy.close();
  }
  await page.close();
}

async function buildAndTestCards(browser) {
  const dir = fs.mkdtempSync(path.join(require('node:os').tmpdir(), 'chalk-cards-'));
  const file = path.join(dir, 'cards.json');
  try {
    require('node:child_process').execFileSync(process.env.PYTHON || 'python', [
      path.resolve(__dirname, '../scripts/build_workspace.py'), path.join(__dirname, 'fixtures/cards.json'), file
    ]);
    for (const width of [1280, 375]) await testCards(browser, file, width);
  } finally {
    if (fs.existsSync(file)) fs.unlinkSync(file);
    fs.rmdirSync(dir);
  }
}

(async () => {
  const browser = await chromium.launch({ headless: true, executablePath: process.env.CHROME_PATH });
  try {
    await buildAndTestCards(browser);
    for (const name of fs.readdirSync(folder).filter(n => n.endsWith('.json'))) {
      for (const width of [1280, 375]) await run(browser, path.join(folder, name), width);
    }
    assert.deepEqual(errors, []);
  } finally {
    await browser.close();
  }
})().catch(e => { console.error(e); process.exitCode = 1; });
