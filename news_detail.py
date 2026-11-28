#!/usr/bin/env python
"""Dump the RAW news detail for BTC: per-headline sentiment, recency weight,
interaction weight, and the weighted totals. Answers 'is the NEUTRAL label real,
or is one side carrying more weight than the headline shows?'"""
import sys, os
sys.path.insert(0, r"C:\Users\jhonv\AppData\Local\hermes\skills\trading-reactivation-protocol\scripts")
import lc_sentiment as lc

tok = lc.get_token()
for label in ("BTC", "USDT"):
    n = lc.read_news(label, tok)
    if not n:
        print(f"\n{label}: SIN NOTICIAS")
        continue
    print(f"\n{'='*78}")
    print(f"{label}  (fuente={n['source']}, n={n['n']})")
    print(f"  promedio PONDERADO por antiguedad = {n['avg_weighted']}")
    print(f"  promedio PLANO                     = {n['avg_plain']}")
    print(f"  conteo: {n['bull']} alc / {n['neu']} neu / {n['bear']} baj")
    print(f"  umbral NEUTRAL: 2.75 .. 3.25")
    print(f"{'='*78}")
    print(f"{'age_h':>6} {'sent':>5} {'weight':>7} {'interact':>10} {'contrib':>8}  titulo")
    tot_w = sum(r['w'] for r in n['rows'])
    for r in n['rows']:
        contrib = r['sent'] * r['w'] / tot_w
        print(f"{r['age_h']:>6.1f} {r['sent']:>5.2f} {r['w']:>7.3f} "
              f"{r.get('interactions',0):>10} {contrib:>+8.3f}  {r['title'][:62]}")
    # weighted sum of signed contributions -> where does the mass sit?
    net = sum((r['sent'] - 3.0) * r['w'] for r in n['rows'])
    print(f"\n  masa neta (sent-3.0)*w = {net:+.2f}  -> "
          f"{'ALCISTA' if net > 0.4 else 'BAJISTA' if net < -0.4 else 'EMPATE'}")
    # interaction-weighted variant (crowd attention, which recency ignores)
    iw = [(r.get('interactions',0), r['sent']) for r in n['rows']]
    itot = sum(i for i,_ in iw)
    if itot > 0:
        iavg = sum(i*s for i,s in iw)/itot
        print(f"  promedio PONDERADO por INTERACCIONES = {iavg:.2f} "
              f"(total interacciones {itot:,})")
