#!/usr/bin/bash
# Opt-in QA step for a fresh copy of Unity's Spaceship 2021.2.0 Win64 demo.
# Run as the testing user. Does not inspect other programs or load overlays.
set -euo pipefail
if (( EUID == 0 || $# != 1 )); then
    echo "Usage as a regular user: $0 /path/to/extracted/Spaceship" >&2
    exit 2
fi
root=$(realpath -e -- "$1")
managed=$root/Spaceship_Data/Managed
test -f "$root/Spaceship.exe"
test -d "$managed"
source_dir=$(dirname "$(realpath -e -- "$0")")
mono=/usr/share/wine/mono/wine-mono-11.3.0/lib/mono
cecil=$mono/gac/Mono.Cecil/0.11.1.0__0738eb9f132ed756/Mono.Cecil.dll
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
cd "$tmp"
cp "$source_dir/SpaceshipFix.cs" "$cecil" .
wine "$mono/4.5/mcs.exe" -r:Mono.Cecil.dll SpaceshipFix.cs
wine "$tmp/SpaceshipFix.exe" "Z:$managed"
echo "Prepared Spaceship. Original assemblies are backed up beside their replacements."
