# Replication image for "A Differentiable Distance Metric for Robotics Through
# Generalized Alternating Projection" (RA-L 2026), https://github.com/viniciusmgn/gap_diff_distance
#
# The paper's distance (Generalized Alternating Projection, h/eps parameters of
# compute_dist) is implemented in the UAIBot package; this repo only holds the
# experiment scripts. CPU-only, headless (matplotlib Agg; UAIBot animations saved as HTML).
#
# Build:
#   docker build -t osrr/viniciusmgn__gap_diff_distance:demo .
# Quick demo (default; ~5-10 min on 3 cores): reduced versions of all four experiments
#   docker run --rm --cpus=3 --user $(id -u):$(id -g) --name osrr_gapdist -v $PWD/out:/out osrr/viniciusmgn__gap_diff_distance:demo
# Full paper-size runs (much longer):
#   docker run --rm --cpus=3 --name osrr_gapdist -e FULL=1 -v $PWD/out:/out osrr/viniciusmgn__gap_diff_distance:demo
# Single upstream script, unmodified parameters (headless wrapper):
#   docker run --rm --cpus=3 -v $PWD/out:/out osrr/viniciusmgn__gap_diff_distance:demo \
#       python3 /opt/demo/run_script.py paper_experiment.py --out /out/pe
FROM python:3.12-slim-bookworm

ENV DEBIAN_FRONTEND=noninteractive PYTHONUNBUFFERED=1 MPLBACKEND=Agg \
    OMP_NUM_THREADS=3 MKL_NUM_THREADS=3 OPENBLAS_NUM_THREADS=3 \
    HOME=/tmp MPLCONFIGDIR=/tmp/mpl PIP_NO_CACHE_DIR=1

# uaibot 1.2.7 (2025-07-08) is the newest PyPI release (still latest at the repo's
# date 2025-12); its manylinux_2_34 wheel ships the C++ binding (uaibot_cpp_bind)
# that implements the differentiable distance (compute_dist(h=..., eps=...)).
RUN pip install --no-cache-dir uaibot==1.2.7 numpy==2.2.6 scipy==1.15.3 matplotlib==3.10.3

WORKDIR /workspace
COPY *.py /workspace/
COPY docker/ /opt/demo/
CMD ["bash", "/opt/demo/run_demo.sh"]
