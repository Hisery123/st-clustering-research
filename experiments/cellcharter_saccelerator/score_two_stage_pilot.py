#!/usr/bin/env python3
"""Evaluate frozen predictions with official SACCELERATOR ARI and subgroup ARI.

Reference labels are accessible only in this scoring process, never fitting.
All subgroup assignments use the original embedding's frozen missing mask.
"""
import argparse
import subprocess
import sys
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.metrics import adjusted_rand_score

VARIANTS = ("zero_predict", "self_predict", "coordinate_predict", "anchor_transfer")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--predictions", required=True)
    p.add_argument("--mask", required=True)
    p.add_argument("--truth", required=True)
    p.add_argument("--truth-column", required=True)
    p.add_argument("--metric-script", required=True)
    p.add_argument("--prep-script", required=True)
    p.add_argument("--out", default=".")
    args = p.parse_args()
    base = Path(args.predictions)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    mask_df = pd.read_table(args.mask, index_col=0)
    truth = pd.read_table(args.truth, index_col=0)
    if not mask_df.index.is_unique or not truth.index.is_unique:
        raise ValueError("Duplicate observation ID")
    if set(mask_df["isolated"].unique()) != {0, 1}:
        raise ValueError("Frozen missing mask must contain both groups")
    mask = mask_df["isolated"].astype(bool)
    reference = truth.loc[mask.index, args.truth_column]
    if reference.isna().any():
        raise ValueError("Missing reference labels")
    normal_labels = None
    results = []
    for name in VARIANTS:
        pred_path = base / name / "domains.tsv"
        pred = pd.read_table(pred_path, index_col=0)
        if not pred.index.is_unique or set(pred.index) != set(mask.index):
            raise ValueError(f"{name}: mismatched prediction IDs")
        labels = pred.loc[mask.index, "label"]
        if labels.isna().any():
            raise ValueError(f"{name}: missing predictions")
        if normal_labels is None:
            normal_labels = labels[~mask].to_numpy()
        elif not np.array_equal(normal_labels, labels[~mask].to_numpy()):
            raise RuntimeError(f"{name}: normal predictions differ")
        dest = out / "metrics" / name
        dest.mkdir(parents=True, exist_ok=True)
        formatted = dest / "labels_ari.tsv"
        cov = dest / "coverage.tsv"
        official = dest / "results.txt"
        subprocess.run([
            sys.executable, args.prep_script, "--truth", args.truth,
            "--truth-column", args.truth_column, "--predictions", str(pred_path),
            "--out", str(formatted), "--coverage", str(cov),
        ], check=True)
        subprocess.run([
            sys.executable, args.metric_script, "-l", str(pred_path),
            "-g", str(formatted), "-o", str(official),
        ], check=True)
        official_ari = float(official.read_text().strip())
        all_ari = adjusted_rand_score(reference, labels)
        if abs(all_ari - official_ari) > 1e-5:
            raise RuntimeError(f"{name}: official and full-coverage ARI disagree")
        results.append({
            "variant": name, "official_ARI": official_ari, "all_ARI": all_ari,
            "isolated_ARI": adjusted_rand_score(reference[mask], labels[mask]),
            "normal_ARI": adjusted_rand_score(reference[~mask], labels[~mask]),
            "n_isolated": int(mask.sum()), "n_normal": int((~mask).sum()),
            "n_pred": len(labels), "n_classes": labels.nunique(),
        })
        # Reference file is a transient format adapter, not an experiment artifact.
        formatted.unlink()
    summary = pd.DataFrame(results)
    summary.to_csv(out / "metrics_summary.tsv", sep="\t", index=False)
    print(summary.to_string(index=False), flush=True)


if __name__ == "__main__":
    main()
