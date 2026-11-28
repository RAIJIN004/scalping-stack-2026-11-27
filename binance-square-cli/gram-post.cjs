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
  
  // Clear and type our post - GRAMUSDT LONG
  const gramText = `$GRAMUSDT LONG Futures activo 📈
Entry: $1.7110 | 20x | Qty: 10
PnL: -$0.4399999 (-2.57%)
Trailing SL: 0.8% callbackRate (activate: 1.677000)
No TP/SL activos ⚠️
Trailing SL obligatorio tras entrada

Gestión de riesgo: No perseguir TP, trailing SL activado
DCA listo si es necesario

#GRAMUSDT #BinanceFutures #Trading #RiskManagement #Crypto`;
  
  await squarePage.evaluate((text) => {
    navigator.clipboard.writeText(text);
  }, gramText);
  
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