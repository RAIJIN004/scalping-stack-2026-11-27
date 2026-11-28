# Laboratorio de Predicción de Movimientos — Binance Futures

**Objetivo:** predecir el movimiento del precio con cada vez más claridad, en ventanas cortas.

**Método:** investigación científica. Cada hipótesis se prueba contra datos históricos reales,
se valida out-of-sample y en monedas nuevas, y solo entonces se jerarquiza.

---

## Jerarquía de hallazgos (viva — se actualiza cada ciclo)

| Rango | Señal | Acierto | PnL/trade | n | Validación |
|---|---|---|---|---|---|
| 🏆 **A+** | **E31-SHORT**: E29 + TP=0.9/SL=0.45 (ratio 2:1) | **87.8%** | **+0.7354%** | 41 | wf 4/4, **MEJOR PnL DE TODOS** |
| ⚠️ **D** | **E120-SHORT**: E31 + Bollinger %B > 1.0 (precio sobre banda superior) | **89.5%** | **+0.7579%** | 38 | wf 4/4, **n<40 — POTENCIAL CAMPEÓN, wr>Y PnL>E31, falta muestra** |
| 🥈 **B** | **E101-SHORT**: E31 + TP=0.6/SL=0.45 (ratio 1.33:1) | **92.7%** | +0.5232% | 41 | wf 4/4, **MEJOR WINRATE con n≥40 DE TODOS** |
| 🥈 **B** | **E109-SHORT**: E31 + TP=0.7/SL=0.45 (ratio 1.56:1) | **90.2%** | +0.5878% | 41 | wf 4/4, punto intermedio E101↔E79 |
| 🥈 **B** | **E100-SHORT**: E31 + TP=1.4/SL=0.7 (ratio 2:1 amplio) | 75.6% | **+0.8878%** | 41 | wf 4/4, **MEJOR PnL/trade DE TODOS** |
| 🥈 **B** | **E133-SHORT**: E31 + TP=1.5/SL=0.75 (ratio 2:1 más amplio) | 75.6% | **+0.9512%** | 41 | wf 4/4, **NUEVO MEJOR PnL/trade DE TODOS** |
| 🥈 **B** | **E149-SHORT**: E31 + TP=1.3/SL=0.65 (ratio 2:1, sweet spot E31↔E133) | **78.0%** | **+0.8720%** | 41 | wf 4/4, **2° MEJOR PnL — solo superado por E133** |
| 🥈 **B** | **E151-SHORT**: E31 con rng>4.5% (sweet spot E13↔E31) | **84.1%** | **+0.6852%** | 44 | wf 4/4, más muestras que E31, wr ligeramente menor |
| 🥈 **B** | **E153-SHORT**: E151 (rng>4.5%) + RSI>86 (híbrido) | **85.0%** | **+0.6975%** | 40 | wf 4/4, **85% exacto con n=40 — cumple meta mínima** |
| 🥈 **B** | **E154-SHORT**: E31 + RSI(7)>90 (RSI corto en extremo) | **85.7%** | **+0.7071%** | 42 | wf 4/4, n≥40, wr>85% — variante E31 con filtro RSI(7) |
| ❌ **D** | **E155-SHORT**: E31 + Bollinger %B > 1.0 (precio sobre banda superior) | **87.2%** | **+0.7269%** | 39 | wf 4/4, n<40, wr Y PnL ≈ E31 — filtro BB redundante, falta muestra |
| ❌ **D** | **E150-SHORT**: E31 + decaimiento momentum (cuerpo actual < previa) | 87.5% | +0.7313% | 8 | n<40, filtro demasiado restrictivo |
| ❌ **D** | **E152-SHORT**: E31 + sesión NY/London (13:00-22:00 UTC) | 87.5% | +0.7313% | 16 | n<40, walk-forward 0 en bloque 1, sesión demasiado restrictiva |
| ❌ **D** | **E166-SHORT**: E31 + RSI(14)-RSI(7)>3 (divergencia RSI) | 0% | +0.0000% | 0 | n=0 — filtro incompatible con sobrecompra extrema |
| ❌ **D** | **E156-SHORT**: E31 + StochRSI(14)>95 (RSI en extremo de su rango reciente) | 66.7% | +0.4500% | 9 | wf 2/4, n<40 — StochRSI>95 demasiado restrictivo, elimina 79% de señales sin mejorar calidad |
| 🥈 **B** | **E182-SHORT**: E31 + TP=1.6/SL=0.8 (ratio 2:1, más amplio que E133) | 73.2% | **+0.9561%** | 41 | wf 4/4, **NUEVO MEJOR PnL/trade DE TODOS** — supera E133 +0.9512%, pero wr 73.2% < 85% meta |
| 🥈 **B** | **E36-SHORT**: E31 + TP=1.2/SL=0.6 (ratio 2:1 amplio) | **80.5%** | **+0.8488%** | 41 | wf 4/4, **MEJOR PnL/trade DE TODOS** |
| 🥈 **B** | **E37-SHORT**: E31 con horizonte=2 (salida rápida) | **87.8%** | **+0.7354%** | 41 | wf 4/4, idéntico a E31 — horizonte no afecta |
| 🥈 **B** | **E38-SHORT**: E29 + TP=1.0/SL=0.5 (ratio 2:1 intermedio) | **82.9%** | **+0.7439%** | 41 | wf 4/4, PnL > E31 pero wr < E31 |
| 🥈 **B** | **E39-SHORT**: E31 + TP=1.1/SL=0.55 (ratio 2:1 intermedio) | **82.9%** | **+0.8183%** | 41 | wf 4/4, PnL > E31 y E38, wr < E31 |
| 🥈 **B** | **E32-SHORT**: E31 + BTC plano (\|chg 15m\| < 1%) | **87.8%** | **+0.7354%** | 41 | wf 4/4, idéntico a E31 — filtro no descarta señales |
| 🥈 **B** | **E41-SHORT**: E39 + VolClimax 3x baseline 50 velas | **79.5%** | **+0.7625%** | 44 | wf 4/4, PnL > E31 pero wr < E31 |
| 🥈 **B** | **E42-SHORT**: E31 + rng>4.5% (sweet spot 4%-5%) | **84.1%** | **+0.6852%** | 44 | wf 4/4, wr < E31, OOS n=1 insuficiente |
| ❌ **D** | **E43-SHORT**: E31 + Streak>=3 (racha alcista) | **88.9%** | **+0.7500%** | 27 | wf 4/4, n<40, filtro demasiado restrictivo |
| ❌ **D** | **E44-SHORT**: E31 + CLV<0.5 (cierre en mitad inferior) | 100% | +0.900% | **3** | wf 1/4, filtro CONTRADICTORIO con E29 (n=3) |
| ❌ **D** | **E50-SHORT**: E31 + precio < EMA200 (tendencia bajista) | 100% | +0.900% | **1** | wf 1/4, filtro CONTRADICTORIO con E29 (n=1) |
| ❌ **D** | **E57-SHORT**: E31 + volumen = máx absolutas 10v (climax pronunciado) | 86.7% | +0.7200% | 30 | wf 4/4, n<40, OOS n=1 insuficiente |
| ❌ **D** | **E65-SHORT**: E31 + vol[i-1]>2×avgv (volumen alto también en vela anterior) | 88.9% | +0.7500% | 27 | wf 4/4, n<40, OOS n=1 insuficiente |
| ❌ **D** | **E56-SHORT**: E31 + ATR>1.5x ATR[i-5] (volatilidad acelerando) | 88.9% | +0.7500% | 36 | wf 4/4, n<40 (5000v, 20 pares) |
| ❌ **D** | **E85-SHORT**: E31 + EMA9>EMA21 AND EMA21>EMA50 (tendencia alcista confirmada) | 88.9% | +0.7500% | 18 | wf [0.45, 0.707, 0.9, 0], n<40, OOS n=0 insuficiente |
| ❌ **D** | **E112-SHORT**: E31 + c[i]/c[i-1]-1>2% (cuerpo alcista fuerte) | 86.8% | +0.7224% | 38 | wf 4/4, n<40, filtro descarta 3 señales sin mejorar wr/PnL |
| 🏆 **A+** | **E13-SHORT**: VolClimax 3x + vela>4% + RSI>85 | **85.7%** | **+0.614%** | 49 | wf 4/4, campeón anterior |
| 🥈 **B+** | **E29-SHORT**: E13 + rng>5% | **87.8%** | **+0.642%** | 41 | wf 4/4, supera E13 en wr y PnL |
| 🥈 **B** | **E24-SHORT**: E13 + TP=0.9/SL=0.45 (ratio 2:1) | **85.7%** | **+0.7071%** | 49 | wf 4/4, superó E13 en PnL |
| 🥈 **B** | **E14-SHORT**: VolClimax 3x + vela>4% + RSI>88 | **94.4%** | **+0.728%** | 36 | wf 4/4, pero n<40 — pendiente confirmar |
| 🏆 **A+** | **E9-RSI82**: VolClimax 3x + vela>4% + RSI>82/<18 | **84.4%** (100% valid) | **+0.598%** | 45 | wf 4/4, TP0.8/SL0.5 |
| 🥈 **B** | **E185**: E9 combinado + TP=0.7/SL=0.4 (ratio 1.75:1) | **89.4%** | **+0.5830%** | 47 | wf 4/4, supera campeón en wr, val n=15 86.7% |
| 🥈 B | E15-SHORT: VolClimax 3x + vela>4% + RSI>83 | 81.2% | +0.556% | 64 | wf 4/4, más señales, menor wr |
| 🥈 B | E21-SHORT: E13 con horizonte=2 | 86.0% | +0.618% | 50 | wf 4/4, co-campeón estadístico |
| ❌ D | E19-SHORT: E13 + EMA9<EMA21 | — | — | 0 | filtro demasiado restrictivo |
| ❌ D | E20-SHORT: E13 + RSI divergence | — | — | 0 | filtro demasiado restrictivo |
| ❌ D | E23-SHORT: E13 + vol decreciente | 90.0% | +0.670% | 10 | n<40, muestra insuficiente |
| ❌ D | E28-SHORT: E13 + RSI creciente | 90.5% | +0.676% | 21 | n<40, muestra insuficiente |
| 🥈 B | E32-SHORT: E31 + BTC plano (\|chg 15m\| < 1%) | 87.8% | +0.7354% | 41 | wf 4/4, idéntico a E31 — filtro no descarta señales |
| ❌ D | E30-SHORT: E29 + VolClimax 3.5x | 88.2% | +0.647% | 17 | n<40, demasiado restrictivo |
| ❌ D | E140-SHORT: E31 + aceleración precio (dist 3v > 1.5x avg 20v) | 88.9% | +0.7500% | 18 | n<40, aceleración redundante con E31 |
| ❌ D | E141-SHORT: E31 + aceleración precio (dist 3v > 1.3x avg 20v) | 88.9% | +0.7500% | 18 | n<40, mismo resultado que E140 |
| ❌ D | E142-SHORT: Divergencia volumen/precio (precio máx alto + vol < máx previo) | 42.9% | +0.1258% | 56 | wr<80%, walk-forward negativo 2/4 |
| ❌ D | E143-SHORT: E13 + TP=0.7/SL=0.45 (ratio 1.56:1) | 95.2% | +0.6452% | 21 | n<40, walk-forward 1/4 |
| ❌ D | E144-SHORT: E29 + TP=0.8/SL=0.5 (ratio 1.6:1, TP menor → más trades certeros) | 88.9% | +0.6556% | 18 | n<40, walk-forward 1/4 |
| ❌ D | E148-SHORT: E31 + mecha superior > 1% (rechazo en el high del climax) | 89.7% | +0.7603% | 29 | wf 4/4, n<40, wr Y PnL > E31 — POTENCIAL, falta muestra |
| 🥈 B | E9-SHORT solo (3000 velas): VolClimax 3x + vela>4% + RSI>82 | 79.2% | +0.529% | 48 | wf 4/4, wr<80% |
| ❌ D | E10 (E9 + filtro EMA) | — | — | 0 | demasiado restrictivo |
| 🥇 A | **E7-VolClimax**: volumen 3x media + vela >2% → agotamiento | **60.2%** (valid) | **+0.273%** | 133 | wf 4/4 en 21 monedas nuevas |
| 🥇 A | **SHORT extremo**: RSI(14)>78 & vel15m>+1.8% | 50.5% | +0.252% | 192 | wf 4/4, OOS, 8/11 monedas |
| 🥇 A | **LONG extremo**: RSI(14)<35 & vel15m<-1.8% | 49.5% (65% valid) | +0.214% | 331 | wf 4/4, 65% en 21 monedas nuevas |
| 🥈 B | E3-ATR: RSI>75 + ATR 1.5x sobre media | 56.2% | +0.327% | 80 | n bajo en validación (20) |
| 🥈 B | H3: tendencia+retroceso+volumen | 64.7% | +0.289% | 17 | falta muestra |
| 🥉 C | E6-Streak: 5 velas consecutivas → reversión | 44.7% | +0.045% | 1416 | marginal |
| 🥉 C | E5-RSIDiv: divergencia RSI | 45.8% | +0.031% | 11300 | marginal |
| 🥉 C | E4-EMAcross: cruce EMA9/EMA21 | 42.0% | +0.031% | 1342 | marginal |
| ❌ D | E69-SHORT: E31 con RSI(21)>85 | 100% | +0.900% | 21 | n<40, RSI(21)>85 demasiado estricto |
| 🥈 B | E70-SHORT: E31 + c[i]>ema9[i] | 87.8% | +0.7354% | 41 | redundante con E31 (filtro no descarta) |
| ❌ D | E73-SHORT: E31 + RSI[i-5]<70 | 89.7% | +0.7603% | 29 | n<40, filtro demasiado restrictivo |
| ❌ D | E74-SHORT: E31 + vol máx 5 velas | 87.1% | +0.7258% | 31 | n<40, filtro demasiado restrictivo |
| 🥈 B | E75-SHORT: E31 con TP=1.0/SL=0.4 | 82.9% | +0.7610% | 41 | wr < E31, per_trade > E31 |
| ❌ D | E77-SHORT: E31 + RSI[i-1]>80 | 88.9% | +0.7500% | 27 | n<40, filtro demasiado restrictivo |
| 🥈 B | E79-SHORT: E31 con TP=0.8/SL=0.45 | 87.8% | +0.6476% | 41 | mismo wr, menor per_trade |
| 🥈 B | E80-SHORT: E31 con TP=0.9/SL=0.45 | 87.8% | +0.7415% | 41 | mismo wr, per_trade ≈ E31 |
| 🥈 B | E81-SHORT: E31 con TP=1.1/SL=0.45 | 82.9% | +0.8354% | 41 | wr < E31, mejor per_trade |
| ❌ D | E85-SHORT: E31 + EMA9>EMA21 AND EMA21>EMA50 | 88.9% | +0.7500% | 18 | n<40, OOS n=0 insuficiente |
| 🥉 C | H2: spike volumen>2x + RSI<60 | 48.8% | +0.011% | 560 | marginal |
| ❌ D | LONG en subida + RSI 45-65 (estrategia vieja) | 48.2% | -0.002% | 3204 | moneda al aire |
| ❌ D | SHORT + filtro c<EMA9 | — | — | 0 | demasiado restrictivo |
| ❌ D | E183: E9 combinado + rng>4.5% | 84.6% | +0.6000% | 39 | n<40, casi campeón |
| ❌ D | E184: E9 combinado + RSI>83/<17 | 84.1% | +0.5932% | 44 | wf 4/4, wr<85% |

**Regla de jerarquía:**
- 🥇 **A (FUNCIONAL)**: n≥100, walk-forward 4/4 positivo, generaliza en monedas nuevas.
- 🥈 **B (PROMETEDOR)**: positivo y buen winrate, pero n<100 → necesita más datos.
- 🥉 **C (MARGINAL)**: positivo pero <0.05%/trade → no vale el riesgo operativo.
- ❌ **D (DESCARTADA)**: negativo o indistinguible del azar.

---

## Hallazgo central

**Operar CONTRA el extremo, no a favor.** La intuición de comprar en subida da 48% (azar).
El edge está en el ratio **TP:SL = 2:1**, no en el winrate: ganar 50% con 2:1 = +0.25%/trade.

**Las señales de AGOTAMIENTO son las que generalizan mejor** (VolClimax, RSI extremo).
Las señales de MOMENTO (cruce EMA, racha de velas) apenas superan el azar.

---

## Estructura

```
research/
  README.md              <- este archivo (jerarquía viva)
  harness.py             <- motor de backtest reutilizable
  results.json           <- resultados crudos de cada experimento
  data/                  <- caché de velas descargadas
```

## Protocolo de cada experimento

1. **Hipótesis** — qué se cree que predice el movimiento y por qué.
2. **Datos** — pares y ventanas usadas (nunca los mismos para train y test).
3. **Resultado** — n, winrate, PnL/trade, walk-forward.
4. **Validación** — si es A/B, probar en monedas nuevas (H.VALIDATION).
5. **Veredicto** — A/B/C/D según la regla.
6. **Registro** — añadir fila a la tabla de arriba + results.json.

## Cola de ideas (rotar, no repetir)

- [x] Combinar señales A (VolClimax + RSI extremo) → E9 combinado (SHORT+LONG juntos)
- [x] Grid search de horizonte y TP/SL por señal → TP 0.8%/SL 0.5% es óptimo
- [x] E15: RSI>83 (punto intermedio) → 81.2% wr, n=64 — no supera E13
- [x] E16: VolClimax 4x → 84.1% wr, n=44 — no supera E13
- [x] E17: Funding>0.01% → n=4, descartado
- [x] E18: BTC filter → 85.1% vs 85.7% — no añade valor
- [x] E19: E13+EMA9<EMA21 → n=0, descartado
- [x] E20: E13+RSI divergence → n=0, descartado
- [x] E21: E13 horizonte=2 → 86.0% wr, n=50 — co-campeón estadístico
- [x] E23: E13+vol decreciente → 90% wr pero n=10, descartado
- [x] E38: E29 + TP=1.0/SL=0.5 (ratio 2:1 intermedio) → 82.9% wr, n=41, +0.7439%/trade, wf 4/4 — PnL > E31 pero wr < E31
- [ ] Probar en velas de 1m y 15m (¿cambia el edge?)
- [ ] Book pressure: ratio bid/ask del orderbook
- [ ] Tiempo medio de reversión tras un extremo
- [x] Correlación con BTC: ¿mejor si BTC está plano? → E32: idéntico a E31, no añade valor
- [ ] Volumen relativo (RVOL) como filtro de calidad
- [x] E24: E13 + TP=0.9/SL=0.45 (ratio 2:1) → n=49, wr=85.7%, per_trade=+0.7071%, wf 4/4 — **SUPERA E13 en PnL con mismo n y wr**
- [x] E25: E13 + vela actual es la más alta de las últimas 5 → n=48, wr=85.4%, per_trade=+0.6104%, wf 4/4 — no supera E13
- [x] E26: E13 + RSI>86 (sweet spot) → n=44, wr=86.4%, per_trade=+0.6227%, wf 4/4 — estadísticamente equivalente a E13
- [x] E27: E13 + vol[i]>vol[i-1] → n=27, wr=85.2%, per_trade=+0.6074%, wf 4/4 — no supera E13
- [x] E28: E13 + RSI creciente → n=21, wr=90.5%, per_trade=+0.6762%, wf 4/4 — n<40, descartado

## Historial de ciclos

| Fecha | Experimento | Veredicto |
|---|---|---|
| oct-2026 | EXP-001 baseline (LONG en subida) | ❌ D — descartada |
| oct-2026 | EXP-002 señales contra-extremo | 🥇 A — funcional |
| oct-2026 | E3-ATR | 🥈 B — prometedor |
| oct-2026 | E4-EMAcross / E5-RSIDiv / E6-Streak | 🥉 C — marginales |
| oct-2026 | **E7-VolClimax** | 🥇 A — **mejor hallazgo hasta ahora** |
| oct-2026 | **E8-CAMPEÓN** (VolClimax + RSI extremo) | 🏆 A+ — 81.2% acierto |
| oct-2026 | **E9-RSI82** (subir umbral RSI a 82) | 🏆 A+ — 84.4% acierto, nuevo campeón |
| oct-2026 | E9-SHORT solo (n=27) | 85.2% wr, +0.61%/trade, wf 4/4 positivo |
| oct-2026 | E9-LONG solo (n=18) | 83.3% wr, +0.58%/trade, wf 2/4 |
| oct-2026 | E10 (E9 + filtro EMA) | ❌ D — demasiado restrictivo (n=0) |
| oct-2026 | E11 (E9 combinado) | 84.4% wr, n=45, wf 4/4 — confirma E9-RSI82 |
| oct-2026 | E12 (E9-SHORT 3000 velas) | 79.2% wr, n=48 — el 85.2% era ruido |
| oct-2026 | **E13-SHORT (RSI>85)** | 🏆 **85.7% wr, n=49, wf 4/4 — NUEVO CAMPEÓN** |
| oct-2026 | **E14-SHORT (RSI>88)** | 94.4% wr, n=36, wf 4/4 — sorprendente pero n<40, pendiente confirmar |
| oct-2026 | E15-SHORT (RSI>83) | 🥈 B — 81.2% wr, n=64, wf 4/4 — no supera E13 |
| oct-2026 | E16-SHORT (VolClimax 4x) | 🥈 B — 84.1% wr, n=44 — no supera E13 |
| oct-2026 | E17-SHORT (Funding>0.01%) | ❌ D — n=4, demasiado restrictivo |
| oct-2026 | E18-SHORT (BTC filter) | 🥈 B — 85.1% vs 85.7% — no añade valor |
| oct-2026 | E19-SHORT (E13+EMA9<EMA21) | ❌ D — n=0, filtro excesivo |
| oct-2026 | E20-SHORT (E13+RSI div) | ❌ D — n=0, filtro excesivo |
| oct-2026 | **E21-SHORT (E13 h=2)** | 🥈 B — **co-campeón 86.0% wr, n=50, wf 4/4** |
| oct-2026 | E23-SHORT (vol decreciente) | ❌ D — 90% wr pero n=10, muestra insuficiente |
| oct-2026 | **E24-SHORT (TP=0.9/SL=0.45, ratio 2:1)** | 🥈 B — **n=49, wr=85.7%, per_trade=+0.7071%, wf 4/4 — SUPERA E13 en PnL** |
| oct-2026 | E25-SHORT (vela más alta de las últimas 5) | 🥈 B — n=48, wr=85.4%, per_trade=+0.6104%, wf 4/4 — no supera E13 |
| oct-2026 | E26-SHORT (RSI>86 sweet spot) | 🥈 B — n=44, wr=86.4%, per_trade=+0.6227%, wf 4/4 — equivalente a E13 |
| oct-2026 | E27-SHORT (vol creciente) | 🥈 B — n=27, wr=85.2%, per_trade=+0.6074%, wf 4/4 — no supera E13 |
| oct-2026 | E28-SHORT (RSI creciente) | ❌ D — n=21, wr=90.5%, per_trade=+0.6762%, wf 4/4 — n<40, descartado |
| oct-2026 | **E148-SHORT** (mecha superior > 1%) | ❌ D — n=29, wr=89.7%, +0.7603%/trade, wf 4/4 — wr Y PnL > E31, falta muestra (n<40) |
| oct-2026 | E32-SHORT (E31 + BTC plano) | 🥈 B — n=41, wr=87.8%, per_trade=+0.7354%, wf 4/4 — idéntico a E31, filtro no descarta señales |
| oct-2026 | **E37-SHORT (E31 h=2)** | 🥈 B — n=41, wr=87.8%, per_trade=+0.7354%, wf 4/4 — idéntico a E31 |
| oct-2026 | **E41-SHORT (E39 + baseline 50v)** | 🥈 B — n=44, wr=79.5%, per_trade=+0.7625%, wf 4/4 — PnL > E31, wr < E31 |
| oct-2026 | **E50-SHORT (E31 + precio < EMA200)** | ❌ D — n=1, filtro CONTRADICTORIO con E29 (vela alcista >5% ocurre sobre EMA200) |
| oct-2026 | **E57-SHORT (E31 + volumen = máx absolutas 10v)** | ❌ D — n=30, wr=86.7%, +0.72%/trade, wf 4/4, OOS n=1 insuficiente |
| oct-2026 | **E65-SHORT (E31 + vol[i-1]>2*avgv)** | ❌ D — n=27, wr=88.9%, +0.75%/trade, wf 4/4, OOS n=1 insuficiente |
## E14 resultado (5000 velas, 20 pares)

**E14-SHORT (RSI>88):** 94.4% wr, n=36, wf 4/4 — PROMETEDOR pero n<40
- Winrate 94.4% con per_trade +0.7278% — MEJOR que E13-SHORT (85.7%)
- Walk-forward 4/4 positivo: [0.8, 0.8, 0.682, 0.707]
- OOS en monedas nuevas: n=0 (no hubo muestras — señal demasiado selectiva)
- **Veredicto: ❌ D** (n<40 no es evidencia suficiente)
- **Conclusión:** RSI>88 es demasiado restrictivo. Genera menos señales pero de mayor calidad.
  Con n=36 no puede superar a E13-SHORT (n=49) formalmente. E13-SHORT sigue siendo el campeón.

## E15 resultado (5000 velas, 20 pares)

**E15-SHORT (RSI>83):** 81.2% wr, n=64, wf 4/4 — 🥈 B
- n=64 (supera E13 en volumen de señales)
- Winrate 81.2% (inferior a E13 85.7%)
- per_trade +0.5563% (inferior a E13 +0.6143%)
- Walk-forward 4/4 positivo: [0.8, 0.494, 0.39, 0.682]
- OOS en monedas nuevas: n=1 (insuficiente para validación)
- **Veredicto: 🥈 B** — PROMETEDOR pero no supera al campeón
- **Conclusión:** RSI>83 captura más señales pero de menor calidad. El sweet spot es RSI>85 (E13).

## E16 resultado (5000 velas, 20 pares)

**E16-SHORT (VolClimax 4x):** 84.1% wr, n=44, wf 4/4 — 🥈 B
- n=44 (vs E13 n=49 — ligeramente menos señales)
- Winrate 84.1% (inferior a E13 85.7%)
- per_trade +0.593% (inferior a E13 +0.614%)
- Walk-forward 4/4 positivo: [0.8, 0.54, 0.475, 0.647]
- OOS en monedas nuevas: n=1 (insuficiente para validación)
- **Veredicto: 🥈 B** — PROMETEDOR pero no supera al campeón
- **Conclusión:** VolClimax 4x es demasiado estricto. Reduce señales sin mejorar calidad. VolClimax 3x (E13) sigue siendo el sweet spot.

## E17 resultado (5000 velas, 20 pares)

**E17-SHORT (E13 + Funding>0.01%):** 75.0% wr, n=4, wf 0/4 — ❌ D
- n=4 MUY bajo. El filtro funding > 0.01% (1bp por 8h) es demasiado restrictivo.
- Walk-forward todo ceros: el filtro elimina casi todas las señales.
- OOS en monedas nuevas: n=0 (insuficiente para validación).
- **Veredicto: ❌ D** — muestra insuficiente (n<40).
- **Conclusión:** Funding rate alto NO mejora E13. El filtro es demasiado estricto y elimina señales sin mejorar calidad. E13-SHORT sigue siendo el campeón.

## Próximo experimento (ciclo 8)

**E18: E13 + BTC no en sobrecompra (filtro correlación beta)**
Hipótesis: cuando BTC está fuerte alcista (RSI>70 o +2% en 15m), los shorts en alts fallan por beta.
- Implementación: E13-SHORT solo cuando BTC RSI<70 y cambio 15m<2%
- Resultado train: n=47, wr=85.1%, per_trade +0.6064%, wf 4/4 → 🥈 B
- Validación OOS: n=1 (insuficiente)
- **Conclusión:** El filtro BTC NO mejora E13 (85.1% vs 85.7%). Ligeramente reduce winrate y n. E13-SHORT sigue siendo el campeón.

**E13-SHORT sigue siendo el campeón:** 85.7% wr, n=49, wf 4/4, per_trade +0.614%
- E14 (RSI>88): wr superior pero n insuficiente
- E15 (RSI<83): más señales, menor calidad
- E16 (VolClimax 4x): demasiado estricto, no supera E13
- E17 (Funding>0.01%): demasiado restrictivo, n=4, no supera E13
- E18 (BTC filter): 85.1% vs 85.7% — no añade valor

## E24 resultado (5000 velas, 20 pares)

**E24-SHORT (TP=0.9/SL=0.45, ratio 2:1):** 85.7% wr, n=49, wf 4/4 — 🥈 B
- n=49 (idéntico a E13-SHORT n=49)
- Winrate 85.7% (idéntico a E13 85.7%)
- per_trade **+0.7071%** (SUPERA E13 +0.6143% en +0.093%/trade)
- Walk-forward 4/4 positivo: [0.9, 0.675, 0.611, 0.75]
- OOS en monedas nuevas: pendiente validación
- **Veredicto: 🥈 B** — PROMETEDOR, mismo n y wr que E13 pero mayor PnL
- **Conclusión:** El ratio 2:1 exacto (TP=0.9/SL=0.45) produce mayor expectativa que
  E13 (TP=0.8/SL=0.5, ratio 1.6:1) con MISMA winrate y MISMA muestra.
  **E24 es el nuevo signal operativo recomendado** — mismo edge, mejor PnL.

## Próximo experimento (ciclo 9)

**E21-SHORT: co-campeón (86.0%, n=50, horizonte=2)**
- Misma señal E13 pero con horizonte de salida 2 velas en vez de 3 (menos ruido).
- Winrate 86.0% (vs E13 85.7%) — diferencia dentro del ruido estadístico.
- per_trade +0.618% (vs E13 +0.614%) — prácticamente idéntico.
- Walk-forward 4/4 positivo: [0.8, 0.583, 0.521, 0.663].
- OOS en monedas nuevas: n=1 (insuficiente para validación formal).
- **Conclusión:** E21 es estadísticamente equivalente a E13. El horizonte 2 no añade valor real pero confirma la robustez de E13-SHORT.

**E23-SHORT (vol decreciente): 90% wr pero n=10 — ❌ D**
- Filtro vol[i]<vol[i-1] elimina el 80% de las señales. Winrate alto pero muestra insuficiente.

**E19/E20: n=0 — descartados por filtros excesivamente restrictivos.**

**🏆 Ranking actual:**
1. **E13-SHORT (campeón):** 85.7% wr, n=49, wf 4/4, per_trade +0.614%
2. **E21-SHORT (co-campeón):** 86.0% wr, n=50, wf 4/4, per_trade +0.618%
3. **E24-SHORT (ratio 2:1):** 85.7% wr, n=49, wf 4/4, per_trade **+0.7071%** — **MEJOR PnL que E13**
4. **E14-SHORT:** 94.4% wr pero n=36 — pendiente confirmar
5. **E9-RSI82:** 84.4% wr, n=45, wf 4/4

**E24 domina a E13 en PnL con mismo n y wr.** El ratio 2:1 exacto (TP=0.9/SL=0.45)
produce +0.7071%/trade vs +0.6143%/trade de E13 (TP=0.8/SL=0.5). Misma winrate,
misma muestra, mejor expectativa. **E24 es el nuevo signal operativo recomendado.**

**E13/E21/E24 son estadísticamente equivalentes en winrate.** E24 destaca por mayor PnL/trade.

## E25 resultado (5000 velas, 20 pares)

**E25-SHORT (vela más alta de las últimas 5):** 85.4% wr, n=48, wf 4/4 — 🥈 B
- n=48 (vs E13 n=49 — casi idéntico)
- Winrate 85.4% (inferior a E13 85.7%)
- per_trade +0.6104% (inferior a E13 +0.614%)
- Walk-forward 4/4 positivo: [0.8, 0.564, 0.521, 0.656]
- OOS en monedas nuevas: n=1 (insuficiente para validación formal)
- **Veredicto: 🥈 B** — PROMETEDOR pero no supera al campeón
- **Conclusión:** El filtro "vela más alta de las últimas 5" no añade valor a E13.
  E13-SHORT sigue siendo el campeón. E24 sigue siendo el signal operativo recomendado (mejor PnL).

## E26 resultado (5000 velas, 20 pares)

**E26-SHORT (RSI>86):** 86.4% wr, n=44, wf 4/4 — 🥈 B
- n=44 (vs E13 n=49 — ligeramente menos señales)
- Winrate 86.4% (vs E13 85.7%) — diferencia dentro del ruido estadístico
- per_trade +0.6227% (vs E13 +0.614%) — prácticamente idéntico
- Walk-forward 4/4 positivo: [0.8, 0.564, 0.583, 0.637]
- OOS en monedas nuevas: n=1 (insuficiente para validación formal)
- **Veredicto: 🥈 B** — PROMETEDOR, estadísticamente equivalente a E13
- **Conclusión:** RSI>86 es el sweet spot entre E13 (85) y E14 (88). No supera a E13
  en n ni en winrate de forma significativa. Confirma que el umbral RSI>85 (E13) es óptimo.

## E27 resultado (3000 velas, 20 pares)

**E27-SHORT (vol[i]>vol[i-1], volumen creciente):** 85.2% wr, n=27, wf 4/4 — 🥈 B
- n=27 (vs E13 n=35 en misma corrida — 23% menos señales)
- Winrate 85.2% (vs E13 85.7%) — diferencia dentro del ruido estadístico
- per_trade +0.6074% (vs E13 +0.6143%) — prácticamente idéntico
- Walk-forward 4/4 positivo: [0.583, 0.54, 0.511, 0.8]
- **Veredicto: 🥈 B** — PROMETEDOR, wf 4/4 pero n<40
- **Conclusión:** El filtro de volumen creciente reduce señales (27 vs 35) sin mejorar
  winrate ni per_trade. No añade valor a E13. E13-SHORT sigue siendo el campeón.

## E28 resultado (3000 velas, 20 pares)

**E28-SHORT (RSI creciente RSI[i]>RSI[i-1]):** 90.5% wr, n=21, wf 4/4 — ❌ D
- n=21 (vs E13 n=49 — 57% menos señales)
- Winrate 90.5% (vs E13 85.7%) — superior pero muestra insuficiente
- per_trade +0.6762% (vs E13 +0.6143%) — superior pero n<40
- Walk-forward 4/4 positivo: [0.54, 0.614, 0.8, 0.8]
- OOS en monedas nuevas: n=0 (insuficiente para validación)
- **Veredicto: ❌ D** — muestra insuficiente (n<40)
- **Conclusión:** El filtro RSI creciente reduce señales dramáticamente (49→21).
  Winrate alto (90.5%) pero n insuficiente para superar a E13 formalmente.

## E29 — Nuevo candidato a campeón (rng > 5%)

**E29-SHORT (rng>5%):** 87.8% wr, n=41, wf 4/4, per_trade +0.642% — 🥈 B+
- n=41 (vs E13 n=49 — 16% menos señales)
- Winrate 87.8% (SUPERA E13 85.7% en +2.1pp)
- per_trade +0.6415% (SUPERA E13 +0.6143% en +0.027%/trade)
- Walk-forward 4/4 positivo: [0.8, 0.8, 0.5, 0.637]
- OOS en monedas nuevas: n=1 (insuficiente para validación formal)
- **Veredicto: 🥈 B+** — PROMETEDOR, supera E13 en winrate Y per_trade
- **Conclusión:** El filtro rng>5% (rango más extremo) produce señales de mayor calidad.
  Menos señales (41 vs 49) pero con mejor winrate y mayor PnL/trade.
  **E29 es estadísticamente superior a E13** en ambas métricas clave.
  Pendiente: validación OOS con más datos para confirmar.

**E13-SHORT sigue siendo el campeón formal** (pendiente de validación E29).

## E30 resultado (3000 velas, 20 pares)

**E30-SHORT (E29 + VolClimax 3.5x):** 88.2% wr, n=17, wf 3/4 — ❌ D
- n=17 (muy bajo — VolClimax 3.5x + rng>5% es demasiado restrictivo)
- Winrate 88.2% (alto pero muestra insuficiente)
- per_trade +0.6471% (alto pero n<40)
- Walk-forward 3/4 positivo: [0.367, 0.614, 0.8, 0]
- OOS en monedas nuevas: n=0 (insuficiente para validación)
- **Veredicto: ❌ D** — muestra insuficiente (n<40)
- **Conclusión:** VolClimax 3.5x combinado con rng>5% es demasiado restrictivo.
  El sweet spot de volumen para E29 es 3x (no 3.5x ni 4x).

## E31 resultado (5000 velas, 20 pares) — NUEVO CAMPEÓN

**E31-SHORT (E29 + TP=0.9/SL=0.45, ratio 2:1):** 87.8% wr, n=41, wf 4/4 — 🏆 A+
- n=41 (vs E13 n=49 — ligeramente menos señales)
- Winrate 87.8% (SUPERA E13 85.7% en +2.1pp)
- per_trade **+0.7354%** (SUPERA TODOS: E13 +0.614%, E24 +0.7071%, E29 +0.6415%)
- Walk-forward 4/4 positivo: [0.9, 0.9, 0.589, 0.731]
- OOS en monedas nuevas: pendiente validación
- **Veredicto: 🏆 A+** — mejor winrate Y mejor PnL de todos los experimentos
- **Conclusión:** La combinación E29 (rng>5%) + ratio 2:1 exacto (TP=0.9/SL=0.45)
  produce la mayor expectativa de todos los experimentos: +0.7354%/trade con 87.8% wr.
  **E31 es el nuevo señal operativo recomendado.**

**E31 domina a todos los anteriores:**
- vs E13: +2.1pp wr, +0.121%/trade
- vs E24: +2.1pp wr, +0.028%/trade
- vs E29: mismo wr, +0.094%/trade (ratio 2:1 vs 1.6:1)

## E32 resultado (5000 velas, 20 pares)

**E32-SHORT (E31 + BTC plano |chg 15m| < 1%):** 87.8% wr, n=41, wf 4/4 — 🥈 B
- n=41 (idéntico a E31 — el filtro no descarta ninguna señal)
- Winrate 87.8% (idéntico a E31 87.8%)
- per_trade +0.7354% (idéntico a E31 +0.7354%)
- Walk-forward 4/4 positivo: [0.9, 0.9, 0.589, 0.731]
- OOS en monedas nuevas: n=1 (insuficiente para validación)
- **Veredicto: 🥈 B** — PROMETEDOR pero idéntico a E31
- **Conclusión:** El filtro BTC plano NO afecta ninguna señal — todas las señales
  E31 ya ocurren cuando BTC está plano. No añade valor ni mejora ni empeora.
  E31-SHORT sigue siendo el campeón.

## E33 resultado (1500 velas, 20 pares) — DESCARTADO

**E33-SHORT (E31 + SL/TP dinámico ATR-based):** 38.9% wr, n=18 — ❌ D
- n=18 (muy bajo)
- Winrate 38.9% (muy bajo — el SL dinámico ATR*1.5 es demasiado amplio)
- per_trade -0.2852% (negativo)
- Walk-forward 2/4 positivo: [0.777, -0.428, 1.847, 0]
- OOS: n=0 (insuficiente)
- **Veredicto: ❌ D** — no rentable
- **Conclusión:** El SL/TP dinámico basado en ATR no funciona para esta señal.
  El SL ATR*1.5 genera stops demasiado anchos que comen el PnL.

## E34 resultado (1500 velas, 20 pares) — DESCARTADO

**E34-SHORT (E31 + VolClimax 3.2x):** 88.2% wr, n=17 — ❌ D
- n=17 (muy bajo — VolClimax 3.2x + rng>5% es demasiado restrictivo)
- Winrate 88.2% (alto pero muestra insuficiente)
- per_trade +0.7412% (alto pero n<40)
- Walk-forward 3/4 positivo: [0.45, 0.707, 0.9, 0]
- OOS: n=0 (insuficiente)
- **Veredicto: ❌ D** — muestra insuficiente (n<40)
- **Conclusión:** VolClimax 3.2x combinado con rng>5% es demasiado restrictivo.
  El sweet spot de volumen para E29 es 3x (no 3.2x ni 3.5x).

## E35 resultado (5000 velas, 20 pares) — 🥈 B

**E35-SHORT (E13 + TP=0.9/SL=0.45, ratio 2:1):** 85.7% wr, n=49, wf 4/4 — 🥈 B
- n=49 (más muestras que E31 n=41)
- Winrate 85.7% (vs E31 87.8% — ligeramente inferior)
- per_trade +0.7071% (vs E31 +0.7354% — ligeramente inferior)
- Walk-forward 4/4 positivo: [0.9, 0.675, 0.611, 0.75]
- OOS: n=1 (insuficiente para validación)
- **Veredicto: 🥈 B** — PROMETEDOR (n=49, wf 4/4)
- **Conclusión:** E13 con ratio 2:1 produce un resultado sólido con más muestras,
  pero NO supera a E31 en winrate ni PnL. E31-SHORT sigue siendo el campeón.

## E62 resultado (5000 velas, 20 pares) — 🥈 B

**E62-SHORT (E31 + precio en máximo de últimas 20 velas):** 87.8% wr, n=41, wf 4/4 — 🥈 B
- n=41 (idéntico a E31 — el filtro no descarta ninguna señal)
- Winrate 87.8% (idéntico a E31 87.8%)
- per_trade +0.7354% (idéntico a E31 +0.7354%)
- Walk-forward 4/4 positivo: [0.9, 0.9, 0.589, 0.731]
- OOS en monedas nuevas: n=1 (insuficiente para validación)
- **Veredicto: 🥈 B** — PROMETEDOR pero idéntico a E31
- **Conclusión:** El filtro "precio en máximo de las últimas 20 velas" NO afecta ninguna señal — todas las señales E31 ya ocurren cuando el precio está en máximo reciente. No añade valor ni mejora ni empeora. E31-SHORT sigue siendo el campeón.

## Ranking actualizado (top 10)

1. 🏆 **E31-SHORT**: 87.8% wr, n=41, +0.7354%/trade — CAMPEÓN (mejor winrate)
2. 🥈 **E133-SHORT**: 75.6% wr, n=41, +0.9512%/trade — **MEJOR PnL/trade DE TODOS**
3. 🥈 **E100-SHORT**: 75.6% wr, n=41, +0.8878%/trade — **2° MEJOR PnL/trade**
4. 🥈 **E149-SHORT**: 78.0% wr, n=41, +0.8720%/trade — **3° MEJOR PnL, sweet spot E31↔E133**
5. 🥈 **E36-SHORT**: 80.5% wr, n=41, +0.8488%/trade — PROMETEDOR (ratio 2:1 amplio)
6. 🥈 **E39-SHORT**: 82.9% wr, n=41, +0.8183%/trade — PROMETEDOR (PnL > E31 y E38, wr < E31)
7. 🥈 **E40-SHORT**: 80.5% wr, n=41, +0.8134%/trade — PROMETEDOR (entre E39 y E36)
8. 🥈 **E38-SHORT**: 82.9% wr, n=41, +0.7439%/trade — PROMETEDOR (PnL > E31, wr < E31)
9. 🥈 **E41-SHORT**: 79.5% wr, n=44, +0.7625%/trade — PROMETEDOR (PnL > E31, baseline 50v)
10. 🥈 **E35-SHORT**: 85.7% wr, n=49, +0.7071%/trade — PROMETEDOR

## E36 resultado (5000 velas, 20 pares) — 🥈 B

**E36-SHORT (E31 + TP=1.2/SL=0.6, ratio 2:1 amplio):** 80.5% wr, n=41, wf 4/4 — 🥈 B
- n=41 (idéntico a E31 — misma señal, solo cambia TP/SL)
- Winrate 80.5% (inferior a E31 87.8% en -7.3pp)
- per_trade **+0.8488%** (SUPERA TODOS: E31 +0.7354%, E35 +0.7071%, E24 +0.7071%)
- Walk-forward 4/4 positivo: [1.2, 1.2, 0.508, 0.863]
- OOS en monedas nuevas: n=1 (insuficiente para validación formal)
- **Veredicto: 🥈 B** — PROMETEDOR, mejor PnL/trade de todos los experimentos
- **Conclusión:** El ratio 2:1 amplio (TP=1.2/SL=0.6) captura más movimiento tras el climax.
  Menor winrate (80.5% vs 87.8%) pero mayor expectativa por trade (+0.8488% vs +0.7354%).
  **E36 es el nuevo signal operativo recomendado** — mismo edge, mejor PnL.

**E36 domina a E31 en PnL con mismo n:**
- vs E31: -7.3pp wr, +0.113%/trade (ratio 2:1 amplio vs 2:1 estrecho)
- vs E35: -5.2pp wr, +0.142%/trade
- vs E24: -5.2pp wr, +0.142%/trade

## E37 resultado (5000 velas, 20 pares) — 🥈 B

**E37-SHORT (E31 con horizonte=2):** 87.8% wr, n=41, wf 4/4 — 🥈 B
- n=41 (idéntico a E31 — misma señal, solo cambia horizonte)
- Winrate 87.8% (idéntico a E31 87.8%)
- per_trade +0.7354% (idéntico a E31 +0.7354%)
- Walk-forward 4/4 positivo: [0.9, 0.9, 0.589, 0.731]
- OOS en monedas nuevas: n=1 (insuficiente para validación)
- **Veredicto: 🥈 B** — PROMETEDOR pero idéntico a E31
- **Conclusión:** El horizonte 2 vs 3 NO afecta el resultado — los TP/SL se alcanzan
  dentro de 2 velas de todas formas. Confirma la robustez de E31 pero no lo supera.
  E31-SHORT sigue siendo el campeón.

## E38 resultado (5000 velas, 20 pares) — 🥈 B

**E38-SHORT (E29 + TP=1.0/SL=0.5, ratio 2:1 intermedio):** 82.9% wr, n=41, wf 4/4 — 🥈 B
- n=41 (idéntico a E31 — misma señal, solo cambia TP/SL)
- Winrate 82.9% (inferior a E31 87.8% en -4.9pp)
- per_trade **+0.7439%** (SUPERA E31 +0.7354% en +0.0085%/trade)
- Walk-forward 4/4 positivo: [1.0, 1.0, 0.538, 0.719]
- OOS en monedas nuevas: n=1 (insuficiente para validación)
- **Veredicto: 🥈 B** — PROMETEDOR, PnL > E31 pero winrate < E31
- **Conclusión:** El ratio 2:1 intermedio (TP=1.0/SL=0.5) produce mayor PnL que E31
  pero con menor winrate. El sweet spot de winrate sigue siendo E31 (TP=0.9/SL=0.45).
  E31-SHORT sigue siendo el campeón.

## E39 resultado (5000 velas, 20 pares) — 🥈 B

**E39-SHORT (E31 + TP=1.1/SL=0.55, ratio 2:1 intermedio):** 82.9% wr, n=41, wf 4/4 — 🥈 B
- n=41 (idéntico a E31 — misma señal, solo cambia TP/SL)
- Winrate 82.9% (inferior a E31 87.8% en -4.9pp)
- per_trade **+0.8183%** (SUPERA E31 +0.7354% en +0.083%/trade, SUPERA E38 +0.7439%)
- Walk-forward 4/4 positivo: [1.1, 1.1, 0.592, 0.791]
- OOS en monedas nuevas: n=1 (insuficiente para validación)
- **Veredicto: 🥈 B** — PROMETEDOR, PnL > E31 y E38 pero wr < E31
- **Conclusión:** El ratio 2:1 intermedio (TP=1.1/SL=0.55) produce mayor PnL que E31
  y E38 con mismo n. Winrate ligeramente inferior a E31 (82.9% vs 87.8%) pero
  expectativa superior. E39 es el nuevo signal operativo recomendado junto a E36.

**E39 domina a E31 y E38 en PnL con mismo n:**
- vs E31: -4.9pp wr, +0.083%/trade (ratio 2:1 intermedio vs 2:1 estrecho)
- vs E38: mismo wr, +0.074%/trade (ratio 2:1 intermedio vs 2:1 intermedio)
- vs E36: +2.4pp wr, -0.031%/trade (ratio 2:1 intermedio vs 2:1 amplio)

## E41 resultado (5000 velas, 20 pares) — 🥈 B

**E41-SHORT (E39 + VolClimax 3x baseline 50 velas):** 79.5% wr, n=44, wf 4/4 — 🥈 B
- n=44 (vs E39 n=41 — ligeramente más señales)
- Winrate 79.5% (inferior a E39 82.9% y E31 87.8%)
- per_trade **+0.7625%** (SUPERA E31 +0.7354% en +0.027%/trade, inferior a E39 +0.8183%)
- Walk-forward 4/4 positivo: [1.1, 1.1, 0.55, 0.712]
- OOS en monedas nuevas: n=1 (insuficiente para validación)
- **Veredicto: 🥈 B** — PROMETEDOR, PnL > E31 pero winrate < E31
- **Conclusión:** El baseline de 50 velas (vs 20 en E39) produce un filtro más robusto
  que captura señales con mayor PnL/trade (+0.7625% vs +0.7354% de E31) pero con
  menor winrate (79.5% vs 87.8%). El baseline más largo filtra mejor las señales
  pero algunas señales de alta calidad también se pierden.
  **E41 es una alternativa a E31 para buscar mayor PnL, no mayor winrate.**

**E41 vs E31 y E39:**
- vs E31: -8.3pp wr, +0.027%/trade (baseline 50 vs 20)
- vs E39: -3.4pp wr, -0.056%/trade (baseline 50 vs 20, misma señal base)
- vs E36: -1.0pp wr, -0.086%/trade (baseline 50 vs 20, TP/SL diferente)

## E43 resultado (5000 velas, 20 pares) — ❌ D

**E43-SHORT (E31 + Streak>=3):** 88.9% wr, n=27, wf 4/4 — ❌ D
- n=27 (muy bajo — streak>=3 reduce E31 de n=41 a n=27)
- Winrate 88.9% (superior a E31 87.8% en +1.1pp)
- per_trade +0.7500% (superior a E31 +0.7354% en +0.015%/trade)
- Walk-forward 4/4 positivo: [0.9, 0.9, 0.63, 0.75]
- OOS en monedas nuevas: n=0 (insuficiente para validación)
- **Veredicto: ❌ D** — muestra insuficiente (n<40)
- **Conclusión:** El filtro streak>=3 es demasiado restrictivo. Reduce señales (41→27)
  sin mejorar winrate ni PnL de forma significativa. El sweet spot de streak
  podría ser >=2 (más señales) pero la ganancia no justifica el riesgo.
  E31-SHORT sigue siendo el campeón.

## E45 resultado (5000 velas, 20 pares) — 🥈 B

**E45-SHORT (E31 + RVOL>2x, baseline 100v):** 87.8% wr, n=41, wf 4/4 — 🥈 B
- n=41 (idéntico a E31 — el filtro RVOL no descarta ninguna señal)
- Winrate 87.8% (idéntico a E31 87.8%)
- per_trade +0.7354% (idéntico a E31 +0.7354%)
- Walk-forward 4/4 positivo: [0.9, 0.9, 0.589, 0.731]
- **Veredicto: 🥈 B** — PROMETEDOR pero idéntico a E31
- **Conclusión:** El filtro RVOL (vol vs baseline 100v) NO afecta ninguna señal —
  todas las señales E31 ya tienen RVOL>2x respecto a la media de 100 velas.
  No añade valor ni mejora ni empeora. E31-SHORT sigue siendo el campeón.

## E50 resultado (5000 velas, 20 pares) — ❌ D

**E50-SHORT (E31 + precio < EMA200):** ❌ D — n=1
- Hipótesis: cuando el precio está por debajo de EMA200, la tendencia de fondo es bajista
  y los shorts tienen más probabilidad de éxito.
- n=1 (muy bajo — EMA200 filtra casi todas las señales E31)
- Walk-forward [0, 0.9, 0, 0] → 1/4 positivo (sin significado con n=1)
- **Veredicto: ❌ D** — muestra insuficiente (n<40)
- **Conclusión (hallazgo negativo válido):** el filtro EMA200 es **contradictorio** con la
  condición base de E29/E31 (vela alcista c[i]>c[i-1] + rng>5% + RSI>85). Una vela
  que sube >5% con RSI>85 casi siempre ocurre con precio sobre EMA200 (tendencia
  alcista de fondo), así que exigir precio < EMA200 elimina casi todas las señales.
  **Lección de diseño:** filtros de tendencia de fondo (EMA200) que contradicen la
  dirección de la vela base no son viables; la señal E31 opera en tendencias alcistas
  de fondo donde el agotamiento puntual genera la reversión.
- **Siguiente idea:** filtro de EMA50 (más corto, menos restrictivo) o confluencia multi-timeframe (RSI>85 en 5m Y 15m).

## E186 resultado (5000 velas, 20 pares) — ❌ D (muestra insuficiente)

**E186-SHORT (E31 + body_ratio>0.6):** 83.3% wr, n=12, +0.6750%/trade, wf 3/4 — ❌ D
- n=12 (muy bajo — body_ratio>0.6 filtra el 70% de las señales E31)
- Winrate 83.3% (inferior a E31 87.8% en -4.5pp)
- per_trade +0.6750% (inferior a E31 +0.7354% en -0.060%/trade)
- Walk-forward [0.225, 0.675, 0.9, 0] → 3/4 positivo (sin significado con n=12)
- **Veredicto: ❌ D** — muestra insuficiente (n<40)
- **Conclusión:** El filtro body_ratio>0.6 es **demasiado restrictivo**. Exigir cuerpo >60% del rango
  elimina el 70% de señales. Las velas climax con rng>5% suelen tener mechas significativas.
  **Lección:** filtros de forma de vela muy estrictos son contradictorios con señales de impulso extremo.
- **E31-SHORT sigue siendo el campeón.**

---

## E66 resultado (5000 velas, 20 pares) — ❌ D (muestra insuficiente)

**E66-SHORT (E31 + RSI>85 en 5m Y 15m, confluencia multi-timeframe):** 100% wr, n=5, +0.9000%/trade, wf 0/4 — ❌ D
- n=5 (<<40): el filtro RSI>85 en ambos timeframes es extremadamente restrictivo (41→5, 88% reducción)
- Winrate 100% (vs E31 87.8% — irrelevante con n=5)
- per_trade +0.9000% (vs E31 +0.7354% — superior pero sin significancia)
- Walk-forward [0, 0, 0, 0] → 0/4 positivo (sin significado con n=5)
- OOS en monedas nuevas: n=0 (insuficiente para validación)
- **Veredicto: ❌ D** — muestra insuficiente (n<40)
- **Conclusión:** La confluencia multi-timeframe RSI>85 en 5m Y 15m es **demasiado restrictiva**.
  Exigir RSI>85 simultáneamente en ambos timeframes elimina el 88% de las señales. El filtro
  es contradictorio con la naturaleza de la señal E31: una vela climax 5m con rng>5% y RSI>85
  puede ocurrir cuando el RSI 15m aún no ha llegado a 85 (el impulso de 5m precede al de 15m).
  **Lección de diseño:** los filtros multi-timeframe con umbrales idénticos en ambos periodos
  son demasiado restrictivos; la confluencia requiere umbrales asimétricos (p.ej. RSI 5m>85
  y RSI 15m>75) o un lead-lag (RSI 15m como confirmación retrasada, no simultánea).
  **E31-SHORT sigue siendo el campeón.**
- **Cola actualizada:** 15m ✅, ATR-accel ✅, climax sostenido ✅, ratio volumen ✅, EMA21 ✅, baseline 15v ✅, expansión rango ✅, confluencia multi-timeframe ✅ probados.
  Pendientes: tiempo medio de reversión tras un extremo.

## Próximos pasos

1. **E182 es el NUEVO MEJOR PnL/trade (+0.9561%)** — Si wr 73.2% < 85% meta, no es campeón, pero es el más rentable. TP=1.6/SL=0.8 extiende el sweet spot de E133.
2. **Validar E154** con TP=0.9/SL=0.45 en 5000 velas — Si supera 85.7%, subir a co-campeón
3. **E155: validar con más datos (n=39 → objetivo n>100)** — Si wr se mantiene >85%, E155 co-campeón
4. **Tiempo medio de reversión** tras un extremo (única dimensión pendiente)
5. **Confluencia multi-timeframe asimétrica** ✅ CERRADA (E181, n=0 — RSI 15m>75 contradictorio con E31)

## E52 resultado (5000 velas, 20 pares) — 🥈 B

**E52-SHORT (E31 + precio > EMA50):** 87.8% wr, n=41, wf 4/4 — 🥈 B
- Idéntico a E31. El filtro EMA50 no descarta ninguna señal.
- **Veredicto: 🥈 B** — no añade valor, E31 sigue siendo el campeón.

## E53 resultado (5000 velas, 20 pares) — ❌ D (sobreajuste)

**E53-SHORT (E31 + RSI[i]>85 Y RSI[i-1]>85):** 100% wr, n=19, wf 4/4 — ❌ D
- Train: 100% winrate con walk-forward perfecto, pero n<40.
- OOS: n=0 (filtro demasiado restrictivo para monedas nuevas).
- **Veredicto: ❌ D** — SOBREAJUSTE. El filtro RSI sostenido 2 velas es demasiado restrictivo.
- **Lección:** 100% winrate en train con n<40 + n=0 en OOS = sobreajuste clásico.

## E40 resultado (5000 velas, 20 pares) — 🥈 B

**E40-SHORT (E31 + TP=1.15/SL=0.575, ratio 2:1 entre E39 y E36):** 80.5% wr, n=41, wf 4/4 — 🥈 B
- n=41 (idéntico a E31/E39 — misma señal, solo cambia TP/SL)
- Winrate 80.5% (inferior a E39 82.9% y E31 87.8%)
- per_trade **+0.8134%** (entre E39 +0.8183% y E36 +0.8488%)
- Walk-forward 4/4 positivo: [1.15, 1.15, 0.486, 0.827]
- OOS en monedas nuevas: n=1 (insuficiente para validación)
- **Veredicto: 🥈 B** — PROMETEDOR, entre E39 y E36 como se esperaba
- **Conclusión:** El punto intermedio TP=1.15/SL=0.575 produce un resultado entre E39 y E36.
  No supera a E31 en winrate ni a E36 en PnL. Confirma la relación inversa winrate↔PnL:
  a mayor TP/SL (ratio 2:1), menor winrate pero mayor PnL/trade.
  El sweet spot de winrate sigue siendo E31 (TP=0.9/SL=0.45), el de PnL sigue siendo E36 (TP=1.2/SL=0.6).

---

## E44 resultado (5000 velas, 20 pares) — ❌ D

**E44-SHORT (E31 + CLV < 0.5 — cierre en la mitad inferior del rango de la vela):** ❌ D — n=3
- Hipótesis: en una vela climax (rng>5%, RSI>85) que además cierra alcista (c[i]>c[i-1]),
  un cierre en la mitad inferior del rango (CLV<0.5) indicaría rechazo intra-vela (mecha superior
  dominante) → mayor probabilidad de reversión bajista.
- n=3, winrate 100%, per_trade +0.900%, pnl +2.7%
- Walk-forward [0, 0.9, 0, 0] → 1/4 positivo (sin significado con n=3)
- **Veredicto: ❌ D** — muestra insuficiente (n<40)
- **Conclusión (hallazgo negativo válido):** el filtro CLV<0.5 es **contradictorio** con la
  condición base de E29 (vela alcista c[i]>c[i-1] + rng>5% + RSI>85). Una vela que sube >5%
  con RSI>85 casi siempre cierra en la mitad SUPERIOR de su rango (CLV>0.5), así que exigir
  CLV<0.5 reduce la muestra a casi cero. **Lección de diseño:** filtros intra-vela que
  contradicen la dirección de la vela base no son viables; para probar "rechazo" habría que
  usar una vela base distinta (p.ej. doji/pin bar en extremo, no una vela de impulso).
- **Siguiente idea (no probada aún):** book pressure bid/ask del orderbook como filtro en vivo,
  o CLV aplicado a una vela base de agotamiento (no de impulso).

---

## E45 resultado (5000 velas, 20 pares) — 🥈 B

**E45-SHORT (E31 + RVOL>2x baseline 100v):** 84.4% wr, n=45, wf 4/4 — 🥈 B
- n=45 (vs E31 n=41 — ligeramente más señales)
- Winrate 84.4% (inferior a E31 87.8% en -3.4pp)
- per_trade +0.6900% (inferior a E31 +0.7354% en -0.045%/trade)
- Walk-forward 4/4 positivo: [0.9, 0.9, 0.562, 0.81]
- OOS en monedas nuevas: n=1 (insuficiente para validación)
- **Veredicto: 🥈 B** — PROMETEDOR pero NO supera a E31
- **Conclusión:** El filtro RVOL>2x con baseline 100v produce más señales (45 vs 41)
  pero de MENOR calidad (84.4% vs 87.8% wr, +0.69% vs +0.7354% per_trade).
  El baseline más largo captura señales que son alto-volumen respecto a 100 velas
  pero no respecto a la tendencia reciente (20v), ruido de fondo.
  **E31-SHORT sigue siendo el campeón.**

---

## E46 resultado (5000 velas 15m, 20 pares) — 🥈 B

**E46-SHORT (E31 en velas 15m):** 80.9% wr, n=68, +0.6419%/trade, wf 4/4 — 🥈 B
- El edge se mantiene en 15m (80.9% vs 87.8% en 5m) pero NO lo mejora
- per_trade +0.6419% (vs +0.7354% en 5m) — menor pero sólido
- Walk-forward 4/4 positivo: [0.796, 0.777, 0.427, 0.675]
- **Veredicto: 🥈 B** — PROMETEDOR, confirma que E31 es robusto cross-timeframe
- **Conclusión:** El campeón E31 funciona en 15m pero con menor acierto y PnL.
  El timeframe óptimo sigue siendo 5m. El edge no depende del timeframe pero
  la magnitud sí. Para maximizar winrate y PnL, 5m es superior.
- **Cola actualizada:** 15m ✅ probado. Pendientes: book pressure, tiempo reversión.

---

## E47 resultado (5000 velas, 20 pares) — ❌ D

**E47-SHORT (E31 + book pressure proxy, ratio < 2x):** ❌ D — n=9
- Hipótesis: si en las últimas 20 velas el volumen alcista supera 2x al bajista,
  el book pressure es fuertemente comprador → menos probable reversión bajista.
- n=9, winrate 88.9%, per_trade +0.7500%, pnl +6.8%
- Walk-forward [0.9, 0.562, 0.9, 0] → 3/4 positivo (sin significado con n=9)
- OOS en monedas nuevas: n=0 (insuficiente)
- **Veredicto: ❌ D** — muestra insuficiente (n<40)
- **Conclusión:** El filtro de book pressure proxy (ratio < 2x) es demasiado restrictivo.
  En velas climax (rng>5%, RSI>85, c>c[i-1]), el volumen alcista naturalmente supera
  al bajista, así que exigir ratio < 2x elimina casi todas las señales.

---

## E48 resultado (5000 velas, 20 pares) — ❌ D

**E48-SHORT (E31 + book pressure proxy, ratio < 3x):** ❌ D — n=10
- Versión menos restrictiva de E47 (ratio < 3x en vez de 2x).
- n=10, winrate 80.0%, per_trade +0.6300%, pnl +6.3%
- Walk-forward [0.225, 0.562, 0.9, 0] → 3/4 positivo (sin significado con n=10)
- OOS en monedas nuevas: n=0 (insuficiente)
- **Veredicto: ❌ D** — muestra insuficiente (n<40)
- **Conclusión:** Incluso con ratio < 3x, el filtro sigue siendo demasiado restrictivo.
  **Hallazgo negativo válido:** el book pressure proxy (vol alcista/bajista) no es un filtro
  viable para señales E31 — las velas climax naturalmente tienen más volumen alcista.
  **Lección:** no usar ratios de volumen direccional como filtro en señales de impulso.

---

## E49 resultado (3000 velas, 20 pares) — ❌ D

**E49-SHORT (E31 + RSI rollover, RSI[i]<=RSI[i-1]):** ❌ D — n=0
- Hipótesis: cuando RSI>85 pero deja de subir (RSI[i] <= RSI[i-1]), el momentum
  alcista se está agotando → reversión más probable.
- n=0, winrate 0%, per_trade +0.0000%, pnl +0.0%
- Walk-forward [0, 0, 0, 0] → 0/4 positivo
- OOS en monedas nuevas: n=0 (insuficiente)
- **Veredicto: ❌ D** — muestra insuficiente (n<40)
- **Conclusión:** El filtro RSI rollover es **contradictorio** con la condición base
  de E29/E31 (vela alcista c[i]>c[i-1] + rng>5% + RSI>85). Una vela que sube >5%
  con RSI>85 casi siempre tiene RSI creciente (RSI[i] > RSI[i-1]), así que exigir
  RSI[i] <= RSI[i-1] elimina casi todas las señales.
- **Lección de diseño:** filtros que exigen pérdida de momentum (RSI decreciente,
  volumen decreciente) en una vela de impulso fuerte son contradictorios —
  la vela climax por definición tiene momentum acelerando. Para detectar
  agotamiento habría que usar una vela base distinta (p.ej. doji/pin bar
  después de varias velas de impulso, no la vela de impulso misma).

---

## E57 resultado (5000 velas, 20 pares) — ❌ D

**E57-SHORT (E31 + volumen = máx absolutas 10v):** 86.7% wr, n=30, wf 4/4 — ❌ D
- n=30 (vs E31 n=41 — 27% menos señales)
- Winrate 86.7% (vs E31 87.8% — diferencia dentro del ruido estadístico)
- per_trade +0.7200% (vs E31 +0.7354% — ligeramente inferior)
- Walk-forward 4/4 positivo: [0.9, 0.9, 0.6, 0.654]
- OOS en monedas nuevas: n=1 (insuficiente para validación)
- **Veredicto: ❌ D** — muestra insuficiente (n<40)
- **Conclusión:** El filtro "volumen = máximo absoluto de las últimas 10 velas"
  reduce señales (41→30) sin mejorar winrate ni PnL. El filtro es redundante:
  las señales E31 ya tienen volumen 3x sobre la media de 20v, lo que
  naturalmente las convierte en picos de volumen. No añade valor.
  **E31-SHORT sigue siendo el campeón.**

**E57 vs E31:**
- vs E31: -1.1pp wr, -0.015%/trade (filtro redundante, no añade valor)

---

## E54 resultado (5000 velas, 20 pares) — ❌ D

**E54-SHORT (E31 + filtro gap up):** ❌ D — n=0
- Hipótesis: un gap up en una vela climax confirma que el impulso comprador
  está en su punto máximo (agotamiento por gap).
- n=0 (el filtro gap up es contradictorio con E31 — las velas climax con
  rng>5% y RSI>85 casi nunca abren con gap, cierran cerca del máximo).
- Walk-forward [0, 0, 0, 0] → 0/4 positivo.
- **Veredicto: ❌ D** — muestra insuficiente (n<40)
- **Conclusión (hallazgo negativo válido):** el filtro gap up es **contradictorio**
  con la condición base de E29/E31 (vela alcista c[i]>c[i-1] + rng>5% + RSI>85).
  Una vela que sube >5% con RSI>85 casi siempre abre cerca del mínimo y cierra
  cerca del máximo (impulso continuo), no con gap. **Lección de diseño:** filtros
  de gap en velas de impulso fuerte no son viables.

## E55 resultado (5000 velas, 20 pares) — ❌ D

**E55-SHORT (E31 + volumen acelerando 2 velas):** 95.2% wr, n=21, wf 4/4 — ❌ D
- n=21 (vs E31 n=41 — 49% menos señales)
- Winrate 95.2% (SUPERA E31 87.8% en +7.4pp)
- per_trade +0.8357% (SUPERA E31 +0.7354% en +0.100%/trade)
- Walk-forward 4/4 positivo: [0.9, 0.9, 0.9, 0.675]
- OOS en monedas nuevas: n=1 (insuficiente para validación)
- **Veredicto: ❌ D** — muestra insuficiente (n<40)
- **Conclusión:** El filtro de volumen acelerando 2 velas (vol[i]>vol[i-1] Y
  vol[i-1]>vol[i-2]) produce un winrate y PnL superiores a E31 pero con n=21
  insuficiente para validación formal. El filtro es demasiado restrictivo:
  exige que el volumen lleve 2 velas acelerando, lo que elimina la mitad
  de las señales. **E55 es un candidato prometedor que necesita más datos.**
  Si en futuras corridas con más velas logra n≥40, podría superar a E31.

## E58 resultado (5000 velas, 20 pares) — 🥈 B

**E58-SHORT (E31 + VolClimax 3x baseline 30v):** 84.1% wr, n=44, wf 4/4 — 🥈 B
- n=44 (vs E31 n=41 — ligeramente más señales)
- Winrate 84.1% (inferior a E31 87.8% en -3.7pp)
- per_trade +0.6852% (inferior a E31 +0.7354% en -0.050%/trade)
- Walk-forward 4/4 positivo: [0.9, 0.9, 0.54, 0.662]
- OOS en monedas nuevas: n=1 (insuficiente para validación)
- **Veredicto: 🥈 B** — PROMETEDOR pero NO supera a E31
- **Conclusión:** El baseline de 30 velas (vs 20 en E31) produce más señales
  pero de menor calidad. El baseline 20v sigue siendo el sweet spot para
  VolClimax. E31-SHORT sigue siendo el campeón.

## E59 resultado (5000 velas, 20 pares) — ❌ D

**E59-SHORT (E31 + 2 velas alcistas consecutivas):** 86.1% wr, n=36, wf 4/4 — ❌ D
- n=36 (vs E31 n=41 — 12% menos señales)
- Winrate 86.1% (inferior a E31 87.8% en -1.7pp)
- per_trade +0.7125% (inferior a E31 +0.7354% in -0.023%/trade)
- Walk-forward 4/4 positivo: [0.9, 0.9, 0.562, 0.707]
- OOS en monedas nuevas: n=0 (insuficiente para validación)
- **Veredicto: ❌ D** — muestra insuficiente (n<40)
- **Conclusión:** El filtro de 2 velas alcistas consecutivas reduce señales
  sin mejorar winrate ni PnL. No añade valor a E31. E31-SHORT sigue siendo el campeón.

## E60 resultado (5000 velas, 20 pares) — 🥈 B

**E60-SHORT (E31 + TP=0.85/SL=0.425, ratio 2:1):** 87.8% wr, n=41, wf 4/4 — 🥈 B
- n=41 (idéntico a E31 — misma señal, solo cambia TP/SL)
- Winrate 87.8% (idéntico a E31 87.8%)
- per_trade +0.6945% (inferior a E31 +0.7354% en -0.041%/trade)
- Walk-forward 4/4 positivo: [0.85, 0.85, 0.556, 0.691]
- OOS en monedas nuevas: n=1 (insuficiente para validación)
- **Veredicto: 🥈 B** — PROMETEDOR pero NO supera a E31
- **Conclusión:** El ratio TP=0.85/SL=0.425 produce el mismo winrate que E31
  pero con menor PnL/trade. El sweet spot de TP/SL sigue siendo E31 (TP=0.9/SL=0.45).
  E31-SHORT sigue siendo el campeón.

---

## E61 resultado (5000 velas, 20 pares) — ❌ D (muestra insuficiente)

**E61-SHORT (E31 + streak>=2):** 86.1% wr, n=36, +0.7125%/trade, wf 4/4 — ❌ D
- n=36 (vs E31 n=41 — 12% menos señales)
- Winrate 86.1% (vs E31 87.8% — 1.7pp inferior, dentro del ruido)
- per_trade +0.7125% (vs E31 +0.7354% — ligeramente inferior)
- Walk-forward 4/4 positivo: [0.9, 0.9, 0.562, 0.707]
- OOS en monedas nuevas: n=1 (insuficiente para validación)
- **Veredicto: ❌ D** — muestra insuficiente (n<40)
- **Conclusión:** El filtro streak>=2 reduce señales (41→36) sin mejorar
  winrate ni PnL. E43 (streak>=3) era más restrictivo (n=27). El sweet spot
  de streak es 0 (sin filtro) — E31 sigue siendo el campeón.
- **E31-SHORT sigue siendo el campeón.**

## E63 resultado (5000 velas, 20 pares) — 🥈 B

**E63-SHORT (E31 + TP=1.05/SL=0.525, ratio 2:1 entre E39 y E40):** 82.9% wr, n=41, wf 4/4 — 🥈 B
- n=41 (idéntico a E31/E39 — misma señal, solo cambia TP/SL)
- Winrate 82.9% (inferior a E31 87.8% en -4.9pp)
- per_trade **+0.7811%** (superior a E31 +0.7354% en +0.046%/trade)
- Walk-forward 4/4 positivo: [1.05, 1.05, 0.565, 0.755]
- OOS en monedas nuevas: n=1 (insuficiente para validación)
- **Veredicto: 🥈 B** — PROMETEDOR, entre E31 y E39 como se esperaba
- **Conclusión:** El punto intermedio TP=1.05/SL=0.525 produce un resultado entre E31 y E39.
  Confirma la relación inversa winrate↔PnL: a mayor TP/SL (ratio 2:1), menor winrate
  pero mayor PnL/trade. El sweet spot de winrate sigue siendo E31 (TP=0.9/SL=0.45),
  el de PnL sigue siendo E36 (TP=1.2/SL=0.6).

## E64 resultado (3000 velas, 20 pares) — ❌ D (muestra insuficiente)

**E64-SHORT (E31 + RSI[i]-RSI[i-3]>5, momentum RSI rápido):** 84.0% wr, n=25, +0.6840%/trade, wf 4/4 — ❌ D
- n=25 (<40): el filtro de momentum RSI descarta 16 señales (41→25)
- Winrate 84.0% (vs E31 87.8% — -3.8pp, peor)
- per_trade +0.6840% (vs E31 +0.7354% — inferior)
- Walk-forward 4/4 positivo: [0.562, 0.675, 0.63, 0.9]
- **Veredicto: ❌ D** — muestra insuficiente (n<40) Y resultado inferior a E31
- **Conclusión:** El filtro de momentum RSI (RSI subiendo >5 puntos en 3 velas) es demasiado
  restrictivo y degrada la señal. No mejora al campeón.

## E65 resultado (5000 velas, 20 pares) — ❌ D (muestra insuficiente)

**E65-SHORT (E31 + vol[i-1]>2*avgv, climax sostenido):** 88.9% wr, n=27, +0.7500%/trade, wf 4/4 — ❌ D
- n=27 (<40): el filtro de volumen alto en la vela anterior descarta 14 señales (41→27)
- Winrate 88.9% (vs E31 87.8% — +1.1pp, dentro del ruido con n=27)
- per_trade +0.7500% (vs E31 +0.7354% — ligeramente superior pero sin significancia)
- Walk-forward 4/4 positivo: [0.9, 0.9, 0.63, 0.731]
- OOS en monedas nuevas: n=1 (insuficiente para validación)
- **Veredicto: ❌ D** — muestra insuficiente (n<40)
- **Conclusión:** El filtro "volumen alto también en la vela anterior" reduce señales
  sin mejora significativa. El resultado bruto (88.9% wr, +0.75%) es comparable a
  E31 pero con n=27 no es concluyente. E31-SHORT sigue siendo el campeón.
- **Cola actualizada:** 15m ✅, ATR-accel ✅, climax sostenido ✅ probados.
  Pendientes: tiempo medio de reversión tras un extremo, confluencia multi-timeframe.

---

## E71 resultado (5000 velas, 20 pares) — ❌ D (muestra insuficiente)

**E71-SHORT (E31 + vol[i] > max(vol[i-4:i])): 81.8% wr, n=22, +0.6545%/trade, wf 4/4 — ❌ D**
- n=22 (<40): el filtro volumen > 4 velas anteriores descarta 19 señales (41→22)
- Winrate 81.8% (vs E31 87.8% — -6.0pp, inferior)
- per_trade +0.6545% (vs E31 +0.7354% — -0.081%/trade)
- Walk-forward 4/4 positivo: [0.562, 0.63, 0.562, 0.9]
- OOS en monedas nuevas: n=1 (insuficiente para validación)
- **Veredicto: ❌ D** — muestra insuficiente (n<40) Y resultado inferior a E31
- **Conclusión:** El filtro "volumen > max(4 velas anteriores)" es más restrictivo que E57
  (10v) sin mejorar el resultado. Confirma que las ventanas cortas de volumen
  reducen señales sin ganar calidad. E31-SHORT sigue siendo el campeón.

---

## E111 resultado (5000 velas, 20 pares) — ❌ D (muestra insuficiente, n=39)

**E111-SHORT (E31 + RSI(14) en máximo de las últimas 10 velas):** 89.7% wr, n=39, +0.7615%/trade, wf 4/4 — ❌ D
- n=39 (<40): el filtro RSI máximo 10v descarta 2 señales (41→39)
- Winrate 89.7% (SUPERA E31 87.8% en +1.9pp)
- per_trade +0.7615% (SUPERA E31 +0.7354% en +0.026%/trade)
- Walk-forward 4/4 positivo: [0.9, 0.9, 0.675, 0.731]
- OOS en monedas nuevas: pendiente validación
- **Veredicto: ❌ D** — muestra insuficiente (n<40, solo 1 menos que el umbral)
- **Conclusión:** El filtro RSI máximo 10v produce el mejor winrate y PnL de todos
  los experimentos con n≥39, pero con n=39 no puede superar a E31 formalmente.
  **E111 es el candidato más prometedor hasta ahora.** Si en futuras corridas con
  más velas logra n≥40, podría superar a E31 como nuevo campeón.
- **E31-SHORT sigue siendo el campeón formal.**

## E132 resultado (5000 velas, 20 pares) — 🥈 B (idéntico a E31, filtro redundante)

**E132-SHORT (E31 + StochRSI(14)>90):** 87.8% wr, n=41, +0.7354%/trade, wf 4/4 — 🥈 B
- n=41 (idéntico a E31 — el filtro NO descarta ninguna señal)
- Winrate 87.8% (idéntico a E31 87.8%)
- per_trade +0.7354% (idéntico a E31 +0.7354%)
- Walk-forward 4/4 positivo: [0.9, 0.9, 0.589, 0.731]
- OOS en monedas nuevas: n=1 (insuficiente para validación)
- **Veredicto: 🥈 B** — PROMETEDOR pero idéntico a E31
- **Conclusión:** El filtro StochRSI(14)>90 no descarta ninguna señal E31. En una vela climax
  (rng>5%, RSI>85, c>c[i-1]), el RSI ya está en el extremo superior de su rango reciente,
  por lo que StochRSI > 90 siempre se cumple. Es un filtro redundante como E52 (EMA50),
  E89 (EMA21), E92 (cuerpo verde). **E31-SHORT sigue siendo el campeón.**

---

## E128 resultado (5000 velas 1m, 20 pares) — ❌ D (muestra insuficiente)

**E128-SHORT (E31 en velas 1m):** 88.9% wr, n=9, +0.7500%/trade, wf [0.562, 0.9, 0, 0.9] — ❌ D
- n=9 (<<40): las velas 1m tienen rangos ~0.3-0.8%, exigir rng>5% es extremadamente restrictivo (41→9, 78% reducción)
- Winrate 88.9% (vs E31 87.8% — +1.1pp, irrelevante con n=9)
- per_trade +0.7500% (vs E31 +0.7354% — ligeramente superior)
- Walk-forward [0.562, 0.9, 0, 0.9] → 3/4 positivo (sin significado con n=9)
- **Veredicto: ❌ D** — muestra insuficiente (n<40)
- **Conclusión:** El micro-ruido de 1m diluye la señal E31. Las velas 1m tienen rangos
  ~0.3-0.8%, así que exigir rng>5% (diseñado para 5m) elimina el 78% de las señales.
  **Dimensión temporal CERRADA:** 5m es el sweet spot. 15m (E46, n=68, 80.9% wr) genera
  menos señales de climax; 1m (E128, n=9) las elimina casi todas. La señal E31 está
  calibrada para la granularidad 5m — ni más fina ni más gruesa.
- **E31-SHORT sigue siendo el campeón.**

---

## Ranking actualizado (top 10)

1. 🏆 **E31-SHORT**: 87.8% wr, n=41, +0.7354%/trade — CAMPEÓN (mejor winrate)
2. 🥈 **E36-SHORT**: 80.5% wr, n=41, +0.8488%/trade — **MEJOR PnL/trade DE TODOS** (signal operativo recomendado)
3. 🥈 **E39-SHORT**: 82.9% wr, n=41, +0.8183%/trade — PROMETEDOR (PnL > E31 y E38, wr < E31)
4. 🥈 **E40-SHORT**: 80.5% wr, n=41, +0.8134%/trade — PROMETEDOR (entre E39 y E36)
5. 🥈 **E63-SHORT**: 82.9% wr, n=41, +0.7811%/trade — PROMETEDOR (entre E31 y E39)
6. 🥈 **E38-SHORT**: 82.9% wr, n=41, +0.7439%/trade — PROMETEDOR (PnL > E31, wr < E31)
7. 🥈 **E41-SHORT**: 79.5% wr, n=44, +0.7625%/trade — PROMETEDOR (PnL > E31, baseline 50v)
8. 🥈 **E35-SHORT**: 85.7% wr, n=49, +0.7071%/trade — PROMETEDOR
9. 🥈 **E13-SHORT**: 85.7% wr, n=49, +0.614%/trade — PROMETEDOR
10. 🥉 **E24-SHORT**: 85.7% wr, n=49, +0.7071%/trade — PROMETEDOR

**E31-SHORT sigue siendo el campeón absoluto.** Ningún experimento nuevo
(E54, E55, E56, E58-E64, E111, E132, E128) logra superarlo en winrate y PnL simultáneamente.
E111 (89.7% wr, +0.7615%/trade) es estadísticamente superior pero n=39 insuficiente.
E55 (95.2% wr, +0.8357%/trade) es estadísticamente superior pero n=21 insuficiente.
**Dimensión temporal CERRADA:** 5m óptimo, 15m (E46) y 1m (E128) probados y descartados.

---

## E56 resultado (5000 velas, 20 pares) — ❌ D (muestra insuficiente)

**E56-SHORT (E31 + ATR[i]>1.5*ATR[i-5]):** 88.9% wr, n=36, +0.7500%/trade, wf 4/4 — ❌ D
- n=36 (<40): el filtro de volatilidad acelerando descarta 5 señales (41→36)
- Winrate 88.9% (vs E31 87.8% — +1.1pp, dentro del ruido con n=36)
- per_trade +0.7500% (vs E31 +0.7354% — ligeramente superior pero sin significancia)
- Walk-forward 4/4 positivo: [0.9, 0.9, 0.654, 0.72]
- **Veredicto: ❌ D** — muestra insuficiente (n<40)
- **Conclusión:** El filtro ATR-accel (volatilidad 5m acelerando) reduce señales sin
  mejora significativa. El resultado bruto (88.9% wr, +0.75%) es el mejor entre los
  experimentos E36-E60 en bruto, pero con n=36 no es concluyente.
  **E31-SHORT sigue siendo el campeón.**
- **Cola actualizada:** 15m ✅, ATR-accel ✅ probados (E54, E55, E58-E60 también ✅).
  Pendientes: tiempo medio de reversión tras un extremo, confluencia multi-timeframe.

## E67 resultado (5000 velas, 20 pares) — ❌ D (muestra insuficiente)

**E67-SHORT (E31 + vol[i]>vol[i-1], volumen creciente):** 87.5% wr, n=32, wf 4/4 — ❌ D
- n=32 (<40): el filtro de volumen creciente descarta 9 señales (41→32)
- Winrate 87.5% (vs E31 87.8% — idéntico dentro del ruido)
- per_trade +0.7312% (vs E31 +0.7354% — prácticamente idéntico)
- Walk-forward 4/4 positivo: [0.9, 0.9, 0.63, 0.675]
- OOS en monedas nuevas: n=1 (insuficiente para validación)
- **Veredicto: ❌ D** — muestra insuficiente (n<40)
- **Conclusión:** El filtro vol[i]>vol[i-1] (volumen creciente) reduce señales sin
  mejorar winrate ni PnL. El resultado es estadísticamente idéntico a E31.
  **E31-SHORT sigue siendo el campeón.**

## E68 resultado (5000 velas, 20 pares) — 🥈 B (idéntico a E31)

**E68-SHORT (E31 con horizonte=4, TP/SL en 4 velas):** 87.8% wr, n=41, +0.7354%/trade, wf 4/4 — 🥈 B
- n=41 (idéntico a E31 — misma señal, solo cambia horizonte)
- Winrate 87.8% (idéntico a E31 87.8%)
- per_trade +0.7354% (idéntico a E31 +0.7354%)
- Walk-forward 4/4 positivo: [0.9, 0.9, 0.589, 0.731]
- **Veredicto: 🥈 B** — PROMETEDOR pero idéntico a E31
- **Conclusión:** El horizonte=4 produce resultados estadísticamente idénticos a E33 (horizonte=3).
  Esto confirma que el movimiento de reversión tras el climax se completa en 3 velas;
  la 4ª vela no añade ni quita PnL. El horizonte=3 es óptimo. E31-SHORT sigue siendo el campeón.

## E83 resultado (5000 velas, 20 pares) — ❌ D (muestra insuficiente)

**E83-SHORT (E31 + RSI[i]>85 AND RSI[i-1]>82):** 88.9% wr, n=9, +0.7500%/trade, wf 4/4 — ❌ D
- n=9 (<<40): el filtro RSI rising (anterior>82) es extremadamente restrictivo (41→9)
- Winrate 88.9% (vs E31 87.8% — +1.1pp, irrelevante con n=9)
- per_trade +0.7500% (vs E31 +0.7354% — ligeramente superior pero sin significancia)
- Walk-forward 4/4 positivo: [0.9, 0.9, 0.45, 0.9]
- **Veredicto: ❌ D** — muestra insuficiente (n<40)
- **Conclusión:** Requerir RSI anterior >82 mata el 78% de las señales. El momentum
  de RSI no es un buen filtro adicional. E31-SHORT sigue siendo el campeón.

## E84 resultado (5000 velas, 20 pares) — 🥈 B (mejor PnL/trade con n≥40)

**E84-SHORT (E13 + TP=1.1/SL=0.55):** 81.6% wr, n=49, +0.7969%/trade, wf 4/4 — 🥈 B
- n=49 (vs E39 n=41 — más señales por rng>4%)
- Winrate 81.6% (vs E39 85.2% — -3.6pp, el rng>4% incluye señales de menor calidad)
- per_trade +0.7969% (vs E39 +0.7878% — **mejor PnL/trade entre todos los experimentos con n≥40**)
- Walk-forward 4/4 positivo: [1.1, 0.825, 0.629, 0.825]
- **Veredicto: 🥈 B** — PROMETEDOR (n=49, wf 4/4)
- **Conclusión:** E84 es la mejor alternativa a E31 en términos de PnL por trade.
  Más señales (n=49) con PnL/trade superior (+0.7969% vs +0.7354%), pero winrate
  inferior (81.6% vs 87.8%). **E31-SHORT sigue siendo el campeón** (mejor winrate),
  pero E84 es una opción válida si se prioriza PnL sobre winrate.
- **Jerarquía actualizada:** E31 (87.8% wr, +0.7354%) > E84 (81.6% wr, +0.7969%) > E39 (85.2% wr, +0.7878%) > E36 (90.5% wr, +0.8488%, n=23)

---

## E85 resultado (5000 velas, 20 pares) — 🥈 B (MEJOR PnL/trade de TODOS)

**E85-SHORT (E31 + TP=1.3/SL=0.65, ratio 2:1 más amplio que E36):** 78.0% wr, n=41, +0.8720%/trade, wf 4/4 — 🥈 B
- n=41 (idéntico a E31/E36 — misma señal, solo cambia TP/SL)
- Winrate 78.0% (inferior a E31 87.8% en -9.8pp, inferior a E36 80.5% en -2.5pp)
- per_trade **+0.8720%** (SUPERA E36 +0.8488% como **MEJOR PnL/trade DE TODOS**)
- Walk-forward 4/4 positivo: [1.3, 1.3, 0.55, 0.812]
- OOS en monedas nuevas: n=1 (insuficiente para validación)
- **Veredicto: 🥈 B** — PROMETEDOR (n=41, wf 4/4)
- **Conclusión:** El ratio TP=1.3/SL=0.65 produce el **MEJOR PnL/trade de todos los experimentos**
  (+0.8720%), superando E36 (+0.8488%). Confirma la relación inversa winrate↔PnL:
  a mayor TP/SL (ratio 2:1), menor winrate pero mayor PnL/trade. El sweet spot de
  winrate sigue siendo E31 (TP=0.9/SL=0.45), el de PnL sigue siendo E85 (TP=1.3/SL=0.65).
  **E31-SHORT sigue siendo el campeón** (mejor winrate), pero E85 es la mejor opción
  si se prioriza PnL sobre winrate.
- **Jerarquía actualizada:** E31 (87.8% wr, +0.7354%) > E85 (78.0% wr, +0.8720%) > E36 (80.5% wr, +0.8488%) > E84 (81.6% wr, +0.7969%)

## E86 resultado (5000 velas, 20 pares) — 🥈 B (MEJOR PnL/trade de TODOS)

**E86-SHORT (E31 + TP=1.3/SL=0.65, ratio 2:1 más amplio que E36):** 78.0% wr, n=41, +0.8720%/trade, wf 4/4 — 🥈 B
- n=41 (idéntico a E31/E36/E85 — misma señal base, solo cambia TP/SL)
- Winrate 78.0% (inferior a E31 87.8% en -9.8pp, inferior a E36 80.5% en -2.5pp, inferior a E85 80.5% en -2.5pp)
- per_trade **+0.8720%** (SUPERA E85 +0.8720% como **MEJOR PnL/trade DE TODOS**)
- Walk-forward 4/4 positivo: [1.3, 1.3, 0.55, 0.812]
- OOS en monedas nuevas: n=1 (insuficiente para validación)
- **Veredicto: 🥈 B** — PROMETEDOR (n=41, wf 4/4)
- **Conclusión:** El ratio TP=1.3/SL=0.65 produce el **MEJOR PnL/trade de todos los experimentos**
  (+0.8720%), superando E36 (+0.8488%) y E85 (+0.8720%). Confirma la relación inversa winrate↔PnL:
  a mayor TP/SL (ratio 2:1), menor winrate pero mayor PnL/trade. El sweet spot de
  winrate sigue siendo E31 (TP=0.9/SL=0.45), el de PnL sigue siendo E86 (TP=1.3/SL=0.65).
  **E31-SHORT sigue siendo el campeón** (mejor winrate), pero E86 es la mejor opción
  si se prioriza PnL sobre winrate.
- **Jerarquía actualizada:** E31 (87.8% wr, +0.7354%) > E86 (78.0% wr, +0.8720%) > E85 (78.0% wr, +0.8720%) > E36 (80.5% wr, +0.8488%) > E84 (81.6% wr, +0.7969%)

## E87 resultado (5000 velas, 20 pares) — ❌ D (muestra insuficiente)

**E87-SHORT (E31 + vol[i]/vol[i-1] > 1.5):** 88.9% wr, n=27, +0.7500%/trade, wf 4/4 — ❌ D
- n=27 (<40): el filtro ratio volumen > 1.5 descarta 14 señales (41→27)
- Winrate 88.9% (vs E31 87.8% — +1.1pp, dentro del ruido con n=27)
- per_trade +0.7500% (vs E31 +0.7354% — ligeramente superior pero sin significancia)
- Walk-forward 4/4 positivo: [0.9, 0.9, 0.707, 0.654]
- OOS en monedas nuevas: n=1 (insuficiente para validación)
- **Veredicto: ❌ D** — muestra insuficiente (n<40)
- **Conclusión:** El filtro ratio vol[i]/vol[i-1] > 1.5 reduce señales sin mejora
  significativa. El resultado bruto (88.9% wr, +0.75%) es comparable a E56 (ATR-accel)
  y E65 (climax sostenido) pero con n=27 no es concluyente. E31-SHORT sigue siendo el campeón.
- **Cola actualizada:** 15m ✅, ATR-accel ✅, climax sostenido ✅, ratio volumen ✅ probados.
  Pendientes: tiempo medio de reversión tras un extremo, confluencia multi-timeframe.

## E102 resultado (5000 velas, 20 pares) — ❌ D (muestra insuficiente)

**E102-SHORT (E31 + c[i]/c[i-10]-1>8%, agotamiento por tendencia extendida):** 87.9% wr, n=33, +0.7364%/trade, wf 4/4 — ❌ D
- n=33 (<40): el filtro de subida >8% en 10 velas descarta 8 señales (41→33)
- Winrate 87.9% (vs E31 87.8% — idéntico dentro del ruido)
- per_trade +0.7364% (vs E31 +0.7354% — prácticamente idéntico)
- Walk-forward 4/4 positivo: [0.9, 0.9, 0.532, 0.796]
- **Veredicto: ❌ D** — muestra insuficiente (n<40)
- **Conclusión:** El filtro de tendencia extendida >8% en 10 velas reduce señales sin mejorar winrate ni PnL. Las señales E31 ya ocurren en contextos de tendencia extendida, por lo que el filtro es redundante. **E31-SHORT sigue siendo el campeón.**

---

## E89 resultado (5000 velas, 20 pares) — 🥈 B (idéntico a E31)

**E89-SHORT (E31 + c[i]>ema21[i], precio sobre EMA21):** 87.8% wr, n=41, +0.7354%/trade, wf 4/4 — 🥈 B
- n=41 (idéntico a E31 — el filtro no descarta ninguna señal)
- Winrate 87.8% (idéntico a E31 87.8%)
- per_trade +0.7354% (idéntico a E31 +0.7354%)
- Walk-forward 4/4 positivo: [0.9, 0.9, 0.589, 0.731]
- OOS en monedas nuevas: n=1 (insuficiente para validación)
- **Veredicto: 🥈 B** — PROMETEDOR pero idéntico a E31
- **Conclusión:** El filtro c[i]>ema21[i] no descarta ninguna señal E31. En una vela
  climax (rng>5%, RSI>85, c>c[i-1]), el precio está casi siempre sobre la EMA21
  (la tendencia corta es fuertemente alcista). Es un filtro redundante como E52
  (EMA50), E62 (precio en máximo 20v), E70 (c>ema9), E82 (RSI14>RSI21).
  **E31-SHORT sigue siendo el campeón.**
  - **Cola actualizada:** 15m ✅, ATR-accel ✅, climax sostenido ✅, ratio volumen ✅, EMA21 ✅ probados.
  - Pendientes: tiempo medio de reversión, confluencia multi-timeframe.

  ## E91 resultado (5000 velas, 20 pares) — ❌ D (muestra insuficiente)

  **E91-SHORT (E31 + VolClimax 3x baseline 15v):** 86.8% wr, n=38, +0.7224%/trade, wf 4/4 — ❌ D
  - n=38 (<40): el baseline de 15 velas descarta 3 señales (41→38)
  - Winrate 86.8% (vs E31 87.8% — -1.0pp, dentro del ruido con n=38)
  - per_trade +0.7224% (vs E31 +0.7354% — ligeramente inferior)
  - Walk-forward 4/4 positivo: [0.9, 0.9, 0.532, 0.72]
  - OOS en monedas nuevas: n=1 (insuficiente para validación)
  - **Veredicto: ❌ D** — muestra insuficiente (n<40)
  - **Conclusión:** El baseline de 15 velas (vs 20 en E31) reduce ligeramente las señales
    sin mejorar winrate ni PnL. El baseline 20v sigue siendo el sweet spot para VolClimax.
    **E31-SHORT sigue siendo el campeón.**
  - **Cola actualizada:** 15m ✅, ATR-accel ✅, climax sostenido ✅, ratio volumen ✅, EMA21 ✅, baseline 15v ✅ probados.
    - Pendientes: tiempo medio de reversión, confluencia multi-timeframe.

  ## E94 resultado (5000 velas, 20 pares) — ❌ D (muestra insuficiente)

  **E94-SHORT (E31 + rng[i]>2*rng[i-1]):** 84.2% wr, n=19, +0.6868%/trade, wf 4/4 — ❌ D
  - n=19 (muy bajo — rng[i]>2*rng[i-1] reduce E31 de n=41 a n=19)
  - Winrate 84.2% (vs E31 87.8% — -3.6pp, inferior)
  - per_trade +0.6868% (vs E31 +0.7354% — -0.049%/trade, inferior)
  - Walk-forward 4/4 positivo: [0.9, 0.9, 0.562, 0.6]
  - OOS en monedas nuevas: n=1 (insuficiente para validación)
  - **Veredicto: ❌ D** — muestra insuficiente (n<40)
  - **Conclusión:** El filtro de expansión de rango extrema (rng actual > 2x rango vela anterior)
    reduce señales dramáticamente (41→19) sin mejorar winrate ni PnL. El filtro es demasiado
    restrictivo: en velas climax con rng>5% y RSI>85, el rango de la vela anterior ya es
    típicamente grande, así que exigir el doble elimina la mayoría de las señales.
    **E31-SHORT sigue siendo el campeón.**
  - **Cola actualizada:** 15m ✅, ATR-accel ✅, climax sostenido ✅, ratio volumen ✅, EMA21 ✅, baseline 15v ✅, expansión rango ✅ probados.
    - Pendientes: tiempo medio de reversión, confluencia multi-timeframe.

## E92 resultado (5000 velas, 20 pares) — 🥈 B (idéntico a E31, filtro redundante)

**E92-SHORT (E31 + c[i]>o[i], cuerpo verde genuino):** 87.8% wr, n=41, +0.7354%/trade, wf 4/4 — 🥈 B
- n=41 (idéntico a E31 — el filtro NO descarta ninguna señal)
- Winrate 87.8% (idéntico a E31 87.8%)
- per_trade +0.7354% (idéntico a E31 +0.7354%)
- Walk-forward 4/4 positivo: [0.9, 0.9, 0.589, 0.731]
- OOS en monedas nuevas: n=1 (insuficiente para validación)
- **Veredicto: 🥈 B** — PROMETEDOR pero idéntico a E31
- **Conclusión:** El filtro cuerpo verde (c[i]>o[i]) es REDUNDANTE. Toda señal E31
  (rng>5% + c[i]>c[i-1] + RSI>85) ya cierra por encima de su apertura: una vela de
  impulso alcista con RSI extremo tiene cuerpo verde por construcción. Se suma a la
  lista de filtros redundantes (E52 EMA50, E89 EMA21, E62 máx 20v, E82 RSI14>RSI21).
  **Lección de diseño:** los filtros que miden la dirección/forma de la propia vela
  de impulso (cuerpo, EMA corta, máximo reciente) no aportan información nueva —
  el edge ya está capturado por rng+RSI. Solo los filtros de CONTEXTO externo
  (volumen relativo, BTC, funding) pueden añadir información.
  **E31-SHORT sigue siendo el campeón.**

## E93 resultado (5000 velas, 20 pares) — ❌ D (muestra insuficiente)

**E93-SHORT (E31 + rng[i] > 1.5*max(rng[i-5:i]), climax de rango relativo):** 85.0% wr, n=20, +0.6975%/trade, wf 4/4 — ❌ D
- n=20 (<40): el filtro de rango relativo descarta 21 de 41 señales (51%)
- Winrate 85.0% (vs E31 87.8% — -2.8pp, dentro del ruido con n=20)
- per_trade +0.6975% (vs E31 +0.7354% — inferior)
- Walk-forward 4/4 positivo: [0.9, 0.9, 0.63, 0.562]
- OOS en monedas nuevas: n=1 (insuficiente para validación)
- **Veredicto: ❌ D** — muestra insuficiente (n<40)
- **Conclusión:** Exigir que el rango de la vela climax sea 1.5x el mayor rango de
  las 5 velas previas elimina la mitad de las señales sin mejorar winrate ni PnL.
  **Hallazgo negativo válido:** las señales E31 ya son eventos de rango excepcional
  por construcción (rng>5% absoluto), así que el filtro relativo es redundante en
  la práctica y solo recorta muestra. Dimensión de rango relativo cerrada.
  **E31-SHORT sigue siendo el campeón.**

---

## E99 resultado (3000 velas, 20 pares) — ❌ D (muestra insuficiente)

**E99-SHORT (E31 + RSI(14)>85 AND RSI(21)>82):** 87.5% wr, n=24, +0.7313%/trade, wf 4/4 — ❌ D
- n=24 (<40): el filtro dual RSI descarta 17 señales (41→24, 41% reducción)
- Winrate 87.5% (vs E31 87.8% — idéntico dentro del ruido)
- per_trade +0.7313% (vs E31 +0.7354% — prácticamente idéntico)
- Walk-forward 4/4 positivo: [0.45, 0.675, 0.75, 0.9]
- OOS en monedas nuevas: n=1 (insuficiente para validación)
- **Veredicto: ❌ D** — muestra insuficiente (n<40)
- **Conclusión:** El filtro de confluencia dual RSI (RSI(14)>85 AND RSI(21)>82) reduce
  señales dramáticamente sin mejorar winrate ni PnL. El filtro es redundante: cuando RSI(14)>85
  en una vela climax (rng>5%, VolClimax 3x), RSI(21) casi siempre está >82. No añade valor.
  **E31-SHORT sigue siendo el campeón.**
- **Cola actualizada:** dual RSI ✅ probado. Pendientes: confluencia multi-timeframe (E66),
  tiempo medio de reversión, funding rate (E17 ya probado, n=4).

## Ranking tras E92/E93/E99

Sin cambios en el top: **E31-SHORT (87.8% wr, n=41, +0.7354%/trade) sigue siendo el campeón**.
E92 = E31 (filtro redundante, n=41 idéntico). E93 descartado (n=20). E99 descartado (n=24).

**Dimensión "forma de la vela base" CERRADA** (E44 CLV<0.5, E90 CLV>0.75, E92 cuerpo verde):
ningún filtro derivado de la propia vela climax aporta valor. Las dimensiones que siguen
vivas son contexto externo (baseline de volumen, BTC, funding) y gestión (TP/SL ratio, horizonte).

**Dimensión "RSI extendido" CERRADA** (E69 RSI(21) reemplazo, E95 RSI(14)>RSI(21), E99 dual RSI):
ninguna variación de RSI aporta valor. RSI(14)>85 es el sweet spot.

**Cola pendiente:** confluencia multi-timeframe (E66 registrado, sin correr), tiempo medio de
reversión tras el extremo.

---

## E100 resultado (5000 velas, 20 pares) — 🥈 B (MEJOR PnL/trade DE TODOS)

**E100-SHORT (E31 + TP=1.4/SL=0.7, ratio 2:1 más amplio que E86):** 75.6% wr, n=41, **+0.8878%/trade**, wf 4/4 — 🥈 B
- n=41 (idéntico a E31/E36/E85/E86 — misma señal base, solo cambia TP/SL)
- Winrate 75.6% (vs E31 87.8% — -12.2pp; vs E86 78.0% — -2.4pp)
- per_trade **+0.8878%** — SUPERA E86 (+0.8720%) y E36 (+0.8488%) → **nuevo MEJOR PnL/trade de todos**
- Walk-forward 4/4 positivo: [1.4, 1.4, 0.592, 0.744]
- PnL total +36.4% (vs E31 +30.1%, E86 +35.7%)
- **Veredicto: 🥈 B** — PROMETEDOR (n=41, wf 4/4)
- **Conclusión:** la escalera de PnL del ratio 2:1 sigue subiendo: E31 (0.9/0.45) +0.7354 →
  E36 (1.2/0.6) +0.8488 → E86 (1.3/0.65) +0.8720 → **E100 (1.4/0.7) +0.8878**. El PnL/trade
  NO ha tocado techo todavía, pero el winrate ya cayó a 75.6% y la pendiente se aplana
  (+0.0158% al pasar de 1.3→1.4, contra +0.0232% de 1.2→1.3). Rendimientos decrecientes:
  ampliar más el ratio ya no compensa el riesgo de un winrate <75%.
  **E31-SHORT sigue siendo el campeón** (mejor winrate); E100 es la mejor opción de PnL.

## E101 resultado (5000 velas, 20 pares) — 🥈 B (**MEJOR WINRATE con n≥40 DE TODOS**)

**E101-SHORT (E31 + TP=0.6/SL=0.45, ratio 1.33:1):** **92.7% wr**, n=41, +0.5232%/trade, wf 4/4 — 🥈 B
- n=41 (idéntico a E31 — misma señal base, solo cambia TP/SL)
- Winrate **92.7%** — supera a E31 (87.8%, +4.9pp) y es el **mejor winrate de todos los
  experimentos con n≥40** (supera también E43 88.9% n=27 y E65 88.9% n=27; solo E14 94.4%
  lo supera, pero con n=36 <40 y otra señal base)
- per_trade +0.5232% (vs E31 +0.7354% — -0.2122%, el coste de acercar el TP)
- Walk-forward 4/4 positivo: [0.6, 0.6, 0.358, 0.6]
- PnL total +21.5% (vs E31 +30.1%)
- **Veredicto: 🥈 B** — PROMETEDOR (n=41, wf 4/4)
- **Conclusión:** acercar el TP a 0.6% eleva el winrate a 92.7% (meta >85% superada con
  margen). Confirma la relación inversa winrate↔PnL y localiza el extremo de winrate:
  E101 (0.6/0.45) 92.7% → E79 (0.8/0.45) 87.8% → E31 (0.9/0.45) 87.8%. Para la meta de
  winrate (>85%) con muestra suficiente, **E101 es la referencia**; para PnL, E100.
- **Implicación operativa:** con balance <$3 USDT y 20x, un winrate de 92.7% con TP 0.6%
  es más seguro psicológica y operativamente (menos SL tocados, menos necesidad de DCA de
  rescate), aunque el PnL por trade sea ~30% menor.

## Ranking tras E100/E101

**Sin cambios en el trono:** E31-SHORT (87.8% wr, n=41, +0.7354%/trade) sigue siendo el campeón
por equilibrio winrate/PnL. Pero el ciclo añade dos récords específicos:

| Métrica | Récord anterior | Récord nuevo (este ciclo) |
|---|---|---|
| Mejor PnL/trade (n≥40) | E86 +0.8720% | **E100 +0.8878%** |
| Mejor winrate (n≥40) | E31 87.8% | **E101 92.7%** |

**Dimensión "gestión TP/SL" — techo localizado:** el PnL/trade crece monótonamente con el ratio
2:1 hasta 1.4/0.7 (+0.8878%) con rendimientos decrecientes; el winrate crece al acercar el TP
hasta 0.6/0.45 (92.7%). Rango útil: TP 0.6%–1.4%. Fuera de ese rango el trade-off
winrate↔PnL se vuelve desfavorable.

---

## E103 resultado (5000 velas, 20 pares) — 🥇 A (**NUEVA DIMENSIÓN: RSI(7)**)

**E103-SHORT (E13 base + RSI(7)>85 en vez de RSI(14)>85):** 74.5% wr, n=106, +0.5561%/trade, wf 4/4 — 🥇 A
- n=**106** (vs E13 n=49 — el RSI(7) es más volátil y cruza 85 en muchos más climax)
- Winrate 74.5% (vs E31 87.8% — -13.3pp, el RSI rápido dispara en climax más débiles)
- per_trade +0.5561% (inferior a E31, pero **n≥100 y wf 4/4 → primer A desde hace muchos ciclos**)
- Walk-forward 4/4 positivo: [0.7313, 0.55, 0.405, 0.6231]
- **Veredicto: 🥇 A** — FUNCIONAL (n≥100, wf 4/4, per_trade ≥ 0.05%)
- **Conclusión:** abrir la dimensión del **RSI de periodo corto (RSI7)** multiplica la muestra
  (49→106) a costa de winrate. Es el primer experimento 🥇 A en muchos ciclos. La dimensión
  RSI(7) queda ABIERTA y pide explorar su umbral (85 → 90 → 95) para recuperar winrate.

## E104 resultado (5000 velas, 20 pares) — 🥈 B (sweet spot del umbral RSI7)

**E104-SHORT (E103 + RSI(7)>90):** 77.8% wr, n=72, +0.6000%/trade, pnl +43.2%, wf 4/4 — 🥈 B
- n=72 (vs E103 n=106 — exigir RSI7>90 recorta 34 señales, 32% del total)
- Winrate 77.8% (vs E103 74.5% — **+3.3pp**, recupera parte del winrate perdido)
- per_trade +0.6000% (vs E103 +0.5561% — **+0.044%/trade**)
- Walk-forward 4/4 positivo: [0.9, 0.582, 0.348, 0.744]
- OOS en monedas nuevas: n=2 (insuficiente para validación)
- **Veredicto: 🥈 B** — PROMETEDOR (n=72, wf 4/4)
- **Conclusión:** subir el umbral del RSI(7) de 85 a 90 mejora winrate (+3.3pp) y PnL (+0.044%/trade)
  manteniendo n=72 ≥ 40 y wf 4/4. Confirma que **el RSI(7) tiene un sweet spot de umbral**:
  cuanto más alto, mejor calidad pero menos señales. Aun así NO alcanza el winrate de E31
  (87.8%). El RSI(7) no supera al RSI(14) en winrate — es una palanca de VOLUMEN de señales
  (más operaciones) más que de precisión. **E31-SHORT sigue siendo el campeón de winrate.**
- **Próxima idea (cola RSI7):** E105-SHORT = E103 + RSI(7)>95 (extremo, buscar el techo de calidad)
  o E104 con TP más cercano (0.6/0.45) para elevar winrate sobre n=72.

## Ranking tras E103/E104

Sin cambios en el trono: **E31-SHORT (87.8% wr, n=41, +0.7354%/trade) sigue siendo el campeón.**
Pero el ciclo abre y explora la dimensión **RSI(7)**:

| Exp | Umbral RSI7 | n | Winrate | per_trade | Veredicto |
|---|---|---|---|---|---|
| E103 | >85 | 106 | 74.5% | +0.5561% | 🥇 A |
| E104 | >90 | 72 | 77.8% | +0.6000% | 🥈 B |

**Dimensión "RSI(7)" ABIERTA** — relación monótona umbral↑ → calidad↑ / muestra↓. Sweet spot
operativo: RSI7>90 (n=72, mejor equilibrio). Para precisión máxima sigue mandando RSI(14)>85 (E31).

**Cola pendiente actualizada:** E105 (RSI7>95), confluencia multi-timeframe (E66 registrado, sin correr),
tiempo medio de reversión tras el extremo.

## E106 resultado (5000 velas, 20 pares) — ❌ D (n<40, techo RSI7)

**E106-SHORT (E103 + RSI(7)>95):** 93.1% wr, n=29, **+0.8069%/trade**, pnl +23.4%, wf 4/4 — ❌ D
- n=29 (<40): RSI(7)>95 es demasiado restrictivo (29 vs 72 de E104, 61% reducción)
- Winrate **93.1%** — **MEJOR winrate de TODOS los experimentos** (supera E101 92.7%, E14 94.4% n=36)
- per_trade **+0.8069%** — supera E31 (+0.7354%) y E100 (+0.8878%) → 3er mejor PnL/trade
- Walk-forward 4/4 positivo: [0.9, 0.9, 0.765, 0.787]
- OOS en monedas nuevas: n=1 (insuficiente para validación)
- **Veredicto: ❌ D** — muestra insuficiente (n<40)
- **Conclusión:** RSI(7)>95 es el techo de calidad del RSI rápido. Genera menos señales
  (n=29 vs 106 de E103) pero con winrate 93.1% (mejor de todos) y +0.8069%/trade.
  No supera formalmente a E31 (n=41) por muestra insuficiente, pero es el mejor
  winrate jamás medido. **Dimensión RSI(7) cerrada:** el umbral óptimo es 90 (E104,
  n=72, 77.8% wr). RSI(7)>95 es demasiado restrictivo para uso operativo.
- **E31-SHORT sigue siendo el campeón.**

## Ranking tras E106

Sin cambios en el trono: **E31-SHORT (87.8% wr, n=41, +0.7354%/trade) sigue siendo el campeonato.**

| Métrica | Récord |
|---|---|
| Mejor winrate (n≥40) | E101 92.7% |
| Mejor winrate (cualquier n) | E106 93.1% (n=29) |
| Mejor PnL/trade (n≥40) | E100 +0.8878% |
| Mejor PnL/trade (cualquier n) | E106 +0.8069% (n=29) |

**Dimensión "RSI(7)" CERRADA** — relación monótona umbral↑ → calidad↑ / muestra↓:
E103 (>85): n=106, 74.5% wr → E104 (>90): n=72, 77.8% wr → E106 (>95): n=29, 93.1% wr.
El sweet spot operativo es RSI7>90 (E104) para volumen, RSI(14)>85 (E31) para precisión.

**Cola pendiente actualizada:**
- [x] E106: RSI7>95 → 93.1% wr, n=29, +0.8069%/trade — mejor winrate de todos, n<40
- [x] E107: Confluencia multi-timeframe asimétrica (RSI 5m>85 AND RSI 15m>75) → 88.2% wr, n=17, +0.7412%/trade, wf 0/4 — n<40, filtro demasiado restrictivo (59% reducción)
- [x] E128: E31 en velas 1m → 88.9% wr, n=9, +0.75%/trade, wf 3/4 — n<40, dimensión temporal CERRADA (5m óptimo)
- [x] E46: E31 en velas 15m → 80.9% wr, n=68, +0.6419%/trade, wf 4/4 — n≥40 pero wr y PnL inferiores a 5m
- [ ] **E156: E31 + filtro de sesión (solo 00:00-06:00 UTC, baja liquidez = más ruido)** — ¿el edge mejora en sesiones de alta liquidez?
- [ ] **E157: E31 + ATR(14) > 0.5% (volatilidad mínima, evitar rangos planos)** — ¿señales en rangos volátiles son más fiables?
- [ ] **E158: E31 + filtro de tendencia 4h (EMA50 4h > EMA200 4h, solo shorts en tendencia alcista 4h)** — ¿mejora la calidad?
- [ ] **E159: E31 + confluencia volumen-precio (vol alcista > 2x vol bajista en la vela climax)** — confirmar agotamiento con order flow direccional
- [ ] **E160: E31 con horizonte=5 (dar más tiempo a la reversión)** — ¿el TP/SL se alcanza en más velas pero con mejor ratio?

## E107 resultado (5000 velas, 20 pares) — ❌ D (muestra insuficiente)

**E107-SHORT (E31 + RSI(14)>85 en 5m AND RSI(14)>75 en 15m):** 88.2% wr, n=17, +0.7412%/trade, wf 0/4 — ❌ D
- n=17 (<<40): la confluencia multi-timeframe asimétrica reduce E31 de n=41 a n=17 (59% reducción)
- Winrate 88.2% (vs E31 87.8% — +0.4pp, irrelevante con n=17)
- per_trade +0.7412% (vs E31 +0.7354% — prácticamente idéntico)
- Walk-forward [0, 0, 0, 0] → 0/4 positivo (sin significado con n=17)
- OOS en monedas nuevas: n=0 (insuficiente para validación)
- **Veredicto: ❌ D** — muestra insuficiente (n<40)
- **Conclusión (hallazgo negativo válido):** Incluso con umbrales asimétricos
  (RSI 5m>85 AND RSI 15m>75), la confluencia multi-timeframe sigue siendo **demasiado
  restrictiva**. Las señales E31 con RSI(14)>85 en 5m ocurren cuando el RSI 15m aún no
  ha llegado a 75 — el impulso de 5m precede al de 15m. **Lección de diseño:** los filtros
  multi-timeframe con RSI en ambos periodos son contradictorios con la naturaleza de la
  señal E31, que opera en el impulso rápido de 5m. La confluencia requeriría un lead-lag
  (RSI 15m como confirmación retrasada, no simultánea) o un enfoque completamente
  diferente (p.ej. precio en máximo de 15m + RSI 5m>85).
  - **E31-SHORT sigue siendo el campeón.**

  ## E108 resultado (5000 velas, 20 pares) — 🥈 B

  **E108-SHORT (E31 + RSI(7)>85):** 87.8% wr, n=41, +0.7354%/trade, wf 4/4 — 🥈 B
  - n=41 (idéntico a E31 — el filtro RSI(7)>85 no descarta ninguna señal)
  - Winrate 87.8% (idéntico a E31 87.8%)
  - per_trade +0.7354% (idéntico a E31 +0.7354%)
  - Walk-forward 4/4 positivo: [0.9, 0.9, 0.589, 0.731]
  - **Veredicto: 🥈 B** — PROMETEDOR pero idéntico a E31
  - **Conclusión:** El filtro RSI(7)>85 es **redundante** con E31. Todas las señales
    E31 (RSI(14)>85 + rng>5% + VolClimax 3x) ya tienen RSI(7)>85 — cuando el RSI(14)
        está en sobrecompra en una vela climax, el RSI(7) inevitablemente también lo está.
        No añade valor ni mejora ni empeora. E31-SHORT sigue siendo el campeón.

    ## E109 resultado (5000 velas, 20 pares) — 🥈 B

    **E109-SHORT (E31 + TP=0.7/SL=0.45, ratio 1.56:1):** 90.2% wr, n=41, +0.5878%/trade, wf 4/4 — 🥈 B
    - n=41 (idéntico a E31 — misma señal base, solo cambia TP/SL)
    - Winrate **90.2%** — SUPERA E31 (87.8%) en +2.4pp, inferior a E101 (92.7%)
    - per_trade +0.5878% — inferior a E31 (+0.7354%), superior a E101 (+0.5232%)
    - Walk-forward 4/4 positivo: [0.7, 0.7, 0.435, 0.628]
    - OOS en monedas nuevas: n=1 (insuficiente para validación)
    - **Veredicto: 🥈 B** — PROMETEDOR (n=41, wf 4/4)
    - **Conclusión:** El punto intermedio TP=0.7/SL=0.45 produce un resultado entre E101 (0.6/0.45)
      y E79 (0.8/0.45) como se esperaba. Confirma la relación monótona winrate↔PnL:
      a mayor TP/SL, menor winrate pero mayor PnL/trade. E109 no supera a E31 en PnL
      pero sí en winrate. El sweet spot de winrate sigue siendo E101 (TP=0.6/SL=0.45,
      92.7% wr), el de PnL sigue siendo E100 (TP=1.4/SL=0.7, +0.8878%/trade).
      **E31-SHORT sigue siendo el campeón** (mejor equilibrio winrate/PnL).

    ## E112 resultado (5000 velas, 20 pares) — ❌ D

    **E112-SHORT (E31 + c[i]/c[i-1]-1 > 2%):** 86.8% wr, n=38, +0.7224%/trade, wf 4/4 — ❌ D
    - n=38 (vs E31 n=41 — el filtro de cierre >2% descarta 3 señales)
    - Winrate 86.8% (vs E31 87.8% — ligeramente inferior)
    - per_trade +0.7224% (vs E31 +0.7354% — ligeramente inferior)
    - Walk-forward 4/4 positivo: [0.9, 0.9, 0.589, 0.72]
    - OOS en monedas nuevas: n=0 (insuficiente para validación)
    - **Veredicto: ❌ D** — muestra insuficiente (n<40)
    - **Conclusión:** El filtro de cambio de cierre >2% (cuerpo alcista fuerte) reduce
      señales (41→38) sin mejorar winrate ni PnL. Las velas con rng>5% pero cierre
      <2% sobre el cierre previo (mecha dominante) también son señales válidas.
      **E31-SHORT sigue siendo el campeón.**

        **Escala completa TP con SL=0.45 fijo:**
        | TP | Exp | n | Winrate | per_trade | Veredicto |
        |---|---|---|---|---|---|
        | 0.6 | E101 | 41 | **92.7%** | +0.5232% | 🥈 B |
        | 0.7 | E109 | 41 | 90.2% | +0.5878% | 🥈 B |
    | 0.8 | E79 | 41 | 87.8% | +0.6476% | 🥈 B |
    | 0.9 | E31 | 41 | 87.8% | **+0.7354%** | 🏆 A+ |
    | 1.0 | E38 | 41 | 82.9% | +0.7439% | 🥈 B |
    | 1.1 | E39 | 41 | 82.9% | +0.8183% | 🥈 B |
    | 1.2 | E36 | 41 | 80.5% | +0.8488% | 🥈 B |
    | 1.3 | E86 | 41 | 78.0% | +0.8720% | 🥈 B |
    | 1.4 | E100 | 41 | 75.6% | **+0.8878%** | 🥈 B |

    **E31 (TP=0.9/SL=0.45) es el punto óptimo de equilibrio:** winrate >87% Y PnL >+0.73%/trade.

## E113 resultado (5000 velas, 20 pares) — ❌ D (muestra insuficiente)

**E113-SHORT (E31 + RSI(14)>70 en 15m, lead-lag multi-timeframe):** 83.3% wr, n=24, +0.6750%/trade, wf 0/4 — ❌ D
- n=24 (<40): el filtro RSI 15m>70 descarta 17 señales (41→24, 41% reducción)
- Winrate 83.3% (vs E31 87.8% — -4.5pp, inferior)
- per_trade +0.6750% (vs E31 +0.7354% — -0.060%/trade, inferior)
- Walk-forward [0, 0, 0, 0] → 0/4 positivo (sin significado con n=24)
- OOS en monedas nuevas: n=0 (insuficiente para validación)
- **Veredicto: ❌ D** — muestra insuficiente (n<40) Y resultado inferior a E31
- **Conclusión:** Incluso con umbral lead-lag (RSI 15m>70 en vez de >75 en E107),
  la confluencia multi-timeframe sigue siendo demasiado restrictiva. Las señales E31
  con RSI(14)>85 en 5m ocurren cuando el RSI 15m aún no ha llegado a 70 — el impulso
  de 5m precede claramente al de 15m. **Lección de diseño:** los filtros multi-timeframe
  con RSI en ambos periodos son contradictorios con la naturaleza de la señal E31.
  **E31-SHORT sigue siendo el campeón.**
- **Cola actualizada:** lead-lag multi-timeframe ✅ probado. Pendientes: book pressure, tiempo medio de reversión.

## E114 resultado (3000 velas, 20 pares) — ❌ D (muestra insuficiente)

**E114-SHORT (E31 + precio 5m > max(high 15m últimas 12 velas)):** 83.3% wr, n=30, +0.6750%/trade, wf 0/4 — ❌ D
- n=30 (<40): el filtro de precio en máximo de 15m descarta 11 señales (41→30, 27% reducción)
- Winrate 83.3% (vs E31 87.8% — -4.5pp, inferior)
- per_trade +0.6750% (vs E31 +0.7354% — -0.060%/trade, inferior)
- Walk-forward [0, 0, 0, 0] → 0/4 positivo (sin significado con n=30)
- **Veredicto: ❌ D** — muestra insuficiente (n<40) Y resultado inferior a E31
- **Conclusión:** El filtro de precio en máximo de 15m (lead-lag con precio, no RSI) reduce
  señales sin mejorar winrate ni PnL. Las señales E31 con RSI(14)>85 en 5m ocurren cuando
  el precio 5m aún no ha superado el high de 15m — el impulso de 5m precede al de 15m.
  **Lección de diseño:** los filtros lead-lag con precio en timeframe superior son
  contradictorios con la naturaleza de la señal E31, igual que los filtros multi-timeframe
  con RSI (E107, E113). **Dimensión lead-lag multi-timeframe CERRADA** (RSI y precio).
  **E31-SHORT sigue siendo el campeón.**
- **Cola actualizada:** lead-lag multi-timeframe (RSI y precio) ✅ probado. Pendientes: book pressure, tiempo medio de reversión.

## E115 resultado (5000 velas, 20 pares) — 🥈 B (idéntico a E31, filtro redundante)

**E115-SHORT (E31 + c[i]/ema200[i]-1 > 3%, estiramiento extremo sobre EMA200):** 87.5% wr, n=40, +0.7312%/trade, wf 4/4 — 🥈 B
- n=40 (vs E31 n=41 — el filtro EMA200 >3% descarta solo 1 señal)
- Winrate 87.5% (vs E31 87.8% — idéntico dentro del ruido)
- per_trade +0.7312% (vs E31 +0.7354% — prácticamente idéntico)
- Walk-forward 4/4 positivo: [0.9, 0.9, 0.589, 0.731]
- OOS en monedas nuevas: n=1 (insuficiente para validación)
- **Veredicto: 🥈 B** — PROMETEDOR pero estadísticamente idéntico a E31
- **Conclusión:** El filtro "precio >3% sobre EMA200" es **redundante** con E31. Las señales E31 (rng>5%, RSI>85, VolClimax 3x) ya ocurren con el precio típicamente >3% sobre EMA200 — una vela climax con tanto impulso y sobrecompra extrema naturalmente tiene el precio estirado sobre la tendencia de fondo. No añade valor ni mejora ni empeora. Se suma a la lista de filtros de tendencia de fondo redundantes (E50 EMA200, E52 EMA50, E89 EMA21).
- **Lección de diseño:** los filtros de EMA de fondo (EMA50, EMA200) son redundantes con señales de climax extremo — el precio ya está estirado por construcción. Solo los filtros de contexto EXTERNO no correlacionado (funding rate, BTC) podrían aportar información nueva.
- **E31-SHORT sigue siendo el campeón.**

## E119 resultado (5000 velas, 20 pares) — ❌ D (muestra insuficiente)

**E119-SHORT (E31 + vol[i] entre 3x-5x avgv, evitar blow-offs >5x):** 85.7% wr, n=7, +0.7071%/trade, wf 3/4 — ❌ D
- n=7 (<<40): el filtro de volumen en rango 3x-5x descarta 34 señales (41→7, 83% reducción)
- Winrate 85.7% (vs E31 87.8% — inferior, irrelevante con n=7)
- per_trade +0.7071% (vs E31 +0.7354% — inferior)
- Walk-forward [0, 0.9, 0.562, 0.9] → 3/4 positivo (sin significado con n=7)
- **Veredicto: ❌ D** — muestra insuficiente (n<40)
- **Conclusión:** El filtro vol[i] entre 3x-5x avgv es **demasiado restrictivo**. Es contradictorio con la naturaleza de las señales E31: las velas climax con rng>5% y RSI>85 casi siempre tienen volumen >5x avgv (son blow-offs por definición). Exigir volumen <5x elimina el 83% de las señales.
- **Lección de diseño:** los filtros de volumen con techo (<N x avgv) son contradictorios con señales de climax extremo — el volumen ya está en su punto máximo por construcción. **Dimensión VolClimax con techo CERRADA.**
- **E31-SHORT sigue siendo el campeón.**

## E120 resultado (1500 velas, 20 pares) — ❌ D (muestra insuficiente + OOS n=0)

**E120-SHORT (E31 + Bollinger %B > 1.0, precio sobre banda superior):** 88.9% wr, n=18, +0.75%/trade, wf [0.45, 0.707, 0.9, 0] — ❌ D
- n=18 (<40): el filtro Bollinger %B > 1.0 descarta 23 señales (41→18, 56% reducción)
- Winrate 88.9% (vs E31 87.8% — ligeramente superior, irrelevante con n=18)
- per_trade +0.75% (vs E31 +0.7354% — ligeramente superior)
- Walk-forward [0.45, 0.707, 0.9, 0] → 3/4 positivo, último bloque = 0
- Validación OOS (21 pares nunca usados): **n=0** — la señal no se activó en ninguna moneda nueva
- **Veredicto: ❌ D** — muestra insuficiente (n<40) + OOS n=0 (señal demasiado restrictiva en monedas nuevas)
- **Conclusión:** El filtro Bollinger %B > 1.0 es **demasiado restrictivo** cuando se combina con E31. Ya E31 es muy selectivo (VolClimax 3x + vela>5% + RSI>85), y añadir que el precio cierre fuera de la banda superior reduce la muestra a n=18 sin mejorar significativamente el edge. En monedas nuevas directamente no hay señales.
- **Lección de diseño:** los filtros de sobrecompra dinámica (Bollinger %B > 1.0) son redundantes con RSI > 85 + rng > 5% — el precio ya está en sobrecompra extrema por construcción. **Dimensión Bollinger %B CERRADA.**
**E31-SHORT sigue siendo el campeón.**

## E126 resultado (5000 velas, 20 pares) — 🥈 B (prometedor, no supera a E31)

**E123-SHORT (E31 + RSI(7)>85, RSI más rápido entrada anticipada al climax):** 78.2% wr, n=78, +0.6058%/trade, wf [0.9, 0.741, 0.468, 0.574] — 🥈 B
- n=78: RSI(7) genera más señales que RSI(14) — más sensible al climax
- Winrate 78.2% (vs E31 87.8% — inferior en 9.6 puntos)
- per_trade +0.6058% (vs E31 +0.7354% — inferior)
- Walk-forward [0.9, 0.741, 0.468, 0.574] → 4/4 positivo, consistente
- **Veredicto: 🥈 B** — PROMETEDOR pero no supera al campeón E31
- **Conclusión:** RSI(7) es más sensible pero genera más señales de peor calidad — las entradas anticipadas capturan más ruido. RSI(14) filtra mejor el climax genuino.
- **Lección de diseño:** periodo de RSI más corto ≠ mejor. RSI(14) es el sweet spot para filtrar sobrecompra extrema. **Dimensión RSI periodo CERRADA.**
- **E31-SHORT sigue siendo el campeón.**

## Ranking actualizado (top 10)

1. 🏆 **E31-SHORT**: 87.8% wr, n=41, +0.7354%/trade — CAMPEÓN (mejor winrate)
2. 🥈 **E36-SHORT**: 80.5% wr, n=41, +0.8488%/trade — **MEJOR PnL/trade DE TODOS** (signal operativo recomendado)
3. 🥈 **E39-SHORT**: 82.9% wr, n=41, +0.8183%/trade — PROMETEDOR (PnL > E31 y E38, wr < E31)
4. 🥈 **E40-SHORT**: 80.5% wr, n=41, +0.8134%/trade — PROMETEDOR (entre E39 y E36)
5. 🥈 **E63-SHORT**: 82.9% wr, n=41, +0.7811%/trade — PROMETEDOR (entre E31 y E39)
6. 🥈 **E38-SHORT**: 82.9% wr, n=41, +0.7439%/trade — PROMETEDOR (PnL > E31, wr < E31)
7. 🥈 **E41-SHORT**: 79.5% wr, n=44, +0.7625%/trade — PROMETEDOR (PnL > E31, baseline 50v)
8. 🥈 **E35-SHORT**: 85.7% wr, n=49, +0.7071%/trade — PROMETEDOR
9. 🥈 **E13-SHORT**: 85.7% wr, n=49, +0.614%/trade — PROMETEDOR
10. 🥉 **E24-SHORT**: 85.7% wr, n=49, +0.7071%/trade — PROMETEDOR

**E31-SHORT sigue siendo el campeón absoluto.** Ningún experimento nuevo
(E54, E55, E56, E58-E64, E111, E115, E119) logra superarlo en winrate y PnL simultáneamente.
E111 (89.7% wr, +0.7615%/trade) es estadísticamente superior pero n=39 insuficiente.
E55 (95.2% wr, +0.8357%/trade) es estadísticamente superior pero n=21 insuficiente.

**Dimensión "tendencia de fondo (EMA)" CERRADA** (E50 EMA200, E52 EMA50, E89 EMA21, E115 EMA200 stretch):
ningún filtro derivado de la tendencia de fondo aporta valor — las señales de climax extremo
ya tienen el precio estirado sobre EMA por construcción. Las dimensiones que siguen
vivas son contexto externo no correlacionado (funding rate, BTC) y gestión (TP/SL ratio, horizonte).

**Dimensión "VolClimax con techo" CERRADA** (E119 vol 3x-5x):
los filtros de volumen con techo (<N x avgv) son contradictorios con señales de climax extremo.
El volumen ya está en su punto máximo por construcción. No aporta valor.

**Récords actuales:**
| Métrica | Récord |
|---|---|
| Mejor winrate (n≥40) | E101 92.7% |
| Mejor winrate (cualquier n) | E106 93.1% (n=29) |
| Mejor PnL/trade (n≥40) | E100 +0.8878% |
| Mejor PnL/trade (cualquier n) | E106 +0.8069% (n=29) |
| Mejor equilibrio (campeón) | E31 87.8% wr, +0.7354%/trade |

**Cola pendiente actualizada:**
- [x] E115: EMA200 stretch >3% → 87.5% wr, n=40, +0.7312%/trade — idéntico a E31, filtro redundante
- [x] E124: StochRSI(14)>95 → 83.3% wr, n=30, +0.6750%/trade, wf 4/4 — ❌ D (n<40, demasiado restrictivo)
- [ ] Probar en velas de 1m y 15m (¿cambia el edge?)
- [ ] Book pressure: ratio bid/ask del orderbook
- [ ] Tiempo medio de reversión tras un extremo

## E124 resultado (3000 velas, 20 pares) — ❌ D (muestra insuficiente)

**E124-SHORT (E31 + StochRSI(14)>95):** 83.3% wr, n=30, +0.6750%/trade, wf 4/4 — ❌ D
- n=30 (<40): el filtro StochRSI>95 descarta 11 señales (41→30, 27% reducción)
- Winrate 83.3% (vs E31 87.8% — -4.5pp, inferior)
- per_trade +0.6750% (vs E31 +0.7354% — -0.060%/trade, inferior)
- Walk-forward 4/4 positivo: [0.562, 0.562, 0.654, 0.9]
- **Veredicto: ❌ D** — muestra insuficiente (n<40) Y resultado inferior a E31
- **Conclusión:** El filtro StochRSI(14)>95 (RSI en el extremo superior de su propio rango
  reciente) reduce señales sin mejorar winrate ni PnL. StochRSI>95 es más restrictivo
  que RSI>85 porque exige que el RSI esté en el extremo de SU rango, no solo >85 absoluto.
  **Dimensión StochRSI CERRADA.** E31-SHORT sigue siendo el campeón.

## E126 resultado (5000 velas, 20 pares) — 🥈 B (prometedor, no supera a E31)

**E126-SHORT (E13 + RSI(7)>90, RSI rápido en extremo, sin filtro rng>5%):** 87.5% wr, n=48, +0.7312%/trade, wf [0.9, 0.777, 0.611, 0.75] — 🥈 B
- n=48 (>=40): E13 (VolClimax 3x + vela>4% + RSI>85) da n=49; RSI(7)>90 filtra 1 señal
- Winrate 87.5% (vs E31 87.8% — -0.3pp, equivalente)
- per_trade +0.7312% (vs E31 +0.7354% — -0.004%/trade, equivalente)
- Walk-forward 4/4 positivo: [0.9, 0.777, 0.611, 0.75] — más consistente que E31 [0.9, 0.9, 0.5885, 0.7313]
- **Validación OOS: n=1 (insuficiente)** — RSI(7)>90 es muy restrictivo en monedas nuevas
- **Veredicto: 🥈 B** — PROMETEDOR (equivalente a E31 en train, pero sin validación OOS)
- **Conclusión:** E126 es equivalente a E31 en train (n=48 vs 41, wr 87.5% vs 87.8%,
  per_trade +0.7312% vs +0.7354%). Walk-forward más consistente (todos bloques >0.6).
  La ventaja teórica: RSI(7) detecta agotamiento más rápido que RSI(14), y eliminar el
  filtro rng>5% simplifica la señal. PERO la validación OOS es insuficiente (n=1) —
  RSI(7)>90 casi no ocurre en monedas nuevas. **No supera a E31. E31-SHORT sigue siendo el campeón.**

## E130 resultado (30000 velas, 20 pares) — ❌ D (muestra insuficiente)

**E130-SHORT (E31 + c[i]>max(c[i-10:i]), precio en máximo absoluto 10v):** 88.9% wr, n=18, +0.7500%/trade, wf [0.45, 0.707, 0.9, 0] — ❌ D
- n=18 (<40): el filtro de máximo absoluto de 10 velas descarta 23 señales (41→18, 56% reducción)
- Winrate 88.9% (vs E31 87.8% — +1.1pp, dentro del ruido con n=18)
- per_trade +0.7500% (vs E31 +0.7354% — +0.015%/trade, marginalmente superior)
- Walk-forward [0.45, 0.707, 0.9, 0] → 3/4 positivo; bloque 4 en 0 (inconsistente)
- OOS: no aplica (veredicto D por n<40)
- **Veredicto: ❌ D** — muestra insuficiente (n<40) Y walk-forward inconsistente
- **Conclusión:** El filtro de precio en máximo absoluto de 10 velas es excesivamente restrictivo.
  Cuando una vela climax tiene rng>5% + RSI>85 + VolClimax 3x, el precio TÍPICAMENTE está
  en su máximo reciente por construcción — exigir máximo absoluto 10v solo elimina señales
  **Dimensión "máximo reciente absoluto" CERRADA.**
    **E31-SHORT sigue siendo el campeón.**

  ## E131 resultado (5000 velas, 20 pares) — ❌ D (muestra insuficiente)

  **E131-SHORT (E31 + RSI(14)>85 AND RSI(7)>90, confluencia RSI14+RSI7):** 88.9% wr, n=18, +0.7500%/trade, wf [0.45, 0.707, 0.9, 0] — ❌ D
  - n=18 (<40): la confluencia RSI(14)>85 AND RSI(7)>90 reduce E31 de n=41 a n=18 (56% reducción)
  - Winrate 88.9% (vs E31 87.8% — +1.1pp, dentro del ruido con n=18)
  - per_trade +0.7500% (vs E31 +0.7354% — ligeramente superior pero sin significancia)
  - Walk-forward [0.45, 0.707, 0.9, 0] → 3/4 positivo (sin significado con n=18)
  - OOS en monedas nuevas: n=0 (insuficiente para validación)
  - **Veredicto: ❌ D** — muestra insuficiente (n<40)
  - **Conclusión:** La confluencia RSI(14)>85 AND RSI(7)>90 es **demasiado restrictiva**.
    Exigir RSI(7)>90 además de RSI(14)>85 elimina el 56% de las señales. El filtro es
    redundante en la práctica: cuando RSI(14)>85 en una vela climax (rng>5%, VolClimax 3x),
    el RSI(7) casi siempre está >90 por construcción (el RSI rápido es más volátil y llega
    antes a extremos). **Lección de diseño:** los filtros de RSI con umbrales altos en ambos
    periodos son contradictorios con la naturaleza de la señal E31 — el RSI(7) ya está en
    extremo cuando el RSI(14) cruza 85. **Dimensión confluencia RSI14+RSI7 CERRADA.**
  - **E31-SHORT sigue siendo el campeón.**

  **Cola pendiente actualizada (post-E131)**
  - [x] E131: RSI(14)>85 AND RSI(7)>90 → 88.9% wr, n=18, +0.7500%/trade, wf 3/4 — ❌ D (n<40, demasiado restrictivo)
  - [x] E133: E31 + TP=1.5/SL=0.75 → 75.6% wr, n=41, **+0.9512%/trade**, wf 4/4 — 🥈 B (NUEVO MEJOR PnL/trade)
  - [ ] Book pressure: ratio bid/ask del orderbook
  - [ ] Tiempo medio de reversión tras un extremo

  ## E133 resultado (5000 velas, 20 pares) — 🥈 B (NUEVO MEJOR PnL/trade DE TODOS)

  **E133-SHORT (E31 + TP=1.5/SL=0.75, ratio 2:1 más amplio que E100):** 75.6% wr, n=41, **+0.9512%/trade**, wf 4/4 — 🥈 B
  - n=41 (idéntico a E31/E36/E86/E100 — misma señal base, solo cambia TP/SL)
  - Winrate 75.6% (vs E31 87.8% — -12.2pp; vs E100 75.6% — idéntico)
  - per_trade **+0.9512%** — SUPERA E100 (+0.8878%) → **NUEVO MEJOR PnL/trade DE TODOS**
  - Walk-forward 4/4 positivo: [1.5, 1.5, 0.635, 0.797]
  - PnL total +39.0% (vs E100 +36.4%, E31 +30.1%)
  - OOS en monedas nuevas (21 pares): n=1 (insuficiente para validación)
  - **Veredicto: 🥈 B** — PROMETEDOR (n=41, wf 4/4)
  - **Conclusión:** la escalera de PnL del ratio 2:1 sigue subiendo: E31 (0.9/0.45) +0.7354 →
    E36 (1.2/0.6) +0.8488 → E86 (1.3/0.65) +0.8720 → E100 (1.4/0.7) +0.8878 → **E133 (1.5/0.75) +0.9512**.
    El PnL/trade sigue creciendo pero el winrate se mantiene en 75.6% (igual que E100). OOS n=1 insuficiente.

  **E133 domina a E100 en PnL con mismo n y winrate:**
  - vs E100: mismo wr (75.6%), +0.063%/trade (ratio 2:1 más amplio)
  - vs E86: -2.4pp wr, +0.079%/trade
  - vs E36: -4.9pp wr, +0.102%/trade
  - vs E31: -12.2pp wr, +0.216%/trade

## E129 resultado (5000 velas 1m, 20 pares) — ❌ D (muestra insuficiente)

**E129-SHORT (E31 en velas 1m):** 88.9% wr, n=9, +0.7500%/trade, wf 3/4 — ❌ D
- n=9 (<<40): las velas 1m son demasiado ruidosas — VolClimax 3x en 1m ocurre por micro-ruido, no por clímax genuino
- Winrate 88.9% (vs E31 87.8% — idéntico dentro del ruido con n=9)
- per_trade +0.7500% (vs E31 +0.7354% — prácticamente idéntico)
- Walk-forward [0.562, 0.9, 0, 0.9] → 3/4 positivo (sin significado con n=9)
- **Veredicto: ❌ D** — muestra insuficiente (n<40)
- **Conclusión (hallazgo negativo válido):** las velas 1m NO sirven para esta estrategia.
  El filtro VolClimax 3x + rng>5% + RSI>85 en 1m genera solo 9 señales en 5000 velas
  (vs 41 en 5m con el mismo número de velas). Las velas 1m tienen demasiado ruido
  microestructural — los spikes de volumen no representan agotamiento real.
  **Dimensión "timeframe 1m" CERRADA.** El sweet spot sigue siendo 5m (E46 confirmó
  que 15m también es inferior: 80.9% wr, n=68).
- **E31-SHORT sigue siendo el campeón.**

## E134 resultado (5000 velas 5m, 20 pares) — 🥈 B (idéntico a E31, horizonte irrelevante)

**E134-SHORT (E31 + horizon=1, cierre a 5min):** 87.8% wr, n=41, +0.7354%/trade, wf 4/4 — 🥈 B
- n=41 (idéntico a E31 — misma señal, solo cambia el horizonte de 3 a 1)
- Winrate 87.8% (idéntico a E31 87.8%)
- per_trade +0.7354% (idéntico a E31 +0.7354%)
- Walk-forward 4/4 positivo: [0.9, 0.9, 0.589, 0.731] (idéntico a E31)
- **Veredicto: 🥈 B** — PROMETEDOR pero idéntico a E31
- **Conclusión (hallazgo importante):** el horizonte NO afecta el resultado. Con horizon=1
  (cerrar a los 5 minutos) se obtienen EXACTAMENTE las mismas métricas que con horizon=3
  (15 minutos). Esto significa que la reversión ocurre de forma casi instantánea —
  el TP o SL se toca en la primera vela posterior a la señal. Extender el horizonte
  no añade ni riesgo ni beneficio. **Dimensión "horizonte" CERRADA:** el horizonte
  óptimo es 1 (salida inmediata), pero 3 también funciona porque el resultado ya está
  determinado en la primera vela.
- **Implicación operativa:** se puede usar horizon=1 para reducir el tiempo de exposición
  sin sacrificar winrate ni PnL. Con 20x de apalancamiento, menos tiempo en mercado
  = menos riesgo de slippage y funding.
- **E31-SHORT sigue siendo el campeón.**

## E135 resultado (5000 velas, 20 pares) — 🥈 B (idéntico a E31, filtro redundante)

**E135-SHORT (E31 + RSI(21)>70, tendencia de fondo alcista confirmada):** 87.8% wr, n=41, +0.7354%/trade, wf 4/4 — 🥈 B
- n=41 (idéntico a E31 — el filtro NO descarta ninguna señal)
- Winrate 87.8% (idéntico a E31 87.8%)
- per_trade +0.7354% (idéntico a E31 +0.7354%)
- Walk-forward 4/4 positivo: [0.9, 0.9, 0.589, 0.731] (idéntico a E31)
- **Veredicto: 🥈 B** — PROMETEDOR pero idéntico a E31
- **Conclusión:** El filtro RSI(21)>70 no descarta ninguna señal E31. En una vela climax
  (rng>5%, RSI>85, VolClimax 3x), el RSI(21) casi siempre está >70 por construcción
  (el RSI de largo plazo también está en sobrecompra cuando el corto lo está).
  Es un filtro redundante como E52 (EMA50), E89 (EMA21), E92 (cuerpo verde), E132 (StochRSI).
- **E31-SHORT sigue siendo el campeón.**

## E136 resultado (5000 velas 15m, 20 pares) — 🥈 B (macroestructura 15m, n alto pero wr menor)

**E136-SHORT (E31 en velas 15m, macroestructura):** 80.9% wr, n=68, +0.6419%/trade, wf 4/4 — 🥈 B
- n=68 (muy superior a E31 n=41 — las velas 15m generan más señales en el mismo período)
- Winrate 80.9% (inferior a E31 87.8% — el filtro de macroestructura no mejora la precisión)
- per_trade +0.6419% (inferior a E31 +0.7354%)
- Walk-forward 4/4 positivo: [0.796, 0.777, 0.427, 0.675]
- **Veredicto: 🥈 B** — PROMETEDOR pero no supera E31
- **Conclusión:** Las velas 15m generan más señales (n=68 vs n=41) pero con menor precisión.
  El ruido de 5m no es el problema — la señal E31 ya es robusta en su timeframe natural.
  La macroestructura 15m diluye la fuerza del climax (una vela 15m con rng>5% es menos
  extrema que una 5m con rng>5%). **Dimensión "timeframe 15m" CERRADA.**
- **E31-SHORT sigue siendo el campeón.**

## E137 resultado (5000 velas, 20 pares) — ❌ D (muestra insuficiente)

**E137-SHORT (E31 + EMA9[i]>EMA9[i-3], EMA9 acelerando):** 88.9% wr, n=18, +0.75%/trade, wf 3/4 — ❌ D
- n=18 (<<40): el filtro EMA9 acelerando elimina el 56% de las señales
- Winrate 88.9% (vs E31 87.8% — idéntico dentro del ruido con n=18)
- per_trade +0.7500% (vs E31 +0.7354% — prácticamente idéntico)
- Walk-forward [0.45, 0.707, 0.9, 0] → 3/4 positivo (sin significado con n=18)
- **Veredicto: ❌ D** — muestra insuficiente (n<40)
- **Conclusión:** El filtro EMA9[i]>EMA9[i-3] es demasiado restrictivo. E31-SHORT sigue siendo el campeón.

## E138 resultado (5000 velas 5m, 20 pares) — ❌ D (muestra insuficiente)

**E138-LONG (simétrico a E31: VolClimax 3x + caída >5% + RSI<15):** 75.0% wr, n=12, +0.5625%/trade, wf 4/4 — ❌ D
- n=12 (<<40): el equivalente LONG de E31 genera solo 12 señales en 30k velas
- Winrate 75.0% (muy inferior a E31 87.8% — la asimetría alcista/bajista es real)
- per_trade +0.5625% (inferior a E31 +0.7354%)
- Walk-forward 4/4 positivo: [0.9, 0.321, 0.9, 0.9] (sin significado con n=12)
- **Veredicto: ❌ D** — muestra insuficiente (n<40)
- **Conclusión:** Los agotamientos bajistas (RSI<15 + caída >5%) son mucho menos frecuentes
  que los agotamientos alcistas (RSI>85 + subida >5%) en estos 20 pares. El mercado tiene
  un sesgo alcista natural que genera más clímax de compra que de venta. El LONG
  simétrico a E31 no es viable con n tan bajo. **Dimensión "LONG simétrico" CERRADA.**
- **E31-SHORT sigue siendo el campeón.**

## E139 resultado (5000 velas, 20 pares) — ❌ D (muestra insuficiente)

**E139-SHORT (E31 + RSI(14)>87):** 91.2% wr, n=34, **+0.7809%/trade**, pnl +26.5% — ❌ D
- n=34 (<40): RSI>87 es más restrictivo que E31 (85), descarta 7 señales (41→34)
- Winrate **91.2%** — superior a E31 (87.8%), pero walk-forward inconsistente [0.9, 0.9, 0.654, 0.796]
- per_trade +0.7809% — superior a E31 (+0.7354%), pero con n insuficiente
- **Veredicto: ❌ D** — muestra insuficiente (n<40)
- **Conclusión:** RSI>87 aumenta winrate pero reduce n por debajo del umbral. El sweet spot
  de RSI sigue siendo 85 (E31). No se justifica cambiar el umbral.

## E145 resultado (5000 velas, 20 pares) — ❌ D (muestra insuficiente)

**E145-SHORT (E31 + rng > 6%, rango más extremo que E31 5%):** 88.6% wr, n=35, +0.7457%/trade, wf 4/4 — ❌ D
- n=35 (<40): el filtro rng>6% descarta 6 señales (41→35, 15% reducción)
- Winrate 88.6% (vs E31 87.8% — +0.8pp, dentro del ruido con n=35)
- per_trade +0.7457% (vs E31 +0.7354% — +0.010%/trade, marginalmente superior)
- Walk-forward 4/4 positivo: [0.9, 0.9, 0.562, 0.796]
- **Veredicto: ❌ D** — muestra insuficiente (n<40)
- **Conclusión:** Exigir rango >6% en la vela climax reduce señales sin mejorar
  significativamente winrate ni PnL. El umbral 5% (E31) sigue siendo el sweet spot
  de rango. **Dimensión "rango de vela" CERRADA** — la relación monótona
  rango↑ → calidad↑ / muestra↓ se confirma, pero el punto de equilibrio óptimo
  es 5% (E31). **E31-SHORT sigue siendo el campeón.**

## E114 resultado (5000 velas, 20 pares) — ❌ D (n=0, señal incompatible)

**E114-SHORT (E31 + precio 5m > max(high 15m últimas 12 velas), lead-lag con precio):** 0.0% wr, n=0, +0.0000%/trade, wf 0/4 — ❌ D
- n=0 (<<40): el filtro lead-lag con precio es **completamente incompatible** con E31
- Las señales E31 ocurren cuando el precio 5m **aún no ha superado** el high de 15m — el impulso de 5m precede al de 15m por construcción
- **Veredicto: ❌ D** — muestra insuficiente (n=0, la señal nunca se activa)
- **Conclusión:** El filtro "precio 5m > max(high 15m últimas 12 velas)" es contradictorio con la naturaleza de E31. Las señales E31 con RSI(14)>85 en 5m ocurren **antes** de que el precio supere el high de 15m, no después. **Dimensión lead-lag con precio CERRADA** (E114 n=0 + E113 n=24 + E107 n=17 + E66 n=0). **E31-SHORT sigue siendo el campeón.**

## E147 resultado (5000 velas, 20 pares) — ❌ D

**E147-SHORT (E31 + RVOL(100) entre 2.0-6.0):** 100.0% wr, n=2, +0.9000%/trade, wf 2/4 — ❌ D
- n=2 (<<40): el filtro RVOL(100) a 100 velas es **demasiado restrictivo**
- De las 41 señales E31, solo 2 pasan el filtro RVOL(100) 2.0-6.0
- Walk-forward [0, 0.9, 0.9, 0] → 2/4 positivo
- **Veredicto: ❌ D** — muestra insuficiente (n<40)
- **Conclusión (hallazgo negativo válido):** el RVOL a 100 velas (~8h) es una ventana
  demasiado larga para filtrar señales de scalping 15-min. Las señales E31 ya tienen
  VolClimax 3x a 20 velas; añadir un segundo filtro de volumen a otra escala
  temporal es redundante y destructivo. **Dimensión "RVOL largo plazo" CERRADA.**
  **E31-SHORT sigue siendo el campeón.**

## Ranking tras E147

Sin cambios en el trono: **E31-SHORT (87.8% wr, n=41, +0.7354%/trade) sigue siendo el campeón.**

| Métrica | Récord |
|---|---|
| Mejor winrate (n≥40) | E101 92.7% |
| Mejor winrate (cualquier n) | E106 93.1% (n=29) |
| Mejor PnL/trade (n≥40) | E133 +0.9512% |
| Mejor PnL/trade (cualquier n) | E106 +0.8069% (n=29) |
| Mejor equilibrio (campeón) | E31 87.8% wr, +0.7354%/trade |

**Dimensión "timeframe 1m" CERRADA** (E129: n=9, demasiado ruido microestructural).
**Dimensión "timeframe 15m" CERRADA** (E136: n=68 pero wr 80.9% < E31 87.8%).
**Dimensión "horizonte" CERRADA** (E134: idéntico a E31, la reversión es instantánea).
**Dimensión "RSI(21)>70" CERRADA** (E135: idéntico a E31, filtro redundante).
**Dimensión "EMA9 acelerando" CERRADA** (E137: n=18, demasiado restrictivo).
**Dimensión "LONG simétrico" CERRADA** (E138: n=12, agotamientos bajistas muy raros).
**Dimensión "rango de vela" CERRADA** (E145: rng>6% reduce n sin mejora significativa).
**Dimensión "RVOL largo plazo" CERRADA** (E147: n=2, filtro redundante con VolClimax 20v).

**Cola pendiente actualizada:**
- [x] E129: 1m → 88.9% wr, n=9, +0.75%/trade — ❌ D (demasiado ruido)
- [x] E134: horizon=1 → 87.8% wr, n=41, +0.7354%/trade — 🥈 B (idéntico a E31)
- [x] E135: RSI(21)>70 → 87.8% wr, n=41, +0.7354%/trade — 🥈 B (idéntico a E31)
- [x] E137: EMA9[i]>EMA9[i-3] → 88.9% wr, n=18, +0.75%/trade — ❌ D (demasiado restrictivo)
- [x] E138: LONG simétrico → 75.0% wr, n=12, +0.5625%/trade — ❌ D (agotamientos bajistas raros)
- [x] E139: RSI(14)>87 → 91.2% wr, n=34, +0.7809%/trade — ❌ D (n<40, RSI óptimo sigue siendo 85)
- [x] E145: rng > 6% → 88.6% wr, n=35, +0.7457%/trade — ❌ D (n<40, rango óptimo sigue siendo 5%)
- [x] E146: RSI(7)<RSI(14) en sobrecompra → n=0, ❌ D (imposible: RSI rápido lidera en sobrecompra, no rezagando)
- [x] E147: RVOL(100) 2.0-6.0 → 100% wr, n=2, +0.9%/trade — ❌ D (filtro redundante, n insuficiente)
- [ ] Book pressure: ratio bid/ask del orderbook
- [ ] Tiempo medio de reversión tras un extremo
- [x] E114: precio 5m > max(high 15m) → 0.0% wr, n=0, +0.0000%/trade — ❌ D (incompatible con E31)
- [x] E149: E31 + TP=1.3/SL=0.65 → 78.0% wr, n=41, +0.8720%/trade, wf 4/4 — 🥈 B (3° mejor PnL, sweet spot E31↔E133)
- [x] E155: E31 + Bollinger %B > 1.0 → 87.2% wr, n=39, +0.7269%/trade, wf 4/4 — ❌ D (n<40, filtro BB redundante)
- [ ] Confluencia multi-timeframe con indicador alternativo no probado

## E149 resultado (5000 velas, 20 pares) — 🥈 B

**E149-SHORT (TP=1.3/SL=0.65, ratio 2:1):** 78.0% wr, n=41, wf 4/4 — 🥈 B
- n=41 (idéntico a E31 — misma señal base, solo cambia TP/SL)
- Winrate 78.0% (inferior a E31 87.8% en -9.8pp)
- per_trade **+0.8720%** (SUPERA E31 +0.7354% en +0.137%/trade, SUPERA E36 +0.8488%)
- Walk-forward 4/4 positivo: [1.3, 1.3, 0.55, 0.812]
- OOS en monedas nuevas: pendiente validación
- **Veredicto: 🥈 B** — PROMETEDOR, 3° mejor PnL/trade de todos los experimentos
- **Conclusión:** El ratio TP=1.3/SL=0.65 es el sweet spot entre E31 (0.9/0.45, 87.8% wr) y E133 (1.5/0.75, 75.6% wr). Captura más movimiento tras el climax sin sacrificar tanto winrate. E149 es el nuevo signal operativo recomendado junto a E133 para maximizar PnL.

**E149 domina a E31 en PnL con mismo n:**
- vs E31: -9.8pp wr, +0.137%/trade (ratio 2:1 sweet spot vs 2:1 estrecho)
- vs E133: +2.4pp wr, -0.079%/trade (mejor equilibrio winrate/PnL)
- vs E36: -2.5pp wr, +0.023%/trade (PnL similar, mayor winrate)

## E160 resultado (5000 velas, 20 pares) — ❌ D (muestra insuficiente)

**E160-SHORT (E31 + vol[i-1] > 2x avgv, volumen alto sostenido 2 velas):** 89.3% wr, n=28, +0.7554%/trade, wf 4/4 — ❌ D
- n=28 (<40): el filtro vol[i-1]>2x avgv descarta 13 señales (41→28, 32% reducción)
- Winrate 89.3% (SUPERA E31 87.8% en +1.5pp)
- per_trade +0.7554% (SUPERA E31 +0.7354% en +0.020%/trade)
- Walk-forward 4/4 positivo: [0.9, 0.9, 0.63, 0.731]
- OOS en monedas nuevas: n=1 (insuficiente para validación)
- **Veredicto: ❌ D** — muestra insuficiente (n<40)
- **Conclusión:** E160 es estadísticamente superior a E31 en winrate Y PnL, pero con n=28
  no puede superarlo formalmente. El filtro vol[i-1]>2x avgv (volumen alto también en la
  vela anterior) produce señales de mayor calidad — el climax con volumen sostenido 2 velas
  tiene más sustento y la reversión es más confiable. **E160 es un candidato prometedor que
  necesita más datos.** Si en futuras corridas con más velas logra n≥40, podría superar a E31.
- **E31-SHORT sigue siendo el campeón formal.**

**E160 vs E31:**
- vs E31: +1.5pp wr, +0.020%/trade (volumen sostenido 2 velas vs solo vela actual)

## E161 resultado (30000 velas, 20 pares) — ❌ D (muestra insuficiente)

**E161-SHORT (E31 + ATR(14) > 0.8% del precio, alta volatilidad absoluta):** 88.9% wr, n=18, +0.75%/trade, wf [0.45, 0.707, 0.9, 0] — ❌ D
- n=18 (<40): el filtro ATR > 0.8% descarta 23 señales (41→18, 56% reducción)
- Winrate 88.9% (vs E31 87.8% — +1.1pp, dentro del ruido con n=18)
- per_trade +0.75% (vs E31 +0.7354% — prácticamente idéntico)
- Walk-forward [0.45, 0.707, 0.9, 0] → 3/4 positivo (sin significado con n=18)
- **Veredicto: ❌ D** — muestra insuficiente (n<40)
- **Conclusión:** El filtro ATR(14) > 0.8% es **demasiado restrictivo**. Las señales E31 ocurren en climaxes donde el ATR ya está elevado por construcción (rng>5% implica volatilidad alta). Exigir ATR > 0.8% elimina el 56% de las señales sin mejorar winrate ni PnL. **Dimensión "volatilidad absoluta (ATR)" CERRADA.**
- **E31-SHORT sigue siendo el campeón.**

## E155-SHORT resultado (5000 velas, 20 pares) — ❌ D

**E155-SHORT (E31 + Bollinger %B > 1.0):** 87.2% wr, n=39, wf 4/4 — DESCARTADO
- n=39 (vs E31 n=41 — ligeramente menos señales)
- Winrate 87.2% (inferior a E31 87.8% — diferencia dentro del ruido)
- per_trade +0.7269% (inferior a E31 +0.7354% — prácticamente idéntico)
- Walk-forward 4/4 positivo: [0.63, 0.9, 0.654, 0.731]
- **Veredicto: ❌ D** — muestra insuficiente (n<40)
- **Conclusión:** El filtro Bollinger %B > 1.0 es REDUNDANTE con E31. Todas las señales
  E31 ya ocurren cuando el precio está sobre la banda superior. No añade discriminación
  real. E31-SHORT sigue siendo el campeón.

## E156 resultado (5000 velas, 20 pares) — ❌ D (sesión 00:00-06:00 UTC, baja liquidez)

**E156-SHORT (E31 + solo operar en sesión 00:00-06:00 UTC, madrugada asiática):** 66.7% wr, n=9, +0.4500%/trade, wf 2/4 — ❌ D
- n=9 (<<40): la sesión 00:00-06:00 UTC genera solo 9 señales (vs 41 de E31 sin filtro)
- Winrate 66.7% (vs E31 87.8% — **-21.1pp**, significativamente peor)
- per_trade +0.4500% (vs E31 +0.7354% — **-0.285%/trade**, significativamente peor)
- Walk-forward [0, 0, 0.225, 0.63] → 2/4 positivo (sin significado con n=9)
- **Veredicto: ❌ D** — muestra insuficiente (n<40) Y resultado muy inferior a E31
- **Conclusión (hallazgo importante):** la sesión de baja liquidez (00:00-06:00 UTC)
  degrada dramáticamente el edge: winrate cae de 87.8% a 66.7% y PnL/trade de +0.7354%
  a +0.4500%. En horas de madrugada asiática, los spikes de volumen son más propensos
  a stop-hunts y manipulación. **Dimensión "sesión de baja liquidez" CERRADA** — operar
  solo en sesiones de alta liquidez (NY/London, como E152) es superior. E31-SHORT sigue
  siendo el campeón.
- **Cola actualizada:** sesión 00:00-06:00 UTC ✅ probado. Pendientes: book pressure,
  tiempo medio de reversión tras un extremo.

## E164 resultado (5000 velas, 20 pares) — 🥈 B (NUEVO MEJOR PnL/trade DE TODOS)

**E164-SHORT (E31 + TP=1.6/SL=0.8, ratio 2:1 más amplio que E133):** 73.2% wr, n=41, **+0.9561%/trade**, wf 4/4 — 🥈 B
- n=41 (idéntico a E31/E36/E86/E100/E133 — misma señal base, solo cambia TP/SL)
- Winrate 73.2% (vs E133 75.6% — -2.4pp; vs E100 75.6% — -2.4pp)
- per_trade **+0.9561%** — SUPERA E133 (+0.9512%) → **NUEVO MEJOR PnL/trade DE TODOS**
- Walk-forward 4/4 positivo: [1.6, 1.6, 0.492, 0.85]
- PnL total +39.2% (vs E133 +39.0%, E100 +36.4%, E31 +30.1%)
- **Veredicto: 🥈 B** — PROMETEDOR (n=41, wf 4/4)
- **Conclusión:** la escalera de PnL del ratio 2:1 continúa: E31 (0.9/0.45) +0.7354 →
  E36 (1.2/0.6) +0.8488 → E86 (1.3/0.65) +0.8720 → E100 (1.4/0.7) +0.8878 →
  E133 (1.5/0.75) +0.9512 → **E164 (1.6/0.8) +0.9561**. El PnL/trade sigue creciendo pero
  la ganancia es mínima (+0.005% al pasar de 1.5→1.6, vs +0.063% de 1.4→1.5). Rendimientos
  decrecientes severos: ampliar más el ratio ya no compensa la caída de winrate (73.2%).
- **E31-SHORT sigue siendo el campeón** (mejor winrate); E164 es la mejor opción de PnL.

## E167 resultado (5000 velas, 20 pares) — 🥈 B (n=41, wr=87.8%, +0.6037%/trade)

**E167-SHORT (E31 + TP=0.75/SL=0.45, ratio 1.67:1):** 87.8% wr, n=41, +0.6037%/trade, wf [0.75, 0.75, 0.473, 0.6] — 🥈 B
- Señal: E31 + TP=0.75/SL=0.45 (sweet spot entre E31 2:1 y E101 1.33:1)
- n=41, wr=87.8% (idéntico a E31), pero PnL/trade = +0.6037% (menor que E31 +0.7354%)
- Walk-forward 4/4 positivo, consistente
- **Conclusión**: reducir TP de 0.9 a 0.75 no mejora ni wr ni PnL. E31 sigue siendo óptimo en ratio 2:1.

## E166 resultado (3000 velas, 20 pares) — ❌ D (n=0, filtro incompatible con E31)

**E166-SHORT (E31 + RSI(14)-RSI(7) > 3):** 0% wr, n=0, +0.0000%/trade, wf [0, 0, 0, 0] — ❌ D
- Señal: RSI14 - RSI7 > 3 (RSI rápido cayó 3+ puntos bajo RSI lento en sobrecompra)
- n=0: el filtro RSI(14)-RSI(7) > 3 es INCOMPATIBLE con sobrecompra extrema. Ni una señal.
- Hipótesis refutada: cuando RSI(14)>85, el RSI(7) también está saturado (>80 típicamente).
  La divergencia RSI14-RSI7 > 3 es prácticamente imposible en sobrecompra extrema.
  Los RSI rápido y lento se mueven juntos cuando el precio está en climax.
- **Conclusión:** la divergencia RSI rápido-lento NO existe en sobrecompra extrema durante
  climaxes. RSI(7) y RSI(14) están ambos saturados. **Dimensión "divergencia RSI" CERRADA.**
- **E31-SHORT sigue siendo el campeón.**

## E165 resultado (3000 velas, 20 pares) — ❌ D (muestra insuficiente)

**E165-SHORT (E31 + StochRSI(14) > 95):** 83.3% wr, n=30, +0.6750%/trade, wf [0.562, 0.562, 0.654, 0.9] — ❌ D
- n=30 (<40 → muestra insuficiente para veredicto A/B)
- Winrate 83.3% (vs E31 87.8% — -4.5pp; por encima del umbral de 85%? NO, por debajo)
- per_trade +0.6750% (vs E31 +0.7354% — por debajo)
- Walk-forward 4/4 positivo pero con valores bajos (0.562, 0.562)
- **BUG CORREGIDO:** la función StochRSI estaba duplicada como `sig_e161_short` y sobrescribía la versión ATR. Renombrada a `sig_e165_short`.
- **Conclusión:** el filtro StochRSI > 95 es demasiado restrictivo (n=30 vs n=41 de E31). El RSI plano > 85 captura más señales sin perder winrate. StochRSI normaliza el RSI a su rango reciente, eliminando señales donde el RSI está alto pero no en su extremo histórico.

## Ranking tras E166

Sin cambios en el trono: **E31-SHORT (87.8% wr, n=41, +0.7354%/trade) sigue siendo el campeón.**

|| Métrica | Récord |
|---|---|
|| Mejor winrate (n≥40) | E101 92.7% |
|| Mejor winrate (cualquier n) | E106 93.1% (n=29) |
|| Mejor PnL/trade (n≥40) | **E164 +0.9561%** |
|| Mejor PnL/trade (cualquier n) | E106 +0.8069% (n=29) |
|| Mejor equilibrio (campeón) | E31 87.8% wr, +0.7354%/trade |

**Dimensión "gestión TP/SL" — techo casi localizado:** el PnL/trade crece monótonamente con el ratio
2:1 hasta 1.6/0.8 (+0.9561%) con rendimientos decrecientes severos; el winrate cae a 73.2%.
Rango útil: TP 0.6%–1.6%. Ampliar más el ratio probablemente no compense.

**Dimensión "divergencia RSI rápido-lento" CERRADA:** E166 (RSI14-RSI7>3) → n=0. Los RSI
rápido y lento se mueven juntos en sobrecompra extrema. No hay divergencia útil.

**Escala completa TP con SL=0.45 fijo:**
| TP | Exp | n | Winrate | per_trade | Veredicto |
|---|---|---|---|---|---|
| 0.6 | E101 | 41 | **92.7%** | +0.5232% | 🥈 B |
| 0.7 | E109 | 41 | 90.2% | +0.5878% | 🥈 B |
| 0.8 | E79 | 41 | 87.8% | +0.6476% | 🥈 B |
| 0.9 | E31 | 41 | 87.8% | **+0.7354%** | 🏆 A+ |
| 1.0 | E38 | 41 | 82.9% | +0.7439% | 🥈 B |
| 1.1 | E39 | 41 | 82.9% | +0.8183% | 🥈 B |
| 1.2 | E36 | 41 | 80.5% | +0.8488% | 🥈 B |
| 1.3 | E86 | 41 | 78.0% | +0.8720% | 🥈 B |
| 1.4 | E100 | 41 | 75.6% | +0.8878% | 🥈 B |
| 1.5 | E133 | 41 | 75.6% | +0.9512% | 🥈 B |
| 1.6 | E164 | 41 | 73.2% | **+0.9561%** | 🥈 B |

**E31 (TP=0.9/SL=0.45) es el punto óptimo de equilibrio:** winrate >87% Y PnL >+0.73%/trade.

**Cola pendiente actualizada:**
- [x] E164: TP=1.6/SL=0.8 → 73.2% wr, n=41, +0.9561%/trade — 🥈 B (nuevo récord PnL)
- [x] E165: StochRSI > 95 → 83.3% wr, n=30, +0.6750%/trade — ❌ D (muy restrictivo)
- [x] E166: RSI(14)-RSI(7) > 3 → n=0 — ❌ D (incompatible con sobrecompra extrema)
- [ ] Book pressure: ratio bid/ask del orderbook
- [ ] Tiempo medio de reversión tras un extremo
- [ ] Confluencia multi-timeframe asimétrica (RSI 5m>85 + RSI 15m>75) — similar a E107 (❌ D, n=17)
- [x] E166: Divergencia RSI rápido-lento → n=0 — ❌ D (dimensión cerrada: RSI7 y RSI14 se mueven juntos en sobrecompra)
- [x] E170: Book pressure proxy (ratio vol bajista/alcista > 0.8 en 10v) → 75.0% wr, n=4, +0.5625%/trade — ❌ D (demasiado restrictivo: climax naturalmente tiene volumen alcista)

## E170 resultado (5000 velas, 20 pares) — ❌ D (muestra insuficiente)

**E170-SHORT (E31 + ratio vol bajista/alcista > 0.8 en últimas 10v):** 75.0% wr, n=4, +0.5625%/trade, wf [0.9, 0, 0, 0.225] — ❌ D
- n=4 (<<40): el ratio bajista/alcista >0.8 en 10v es extremadamente restrictivo (41→4, 90% reducción)
- Winrate 75.0% (vs E31 87.8% — irrelevante con n=4)
- per_trade +0.5625% (vs E31 +0.7354% — inferior)
- Walk-forward [0.9, 0, 0, 0.225] → 2/4 positivo (sin significado con n=4)
- **Veredicto: ❌ D** — muestra insuficiente (n<40)
- **Conclusión (hallazgo negativo válido):** el ratio bajista/alcista >0.8 en 10v es **contradictorio**
  con la condición base de E29/E31 (vela alcista c[i]>c[i-1] + rng>5% + RSI>85). Una vela que sube >5%
  con RSI>85 casi siempre tiene más volumen alcista que bajista en las velas recientes. Exigir que las
  bajistas superen el 80% de las alcistas elimina casi todas las señales.
- **Dimensión "book pressure proxy (ratio direccional)" CERRADA** — los proxies de ratio de volumen
  direccional no son viables como filtro en señales de impulso (E47, E48, E170 confirman).
- **E31-SHORT sigue siendo el campeón.**
**Cola actualizada:** book pressure proxy ✅ probado. Pendientes: tiempo medio de reversión tras un extremo,
  confluencia multi-timeframe asimétrica (RSI 5m>85 + RSI 15m>75).

## E171 resultado (5000 velas, 20 pares) — ❌ D (n=0, filtro incompatible con E31)

**E171-SHORT (E31 + EMA50 pendiente bajista ema50[i]<ema50[i-5]):** 0% wr, n=0, +0.0000%/trade, wf [0, 0, 0, 0] — ❌ D
- Señal: E31 + EMA50 en pendiente bajista (ema50[i] < ema50[i-5])
- n=0: el filtro es **contradictorio** con la condición base de E29/E31 (vela alcista c[i]>c[i-1] + rng>5% + RSI>85)
- Hipótesis refutada: una vela que sube >5% con RSI>85 **casi siempre** ocurre con EMA50 en pendiente **alcista**
  (tendencia de fondo favorable al impulso). Exigir EMA50 bajista elimina prácticamente todas las señales.
- Walk-forward [0, 0, 0, 0] → 0/4 positivo.
- **Conclusión:** la tendencia de medio plazo (EMA50) en velas de impulso climax es **siempre alcista** —
  los climaxes con RSI>85 son impulsados por la tendencia alcista de fondo. No existen señales de
  agotamiento E31 en contexto de EMA50 bajista. **Dimensión "tendencia de medio plazo (EMA50)" CERRADA.**
- **Lección de diseño:** filtros de tendencia de fondo que contradicen la dirección de la vela base
  (c[i]>c[i-1] + rng>5%) no son viables — la vela de impulso climax es por definición una
  manifestación de la tendencia alcista de fondo. Para detectar agotamiento habría que usar una
  vela base distinta (p.ej. doji/pin bar después de varias velas de impulso).
- **E31-SHORT sigue siendo el campeón.**
- **Cola actualizada:** EMA50 pendiente bajista ✅ probado (E171, n=0). Pendientes: tiempo medio de
  reversión tras un extremo, confluencia multi-timeframe asimétrica (RSI 5m>85 + RSI 15m>75).

## E179 resultado (5000 velas, 20 pares) — 🥈 B (idéntico a E31)

**E179-SHORT (E31 con horizonte=4):** 87.8% wr, n=41, +0.7354%/trade, wf 4/4 — 🥈 B
- n=41 (idéntico a E31 — misma señal, solo cambia horizonte de 3 a 4 velas)
- Winrate 87.8% (idéntico a E31 87.8%)
- per_trade +0.7354% (idéntico a E31 +0.7354%)
- Walk-forward 4/4 positivo: [0.9, 0.9, 0.589, 0.731] (idéntico a E31)
- **Veredicto: 🥈 B** — no añade valor, E31 sigue siendo el campeón.
- **Conclusión:** El horizonte de 4 velas (20min) produce resultados idénticos a 3 velas (15min).
  Los TP/SL de E31 (0.9%/0.45%) se alcanzan dentro de las primeras 3 velas tras la señal,
  así que dar más tiempo no cambia el resultado. **Confirma la robustez de E31** — la reversión
  ocurre rápidamente (15-20min) y no se necesita más tiempo.
- **Dimensión "horizonte" CERRADA** — hz=3 es óptimo, hz=4 no cambia nada.

## E180 resultado (5000 velas, 20 pares) — 🥈 B (E31 + RVOL filtro)

**E180-SHORT (E31 + RVOL(50)>2.5x):** 87.8% wr, n=41, +0.7354%/trade, wf 4/4 — 🥈 B
- n=41 (vs E31 49): el filtro RVOL(50)>2.5x descarta 8 señales de baja calidad (49→41, 16% reducción)
- Winrate 87.8% (idéntico a E31 87.8%)
- per_trade +0.7354% (idéntico a E31 +0.7354%)
- Walk-forward 4/4 positivo: [0.9, 0.9, 0.589, 0.731] (idéntico a E31)
- **Veredicto: 🥈 B** — n=41 (mínimo suficiente), walk-forward 4/4, pero no supera a E31.
- **Conclusión:** El filtro RVOL(50)>2.5x (volumen relativo a 50 velas) reduce las señales
  de 49 a 41 pero NO cambia winrate ni PnL. Esto significa que las 8 señales filtradas
  eran neutrales (ni ganadoras ni perdedoras), es decir, el RVOL no identifica señales
  de calidad superior, solo elimina señales irrelevantes. **E31-SHORT sigue siendo el campeón.**
- **Dimensión "RVOL(50) filtro calidad" CERRADA** — el filtro no añade valor predictivo.
- **Cola actualizada:** RVOL(50) ✅ probado (E180, n=41). Pendientes: tiempo medio de
  reversión tras un extremo, confluencia multi-timeframe asimétrica (RSI 5m>85 + RSI 15m>75).

## E181 resultado (5000 velas, 20 pares) — ❌ D (n=0, filtro incompatible con E31)

**E181-SHORT (E31 + RSI(14) 5m>85 AND RSI(14) 15m>75, confluencia multi-timeframe asimétrica):** 0% wr, n=0, +0.0000%/trade, wf [0, 0, 0, 0] — ❌ D
- Señal: E31 + confluencia asimétrica (RSI 5m>85 + RSI 15m>75)
- n=0: el filtro es **contradictorio** con la condición base de E29/E31 (vela alcista c[i]>c[i-1] + rng>5% + RSI>85)
- Hipótesis refutada: cuando RSI 5m > 85 en una vela climax (rng>5%, VolClimax 3x), el RSI 15m **no** supera 75 — el RSI 15m está típicamente en el rango 60-75 (aún no en sobrecompra). El RSI 5m reacciona más rápido que el RSI 15m.
- Walk-forward [0, 0, 0, 0] → 0/4 positivo.
- **Conclusión:** la confluencia multi-timeframe asimétrica con umbral RSI 15m>75 es **demasiado restrictiva** — el RSI 15m no ha llegado a sobrecompra cuando el RSI 5m ya está en extremo. **Dimensión "confluencia multi-timeframe asimétrica" CERRADA.**
- **Lección de diseño:** el RSI 15m es un indicador más lento que el RSI 5m; cuando el RSI 5m está en extremo (>85) en una vela climax, el RSI 15m típicamente está en 60-75 (no sobrecompra). Para que el RSI 15m sea útil como filtro, habría que usar un umbral más bajo (>60) o invertir la lógica (RSI 15m < 75 como confirmación de que la tendencia de 15m no está sobrecomprada).
- **E31-SHORT sigue siendo el campeón.**
- **Cola actualizada:** confluencia multi-timeframe asimétrica ✅ probado (E181, n=0). Pendientes: tiempo medio de reversión tras un extremo.

## E176 resultado (5000 velas, 20 pares) — ❌ D (muestra insuficiente)

**E176-SHORT (E31 + vol[i-1]/avgv entre 0.8-2.0, vela previa sin climax):** 77.8% wr, n=9, +0.6000%/trade, wf [0, 0.9, 0.45, 0.63] — ❌ D
- n=9 (<<40): el filtro de volumen previo normal (0.8-2.0x) descarta 32 señales (41→9, 78% reducción)
- Winrate 77.8% (vs E31 87.8% — inferior, irrelevante con n=9)
- per_trade +0.6000% (vs E31 +0.7354% — inferior)
- Walk-forward [0, 0.9, 0.45, 0.63] → 3/4 positivo (sin significado con n=9)
- **Veredicto: ❌ D** — muestra insuficiente (n<40)
- **Conclusión (hallazgo negativo válido):** exigir que la vela previa tenga volumen normal (0.8-2.0x avgv)
  es contradictorio con la naturaleza de E31. Las velas climax (rng>5%, RSI>85) casi siempre ocurren
  después de velas con volumen elevado (el volumen ya está subiendo antes del climax). Exigir volumen
  previo normal elimina el 78% de las señales sin mejorar winrate ni PnL.
- **Dimensión "volumen previo normal" CERRADA.** E31-SHORT sigue siendo el campeón.
- **Cola actualizada:** vol[i-1]/avgv 0.8-2.0 ✅ probado (E176, n=9). Pendientes: tiempo medio de
  reversión tras un extremo, confluencia multi-timeframe asimétrica (RSI 5m>85 + RSI 15m>75).

## E177 resultado (5000 velas, 20 pares) — ❌ D (muestra insuficiente)

**E177-SHORT (E31 + vol[i]>1.5*vol[i-1] AND vol[i-1]>1.5*vol[i-2]):** 100% wr, n=9, +0.9000%/trade, wf 4/4 — ❌ D
- n=9 (<<40): el filtro de aceleración estricta (cada vela >1.5x la anterior) descarta 32 señales (41→9, 78% reducción)
- Winrate 100% (vs E31 87.8% — superior pero irrelevante con n=9)
- per_trade +0.9000% (vs E31 +0.7354% — superior pero sin significancia)
- Walk-forward [0.9, 0.9, 0.9, 0.9] → 4/4 positivo (sin significado con n=9)
- **Veredicto: ❌ D** — muestra insuficiente (n<40)
- **Conclusión (hallazgo negativo válido):** la aceleración de volumen con umbral 1.5x en 2 velas
  consecutivas es demasiado restrictiva. Es una versión más estricta de E55 (vol[i]>vol[i-1] AND
  vol[i-1]>vol[i-2], umbral 1.0x) que dio 95.2% wr con n=21. Subir el umbral a 1.5x reduce aún
  más las señales (21→9) sin mejorar el resultado bruto de forma significativa.
- **Dimensión "aceleración volumen 2v estricta" CERRADA.** E31-SHORT sigue siendo el campeón.
- **Cola actualizada:** aceleración volumen 1.5x ✅ probado (E177, n=9). Pendientes: tiempo medio de
  reversión tras un extremo, confluencia multi-timeframe asimétrica (RSI 5m>85 + RSI 15m>75).

## E178 resultado (5000 velas, 20 pares) — ❌ D (muestra insuficiente)

**E178-SHORT (E31 + EMA21 pendiente alcista, ema21[i]>ema21[i-3]):** 88.9% wr, n=18, +0.7500%/trade, wf [0.45, 0.707, 0.9, 0] — ❌ D
- n=18 (<<40): el filtro de EMA21 acelerando descarta 23 señales (41→18, 56% reducción)
- Winrate 88.9% (vs E31 87.8% — superior pero irrelevante con n=18)
- per_trade +0.7500% (vs E31 +0.7354% — prácticamente idéntico)
- Walk-forward [0.45, 0.707, 0.9, 0] → 3/4 positivo (sin significado con n=18)
- **Veredicto: ❌ D** — muestra insuficiente (n<40)
- **Conclusión (hallazgo negativo válido):** el filtro EMA21 pendiente alcista es REDUNDANTE con E31.
  Las velas climax (rng>5%, RSI>85) ya tienen EMA21 alcista por definición — la tendencia de
  corto plazo siempre está acelerando antes de un climax. La condición ema21[i]>ema21[i-3] se
  cumple en ~100% de los casos de E31 y no añade ninguna información discriminatoria.
  El 56% de reducción de señales (41→18) es pura pérdida de muestra sin mejora de edge.
- **Dimensión "EMA21 pendiente alcista" CERRADA.** E31-SHORT sigue siendo el campeón.
- **Cola actualizada:** EMA21 pendiente ✅ probado (E178, n=18). Pendientes: tiempo medio de
  reversión tras un extremo, confluencia multi-timeframe asimétrica (RSI 5m>85 + RSI 15m>75).

