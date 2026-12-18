#!/usr/bin/bash
set -euo pipefail
root=$(realpath -e "${1:?image root}")
[[ $root != / && -f $root/usr/lib/os-release ]]
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
packages=${DESKTOP_RPM_DIR:-$tmp/store/packages}
if [[ -z ${DESKTOP_RPM_DIR:-} ]]; then
    dnf5 --installroot="$root" --releasever=45 --use-host-config --repo=fedora --repo=updates \
        --setopt=install_weak_deps=False --setopt='*.skip_if_unavailable=False' \
        -y install --store="$tmp/store" libdnf5-plugin-actions gamemode kdialog python3-dbus \
        steam-devices joystick-support
fi
rpmkeys --dbpath="$tmp/keys" --import \
    "$root/usr/share/distribution-gpg-keys/fedora/RPM-GPG-KEY-fedora-45-primary"
rpmkeys --dbpath="$tmp/keys" --checksig "$packages"/*.rpm
rpm --root "$root" --define '_pkgverify_level digest' -U "$packages"/*.rpm
rpm --root "$root" -q libdnf5-plugin-actions gamemode kdialog python3-dbus steam-devices joystick-support
