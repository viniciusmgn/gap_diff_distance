#!/bin/bash
# Headless replication of all experiments of gap_diff_distance (CPU only).
#   default : upstream parameters for all three upstream scripts (+ both control modes),
#             arXiv convergence study with N=5000 pairs (paper: 50,000)
#   FULL=1  : arXiv convergence study with N=50000
# Output (figures, UAIBot HTML animations, results.json) in /out.
set -o pipefail
OUT=${OUT:-/out}; mkdir -p "$OUT"; cd /workspace
N_CONV=${N_CONV:-5000}; [ "${FULL:-0}" = 1 ] && N_CONV=50000
echo "[demo] uaibot $(pip show uaibot | awk '/^Version/{print $2}'), nproc=$(nproc), OMP_NUM_THREADS=$OMP_NUM_THREADS"
python3 -c "import uaibot as ub, inspect; assert 'eps' in inspect.signature(ub.Utils.compute_dist).parameters; import os; print('[demo] compute_dist(h, eps) available; C++ binding loaded:', os.environ.get('CPP_SO_FOUND'))" || exit 1
fail=0
run() { echo; echo "[demo] ===== $1"; shift; "$@" 2>&1 | grep -v '^Percent: ' || fail=1; }

run "paper_experiment.py, mode=1 (proposed GAP distance, h=0.1 eps=0.01)" \
    python3 /opt/demo/run_script.py paper_experiment.py --out $OUT/paper_experiment_gap --set mode=1
run "paper_experiment.py, mode=1 with converged GAP (no_iter_max=3000, tol=1e-6 instead of 300 / 2e-4)" \
    python3 /opt/demo/run_script.py paper_experiment.py --out $OUT/paper_experiment_gap_converged --set mode=1 --set no_iter_max=3000 --set tol=1e-6
run "paper_experiment.py, mode=0 (Euclidean baseline)" \
    python3 /opt/demo/run_script.py paper_experiment.py --out $OUT/paper_experiment_euclid --set mode=0
run "time_comparison.py (8 h values x 500 random box/cylinder pairs; upstream time_ours bug fixed in runner)" \
    python3 /opt/demo/run_script.py time_comparison.py --fix-time-comparison --out $OUT/time_comparison
run "scalability_sizes.py (5..100 faces x 50 pairs x 8 h values)" \
    python3 /opt/demo/run_script.py scalability_sizes.py --out $OUT/scalability
run "arXiv v1 Sec. IV-A convergence study (N=$N_CONV)" \
    python3 /opt/demo/arxiv_convergence.py $N_CONV $OUT/arxiv_convergence
[ $fail = 0 ] || { echo "[demo] RESULT: FAIL (a script crashed)"; exit 1; }
echo; echo "[demo] ===== evaluation"
python3 /opt/demo/evaluate.py "$OUT"
