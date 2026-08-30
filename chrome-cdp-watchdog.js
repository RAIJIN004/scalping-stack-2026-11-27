// chrome-cdp-watchdog.js — Mantiene Chrome con CDP en 127.0.0.1:9222 siempre vivo.
// Si el puerto cae (cierras Chrome manualmente, se congela, etc.), lo relanza
// con el perfil de automatizacion. Diseno para correr en bucle (ver .cmd).
const http = require('http');
const { spawn } = require('child_process');

const PORT = 9222;
const CHECK_MS = 15000;
const CHROME = 'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe';
const PROFILE = 'C:\\Users\\jhonv\\.opencode\\chrome-perfil';

function checkPort() {
  return new Promise((resolve) => {
    const req = http.get({ host: '127.0.0.1', port: PORT, path: '/json/version', timeout: 3000 }, (res) => {
      res.resume();
      resolve(true);
    });
    req.on('error', () => resolve(false));
    req.on('timeout', () => { req.destroy(); resolve(false); });
  });
}

function clearLock() {
  const fs = require('fs');
  const lock = PROFILE + '\\SingletonLock';
  try { if (fs.existsSync(lock)) fs.rmSync(lock, { force: true }); } catch (e) {}
}

async function launch() {
  clearLock();
  console.log('[' + new Date().toISOString() + '] Chrome caido en 9222. Relanzando...');
  const p = spawn(CHROME, [
    '--remote-debugging-port=' + PORT,
    '--user-data-dir=' + PROFILE,
    '--no-first-run', '--no-default-browser-check',
    '--remote-allow-origins=*', 'about:blank'
  ], { detached: true, stdio: 'ignore' });
  p.unref();
  // esperar a que el puerto suba
  for (let i = 0; i < 20; i++) {
    await new Promise(r => setTimeout(r, 1000));
    if (await checkPort()) { console.log('[' + new Date().toISOString() + '] Chrome CDP listo en 9222'); return; }
  }
  console.log('[' + new Date().toISOString() + '] ADVERTENCIA: Chrome no levanto tras relanzar.');
}

(async () => {
  console.log('[' + new Date().toISOString() + '] Watchdog CDP iniciado (puerto ' + PORT + ')');
  while (true) {
    const up = await checkPort();
    if (!up) await launch();
    await new Promise(r => setTimeout(r, CHECK_MS));
  }
})();
