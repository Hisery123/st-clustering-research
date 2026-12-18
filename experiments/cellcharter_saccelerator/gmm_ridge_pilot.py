#!/usr/bin/env python3
"""Development-only GMM regularization pilot on frozen CellCharter features.

No reference labels or spatial annotations are read. Same sklearn EM engine,
K-means initialization, seed, tolerance, iteration budget and embeddings for
all three variants. This is a new clustering-backend pilot, not bit-for-bit
reproduction of the official TorchGMM baseline.
"""
import argparse
import time
from pathlib import Path
import numpy as np
import pandas as pd
import sklearn
from sklearn.mixture import GaussianMixture
from sklearn.mixture._gaussian_mixture import _compute_precision_cholesky
from threadpoolctl import threadpool_limits

CAP = 1000.0
BASE_RIDGE = 1e-6
FIXED_RIDGE = 1e-3


class ConditionRidgeGMM(GaussianMixture):
    """Minimum extra isotropic ridge to cap each covariance's condition number."""
    def _apply_cap(self):
        # Parent estimator already added BASE_RIDGE.
        eig = np.linalg.eigvalsh(self.covariances_)
        extra = np.maximum(0.0, (eig[:, -1] - CAP * eig[:, 0]) / (CAP - 1.0))
        identity = np.eye(self.covariances_.shape[-1])
        self.covariances_ += extra[:, None, None] * identity[None, :, :]
        self.precisions_cholesky_ = _compute_precision_cholesky(
            self.covariances_, self.covariance_type
        )
        self.extra_ridge_ = extra

    def _initialize(self, *args, **kwargs):
        super()._initialize(*args, **kwargs)
        self._apply_cap()

    def _m_step(self, *args, **kwargs):
        super()._m_step(*args, **kwargs)
        self._apply_cap()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--embedding", required=True)
    parser.add_argument("--variant", choices=["fixed_1e-6", "fixed_1e-3", "adaptive_cap1000"], required=True)
    parser.add_argument("--k", type=int, default=11)
    parser.add_argument("--seed", type=int, default=2023)
    parser.add_argument("--out", default=".")
    args = parser.parse_args()
    emb = pd.read_table(args.embedding, index_col=0)
    if not emb.index.is_unique or emb.index.hasnans:
        raise ValueError("Invalid embedding IDs")
    X = emb.to_numpy(dtype=np.float64)
    if not np.isfinite(X).all():
        raise ValueError("Non-finite embedding")
    model_cls = ConditionRidgeGMM if args.variant == "adaptive_cap1000" else GaussianMixture
    ridge = FIXED_RIDGE if args.variant == "fixed_1e-3" else BASE_RIDGE
    model = model_cls(
        n_components=args.k, covariance_type="full", init_params="kmeans",
        n_init=1, random_state=args.seed, tol=1e-3, max_iter=200,
        reg_covar=ridge,
    )
    start = time.perf_counter()
    with threadpool_limits(limits=1):
        model.fit(X)
        labels = model.predict(X)
    elapsed = time.perf_counter() - start
    eig = np.linalg.eigvalsh(model.covariances_)
    condition = eig[:, -1] / eig[:, 0]
    extra = getattr(model, "extra_ridge_", np.zeros(args.k))
    if args.variant == "adaptive_cap1000" and np.any(condition > CAP * (1 + 1e-8)):
        raise RuntimeError(f"Condition cap violated: {condition}")
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    pd.DataFrame({"label": labels}, index=emb.index).to_csv(out / "domains.tsv", sep="\t", index_label="")
    pd.DataFrame([{
        "variant": args.variant, "n": len(X), "d": X.shape[1], "k": args.k,
        "seed": args.seed, "base_ridge": ridge, "condition_cap": CAP if args.variant == "adaptive_cap1000" else np.nan,
        "converged": model.converged_, "n_iter": model.n_iter_,
        "max_condition": condition.max(), "n_pred_classes": len(np.unique(labels)),
        "fit_predict_seconds": elapsed, "sklearn": sklearn.__version__,
    }]).to_csv(out / "fit_summary.tsv", sep="\t", index=False)
    pd.DataFrame({
        "component": np.arange(args.k), "n_assigned": np.bincount(labels, minlength=args.k),
        "weight": model.weights_, "min_eig": eig[:, 0], "max_eig": eig[:, -1],
        "condition": condition, "extra_ridge": extra, "total_ridge": ridge + extra,
    }).to_csv(out / "component_summary.tsv", sep="\t", index=False)
    print(f"{args.variant} converged={model.converged_}, iterations={model.n_iter_}, max condition={condition.max():.6g}", flush=True)


if __name__ == "__main__":
    main()
