// goto.js <url> — Abre <url> en el Chrome VIVO en 9222.
// Si el puerto esta caido, lanza Chrome con el perfil de automatizacion.
// NO depende del MCP de Playwright: usa playwright (Node) + connectOverCDP.
// Uso: node goto.js https://www.facebook.com
const { chromium } = require('C:/Users/jhonv/AppData/Local/hermes/hermes-agent/node_modules/playwright');
const http = require('http');
const { spawn } = require('child_process');
const fs = require('fs');

const URL = process.argv[2] || 'https://www.facebook.com';
const PORT = 9222;
const CHROME = 'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe';
const PROFILE = 'C:\\Users\\jhonv\\.opencode\\chrome-perfil';

function checkPort() {
  return new Promise((res) => {
    const r = http.get({ host: '127.0.0.1', port: PORT, path: '/json/version', timeout: 3000 }, (x) => { x.resume(); res(true); });
    r.on('error', () => res(false));
    r.on('timeout', () => { r.destroy(); res(false); });
  });
}
async function ensure() {
  if (await checkPort()) return;
  try { fs.rmSync(PROFILE + '\\SingletonLock', { force: true }); } catch (e) {}
  spawn(CHROME, ['--remote-debugging-port=' + PORT, '--user-data-dir=' + PROFILE, '--no-first-run', '--no-default-browser-check', '--remote-allow-origins=*', 'about:blank'], { detached: true, stdio: 'ignore' }).unref();
  for (let i = 0; i < 20; i++) { await new Promise(r => setTimeout(r, 1000)); if (await checkPort()) return; }
  throw new Error('Chrome no arranco en 9222');
}
(async () => {
  await ensure();
  const b = await chromium.connectOverCDP('http://127.0.0.1:' + PORT);
  const ctx = b.contexts()[0] || await b.newContext();
  const p = ctx.pages()[0] || await ctx.newPage();
  await p.goto(URL, { waitUntil: 'domcontentloaded', timeout: 30000 });
  await new Promise(r => setTimeout(r, 3000));
  console.log('OK URL:', p.url());
  console.log('OK TITLE:', await p.title());
  process.exit(0); // NO cierra Chrome (solo suelta la conexion CDP)
})().catch(e => { console.error('ERR', e.message); process.exit(1); });
