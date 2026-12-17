#!/usr/bin/bash
# The unmodified NVIDIA installer displays its own license. Never run as root.
set -euo pipefail
[[ $EUID != 0 ]]
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
cd "$tmp"
curl -q --proto '=https' -fsSL --retry 2 --max-time 300 -o physx.exe \
    https://us.download.nvidia.com/Windows/9.26.0703/PhysX_9.26.0703_SystemSoftware.exe
echo '84b606d047b350b050b55e10993039c9fb0d3f8a2d01d3519872e80c1da109f8  physx.exe' | sha256sum -c -
7z x -y physx.exe >/dev/null
wine ./setup.exe -noreboot
wine reg query 'HKLM\Software\NVIDIA Corporation\PhysX_SystemSoftware' \
    /v 'PhysX (GPU) Version' /reg:32 | grep -F '9.26.0703'
test -s "${WINEPREFIX:-$HOME/.wine}/drive_c/Program Files (x86)/NVIDIA Corporation/PhysX/Common/PhysXLoader64.dll"
test -s "${WINEPREFIX:-$HOME/.wine}/drive_c/Program Files (x86)/NVIDIA Corporation/PhysX/Common/PhysXLoader.dll"
