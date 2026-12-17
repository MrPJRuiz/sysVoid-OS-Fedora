#!/usr/bin/env bash
# Run as root ONLY on a disposable, uninstalled sysVoid live VM. Supply a
# directory containing signed Fedora 45 release, theme and KDE test RPMs.
set -euo pipefail
[[ $EUID == 0 && -f /run/initramfs/livedev || $EUID == 0 && -e /run/initramfs/live ]] || exit 1
grep -qw rd.live.image /proc/cmdline
systemd-detect-virt --vm
cd "${1:?supply test RPM directory}"
rpm -q sysvoid-branding
getenforce
rpmkeys --import /usr/share/distribution-gpg-keys/fedora/RPM-GPG-KEY-fedora-45-primary
release=(fedora-release-*.rpm)
visuals=(fedora-logos-*.rpm plymouth-theme-spinner-*.rpm kde-settings-*.rpm plasma-welcome-fedora-*.rpm)
rpmkeys --checksig "${release[@]}" "${visuals[@]}" >/dev/null
rpm -U --replacepkgs "${release[@]}"
grep -Fx 'NAME="sysVoid OS"' /etc/os-release
grep -Fx 'NAME="Fedora Linux"' /usr/lib/os-release
grep -Fx 'ID=fedora' /etc/os-release
rpm -U --replacepkgs "${visuals[@]}"
cmp /usr/share/sysvoid/mascot-boot.png /usr/share/plymouth/themes/spinner/watermark.png
grep -q '^UseFirmwareBackground=false' /usr/share/plymouth/themes/bgrt/bgrt.plymouth
grep -q '^Image=.*sysvoid/night.png' /usr/lib/plasmalogin/defaults.conf
grep -q '^Icon=sysvoid-mascot' /usr/share/plasma/plasma-welcome/intro-customization.desktop
grep -q '^Exec=.*sysvoid/setup:' /usr/share/plasma-setup/plasma-setup.desktop
test -s /usr/share/sysvoid/setup-characters.png
grep -Fxq '    available: false' /usr/share/plasma/packages/org.kde.plasmasetup.prepare/contents/ui/main.qml
grep -Fq 'file:///usr/share/sysvoid/setup-characters.png' /usr/share/plasma/packages/org.kde.plasmasetup.finished/contents/ui/main.qml
rpm -V --noscripts sysvoid-branding
changes=$(/usr/libexec/sysvoid-branding)
test -z "$changes"
echo "PASS: release, Plymouth, KDE defaults and repeat run"
