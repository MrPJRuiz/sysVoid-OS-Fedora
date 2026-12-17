#!/usr/bin/env bash
# Refresh the Fedora 45 graphics stack in the unpacked live image.
set -euo pipefail
root=$(realpath -e "${1:?image root}")
[[ $root != / && -f $root/usr/lib/os-release ]]
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
packages=${GRAPHICS_RPM_DIR:-$tmp/store/packages}
if [[ -z ${GRAPHICS_RPM_DIR:-} ]]; then
    dnf5 --installroot="$root" --releasever=45 --use-host-config --repo=fedora --repo=updates \
        --setopt=install_weak_deps=False --setopt='*.skip_if_unavailable=False' \
        -y upgrade --store="$tmp/store" 'mesa*' 'vulkan*' 'libglvnd*' \
        nvidia-gpu-firmware 'OpenCL*' clinfo
fi
rpmkeys --dbpath="$tmp/keys" --import \
    "$root/usr/share/distribution-gpg-keys/fedora/RPM-GPG-KEY-fedora-45-primary"
rpmkeys --dbpath="$tmp/keys" --checksig "$packages"/*.rpm
# Only pass the verified Fedora transaction to rpm. The live image has no
# persistent external packaging keys and never needs the host repositories.
rpm --root "$root" --define '_pkgverify_level digest' -U "$packages"/*.rpm
rpm --root "$root" -q mesa-vulkan-drivers vulkan-loader vulkan-tools \
    libglvnd-opengl nvidia-gpu-firmware OpenCL-ICD-Loader clinfo
