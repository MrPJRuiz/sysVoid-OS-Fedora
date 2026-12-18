#!/usr/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
root=$(realpath -e "${1:?target root}")
rpm --root "$root" -q libdnf5-plugin-actions gamemode kdialog python3-dbus
put() {
    install -D -m "$1" "$2" "$root$3"
    if [[ $root == / ]]; then restorecon "$3"; fi
}
put 755 recovery.py /usr/sbin/sysvoid-recovery
put 755 install-nvidia.sh /usr/bin/sysvoid-nvidia-install
put 755 wine-launch.py /usr/local/bin/wine
put 755 windows.py /usr/bin/sysvoid-windows
put 755 gaming.py /usr/bin/sysvoid-game
put 644 desktop/sysvoidgames.slice /usr/lib/systemd/user/sysvoidgames.slice
put 644 desktop/sysvoid.actions /etc/dnf/libdnf5-plugins/actions.d/sysvoid.actions
for service in packagekit-offline-update dnf5-offline-transaction; do
    put 644 desktop/recovery.conf "/usr/lib/systemd/system/$service.service.d/50-sysvoid.conf"
done
for name in sysvoid-windows sysvoid-uninstall; do
    put 644 "desktop/$name.desktop" "/usr/share/applications/$name.desktop"
done
list="$root/etc/xdg/mimeapps.list"
if [[ ! -e $list ]]; then
    put 644 desktop/mimeapps.list /etc/xdg/mimeapps.list
fi
chroot "$root" update-desktop-database /usr/share/applications
if [[ $root == / ]]; then systemctl daemon-reload; fi
