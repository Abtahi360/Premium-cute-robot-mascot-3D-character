// Composes PNGs into one labelled contact sheet using the local browser.
//   node contact-sheet.mjs out.png cols width img1.png img2.png ...
import puppeteer from 'puppeteer-core';
import { existsSync } from 'node:fs';
import { basename, resolve } from 'node:path';
import { readFileSync } from 'node:fs';
const [out, cols, width, ...imgs] = process.argv.slice(2);
const exe = ['C:/Program Files/Google/Chrome/Application/chrome.exe', 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'].find(existsSync);
const cells = imgs.map((p) => `<figure><img src="data:image/png;base64,${readFileSync(resolve(p)).toString('base64')}"><figcaption>${basename(p, '.png')}</figcaption></figure>`).join('');
const html = `<html><body style="margin:0;background:#1c2127;font:13px Inter,Segoe UI,sans-serif;color:#eee8dc">
<div style="display:grid;grid-template-columns:repeat(${cols},1fr);gap:6px;padding:6px">${cells}</div>
<style>figure{margin:0}img{width:100%;display:block;border-radius:4px}figcaption{padding:4px 2px}</style></body></html>`;
const b = await puppeteer.launch({ executablePath: exe, headless: true, args: ['--allow-file-access-from-files'] });
const p = await b.newPage();
await p.setViewport({ width: Number(width), height: 400 });
await p.setContent(html, { waitUntil: 'load' });
await p.screenshot({ path: out, fullPage: true });
await b.close();
console.log('wrote', out);
