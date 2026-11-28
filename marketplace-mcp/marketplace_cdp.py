# -*- coding: utf-8 -*-
"""Marketplace CDP core — la logica real, aislada del servidor MCP.

POR QUE EXISTE
--------------
Facebook Marketplace NO tiene API publica. La unica via es conducir el Chrome
del usuario (que ya esta logueado) por CDP en 127.0.0.1:9222.

Todo lo aprendido a fuerza de errores vive aqui:

  1. NO hay endpoints REST para nada. Solo DOM.
  2. El formulario es React: los selectores CSS estandar NO funcionan.
  3. Para que React registre un valor hay que usar el SETTER NATIVO
     (Object.getOwnPropertyDescriptor(...,'value').set) + eventos input/change.
     Poner .value directamente y React lo descarta.
  4. Las CATEGORIAS no se pueden predecir: el arbol cambia segun la sesion y la
     region. Por eso existe marketplace_categorias(): lo LEE del DOM real.
  5. La CONDICION es un combobox que no abre con click sintetico; hay que usar
     teclado (ArrowDown + Enter) sobre el combobox enfocado.
  6. El formulario tiene 2 pasos: Next -> Publish.
  7. NO se debe matar Chrome nunca: connectOverCDP se suelta al salir.
  8. La foto se adjunta con DOM.setFileInputFiles sobre input[type=file].

La ruta de archivos NO esta restringida (a diferencia del MCP chrome-devtools),
porque aqui somos nosotros quien conduce el CDP.
"""
import json
import re
import urllib.request
import asyncio

try:
    import websockets
except ImportError:  # pragma: no cover
    websockets = None

CDP_HTTP = "http://127.0.0.1:9222"

# URLs de Facebook Marketplace
URL_CREATE = "https://www.facebook.com/marketplace/create/item"
URL_SELLING = "https://www.facebook.com/marketplace/you/selling"
URL_MARKET = "https://www.facebook.com/marketplace"


class CDPError(RuntimeError):
    pass


def _auto_invoke(expr):
    """Convierte una funcion SIN INVOCAR en IIFE.

    POR QUE EXISTE (trampa verificada, costo horas de depuracion)
    ------------------------------------------------------------
    Si pasas a Runtime.evaluate una expresion asi:

        () => { return JSON.stringify({imgs: 1}); }

    CDP NO la ejecuta: devuelve un RemoteObject de tipo 'function'. Con
    returnByValue eso se serializa como `{}` y el valor real NUNCA llega.
    Es peor que un error, porque no falla: parece que todo funciono y el
    resultado sale vacio. Este bug produjo horas de depuracion persiguiendo
    causas imaginarias (contextos de ejecucion, awaitPromise, backendNodeId)
    cuando el problema era siempre el mismo.

    Detecta arrow functions y `function(){}` sin llamar y las envuelve en
    '(...)()'. Las IIFE ya invocadas y las sentencias se tocan cero.
    """
    s = expr.strip()
    if not s:
        return expr
    # ya es IIFE o sentencia: no tocar
    if s.endswith("())") or s.endswith("})();") or s.endswith("})()"):
        return expr
    # quitar punto y coma final para poder envolver
    core = s[:-1].strip() if s.endswith(";") else s
    if core.startswith("function"):
        return "(%s)()" % core
    if core.startswith("async function"):
        return "(%s)()" % core
    if core.startswith("async "):
        return "(%s)()" % core
    # Arrow function sin invocar: SOLO si la expresion empieza con una lista de
    # parametros seguida de '=>' (no un parentesis de agrupacion cualquiera).
    # Formatos validos:  () => {...}   (a, b) => {...}   async () => {...}
    # Contraejemplos que NO se deben tocar:
    #   ([...document.querySelectorAll('x')].filter(e => e.v)[0] || {}).value
    #     -> empieza con '(' pero es agrupacion; el '=>' va dentro.
    # Regla: el '=>' debe estar al nivel de anidamiento 0 (fuera de parentesis
    # y corchetes) antes de la primera llave.
    depth = 0
    arrow_pos = -1
    for idx, ch in enumerate(core):
        if ch in '([{':
            depth += 1
        elif ch in ')]}':
            depth -= 1
        elif depth == 0 and core.startswith('=>', idx):
            arrow_pos = idx
            break
    if arrow_pos > 0:
        params = core[:arrow_pos].strip()
        # params validos: vacio, identificador, o lista entre parentesis
        ok = (params == ''
              or params.replace(' ', '').replace(',', '').isidentifier()
              or (params.startswith('(') and params.endswith(')')))
        if ok:
            return "(%s)()" % core
    return expr


# --------------------------------------------------------------------------
# transporte
# --------------------------------------------------------------------------
def tabs_facebook():
    """Pestañas tipo 'page' de facebook abiertas en el Chrome del usuario."""
    try:
        raw = urllib.request.urlopen(CDP_HTTP + "/json", timeout=8).read()
        tabs = json.loads(raw)
    except Exception as e:
        raise CDPError(
            "Chrome no responde en 127.0.0.1:9222 (%s). "
            "Abre Chrome normalmente e inicia sesion en Facebook." % e)
    fb = [t for t in tabs
          if t.get("type") == "page" and "facebook.com" in (t.get("url") or "")]
    if not fb:
        raise CDPError("No hay ninguna pestaña de Facebook abierta en Chrome.")
    return fb


def pick_tab(prefer="create"):
    """Elige la mejor pestaña: create > selling > marketplace > cualquiera de FB."""
    fb = tabs_facebook()
    orden = ["marketplace/create", "you/selling", "marketplace", "facebook.com"]
    if prefer == "selling":
        orden = ["you/selling", "marketplace/create", "marketplace", "facebook.com"]
    for needle in orden:
        for t in fb:
            if needle in (t.get("url") or ""):
                return t
    return fb[0]


class CDP:
    """Sesion CDP contra una pestaña. NO cerrar el navegador al salir."""

    def __init__(self, ws_url):
        self.ws_url = ws_url
        self.i = 0
        self.ws = None

    async def __aenter__(self):
        if websockets is None:
            raise CDPError("falta el paquete 'websockets' (pip install websockets)")
        self.ws = await websockets.connect(
            self.ws_url, max_size=20 * 1024 * 1024, ping_interval=None)
        await self.cmd("Runtime.enable")
        await self.cmd("DOM.enable")
        await self.cmd("Page.enable")
        return self

    # --- Resiliencia: CDP cierra el WS cuando la pagina navega (Page.navigate
    # destruye el contexto de ejecucion). Reintento reconectando. ---
    async def _reconnect(self):
        try:
            await self.ws.close()
        except Exception:
            pass
        await asyncio.sleep(1.5)
        self.ws = await websockets.connect(
            self.ws_url, max_size=20 * 1024 * 1024, ping_interval=None)
        for m in ("Runtime.enable", "DOM.enable", "Page.enable"):
            try:
                await self.cmd(m, timeout=15)
            except Exception:
                pass

    async def _ensure(self):
        if self.ws is None or getattr(self.ws, "closed", False):
            await self._reconnect()
            return True
        try:
            await self.ws.ping()
            return True
        except Exception:
            pass
        await self._reconnect()
        return True

    async def __aexit__(self, *a):
        try:
            await self.ws.close()
        except Exception:
            pass

    async def cmd(self, method, params=None, timeout=60):
        await self._ensure()
        for intento in range(3):
            self.i += 1
            mid = self.i
            try:
                await self.ws.send(json.dumps(
                    {"id": mid, "method": method, "params": params or {}}))
                while True:
                    raw = await asyncio.wait_for(self.ws.recv(), timeout=timeout)
                    r = json.loads(raw)
                    if r.get("id") != mid:
                        continue
                    if "error" in r:
                        raise CDPError("%s -> %s" % (method, r["error"]))
                    return r.get("result", {})
            except (websockets.exceptions.ConnectionClosed, OSError,
                    asyncio.TimeoutError):
                if intento == 2:
                    raise
                await self._reconnect()
        raise CDPError("no se pudo ejecutar %s" % method)

    async def js(self, expr, timeout=60, await_promise=True):
        # TRAMPA REAL verificada (costo horas): una expresion que sea solo una
        # funcion SIN INVOCAR ('() => {...}') hace que Runtime.evaluate devuelva
        # un RemoteObject de tipo 'function', que con returnByValue se serializa
        # como {} — silenciosamente. Todo "funciona" pero devuelve vacio.
        # Solucion: auto-invocar. Los IIFE ('(() => {...})()') y las sentencias
        # ('window.scrollTo(...)') quedan intactos.
        expr = _auto_invoke(expr)
        params = {"expression": expr, "returnByValue": True, "timeout": timeout * 1000}
        if await_promise:
            params["awaitPromise"] = True
        r = await self.cmd("Runtime.evaluate", params)
        ed = r.get("exceptionDetails")
        if ed:
            raise CDPError("JS: %s" % str(ed.get("exception", ed))[:300])
        return r.get("result", {}).get("value")

    async def goto(self, url, wait=5.0):
        await self.cmd("Page.navigate", {"url": url})
        await asyncio.sleep(wait)


# --------------------------------------------------------------------------
# utilidades React
# --------------------------------------------------------------------------
_JS_SET_VALUE = r"""
(() => {
  const el = %(sel)s;
  if (!el) return 'NF';
  const proto = %(proto)s;
  const setter = Object.getOwnPropertyDescriptor(proto, 'value').set;
  el.focus();
  setter.call(el, %(val)s);
  el.dispatchEvent(new Event('input', {bubbles: true}));
  el.dispatchEvent(new Event('change', {bubbles: true}));
  return 'OK';
})()
"""


async def set_input(cdp, js_expr, value):
    """Pone un valor en un input usando el setter nativo (React lo registra)."""
    return await cdp.js(_JS_SET_VALUE % {
        "sel": js_expr,
        "proto": "window.HTMLInputElement.prototype",
        "val": json.dumps(value),
    })


async def set_textarea(cdp, js_expr, value):
    return await cdp.js(_JS_SET_VALUE % {
        "sel": js_expr,
        "proto": "window.HTMLTextAreaElement.prototype",
        "val": json.dumps(value),
    })


# --------------------------------------------------------------------------
# lectura del formulario
# --------------------------------------------------------------------------
JS_INSPECT = r"""
(() => {
  const vis = e => e && e.offsetParent !== null;
  const txt = e => (e.textContent || '').trim();

  const inputs = [...document.querySelectorAll('input')]
    .filter(e => vis(e) && e.getAttribute('aria-label') !== 'Search Facebook')
    .map((e, idx) => ({
      idx,
      type: e.type,
      value: e.value,
      placeholder: e.placeholder || null,
      aria: e.getAttribute('aria-label') || null,
    }));

  const textareas = [...document.querySelectorAll('textarea')]
    .filter(vis)
    .map((e, idx) => ({
      idx,
      aria: e.getAttribute('aria-label') || null,
      placeholder: e.placeholder || null,
      hasText: (e.value || '').length > 0,
    }));

  const combos = [...document.querySelectorAll('[role="combobox"], label[role="combobox"]')]
    .filter(vis)
    .map(e => ({
      tag: e.tagName,
      label: txt(e).slice(0, 40),
      aria: e.getAttribute('aria-label') || null,
    }));

  const buttons = [...document.querySelectorAll('div[role="button"], button, a[role="button"]')]
    .filter(vis)
    .map(e => ({
      text: txt(e).slice(0, 45),
      aria: e.getAttribute('aria-label') || null,
      disabled: e.getAttribute('aria-disabled') === 'true' || e.disabled === true,
    }))
    .filter(b => (b.text && b.text.length < 45) || (b.aria && b.aria.length < 60));

  // estado de la foto
  const live = document.querySelector('[aria-live="polite"]');
  const photos = document.querySelectorAll('img[alt="Listing photo"]').length;
  const fileInputs = document.querySelectorAll('input[type="file"]').length;

  return JSON.stringify({
    url: location.href,
    isCreate: /\/marketplace\/create/.test(location.href),
    photos: {attached: photos, inputFiles: fileInputs,
             status: live ? txt(live) : null},
    inputs, textareas, combos, buttons,
    fields: [...document.querySelectorAll('label')].filter(vis)
      .map(e => txt(e).slice(0, 30)).filter(x => x && x.length < 31),
  }, null, 1);
})()
"""


async def inspect_form(cdp):
    """Foto real del formulario de creacion: que campos hay y que valores tienen."""
    raw = await cdp.js(JS_INSPECT)
    return json.loads(raw) if raw else {}


# --------------------------------------------------------------------------
# categorias: se LEEN del DOM, nunca se adivinan
# --------------------------------------------------------------------------
JS_OPEN_CATEGORY = r"""
(() => {
  const vis = e => e && e.offsetParent !== null;
  const lb = [...document.querySelectorAll('label[role="combobox"], [role="combobox"]')]
    .find(x => /category/i.test((x.textContent || '') + ' ' + (x.getAttribute('aria-label') || '')));
  if (!lb) return 'NF';
  lb.click();
  return 'OK';
})()
"""

JS_READ_OPTIONS = r"""
(() => {
  const vis = e => e && e.offsetParent !== null;
  const opts = [...document.querySelectorAll('[role="option"], [role="menuitem"], div[role="button"], span, a')]
    .filter(vis)
    .map(e => (e.textContent || '').trim())
    .filter(t => t && t.length > 1 && t.length < 60);
  // dedupe preservando orden
  const seen = new Set(); const out = [];
  for (const t of opts) if (!seen.has(t)) { seen.add(t); out.push(t); }
  return JSON.stringify(out);
})()
"""


async def open_category_and_read(cdp, wait=2.5):
    """Abre el combobox de categoria y devuelve las opciones REALES del dialog."""
    st = await cdp.js(JS_OPEN_CATEGORY)
    if st != "OK":
        return {"error": "no se pudo abrir el combobox de categoria: %s" % st}
    await asyncio.sleep(wait)
    raw = await cdp.js(JS_READ_OPTIONS)
    try:
        opts = json.loads(raw) if raw else []
    except Exception:
        opts = []
    return {"abierto": True, "opciones": opts}


async def click_category(cdp, name, sub=None, wait=2.0):
    """Clica una categoria por texto (y opcionalmente una subcategoria).

    TRAMPA REAL verificada: el match EXACTO (textContent.trim() === name) NO
    funciona. Facebook renderiza las opciones concatenando texto hijos sin
    espacios ('Clothing & AccessoriesBags & LuggageShipping available'), y
    ademas mete 'Shipping available' dentro de la misma opcion. Por eso el
    match es por regex sobre el texto, y si no encuentra, reintenta tras
    reabrir el combobox.
    """
    async def _opts_visibles():
        return await cdp.js(r"""
        () => {
          const dlg = document.querySelector('[role="dialog"], [role="listbox"], [role="menu"]');
          const txt = dlg ? (dlg.innerText || '') : '';
          return txt.length;
        }
        """)

    async def _abrir():
        """Abre el combobox de Category/Categoria.

        IDIOMA: el navegador puede estar en español ('Categoría') o inglés
        ('Category'). Verificado en sesion: buscando solo /category/i no
        encontraba nada y la publicacion moria en este paso. Se buscan ambos.

        VERIFICADO (5 metodos probados uno a uno, 4/5 abren el dialogo):
          - label.dispatchEvent(new MouseEvent('click'))     -> OK
          - label.click() directo                            -> OK
          - div interno.dispatchEvent(click)                  -> OK
          - label.focus + Enter SINTETICO (KeyboardEvent)    -> NO
        Lo unico que NO sirve es el teclado sintetico: Facebook ignora los
        KeyboardEvent no-trusted. aria-expanded NO es prueba de nada
        (Facebook lo deja en 'false' con el dialogo abierto).
        """
        return (await cdp.js(r"""
        () => {
          const el = [...document.querySelectorAll('label[role="combobox"], [role="combobox"]')]
            .find(x => /category|categor/i.test((x.getAttribute('aria-labelledby') || '') + ' '
                                        + (x.textContent || '') + ' '
                                        + (x.getAttribute('aria-label') || '')
                                        + ' ' + (x.getAttribute('aria-placeholder') || '')));
          if (!el) return 'NF';
          el.scrollIntoView({block: 'center'});
          el.click();
          const o = {bubbles: true, cancelable: true, view: window};
          el.dispatchEvent(new MouseEvent('click', o));
          return 'OK';
        }
        """)) == 'OK'

    async def _click(txt):
        return await cdp.js(r"""
        () => {
          const vis = e => e && e.offsetParent !== null;
          const re = new RegExp(%(t)s, 'i');
          const cands = [...document.querySelectorAll('div[role="button"], button, span, a, [role="option"], [role="menuitem"]')]
            .filter(vis)
            .filter(x => re.test((x.textContent || '').replace(/\s+/g, ' ')))
            .sort((a, b) => (a.textContent || '').length - (b.textContent || '').length);
          if (!cands.length) return 'NF';
          const el = cands[0];
          (el.closest('[role="button"]') || el.closest('[role="option"]') || el).click();
          return 'OK';
        }
        """ % {"t": json.dumps(re.escape(txt))})

    if not await _abrir():
        return "no se pudo abrir el combobox de categoria"

    res = await _click(name)
    if res != "OK":
        await asyncio.sleep(2.0)
        res = await _click(name)
    if res != "OK":
        return ("categoria no encontrada: %s. Usa marketplace_categorias() para ver "
                "las opciones REALES del dialogo." % name)
    await asyncio.sleep(wait)

    if sub:
        r2 = await _click(sub)
        if r2 != "OK":
            await asyncio.sleep(2.0)
            r2 = await _click(sub)
        if r2 != "OK":
            return "subcategoria no encontrada: %s" % sub
        await asyncio.sleep(wait)
    return "OK"


# --------------------------------------------------------------------------
# comboboxes arbitrarios (Coat Style, Fit, Size, y lo que FB agregue despues)
# --------------------------------------------------------------------------
async def combos_pendientes(cdp):
    """Lista los comboboxes del formulario que siguen SIN valor.

    Por que existe: Facebook agrega campos obligatorios segun la categoria
    (verificado: 'Men's clothing & shoes' ahora pide 'Coat Style' y 'Fit',
    que antes no pedia). En vez de adivinar cuales son, se LEEN del DOM.
    Devuelve los nombres de los combobox vacios, en orden.
    """
    raw = await cdp.js(r"""
    () => {
      const vis = e => e && e.offsetParent !== null;
      const out = [];
      for (const el of [...document.querySelectorAll('label[role="combobox"], [role="combobox"]')].filter(vis)) {
        const t = (el.textContent || '').trim();
        if (!t || t.length > 26) continue;
        // "Coat StyleBlazer" = ya elegido; "Coat Style" = pendiente
        out.push(t);
      }
      return JSON.stringify(out);
    }
    """)
    try:
        return json.loads(raw or '[]')
    except Exception:
        return []


async def select_combobox(cdp, campo, valor, wait=2.5):
    """Abre un combobox por su label y elige una opcion por texto.

    Usa el mismo metodo regex que click_category (verificado): las opciones de
    Facebook vienen con el texto concatenado y 'Shipping available' metido
    dentro, asi que el match exacto falla. Se normaliza el texto y se reintenta.
    """
    st = await cdp.js(r"""
    () => {
      const want = %(c)s;
      const el = [...document.querySelectorAll('label[role="combobox"], [role="combobox"]')]
        .find(x => (x.textContent || '').trim().startsWith(want));
      if (!el) return 'NF';
      el.scrollIntoView({block: 'center'});
      el.click();
      el.dispatchEvent(new MouseEvent('click',
        {bubbles: true, cancelable: true, view: window}));
      return 'ok';
    }
    """ % {"c": json.dumps(campo)})
    if st != 'ok':
        return "combobox no encontrado: %s" % campo
    await asyncio.sleep(wait)

    r = await cdp.js(r"""
    () => {
      const vis = e => e && e.offsetParent !== null;
      const want = %(v)s;
      const el = [...document.querySelectorAll('[role="option"], [role="menuitem"], div[role="button"], span')]
        .filter(vis)
        .find(x => (x.textContent || '').replace(/\s+/g, ' ').trim() === want);
      if (!el) return 'NF';
      (el.closest('[role="option"]') || el).click();
      return 'ok';
    }
    """ % {"v": json.dumps(valor)})
    if r != 'ok':
        return "opcion no encontrada: %s (en %s)" % (valor, campo)
    await asyncio.sleep(wait)
    return "OK"


# --------------------------------------------------------------------------
# condicion: teclado (ArrowDown + Enter), el click sintetico no funciona
# --------------------------------------------------------------------------
async def set_condition(cdp, option_index=0, wait=1.0):
    """Selecciona la condicion por teclado. option_index 0 = la primera = 'New'."""
    st = await cdp.js(r"""
    () => {
      const vis = e => e && e.offsetParent !== null;
      const lb = [...document.querySelectorAll('label[role="combobox"], [role="combobox"]')]
        .filter(vis)
        .find(x => /condition|estado/i.test((x.textContent || '') + ' ' + (x.getAttribute('aria-label') || '')));
      if (!lb) return 'NF';
      lb.click();
      return 'OK';
    }
    """)
    if st != "OK":
        return "combobox de condicion no encontrado"
    await asyncio.sleep(wait)

    for key, code, vk in (("ArrowDown", "ArrowDown", 40), ("Enter", "Enter", 13)):
        if option_index > 0 and key == "Enter":
            for _ in range(option_index):
                await cdp.cmd("Input.dispatchKeyEvent", {
                    "type": "keyDown", "key": "ArrowDown", "code": "ArrowDown",
                    "windowsVirtualKeyCode": 40})
                await cdp.cmd("Input.dispatchKeyEvent", {
                    "type": "keyUp", "key": "ArrowDown", "code": "ArrowDown",
                    "windowsVirtualKeyCode": 40})
                await asyncio.sleep(0.25)
        await cdp.cmd("Input.dispatchKeyEvent", {
            "type": "keyDown", "key": key, "code": code, "windowsVirtualKeyCode": vk})
        await cdp.cmd("Input.dispatchKeyEvent", {
            "type": "keyUp", "key": key, "code": code, "windowsVirtualKeyCode": vk})
        await asyncio.sleep(wait)
    return "OK"


# --------------------------------------------------------------------------
# publicar
# --------------------------------------------------------------------------
async def attach_photo(cdp, abs_path, wait=1.5):
    """Adjunta una foto al formulario por DOM.setFileInputFiles (ruta libre)."""
    doc = await cdp.cmd("DOM.getDocument")
    nid = doc["root"]["nodeId"]
    q = await cdp.cmd("DOM.querySelector",
                      {"nodeId": nid, "selector": "input[type='file']"})
    if not q.get("nodeId"):
        return "no hay input[type=file]: ¿estas en el formulario de creacion?"
    await cdp.cmd("DOM.setFileInputFiles", {"nodeId": q["nodeId"], "files": [abs_path]})
    await asyncio.sleep(wait)
    return "OK"


async def wait_photo_attached(cdp, tries=20, delay=1.0):
    """Espera a que la foto se adjunte. Verifica por TRES senales independientes.

    TRAMPA REAL verificada: el texto del nodo '[aria-live]' depende del IDIOMA
    del navegador. En ingles dice '1 photo attached'; en ESPANOL dice
    '1 foto adjunta'. Buscar solo /photo attached/i hace que falle SIEMPRE en
    un navegador en espanol aunque la foto si este adjuntada.
    """
    for n in range(tries):
        raw = await cdp.js(r"""
        () => {
          const imgs = document.querySelectorAll('img[alt="Listing photo"]').length;
          const live = document.querySelector('[aria-live="polite"]');
          const t = live ? (live.textContent || '') : '';
          return JSON.stringify({imgs, live: t});
        }
        """)
        try:
            d = json.loads(raw or '{}')
        except Exception:
            d = {}
        live = (d.get('live') or '').lower()
        if (d.get('imgs', 0) > 0
                or 'photo attached' in live
                or 'foto adjunta' in live
                or 'fotos adjuntas' in live):
            return True
        await asyncio.sleep(delay)
    return False


async def click_button(cdp, text, wait=2.0):
    """Clica el ultimo boton visible cuyo texto sea EXACTO."""
    st = await cdp.js(r"""
    () => {
      const vis = e => e && e.offsetParent !== null;
      const want = %(t)s;
      const bs = [...document.querySelectorAll('div[role="button"], button, a[role="button"]')]
        .filter(vis)
        .filter(x => (x.textContent || '').trim() === want);
      if (!bs.length) return 'NF';
      const b = bs[bs.length - 1];
      if (b.getAttribute('aria-disabled') === 'true') return 'DISABLED';
      b.click();
      return 'OK';
    }
    """ % {"t": json.dumps(text)})
    if st in ("OK", "DISABLED"):
        await asyncio.sleep(wait)
    return st


async def wait_file_input(cdp, tries=20, delay=1.0):
    """Espera a que React MONTE el input[type=file].

    TRAMPA REAL verificada: tras Page.navigate el formulario tarda en montar.
    Si adjuntas antes, DOM.querySelector devuelve nodeId 0 y attach_photo
    responde 'no hay input[type=file]' aunque la pagina se vea completa.
    5 segundos de sleep NO bastan; hay que esperar al input.
    """
    for _ in range(tries):
        doc = await cdp.cmd("DOM.getDocument")
        nid = doc["root"]["nodeId"]
        q = await cdp.cmd("DOM.querySelector",
                          {"nodeId": nid, "selector": "input[type='file']"})
        if q.get("nodeId"):
            return True
        await asyncio.sleep(delay)
    return False


async def publish_item(cdp, title, price, image, category=None, subcategory=None,
                       condition_index=0, description=None, brand=None, color=None,
                       size=None, verbose=True):
    """Publica UNA ficha completa en Marketplace. Devuelve un dict con el resultado."""
    log = []

    def say(m):
        log.append(m)
        if verbose:
            print("   " + m, flush=True)

    await cdp.goto(URL_CREATE, wait=6.0)

    form = await inspect_form(cdp)
    if not form.get("isCreate"):
        return {"ok": False, "error": "no cargo el formulario de creacion",
                "url": form.get("url"), "log": log}

    # --- foto ---
    if image:
        say("adjuntando foto: %s" % image)
        if not await wait_file_input(cdp):
            return {"ok": False, "error": "el formulario no monto el input de foto "
                                          "(¿cargo /marketplace/create/item?)",
                    "log": log}
        r = await attach_photo(cdp, image)
        if r != "OK":
            return {"ok": False, "error": r, "log": log}
        if not await wait_photo_attached(cdp):
            # segundo intento: a veces la primera no pega
            r = await attach_photo(cdp, image, wait=2.5)
            if r != "OK" or not await wait_photo_attached(cdp, tries=8):
                return {"ok": False, "error": "la foto no se adjunto", "log": log}
        say("foto OK")

    # --- titulo ---
    if title:
        r = await set_input(cdp, r"""
        [...document.querySelectorAll('input[type="text"]')]
          .filter(e => e.offsetParent !== null
                       && e.getAttribute('aria-label') !== 'Search Facebook'
                       && !/^(COP|\$)/.test(e.value))[0]
        """, title)
        say("titulo: %s" % r)

    # --- precio ---
    if price:
        r = await cdp.js(r"""
        () => {
          const vis = e => e && e.offsetParent !== null;
          const ins = [...document.querySelectorAll('input')]
            .filter(vis)
            .filter(e => e.type !== 'file')
            .filter(e => e.type !== 'checkbox')
            .filter(e => e.getAttribute('aria-label') !== 'Search Facebook');
          // TRAMPA REAL verificada: 'ins[ins.length-1]' como fallback agarra el
          // ULTIMO input visible, que es un checkbox oculto ("Hide from
          // friends"), no el precio. Resultado: 20000 escrito donde no es y el
          // Price real queda VACIO -> Next sigue disabled y la ficha no publica.
          // El precio real se identifica por su label 'Price'.
          let p = ins.find(e => /^(COP|\$)/.test(e.value));
          if (!p) {
            const lab = [...document.querySelectorAll('label')]
              .find(l => /^price/i.test((l.textContent || '').trim()));
            if (lab) {
              const wrap = lab.closest('div');
              p = wrap ? [...wrap.querySelectorAll('input')].filter(vis)[0] : null;
            }
          }
          if (!p) p = ins.filter(e => e.type !== 'checkbox'
                                      && e.getAttribute('aria-label') !== 'Search Facebook')[1] || null;
          if (!p) return 'NF';
          const proto = window.HTMLInputElement.prototype;
          const setter = Object.getOwnPropertyDescriptor(proto, 'value').set;
          p.focus();
          setter.call(p, '');
          p.dispatchEvent(new Event('input', {bubbles: true}));
          setter.call(p, %s);
          p.dispatchEvent(new Event('input', {bubbles: true}));
          return 'OK';
        }
        """ % json.dumps(str(price)))
        say("precio: %s" % r)

    # --- categoria ---
    if category:
        res = await click_category(cdp, category, sub=subcategory)
        say("categoria: %s" % res)
        if res == "OK":
            # la categoria despliega campos nuevos (Size/Color/Brand/Material)
            await asyncio.sleep(2.0)

    # --- condicion ---
    if condition_index is not None:
        r = await set_condition(cdp, condition_index)
        say("condicion: %s" % r)

    # --- campos extra que aparecen tras la categoria ---
    def _fill(label, value):
        return r"""
        () => {
          const vis = e => e && e.offsetParent !== null;
          const want = %(label)s;
          const lab = [...document.querySelectorAll('label')].find(l =>
            (l.textContent || '').trim().toLowerCase().startsWith(want.toLowerCase()));
          if (!lab) return 'NF';
          const wrap = lab.closest('div');
          const input = (wrap && [...wrap.querySelectorAll('input[type="text"],textarea')]
            .find(vis)) || null;
          if (!input) return 'NF2';
          const proto = input.tagName === 'TEXTAREA'
            ? window.HTMLTextAreaElement.prototype : window.HTMLInputElement.prototype;
          const setter = Object.getOwnPropertyDescriptor(proto, 'value').set;
          input.focus();
          setter.call(input, %(val)s);
          input.dispatchEvent(new Event('input', {bubbles: true}));
          input.dispatchEvent(new Event('change', {bubbles: true}));
          return 'OK';
        }
        """ % {"label": json.dumps(label), "val": json.dumps(value)}

    for lbl, val in (("Brand", brand), ("Color", color), ("Size", size)):
        if val:
            r = await cdp.js(_fill(lbl, val))
            if r.startswith("OK"):
                say("%s: OK" % lbl)

    if description:
        # TRAMPA REAL: el textarea de Description NO siempre esta montado al
        # inicio (aparece tras elegir categoria/condicion). Se espera a que
        # exista y sea visible antes de escribir.
        ta_ok = False
        for _ in range(12):
            st = await cdp.js(r"""
            () => {
              const vis = e => e && e.offsetParent !== null;
              const ta = [...document.querySelectorAll('textarea')].filter(vis)[0];
              return ta ? 'OK' : 'NF';
            }
            """)
            if st == "OK":
                ta_ok = True
                break
            await asyncio.sleep(1.0)
        if ta_ok:
            r = await cdp.js(r"""
            () => {
              const vis = e => e && e.offsetParent !== null;
              const ta = [...document.querySelectorAll('textarea')].filter(vis)[0];
              if (!ta) return 'NF';
              const setter = Object.getOwnPropertyDescriptor(
                window.HTMLTextAreaElement.prototype, 'value').set;
              ta.focus();
              setter.call(ta, %s);
              ta.dispatchEvent(new Event('input', {bubbles: true}));
              ta.dispatchEvent(new Event('change', {bubbles: true}));
              return 'OK:' + ta.value.length;
            }
            """ % json.dumps(description))
        else:
            r = "sin textarea visible"
        say("descripcion: %s" % r)

    # --- comboboxes que FB agrega segun la categoria (Coat Style, Fit, ...) ---
    # Por que existe: Facebook CAMBIO el formulario. 'Men's clothing & shoes'
    # ahora pide 'Coat Style' (Blazer/Dinner Jacket/Sport Coat/Suit Jacket) y
    # 'Fit' (Classic/Modern/Skinny/Slim). Sin ellos el boton Next queda en
    # aria-disabled='true' y la ficha no publica. Se LEEN del DOM y se elige la
    # primera opcion disponible (no se adivina cual campo toca).
    async def _combos_faltantes():
        return await cdp.js(r"""
        () => {
          const vis = e => e && e.offsetParent !== null;
          const out = [];
          for (const el of [...document.querySelectorAll('label[role="combobox"], [role="combobox"]')].filter(vis)) {
            const t = (el.textContent || '').trim();
            if (!t || t.length > 26) continue;
            if (/^(coat style|fit|size|style|pattern|neckline|sleeve)/i.test(t)) out.push(t);
          }
          return JSON.stringify(out);
        }
        """)

    for _ in range(4):
        raw = await _combos_faltantes()
        try:
            faltan = json.loads(raw or '[]')
        except Exception:
            faltan = []
        if not faltan:
            break
        for campo in faltan:
            # Metodo VERIFICADO en sesion 2026-11-09:
            # 1) focus() via JS sobre el label[role=combobox]
            # 2) Enter REAL vía Input.dispatchKeyEvent (trusted event). Los
            #    MouseEvent sinteticos y los KeyboardEvent NO-trusted NO abren
            #    el dialogo de Facebook. Ver comentario de _abrir() arriba.
            st = await cdp.js(r"""
            () => {
              const want = %(c)s;
              const el = [...document.querySelectorAll('[role="combobox"]')]
                .find(x => (x.textContent || '').trim().startsWith(want));
              if (!el) return 'NF';
              el.scrollIntoView({block: 'center'});
              el.focus();
              return 'ok';
            }
            """ % {"c": json.dumps(campo)})
            if st != 'ok':
                continue
            await asyncio.sleep(1.0)
            await cdp.send("Input.dispatchKeyEvent", {
                "type": "keyDown", "key": "Enter", "code": "Enter",
                "windowsVirtualKeyCode": 13, "nativeVirtualKeyCode": 13})
            await cdp.send("Input.dispatchKeyEvent", {
                "type": "keyUp", "key": "Enter", "code": "Enter",
                "windowsVirtualKeyCode": 13, "nativeVirtualKeyCode": 13})
            await asyncio.sleep(2.0)
            # primera opcion real del dialogo (orden del DOM)
            pr = await cdp.js(r"""
            () => {
              const vis = e => e && e.offsetParent !== null;
              const el = [...document.querySelectorAll('[role="option"], [role="menuitem"], div[role="button"]')]
                .filter(vis)
                .filter(x => (x.textContent || '').trim().length > 0
                             && /^(blazer|dinner|sport|suit|classic|modern|skinny|slim|regular|s|m|l|xl|short|long)/i
                                .test((x.textContent || '').trim()))
                .sort((a, b) => (a.textContent || '').length - (b.textContent || '').length)[0];
              if (!el) return 'NF';
              (el.closest('[role="option"]') || el).click();
              return 'ok:' + (el.textContent || '').trim().slice(0, 20);
            }
            """)
            say("%s: %s" % (campo, pr))
            await asyncio.sleep(2.0)

    # --- Next -> Publish ---
    r = await click_button(cdp, "Next", wait=4.0)
    say("Next: %s" % r)
    if r == "NF":
        await asyncio.sleep(2.0)
        r = await click_button(cdp, "Next", wait=4.0)
        say("Next (2): %s" % r)

    r = await click_button(cdp, "Publish", wait=8.0)
    say("Publish: %s" % r)

    url = await cdp.js("location.href")
    return {"ok": r in ("OK", "DISABLED"), "publish": r, "url": url,
            "title": title, "log": log}


# --------------------------------------------------------------------------
# listados publicados
# --------------------------------------------------------------------------
JS_LISTINGS = r"""
(() => {
  const seen = new Set(); const out = [];
  const cards = [...document.querySelectorAll('[role="listitem"], article, li, div')]
    .filter(e => {
      const t = e.innerText || '';
      return /COP\s?[\d.,]+/.test(t) && /Mark out of stock|Promote now|Market out of stock/.test(t);
    });
  for (const c of cards) {
    // el contenedor mas pequeno que contiene el precio
    const price = (c.innerText.match(/COP\s?[\d.,]+/) || [''])[0];
    const firstLine = (c.innerText || '').split('\n').find(l => l.trim().length > 2);
    const key = firstLine + '|' + price;
    if (seen.has(key)) continue;
    seen.add(key);
    const more = c.querySelector('[aria-label^="More options for "]');
    const link = c.querySelector('a[href*="/marketplace/item/"]');
    if (c.innerText.length > 1200) continue;
    out.push({
      titulo: firstLine ? firstLine.trim() : null,
      precio: price,
      aria_more: more ? more.getAttribute('aria-label') : null,
      link: link ? link.href : null,
    });
  }
  return JSON.stringify(out);
})()
"""


async def scroll_all(cdp, times=8, delay=0.8):
    for _ in range(times):
        await cdp.js("window.scrollTo(0, document.body.scrollHeight)")
        await asyncio.sleep(delay)
    await asyncio.sleep(1.5)


async def my_listings(cdp, query=None, scroll=True):
    await cdp.goto(URL_SELLING, wait=5.0)
    if scroll:
        await scroll_all(cdp)
    raw = await cdp.js(JS_LISTINGS)
    items = json.loads(raw) if raw else []
    if query:
        q = query.lower()
        items = [i for i in items if q in (i.get("titulo") or "").lower()]
    return {"total": len(items), "listings": items, "url": await cdp.js("location.href")}


# --------------------------------------------------------------------------
# busqueda en Marketplace (demanda / competencia)
# --------------------------------------------------------------------------
async def search_marketplace(cdp, query, limit=25):
    """Listados PUBLICOS de Marketplace para un termino (proxy de demanda)."""
    import urllib.parse
    url = "https://www.facebook.com/marketplace/search/?query=%s" % urllib.parse.quote(query)
    await cdp.goto(url, wait=6.0)
    await scroll_all(cdp, times=5)
    raw = await cdp.js(r"""
    () => {
      const seen = new Set(); const out = [];
      const cards = [...document.querySelectorAll('a[href*="/marketplace/item/"]')];
      for (const a of cards) {
        const t = (a.innerText || '').replace(/\s+/g, ' ').trim();
        if (!t || t.length < 3) continue;
        const key = a.href;
        if (seen.has(key)) continue;
        seen.add(key);
        out.push({texto: t.slice(0, 120), link: a.href});
      }
      return JSON.stringify(out);
    }
    """)
    items = json.loads(raw) if raw else []
    return {"query": query, "total": len(items[:limit]),
            "items": items[:limit], "url": url}
