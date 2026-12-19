#!/usr/bin/env python3
"""Edge-aware (bilateral) neighbourhood aggregation pilot on a frozen CellCharter embedding.

Zero training: re-uses the self block (first `latent_dim` columns) of the official
CellCharter embedding.tsv, rebuilds the official spatial graph (Squidpy Delaunay +
cc.gr.remove_long_links, as in SACCELERATOR CellCharter.py) and recomputes the
hop-ring aggregation under four pre-declared variants:

  mean_replica   official ring mean; must reproduce embedding.tsv (sanity gate)
  mean_var       CellCharter's own built-in "mean"+"var" aggregation (strong baseline)
  edge_aware     ring mean weighted by latent similarity to the centre cell,
                 w_ij = exp(-||z_i - z_j||^2 / (2 h^2)), h = median 1-hop edge distance
  random_weight  same per-ring weight multiset randomly permuted across edges
                 (controls for "any non-uniform weighting")

Every variant is clustered with the same sklearn full-covariance GMM
(K fixed, k-means init, n_init=1, tol=1e-3, max_iter=200, reg_covar=1e-6),
repeated over several GMM seeds. No reference labels are read here.
"""
import argparse
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd
import scipy.sparse as sps
import sklearn
from sklearn.mixture import GaussianMixture
from threadpoolctl import threadpool_limits

VARIANTS = ("mean_replica", "mean_var", "edge_aware", "random_weight")


def build_graph(coords: np.ndarray) -> sps.csr_matrix:
    """Official CellCharter/SACCELERATOR graph for non-Visium data."""
    import anndata as ad
    import squidpy as sq
    import cellcharter as cc
    adata = ad.AnnData(np.zeros((coords.shape[0], 1), dtype=np.float32))
    adata.obsm["spatial"] = coords
    sq.gr.spatial_neighbors(adata, coord_type="generic", delaunay=True)
    cc.gr.remove_long_links(adata)
    return sps.csr_matrix(adata.obsp["spatial_connectivities"])


def ring_matrices(adj: sps.csr_matrix, n_layers: int):
    """Boolean ring adjacency for hops 1..n_layers, identical to cellcharter._aggregate_neighbors."""
    adj = adj.astype(bool).tolil()
    adj.setdiag(False)
    adj = adj.tocsr(); adj.eliminate_zeros()
    visited = adj.copy().tolil(); visited.setdiag(True); visited = visited.tocsr()
    hop = adj.copy()
    rings = [hop.copy()]
    for _ in range(2, n_layers + 1):
        hop = (hop @ adj) > visited
        visited = visited + hop
        rings.append(hop.copy())
    return [sps.csr_matrix(r, dtype=np.float64) for r in rings]


def row_normalise(w: sps.csr_matrix) -> sps.csr_matrix:
    deg = np.asarray(w.sum(axis=1)).ravel()
    inv = np.divide(1.0, deg, out=np.zeros_like(deg), where=deg > 0)
    return sps.diags(inv) @ w


def edge_weights(ring: sps.csr_matrix, z: np.ndarray, h: float) -> sps.csr_matrix:
    coo = ring.tocoo()
    d2 = np.sum((z[coo.row] - z[coo.col]) ** 2, axis=1)
    data = np.exp(-d2 / (2.0 * h * h))
    return sps.csr_matrix((data, (coo.row, coo.col)), shape=ring.shape)


def aggregate(z, rings, variant, h, rng):
    blocks = [z]
    for ring in rings:
        if variant in ("mean_replica", "mean_var"):
            w = row_normalise(ring)
            mean = w @ z
            blocks.append(mean)
            if variant == "mean_var":
                blocks.append(w @ (z * z) - mean * mean)
        else:
            w = edge_weights(ring, z, h)
            if variant == "random_weight":
                w = w.tocoo()
                w = sps.csr_matrix((rng.permutation(w.data), (w.row, w.col)), shape=w.shape)
            blocks.append(row_normalise(w) @ z)
    return np.hstack(blocks)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--embedding", required=True)
    ap.add_argument("--coordinates", required=True)
    ap.add_argument("--variant", choices=VARIANTS, required=True)
    ap.add_argument("--latent-dim", type=int, default=10)
    ap.add_argument("--n-layers", type=int, default=3)
    ap.add_argument("--k", type=int, required=True)
    ap.add_argument("--seeds", default="2023,2024,2025,2026,2027")
    ap.add_argument("--out", default=".")
    args = ap.parse_args()
    out = Path(args.out); out.mkdir(parents=True, exist_ok=True)

    emb = pd.read_table(args.embedding, index_col=0)
    coords_df = pd.read_table(args.coordinates, index_col=0)
    if not emb.index.is_unique or not set(emb.index) <= set(coords_df.index):
        raise ValueError("Embedding IDs must be unique and present in coordinates")
    coords = coords_df.loc[emb.index].iloc[:, :2].to_numpy(dtype=np.float64)
    full = emb.to_numpy(dtype=np.float64)
    if full.shape[1] != args.latent_dim * (args.n_layers + 1):
        raise ValueError(f"Unexpected embedding width {full.shape[1]}")
    z = full[:, :args.latent_dim]

    t0 = time.perf_counter()
    adj = build_graph(coords)
    rings = ring_matrices(adj, args.n_layers)
    one_hop = rings[0].tocoo()
    edge_d = np.sqrt(np.sum((z[one_hop.row] - z[one_hop.col]) ** 2, axis=1))
    h = float(np.median(edge_d))
    rng = np.random.default_rng(20261220)

    # Sanity gate: the official mean aggregation must be reproduced from the frozen self block.
    replica = aggregate(z, rings, "mean_replica", h, rng)
    max_dev = float(np.max(np.abs(replica - full)))
    if max_dev > 1e-3:
        raise RuntimeError(f"Graph/aggregation replica deviates from official embedding: {max_dev}")
    X = replica if args.variant == "mean_replica" else aggregate(z, rings, args.variant, h, rng)
    t_agg = time.perf_counter() - t0
    if not np.isfinite(X).all():
        raise ValueError("Non-finite aggregated features")
    pd.DataFrame(X, index=emb.index).to_csv(out / "embedding_variant.tsv", sep="\t", index_label="")

    rows = []
    for seed in [int(s) for s in args.seeds.split(",")]:
        gmm = GaussianMixture(n_components=args.k, covariance_type="full", init_params="kmeans",
                              n_init=1, random_state=seed, tol=1e-3, max_iter=200, reg_covar=1e-6)
        t1 = time.perf_counter()
        with threadpool_limits(limits=1):
            gmm.fit(X)
            labels = gmm.predict(X)
        pd.DataFrame({"label": labels}, index=emb.index).to_csv(out / f"domains_seed{seed}.tsv", sep="\t", index_label="")
        rows.append({"variant": args.variant, "seed": seed, "converged": bool(gmm.converged_),
                     "n_iter": int(gmm.n_iter_), "n_pred_classes": int(len(np.unique(labels))),
                     "fit_predict_seconds": time.perf_counter() - t1})
    pd.DataFrame(rows).to_csv(out / "fit_summary.tsv", sep="\t", index=False)
    deg = np.asarray(rings[0].sum(axis=1)).ravel()
    (out / "aggregation_summary.json").write_text(json.dumps({
        "variant": args.variant, "n_cells": int(len(z)), "d_out": int(X.shape[1]), "k": args.k,
        "bandwidth_h": h, "replica_max_abs_dev": max_dev, "n_isolated": int((deg == 0).sum()),
        "n_edges_1hop": int(rings[0].nnz), "aggregation_seconds": t_agg, "sklearn": sklearn.__version__,
    }, indent=1))
    print(f"{args.variant}: h={h:.4g} replica_dev={max_dev:.2e} isolated={(deg == 0).sum()} "
          f"converged={[r['converged'] for r in rows]}", flush=True)


if __name__ == "__main__":
    main()
