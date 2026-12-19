#!/usr/bin/env python3
"""Development-only two-stage missing-context clustering on cached features.

Fit one ordinary full-covariance GMM on supported cells only. Hold its
parameters and supported-cell assignments fixed. Compare four missing-cell
inference rules without reference labels. Reuses complete_context_pilot.
"""
import argparse
import time
from pathlib import Path
from collections import defaultdict
import numpy as np
import pandas as pd
import sklearn
from sklearn.mixture import GaussianMixture
from threadpoolctl import threadpool_limits
from complete_context_pilot import complete_context

VARIANTS = ("zero_predict", "self_predict", "coordinate_predict", "anchor_transfer")


def run_pilot(X, xy, latent_dim, k, seed):
    if X.ndim != 2 or X.shape[1] != 4 * latent_dim:
        raise ValueError(f"Unexpected embedding shape {X.shape}")
    if xy.shape != (len(X), 2) or not np.isfinite(xy).all() or not np.isfinite(X).all():
        raise ValueError("Invalid features or coordinates")
    zero_hops = np.linalg.norm(X.reshape(len(X), 4, latent_dim)[:, 1:, :], axis=2) < 1e-12
    missing = zero_hops.all(axis=1)
    if np.any(zero_hops.any(axis=1) & ~missing):
        raise ValueError("Partial missing context is outside this frozen pilot")
    normal = ~missing
    if missing.sum() == 0 or normal.sum() < k:
        raise ValueError("This pilot requires missing-context cells and enough fully supported cells")

    # Same settings as the previous matched sklearn GMM baseline.
    gmm = GaussianMixture(
        n_components=k, covariance_type="full", init_params="kmeans",
        n_init=1, random_state=seed, tol=1e-3, max_iter=200, reg_covar=1e-6,
    )
    start = time.perf_counter()
    with threadpool_limits(limits=1):
        gmm.fit(X[normal])
        normal_pred = gmm.predict(X[normal])
    fit_s = time.perf_counter() - start
    eig = np.linalg.eigvalsh(gmm.covariances_)
    fit_summary = {
        "n_total": len(X), "n_normal_fit": int(normal.sum()), "n_missing_infer": int(missing.sum()),
        "d": X.shape[1], "k": k, "seed": seed, "converged": bool(gmm.converged_),
        "n_iter": int(gmm.n_iter_), "normal_pred_classes": len(np.unique(normal_pred)),
        "max_condition": float(np.max(eig[:, -1] / eig[:, 0])),
        "fit_predict_normal_seconds": fit_s, "sklearn": sklearn.__version__,
    }
    # Store fixed normal assignments, and group anchors by exact coordinates.
    fixed = np.empty(len(X), dtype=np.int64)
    fixed[normal] = normal_pred
    donors = defaultdict(list)
    for i in np.flatnonzero(normal):
        donors[tuple(xy[i])].append(i)

    completed_self, _ = complete_context(X, xy, latent_dim, "self_fallback")
    completed_share, share_summary = complete_context(X, xy, latent_dim, "coordinate_share")
    predictions = {}
    info = []
    for name, source in (
        ("zero_predict", X), ("self_predict", completed_self),
        ("coordinate_predict", completed_share), ("anchor_transfer", completed_self),
    ):
        start_infer = time.perf_counter()
        pred = fixed.copy()
        transferred = 0
        with threadpool_limits(limits=1):
            pred[missing] = gmm.predict(source[missing])
        if name == "anchor_transfer":
            for i in np.flatnonzero(missing):
                same = donors.get(tuple(xy[i]), [])
                if same:
                    # No ref labels: majority of already predicted anchor labels.
                    # np.argmax gives deterministic tie-breaking by smallest cluster ID.
                    pred[i] = np.argmax(np.bincount(fixed[same], minlength=k))
                    transferred += 1
        if not np.array_equal(pred[normal], normal_pred):
            raise RuntimeError("Supported-cell labels changed")
        predictions[name] = pred
        info.append({
            "variant": name, "n_missing": int(missing.sum()),
            "n_context_shared": int(share_summary["n_context_shared"]) if name == "coordinate_predict" else 0,
            "n_anchor_transferred": transferred,
            "n_self_fallback": (
                int(missing.sum()) if name == "self_predict"
                else int(share_summary["n_self_fallback"]) if name == "coordinate_predict"
                else int(missing.sum()) - transferred if name == "anchor_transfer" else 0
            ),
            "n_pred_classes": len(np.unique(pred)),
            "n_missing_pred_classes": len(np.unique(pred[missing])),
            "normal_assignments_unchanged": True,
            "inference_seconds_excluding_completion": time.perf_counter() - start_infer,
        })
    return missing, predictions, fit_summary, info


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--embedding", required=True)
    p.add_argument("--coordinates", required=True)
    p.add_argument("--latent-dim", type=int, default=10)
    p.add_argument("--k", type=int, default=11)
    p.add_argument("--seed", type=int, default=2023)
    p.add_argument("--out", default=".")
    args = p.parse_args()
    emb = pd.read_table(args.embedding, index_col=0)
    coords = pd.read_table(args.coordinates, index_col=0)
    if not emb.index.is_unique or not coords.index.is_unique or emb.index.hasnans or coords.index.hasnans:
        raise ValueError("Duplicate or missing row IDs")
    X = emb.to_numpy(dtype=np.float64)
    xy = coords.loc[emb.index, ["X", "Y"]].to_numpy(dtype=np.float64)
    missing, predictions, fit_summary, info = run_pilot(X, xy, args.latent_dim, args.k, args.seed)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    pd.DataFrame([fit_summary]).to_csv(out / "fit_summary.tsv", sep="\t", index=False)
    pd.DataFrame(info).to_csv(out / "inference_summary.tsv", sep="\t", index=False)
    pd.DataFrame({"isolated": missing.astype(int)}, index=emb.index).to_csv(
        out / "context_mask.tsv", sep="\t", index_label=""
    )
    for name, pred in predictions.items():
        dest = out / "predictions" / name
        dest.mkdir(parents=True, exist_ok=True)
        pd.DataFrame({"label": pred}, index=emb.index).to_csv(dest / "domains.tsv", sep="\t", index_label="")
    print(pd.DataFrame([fit_summary]).to_string(index=False), flush=True)
    print(pd.DataFrame(info).to_string(index=False), flush=True)


if __name__ == "__main__":
    main()
