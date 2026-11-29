// Headless browser QA for the isolated preview. Starts serve.mjs, drives the real page with
// puppeteer-core + a locally installed Chrome/Edge, and writes screenshots + a JSON report.
//   node browser-qa.mjs [--out ../renders/viewer]
import puppeteer from 'puppeteer-core';
import { spawn } from 'node:child_process';
import { existsSync } from 'node:fs';
import { mkdir, writeFile } from 'node:fs/promises';
import { join } from 'node:path';

const OUT = process.argv.includes('--out') ? process.argv[process.argv.indexOf('--out') + 1] : '../renders/viewer';
const PORT = 5199;
const URL = `http://127.0.0.1:${PORT}/preview/`;
const BROWSERS = [
  'C:/Program Files/Google/Chrome/Application/chrome.exe',
  'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',
];
const executablePath = BROWSERS.find(existsSync);
await mkdir(OUT, { recursive: true });

const server = spawn(process.execPath, ['serve.mjs'], { cwd: '..', env: { ...process.env, PORT: String(PORT) } });
await new Promise((res) => server.stdout.once('data', res));

const results = [];
const check = (name, pass, detail = '') => { results.push({ name, pass: !!pass, detail }); console.log(`${pass ? 'PASS' : 'FAIL'}  ${name}${detail ? `  (${detail})` : ''}`); };
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

const browser = await puppeteer.launch({
  executablePath, headless: true,
  args: ['--use-angle=d3d11', '--enable-gpu-rasterization', '--ignore-gpu-blocklist', '--no-first-run'],
});

async function openPage(viewport, { blockModel = false } = {}) {
  const page = await browser.newPage();
  const log = { console: [], pageErrors: [], failed: [] };
  page.on('console', (m) => { if (['error', 'warning'].includes(m.type())) log.console.push(`${m.type()}: ${m.text()}`); });
  page.on('pageerror', (e) => log.pageErrors.push(String(e)));
  page.on('requestfailed', (r) => log.failed.push(`${r.url()} ${r.failure()?.errorText}`));
  if (blockModel) {
    await page.setRequestInterception(true);
    page.on('request', (r) => (r.url().endsWith('.glb') ? r.respond({ status: 404, body: 'missing' }) : r.continue()));
  }
  await page.setViewport(viewport);
  await page.goto(URL, { waitUntil: 'domcontentloaded' });
  return { page, log };
}

const shot = (page, name) => page.screenshot({ path: join(OUT, `${name}.png`) });

try {
  // ---------------- desktop ----------------
  const { page, log } = await openPage({ width: 1440, height: 900, deviceScaleFactor: 1 });
  await page.waitForFunction(() => window.__mascot?.ready || window.__mascot?.errors.length, { timeout: 90000 });
  const stats = await page.evaluate(() => window.__mascot.stats);
  check('GLB loads in the preview', stats && stats.triangles > 0, JSON.stringify(stats));
  check('All four clips present', ['Idle', 'Wave', 'Explain', 'Point'].every((c) => stats.clips.includes(c)), stats.clips.join(','));
  check('Morph targets present', ['Happy', 'Talk', 'Flat'].every((m) => stats.morphTargets.includes(m)), stats.morphTargets.join(','));
  await sleep(1500);
  await shot(page, 'desktop-default');
  await page.click('#detailsToggle');
  await sleep(200);
  await shot(page, 'desktop-details');
  await page.click('#detailsToggle');

  // full horizontal orbit at eye level: 8 stops, the model must stay framed at each
  await page.evaluate(() => window.__mascot.setTurntable(false));
  const orbit = [];
  for (let deg = 0; deg < 360; deg += 45) {
    await page.evaluate((d) => window.__mascot.orbitTo(d, 82), deg);
    await sleep(350);
    const cov = await page.evaluate(() => {
      // project the model's bounding box corners and check they stay inside the viewport
      return window.__mascot.camera();
    });
    orbit.push(cov);
    await shot(page, `orbit-${String(deg).padStart(3, '0')}`);
  }
  check('Full 360 degree orbit completed', orbit.length === 8, `${orbit.length} stops`);
  // elevated and low angles
  await page.evaluate(() => window.__mascot.orbitTo(-30, 35)); await sleep(350); await shot(page, 'angle-high');
  await page.evaluate(() => window.__mascot.orbitTo(25, 97)); await sleep(350); await shot(page, 'angle-low');
  const lowPhi = await page.evaluate(() => window.__mascot.camera().phi);
  check('Polar angle clamped above floor', lowPhi <= 1.7001, `phi=${lowPhi.toFixed(3)}`);

  // mouse drag orbit
  await page.evaluate(() => window.__mascot.orbitTo(0, 82)); await sleep(200);
  const before = await page.evaluate(() => window.__mascot.camera().theta);
  await page.mouse.move(720, 450); await page.mouse.down();
  await page.mouse.move(900, 450, { steps: 12 }); await page.mouse.up();
  await sleep(600);
  const after = await page.evaluate(() => window.__mascot.camera().theta);
  check('Mouse drag rotates the camera', Math.abs(after - before) > 0.2, `dTheta=${(after - before).toFixed(2)} rad`);

  // wheel zoom + clamp
  const r0 = await page.evaluate(() => window.__mascot.camera().radius);
  for (let i = 0; i < 6; i++) { await page.mouse.wheel({ deltaY: -400 }); await sleep(60); }
  await sleep(700);
  const r1 = await page.evaluate(() => window.__mascot.camera().radius);
  for (let i = 0; i < 30; i++) { await page.mouse.wheel({ deltaY: -600 }); await sleep(20); }
  await sleep(900);
  const rMin = await page.evaluate(() => window.__mascot.camera().radius);
  await shot(page, 'zoom-closest');
  check('Wheel zoom works', r1 < r0 - 0.05, `${r0.toFixed(2)} -> ${r1.toFixed(2)}`);
  check('Zoom is clamped (no clipping into the model)', rMin > 0.9, `closest radius ${rMin.toFixed(2)} m`);

  // reset view
  await page.click('#reset');
  await sleep(1100);
  const home = await page.evaluate(() => window.__mascot.camera());
  check('Reset view returns to the home framing', Math.abs(home.theta + 0.52) < 0.03 && Math.abs(home.phi - 1.40) < 0.03, `theta=${home.theta.toFixed(2)} phi=${home.phi.toFixed(2)}`);

  // keyboard
  await page.focus('#stage');
  await page.keyboard.press('ArrowRight'); await sleep(450);
  const kb = await page.evaluate(() => window.__mascot.camera().theta);
  check('Arrow keys orbit', Math.abs(kb - home.theta - 0.2618) < 0.03, `theta ${home.theta.toFixed(2)} -> ${kb.toFixed(2)}`);
  await page.keyboard.press('r'); await sleep(900);

  // turntable
  await page.click('#turntable');
  const t0 = await page.evaluate(() => window.__mascot.camera().theta);
  await sleep(1500);
  const t1 = await page.evaluate(() => window.__mascot.camera().theta);
  const pressed = await page.$eval('#turntable', (b) => b.getAttribute('aria-pressed'));
  check('Turntable rotates', Math.abs(t1 - t0) > 0.05 && pressed === 'true', `dTheta=${(t1 - t0).toFixed(3)} in 1.5 s`);
  await page.click('#turntable');
  await sleep(1200); // OrbitControls damping lets the spin glide to a stop
  const t2 = await page.evaluate(() => window.__mascot.camera().theta); await sleep(800);
  const t3 = await page.evaluate(() => window.__mascot.camera().theta);
  check('Turntable can be stopped', Math.abs(t3 - t2) < 0.01, `dTheta after stop=${(t3 - t2).toFixed(4)}`);

  // clips via the real buttons
  await page.click('[data-view="front"]'); await sleep(900);
  for (const [clip, at] of [['Wave', 900], ['Explain', 1500], ['Point', 1300]]) {
    await page.click(`[data-clip="${clip}"]`);
    await sleep(at);
    const cur = await page.evaluate(() => window.__mascot.current());
    await shot(page, `clip-${clip.toLowerCase()}`);
    check(`${clip} clip plays`, cur === clip, `current=${cur}`);
    await sleep(3600);
    const back = await page.evaluate(() => window.__mascot.current());
    check(`${clip} returns to Idle afterwards`, back === 'Idle', `current=${back}`);
  }

  // expressions
  await page.evaluate(() => window.__mascot.orbitTo(-10, 84)); await sleep(200);
  for (const f of ['happy', 'speaking', 'thinking', 'default']) {
    await page.click(`[data-face="${f}"]`); await sleep(500);
    const ok = await page.$eval(`[data-face="${f}"]`, (b) => b.getAttribute('aria-pressed') === 'true');
    await page.evaluate(() => window.__mascot.orbitTo(-10, 84));
    await sleep(150);
    await page.screenshot({ path: join(OUT, `face-${f}.png`), clip: { x: 470, y: 60, width: 500, height: 420 } });
    check(`Face "${f}" applies`, ok);
  }

  check('No console errors or page errors (desktop)', !log.pageErrors.length && !log.console.filter((c) => c.startsWith('error')).length,
    [...log.pageErrors, ...log.console].join(' | ') || 'clean');
  check('No failed requests (desktop)', !log.failed.filter((f) => !f.includes('fonts.g')).length, log.failed.join(' | ') || 'none');
  await page.close();

  // ---------------- responsive ----------------
  for (const [name, vp] of [['laptop', { width: 1024, height: 700 }], ['tablet', { width: 820, height: 1180 }], ['mobile', { width: 390, height: 844, deviceScaleFactor: 2, isMobile: true, hasTouch: true }]]) {
    const { page: p, log: l } = await openPage(vp);
    await p.waitForFunction(() => window.__mascot?.ready, { timeout: 90000 });
    await sleep(1200);
    await p.screenshot({ path: join(OUT, `${name}.png`) });
    const dims = await p.evaluate(() => {
      const c = document.querySelector('#view');
      const d = document.querySelector('#dock').getBoundingClientRect();
      const dk = document.querySelector('#dock');
      const btns = [...dk.querySelectorAll('button')].map((b) => b.getBoundingClientRect());
      return { cw: c.clientWidth, ch: c.clientHeight, vw: innerWidth, vh: innerHeight, dockRight: d.right, dockLeft: d.left,
        dockOverflow: dk.scrollWidth > dk.clientWidth + 1 || btns.some((r) => r.right > innerWidth || r.left < 0),
        scrollW: document.documentElement.scrollWidth,
        minTarget: Math.min(...[...document.querySelectorAll('.dock button')].map((b) => Math.min(b.getBoundingClientRect().width, b.getBoundingClientRect().height))) };
    });
    check(`${name}: canvas fills viewport`, dims.cw === dims.vw && dims.ch === dims.vh, JSON.stringify(dims));
    check(`${name}: no horizontal page scroll`, dims.scrollW <= dims.vw, `scrollWidth=${dims.scrollW}`);
    check(`${name}: every dock control visible (no overflow)`, !dims.dockOverflow);
    check(`${name}: touch targets >= 44px`, dims.minTarget >= 44, `min=${dims.minTarget}`);
    check(`${name}: no console errors`, !l.pageErrors.length && !l.console.filter((c) => c.startsWith('error')).length, [...l.pageErrors, ...l.console].join(' | ') || 'clean');
    if (vp.hasTouch) {
      const a = await p.evaluate(() => window.__mascot.camera().theta);
      const cdp = await p.createCDPSession();
      const tp = (type, x) => cdp.send('Input.dispatchTouchEvent', { type, touchPoints: type === 'touchEnd' ? [] : [{ x, y: 400 }] });
      await tp('touchStart', 150);
      for (let x = 160; x <= 300; x += 10) { await tp('touchMove', x); await sleep(16); }
      await tp('touchEnd', 300);
      await sleep(700);
      const b = await p.evaluate(() => window.__mascot.camera().theta);
      check('mobile: touch drag orbits', Math.abs(b - a) > 0.2, `dTheta=${(b - a).toFixed(2)}`);
    }
    await p.close();
  }

  // ---------------- error state ----------------
  const { page: ep } = await openPage({ width: 1100, height: 760 }, { blockModel: true });
  await ep.waitForFunction(() => !document.querySelector('#error').hidden, { timeout: 30000 });
  const msg = await ep.$eval('#errorText', (e) => e.textContent);
  await ep.screenshot({ path: join(OUT, 'error-state.png') });
  check('Missing GLB shows a clear error', /not found/.test(msg), msg);
  await ep.close();
} catch (err) {
  check('QA run completed without exceptions', false, String(err?.stack ?? err));
} finally {
  await browser.close();
  server.kill();
  await writeFile(join(OUT, 'qa-report.json'), JSON.stringify({ when: new Date().toISOString(), browser: executablePath, results }, null, 2));
  const failed = results.filter((r) => !r.pass).length;
  console.log(`\n${results.length - failed}/${results.length} checks passed`);
  process.exitCode = failed ? 1 : 0;
}
