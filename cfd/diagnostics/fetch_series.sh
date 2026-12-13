#!/bin/bash
set -euo pipefail
volume=$1
run=$2
destination=$3
mkdir -p "$destination/postProcessing/forces" "$destination/postProcessing/residuals"
MSYS_NO_PATHCONV=1 docker run --rm -v "$volume:/work" -v "$destination:/out" --entrypoint sh neural-delta-cfd -c \
  "cp /work/$run/postProcessing/forces/0/coefficient.dat /out/postProcessing/forces/ \
  && cp /work/$run/postProcessing/residuals/0/solverInfo.dat /out/postProcessing/residuals/"
