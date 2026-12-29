// node shot.mjs out-prefix 'js to run' [width height] : headless check with an animation fast-forward
import { chromium } from 'playwright-core';
import http from 'node:http'; import fs from 'node:fs'; import path from 'node:path';
const root = path.resolve('.'), types = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json', '.css': 'text/css', '.glb': 'model/gltf-binary' };
const srv = http.createServer((q, r) => { const u = q.url.split(/[?#]/)[0]; let f = u === '/' || u === '/rc100/tryon/' ? 'index.html' : u.replace('/rc100/tryon/', '').replace(/^\//, '');
  f = [path.join(root, 'dist', f), path.join(root, f), path.join(root, '../web', f), path.join(root, '../app', u.replace('/rc100/', ''))].find(p => fs.existsSync(p) && fs.statSync(p).isFile());
  if (!f) { r.writeHead(404); return r.end(); } r.writeHead(200, { 'content-type': types[path.extname(f)] ?? 'application/octet-stream' }); fs.createReadStream(f).pipe(r); }).listen(0);
await new Promise(r => srv.on('listening', r));
const shots = JSON.parse(process.argv[2]), b = await chromium.launch({ executablePath: '/usr/bin/google-chrome', args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
for (const s of shots) {
  const p = await b.newPage({ viewport: { width: s.w ?? 1360, height: s.h ?? 860 }, colorScheme: s.dark ? 'dark' : 'light', isMobile: !!s.mobile, hasTouch: !!s.mobile });
  p.on('console', m => { if (/error|warn/.test(m.type()) && !/GPU stall|GL Driver/.test(m.text())) console.log(s.out, m.type(), m.text()); }); p.on('pageerror', e => console.log(s.out, 'PAGEERROR', e.message));
  await p.goto(`http://localhost:${srv.address().port}/rc100/tryon/${s.hash ?? ''}`); await p.waitForFunction(() => window.__td, null, { timeout: 40000 }); await p.waitForTimeout(600);
  if (s.js) console.log(s.out, JSON.stringify(await p.evaluate(s.js))); await p.waitForTimeout(s.wait ?? 2500);
  if (s.js2) console.log(s.out, JSON.stringify(await p.evaluate(s.js2))); await p.waitForTimeout(s.js2 ? 1800 : 0);
  await p.evaluate(() => __view.draw()); await p.waitForTimeout(500);
  await p.screenshot({ path: s.out, fullPage: !!s.full }); await p.close();
}
await b.close(); srv.close();
