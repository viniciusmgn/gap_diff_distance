#!/usr/bin/env python3
"""Headless runner for the upstream experiment scripts (upstream files are not modified).

usage: run_script.py SCRIPT.py --out DIR [--set name=value ...] [--fix-time-comparison]

* forces the matplotlib Agg backend (the scripts call matplotlib.use('Qt5Agg'))
  and turns plt.show() into savefig(DIR/figN.png);
* --set overrides a top-level parameter assignment (first line 'name = ...');
* UAIBot's sim.save(file_name=...) is redirected into DIR (HTML/three.js animation);
* after the script ends, its globals are pickled-light into DIR/results.json
  (selected lists/scalars) for run_demo.sh to evaluate.
"""
import argparse, json, os, re, sys, time
import numpy as np
import matplotlib
matplotlib.use("Agg")
matplotlib.use = lambda *a, **k: None          # neutralise matplotlib.use('Qt5Agg')
import matplotlib.pyplot as plt

ap = argparse.ArgumentParser()
ap.add_argument("script")
ap.add_argument("--out", required=True)
ap.add_argument("--set", action="append", default=[])
ap.add_argument("--fix-time-comparison", action="store_true")
args = ap.parse_args()
os.makedirs(args.out, exist_ok=True)

src = open(args.script).read()
for kv in args.set:
    name, val = kv.split("=", 1)
    src, n = re.subn(r"(?m)^%s\s*=.*$" % re.escape(name), "%s = %s" % (name, val), src, count=1)
    if n != 1:
        sys.exit("[run_script] parameter %s not found in %s" % (name, args.script))
    print("[run_script] override %s = %s" % (name, val))

if args.fix_time_comparison:
    # Upstream bug: the time of 'our' distance is measured but never appended to
    # time_ours (stats.mean([]) then raises). Append it, and record GAP iterations.
    old = ("no_iter_max = no_iter_max)\n        tf = time.process_time() - t0\n")
    assert old in src, "time_comparison.py layout changed"
    src = src.replace(old, "no_iter_max = no_iter_max)\n        tf = time.process_time() - t0; "
                      "time_ours.append(tf); _ITERS.append(len(hist_error)); _CONV.append(hist_error[-1] if len(hist_error) else 0.0)\n", 1)

_fig = [0]
def _show(*a, **k):
    for num in plt.get_fignums():
        _fig[0] += 1
        p = os.path.join(args.out, "fig%d.png" % _fig[0])
        plt.figure(num).savefig(p, dpi=120)
        print("[run_script] saved", p)
    plt.close("all")
plt.show = _show

import uaibot as ub
_orig_save = ub.Simulation.save
def _save(self, address=None, file_name="sim", *a, **k):
    print("[run_script] saving UAIBot animation to", os.path.join(args.out, file_name + ".html"))
    return _orig_save(self, args.out, file_name, *a, **k)
ub.Simulation.save = _save

# Instrumentation for paper_experiment.py: robot.task_function is called once per
# control step; record the task error norm and the true Euclidean (GJK) minimum
# distance robot<->obstacles and robot<->itself at that configuration.
_REC = {"hist_r": [], "hist_dmin_obs": [], "hist_dmin_auto": [], "hist_dgap_obs": []}
_orig_tf = ub.Robot.task_function
_orig_cd = ub.Robot.compute_dist
_orig_cda = ub.Robot.compute_dist_auto
_step_gap = []
def _cd(self, *a, **k):
    dr = _orig_cd(self, *a, **k)
    if k.get("h", 0) > 0 or k.get("eps", 0) > 0:
        _step_gap.append(float(np.min(dr.dist_vect)))
    return dr
def _tf(self, q=None, htm_tg=None, *a, **k):
    r, jac = _orig_tf(self, q=q, htm_tg=htm_tg, *a, **k)
    _REC["hist_r"].append(float(np.linalg.norm(r)))
    obs = g.get("obstacles", [])
    if obs:
        _REC["hist_dmin_obs"].append(min(float(np.min(_orig_cd(self, q=q, obj=o).dist_vect)) for o in obs))
        _REC["hist_dmin_auto"].append(float(np.min(_orig_cda(self, q=q).dist_vect)))
    _REC["hist_dgap_obs"].append(min(_step_gap) if _step_gap else None)
    _step_gap.clear()
    return r, jac
if os.path.basename(args.script) == "paper_experiment.py":
    ub.Robot.task_function = _tf
    ub.Robot.compute_dist = _cd

sys.path.insert(0, os.path.dirname(os.path.abspath(args.script)))
g = {"__name__": "__main__", "__file__": args.script, "_ITERS": [], "_CONV": []}
t0 = time.time()
exec(compile(src, args.script, "exec"), g)
wall = time.time() - t0

def conv(x):
    if isinstance(x, (np.matrix, np.ndarray)):
        return np.asarray(x).tolist()
    if isinstance(x, (list, tuple)):
        return [conv(v) for v in x]
    if isinstance(x, (np.floating, np.integer)):
        return x.item()
    return x

keep = {}
for k in ["hist_u", "hist_t", "hist_t_gjk", "hist_t_ours", "_ITERS", "_CONV", "time_taken",
          "no_failures", "no_total", "means", "stds", "mode", "h", "eps", "q", "hist_d", "hist_dmin_obs", "hist_dmin_auto",
          "hist_r", "hist_unfeasible"]:
    if k in g:
        keep[k] = conv(g[k])
keep.update(_REC)
keep["wall_s"] = wall
json.dump(keep, open(os.path.join(args.out, "results.json"), "w"))
print("[run_script] %s finished in %.1f s; results in %s" % (args.script, wall, args.out))
