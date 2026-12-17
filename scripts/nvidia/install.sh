#!/usr/bin/bash
set -eu
root=${1:?image root}
cd "$(dirname "$0")"
bash install-fixes.sh "$root"
exe() { install -Dm755 "$1" "$root/usr/libexec/sysvoid-$2"; }
exe prepare.py nvidia-prepare
exe setup.py nvidia-setup
exe choice.sh graphics-choice
exe recover.sh nouveau
install -Dm644 GraphicsChoice.qml "$root/usr/share/sysvoid/GraphicsChoice.qml"
install -Dm644 sysvoid-nouveau.service "$root/usr/lib/systemd/system/sysvoid-nouveau.service"
install -Dm644 session.sh "$root/etc/xdg/plasma-workspace/env/90-sysvoid-nouveau.sh"
mkdir -p "$root/etc/systemd/system/graphical.target.wants" "$root/etc/systemd/system/plasmalogin.service.d" "$root/etc/xdg/autostart"
ln -sfn /usr/lib/systemd/system/sysvoid-nouveau.service "$root/etc/systemd/system/graphical.target.wants/sysvoid-nouveau.service"
printf '[Service]\nEnvironmentFile=-/run/sysvoid-nouveau.env\n' > "$root/etc/systemd/system/plasmalogin.service.d/sysvoid-nouveau.conf"
echo 'd /var/lib/sysvoid-graphics 0755 plasma-setup plasma-setup -' > "$root/usr/lib/tmpfiles.d/sysvoid-graphics.conf"
cat > "$root/usr/share/applications/sysvoid-nvidia.desktop" <<'EOF'
[Desktop Entry]
Type=Application
Name=sysVoid NVIDIA Setup
Exec=/usr/libexec/sysvoid-nvidia-setup
Icon=video-display
Categories=Settings;HardwareSettings;
EOF
sed 's|^Exec=.*|& --login|; /Categories=/a OnlyShowIn=KDE;' "$root/usr/share/applications/sysvoid-nvidia.desktop" > "$root/etc/xdg/autostart/sysvoid-nvidia.desktop"
chroot "$root" python3 -I -c 'from PySide6.QtWidgets import QApplication'
for cmd in pkexec mokutil openssl; do test -x "$root/usr/bin/$cmd"; done
