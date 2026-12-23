#!/usr/bin/env bash
# Prepares a clean Ubuntu 24.04 (noble, amd64) machine for the CFD track: OpenFOAM 12 (openfoam.org) and a Python venv.
# Use:  bash engineering/validation/cfd/setup.sh && . ~/cfdvenv/bin/activate
set -euo pipefail
SUDO=""; [ "$(id -u)" -eq 0 ] || SUDO="sudo"
export DEBIAN_FRONTEND=noninteractive
DEB=openfoam12_20250206_amd64.deb
if [ ! -f /opt/openfoam12/etc/bashrc ]; then
    $SUDO apt-get install -y --no-install-recommends curl ca-certificates gnupg
    curl -fsSL https://dl.openfoam.org/gpg.key | $SUDO tee /etc/apt/trusted.gpg.d/openfoam.asc >/dev/null
    echo "deb https://dl.openfoam.org/ubuntu noble main" | $SUDO tee /etc/apt/sources.list.d/openfoam.list >/dev/null
    $SUDO apt-get update -y
    # The mirror redirects to plain http, which apt refuses. Fetch over https; apt then checks the hash against the signed index.
    $SUDO curl -fL --retry 3 -o "/var/cache/apt/archives/$DEB" \
        "https://downloads.sourceforge.net/project/foam/foam/ubuntu/dists/noble/main/binary-amd64/$DEB"
    $SUDO apt-get install -y --no-install-recommends openfoam12
fi
$SUDO apt-get install -y --no-install-recommends openmpi-bin python3-venv python3-pip
VENV="${CFD_VENV:-$HOME/cfdvenv}"
[ -x "$VENV/bin/pip" ] || python3 -m venv "$VENV"
"$VENV/bin/pip" install --quiet numpy scipy pyyaml shapely matplotlib
bash -c 'source /opt/openfoam12/etc/bashrc; command -v foamRun snappyHexMesh mpirun'
"$VENV/bin/python" "$(dirname "$0")/geom.py"
echo "ready: . $VENV/bin/activate; cores: $(nproc)"
