#!/usr/bin/bash
# Mandatory preflight for sysVoid images. Never load drivers or modify host sysfs.
set -euo pipefail
cd "$(dirname "$0")/.."
if (( EUID == 0 )); then
    user=${SUDO_USER:-nobody}
    [[ $user != root ]] || user=nobody
    exec runuser -u "$user" -- env -u SUDO_USER bash tests/hardware-compatibility.sh
fi
export LC_ALL=C.UTF-8
unset PYTHONOPTIMIZE WINEPREFIX WINEARCH VKD3D_CONFIG VKD3D_FILTER_DEVICE_NAME
temp=$(mktemp -d)
trap 'rm -rf -- "$temp"' EXIT
export HOME=$temp XDG_RUNTIME_DIR=$temp
for script in scripts/install-nvidia.sh scripts/nvidia/*.sh scripts/{stage-desktop,desktop-install}.sh; do
    bash -n "$script"
done
python3 -IB tests/pci-reset.py
bash tests/nvidia-fallback.sh
python3 -IB tests/wine-renderer.py
python3 -IB tests/desktop.py
bash tests/storage-dispatcher.sh
python3 -IB tests/wine-edid.py
python3 -IB tests/wallpaper.py
echo 'PASS: sysVoid hardware compatibility preflight'
