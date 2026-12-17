#!/usr/bin/env bash
# Resolve against the pinned live image, never against the build host GPU.
set -euo pipefail
root=${1:?absolute image root}
work=${2:?absolute work directory}
here=$(dirname "$(realpath "$0")")
kernel=$(chroot "$root" rpm -q --qf '%{VERSION}-%{RELEASE}.%{ARCH}\n' kernel-core)
[[ $kernel == 7.2.11-300.fc45.x86_64 ]]
dest=$root/usr/share/sysvoid/nvidia
mkdir -p "$dest"
if [[ -z ${NVIDIA_RPM_DIR:-} ]]; then
    dnf5 --installroot="$root" --releasever=45 --repo=fedora \
        --repo=rpmfusion-nonfree-nvidia-driver --setopt='*.skip_if_unavailable=False' \
        -y install --store="$work/nvstore" akmod-nvidia.x86_64 \
        xorg-x11-drv-nvidia-cuda.x86_64 "kernel-devel-$kernel" kernel-headers
    NVIDIA_RPM_DIR=$work/nvstore/packages
fi
cp "$NVIDIA_RPM_DIR"/*.rpm "$dest/"
cd "$dest"
keys=$root/usr/share/distribution-gpg-keys
rpmkeys --dbpath="$work/nvkeys" --import \
    "$keys/fedora/RPM-GPG-KEY-fedora-45-primary" \
    "$keys/rpmfusion/RPM-GPG-KEY-rpmfusion-nonfree-fedora-45"
rpmkeys --dbpath="$work/nvkeys" --checksig ./*.rpm
test -f "kernel-devel-$kernel.rpm"
test -f akmod-nvidia-[0-9]*.rpm
test -f xorg-x11-drv-nvidia-cuda-[0-9]*.rpm
rpm2cpio xorg-x11-drv-nvidia-kmodsrc-*.rpm | cpio --quiet -i --to-stdout '*.tar.xz' |
    tar -xJOf - supported-gpus/supported-gpus.json |
    python3 -I -c 'import json,sys
ids = {c["devid"].lower() for c in json.load(sys.stdin)["chips"]
       if "kernelopen" in c["features"] and "legacybranch" not in c}
assert "0x2204" in ids and "0x1340" not in ids
print(*sorted(ids), sep="\n")' > gpu-ids
echo "$kernel" > kernel
sha256sum ./*.rpm > SHA256SUMS
createrepo_c --quiet .
install -Dm755 "$here/install-nvidia.sh" "$root/usr/bin/sysvoid-nvidia-install"
test ! -e "$root/etc/pki/akmods/private/private_key.priv"
