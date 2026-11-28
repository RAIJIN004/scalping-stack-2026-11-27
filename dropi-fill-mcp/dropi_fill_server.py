#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Dropi Order Fill MCP - autollenado del modal Crear Orden de Dropi.

Conecta al Chrome del usuario via CDP (127.0.0.1:9222) y rellena el modal
"Enviar al cliente" de app.dropi.co.
"""

import json
import os
import re
import sys
import time
import traceback

try:
    import requests
    import websocket
except ImportError:
    requests = None
    websocket = None

CDP_BASE = os.environ.get("DROPI_CDP", "http://127.0.0.1:9222")
DROPI_HOST = "app.dropi.co"
WAIT_TIMEOUT = int(os.environ.get("DROPI_WAIT_TIMEOUT", "280"))

log = lambda *a: print(*a, file=sys.stderr, flush=True)


def _find_dropi_tab(prefer_product=False):
    tabs = requests.get(f"{CDP_BASE}/json/list", timeout=5).json()
    pages = [t for t in tabs if t.get("type") == "page"]
    dropi = [t for t in pages if DROPI_HOST in (t.get("url") or "")]
    if not dropi:
        raise RuntimeError(
            "No hay pestaña de app.dropi.co abierta. Abrela e inicia sesion primero."
        )
    if prefer_product:
        for t in dropi:
            if "product-details" in t["url"]:
                return t
    for t in dropi:
        if "/dashboard/" in t["url"]:
            return t
    return dropi[0]


# --- Identificacion del producto: SIEMPRE por ID, nunca por nombre ---
def _product_url(product_id: str, product_url: str = "") -> str:
    """URL canonica de la ficha del producto.

    El ID manda: /dashboard/product-details/<id>/x abre la ficha directa con un
    UNICO boton 'Enviar al cliente'. El nombre del producto es ambiguo (hay
    productos con nombres casi iguales) y en el Catalogo hay multiples
    'Enviar al cliente' por pagina -> abre el producto equivocado.
    """
    pid = (product_id or "").strip()
    if pid:
        return f"https://{DROPI_HOST}/dashboard/product-details/{pid}/x"
    return (product_url or "").strip()


def _id_from_url(url: str) -> str:
    m = re.search(r"/product-details/(\d+)", url or "")
    return m.group(1) if m else ""


class CDP:
    def __init__(self, ws_url, timeout=WAIT_TIMEOUT):
        self.ws = websocket.create_connection(ws_url, timeout=timeout)
        self.ws.settimeout(timeout)
        self._id = 0
        self._raw("Page.enable", timeout=30)
        self._raw("Runtime.enable", timeout=30)
        self._raw("Page.bringToFront", timeout=30)
        time.sleep(0.8)

    def _raw(self, method, params=None, timeout=None):
        self._id += 1
        mid = self._id
        msg = {"id": mid, "method": method}
        if params:
            msg["params"] = params
        self.ws.send(json.dumps(msg))
        t0 = time.time()
        limit = timeout or self.ws.timeout
        while time.time() - t0 < limit:
            try:
                resp = json.loads(self.ws.recv())
            except Exception:
                continue
            if resp.get("id") == mid:
                return resp
        return {"error": f"timeout en {method}"}

    def call(self, method, params=None, timeout=None):
        return self._raw(method, params, timeout=timeout)

    def js(self, expr, timeout=None):
        r = self._raw("Runtime.evaluate", {
            "expression": expr,
            "returnByValue": True,
            "awaitPromise": True,
        }, timeout=timeout)
        if "error" in r and str(r["error"]).startswith("timeout"):
            raise RuntimeError(r["error"])
        exc = r.get("exceptionDetails")
        if exc:
            raise RuntimeError(f"JS exception: {exc.get('text')}")
        return (r.get("result") or {}).get("result", {}).get("value")

    def click_native(self, x, y):
        for ev in ("mouseMoved", "mousePressed", "mouseReleased"):
            self._raw("Input.dispatchMouseEvent",
                      {"type": ev, "x": x, "y": y, "button": "left", "clickCount": 1},
                      timeout=30)
            time.sleep(0.05)

    def key(self, k, code, vk):
        for ev in ("keyDown", "keyUp"):
            self._raw("Input.dispatchKeyEvent", {
                "type": ev, "key": k, "code": code,
                "windowsVirtualKeyCode": vk, "nativeVirtualKeyCode": vk,
            }, timeout=30)
            time.sleep(0.05)

    def close(self):
        try:
            self.ws.close()
        except Exception:
            pass

# ============================ Payloads JS ============================
# Todos los payloads son IIFE que devuelven un objeto:
#   {steps:[], error?:str, _click?:{x,y}, ...campos extra}
# Python ejecuta el _click con raton NATIVO (Angular exige eventos reales).

# --- 1. Abrir el modal (idempotente) ---
_JS_OPEN = r"""
(async () => {
  const sleep = ms => new Promise(r => setTimeout(r, ms));
  if (document.querySelector('.p-dropdown-trigger')) {
    return { steps: ['modal ya estaba abierto'] };
  }
  const btn = [...document.querySelectorAll('button')]
      .find(b => /enviar al cliente/i.test(b.innerText || '') && /add-cart/i.test(b.className));
  if (!btn) return { error: 'no se encontro el boton "Enviar al cliente"' };
  btn.scrollIntoView({ block: 'center' });
  btn.click();
  let t0 = Date.now();
  while (Date.now() - t0 < 15000) {
    if (document.querySelector('.p-dropdown-trigger')) break;
    await sleep(300);
  }
  if (!document.querySelector('.p-dropdown-trigger')) {
    return { error: 'no se abrio el modal (sesion activa? pagina del producto?)' };
  }
  return { steps: ['modal abierto'] };
})()
"""

# --- 2. Geometria del trigger del dropdown de variacion ---
_JS_TRIG_GEOM = r"""
(() => {
  const t = document.querySelector('.p-dropdown-trigger');
  if (!t) return null;
  t.scrollIntoView({ block: 'center' });
  const r = t.getBoundingClientRect();
  return { x: r.x + r.width / 2, y: r.y + r.height / 2 };
})()
"""

# --- 3. Variacion elegida dentro del panel (con espera activa) ---
# Devuelve tambien el indice y si el item ya quedo visible sin scroll extra.
_JS_VAR_GEOM = r"""
(async () => {
  const sleep = ms => new Promise(r => setTimeout(r, ms));
  const rx = /TALLA:\s*__TALLA__\s*\/\s*COLOR:\s*__COLOR__/i;
  const t0 = Date.now();
  while (Date.now() - t0 < 12000) {
    const p = document.querySelector('.p-dropdown-panel');
    if (p) {
      const lis = [...p.querySelectorAll('li')];
      const idx = lis.findIndex(x => rx.test(x.innerText || ''));
      if (idx >= 0) {
        const li = lis[idx];
        li.scrollIntoView({ block: 'center' });
        await sleep(350);
        const vis2 = [...p.querySelectorAll('li')];
        const i2 = vis2.findIndex(x => rx.test(x.innerText || ''));
        const tgt = vis2[i2] || li;
        if (tgt.getBoundingClientRect().width > 0) {
          const r = tgt.getBoundingClientRect();
          return { x: r.x + r.width / 2, y: r.y + r.height / 2,
                   txt: (tgt.innerText || '').trim(),
                   items: vis2.map(x => (x.innerText || '').trim()) };
        }
      }
    }
    await sleep(400);
  }
  const p2 = document.querySelector('.p-dropdown-panel');
  return { items: p2 ? [...p2.querySelectorAll('li')].map(x => (x.innerText || '').trim()) : [] };
})()
"""

# --- 4. Items del panel (diagnostico) ---
_JS_PANEL_ITEMS = r"""
(() => {
  const p = document.querySelector('.p-dropdown-panel');
  if (!p) return 'NO_PANEL';
  return [...p.querySelectorAll('li')].map(l => (l.innerText || '').trim());
})()
"""

# --- 5. Texto del selector de variacion ---
_JS_DD_TEXT = r"""
(() => (document.querySelector('.p-dropdown')?.innerText || '').trim())()
"""


# --- 13b. Puntos de cierre del overlay del dropdown (sin resetear variacion) ---
_JS_CLOSE_POINTS = r"""
(() => {
  const vis = e => e && e.getBoundingClientRect && e.getBoundingClientRect().width > 0 &&
      getComputedStyle(e).display !== 'none' && getComputedStyle(e).visibility !== 'hidden';
  const out = {};
  const lab = document.querySelector('.p-dropdown-label');
  if (lab && vis(lab)) { const r = lab.getBoundingClientRect();
    out.label = { x: r.x + r.width/2, y: r.y + r.height/2 }; }
  const ov = [...document.querySelectorAll('.p-dropdown-panel, .p-component-overlay, [class*="overlay"]')].filter(vis);
  if (ov.length) { const r = ov[0].getBoundingClientRect();
    out.overlay = { x: r.x + r.width/2, y: r.y + r.height*0.80,
                    cls: ov[0].className, w: r.width, h: r.height }; }
  const mods = [...document.querySelectorAll('.modal-content, .modal-body, [class*="modal"]')].filter(vis);
  if (mods.length) {
    const big = mods.reduce((a, b) => {
      const ra = a.getBoundingClientRect(), rb = b.getBoundingClientRect();
      return (ra.width * ra.height >= rb.width * rb.height) ? a : b; });
    const r = big.getBoundingClientRect();
    out.modalBottom = { x: r.x + r.width/2, y: r.y + r.height - 6, cls: big.className };
  }
  return out;
})()
"""

# --- 13. Geometria del header del modal (para cerrar overlays con click) ---
_JS_MODAL_HEADER = r"""
(() => {
  const vis = e => e && e.getBoundingClientRect &&
      e.getBoundingClientRect().width > 0 &&
      getComputedStyle(e).display !== 'none';
  const modals = [...document.querySelectorAll('.modal, [class*="modal"]')].filter(vis);
  const wrap = [...document.querySelectorAll('.p-dropdown-panel')]
      .filter(vis)
      .map(p => {
        let n = p.parentElement;
        for (let i = 0; i < 6 && n; i++) {
          if (n.className && /modal/i.test(n.className)) return n;
          n = n.parentElement;
        }
        return document.body;
      })[0] || modals[0] || document.body;
  const title = wrap.querySelector('.modal-title, .modal-header, h1, h2, h3, h4');
  const tgt = title && vis(title) ? title : wrap;
  const r = tgt.getBoundingClientRect();
  return { x: r.x + Math.min(r.width - 8, 60), y: r.y + r.height / 2 };
})()
"""

# Helpers JS compartidos por las etapas de formulario.
_JS_HELPERS = r"""
  const sleep = ms => new Promise(r => setTimeout(r, ms));
  const setter = Object.getOwnPropertyDescriptor(
      window.HTMLInputElement.prototype, 'value').set;
  const setVal = (el, val) => {
    if (!el) return false;
    setter.call(el, val);
    el.dispatchEvent(new Event('input',  { bubbles: true }));
    el.dispatchEvent(new Event('change', { bubbles: true }));
    el.dispatchEvent(new KeyboardEvent('keyup', { bubbles: true, key: 'a' }));
    return true;
  };
  // offsetParent es null en inputs dentro de contenedores con filter/transform;
  // getBoundingClientRect es el filtro fiable de "visible".
  const vis = e => e && e.getBoundingClientRect &&
      e.getBoundingClientRect().width > 0 &&
      getComputedStyle(e).display !== 'none' &&
      getComputedStyle(e).visibility !== 'hidden';
  const liveInputs = () => [...document.querySelectorAll('input')].filter(vis);
  const byPh = ph => liveInputs().find(i => (i.placeholder || '').includes(ph));
  const acPanels = () => [...document.querySelectorAll(
      '.p-autocomplete-panel, [class*="autocomplete-panel"]')].filter(vis);
  const CFG = (window.__DROPI_CFG__ || {});
"""


# --- 6. Nombre / apellidos / telefono / correo ---
_JS_STAGE_CLIENT = r"""
(async () => {
  const OUT = { steps: [] };
__HELPERS__
  const okN = setVal(byPh('Nombres'), CFG.nombres);
  const okA = setVal(byPh('Apellidos'), CFG.apellidos);
  const okT = setVal(byPh('Número de teléfono'), CFG.telefono);
  // Correo: Angular exige uno valido para habilitar el envio.
  if (CFG.correo) {
    const c = byPh('Correo');
    if (c) setVal(c, CFG.correo);
  }
  await sleep(600);
  if (!(okN && okA && okT)) {
    OUT.error = 'no se pudieron llenar nombre/apellidos/telefono';
    return OUT;
  }
  OUT.steps.push('nombre/teléfono/correo ok');
  return OUT;
})()
""".replace("__HELPERS__", _JS_HELPERS)

# --- 7. Departamento (autocomplete, mismo run que ciudad) ---
_JS_STAGE_DEPTO = r"""
(async () => {
  const OUT = { steps: [] };
__HELPERS__
  const pick = async (termino, maxMs) => {
    const t0 = Date.now();
    while (Date.now() - t0 < maxMs) {
      await sleep(400);
      for (const p of acPanels()) {
        const li = [...p.querySelectorAll('li')]
            .find(x => new RegExp(termino, 'i').test(x.innerText || ''));
        if (li && li.getBoundingClientRect().width > 0) {
          li.scrollIntoView({ block: 'center' });
          const r = li.getBoundingClientRect();
          return { x: r.x + r.width / 2, y: r.y + r.height / 2,
                   txt: (li.innerText || '').trim() };
        }
      }
    }
    return null;
  };

  const dep = byPh('Departamento');
  if (!dep) { OUT.error = 'no se encontro el input de Departamento'; return OUT; }
  dep.focus();
  dep.dispatchEvent(new FocusEvent('focusin', { bubbles: true }));
  await sleep(500);
  setVal(dep, CFG.departamento);
  const hit = await pick(CFG.departamento, 10000);
  if (!hit) { OUT.error = 'no aparecio lista de departamentos'; return OUT; }
  OUT.steps.push('departamento: ' + hit.txt);
  OUT._click = hit;
  return OUT;
})()
""".replace("__HELPERS__", _JS_HELPERS)

# --- 8. Ciudad (autocomplete) ---
_JS_STAGE_CIUDAD = r"""
(async () => {
  const OUT = { steps: [] };
__HELPERS__
  for (let attempt = 0; attempt < 4; attempt++) {
    const inp = byPh('Ciudad');
    if (!inp) { await sleep(1500); continue; }
    inp.focus();
    inp.dispatchEvent(new FocusEvent('focusin', { bubbles: true }));
    await sleep(500);
    setVal(inp, CFG.ciudad);
    const t0 = Date.now();
    while (Date.now() - t0 < 10000) {
      await sleep(400);
      for (const p of acPanels()) {
        const li = [...p.querySelectorAll('li')]
            .find(x => new RegExp(CFG.ciudad, 'i').test(x.innerText || ''));
        if (li && li.getBoundingClientRect().width > 0) {
          li.scrollIntoView({ block: 'center' });
          const r = li.getBoundingClientRect();
          OUT.steps.push('ciudad: ' + (li.innerText || '').trim());
          OUT._click = { x: r.x + r.width / 2, y: r.y + r.height / 2 };
          return OUT;
        }
      }
    }
    const again = byPh('Ciudad');
    if (again) { setter.call(again, ''); again.dispatchEvent(new Event('input', { bubbles: true })); }
    await sleep(1200);
  }
  OUT.error = 'no aparecio lista de ciudades';
  return OUT;
})()
""".replace("__HELPERS__", _JS_HELPERS)

# --- 9. Direccion + transportadora ---
_JS_STAGE_DIR = r"""
(async () => {
  const OUT = { steps: [] };
__HELPERS__
  const dir = byPh('Dirección y complementos');
  if (!dir) { OUT.error = 'no se encontro el campo de direccion'; return OUT; }
  const full = CFG.barrio ? (CFG.direccion + ', ' + CFG.barrio) : CFG.direccion;
  setVal(dir, full);
  await sleep(600);
  OUT.steps.push('direccion ok');

  const cards = [...document.querySelectorAll('.card-logistic')].filter(vis);
  if (!cards.length) { OUT.error = 'no hay tarjetas de transportadora (falto cotizar?)'; return OUT; }
  const cardWanted = cards.find(c =>
      new RegExp(CFG.transportadora, 'i').test(c.innerText || ''));
  if (!cardWanted) {
    OUT.error = 'transportadora no encontrada. Disponibles: ' +
        JSON.stringify(cards.map(c => (c.innerText || '').replace(/\n/g, ' ').trim()));
    return OUT;
  }
  cardWanted.scrollIntoView({ block: 'center' });
  const r = cardWanted.getBoundingClientRect();
  OUT.steps.push('transportadora: ' + (cardWanted.innerText || '').replace(/\n/g, ' ').trim());
  OUT._click = { x: r.x + r.width / 2, y: r.y + r.height / 2 };
  return OUT;
})()
""".replace("__HELPERS__", _JS_HELPERS)

# --- 10. Modalidad de recaudo ---
_JS_STAGE_RECAUDO = r"""
(async () => {
  const OUT = { steps: [] };
__HELPERS__
  if (document.querySelector('.option-container.selected')) {
    OUT.steps.push('modalidad ya seleccionada');
    return OUT;
  }
  const conts = [...document.querySelectorAll('.option-container')].filter(vis);
  if (!conts.length) { OUT.error = 'no se encontraron opciones de recaudo'; return OUT; }
  const want = CFG.recaudo || 'Con Recaudo';
  const opt = conts.find(c => new RegExp(want, 'i').test(c.innerText || '')) || conts[0];
  opt.scrollIntoView({ block: 'center' });
  const r = opt.getBoundingClientRect();
  OUT._click = { x: r.x + r.width / 2, y: r.y + r.height / 2 };
  OUT.steps.push('modalidad: ' + (opt.innerText || '').replace(/\n/g, ' ').trim());
  return OUT;
})()
""".replace("__HELPERS__", _JS_HELPERS)

# --- 11. Estado del boton de envio ---
_JS_SEND = r"""
(() => {
  const vis = e => e && e.getBoundingClientRect &&
      e.getBoundingClientRect().width > 0 &&
      getComputedStyle(e).display !== 'none' &&
      getComputedStyle(e).visibility !== 'hidden';
  const btn = [...document.querySelectorAll('button')]
      .find(b => /enviar al cliente/i.test(b.innerText || '') && /default normal/i.test(b.className));
  if (!btn) return { error: 'no se encontro el boton Enviar al cliente del modal' };
  if (btn.disabled) {
    const dd = (document.querySelector('.p-dropdown')?.innerText || '').trim();
    const sel = document.querySelector('.option-container.selected');
    const card = [...document.querySelectorAll('.card-logistic')]
        .filter(vis).find(c => c.className.includes('active'));
    return { error: 'boton deshabilitado',
             diag: { variacion: dd, recaudo: sel ? 'OK' : 'FALTA',
                     carrier: card ? 'OK' : 'FALTA' } };
  }
  btn.scrollIntoView({ block: 'center' });
  const r = btn.getBoundingClientRect();
  return { _click: { x: r.x + r.width / 2, y: r.y + r.height / 2 }, steps: ['boton listo'] };
})()
"""

# --- 12. Verificacion post-envio ---
_JS_VERIFY = r"""
(async () => {
  const sleep = ms => new Promise(r => setTimeout(r, ms));
  const vis = e => e && e.getBoundingClientRect && e.getBoundingClientRect().width > 0;
  const modalOpen = !!document.querySelector('.p-dropdown-trigger');
  await sleep(2000);
  const toast = [...document.querySelectorAll('.p-toast, .toast, [class*="toast"]')]
      .filter(vis).map(t => (t.innerText || '').trim()).filter(Boolean);
  const bodyHit = /pedido|orden|cread|exito|enviado/i.test(document.body.innerText || '');
  return { modal_open: modalOpen, toast, body_hit: bodyHit };
})()
"""


# ======================= Funciones principales =======================
def select_variation(cdp, result, talla, color):
    """Elige la variacion en el dropdown PrimeNG del modal.

    Estrategia mixta, en orden:
      1) Click nativo en el trigger (abre el panel; un .click() JS no sirve).
      2) Click nativo en el <li> objetivo -> aplica la variacion, pero deja el
         panel abierto. Cerrar el overlay clickeando el LABEL del dropdown
         (unclick fuera del panel no resetea; un Escape SI resetea).
      3) Si el selector no refleja la variacion, reintentar hasta 3 veces.
    """
    import re as _re
    target = _re.compile(r"TALLA:\s*%s\s*/\s*COLOR:\s*%s"
                         % (_re.escape(talla), _re.escape(color)), _re.I)

    def _dd():
        return cdp.js(_JS_DD_TEXT, timeout=30) or ""

    def _ok():
        return bool(target.search(_dd()))

    def _panel_open():
        return cdp.js(_JS_PANEL_ITEMS, timeout=30) not in (None, "NO_PANEL")

    trig = cdp.js(_JS_TRIG_GEOM, timeout=30)
    if not trig:
        result["error"] = "no se encontro el trigger del dropdown de variacion"
        return None

    for intento in range(3):
        # --- abrir panel ---
        if _panel_open():
            cdp.key("Escape", "Escape", 27)
            time.sleep(0.8)
        cdp.click_native(trig["x"], trig["y"])
        t0 = time.time()
        while time.time() - t0 < 8 and not _panel_open():
            time.sleep(0.35)
        if not _panel_open():
            continue

        js = _JS_VAR_GEOM.replace("__TALLA__", talla).replace("__COLOR__", color)
        r1 = cdp.js(js, timeout=40)
        if not r1 or not r1.get("x"):
            continue

        # --- click nativo en el <li> ---
        cdp.click_native(r1["x"], r1["y"])
        time.sleep(2.0)

        # --- cerrar el overlay que deja el panel abierto ---
        # OJO: clickear el borde inferior del modal puede caer DENTRO del panel
        # y cambiar variaciones. La cabecera del modal es zona segura.
        if _panel_open():
            hdr = cdp.js(_JS_MODAL_HEADER, timeout=30) or {}
            if hdr.get("x"):
                cdp.click_native(hdr["x"], hdr["y"])
                time.sleep(1.5)
        if _panel_open():
            pts = cdp.js(_JS_CLOSE_POINTS, timeout=30) or {}
            for name in ("label", "overlay"):
                c = pts.get(name)
                if not c:
                    continue
                cdp.click_native(c["x"], c["y"])
                time.sleep(1.2)
                if not _panel_open():
                    break

        if _ok() and not _panel_open():
            result["variacion"] = r1.get("txt", f"{talla}/{color}")
            result.setdefault("steps", []).append("variacion " + result["variacion"])
            return r1

        log("  · variacion no quedo (dd=%r, panel=%s) -> reintento %d"
            % (_dd()[:40], _panel_open(), intento + 1))

    result["error"] = (f"no se pudo fijar la variacion {talla}/{color}; "
                       f"el selector quedo en {_dd()[:60]!r}")
    return None


def list_variations(url: str = "") -> dict:
    """Abre el modal del producto y devuelve las variaciones disponibles."""
    if websocket is None:
        return {"error": "falta dependencia: pip install websocket-client"}
    tab = _find_dropi_tab(prefer_product=True)
    cdp = CDP(tab["webSocketDebuggerUrl"])
    try:
        if url and "product-details" in url and url not in (tab.get("url") or ""):
            cdp.call("Page.navigate", {"url": url}, timeout=60)
            time.sleep(10)
        cdp.js(_JS_OPEN, timeout=60)
        time.sleep(1.5)
        trig = cdp.js(_JS_TRIG_GEOM, timeout=30)
        items = []
        if trig:
            cdp.click_native(trig["x"], trig["y"])
            time.sleep(2.5)
            items = cdp.js(_JS_PANEL_ITEMS, timeout=30) or []
        return {"url": tab.get("url"), "variaciones": items}
    finally:
        cdp.close()


def fill_order(
    nombres: str,
    apellidos: str,
    telefono: str,
    departamento: str,
    ciudad: str,
    direccion: str,
    barrio: str = "",
    notas: str = "",
    talla: str = "L",
    color: str = "Negro",
    transportadora: str = "Envia",
    recaudo: str = "Con Recaudo",
    correo: str = "",
    send: bool = True,
    product_id: str = "",
    product_url: str = "",
) -> dict:
    """Rellena el modal de Dropi y (opcionalmente) envia la orden.

    `product_id` es el ID del producto (ej. "1760100"). Es el identificador
    fiable: el nombre es ambiguo y el Catalogo muestra varios 'Enviar al
    cliente' por pagina. Sin ID se cae a `product_url` (compatibilidad).
    """
    if websocket is None:
        return {"error": "falta dependencia: pip install websocket-client"}

    url = _product_url(product_id, product_url)
    if not url:
        return {"error": "falta product_id (el ID del producto, ej. '1760100'). "
                         "No se usa el nombre: es ambiguo."}
    pid = _id_from_url(url) or (product_id or "").strip()

    if not correo:
        slug = re.sub(r"[^a-z0-9]+", ".",
                      f"{nombres}.{apellidos}".lower()).strip(".") or "cliente"
        tail = telefono[-4:] if telefono else "0000"
        correo = f"{slug}.{tail}@viangelo.shop"

    cfg = {
        "nombres": nombres, "apellidos": apellidos, "telefono": telefono,
        "departamento": departamento, "ciudad": ciudad, "direccion": direccion,
        "barrio": barrio, "notas": notas, "transportadora": transportadora,
        "recaudo": recaudo, "correo": correo,
    }
    result = {"ok": False, "steps": [], "correo_usado": correo, "product_id": pid}

    tab = _find_dropi_tab(prefer_product=True)
    cdp = CDP(tab["webSocketDebuggerUrl"])
    try:
        if url not in (tab.get("url") or ""):
            cdp.call("Page.navigate", {"url": url}, timeout=60)
            time.sleep(10)

        # Verificar que la ficha es del producto correcto (el ID manda).
        _chk = cdp.js(
            "({url: location.href, id: !!document.body.innerText.includes('%s')})" % pid,
            timeout=30) or {}
        if not _chk.get("id"):
            _chk2 = cdp.js(
                "document.title + '|' + location.href", timeout=30) or ""
            if pid not in _chk2:
                result["error"] = ("la ficha no corresponde al producto %s "
                                   "(pagina: %s)" % (pid, (_chk2 or "")[:120]))
                return result

        cdp.js(f"window.__DROPI_CFG__ = {json.dumps(cfg, ensure_ascii=False)};", timeout=30)

        def stage(name, code):
            r = cdp.js(code, timeout=200)
            if not r:
                result["error"] = f"sin respuesta del navegador en {name}"
                return False
            if r.get("error"):
                result["error"] = r["error"]
                return False
            result["steps"] += r.get("steps", [])
            if r.get("_click"):
                cdp.click_native(r["_click"]["x"], r["_click"]["y"])
                time.sleep(2.8)
            return True

        # 1. abrir modal
        r = cdp.js(_JS_OPEN, timeout=100)
        if not r or r.get("error"):
            result["error"] = (r or {}).get("error", "sin respuesta")
            return result
        result["steps"] += r.get("steps", [])

        # 2-5. formulario
        for name, code in (
                ("cliente", _JS_STAGE_CLIENT),
                ("departamento", _JS_STAGE_DEPTO),
                ("ciudad", _JS_STAGE_CIUDAD),
                ("direccion/transportadora", _JS_STAGE_DIR),
                ("recaudo", _JS_STAGE_RECAUDO)):
            if not stage(name, code):
                return result

        # 6. variacion al final (los clicks previos la resetean)
        if not select_variation(cdp, result, talla, color):
            return result

        # 7. envio
        s = None
        for intento in range(3):
            s = cdp.js(_JS_SEND, timeout=60)
            if not s:
                result["error"] = "sin respuesta del navegador"
                return result
            if s.get("_click"):
                break
            log("  · reintentando desbloqueo:",
                json.dumps(s.get("diag"), ensure_ascii=False))
            for code in (_JS_STAGE_RECAUDO, _JS_STAGE_DIR):
                rr = cdp.js(code, timeout=180)
                c = (rr or {}).get("_click")
                if c:
                    cdp.click_native(c["x"], c["y"])
                    time.sleep(2.5)
            time.sleep(2.0)
        else:
            result["error"] = "boton Enviar al cliente deshabilitado"
            if s:
                result["diag"] = s.get("diag")
            return result

        if send:
            cdp.click_native(s["_click"]["x"], s["_click"]["y"])
            time.sleep(15)
            result["verificacion"] = cdp.js(_JS_VERIFY, timeout=60)
            result["ok"] = True
            result["steps"].append("orden enviada")
        else:
            result["ok"] = True
            result["steps"].append("formulario listo (no enviado)")

        return result
    except Exception as e:
        result["error"] = f"{type(e).__name__}: {e}"
        result["trace"] = traceback.format_exc()
        return result
    finally:
        cdp.close()


def buscar_producto(product_id: str) -> dict:
    """Abre la ficha del producto por ID y devuelve titulo + variaciones.

    Uso: dropi_buscar_producto(product_id="1760100") -> verifica que existe
    ANTES de crear la orden. Nunca buscar por nombre.
    """
    if websocket is None:
        return {"error": "falta dependencia: pip install websocket-client"}
    pid = (product_id or "").strip()
    if not pid:
        return {"error": "falta product_id (ej. '1760100'). No se busca por nombre."}
    url = _product_url(pid)
    tab = _find_dropi_tab(prefer_product=True)
    cdp = CDP(tab["webSocketDebuggerUrl"])
    try:
        if url not in (tab.get("url") or ""):
            cdp.call("Page.navigate", {"url": url}, timeout=60)
            time.sleep(11)
        info = cdp.js(r"""
        (() => {
          const txt = document.body.innerText || '';
          const title = (document.querySelector('h1, h2, [class*="title"]')?.innerText || '').trim();
          return {url: location.href, tieneId: txt.includes('%s'), titulo: title};
        })()
        """ % pid, timeout=30) or {}
        vars_ = []
        trig = None
        try:
            # _JS_OPEN solo clickea si el modal NO esta abierto; si ya lo esta
            # no hace nada, asi que pedimos el trigger igualmente.
            cdp.js(_JS_OPEN, timeout=90)
            time.sleep(2)
            trig = cdp.js(_JS_TRIG_GEOM, timeout=30)
            if trig:
                for _ in range(3):  # a veces el 1er click solo hace focus
                    cdp.click_native(trig["x"], trig["y"])
                    t0 = time.time()
                    while time.time() - t0 < 6:
                        time.sleep(0.5)
                        v = cdp.js(_JS_PANEL_ITEMS, timeout=30)
                        if isinstance(v, list) and v:
                            vars_ = v
                            break
                    if vars_:
                        break
                if not isinstance(vars_, list):
                    vars_ = []
        except Exception:
            pass
        if isinstance(vars_, str):
            vars_ = []
        return {"product_id": pid, "url": info.get("url", url),
                "encontrado": bool(info.get("tieneId")), "titulo": info.get("titulo", ""),
                "variaciones": vars_}
    finally:
        cdp.close()


def status() -> dict:
    """Estado del canal CDP y pestañas de Dropi."""
    try:
        tabs = requests.get(f"{CDP_BASE}/json/list", timeout=5).json()
    except Exception as e:
        return {"cdp_ok": False, "error": str(e)}
    pages = [t for t in tabs if t.get("type") == "page"]
    dropi = [t for t in pages if DROPI_HOST in (t.get("url") or "")]
    return {
        "cdp_ok": True,
        "pestanas_dropi": [{"title": t.get("title"), "url": t.get("url")} for t in dropi],
        "total_pestanas": len(pages),
    }


# =========================== Servidor MCP ===========================
def main_mcp():
    from mcp.server import Server as _Srv
    from mcp.server.stdio import stdio_server

    app = _Srv("dropi-fill")

    @app.list_tools()
    async def _list():
        return [{
            "name": "dropi_buscar_producto",
            "description": (
                "PASO 1: busca un producto en Dropi por su ID y devuelve titulo y "
                "variaciones (talla/color). Identificar SIEMPRE por ID: el nombre "
                "es ambiguo y el catalogo muestra varios 'Enviar al cliente' por "
                "pagina. Requiere Chrome vivo en 127.0.0.1:9222 con sesion de "
                "app.dropi.co iniciada."
            ),
            "inputSchema": {
                "type": "object",
                "properties": {
                    "product_id": {"type": "string",
                                   "description": "ID numerico del producto, ej. '1760100'"},
                },
                "required": ["product_id"],
            },
        }, {
            "name": "dropi_crear_orden",
            "description": (
                "Crea un pedido en Dropi rellenando automaticamente el modal "
                "'Crear Orden' (variacion, cliente, direccion, transportadora, "
                "recaudo) mediante Chrome CDP. Requiere Chrome vivo en "
                "127.0.0.1:9222 con sesion de app.dropi.co iniciada. "
                "Pasa SIEMPRE product_id (el ID del producto); no se admite "
                "buscar por nombre."
            ),
            "inputSchema": {
                "type": "object",
                "properties": {
                    "nombres":          {"type": "string"},
                    "apellidos":        {"type": "string"},
                    "telefono":         {"type": "string"},
                    "departamento":     {"type": "string"},
                    "ciudad":           {"type": "string"},
                    "direccion":        {"type": "string"},
                    "barrio":           {"type": "string"},
                    "notas":            {"type": "string"},
                    "talla":            {"type": "string", "default": "L"},
                    "color":            {"type": "string", "default": "Negro"},
                    "transportadora":   {"type": "string", "default": "Envia"},
                    "recaudo":          {"type": "string", "default": "Con Recaudo"},
                    "correo":           {"type": "string"},
                    "send":             {"type": "boolean", "default": True},
                    "product_id":       {"type": "string",
                                         "description": "ID numerico del producto, ej. '1760100'. OBLIGATORIO."},
                    "product_url":      {"type": "string"},
                },
                "required": ["nombres", "apellidos", "telefono",
                             "departamento", "ciudad", "direccion", "product_id"],
            },
        }, {
            "name": "dropi_list_variations",
            "description": "Lista las variaciones (talla/color) del producto abierto en Dropi.",
            "inputSchema": {
                "type": "object",
                "properties": {"url": {"type": "string"}},
            },
        }, {
            "name": "dropi_estado",
            "description": "Estado del CDP y las pestañas de Dropi abiertas.",
            "inputSchema": {"type": "object", "properties": {}},
        }]

    @app.call_tool()
    async def _call(name, arguments):
        import asyncio
        a = arguments or {}
        try:
            if name == "dropi_buscar_producto":
                return await asyncio.to_thread(buscar_producto, a.get("product_id", ""))
            if name == "dropi_crear_orden":
                return await asyncio.to_thread(
                    fill_order,
                    a.get("nombres", ""), a.get("apellidos", ""),
                    a.get("telefono", ""), a.get("departamento", ""),
                    a.get("ciudad", ""), a.get("direccion", ""),
                    a.get("barrio", ""), a.get("notas", ""),
                    a.get("talla", "L"), a.get("color", "Negro"),
                    a.get("transportadora", "Envia"), a.get("recaudo", "Con Recaudo"),
                    a.get("correo", ""), bool(a.get("send", True)),
                    a.get("product_id", ""), a.get("product_url", ""),
                )
            if name == "dropi_list_variations":
                return await asyncio.to_thread(list_variations, a.get("url", ""))
            if name == "dropi_estado":
                return await asyncio.to_thread(status)
            return {"error": f"tool desconocida: {name}"}
        except Exception as e:
            return {"error": f"{type(e).__name__}: {e}",
                    "trace": traceback.format_exc()}

    import anyio
    async def _run():
        async with stdio_server() as (reader, writer):
            await app.run(reader, writer, app.create_initialization_options())

    anyio.run(_run)


# ============================ CLI directo ============================
def main_cli(argv):
    import argparse
    p = argparse.ArgumentParser(prog="dropi_fill_server",
                                description="Autollenado del modal Crear Orden de Dropi")
    sub = p.add_subparsers(dest="cmd")

    c = sub.add_parser("fill", help="Rellena y envia una orden")
    for arg, kw in [("--nombres", {"required": True}),
                    ("--apellidos", {"required": True}),
                    ("--telefono", {"required": True}),
                    ("--departamento", {"required": True}),
                    ("--ciudad", {"required": True}),
                    ("--direccion", {"required": True})]:
        c.add_argument(arg, **kw)
    c.add_argument("--barrio", default="")
    c.add_argument("--notas", default="")
    c.add_argument("--talla", default="L")
    c.add_argument("--color", default="Negro")
    c.add_argument("--transportadora", default="Envia")
    c.add_argument("--recaudo", default="Con Recaudo")
    c.add_argument("--correo", default="")
    c.add_argument("--precio", default="")
    c.add_argument("--no-send", action="store_true")
    c.add_argument("--url", default="")
    c.add_argument("--id", default="",
                   help="ID numerico del producto (ej. 1760100). Recomendado.")

    b = sub.add_parser("buscar", help="Verifica un producto por ID y lista variaciones")
    b.add_argument("--id", required=True, help="ID numerico del producto, ej. 1760100")

    sub.add_parser("vars").add_argument("--url", default="")

    sub.add_parser("status")

    a = p.parse_args(argv)

    if a.cmd == "fill":
        out = fill_order(
            a.nombres, a.apellidos, a.telefono, a.departamento, a.ciudad,
            a.direccion, a.barrio, a.notas, a.talla, a.color,
            a.transportadora, a.recaudo, a.correo, not a.no_send,
            a.id or "", a.url or "")
    elif a.cmd == "buscar":
        out = buscar_producto(a.id)
    elif a.cmd == "vars":
        out = list_variations(a.url)
    elif a.cmd == "status":
        out = status()
    else:
        p.print_help()
        return 2
    print(json.dumps(out, indent=2, ensure_ascii=False))
    return 0 if out.get("ok", out.get("cdp_ok", "variaciones" in out)) else 1


if __name__ == "__main__":
    if "--mcp" in sys.argv:
        main_mcp()
    else:
        sys.exit(main_cli(sys.argv[1:]))
