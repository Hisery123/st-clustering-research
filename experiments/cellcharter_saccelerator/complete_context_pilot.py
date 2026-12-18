#!/usr/bin/env python3
"""Development-only missing context completion for frozen CellCharter embeddings.

Do not read reference labels, cluster labels, or truth-derived parameters.
Only cells with all three context blocks missing are modified. Their own
latent vector and all features of other cells remain unchanged.
"""
import argparse
from pathlib import Path
from collections import defaultdict
import numpy as np
import pandas as pd


def complete_context(X, xy, latent_dim, variant):
    if X.ndim != 2 or X.shape[1] != 4 * latent_dim:
        raise ValueError(f"Expected self and three hop blocks, got {X.shape}")
    if xy.shape != (len(X), 2) or not np.isfinite(xy).all() or not np.isfinite(X).all():
        raise ValueError("Invalid features or spatial coordinates")
    blocks = X.reshape(len(X), 4, latent_dim)
    zero_hops = np.linalg.norm(blocks[:, 1:, :], axis=2) < 1e-12
    missing = zero_hops.all(axis=1)
    complete = ~zero_hops.any(axis=1)
    donors = defaultdict(list)
    for i in np.flatnonzero(complete):
        donors[tuple(xy[i])].append(i)
    restored = X.copy()
    shared = fallback = 0
    if variant != "zero_control":
        for i in np.flatnonzero(missing):
            same = donors.get(tuple(xy[i]), [])
            if variant == "coordinate_share" and same:
                restored[i, latent_dim:] = X[same, latent_dim:].mean(axis=0)
                shared += 1
            else:
                restored[i, latent_dim:] = np.tile(X[i, :latent_dim], 3)
                fallback += 1
    if not np.array_equal(restored[:, :latent_dim], X[:, :latent_dim]):
        raise RuntimeError("Self features changed")
    if not np.array_equal(restored[~missing], X[~missing]):
        raise RuntimeError("Existing nonmissing cells changed")
    remaining = (np.linalg.norm(restored[:, latent_dim:], axis=1) < 1e-12).sum()
    summary = {
        "variant": variant, "n_cells": len(X), "latent_dim": latent_dim,
        "n_all_context_missing_before": int(missing.sum()),
        "n_partial_context_missing": int((zero_hops.any(axis=1) & ~missing).sum()),
        "n_missing_with_colocated_complete_donor": sum(bool(donors.get(tuple(xy[i]))) for i in np.flatnonzero(missing)),
        "n_context_shared": shared, "n_self_fallback": fallback,
        "n_all_context_missing_after": int(remaining),
    }
    return restored, summary


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--embedding", required=True)
    parser.add_argument("--coordinates", required=True)
    parser.add_argument("--variant", choices=["zero_control", "self_fallback", "coordinate_share"], required=True)
    parser.add_argument("--latent-dim", type=int, default=10)
    parser.add_argument("--out", default=".")
    args = parser.parse_args()
    emb = pd.read_table(args.embedding, index_col=0)
    coords = pd.read_table(args.coordinates, index_col=0)
    if not emb.index.is_unique or not coords.index.is_unique or emb.index.hasnans or coords.index.hasnans:
        raise ValueError("Duplicate or missing row IDs")
    xy = coords.loc[emb.index, ["X", "Y"]].to_numpy(dtype=np.float64)
    X = emb.to_numpy(dtype=np.float64)
    restored, summary = complete_context(X, xy, args.latent_dim, args.variant)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    # All variants, including zero_control, pass through the same serialization.
    pd.DataFrame(restored, index=emb.index, columns=emb.columns).to_csv(
        out / "embedding_completed.tsv", sep="\t", index_label="", float_format="%.17g"
    )
    pd.DataFrame([summary]).to_csv(out / "context_summary.tsv", sep="\t", index=False)
    print(summary, flush=True)


if __name__ == "__main__":
    main()
