#!/usr/bin/env python3
"""FROZEN version-2 confirmation on animal 3 (never inspected before this file was committed).

v2 = log-normalise, z-score genes, 20 between-neighbour axes, ONE 16-step random-walk mean, no
centre block, GMM. v2_micro = same features, GMM fitted on k-means micro-clusters (M=min(4000,n//20)).
Sections: 8, evenly spaced over sections with >=8,000 cells and >=5 CCF divisions of >=0.5%
(the division rule removes the 2-3-region sections that made animal 2 scores erratic).
H1 v2 vs official CellCharter (scVI10|ring3+self): median dARI_div >= +0.03, wins >= 7/8, median dNMI_sub >= 0
H2 v2 vs BANKSY-style lam=0.8: median dNMI_sub >= +0.02, wins >= 7/8, median dARI_div >= -0.02
H3 v2_micro vs v2: median dARI_div >= -0.02 and median dNMI_sub >= -0.02
Cost: features of the 8 sections >= 10x faster (CPU) than scVI training (GPU) on them.
Secondary: scVI10|16, zPCA20|16, v1 (spatial20|2,8,32). Medians over 3 GMM seeds per section."""
import sys; sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent.parent / "efficiency_route"))
from screen3 import *
from scipy.spatial import cKDTree
from sklearn.cluster import MiniBatchKMeans
from prescreen_gmm_kscan import moments, squashed_em


def chosen(M):
    S = []
    for s in np.unique(M["section"]):
        d = M["division"][M["section"] == s]; e = d[~bad(d) & (d != "nan")]
        if len(d) >= 8000 and (np.unique(e, return_counts=True)[1] >= 0.005 * len(e)).sum() >= 5: S.append(s)
    return np.array(S)[np.linspace(0, len(S) - 1, 8).round().astype(int)]


def banksy_like(x, xy, lam=0.8):
    n = np.asarray(x.sum(1)).ravel(); Y = np.log1p(sps.diags((np.median(n) / n).astype(np.float32)) @ x).toarray().astype(np.float32); Y -= Y.mean(0); Y /= np.maximum(Y.std(0), 1e-4)
    j = cKDTree(xy).query(xy, 16)[1][:, 1:]; W = sps.csr_matrix((np.full(j.size, 1 / 15, np.float32), j.ravel(), np.arange(0, j.size + 1, 15)), shape=(len(j),) * 2); H = W @ Y; H -= H.mean(0); H /= np.maximum(H.std(0), 1e-4)
    B = np.hstack([np.sqrt(1 - lam) * Y, np.sqrt(lam) * H]).astype(np.float32); return B @ np.linalg.eigh(B.T @ B)[1][:, ::-1][:, :20]


def micro(F, k, seeds):
    M = min(4000, len(F) // 20); mo = moments(F.astype(np.float64), np.unique(MiniBatchKMeans(M, n_init=1, max_iter=10, batch_size=8192, random_state=0).fit_predict(F), return_inverse=True)[1]); return [squashed_em(*mo, k, s).predict(F.astype(np.float64)) for s in range(seeds)]


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--data"); ap.add_argument("--scvi", default=""); ap.add_argument("--out"); ap.add_argument("--list", action="store_true"); a = ap.parse_args()
    X, M = load(a.data); S = chosen(M)
    if a.list: print(",".join(S)); raise SystemExit
    keep = np.isin(M["section"], S); X = X[keep]; M = {k: v[keep] for k, v in M.items()}; Zs = np.load(a.scvi)["z"]; assert len(Zs) == X.shape[0]; R = []
    for s in S:
        i = M["section"] == s; m = {k: v[i] for k, v in M.items()}; x = X[i]; q = Zs[i]; t = time.perf_counter(); A = graph(m["xy"], m["section"]); z = embed(x, A, "logz", 20); F = pyramid(z, A, (16,))[0]; prep = time.perf_counter() - t
        t = time.perf_counter(); B = banksy_like(x, m["xy"]); tb = time.perf_counter() - t
        V = {"v2": F, "scVI10|ring3+self": np.hstack([q] + pool(q, rings(A, 3))), "banksy_like": B, "scVI10|16": pyramid(q, A, (16,))[0], "zPCA20|16": pyramid(zpca(x, 20), A, (16,))[0], "v1": np.hstack(pyramid(z, A, (2, 8, 32)))}
        for k, f in V.items(): R += [dict(section=s, n=x.shape[0], variant=k, prep_s={"v2": prep, "banksy_like": tb}.get(k, np.nan), **r) for r in score(f, m, 3)]
        d, u = m["division"], m["substructure"]; ok, oks = ~bad(d) & (d != "nan"), ~bad(u) & (u != "nan"); K = R[-1]["K"]
        for g, (p, w) in enumerate(zip(micro(F, K, 3), micro(F, 25, 3))): R.append(dict(section=s, n=x.shape[0], variant="v2_micro", seed=g, K=K, ari_div=ari(d[ok], p[ok]), nmi_div=nmi(d[ok], p[ok]), nmi_sub25=nmi(u[oks], w[oks])))
        pd.DataFrame(R).to_csv(a.out, sep="\t", index=False); print(s, flush=True)
