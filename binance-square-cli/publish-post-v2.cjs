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
  const postText = `$RAYSOL LONG Futures activo 📈
Entry: $2.1005 | 20x | Qty: 4.5
PnL: +$0.19 (+2.0%)
TP: $2.25 | SL: $1.95

Score 95/100 en trend finder 🔥
Range 24h: 18.55% | Alpha: +9.19%
Orderbook bullish + streak 4 días

Gestión de riesgo: No perseguir TP, cerrar en señales de reversión
Trailing SL activado

#RAYSOL #BinanceFutures #Trading #RiskManagement #Crypto`;
  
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