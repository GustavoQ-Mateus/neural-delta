#!/bin/bash
set -euo pipefail
case_directory=$1
output=$2
cd "$case_directory"
last=$(ls -d processor0/[0-9]* | sed 's#.*/##' | sort -g | tail -1)
previous=$(ls -d processor0/[0-9]* | sed 's#.*/##' | sort -g | tail -2 | head -1)
sed -i 's/writeFormat     binary;/writeFormat     ascii;/' system/controlDict
mpirun --oversubscribe -np 6 foamFormatConvert -parallel -time "$previous,$last" > log.convert 2>&1
mpirun --oversubscribe -np 6 postProcess -parallel -func writeCellCentres -time "$last" > log.centres 2>&1
mpirun --oversubscribe -np 6 postProcess -parallel -func writeCellVolumes -time "$last" > log.volumes 2>&1
mpirun --oversubscribe -np 6 checkMesh -parallel -time "$last" \
  -writeFields '(nonOrthoAngle skewness cellAspectRatio)' > log.checkMeshFields 2>&1
rm -rf "$output"
for processor in 0 1 2 3 4 5; do
  mkdir -p "$output/p$processor"
  cp "processor$processor/$previous/U" "$output/p$processor/U_prev"
  cp "processor$processor/$last/U" "$output/p$processor/U_last"
  for field in C V nonOrthoAngle skewness cellAspectRatio; do
    cp "processor$processor/$last/$field" "$output/p$processor/$field"
  done
done
