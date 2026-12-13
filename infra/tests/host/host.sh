set -e
cp /host/bin/* /usr/local/bin/
chmod +x /usr/local/bin/aws /usr/local/bin/docker /usr/local/bin/shutdown /usr/local/bin/dnf /usr/local/bin/systemctl /usr/local/bin/curl /usr/local/bin/sleep
mkdir -p /opt/nd/input /opt/nd/source
binaries=$(dirname "$(find /usr/lib/openfoam -name checkMesh -type f | head -1)")
if [ -n "${ND_TEST_FAIL_CHECKMESH:-}" ]; then
  mv "$binaries/checkMesh" "$binaries/checkMesh.real"
  cat > "$binaries/checkMesh" <<'WRAPPER'
#!/bin/sh
"$(dirname "$0")/checkMesh.real" "$@"
echo "    ***Max skewness = 99, 2 highly skew faces detected which may impair the quality of the results"
echo "Failed 1 mesh checks."
WRAPPER
  chmod +x "$binaries/checkMesh"
fi
if [ -n "${ND_TEST_SOLVER_SECONDS:-}" ]; then
  mv "$binaries/simpleFoam" "$binaries/simpleFoam.real"
  cat > "$binaries/simpleFoam" <<WRAPPER
#!/bin/sh
exec timeout -s KILL $ND_TEST_SOLVER_SECONDS "\$(dirname "\$0")/simpleFoam.real" "\$@"
WRAPPER
  chmod +x "$binaries/simpleFoam"
fi
exec bash /host/run-jobs.sh
