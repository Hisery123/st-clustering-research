#!/usr/bin/env python3
"""Score saved outputs of official.py. Two readouts per method:
native = the method's own clusterer; shared = CellCharter GMM (3 seeds, median) on its embedding.
SpatialLeiden has no spatial embedding, so only the native readout exists."""
import glob, json
from screen import *
ap = argparse.ArgumentParser(); ap.add_argument("--data"); ap.add_argument("--glob"); ap.add_argument("--out"); ap.add_argument("--seeds", type=int, default=3); a = ap.parse_args()
f = np.load(a.data); sec, dv, sb = f["section"], f["division"], f["substructure"]; del f; R = []
for p in sorted(glob.glob(a.glob)):
    q = np.load(p); m = json.loads(str(q["meta"])); i = sec == m["section"]; M = {"division": dv[i], "substructure": sb[i]}; d, s = M["division"], M["substructure"]; ok, oks = ~bad(d) & (d != "nan"), ~bad(s) & (s != "nan"); u, n = np.unique(d[ok], return_counts=True); K = int((n >= 0.005 * ok.sum()).sum())
    r = dict(section=m["section"], n=m["n"], method=m["method"], param=m["param"], feature_s=m["s_features"], graph_s=m.get("s_graph", 0) or 0, cluster_s=m.get(f"s_cluster{K}"), refine_s=m.get("s_refine", 0), peak_gb=m["peak_gb"], base_gb=m["base_gb"], K=K)
    if f"L{K}" in q: r.update(native_K=m[f"k{K}"][0], native_ari_div=ari(d[ok], q[f"L{K}"][ok]), native_nmi_div=nmi(d[ok], q[f"L{K}"][ok]))
    if "L25" in q: r.update(native_K25=m["k25"][0], native_nmi_sub=nmi(s[oks], q["L25"][oks]))
    if m["method"] != "spatialleiden" and a.seeds:
        g = pd.DataFrame(score(q["F"], M, a.seeds)).median(); r.update(shared_ari_div=g.ari_div, shared_nmi_div=g.nmi_div, shared_nmi_sub=g.nmi_sub25)
    R.append(r); pd.DataFrame(R).to_csv(a.out, sep="\t", index=False)
r = pd.DataFrame(R); print(r.drop(columns=["base_gb", "native_nmi_div", "shared_nmi_div"], errors="ignore").round(3).to_string())
