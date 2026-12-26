#!/usr/bin/env python3
"""Formal timing. One process at a time; K=25; 8 threads; 30-minute limit; stopped when the machine has
<1.2 GB free. Total = everything after the counts are in memory (features + graph + clustering + refine).
Before each run the CPU load of everything else is sampled for 5 s and stored (other programs of the user
stay open). LMSD reads multi-section input section by section (whole_animal.py); the others get the same
cells as one table with sections shifted apart, which is how their tutorials stack sections."""
import argparse, json, subprocess, sys, time
from pathlib import Path
import psutil
H = Path(__file__).parent; ap = argparse.ArgumentParser(); ap.add_argument("--jobs", help="JSON list of [data, section, method, param]"); ap.add_argument("--rep", type=int, default=1); ap.add_argument("--out"); ap.add_argument("--dir", default="D:/dl_eff/abca"); ap.add_argument("--limit", type=int, default=1800); a = ap.parse_args(); O = Path(a.out); O.mkdir(parents=True, exist_ok=True)
for k in range(1, a.rep + 1):
    for data, sec, m, p in json.loads(a.jobs):
        tag = f"{sec}_{m}_" + ("_".join(f"{x}{y}" for x, y in p.items()) or "def") + f"_r{k}"; j = O / f"{tag}.json"
        if j.exists(): continue
        bad = [q for q in O.glob(f"joint*_{m}_" + ("_".join(f"{x}{y}" for x, y in p.items()) or "def") + "_r*.json") if json.loads(q.read_text())["status"] != "ok"] if sec.startswith("joint") else []
        if bad: j.write_text(json.dumps(dict(section=sec, method=m, param=json.dumps(p), rep=k, status=f"not run: failed at {bad[0].name.split('_')[0]}"))); print(tag, "not run", flush=True); continue
        load = psutil.cpu_percent(5); free0 = psutil.virtual_memory().available / 2**30; joint = sec.startswith("joint") and m == "lmsd"; npz = O / "tmp.npz"
        c = [sys.executable, str(H / "whole_animal.py"), "--data", f"{a.dir}/m3.npz" if sec == "joint2000k" else f"{a.dir}/{data}.npz", "--K", "25", "--by", "source", "--out", str(npz)] if joint else [sys.executable, str(H / "official.py"), "--data", f"{a.dir}/{data}.npz", "--section", sec, "--method", m, "--param", json.dumps(p), "--K", "25", "--out", str(npz)]
        t = time.time(); low = 99; why = ""
        with open(O / "log.txt", "w") as log:
            r = subprocess.Popen(c, stdout=log, stderr=log)
            while r.poll() is None:
                time.sleep(0.2); g = psutil.virtual_memory().available / 2**30; low = min(low, g); why = "memory" if g < 1.2 else "time" if time.time() - t > a.limit else ""
                if why:
                    for q in psutil.Process(r.pid).children(recursive=True) + [psutil.Process(r.pid)]: q.kill()
                    r.wait(); break
        d = dict(section=sec, method=m, param=json.dumps(p), rep=k, other_load_pct=load, free_gb_before=round(free0, 1), min_free_gb=round(low, 1), wall_s=round(time.time() - t, 1), status="ok" if not why and r.returncode == 0 else "stopped: " + (why or (O / "log.txt").read_text(errors="replace")[-300:]))
        if d["status"] == "ok":
            import numpy as np
            q = json.loads(str(np.load(npz)["meta"])); d["n"] = q["n"]; d["peak_gb"] = q["peak_gb"]; d["total_s"] = round(q["total_fixed_K"] - q["seconds"]["load"], 1) if joint else round(sum(v for x, v in q.items() if x.startswith("s_") and v), 2); d["parts"] = q["seconds"] if joint else {x: v for x, v in q.items() if x.startswith("s_")}
        j.write_text(json.dumps(d)); print(tag, d.get("total_s"), d.get("peak_gb"), "load", load, d["status"][:200], flush=True)
