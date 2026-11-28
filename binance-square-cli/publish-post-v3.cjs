const { chromium } = require('playwright-core');

async function publishToSquare() {
  const browser = await chromium.connectOverCDP('http://127.0.0.1:9222');
  
  // Open a FRESH tab to Square (bypasses cookie banner on existing tabs)
  const squarePage = await browser.contexts()[0].newPage();
  
  // Navigate with initScript to hide OneTrust cookie banner
  await squarePage.goto('https://www.binance.com/es/square', { 
    waitUntil: 'domcontentloaded',
    initScript: `
      const style = document.createElement('style');
      style.textContent = '#onetrust-consent-sdk, .onetrust-pc-dark-filter { display: none !important; }';
      document.head.appendChild(style);
    `
  });
  
  await squarePage.waitForLoadState('networkidle');
  await squarePage.waitForTimeout(3000);
  
  // Check if we're on the login page
  const isLogin = await squarePage.locator('text=Log In, text=Iniciar sesión').count() > 0;
  if (isLogin) {
    console.log('On login page, clicking Continue with Google...');
    await squarePage.click('button:has-text("Continue with Google")');
    await squarePage.waitForLoadState('networkidle');
    await squarePage.waitForTimeout(5000);
  }
  
  // Wait for composer to be ready
  console.log('Waiting for composer...');
  await squarePage.waitForSelector('[role="textbox"]', { timeout: 20000 });
  
  const composer = squarePage.locator('[role="textbox"]').first();
  await composer.focus();
  await squarePage.waitForTimeout(500);
  
  // Clear and type our post
  const postText = `$RAYSOL LONG: Orderbook analysis para SL 📊

Current: $2.1407 | PnL: +$0.18 (+1.9%)
No TP/SL/Trailing activos ⚠️

MUROS DE BIDS (soporte clave):
• 2.1317 → 2,215
• 2.1296 → 2,114
• 2.1293 → 2,008
• 2.1252 → 5,693 🟢 MAJOR WALL
• 2.1246 → 1,412

SL sugerido: $2.1245 (debajo muro 5.7k)
TP1: $2.18 | TP2: $2.22
Trailing: activar tras +1.5%

Entrada DCA 30/30/40 completada
Score 95/100 | Range 18.55% | Bullish book

Gestión: No perseguir TP, trailing SL obligatorio

#RAYSOL #BinanceFutures #OrderbookAnalysis #RiskManagement #Trading`;
  
  console.log('Writing post via clipboard...');
  await squarePage.evaluate((text) => {
    navigator.clipboard.writeText(text);
  }, postText);
  
  await composer.press('Control+A');
  await composer.press('Delete');
  await composer.press('Control+V');
  
  // Dismiss any tooltip
  await squarePage.keyboard.press('Escape');
  await squarePage.waitForTimeout(500);
  
  // Click the SECOND 'Publicar' button (the one in the modal)
  console.log('Clicking Publicar button...');
  const publishButtons = await squarePage.locator('button:has-text("Publicar")').all();
  console.log(`Found ${publishButtons.length} Publicar buttons`);
  
  if (publishButtons.length >= 2) {
    await publishButtons[1].click({ force: true });
  } else if (publishButtons.length === 1) {
    await publishButtons[0].click({ force: true });
  }
  
  await squarePage.waitForTimeout(3000);
  
  // Verify post was sent (composer should be empty)
  const composerText = await composer.innerText();
  console.log('Composer text after publish:', composerText);
  console.log('Post sent:', composerText.length < 5 ? 'YES' : 'NO');
  
  await browser.close();
}

publishToSquare().catch(console.error);