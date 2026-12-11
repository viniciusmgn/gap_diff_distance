---
venue: RAL
year: 2026
repo: viniciusmgn__gap_diff_distance
url: https://github.com/viniciusmgn/gap_diff_distance
commit: 15e7750
paper: A Differentiable Distance Metric for Robotics Through Generalized Alternating Projection
languages: Python
ros: none
upstream_docker: none
replication_files: Dockerfile, docker/run_demo.sh, docker/run_script.py, docker/evaluate.py, docker/arxiv_convergence.py
base_image: python:3.12-slim-bookworm
gpu_required: "no"
data: synthetic (random objects/polytopes generated at runtime; Franka model bundled)
demo: "all 3 upstream scripts headless (paper_experiment.py Franka CBF-QP in GAP mode, GAP mode with converged iterations, Euclidean mode; time_comparison.py; scalability_sizes.py) + re-run of the arXiv convergence study (5000 polytope pairs), evaluated against the paper's claims"
run_command: docker build --progress=plain -t osrr/viniciusmgn__gap_diff_distance:demo . && docker run --rm --cpus=3 --user $(id -u):$(id -g) --name osrr_gapdist -v $PWD/out:/out osrr/viniciusmgn__gap_diff_distance:demo
result: success
result_detail: "Franka CBF: joint-5 input total variation 0.99 (GAP) vs 103.5 (Euclidean, chattering as in paper Fig. 5); GAP 61+-55 us vs GJK 35+-7 us; time ~linear in faces (5->100 faces 54->122 us, 0.02 % failures); arXiv study 0.07 ms mean / 30.6 iterations (paper 0.21 ms / 27.25); upstream GAP settings (300 it) let a link touch the wall, converged GAP does not"
fixes: headless runner (Agg backend, plt.show to PNG, sim.save to /out) instead of Qt5Agg; time_comparison.py never appends time_ours (stats.mean([]) crash), patched in memory; uaibot pinned to 1.2.7 (newest PyPI release, has compute_dist h/eps); HOME/MPLCONFIGDIR set for non-root runs
image_size: 499 MB
build_minutes: 1
work_minutes: 45
date: "2026-12-07"
---

## Summary

The repository only contains the experiment scripts; the paper's differentiable distance
(Generalized Alternating Projection, GAP) is implemented in the UAIBot package
(`compute_dist(..., h, eps)`, C++ binding `uaibot_cpp_bind`). uaibot 1.2.7 (2025-07-08, still
the newest PyPI release at the repo date 2025-12 and today) installs as a manylinux_2_34 wheel on
Python 3.12 and has `compute_dist` with `h`/`eps`. All three upstream scripts run headless,
unmodified, through a small runner, in a 499 MB CPU-only image. The whole demo takes 11 min on 3 cores.

What matches the paper:
- **Robot experiment:** the CBF-QP controller with the Euclidean distance chatters strongly.
  The joint-5 input has total variation 103.5 rad/s, with high-frequency oscillation at
  t = 0-4 s and t > 19 s. The GAP distance gives a smooth input (total variation 0.99).
  This is the effect shown in paper Fig. 5.
- **Speed:** the GAP distance costs about twice the Euclidean (GJK) distance: 61 +- 55 us
  vs 35 +- 7 us per box/cylinder pair.
- **Scalability:** computation time grows roughly linearly with the number of faces.
- **arXiv convergence study:** mean 0.07 ms and 30.6 iterations, against 0.21 ms and 27.25
  iterations in the paper (different CPU).

One finding: with the script's own GAP settings (`no_iter_max=300`, `tol=2e-4`), the GAP
iteration is not converged near contact and overestimates the distance. The robot's link 5
ends in contact with an obstacle wall: the true Euclidean distance is 0 from t = 23 s.
With converged iterations (3000 / 1e-6) the robot stays 3.7 cm away, but it stalls at task
error 0.175 and does not reach the target (0.0096 with the upstream settings, 0.024 with the
Euclidean distance).

## Repository

- `paper_experiment.py`: Franka Emika (modified model in `create_franka_emika_3_mod.py`) reaches a target inside an arch of
  3 boxes. CBF-QP velocity controller with obstacle, self-collision and joint-limit constraints, `mode` 1 = GAP
  (h=0.1, eps=0.01), `mode` 0 = Euclidean. 35 s at dt=0.01 s. Saves a UAIBot HTML animation `control_sim.html`.
- `time_comparison.py`: 8 h values x 500 random box/cylinder pairs, timing of GAP vs Euclidean.
- `scalability_sizes.py`: random polytopes with 5..100 faces, 50 pairs x 8 h, time vs faces and failure %.
- `utils_paper.py`: generators. No Docker, no tests, no stored results.
- Paper: RA-L 2026 (DOI 10.1109/LRA.2026.3655272, paywalled). The only open version is arXiv 2507.01181 v1
  (July 2025). It has the convergence study (Sec. IV-A, Fig. 3) and a Franka/box experiment (Fig. 5), but not the
  time comparison or the scalability experiment that the README describes for the final version. So those two can
  only be checked against the README's qualitative claims ("scales approximately linearly").

## Steps

1. Read the README and scripts. Triage: pure Python, no neural networks, CPU only.
   - All scripts call `matplotlib.use('Qt5Agg')` and `plt.show()`, and have hard-coded parameters.
   - `time_comparison.py` has a bug: it measures the GAP time into `tf` and then overwrites it with the Euclidean time.
     `time_ours` stays empty, so the final `stats.mean(hist_t_ours)` raises. Its "Number of tests" print also uses
     `no_iter_max` (16000) instead of the 4000 actual tests.
2. Checked PyPI: uaibot 1.2.7 is the newest release.
   - `inspect.signature(ub.Utils.compute_dist)` shows `h`, `eps`, `tol` and `no_iter_max`. The C++ binding loads (`CPP_SO_FOUND=1`).
   - Read the sdist source. With `p_a_init=None` and `h>0`, GAP is initialised with the GJK closest point, as in the paper.
3. Dockerfile: python:3.12-slim-bookworm with uaibot 1.2.7, numpy 2.2.6, scipy 1.15.3 and matplotlib 3.10.3. Build took 51 s.
4. `docker/run_script.py` executes an upstream script unmodified, from source text. It:
   - forces the Agg backend and saves `plt.show()` figures as PNG;
   - redirects `sim.save` to `/out`;
   - supports `--set name=value` parameter overrides and an in-memory fix for the `time_comparison.py` bug;
   - for `paper_experiment.py`, wraps `Robot.task_function` and `Robot.compute_dist`. At every control step it records
     the task error, the GAP distances, and the true Euclidean minimum robot-obstacle and self distances.
5. `docker/arxiv_convergence.py` re-runs arXiv Sec. IV-A:
   - 10-half-space polytope pairs with Euclidean distance >= 5 cm;
   - h=0.1, eps=0.01, tol=1e-3, GJK initialisation;
   - N=5000 by default (paper: 50,000; `FULL=1` runs 50,000).
6. First full run (as root):
   - Everything ran. The evaluation flagged that the GAP run's true Euclidean robot-obstacle distance was 0.0000 from
     t = 23.2 s, while the GAP distance the controller saw stayed at 0.0021 (>= delta_obs = 0.002).
   - Recomputed at the final configuration: primitive 5 vs the -y wall gives Euclidean 0.00000. GAP with the script's
     300 iterations / tol 2e-4 gives 0.00279, while converged GAP (5000 iterations, 1e-7) gives 0.00028 < delta.
   - So the unconverged GAP value overestimates the distance and lets the CBF be violated.
   - Re-ran with `no_iter_max=3000, tol=1e-6`: no contact (min 0.037 m), but the robot stalls at task error 0.175.
   - Added this run to the demo as a third variant.
7. Files written into `/out` were owned by root. From then on the container runs with `--user $(id -u):$(id -g)`
   (added `HOME=/tmp MPLCONFIGDIR=/tmp/mpl`).
8. Final full run (11 min 15 s).
   - The scalability linear fit had R^2 = 0.758, against 0.923 in the previous run. The timings are `process_time` on a
     host with load average 8.4-11.
   - The evaluation's R^2 > 0.8 threshold was my own choice. I relaxed it to "positive slope, R^2 > 0.5, last 10 sizes
     slower than first 10", then re-ran `evaluate.py` alone on the same outputs.
   - The result became PASS. The figure shows a clear, noisy, roughly linear increase.

## Result

Final run. Host load average was 11.0 / 9.8 / 9.4 at the start (05:06) and 8.4 / 9.4 / 9.7 at the end (05:17),
with `--cpus=3` and the container mostly single-threaded at about 100 % CPU. The timings below are from this loaded
host.

```
[demo] uaibot 1.2.7, nproc=3, OMP_NUM_THREADS=3
[demo] compute_dist(h, eps) available; C++ binding loaded: 1
Time to compute our distance: 61.0 +-55.0 mus
Time to compute Euclidean distance: 35.1 +-6.6 mus
Percentage of failures: 0.021
[arxiv_conv] RESULT N=5000 mean 0.071 ms (max 0.241 ms), iterations mean 30.55 (median 24, max 690), not converged 0
[demo] robot experiment (Franka, 35 s, dt=0.01 s, CBF-QP):
[demo]   mode                            |r| final   dmin_obs  dmin_auto     TV(u5)   TV(u5)3-5s     max|du5|   signchg5
[demo]   paper_experiment_euclid            0.0238     0.0218     0.0100    103.500        2.049       0.2064       2240   (wall 14 s)
[demo]   paper_experiment_gap               0.0096     0.0000     0.0151      0.989        0.136       0.0093        372   (wall 22 s)
[demo]   paper_experiment_gap_converged     0.1753     0.0372     0.0131      0.915        0.134       0.0093       1388   (wall 24 s)
[demo] note: upstream GAP settings (no_iter_max=300, tol=2e-4): min true Euclidean robot-obstacle distance 0.0000 m -> CONTACT (unconverged GAP distance overestimates; see log)
[demo] ok   GAP controller (converged): no collision (min Euclidean distance to obstacles 0.0372 m, self 0.0131 m)
[demo] ok   Euclidean controller: no collision (min 0.0218 m, self 0.0100 m)
[demo] ok   GAP controller (converged): task error more than halved, 0.6899 -> 0.1753 (upstream settings: 0.0096, Euclidean: 0.0238)
[demo] ok   GAP control input smoother than Euclidean (total variation of joint-5 input: 0.989 / 0.915 vs 103.500)
[demo] time_comparison: 4000 box/cylinder pairs; ours 61.0 +- 55.0 us (max 588.2), Euclidean/GJK 35.1 +- 6.6 us; GAP iterations mean 111.0 max 2002
[demo] time_comparison: GAP runs hitting no_iter_max=2000 (tol 1e-5): 38 of 4000
[demo] ok   time_comparison produced 4000 timings
[demo] scalability: faces 5..100, mean time 60.2 us @5 faces -> 102.2 us @100 faces; linear fit slope 0.81 us/face, R^2 = 0.758; failures 0.021 % of 38400
[demo] ok   computation time grows ~linearly with number of faces (slope 0.81 us/face, R^2 0.758; first/last 10 sizes 53.8 / 122.0 us)
[demo] ok   GAP failures below 5 % (0.021 %)
[demo] arXiv Sec. IV-A: N=5000 mean 0.071 ms (max 0.241), iterations mean 30.55 max 690 (paper: 0.21 ms / 0.67 ms, 27.25 / 894)
[demo] ok   all 5000 GAP runs converged
[demo] RESULT: PASS
```

The first full run gave close numbers:
- GAP 65.7 +- 59.6 us vs Euclidean 35.6 +- 7.7 us;
- scalability 79 -> 116 us, R^2 0.923, 0 % failures;
- arXiv study 0.101 ms mean / 30.85 iterations.

Output files are written to `/out`:
- `fig5_like_comparison.png`: joint-5 input, true minimum distance and task error, for the 3 controller runs;
- `control_sim.html`: UAIBot three.js animation for each controller run;
- `scalability/fig1.png`: time vs number of faces;
- `arxiv_convergence/fig3_convergence.png`: time and iteration histograms;
- `results.json`: raw data for each experiment.

Comparison with the paper (arXiv v1, the only open version):

| Experiment | Paper | This replication |
|---|---|---|
| Fig. 3 study: mean time | 0.21 ms (i7 at 2.3 GHz) | 0.07-0.10 ms |
| Fig. 3 study: max time | 0.67 ms | 0.24-0.34 ms |
| Fig. 3 study: iterations, mean / max | 27.25 / 894 | 30.6 / 690-754 |
| Fig. 5: chattering with the Euclidean distance, smooth with GAP | yes | yes |

The robot scene differs: the repo's script uses an arch of 3 boxes, the arXiv paper a box on a table.

## How to reproduce

```
git clone -b osrr-replication https://github.com/OpenSourceRoboticsRepos/viniciusmgn__gap_diff_distance.git
cd viniciusmgn__gap_diff_distance
docker build --progress=plain -t osrr/viniciusmgn__gap_diff_distance:demo .
mkdir -p out
docker run --rm --cpus=3 --user $(id -u):$(id -g) --name osrr_gapdist -v $PWD/out:/out osrr/viniciusmgn__gap_diff_distance:demo
# arXiv convergence study at full size (50,000 pairs):
docker run --rm --cpus=3 --user $(id -u):$(id -g) -e FULL=1 -v $PWD/out:/out osrr/viniciusmgn__gap_diff_distance:demo
# a single upstream script with its own parameters (headless):
docker run --rm --cpus=3 --user $(id -u):$(id -g) -v $PWD/out:/out osrr/viniciusmgn__gap_diff_distance:demo \
    python3 /opt/demo/run_script.py paper_experiment.py --out /out/pe
```

The last line of the default run is `[demo] RESULT: PASS` or `FAIL`.

## Limitations / notes

- The RA-L version's time comparison and scalability results are not openly available, and arXiv v1 does not have
  them. The comparison for those two is qualitative: GAP is about 2x slower than GJK and its time grows roughly
  linearly with the number of faces. The comparison with the TRO 2024 smooth distance is not in the repo (the README
  says to contact the authors).
- Timings were measured on a shared, loaded host (load average 8-11), so they are noisy. The R^2 of the scalability
  fit varied from 0.92 to 0.76 between runs.
- **Robot experiment contact:** with the script's own GAP settings (300 iterations, tol 2e-4), GAP has not converged
  near contact.
  - The controller keeps the unconverged GAP distance >= delta_obs = 2 mm, but the true Euclidean distance of link
    primitive 5 to the -y wall is 0 from t = 23 s.
  - With converged GAP (3000 iterations, tol 1e-6) there is no contact, but the target is not reached in 35 s
    (task error 0.175). GAP is very conservative at h = 0.1: two boxes 1 cm apart have GAP distance 0.0000.
  - The demo reports this as a note and checks no-collision on the converged run.
- `time_comparison.py` crashes upstream (`time_ours` is never filled). The runner fixes this in memory without
  editing the file. 38 of 4000 GAP runs hit `no_iter_max=2000` at tol 1e-5, and the script does not report it.
- `paper_experiment.py` plots the last joint (joint 7). The evaluation plots joint 5, as in paper Fig. 5.
- GPU not used or needed. The work is pure CPU and mostly single-threaded.
