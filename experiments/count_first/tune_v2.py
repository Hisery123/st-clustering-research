#!/usr/bin/env python3
"""Version 2 development on animal 4: one smoothing scale only; choose dimension and steps."""
from screen3 import *
ap = argparse.ArgumentParser(); ap.add_argument("--data"); ap.add_argument("--out"); a = ap.parse_args(); X, M = load(a.data); R = []
for s in np.unique(M["section"]):
    i = M["section"] == s; m = {k: v[i] for k, v in M.items()}; A = graph(m["xy"], m["section"]); z = embed(X[i], A, "logz", 40)
    for d in (10, 20, 30, 40):
        for t, F in zip((4, 8, 16), pyramid(z[:, :d], A, (4, 8, 16))): R += [dict(section=s[-3:], variant=f"d{d}|{t}", **r) for r in score(F, m, 3)]
pd.DataFrame(R).to_csv(a.out, sep="\t", index=False)
