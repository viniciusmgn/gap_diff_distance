#!/usr/bin/env python3
"""Summarise the outputs of run_demo.sh and print [demo] RESULT: PASS|FAIL."""
import json, os, sys
import numpy as np
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt

out = sys.argv[1]
L = lambda d: json.load(open(os.path.join(out, d, "results.json")))
ok = True
def check(cond, msg):
    global ok
    print("[demo] %-4s %s" % ("ok" if cond else "FAIL", msg)); ok &= bool(cond)

# --- robot experiment: proposed distance vs Euclidean ---
fig, ax = plt.subplots(3, 1, figsize=(8, 9), sharex=True)
rows = {}
for tag, lab in [("paper_experiment_euclid", "Euclidean (mode 0)"), ("paper_experiment_gap", "proposed GAP (mode 1, upstream 300 it / tol 2e-4)"),
                 ("paper_experiment_gap_converged", "proposed GAP (mode 1, 3000 it / tol 1e-6)")]:
    d = L(tag)
    t = np.array(d["hist_t"]); U = np.array(d["hist_u"])[:, :, 0]      # steps x 7
    dU = np.diff(U, axis=0)
    w = (t[1:] >= 3) & (t[1:] <= 5)
    j5 = 4
    rows[tag] = dict(
        r0=d["hist_r"][0], r_final=d["hist_r"][-1], dmin_obs=min(d["hist_dmin_obs"]), dmin_auto=min(d["hist_dmin_auto"]),
        tv_j5=float(np.abs(dU[:, j5]).sum()), tv_j5_3to5=float(np.abs(dU[w, j5]).sum()),
        maxjump_j5=float(np.abs(dU[:, j5]).max()), tv_all=float(np.abs(dU).sum()),
        sign_changes_j5=int(np.sum(np.diff(np.sign(dU[:, j5])) != 0)), wall=d["wall_s"], steps=len(t))
    ax[0].plot(t, U[:, j5], label=lab); ax[1].plot(t, d["hist_dmin_obs"], label=lab); ax[2].plot(t, d["hist_r"], label=lab)
ax[0].set_ylabel("u joint 5 (rad/s)"); ax[1].set_ylabel("min Euclid. dist\nrobot-obstacles (m)"); ax[2].set_ylabel("||task error||")
ax[2].set_xlabel("time (s)"); ax[0].legend(); fig.tight_layout(); fig.savefig(os.path.join(out, "fig5_like_comparison.png"), dpi=120)

print("[demo] robot experiment (Franka, 35 s, dt=0.01 s, CBF-QP):")
print("[demo]   %-30s %10s %10s %10s %10s %12s %12s %10s" % ("mode", "|r| final", "dmin_obs", "dmin_auto", "TV(u5)", "TV(u5)3-5s", "max|du5|", "signchg5"))
for tag, r in rows.items():
    print("[demo]   %-30s %10.4f %10.4f %10.4f %10.3f %12.3f %12.4f %10d   (wall %.0f s)" % (
        tag, r["r_final"], r["dmin_obs"], r["dmin_auto"], r["tv_j5"], r["tv_j5_3to5"], r["maxjump_j5"], r["sign_changes_j5"], r["wall"]))
g, e, c = rows["paper_experiment_gap"], rows["paper_experiment_euclid"], rows["paper_experiment_gap_converged"]
print("[demo] note: upstream GAP settings (no_iter_max=300, tol=2e-4): min true Euclidean robot-obstacle distance %.4f m%s"
      % (g["dmin_obs"], " -> CONTACT (unconverged GAP distance overestimates; see log)" if g["dmin_obs"] <= 1e-6 else ""))
check(c["dmin_obs"] > 0 and c["dmin_auto"] > 0, "GAP controller (converged): no collision (min Euclidean distance to obstacles %.4f m, self %.4f m)" % (c["dmin_obs"], c["dmin_auto"]))
check(e["dmin_obs"] > 0 and e["dmin_auto"] > 0, "Euclidean controller: no collision (min %.4f m, self %.4f m)" % (e["dmin_obs"], e["dmin_auto"]))
check(c["r_final"] < 0.5 * c["r0"], "GAP controller (converged): task error more than halved, %.4f -> %.4f (upstream settings: %.4f, Euclidean: %.4f)" % (c["r0"], c["r_final"], g["r_final"], e["r_final"]))
check(g["tv_j5"] < e["tv_j5"] and c["tv_j5"] < e["tv_j5"], "GAP control input smoother than Euclidean (total variation of joint-5 input: %.3f / %.3f vs %.3f)" % (g["tv_j5"], c["tv_j5"], e["tv_j5"]))

# --- time comparison ---
d = L("time_comparison")
to, tg = np.array(d["hist_t_ours"]), np.array(d["hist_t_gjk"])
print("[demo] time_comparison: %d box/cylinder pairs; ours %.1f +- %.1f us (max %.1f), Euclidean/GJK %.1f +- %.1f us; GAP iterations mean %.1f max %d"
      % (len(to), to.mean(), to.std(ddof=1), to.max(), tg.mean(), tg.std(ddof=1), np.mean(d["_ITERS"]), max(d["_ITERS"])))
print("[demo] time_comparison: GAP runs hitting no_iter_max=2000 (tol 1e-5): %d of %d" % (sum(i > 2000 for i in d["_ITERS"]), len(d["_ITERS"])))
check(len(to) == 4000 and np.isfinite(to).all(), "time_comparison produced 4000 timings")

# --- scalability ---
d = L("scalability")
n = np.arange(5, 5 + len(d["means"])); m = np.array(d["means"])
c = np.polyfit(n, m, 1); r2 = 1 - np.sum((m - np.polyval(c, n)) ** 2) / np.sum((m - m.mean()) ** 2)
fail_pct = 100 * d["no_failures"] / d["no_total"]
print("[demo] scalability: faces 5..%d, mean time %.1f us @5 faces -> %.1f us @%d faces; linear fit slope %.2f us/face, R^2 = %.3f; failures %.3f %% of %d"
      % (n[-1], m[0], m[-1], n[-1], c[0], r2, fail_pct, d["no_total"]))
# timings are process_time on a shared host: allow noise, require an increasing, roughly linear trend
check(c[0] > 0 and r2 > 0.5 and m[-10:].mean() > m[:10].mean(),
      "computation time grows ~linearly with number of faces (slope %.2f us/face, R^2 %.3f; first/last 10 sizes %.1f / %.1f us)"
      % (c[0], r2, m[:10].mean(), m[-10:].mean()))
check(fail_pct < 5, "GAP failures below 5 %% (%.3f %%)" % fail_pct)

# --- arXiv convergence ---
d = L("arxiv_convergence")
print("[demo] arXiv Sec. IV-A: N=%d mean %.3f ms (max %.3f), iterations mean %.2f max %d (paper: 0.21 ms / 0.67 ms, 27.25 / 894)"
      % (d["N"], d["mean_ms"], d["max_ms"], d["mean_iter"], d["max_iter"]))
check(d["non_converged"] == 0, "all %d GAP runs converged" % d["N"])

print("[demo] RESULT: %s" % ("PASS" if ok else "FAIL"))
sys.exit(0 if ok else 1)
