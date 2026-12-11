#!/usr/bin/env python3
"""Re-run of the arXiv v1 'Experimental convergence time' study (Sec. IV-A, Fig. 3):
random pairs of convex polytopes with 10 half-spaces, true Euclidean distance >= 5 cm,
k-P2S with h = 0.1, eps = 0.01, GAP initialised with the GJK closest point (UAIBot's
default when p_a_init is None and h > 0), convergence when ||a[k+1]-a[k]|| < 1e-3.
Paper (i7 2.3 GHz): mean 0.21 ms (max 0.67 ms), mean 27.25 iterations (max 894).
usage: arxiv_convergence.py N OUTDIR
"""
import sys, os, json, time
import numpy as np
sys.path.insert(0, "/workspace")
import uaibot as ub
from utils_paper import generate_bounded_polytope

N = int(sys.argv[1]); out = sys.argv[2]; os.makedirs(out, exist_ok=True)
ts, its, fails, dists = [], [], 0, []
k = 0
while k < N:
    A, b = generate_bounded_polytope(n_halfspaces=10)
    o1 = ub.ConvexPolytope(A=A, b=b)
    A, b = generate_bounded_polytope(n_halfspaces=10)
    o2 = ub.ConvexPolytope(A=A, b=b)
    if o1.compute_dist(o2)[2] < 0.05:
        continue
    t0 = time.process_time()
    _, _, d, he = ub.Utils.compute_dist(o1, o2, h=0.1, eps=0.01, tol=1e-3, no_iter_max=2000)
    ts.append(1e3 * (time.process_time() - t0)); its.append(len(he)); dists.append(d)
    if len(he) >= 2000: fails += 1
    k += 1
    if k % max(1, N // 10) == 0:
        print("[arxiv_conv] %d/%d" % (k, N), flush=True)
res = dict(N=N, mean_ms=float(np.mean(ts)), max_ms=float(np.max(ts)), mean_iter=float(np.mean(its)),
           max_iter=int(np.max(its)), median_iter=float(np.median(its)), non_converged=fails)
json.dump(res, open(os.path.join(out, "results.json"), "w"))
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
fig, ax = plt.subplots(1, 2, figsize=(9, 3.5))
ax[0].hist(ts, bins=60); ax[0].set_xlabel("Time to complete (ms)")
ax[1].hist(its, bins=60); ax[1].set_xlabel("Number of iterations")
fig.tight_layout(); fig.savefig(os.path.join(out, "fig3_convergence.png"), dpi=120)
print("[arxiv_conv] RESULT N=%d mean %.3f ms (max %.3f ms), iterations mean %.2f (median %.0f, max %d), not converged %d"
      % (N, res["mean_ms"], res["max_ms"], res["mean_iter"], res["median_iter"], res["max_iter"], fails))
