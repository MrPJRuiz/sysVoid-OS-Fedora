#!/usr/bin/env bash
# Opt in on the installed PC. Never bake a machine's signing key into media.
set -euo pipefail
export PATH=/usr/sbin:/usr/bin
export LC_ALL=C
cd /usr/share/sysvoid/nvidia
case ${1:-} in
    --check|'') ;;
    *) echo "Usage: sysvoid-nvidia-install [--check]" >&2; exit 2 ;;
esac
sha256sum --quiet -c SHA256SUMS
echo "NVIDIA bundle verified for kernel $(cat kernel)."
found=false
for dev in /sys/bus/pci/devices/*; do
    [[ -r $dev/vendor && $(<"$dev/vendor") == 0x10de && $(<"$dev/class") == 0x03* ]] || continue
    if [[ -s $dev/driver_override && $(<"$dev/driver_override") != "(null)" ]]; then
        echo "Leaving the NVIDIA device with its configured driver override." >&2
        exit 1
    fi
    case $(readlink "$dev/driver" || :) in
        ''|*/nvidia|*/nouveau) ;;
        *) echo "NVIDIA display device is assigned to another driver. No changes made." >&2; exit 1 ;;
    esac
    id=$(<"$dev/device")
    if ! grep -Fxq "$id" gpu-ids; then
        echo "Unsupported NVIDIA display device $id. Keeping Fedora graphics." >&2
        exit 1
    fi
    echo "Supported NVIDIA display device $id"
    found=true
done
if ! $found; then
    echo "No supported NVIDIA display device found. Keeping Fedora graphics."
    [[ ${1:-} == --check ]] && exit 0
    exit 1
fi
[[ ${1:-} != --check ]] || exit 0
if grep -qw rd.live.image /proc/cmdline || [[ $EUID != 0 ]]; then
    echo "After installing sysVoid, run sudo sysvoid-nvidia-install on the installed PC." >&2
    exit 1
fi
if rpm -q akmod-nvidia-open >/dev/null || [[ -x /usr/bin/nvidia-uninstall ]]; then
    echo "An alternative NVIDIA installation already exists. No changes made." >&2
    exit 1
fi
echo "This installs NVIDIA open kernel modules and proprietary NVIDIA user-space libraries."
echo "It enables Fedora's RPM Fusion NVIDIA driver repository for updates."
k=$(uname -r)
keydir=/usr/share/distribution-gpg-keys
if [[ $k == "$(cat kernel)" ]]; then
    echo "Using signed RPMs from the ISO."
    packages=(dnf5 -y --repofrompath=sysvoid-nv,file://$PWD --repo=sysvoid-nv
        --setopt=sysvoid-nv.gpgcheck=True --setopt=sysvoid-nv.skip_if_unavailable=False)
else
    echo "Updated kernel detected. Using Fedora and RPM Fusion online."
    packages=(dnf5 -y --repo=fedora --repo=updates --repo=rpmfusion-nonfree-nvidia-driver)
fi
if [[ -x /usr/sbin/sysvoid-recovery ]]; then
    /usr/sbin/sysvoid-recovery driver || echo "Warning: driver checkpoint unavailable." >&2
fi
rpmkeys --import "$keydir/fedora/RPM-GPG-KEY-fedora-45-primary" \
    "$keydir/rpmfusion/RPM-GPG-KEY-rpmfusion-nonfree-fedora-45"
dnf5 config-manager setopt rpmfusion-nonfree-nvidia-driver.enabled=1
"${packages[@]}" install akmods "kernel-devel-$k" kernel-headers
cert=/etc/pki/akmods/certs/public_key.der
[[ -s "$cert" ]] || kmodgenca -a
test -s "$cert"
test -s /etc/pki/akmods/private/private_key.priv
# RPM Fusion's unified akmod contains both sources. Force kernel-open for
# this build and subsequent akmods rebuilds, even during offline upgrades.
echo '%_with_kmod_nvidia_open 1' > /etc/rpm/macros.sysvoid-nvidia
test "$(rpm --eval '%{_with_kmod_nvidia_open}')" = 1
"${packages[@]}" install akmod-nvidia.x86_64 xorg-x11-drv-nvidia-cuda.x86_64
systemctl enable nvidia-fallback.service
akmods --kernels "$k" --akmod nvidia --force
if [[ $(modinfo -F license nvidia) != 'Dual MIT/GPL' ]]; then
    akmods --kernels "$k" --akmod nvidia --force --rebuild
fi
test "$(modinfo -F license nvidia)" = 'Dual MIT/GPL'
test "$(modinfo -F version nvidia)" = "$(rpm -q --qf '%{VERSION}' xorg-x11-drv-nvidia)"
serial=$(openssl x509 -inform DER -in "$cert" -noout -serial | cut -d= -f2)
[[ -n $serial ]]
for module in nvidia nvidia_drm nvidia_modeset nvidia_uvm; do
    key=$(modinfo -k "$k" -F sig_key "$module" | tr -d :)
    [[ ${key^^} == "${serial^^}" ]] || { echo "$module signing key mismatch" >&2; exit 1; }
done
echo "NVIDIA open $(modinfo -F version nvidia) staged for $k."
if mokutil --sb-state | grep -q 'SecureBoot enabled' && mokutil --test-key "$cert" | grep -q ' is not enrolled$'; then
    echo "Before restarting, run sudo mokutil --import $cert"
    echo "Set a temporary password. On reboot select Enroll MOK, Continue, then Yes."
fi
echo "After reboot verify with nvidia-smi and cat /proc/driver/nvidia/version."
