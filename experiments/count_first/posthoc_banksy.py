#!/usr/bin/env python3
"""POST-HOC strong control, added after the confirmation result was known.

BANKSY-style features (own expression sqrt(1-lam), mean of 15 nearest neighbours sqrt(lam),
z-scored log counts, PCA-20) with its recommended domain setting lam=0.8, plus lam=1 (no own
cell). My re-implementation WITHOUT the azimuthal-gradient term and with the same CellCharter
GMM, so this is not the official BANKSY package."""
from confirm import *
from scipy.spatial import cKDTree
ap = argparse.ArgumentParser(); ap.add_argument("--data"); ap.add_argument("--out"); ap.add_argument("--part", type=int); ap.add_argument("--parts", type=int); ap.add_argument("--start", type=int, default=0); a = ap.parse_args()
X, M = load(a.data); S = chosen(M) if "m2" in a.data else np.unique(M["section"]); R = []
for s in S[a.start:][a.part::a.parts]:
    i = M["section"] == s; m = {k: v[i] for k, v in M.items()}; x = X[i]; n = np.asarray(x.sum(1)).ravel()
    Y = np.log1p(sps.diags((np.median(n) / n).astype(np.float32)) @ x).toarray(); Y = (Y - Y.mean(0)) / np.maximum(Y.std(0), 1e-4)
    j = cKDTree(m["xy"]).query(m["xy"], 16)[1][:, 1:]; W = sps.csr_matrix((np.full(j.size, 1 / 15, np.float32), j.ravel(), np.arange(0, j.size + 1, 15)), shape=(len(j),) * 2); H = W @ Y; H = (H - H.mean(0)) / np.maximum(H.std(0), 1e-4)
    for lam in (0.8, 1.0):
        B = np.hstack([np.sqrt(1 - lam) * Y, np.sqrt(lam) * H]).astype(np.float32); C = B.T @ B; F = B @ np.linalg.eigh(C)[1][:, ::-1][:, :20]; R += [dict(section=s, n=len(F), variant=f"banksy_like lam={lam}", **r) for r in score(F, m, 3)]
    pd.DataFrame(R).to_csv(a.out, sep="\t", index=False)
