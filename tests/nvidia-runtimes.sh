#!/usr/bin/bash
# Run after choosing both runtime downloads, outside a benchmark session.
set -euo pipefail
[[ $EUID != 0 && -d /sys/module/nvidia ]]
export WINEPREFIX=${WINEPREFIX:-$HOME/.wine} WINEDEBUG=-all
test -f "$WINEPREFIX/system.reg"
python3 - <<'PY'
from ctypes import CDLL, byref, c_int, c_void_p, c_size_t

lib = CDLL("libcudart.so.13")
def check(call, *args):
    status = getattr(lib, call)(*args)
    if status:
        raise SystemExit(f"{call} returned CUDA error {status}")

version, devices, buf = c_int(), c_int(), c_void_p()
check("cudaRuntimeGetVersion", byref(version))
check("cudaGetDeviceCount", byref(devices))
if version.value < 13050 or devices.value < 1:
    raise SystemExit("Expected CUDA 13.5 or newer and at least one device")
check("cudaMalloc", byref(buf), c_size_t(4096))
check("cudaFree", buf)
print(f"CUDA runtime {version.value} allocated and freed GPU memory")
PY
wine reg query 'HKLM\Software\NVIDIA Corporation\PhysX_SystemSoftware' \
    /v 'PhysX (GPU) Version' /reg:32 | grep -F '9.26.0703'
common="$WINEPREFIX/drive_c/Program Files (x86)/NVIDIA Corporation/PhysX/Common"
for dll in PhysXLoader.dll PhysXLoader64.dll; do
    test -s "$common/$dll"
done
echo "Both PhysX loaders are installed"
