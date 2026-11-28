"""Marketplace MCP — Facebook Marketplace como herramientas de agente.

POR QUE EXISTE
--------------
Facebook Marketplace no tiene API. La unica forma de operarlo es conduciendo el
Chrome del usuario (ya logueado) por CDP en 127.0.0.1:9222. Eso implica conocer
una pila de trampas que NO se saben de antemano y que ningun agente deberia tener
que redescubrir:

  - el formulario es React: .value directo se descarta, hay que usar el setter nativo
  - el arbol de CATEGORIAS cambia por sesion/region -> marketplace_categorias lo LEE
  - la CONDICION no abre con click sintetico -> se usa ArrowDown + Enter
  - el formulario tiene 2 pasos: Next -> Publish
  - NO se debe matar Chrome nunca
  - /marketplace/you/selling VIRTUALIZA el listado: solo renderiza ~8 filas, asi
    que el filtro por URL ?title_search=<kw> es la unica via fiable de auditar

Este MCP expone esa logica (marketplace_cdp.py) como herramientas estables, para
que cualquier agente (o cron) opere Marketplace sin reinventar el CDP.

REQUISITO
---------
Chrome abierto con sesion de Facebook activa. Nada mas. Si 9222 no responde,
marketplace_estado() lo dice con la solucion concreta.

NOTA DE IMPLEMENTACION
----------------------
El venv de Hermes trae mcp 2.0, donde mcp.server.fastmcp fue retirado. La API
equivalente es mcp.server.mcpserver.MCPServer (mismo decorator @server.tool()
soportando async). Para no romper el event loop de asyncio, las herramientas
sincronas ejecutan su trabajo en un hilo aparte.
"""
from __future__ import annotations

import asyncio
import json
import os
import sys
import traceback
from typing import List, Optional

from mcp.server.mcpserver import MCPServer

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import marketplace_cdp as M  # noqa: E402

server = MCPServer(
    name="marketplace",
    description=(
        "Facebook Marketplace via CDP sobre el Chrome del usuario. Publica, "
        "inspecciona el formulario, lee categorias reales, lista mis listados y "
        "busca en el Marketplace publico. Requiere Chrome abierto con FB logueado."
    ),
)


def _err(e: Exception) -> dict:
    return {"error": "%s: %s" % (type(e).__name__, e),
            "trace": traceback.format_exc()[-800:]}


async def _run_sync(fn, *a, **kw):
    """Ejecuta una funcion sincrona en un hilo, sin bloquear el event loop."""
    return await asyncio.to_thread(fn, *a, **kw)


async def _run_async(fn, *a, **kw):
    """Ejecuta una corutina capturando errores como dato, no como excepcion."""
    try:
        return await fn(*a, **kw)
    except Exception as e:
        return _err(e)


# ---------------------------------------------------------------- estado
@server.tool()
def marketplace_estado() -> dict:
    """Salud del canal: ¿esta Chrome vivo? ¿hay pestaña de Facebook? ¿en que URL?

    Llamar PRIMERO si algo falla. Devuelve si 9222 responde, que pestañas de FB
    hay abiertas y cual se usaria. Si devuelve error, la solucion es casi siempre
    'abre Chrome e inicia sesion en Facebook'.
    """
    def run():
        out = {"cdp": M.CDP_HTTP}
        try:
            tabs = M.tabs_facebook()
        except Exception as e:
            return {"error": str(e), "solucion":
                    "Abre Chrome normalmente e inicia sesion en Facebook."}
        out["pestanas_facebook"] = [
            {"url": t.get("url"), "titulo": t.get("title")} for t in tabs]
        try:
            t = M.pick_tab()
            out["pestana_activa"] = {"url": t.get("url"), "titulo": t.get("title")}
        except Exception as e:
            out["pestana_activa_error"] = str(e)
        return out
    return _safe_sync(run)


def _safe_sync(fn, *a, **kw):
    try:
        return fn(*a, **kw)
    except Exception as e:
        return _err(e)


# ---------------------------------------------------------- inspeccionar
@server.tool()
async def marketplace_inspeccionar(navegar_create: bool = True) -> dict:
    """Foto REAL del formulario de creacion: campos, valores actuales y botones.

    Sirve para dos cosas que ningun agente deberia adivinar:
      1. saber que campos existen hoy (FB los agrega/quita segun categoria)
      2. ver que valores ya estan puestos (para no pisarlos)

    Args:
        navegar_create: si True, abre /marketplace/create/item primero.
                        Si False, inspecciona la pestaña tal como esta.

    Devuelve: inputs (con valor), textareas, comboboxes, botones y el estado
    de la foto (cuantas van adjuntas).
    """
    async def run():
        cdp, tab = await _connect("create")
        async with cdp:
            if navegar_create:
                await cdp.goto(M.URL_CREATE, wait=5.0)
            form = await M.inspect_form(cdp)
            form["pestana"] = {"url": tab.get("url"), "titulo": tab.get("title")}
            return form
    return await _run_async(run)


# ------------------------------------------------------------ categorias
@server.tool()
async def marketplace_categorias(navegar_create: bool = True) -> dict:
    """LEE el arbol de categorias REAL del formulario (no lo adivina).

    El arbol de categorias cambia segun sesion y region: adivinarlo es la forma
    mas rapida de publicar en la categoria equivocada o fallar. Esta herramienta
    abre el combobox y devuelve las opciones REALES del dialogo.

    Uso recomendado:
      1. marketplace_categorias()           -> ves 'Clothing & Accessories', etc.
      2. pasa ese nombre a marketplace_publicar(category='Clothing & Accessories',
                                                subcategory='Men\\'s clothing & shoes')
    """
    async def run():
        cdp, tab = await _connect("create")
        async with cdp:
            if navegar_create:
                await cdp.goto(M.URL_CREATE, wait=5.0)
            return await M.open_category_and_read(cdp)
    return await _run_async(run)


# -------------------------------------------------------------- publicar
@server.tool()
async def marketplace_publicar(
    titulo: str,
    precio: str,
    imagen: Optional[str] = None,
    categoria: Optional[str] = None,
    subcategoria: Optional[str] = None,
    condicion_indice: int = 0,
    descripcion: Optional[str] = None,
    marca: Optional[str] = None,
    color: Optional[str] = None,
    talla: Optional[str] = None,
) -> dict:
    """Publica UNA ficha completa en Facebook Marketplace.

    Flujo completo: foto -> titulo -> precio -> categoria -> condicion ->
    campos extra -> descripcion -> Next -> Publish.

    Args:
        titulo:    titulo del listado (lo ve el comprador).
        precio:    numero como texto, ej '20000'. FB lo formatea a '$ 20,000'.
        imagen:    ruta ABSOLUTA local de la foto. NO hace falta copiar a Temp:
                   aqui se usa CDP directo, no hay sandbox de rutas.
        categoria: texto EXACTO de la categoria del dialog. Para conocerlo,
                   llama marketplace_categorias(). Ej: 'Clothing & Accessories'.
        subcategoria: texto exacto de la subcategoria si aplica.
        condicion_indice: posicion en la lista de condicion. 0 = 'New' (nuevo).
        descripcion: texto libre. Se inyecta con el setter nativo de React.
        marca / color / talla: campos que aparecen DESPUES de elegir categoria.

    Devuelve ok=True solo si Publish se cliqueo; la URL final debe ser
    /marketplace/you/selling (o el detalle del item). Verifica con
    marketplace_listados si quieres certeza total.
    """
    async def run():
        cdp, tab = await _connect("create")
        async with cdp:
            return await M.publish_item(
                cdp, title=titulo, price=precio, image=imagen,
                category=categoria, subcategory=subcategoria,
                condition_index=condicion_indice, description=descripcion,
                brand=marca, color=color, size=talla)
    return await _run_async(run)


@server.tool()
async def marketplace_publicar_lote(items: List[dict], pausa: float = 3.0) -> dict:
    """Publica VARIAS fichas en una sola llamada (para no gastar una por una).

    Args:
        items: lista de dicts con las mismas claves de marketplace_publicar:
               {titulo, precio, imagen, categoria, subcategoria, descripcion, ...}
        pausa: segundos entre publicaciones (evita rate limit de FB).

    Devuelve un resumen por item: ok / error / url final.
    """
    async def run():
        if not isinstance(items, list) or not items:
            return {"error": "items debe ser una lista no vacia"}
        cdp, tab = await _connect("create")
        out = []
        async with cdp:
            for n, it in enumerate(items, 1):
                try:
                    r = await M.publish_item(
                        cdp,
                        title=it.get("titulo"),
                        price=it.get("precio"),
                        image=it.get("imagen"),
                        category=it.get("categoria"),
                        subcategory=it.get("subcategoria"),
                        condition_index=it.get("condicion_indice", 0),
                        description=it.get("descripcion"),
                        brand=it.get("marca"),
                        color=it.get("color"),
                        size=it.get("talla"),
                        verbose=False)
                    r["n"] = n
                    out.append(r)
                except Exception as e:
                    out.append({"n": n, "ok": False, "error": str(e)[:200],
                                "titulo": it.get("titulo")})
                await asyncio.sleep(pausa)
        return {"total": len(out),
                "ok": sum(1 for x in out if x.get("ok")),
                "fallidos": sum(1 for x in out if not x.get("ok")),
                "resultados": out}
    return await _run_async(run)


# -------------------------------------------------------------- listados
@server.tool()
async def marketplace_listados(busqueda: Optional[str] = None,
                               sin_scroll: bool = False) -> dict:
    """Mis listados activos (/marketplace/you/selling) con titulo, precio y link.

    OJO: /you/selling VIRTUALIZA la lista (solo renderiza ~8 filas). Con scroll
    se ven mas, pero para auditar un titulo concreto usa marketplace_verificar,
    que filtra por URL y es determinista.

    Args:
        busqueda: filtra por titulo (ej 'camiseta').
        sin_scroll: True para no hacer scroll (mas rapido, puede cortar la lista).
    """
    async def run():
        cdp, tab = await _connect("selling")
        async with cdp:
            return await M.my_listings(cdp, query=busqueda, scroll=not sin_scroll)
    return await _run_async(run)


# ------------------------------------------------------- verificar (URL filter)
@server.tool()
async def marketplace_verificar(keywords: Optional[List[str]] = None) -> dict:
    """Audita MIS listados por keyword usando ?title_search= (la via fiable).

    /you/selling virtualiza el listado: con scroll sacas ~8 filas y parece que
    faltan publicaciones. Filtrando por URL la pagina muestra SOLO lo que hace
    match, asi que el resultado es determinista y completo.

    Args:
        keywords: lista de palabras a probar. Si vacia, usa una lista generica
                  de ropa ('camiseta','conjunto','tenis','vestido','sudadera').

    Devuelve, por keyword, los titulos encontrados y el consolidado final con
    un flag 'con_estampado'/coincidencia para que puedas detectar restos de una
    edicion anterior.
    """
    async def run():
        # OJO: renombrar la local. Si se asigna 'keywords' dentro de run(),
        # Python lo trata como variable LOCAL en toda la funcion y la linea
        # siguiente explota con UnboundLocalError (bug real verificado).
        kws = list(keywords) if keywords else [
            'camiseta', 'conjunto', 'tenis', 'vestido', 'sudadera',
            'pantalon', 'gorra', 'chaqueta']
        cdp, tab = await _connect("selling")
        hallazgos = {}
        por_kw = {}
        async with cdp:
            import urllib.parse
            for kw in kws:
                url = (M.URL_SELLING + '?title_search=' + urllib.parse.quote(kw))
                await cdp.goto(url, wait=8.0)
                for _ in range(4):
                    await cdp.js("""(()=>{const m=document.querySelector('div[role="main"]');
                      if(m)m.scrollTop=m.scrollHeight;
                      window.scrollTo(0,document.body.scrollHeight);return 1;})()""")
                    await asyncio.sleep(1.1)
                await asyncio.sleep(1.5)
                raw = await cdp.js(r"""
                (() => {
                  const out = [];
                  // FB localiza el aria-label: "More options for X" (en) /
                  // "Más opciones para X" (es). Aceptar ambos.
                  const re = /^(?:More options for|Más opciones para|Mas opciones para)\s+(.+)$/i;
                  for (const b of document.querySelectorAll('[aria-label]')) {
                    const m = re.exec((b.getAttribute('aria-label') || '').trim());
                    if (m && m[1]) out.push(m[1]);
                  }
                  return JSON.stringify([...new Set(out)]);
                })()
                """)
                try:
                    res = json.loads(raw or '[]')
                except Exception:
                    res = []
                por_kw[kw] = res
                for t in res:
                    hallazgos[t] = kw
            return {
                "por_keyword": por_kw,
                "consolidado": sorted(hallazgos),
                "total_unicos": len(hallazgos),
                "url": await cdp.js("location.href"),
            }
    return await _run_async(run)


# ---------------------------------------------------------------- buscar
@server.tool()
async def marketplace_buscar(termino: str, limite: int = 25) -> dict:
    """Busqueda en el Marketplace PUBLICO: que estan vendiendo otros.

    Util como proxy de demanda local (muchos listados recientes = el producto
    se mueve) y para ver precios de la competencia antes de fijar el tuyo.

    Args:
        termino: termino de busqueda, ej 'camiseta' o 'conjunto deportivo'.
        limite: maximo de items a devolver.
    """
    async def run():
        cdp, tab = await _connect("selling")
        async with cdp:
            return await M.search_marketplace(cdp, termino, limit=limite)
    return await _run_async(run)


# ---------------------------------------------------------------- borrar
@server.tool()
async def marketplace_borrar(titulo: str, cantidad: int = 1,
                             conservar: int = 1,
                             confirmar: bool = False) -> dict:
    """Borra listados mios por titulo, con GUARDA antipesadilla.

    REGLA: nunca borra sin guarda. Siempre deja `conservar` listados vivos
    (por defecto 1) aunque pidas borrar mas.

    Args:
        titulo: titulo EXACTO del listado (el que aparece en 'More options for X').
        cantidad: cuantos borrar como maximo.
        conservar: cuantos dejar vivos obligatoriamente.
        confirmar: True para ejecutar. Sin esto solo DEVUELVE EL PLAN.

    El borrado es un flujo de 2-3 pasos: 'More options' -> 'Delete listing' ->
    (a veces) encuesta 'Did you sell this item?' -> 'Delete'. Se maneja aqui.
    """
    async def run():
        cdp, tab = await _connect("selling")
        async with cdp:
            import urllib.parse
            # VIA DETERMINISTA: /you/selling VIRTUALIZA la lista (solo ~8 filas en
            # DOM), asi que buscar por aria-label sin filtro devuelve 0.
            # Filtrando por URL la pagina muestra SOLO lo que hace match.
            await cdp.goto(M.URL_SELLING + '?title_search='
                           + urllib.parse.quote(titulo), wait=8.0)
            for _ in range(3):
                await cdp.js(r"""(()=>{const m=document.querySelector('div[role="main"]');
                  if(m)m.scrollTop=m.scrollHeight;
                  window.scrollTo(0,document.body.scrollHeight);return 1;})()""")
                await asyncio.sleep(1.1)
            await asyncio.sleep(1.5)

            async def _contar():
                return await cdp.js(r"""
                () => {
                  const want = %s;
                  const re = /^(?:More options for|Más opciones para|Mas opciones para)\s+(.+)$/i;
                  const bs = [...document.querySelectorAll('[aria-label]')].filter(x => {
                    const m = re.exec((x.getAttribute('aria-label') || '').trim());
                    return !!m && m[1] === want;
                  });
                  const seen = new Set(); let n = 0;
                  for (const b of bs) {
                    let row = b;
                    for (let k = 0; k < 8 && row.parentElement; k++) {
                      row = row.parentElement;
                      if (/Mark out of stock|Promote now|Marcar como agotado|Promocionar/.test(row.innerText || '')) break;
                    }
                    if (seen.has(row)) continue;
                    seen.add(row); n += 1;
                  }
                  return n;
                }
                """ % json.dumps(titulo))

            total = await _contar()
            borrables = max(0, total - conservar)
            a_borrar = min(cantidad, borrables)

            if not confirmar:
                return {"plan": True, "titulo": titulo, "encontrados": total,
                        "conservar": conservar, "se_borrarian": a_borrar,
                        "ejecutado": False,
                        "nota": "repite con confirmar=true para ejecutar"}

            hechos = []
            for _ in range(a_borrar):
                st = await cdp.js("""(()=>{
                  const want = %s;
                  const re = /^(?:More options for|Más opciones para|Mas opciones para)\\s+(.+)$/i;
                  const b = [...document.querySelectorAll('[aria-label]')]
                    .find(x => { const m = re.exec((x.getAttribute('aria-label')||'').trim());
                                 return !!m && m[1] === want; });
                  if (!b) return 'NF';
                  b.click();
                  return 'OK';
                })()""" % json.dumps(titulo))
                if st != "OK":
                    break
                await asyncio.sleep(2.0)

                # el menu muestra texto plano: 'Delete listing' (en) / 'Eliminar publicacion' (es)
                await cdp.js(r"""
                () => {
                  const wants = ['Delete listing', 'Eliminar publicacion', 'Eliminar publicación',
                                 'Eliminar', 'Delete'];
                  const els = [...document.querySelectorAll('div,span,a,[role="menuitem"], [role="menuitem"]')]
                    .filter(e => e.offsetParent !== null
                                 && wants.includes((e.textContent || '').trim())
                                 && e.children.length === 0);
                  if (els.length) {
                    const el = els[els.length - 1];
                    (el.closest('[role="menuitem"]') || el.closest('div[role="button"]') || el).click();
                  }
                }
                """)
                await asyncio.sleep(2.5)

                for _t in range(6):
                    st2 = await cdp.js(r"""
                    () => {
                      const dlg = document.querySelector('[role="dialog"]');
                      const dt = dlg ? (dlg.innerText || '') : '';
                      if (/rather not answer|prefiero no responder|no quiero responder/i.test(dt)) {
                        const b = [...document.querySelectorAll('[role="button"], button, div[role="button"]')]
                          .find(x => /rather not answer|prefiero no responder|no quiero responder/i.test(x.textContent || ''));
                        if (b) { b.click(); return 'ENCUESTA'; }
                      }
                      const b = [...document.querySelectorAll('[role="button"], button, div[role="button"]')]
                        .filter(x => /^(delete|delete listing|eliminar|eliminar publicaci\w+n|borrar)$/i
                                    .test((x.textContent || '').trim()));
                      if (b.length) { b[b.length - 1].click(); return 'BORRADO'; }
                      return 'ESPERA';
                    }
                    """)
                    if st2 == "BORRADO":
                        hechos.append("borrado")
                        break
                    await asyncio.sleep(2.0)
                await asyncio.sleep(3.0)

            final = await _contar()
            return {"plan": False, "titulo": titulo, "encontrados_inicial": total,
                    "borrados": len(hechos), "quedan": final, "conservar": conservar,
                    "ejecutado": True}
    return await _run_async(run)


# ------------------------------------------------------------ renombrar
@server.tool()
async def marketplace_renombrar(titulo_viejo: str, titulo_nuevo: str) -> dict:
    """Renombra UN listado mio (menu More options -> Edit listing -> Update).

    El menu de FB usa items de TEXTO PLANO ('Edit listing'), no div[role=button],
    por eso el selector es por texto exacto y elemento sin hijos.

    Args:
        titulo_viejo: titulo actual EXACTO (el de 'More options for X').
        titulo_nuevo: titulo a poner.

    Verifica con marketplace_verificar(['palabra_clave']) despues: FB a veces
    rechaza titulos duplicados.
    """
    async def run():
        cdp, tab = await _connect("selling")
        async with cdp:
            st = await cdp.js("""(()=>{
              const b = document.querySelector('[aria-label=%s]');
              if (!b) return 'NF';
              b.click();
              return 'OK';
            })()""" % json.dumps('[aria-label="More options for ' + titulo_viejo + '"]'))
            if st != "OK":
                return {"ok": False, "error": "listado no encontrado en la pagina actual. "
                                              "Recarga /you/selling e intentalo de nuevo."}
            await asyncio.sleep(2.5)

            m = await cdp.js(r"""
            () => {
              const want = 'Edit listing';
              const els = [...document.querySelectorAll('div,span,a,[role="menuitem"]')]
                .filter(e => e.offsetParent !== null
                             && (e.textContent || '').trim() === want
                             && e.children.length === 0);
              if (!els.length) return 'NF';
              const el = els[els.length - 1];
              (el.closest('[role="menuitem"]') || el.closest('div[role="button"]') || el).click();
              return 'OK';
            }
            """)
            if m != "OK":
                return {"ok": False, "error": "no se encontro 'Edit listing' en el menu"}
            await asyncio.sleep(6.5)

            url = await cdp.js("location.href")
            if 'edit' not in url:
                return {"ok": False, "error": "no entro al editor", "url": url}

            t = await cdp.js(r"""
            () => {
              const ins = [...document.querySelectorAll('input')]
                .filter(e => e.offsetParent !== null);
              const el = ins.find(e => e.value && e.value.length > 3
                                && !/^(COP|\$)/.test(e.value)
                                && e.getAttribute('aria-label') !== 'Search Facebook');
              if (!el) return 'NF';
              const s = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set;
              el.focus(); s.call(el, ''); el.dispatchEvent(new Event('input', {bubbles: true}));
              s.call(el, %s); el.dispatchEvent(new Event('input', {bubbles: true}));
              el.dispatchEvent(new Event('change', {bubbles: true}));
              return 'OK:' + el.value;
            }
            """ % json.dumps(titulo_nuevo))
            if not str(t).startswith("OK"):
                return {"ok": False, "error": "no se pudo escribir el titulo", "r": t}
            await asyncio.sleep(1.5)

            g = await cdp.js(r"""
            () => {
              const bs = [...document.querySelectorAll('div[role="button"], button')]
                .filter(x => /^(update|save|guardar|actualizar)$/i.test((x.textContent || '').trim())
                             && x.getAttribute('aria-disabled') !== 'true');
              if (!bs.length) return 'NF';
              bs[bs.length - 1].click();
              return 'OK';
            }
            """)
            await asyncio.sleep(6.0)

            return {"ok": g == "OK", "titulo_viejo": titulo_viejo,
                    "titulo_nuevo": titulo_nuevo, "update": g,
                    "url": await cdp.js("location.href")}
    return await _run_async(run)


# ------------------------------------------------------------ escape hatch
@server.tool()
async def marketplace_js(expresion: str) -> dict:
    """EJECUTA JS arbitrario en la pestaña de Facebook (escape hatch).

    Para cuando una pagina nueva muestra algo que las herramientas anteriores no
    cubren: leer un valor, descubrir un selector, probar un click. Facebook es
    React, asi que para escribir valores usa el setter nativo, no .value.

    Devuelve el valor retornado (returnByValue). Admite expresiones async.
    """
    async def run():
        cdp, tab = await _connect("selling")
        async with cdp:
            v = await cdp.js(expresion)
            return {"pestana": tab.get("url"), "valor": v}
    return await _run_async(run)


# ------------------------------------------------------------- conexion
async def _connect(prefer="create"):
    tab = M.pick_tab(prefer=prefer)
    return M.CDP(tab["webSocketDebuggerUrl"]), tab


if __name__ == "__main__":
    server.run()
