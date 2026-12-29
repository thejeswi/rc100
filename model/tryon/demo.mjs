// One screenshot per feature: node demo.mjs <address of /rc100/> <webp dir> [folder for big PNGs to share]
import { createRequire } from 'node:module'; import fs from 'node:fs'; import { execFileSync } from 'node:child_process';
const { chromium } = createRequire(process.cwd() + '/')('playwright-core'), [base, out, big] = process.argv.slice(2), only = process.env.ONLY?.split(','); for (const d of [out, big]) if (d) fs.mkdirSync(d, { recursive: true });
const wait = (p, ms = 1100) => p.waitForTimeout(ms), preset = (p, n) => p.locator('#presets .btn', { hasText: n }).click();
export const DEMO = [
  { id: 'colours', run: async p => { await preset(p, 'Racing green'); await p.evaluate(() => __view.look('Three-quarter')); } },
  { id: 'apart', run: async p => { await p.click('#t-apart'); await p.click('#tall'); await p.evaluate(() => __td.finish()); await wait(p, 5000); } },
  { id: 'closer', run: async p => { await p.evaluate(() => { __view.tab('apart'); __view.pick('rd_body', null); }); await wait(p); await p.click('#slook'); } },
  { id: 'cables', run: async p => { await p.click('#t-cables'); await p.evaluate(() => __view.showRun('S')); await p.evaluate(() => document.querySelectorAll('.run')[2].scrollIntoView()); } },
  { id: 'upgrades', run: async p => { await p.click('#t-upgrades'); await p.locator('.slotrow', { hasText: 'Saddle' }).click(); await wait(p); await p.click('#slook'); } },
  { id: 'fit', run: async p => { for (const t of ['Rear panniers', 'Full mudguards']) await p.locator('#adds label', { hasText: t }).click(); await p.evaluate(() => { __view.look('Three-quarter'); document.querySelector('#adds').previousElementSibling.scrollIntoView(); }); } },
  { id: 'parts', url: 'parts/' },
  { id: 'care', url: 'care/' },
];
const b = await chromium.launch({ executablePath: process.env.CHROME ?? '/usr/bin/google-chrome', args: ['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const uri = f => 'data:image/png;base64,' + fs.readFileSync(f).toString('base64'), css = `*{box-sizing:border-box;margin:0} body{background:#f4f6f8;color:#111827;font-family:"Helvetica Neue",Inter,"Noto Sans",Arial,sans-serif} i{display:inline-block;width:.62em;height:.62em;background:#b23e12;margin-right:.4em} .s{display:block;border-radius:36px;box-shadow:0 0 0 2px #d4dae2,0 24px 60px rgb(17 24 39/.22)}`;
const sheet = async (html, w, h, file) => { const q = await b.newPage({ viewport: { width: w, height: h } }); await q.setContent(`<style>${css}</style>${html}`); await q.waitForTimeout(300); await q.screenshot({ path: file }); await q.close(); };
for (const d of DEMO) { if (only && !only.includes(d.id)) continue;
  const x = await b.newContext({ viewport: { width: 412, height: 800 }, deviceScaleFactor: 2.5, isMobile: true, hasTouch: true, colorScheme: 'light' }), p = await x.newPage(); await p.goto(base + (d.url ?? 'tryon/'));
  if (!d.url) { await p.waitForFunction(() => window.__td, null, { timeout: 60000 }); await wait(p, 700); await d.run(p); } await wait(p, 1800); await p.screenshot({ path: `/tmp/demo-${d.id}.png` }); await x.close();
  execFileSync('convert', [`/tmp/demo-${d.id}.png`, '-resize', '480x', '-quality', '84', `${out}/${d.id}.webp`]); }
if (big) {
  const shot = (d, w, r) => `<img class="s" style="width:${w};border-radius:${r}px" src="${uri(`/tmp/demo-${d.id}.png`)}">`, mid = 'height:100vh;display:grid;place-items:center'; // no added words: the file name says what it is
  const NAME = { colours: 'try-colours', apart: 'take-apart', closer: 'inspect-a-part', cables: 'follow-a-cable', upgrades: 'find-upgrades', fit: 'check-luggage-fit', parts: 'parts-list', care: 'repair-guide' }; for (const d of DEMO) await sheet(`<div style="${mid}">${shot(d, '620px', 38)}</div>`, 1080, 1350, `${big}/rc100-${NAME[d.id]}.png`);
  await sheet(`<div style="${mid}"><div style="display:grid;grid-template-columns:repeat(3,440px);gap:56px">${DEMO.filter(d => !['closer', 'parts'].includes(d.id)).map(d => shot(d, '100%', 28)).join('')}</div></div>`, 1600, 1930, `${big}/rc100-overview.png`);
  { // every component laid out, nothing else in the picture
    const p = await b.newPage({ viewport: { width: 1350, height: 1150 }, deviceScaleFactor: 2.4, colorScheme: 'light' }); await p.goto(base + 'tryon/'); await p.waitForFunction(() => window.__td, null, { timeout: 60000 });
    await p.addStyleTag({ content: '.card, #dock, #toast { opacity: 0 !important; } :root { --stage: #e8ebef !important; }' }); await p.evaluate(() => { __view.fold(true); document.querySelector('#tall').click(); __td.finish(); document.querySelector('#twhole').click(); }); await wait(p, 9000); await p.screenshot({ path: `${big}/rc100-all-components.png` }); await p.close();
    execFileSync('convert', [`${big}/rc100-all-components.png`, '-fuzz', '2%', '-trim', '+repage', '-bordercolor', '#DFE3E8', '-border', '130', `${big}/rc100-all-components.png`]);
    execFileSync('convert', [`${big}/rc100-all-components.png`, '-resize', '1400x', '-quality', '86', `${out}/components.webp`]);
  }
  const p = await b.newPage({ viewport: { width: 1200, height: 630 }, colorScheme: 'light' }); await p.goto(base + 'tryon/'); await p.waitForFunction(() => window.__td, null, { timeout: 60000 }); // link preview in chats
  await p.addStyleTag({ content: '.card, #dock, #toast { opacity: 0 !important; }' }); await p.evaluate(() => { __view.fold(true); __view.look('Three-quarter'); }); await wait(p, 1500); await p.screenshot({ path: '/tmp/preview.png' }); execFileSync('convert', ['/tmp/preview.png', '-fuzz', '2%', '-trim', '+repage', '-resize', '1120x560', '-background', '#dfe3e8', '-gravity', 'center', '-extent', '1200x630', '-quality', '86', `${out}/preview.jpg`]);
}
await b.close(); console.log('done');
