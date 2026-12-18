#!/usr/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
root=$(realpath -e "${1:?target root}")
rpm --root "$root" -q libdnf5-plugin-actions gamemode kdialog python3-dbus steam-devices joystick-support
put() {
    install -D -m "$1" "$2" "$root$3"
    if [[ $root == / ]]; then restorecon "$3"; fi
}
put 755 recovery.py /usr/sbin/sysvoid-recovery
put 755 install-nvidia.sh /usr/bin/sysvoid-nvidia-install
put 755 wine-launch.py /usr/local/bin/wine
put 755 windows.py /usr/bin/sysvoid-windows
# Plasma indexes existing hicolor directories at login. Make the first
# Windows shortcut visible in search without requiring another login.
install -d -m 0755 "$root/etc/skel/.local/share/icons/hicolor/128x128/apps"
put 755 gaming.py /usr/bin/sysvoid-game
put 644 desktop/sysvoidgames.slice /usr/lib/systemd/user/sysvoidgames.slice
dispatcher=/etc/NetworkManager/dispatcher.d/04-iscsi
vendor=/usr/lib/NetworkManager/dispatcher.d/04-iscsi
if [[ -x $root$vendor && ! -L $root$dispatcher ]] &&
   { [[ ! -e $root$dispatcher ]] || grep -q '^# sysVoid iSCSI guard' "$root$dispatcher"; }; then
    put 755 desktop/04-iscsi "$dispatcher"
fi
# Older Plasma versions still require the ordering fix. Respect the upstream
# unit on updated systems, removing only our identical compatibility file.
unit=/usr/lib/systemd/user/kde-baloo.service
compat=$unit.d/90-sysvoid.conf
if grep -Eq '^After=.*\bplasma-workspace\.target\b' "$root$unit" &&
   cmp -s "../kiwi/root$compat" "$root$compat"; then
    rm -- "$root$compat"
fi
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
