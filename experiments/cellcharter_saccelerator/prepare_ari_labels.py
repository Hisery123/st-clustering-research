#!/usr/bin/env python3
"""Format-only reference column adapter for official SACCELERATOR ARI.py.

Run with the same Python environment as ARI.py. Never overwrite source data.
Do not use reference labels in training or select a label column by score.
"""
import argparse
from pathlib import Path
import pandas as pd

p = argparse.ArgumentParser()
p.add_argument("--truth", required=True)
p.add_argument("--truth-column", required=True)
p.add_argument("--predictions", required=True)
p.add_argument("--out", required=True)
p.add_argument("--coverage", required=True)
args = p.parse_args()

truth = pd.read_table(args.truth, index_col=0)
pred = pd.read_table(args.predictions, index_col=0)
assert args.truth_column in truth.columns, f"Missing truth column {args.truth_column}: {list(truth.columns)}"
assert "label" in pred.columns, "Missing prediction label column"
assert truth.index.is_unique and pred.index.is_unique, "Duplicate observation IDs"
assert not truth.index.hasnans and not pred.index.hasnans, "Missing observation IDs"
assert Path(args.out).resolve() != Path(args.truth).resolve(), "Refusing to overwrite source truth"
common = pred.index.intersection(truth.index)
assert len(common) > 0, "No shared observation IDs"
assert not truth.loc[common, args.truth_column].isna().any(), "Missing reference labels among shared IDs"
assert not pred.loc[common, "label"].isna().any(), "Missing predictions among shared IDs"
assert len(common) == len(pred), "Some predictions have no ground-truth ID; inspect before scoring"
truth[[args.truth_column]].rename(columns={args.truth_column: "label"}).to_csv(
    args.out, sep="\t", index=True
)
pd.DataFrame([{
    "truth_column": args.truth_column,
    "n_truth": len(truth),
    "n_pred": len(pred),
    "n_common": len(common),
    "n_truth_not_predicted": len(truth.index.difference(pred.index)),
    "n_pred_without_truth": len(pred.index.difference(truth.index)),
    "truth_classes_common": truth.loc[common, args.truth_column].nunique(),
    "pred_classes_common": pred.loc[common, "label"].nunique(),
}]).to_csv(args.coverage, sep="\t", index=False)
