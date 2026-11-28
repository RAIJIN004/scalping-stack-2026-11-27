// Template: publish a Binance Square post via live Chrome CDP (9222).
// Copy to the project dir, create draft.txt next to it, run `node publish_post_template.cjs`.
// Verified parts: connectOverCDP, clipboard paste write, ensureTags, composer-clear check.
// OPEN BLOCKER (2026-08-30): the correct feed-composer "Post" target is NOT isolated —
// clicking `.bn-button__primary` (article composer) does NOT submit. See references/square_publish_cdp_diagnosis.md.
const fs = require('fs');
const path = require('path');
const pc = require('C:/Users/jhonv/AppData/Local/hermes/node/node_modules/@playwright/mcp/node_modules/playwright-core');
const draftPath = path.join(__dirname, 'draft.txt');
if (!fs.existsSync(draftPath)) { console.log('ERROR: draft.txt not found'); process.exit(1); }

// User rule 2026-08-30: every post MUST carry $CASH + #hashtags. Auto-inject if missing.
function ensureTags(text) {
  let t = text.trim();
  const m = t.match(/\$([A-Za-z]{2,})/);
  const coin = m ? m[1].toUpperCase() : 'SOL';
  if (!m) t = '$' + coin + '\n' + t;
  const wanted = ['#' + coin, '#Futures', '#BinanceSquare', '#Trading', '#Crypto'];
  if (coin === 'SOL') wanted.push('#Solana');
  const missing = wanted.filter(h => !t.includes(h));
  if (missing.length) t += '\n' + missing.join(' ');
  return t.trim();
}

const TEXT = ensureTags(fs.readFileSync(draftPath, 'utf8').replace(/\r\n/g, '\n').trim());
(async () => {
  let browser;
  try {
    browser = await pc.chromium.connectOverCDP('http://127.0.0.1:9222');
    const ctxs = browser.contexts();
    let page = null;
    for (const c of ctxs) for (const p of c.pages()) {
      const u = p.url();
      if (u.includes('binance.com') && u.toLowerCase().includes('square')) { page = p; break; }
    }
    if (!page) { page = await ctxs[0].newPage(); await page.goto('https://www.binance.com/en/square', { waitUntil: 'domcontentloaded', timeout: 15000 }); }
    await page.bringToFront().catch(() => {});
    await page.waitForTimeout(4000);
    const body = await page.evaluate(() => document.body.innerText.slice(0, 300));
    if (/log ?in|sign ?up/i.test(body)) { console.log('RESULT:NOT_LOGGED_IN'); await browser.close(); return; }
    const sels = ['div.tiptap.ProseMirror', '[contenteditable="true"]', 'textarea', 'div[role="textbox"]'];
    let box = null;
    for (const s of sels) { try { const e = page.locator(s).first(); if (await e.count() > 0) { box = e; break; } } catch (e) {} }
    if (!box) { console.log('RESULT:NO_COMPOSER'); await browser.close(); return; }
    await page.evaluate(tt => navigator.clipboard.writeText(tt), TEXT).catch(async () => {
      await page.evaluate(tt => { const ta = document.createElement('textarea'); ta.value = tt; document.body.appendChild(ta); ta.select(); document.execCommand('copy'); ta.remove(); }, TEXT);
    });
    await box.focus({ timeout: 8000 }).catch(() => {});
    await page.keyboard.press('Control+A');
    await page.keyboard.press('Delete');
    await page.keyboard.press('Control+V');
    await page.waitForTimeout(1200);
    const typed = await page.evaluate(() => {
      const el = document.querySelector('div.tiptap.ProseMirror') || document.querySelector('[contenteditable="true"]');
      return el ? (el.innerText || '').replace(/\s+/g, ' ').trim() : '';
    }).catch(() => '');
    console.log('TYPED_LEN:', typed.length);
    if (typed.length < 20) { console.log('RESULT:TEXT_NOT_WRITTEN'); await browser.close(); return; }
    // OPEN BLOCKER: .bn-button__primary is the ARTICLE composer; its Post silently no-ops.
    // Try the feed composer's Post instead (e.g. the 2nd button, or the create-post flow).
    const clicked = await page.evaluate(() => {
      const all = [...document.querySelectorAll('button')].filter(x => /post/i.test(x.innerText || ''));
      if (all.length > 1) { all[1].click(); return 'second'; }       // try 2nd Post button
      if (all.length === 1) { all[0].click(); return 'first'; }
      return false;
    }).catch(() => false);
    console.log('CLICKED:', clicked);
    await page.waitForTimeout(3500);
    const after = await page.evaluate(() => {
      const el = document.querySelector('div.tiptap.ProseMirror') || document.querySelector('[contenteditable="true"]');
      return el ? (el.innerText || '').replace(/\s+/g, ' ').trim() : '';
    }).catch(() => '');
    console.log('AFTER_LEN:', after.length);
    console.log(after.length < 5 ? 'RESULT:POSTED_OK (composer cleared)' : 'RESULT:NOT_SENT (composer still has text — submit blocker)');
    await browser.close();
  } catch (e) { console.log('ERROR:', e.message); if (browser) await browser.close().catch(() => {}); }
})();