#!/usr/bin/env python3
"""Serial queue over sections x methods x configurations; one process per run, 30-minute limit, resumable."""
import argparse, json, subprocess, sys, time
from pathlib import Path
import numpy as np
GRID = {"lmsd": [{}], "ours": [{}], "rasp": [{}, {"knn": 30}, {"knn": 30, "beta": 0}, {"knn": 100}, {"knn": 100, "beta": 0}], "jspca": [{}, {"dims": 10}, {"dims": 30}, {"dims": 50}, {"knn": 30}],
        "banksy": [{}, {"k_geom": 30}, {"k_geom": 50}, {"lam": 0.95}, {"lam": 0.95, "k_geom": 50}], "spatialleiden": [{}, {"ratio": 1}, {"ratio": 4}, {"ratio": 8}, {"knn": 30}]}
ap = argparse.ArgumentParser(); ap.add_argument("--data"); ap.add_argument("--out"); ap.add_argument("--methods"); ap.add_argument("--sections"); ap.add_argument("--which", default="all", help="all, default, or a JSON {method: [params]}"); ap.add_argument("--limit", type=int, default=1800); ap.add_argument("--platform", default="cell"); a = ap.parse_args()
f = np.load(a.data); sec, div = f["section"], f["division"]; Path(a.out).mkdir(parents=True, exist_ok=True); G = GRID if a.which in ("all", "default") else json.loads(a.which)
for s in a.sections.split(","):
    d = div[sec == s]; d = d[(np.char.find(d, "unassigned") < 0) & (d != "nan")]; K = int((np.unique(d, return_counts=True)[1] >= 0.005 * len(d)).sum())
    for m in a.methods.split(","):
        for p in (G[m][:1] if a.which == "default" else G[m]):
            tag = f"{s}_{m}_" + ("_".join(f"{k}{v}" for k, v in p.items()) or "def"); o = Path(a.out) / f"{tag}.npz"; fail = o.with_suffix(".fail")
            if o.exists() or fail.exists(): continue
            t = time.time()
            try: r = subprocess.run([sys.executable, str(Path(__file__).with_name("official.py")), "--data", a.data, "--section", s, "--method", m, "--param", json.dumps(p), "--K", f"{K},25", "--out", str(o), "--platform", a.platform], capture_output=True, text=True, timeout=a.limit); msg = "" if r.returncode == 0 else r.stderr[-1500:]
            except subprocess.TimeoutExpired: msg = f"timeout {a.limit}s"
            if msg: fail.write_text(json.dumps(dict(section=s, method=m, param=p, seconds=round(time.time() - t), error=msg)))
            print(tag, round(time.time() - t), "FAIL " + msg[-200:] if msg else "ok" if o.exists() else "NO OUTPUT (interrupted; will rerun)", flush=True)
