// node shared/render/render.mjs job.json     set up once: cd shared/render && npm install && npm run build
// File paths inside the job are relative to the folder the command is started from. Needs playwright with Chromium.
// job: [{manifest, dir, out, view:{az,el,dist,target,fov}, only:[], hide:[], ghost:[], width, height, water, labels:[{text,at}], offsets:{name:[x,y,z]}}]
import fs from 'node:fs'; import path from 'node:path'; import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';
const load = () => { for (const base of [import.meta.url, '/opt/node22/lib/node_modules/']) { try { return createRequire(base)('playwright'); } catch {} } throw new Error('playwright not found: npm install playwright'); };
const { chromium } = load();
const [,, jobFile, bundle = path.join(path.dirname(fileURLToPath(import.meta.url)), 'bundle.js')] = process.argv; const jobs = JSON.parse(fs.readFileSync(jobFile));
const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const pg = await b.newPage(); pg.on('pageerror', e => console.error('page', e.message));
await pg.setContent('<style>body{margin:0;font:600 15px Inter,Arial,sans-serif}</style><body></body>'); await pg.addScriptTag({ path: bundle }); await pg.waitForFunction('window.ready');
for (const j of jobs) {
  let man = j.manifest ? JSON.parse(fs.readFileSync(j.manifest)) : j.parts; const dir = j.dir || path.dirname(j.manifest);
  const match = (n, l) => l.some(x => x.endsWith('*') ? n.startsWith(x.slice(0, -1)) : n === x);
  if (j.only) man = man.filter(p => match(p.name, j.only)); if (j.hide) man = man.filter(p => !match(p.name, j.hide));
  const parts = man.map(p => ({ ...p, b64: fs.readFileSync(path.join(dir, p.file)).toString('base64'), offset: j.offsets?.[p.name] }));
  const w = j.width || 1600, h = j.height || 900; await pg.setViewportSize({ width: w, height: h });
  const lab = await pg.evaluate(x => window.renderScene(x), { ...j, parts, width: w, height: h });
  if (lab.length) await pg.evaluate(({ lab, w, h }) => {
    const sv = document.createElementNS('http://www.w3.org/2000/svg', 'svg'); sv.setAttribute('width', w); sv.setAttribute('height', h); sv.style.cssText = 'position:absolute;left:0;top:0';
    const L = lab.filter(l => l.x < w / 2).sort((a, b) => a.y - b.y), R = lab.filter(l => l.x >= w / 2).sort((a, b) => a.y - b.y); let out = '';
    for (const [side, set] of [['l', L], ['r', R]]) { let y = 30; for (const l of set) { const ty = Math.min(Math.max(l.y, y), h - 20 - 30 * 0); y = ty + 30; const x = side === 'l' ? 16 : w - 16; const anc = side === 'l' ? 'start' : 'end';
      const tw = l.text.length * 8.4 + 8; const ex = side === 'l' ? x + tw : x - tw; out += `<path d="M${ex} ${ty}L${l.x} ${l.y}" stroke="#0b3c5d" stroke-width="1.4" fill="none"/><circle cx="${l.x}" cy="${l.y}" r="3.5" fill="#d1495b"/><text x="${x}" y="${ty + 5}" text-anchor="${anc}" fill="#0b2239" stroke="#f4f6f8" stroke-width="4" paint-order="stroke">${l.text}</text>`; } }
    sv.innerHTML = out; document.body.style.position = 'relative'; document.body.appendChild(sv); }, { lab, w, h });
  fs.mkdirSync(path.dirname(j.out), { recursive: true }); await pg.screenshot({ path: j.out }); console.log(j.out);
}
await b.close();
