#!/usr/bin/env python3
"""Score the edge-aware aggregation pilot (reference labels used only here).

For every variant x GMM seed: official SACCELERATOR ARI.py (checked against sklearn
on full coverage), NMI, and subgroup ARI on frozen evaluation masks:
  boundary  non-isolated cell with >=1 one-hop neighbour of a different reference region
  interior  non-isolated cell whose one-hop neighbours all share its region
  isolated  no one-hop neighbour in the official graph
Masks depend only on the graph and reference labels, never on predictions.
"""
import argparse
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import adjusted_rand_score, normalized_mutual_info_score

sys.path.insert(0, str(Path(__file__).resolve().parent))
from edge_aware_aggregation_pilot import VARIANTS, build_graph  # noqa: E402

BASELINE = "mean_replica"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", required=True, help="Directory containing one sub-directory per variant")
    ap.add_argument("--coordinates", required=True)
    ap.add_argument("--truth", required=True)
    ap.add_argument("--truth-column", required=True)
    ap.add_argument("--metric-script", required=True)
    ap.add_argument("--prep-script", required=True)
    ap.add_argument("--out", default=".")
    args = ap.parse_args()
    runs, out = Path(args.runs), Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    truth = pd.read_table(args.truth, index_col=0)
    ref_pred = pd.read_table(next((runs / BASELINE).glob("domains_seed*.tsv")), index_col=0)
    ids = ref_pred.index
    reference = truth.loc[ids, args.truth_column]
    if reference.isna().any():
        raise ValueError("Missing reference labels for predicted cells")

    coords = pd.read_table(args.coordinates, index_col=0).loc[ids].iloc[:, :2].to_numpy(dtype=np.float64)
    adj = build_graph(coords).tocoo()
    adj = adj.tocsr(); adj.setdiag(0); adj.eliminate_zeros(); adj = adj.tocoo()
    ref_codes = reference.astype("category").cat.codes.to_numpy()
    deg = np.bincount(adj.row, minlength=len(ids))
    diff = np.bincount(adj.row, weights=(ref_codes[adj.row] != ref_codes[adj.col]).astype(float), minlength=len(ids))
    isolated = deg == 0
    boundary = (~isolated) & (diff > 0)
    interior = (~isolated) & (diff == 0)
    pd.DataFrame({"isolated": isolated.astype(int), "boundary": boundary.astype(int), "interior": interior.astype(int)},
                 index=ids).to_csv(out / "evaluation_masks.tsv", sep="\t", index_label="")

    rows = []
    for variant in VARIANTS:
        for pred_path in sorted((runs / variant).glob("domains_seed*.tsv")):
            seed = int(pred_path.stem.replace("domains_seed", ""))
            pred = pd.read_table(pred_path, index_col=0)
            if not pred.index.equals(ids):
                raise ValueError(f"{variant}/{seed}: prediction IDs differ from baseline order")
            labels = pred["label"].to_numpy()
            dest = out / "official" / variant / str(seed)
            dest.mkdir(parents=True, exist_ok=True)
            fmt, cov, res = dest / "labels_ari.tsv", dest / "coverage.tsv", dest / "results.txt"
            subprocess.run([sys.executable, args.prep_script, "--truth", args.truth, "--truth-column", args.truth_column,
                            "--predictions", str(pred_path), "--out", str(fmt), "--coverage", str(cov)], check=True)
            subprocess.run([sys.executable, args.metric_script, "-l", str(pred_path), "-g", str(fmt), "-o", str(res)], check=True)
            fmt.unlink()
            official = float(res.read_text().strip())
            full = adjusted_rand_score(reference, labels)
            if abs(full - official) > 1e-5:
                raise RuntimeError(f"{variant}/{seed}: official ARI disagrees with full-coverage ARI")
            rows.append({
                "variant": variant, "seed": seed, "official_ARI": official,
                "NMI": normalized_mutual_info_score(reference, labels),
                "boundary_ARI": adjusted_rand_score(reference[boundary], labels[boundary]),
                "interior_ARI": adjusted_rand_score(reference[interior], labels[interior]),
                "isolated_ARI": adjusted_rand_score(reference[isolated], labels[isolated]) if isolated.sum() > 1 else np.nan,
                "n_boundary": int(boundary.sum()), "n_interior": int(interior.sum()), "n_isolated": int(isolated.sum()),
                "n_pred_classes": int(len(np.unique(labels))),
            })
    long = pd.DataFrame(rows)
    long.to_csv(out / "metrics_by_seed.tsv", sep="\t", index=False)

    metrics = ["official_ARI", "NMI", "boundary_ARI", "interior_ARI"]
    base = long[long.variant == BASELINE].set_index("seed")
    summ = []
    for variant, g in long.groupby("variant", sort=False):
        g = g.set_index("seed")
        rec = {"variant": variant, "n_seeds": len(g)}
        for m in metrics:
            rec[f"{m}_median"] = g[m].median()
            if variant != BASELINE:
                d = (g[m] - base.loc[g.index, m])
                rec[f"{m}_delta_median"] = d.median()
                rec[f"{m}_wins"] = f"{int((d > 0).sum())}/{len(d)}"
        summ.append(rec)
    summary = pd.DataFrame(summ)
    summary.to_csv(out / "metrics_summary.tsv", sep="\t", index=False)
    print(summary.to_string(index=False), flush=True)


if __name__ == "__main__":
    main()
