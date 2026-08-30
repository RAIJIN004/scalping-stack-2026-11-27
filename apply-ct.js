// apply-ct.js — Aplica a ofertas de Computrabajo usando el Chrome VIVO en 127.0.0.1:9222
// (sesion del usuario ya logueada). Conecta via CDP, NO lanza navegador nuevo.
// Uso: node apply-ct.js
const { chromium } = require('C:/Users/jhonv/AppData/Local/hermes/hermes-agent/node_modules/playwright');

const SEARCH_URLS = [
  'https://co.computrabajo.com/trabajo-de-auxiliar-en-bogota-dc-ciudad-sin-experiencia',
  'https://co.computrabajo.com/trabajo-de-libreria-en-bogota-dc-ciudad',
  'https://co.computrabajo.com/trabajo-de-universidad-en-bogota-dc-ciudad',
  'https://co.computrabajo.com/trabajo-de-biblioteca-en-bogota-dc-ciudad',
  'https://co.computrabajo.com/trabajo-de-museo-en-bogota-dc-ciudad',
  'https://co.computrabajo.com/trabajo-de-auxiliar-cultural-en-bogota-dc-ciudad',
  'https://co.computrabajo.com/trabajo-de-auxiliar-en-soacha-sin-experiencia',
];

// Palabras que descartan la oferta SI APARECEN EN EL TITULO (filtro rapido antes de abrir)
const TITLE_BAN = [
  'call center','contact center','teleoperador','telemarketing','asesor comercial','asesor de ventas',
  'ejecutivo comercial','ejecutivo de ventas','vendedor','vendedora','cajero','cajera','barista',
  'desarrollador','programador','ingeniero','cientifico','científico','datos','analista de datos',
  'ia ','inteligencia artificial','machine learning','software','full stack','frontend','backend',
  'farmacia','farmaceutic','enfermeria','enfermería','medico','médico','auxiliar de carnes','carnicero',
  'conductor','mensajero','bodega','logistica','logística','operario','produccion','producción',
  'servicios generales','aseo','limpieza','panaderia','panadería','carpinter','mecanico','mecánico',
  'discapacidad','incluyente','inclusiva','incluy','trabajador social','brigadista','barra','digitador',
  'archivo','archiv','documental','digitación','micribiolog','microbiología','ucip','revision',
  'instalacion','telecom','team leader','practicante','aprendiz','estudiante','practicas','pasant',
  'cobranza','cobro','diseno grafico','diseño gráfico','ux','ui','tutor','freelance','reclutador de campo',
];

const EXTRACT_JS = () => {
  const items = [];
  for (const c of document.querySelectorAll('a[href*="/ofertas-de-trabajo/oferta-"]')) {
    const card = c.closest('article,li');
    const t = (card ? (card.querySelector('[class*=title],h2,h3') || c) : c).textContent.trim().split('\n')[0].slice(0, 70);
    const meta = (card?.innerText || '').replace(/\n+/g, ' | ');
    items.push({ t, h: c.href.split('#')[0], already: /Postulado/i.test(meta), meta: meta.slice(0, 120) });
  }
  const seen = new Set();
  const out = [];
  for (const i of items) { if (!seen.has(i.h)) { seen.add(i.h); out.push(i); } }
  return out;
};

const VERIFY_APPLY_JS = () => {
  const t = (document.body.innerText || '');
  const ok = /sin experiencia|con o sin experiencia|no requiere experiencia|primer empleo|practicante|aprendiz/i.test(t);
  const pideExp = /(\d+)\s*(años?|meses)\s+de experiencia/i.test(t);
  if (!ok || pideExp) { const i = t.indexOf('Descripci'); return { descartada: true, motivo: pideExp ? 'pide experiencia' : 'no dice sin exp', desc: t.slice(i, i + 250) }; }
  const btns = [...document.querySelectorAll('a')].filter(b => (b.textContent || '').trim() === 'Aplicar' && !b.className.includes('hide'));
  if (!btns.length) return { ya: true };
  btns[0].click();
  return { aplicando: true };
};

const KQ_ANSWERS = [
  'Vivo en Soacha, Cundinamarca (Parque Campestre), con fácil desplazamiento diario a Bogotá.',
  'No estoy estudiando actualmente; disponibilidad completa de horario incluyendo fines de semana.',
  'Experiencia en apoyo a la gestión y atención al usuario en entidades públicas de Soacha (IMRDS y Secretaría Jurídica), manejo de ofimática e inglés intermedio-avanzado. Bachiller con estudios en Administración de Empresas en curso.',
];

const FILL_KQ_JS = (ans) => {
  const tas = [...document.querySelectorAll('textarea')];
  tas.forEach((ta, i) => {
    const s = Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype, 'value').set;
    s.call(ta, ans[i] || ans[2]);
    ta.dispatchEvent(new Event('input', { bubbles: true }));
  });
  const g = {};
  [...document.querySelectorAll('input[type=radio]')].forEach(r => { if (r.name.includes('ClosedQuestion') && !g[r.name]) g[r.name] = r; });
  Object.values(g).forEach(r => { r.click(); r.checked = true; r.dispatchEvent(new Event('change', { bubbles: true })); });
  const b = [...document.querySelectorAll('input[type=submit]')].find(x => (x.value || '').includes('Enviar mi HdV'));
  if (b) { b.click(); return 'enviado'; }
  return 'sin submit';
};

const sleep = ms => new Promise(r => setTimeout(r, ms));

(async () => {
  const browser = await chromium.connectOverCDP('http://127.0.0.1:9222');
  const contexts = browser.contexts();
  const context = contexts[0] || await browser.newContext();
  const page = context.pages()[0] || await context.newPage();

  const all = [];
  const seen = new Set();
  for (const url of SEARCH_URLS) {
    try {
      await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 30000 });
      await sleep(1500);
      const items = await page.evaluate(EXTRACT_JS);
      for (const it of items) {
        if (seen.has(it.h)) continue;
        seen.add(it.h);
        // filtro titulo
        const tl = it.t.toLowerCase();
        if (TITLE_BAN.some(b => tl.includes(b))) continue;
        if (it.already) continue;
        all.push(it);
      }
    } catch (e) { console.log('ERR extract', url, e.message); }
  }
  console.log('CANDIDATAS tras filtro titulo:', all.length);
  all.forEach((o, i) => console.log(`  [${i}] ${o.t}  | ${o.h}`));

  // Aplicar hasta 5
  let applied = 0, discarded = 0;
  const results = [];
  for (const off of all) {
    if (applied >= 5) break;
    try {
      await page.goto(off.h, { waitUntil: 'domcontentloaded', timeout: 30000 });
      await sleep(2000);
      const v = await page.evaluate(VERIFY_APPLY_JS);
      if (v.descartada) { discarded++; console.log('DESCARTADA:', off.t, '-', v.motivo); continue; }
      if (v.ya) { console.log('YA POSTULADO:', off.t); continue; }
      await sleep(3000);
      const u = page.url();
      if (/kq/.test(u)) {
        const r = await page.evaluate(FILL_KQ_JS, KQ_ANSWERS);
        await sleep(2500);
        const u2 = page.url();
        if (/postapply/.test(u2) || /Ya aplicaste/.test(await page.evaluate(() => document.body.innerText))) {
          applied++; results.push({ ok: true, t: off.t, via: 'kq' });
          console.log('APLICADA (kq):', off.t);
        } else { console.log('KQ sin confirmar:', off.t, '->', u2); }
      } else if (/postapply/.test(u) || /Ya aplicaste/.test(await page.evaluate(() => document.body.innerText))) {
        applied++; results.push({ ok: true, t: off.t, via: 'direct' });
        console.log('APLICADA (direct):', off.t);
      } else {
        console.log('No confirmado:', off.t, '->', u);
      }
    } catch (e) { console.log('ERR apply', off.t, e.message); }
  }
  console.log(`\nRESUMEN: aplicadas=${applied} descartadas_pide_exp=${discarded} candidatas=${all.length}`);
  await browser.close();
})().catch(e => { console.error('FATAL', e); process.exit(1); });
