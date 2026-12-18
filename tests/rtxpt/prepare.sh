#!/bin/bash
# Stage only the compatibility executables alongside the matching NVIDIA runtime.
set -euo pipefail
src=$(realpath -e "${1:?Specify the extracted NVIDIA RTXPT 1.9.0 binaries directory}")
archive=$(realpath -e "${2:?Specify the rebuilt rtxpt-dxr11.zip}")
dst=${3:?Specify a new output directory}
test -d "$src/Assets"
test -f "$src/bin/Rtxpt.exe"
mkdir -- "$dst"
mkdir -p "$dst/bin/ShaderDynamic/Bin/dxil"
cp -a --reflink=auto "$src/Assets" "$dst/"
cp -a --reflink=auto "$src/bin/"*.dll "$dst/bin/"
cp -a --reflink=auto "$src/bin/ShaderDynamic/"{Source,Tools} "$dst/bin/ShaderDynamic/"
unzip -q "$archive" Rtxpt.exe IntroSample.exe 'ShaderPrecompiled/*' -d "$dst/bin"
test -d "$dst/bin/ShaderPrecompiled/Rtxpt/dxil"
# Runtime-compiled shaders must use the same ray queries as the precompiled set.
python3 - "$dst/bin/ShaderDynamic/Source/Rtxpt" <<'PY'
from pathlib import Path
import sys
for path in Path(sys.argv[1]).rglob("*.hlsl*"):
    if path.suffix in (".hlsl", ".hlsli"):
        src = path.read_bytes()
        fixed = src.replace(b", RAYQUERY_FLAG_ALLOW_OPACITY_MICROMAPS>", b">")
        if src != fixed:
            path.write_bytes(fixed)
PY
sha256sum "$dst/bin/"*.exe
