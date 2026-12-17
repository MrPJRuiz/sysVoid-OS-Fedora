#!/usr/bin/env bash
# Prepare a fresh, verified transaction for the KDE image configuration.
set -euo pipefail
repo=$(cd "$(dirname "$0")/.." && pwd)
root=$(realpath -e "${1:?image root}")
[[ $root != / ]]
dest=$root/var/tmp/sysvoid-wine
[[ -d $root/var/tmp ]] || mkdir -m 1777 -p "$root/var/tmp"
mkdir "$dest"
cd "$dest"
url=https://dl.winehq.org/wine-builds
if [[ -n ${WINE_RPM_DIR:-} ]]; then
    while read -r hash file; do
        cp "$WINE_RPM_DIR/$file" .
    done < "$repo/scripts/wine.sha256"
else
    curl -fsSLO --retry 3 "$url/winehq.key"
    curl -fsSLO --retry 3 https://dl.winehq.org/wine/wine-mono/11.3.0/wine-mono-11.3.0-x86.tar.xz
    for arch in x86 x86_64; do
        curl -fsSLO --retry 3 "https://dl.winehq.org/wine/wine-gecko/2.47.4/wine-gecko-2.47.4-$arch.tar.xz"
    done
    for pkg in wine-devel winehq-devel; do
        curl -fsSLO --retry 3 "$url/fedora/45/x86_64/$pkg-12.0.rc2-1.1.x86_64.rpm"
    done
    dnf5 download --releasever=45 --repo=fedora \
        unixODBC-2.3.14-36.fc45.x86_64 odbcinst-generate-2.3.14-36.fc45.noarch
fi
sha256sum -c "$repo/scripts/wine.sha256"
keys=$(mktemp -d)
trap 'rm -rf -- "$keys"' EXIT
rpmkeys --dbpath="$keys/wine" --import winehq.key
rpmkeys --dbpath="$keys/wine" --checksig wine*.rpm
cp "$repo/scripts/wine.sha256" .
cp "$repo/scripts/winehq.repo" .
echo "e6781cff467f9a80d7544f122698127e21e291e47302e41b09ad74516e71766f  winehq.repo" | sha256sum -c -
