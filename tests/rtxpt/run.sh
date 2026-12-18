#!/bin/bash
set -euo pipefail
cd "${1:?Specify the prepared RTXPT folder}/bin"
case "${2:?Choose path or hybrid}" in
    path) exe=Rtxpt.exe; aa=2 ;;
    hybrid) exe=IntroSample.exe; aa=3 ;;
    *) exit 2 ;;
esac
export VKD3D_SHADER_MODEL=6_8 DISABLE_MANGOHUD=1
unset MANGOHUD DXVK_HUD VKD3D_HUD VK_LAYER_MESA_OVERLAY_CONFIG
exec /usr/local/bin/wine "./$exe" --d3d12 --noSER --fullscreen --width 1920 --height 1080 \
    --nonInteractive --realtimeAA "$aa" --scene bistro-programmer-art.scene.json
