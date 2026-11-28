
const { chromium } = require('playwright-core');

async function publishPost() {
    const browser = await chromium.connectOverCDP('http://127.0.0.1:9222');
    const context = browser.contexts()[0];
    
    // Find the Square page
    let page = context.pages().find(p => p.url().includes('binance.com/en/square'));
    if (!page) {
        // Open new tab if not found
        page = await context.newPage();
        await page.goto('https://www.binance.com/en/square', { waitUntil: 'domcontentloaded' });
    }
    
    console.log('Page URL:', page.url());
    
    // Wait for composer
    await page.waitForSelector('[role="textbox"]', { timeout: 10000 });
    
    const postText = `🚀 $MAGMA LONG — Continuation Setup

📊 Análisis Técnico:
- Precio actual: $0.26317
- +14.23% 1h / +21.8% 4h / +33.19% 24h
- Vol spike 5.7x - fuerte momentum comprador
- Orderbook bullish (imb +0.07, bid > ask)
- Green candles 3/4 en 1h

🎯 Setup: Continuación de tendencia alcista
- Precio subiendo + Square bullish + Orderbook alineado
- Entrada DCA 30/30/40 en pullbacks a soporte

$MAGMA #MAGMA #BinanceFutures #Trading #Crypto #RiskManagement`;

    // Click Publicar button to open composer
    const publishBtn = await page.$('button:has-text("Publicar")');
    if (publishBtn) {
        await publishBtn.click();
        await page.waitForTimeout(1000);
    }
    
    // Fill composer via clipboard
    const textbox = await page.$('[role="textbox"]');
    if (textbox) {
        await textbox.focus();
        await page.keyboard.press('Control+A');
        await page.keyboard.press('Delete');
        
        // Paste via clipboard
        await page.evaluate((text) => {
            return navigator.clipboard.writeText(text);
        }, postText);
        
        await page.keyboard.press('Control+V');
        await page.waitForTimeout(500);
        
        // Dismiss tooltip if any
        await page.keyboard.press('Escape');
        await page.waitForTimeout(300);
        
        // Click the modal Publicar button (2nd one)
        const modalBtns = await page.$('button:has-text("Publicar")');
        const allBtns = await page.$$('button:has-text("Publicar")');
        if (allBtns.length >= 2) {
            await allBtns[1].click({ force: true });
            console.log('Clicked modal Publicar button');
        } else if (allBtns.length === 1) {
            await allBtns[0].click({ force: true });
            console.log('Clicked only Publicar button');
        }
        
        await page.waitForTimeout(2000);
        
        // Verify composer cleared
        const afterText = await textbox.innerText();
        console.log('Composer after:', afterText.length, 'chars');
        if (afterText.length < 5) {
            console.log('✅ POST SENT - composer cleared');
        } else {
            console.log('❌ POST MAY NOT HAVE SENT - composer still has text');
        }
    }
    
    await browser.close();
}

publishPost().catch(console.error);
