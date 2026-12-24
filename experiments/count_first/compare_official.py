#!/usr/bin/env python3
"""Paired per-section comparison of LMSD with every configuration; gates from OFFICIAL_BENCHMARK.md."""
import sys, pandas as pd
r = pd.concat([pd.read_csv(p, sep="\t") for p in sys.argv[1:]]); r["cfg"] = r.method + " " + r.param; b = r[r.method == "lmsd"].set_index("section"); O = []
for c, g in r.groupby("cfg"):
    g = g.set_index("section"); i = b.index.intersection(g.index); o = dict(cfg=c, n=len(i))
    for k, m in (("ari", "native_ari_div"), ("nmi", "native_nmi_sub")): d = b.loc[i, m] - g.loc[i, m]; o.update({f"{k}_med": g.loc[i, m].median(), f"{k}_lmsd_minus": d.median(), f"{k}_wins": int((d > 0).sum())})
    O.append(o)
print(pd.DataFrame(O).round(3).to_string(index=False))
