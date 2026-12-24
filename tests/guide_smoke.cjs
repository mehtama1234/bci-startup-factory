// Guide smoke test. Starts this repo's real server(s), then opens every Guide page at 1440 and 390 px and checks:
// HTTP 200, no console errors, no sideways scroll, one <h1>, and the live panel's four states
// (loading, empty, error with a working retry, populated). Run:  node tests/guide_smoke.cjs
// Needs Node and the Playwright package (require('playwright')); the browser must already be installed.
'use strict';
const { spawn } = require('child_process');
const fs = require('fs');
const net = require('net');
const os = require('os');
const path = require('path');
const CFG = require('./guide_smoke.config.cjs');

const ROOT = path.resolve(__dirname, '..');
function loadPlaywright() {
  try {
    return require('playwright');
  } catch (err) {
    const fallback = path.resolve(ROOT, '../signal-desk-ui/node_modules/playwright');
    if (fs.existsSync(fallback)) return require(fallback);
    throw err;
  }
}
const { chromium } = loadPlaywright();

function findChromiumExecutable() {
  if (process.env.PLAYWRIGHT_CHROMIUM_EXECUTABLE_PATH && fs.existsSync(process.env.PLAYWRIGHT_CHROMIUM_EXECUTABLE_PATH)) {
    return process.env.PLAYWRIGHT_CHROMIUM_EXECUTABLE_PATH;
  }
  const cacheDir = process.platform === 'win32'
    ? path.join(process.env.LOCALAPPDATA || path.join(os.homedir(), 'AppData', 'Local'), 'ms-playwright')
    : path.join(os.homedir(), '.cache', 'ms-playwright');
  if (!fs.existsSync(cacheDir)) return null;
  const dirs = fs.readdirSync(cacheDir).sort().reverse();
  const relCandidates = process.platform === 'win32'
    ? [
        path.join('chrome-headless-shell-win64', 'chrome-headless-shell.exe'),
        path.join('chrome-win64', 'chrome.exe'),
        path.join('chrome-win', 'chrome.exe'),
      ]
    : [
        path.join('chrome-headless-shell-linux64', 'chrome-headless-shell'),
        path.join('chrome-linux64', 'chrome'),
        path.join('chrome-linux', 'chrome'),
      ];
  for (const prefix of ['chromium_headless_shell-', 'chromium-']) {
    for (const d of dirs) {
      if (!d.startsWith(prefix)) continue;
      for (const rel of relCandidates) {
        const exe = path.join(cacheDir, d, rel);
        if (fs.existsSync(exe)) return exe;
      }
    }
  }
  return null;
}

async function launchBrowser() {
  try {
    return await chromium.launch();
  } catch (err) {
    const executablePath = findChromiumExecutable();
    if (!executablePath) throw err;
    return await chromium.launch({ executablePath });
  }
}

const sleep = ms => new Promise(r => setTimeout(r, ms));
function freePort() { return new Promise(res => { const s = net.createServer(); s.listen(0, '127.0.0.1', () => { const p = s.address().port; s.close(() => res(p)); }); }); }
async function waitFor(url, ms) {
  const end = Date.now() + ms;
  while (Date.now() < end) { try { const r = await fetch(url); if (r.status < 500) return; } catch (e) { /* not up yet */ } await sleep(250); }
  throw new Error('server did not start: ' + url);
}

(async () => {
  const procs = [];
  const ports = {};
  for (const name of Object.keys(CFG.servers)) ports[name] = await freePort();
  for (const [name, mk] of Object.entries(CFG.servers)) {
    const s = mk(ports);
    const p = spawn(s.cmd[0], s.cmd.slice(1), { cwd: path.join(ROOT, s.cwd || '.'), env: Object.assign({}, process.env, s.env || {}), stdio: 'ignore' });
    procs.push(p);
    await waitFor(`http://127.0.0.1:${ports[name]}${s.ready}`, 60000);
  }
  const base = `http://127.0.0.1:${ports.main}${CFG.prefix}`;
  let failures = 0;
  const fail = (m) => { failures++; console.log('FAIL ' + m); };
  const browser = await launchBrowser();
  try {
    const list = await (await fetch(base + 'api/startups.json')).json();
    if (!(list.total > 0) || list.total !== list.startups.length) fail('listing total does not match its rows');
    const pages = ['', 'evidence.html'].concat(list.startups.map(s => s.sheet)).concat(typeof CFG.extraPages === 'function' ? CFG.extraPages(list) : (CFG.extraPages || []));
    for (const width of [1440, 390]) {
      const ctx = await browser.newContext({ viewport: { width, height: width > 500 ? 900 : 844 }, reducedMotion: 'reduce' });
      const page = await ctx.newPage();
      let errors = [];
      page.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
      page.on('pageerror', e => errors.push(String(e)));
      for (const p of pages) {
        errors = [];
        const r = await page.goto(base + p, { waitUntil: 'networkidle' });
        if (!r || r.status() !== 200) { fail(`${width} ${p}: HTTP ${r && r.status()}`); continue; }
        await page.waitForFunction(() => [...document.querySelectorAll('[data-live],[data-action][data-auto]')].every(b => b.dataset.state && !['loading', 'idle'].includes(b.dataset.state)), null, { timeout: 60000 }).catch(() => fail(`${width} ${p}: live panel stuck loading`));
        const info = await page.evaluate(() => ({
          sx: document.documentElement.scrollWidth - window.innerWidth,
          h1: document.querySelectorAll('h1').length,
          states: [...document.querySelectorAll('[data-live]')].map(b => b.dataset.state),
          acts: [...document.querySelectorAll('[data-action][data-auto]')].map(b => b.id || b.closest('section').id + ':' + b.dataset.state).filter(x => /:(error|needkey)$/.test(x)),
          links: [...document.querySelectorAll('.hk-appbar__nav a')].every(a => a.getAttribute('href') && !a.getAttribute('href').startsWith('javascript')),
        }));
        if (info.sx > 0) fail(`${width} ${p}: sideways scroll ${info.sx}px`);
        if (info.h1 !== 1) fail(`${width} ${p}: ${info.h1} h1`);
        if (!info.links) fail(`${width} ${p}: nav without real href`);
        if (info.states.some(s => !(s === 'ok' || (s === 'empty' && CFG.allowEmpty)))) fail(`${width} ${p}: live panel ended ${info.states.join(',')}`);
        if (info.acts.length) fail(`${width} ${p}: auto panels ended badly ${info.acts.join(', ')}`);
        if (errors.length) fail(`${width} ${p}: console errors ${JSON.stringify(errors.slice(0, 3))}`);
      }
      // The four states, forced on one sheet per live source by holding, emptying or failing its request.
      for (const p of CFG.statePages(list)) {
        const url = base + p;
        await page.goto(url, { waitUntil: 'networkidle' });
        const src = await page.evaluate(() => JSON.parse(document.querySelector('.live-cfg').textContent).src);
        const abs = new URL(src, url).href;
        let release;
        await page.route(abs, route => new Promise(r => { release = () => r(route.continue()); }));
        await page.goto(url);
        await page.waitForSelector('[data-live][data-state=loading]', { timeout: 5000 }).catch(() => fail(`${width} ${p}: no loading state`));
        if (release) release();
        await page.unroute(abs);
        await page.route(abs, route => route.fulfill({ status: 200, contentType: 'application/json', body: '{}' }));
        await page.goto(url, { waitUntil: 'networkidle' });
        if (!(await page.isVisible('[data-live][data-state=empty] .st-empty'))) fail(`${width} ${p}: no empty state`);
        await page.unroute(abs);
        await page.route(abs, route => route.fulfill({ status: 503, contentType: 'application/json', body: '{"error":"forced by smoke test"}' }));
        await page.goto(url, { waitUntil: 'networkidle' });
        if (!(await page.isVisible('[data-live][data-state=error] .retry'))) fail(`${width} ${p}: no error state with retry`);
        await page.unroute(abs);
        await page.click('[data-live] .retry');
        await page.waitForSelector('[data-live][data-state=ok]', { timeout: 30000 }).catch(() => fail(`${width} ${p}: retry did not recover`));
        const focusOk = await page.evaluate(() => { const b = document.querySelector('[data-live] .st-ok'); return !!b && !b.hidden; });
        if (!focusOk) fail(`${width} ${p}: populated state hidden`);
      }
      // A focusable control shows a 2px ring.
      await page.goto(base, { waitUntil: 'networkidle' });
      await page.keyboard.press('Tab');
      const ring = await page.evaluate(() => { const s = getComputedStyle(document.activeElement); return parseFloat(s.outlineWidth) >= 2 || /2px/.test(s.boxShadow); });
      if (!ring) fail(`${width}: first focus has no 2px ring`);
      console.log(`${width}px: ${pages.length} pages checked`);
      await ctx.close();
    }
    for (const [p, code] of CFG.statusChecks || []) {
      const r = await fetch(base + p);
      if (r.status !== code) fail(`${p}: expected ${code}, got ${r.status}`);
    }
  } finally {
    await browser.close();
    procs.forEach(p => p.kill());
  }
  console.log(failures ? `Guide smoke: ${failures} failure(s)` : 'Guide smoke: all checks passed');
  process.exit(failures ? 1 : 0);
})().catch(e => { console.error(e); process.exit(1); });
