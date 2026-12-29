// Where each piece goes when the bike is laid out: node layout.mjs <page url>   -> sheet.json (run again after adding or reshaping parts)
import { createRequire } from 'node:module'; import fs from 'node:fs'; import { execFileSync } from 'node:child_process';
const { chromium } = createRequire(process.cwd() + '/')('playwright-core'); execFileSync('node_modules/.bin/esbuild', ['layout-tool.js', '--bundle', '--format=iife', '--outfile=/tmp/layout-tool.js', '--log-level=error']);
const b = await chromium.launch({ executablePath: process.env.CHROME ?? '/usr/bin/google-chrome', args: ['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] }), p = await b.newPage();
await p.goto(process.argv[2]); await p.waitForFunction(() => window.__td, null, { timeout: 60000 }); await p.addScriptTag({ path: '/tmp/layout-tool.js' }); fs.writeFileSync('/tmp/flat.json', JSON.stringify(await p.evaluate(() => __flat(__td)))); await b.close();
console.log(execFileSync('python3', ['layout.py', '/tmp/flat.json', 'sheet.json'], { encoding: 'utf8' }));
