#!/usr/bin/bash
# Set up NGX in one Wine prefix. Do not replace game-managed libraries.
set -euo pipefail
[[ $EUID != 0 && -d /sys/module/nvidia ]]
export WINEPREFIX=${WINEPREFIX:-$HOME/.wine}
[[ $WINEPREFIX = /* ]]
test -e "$WINEPREFIX/system.reg" || wine wineboot.exe -i
exec 9>"$WINEPREFIX/.sysvoid-d3d.lock"
flock 9
cd "$WINEPREFIX/drive_c/windows"
for src in /usr/share/sysvoid/d3d/{nvapi,nvapi64}.dll /usr/lib64/nvidia/wine/{nvngx,_nvngx}.dll; do
    test -s "$src"
    target=system32/${src##*/}
    if [[ $target == system32/nvapi.dll ]]; then target=syswow64/nvapi.dll; fi
    if [[ -e $target || -L $target ]]; then
        [[ $(readlink "$target") == "$src" ]] || cmp "$src" "$target"
    else
        ln -s "$src" "$target"
    fi
done
export DISABLE_MANGOHUD=1
unset MANGOHUD DXVK_HUD VKD3D_HUD
for key in 'HKLM\SOFTWARE\NVIDIA Corporation\Global\NGXCore' 'HKLM\SYSTEM\CurrentControlSet\Services\nvlddmkm\NGXCore'; do
    if /usr/bin/wine reg query "$key" /v FullPath >/dev/null 2>&1; then
        /usr/bin/wine reg query "$key" /v FullPath | grep -Fi 'C:\windows\system32'
    else
        /usr/bin/wine reg add "$key" /v FullPath /t REG_SZ /d 'C:\windows\system32' /f
    fi
done
touch "$WINEPREFIX/.sysvoid-ngx"
