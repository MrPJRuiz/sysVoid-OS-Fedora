#!/usr/bin/bash
set -eu
root=${1:?target root}
cd "$(dirname "$0")"
unit='app-nvidia\x2dsettings\x2duser@autostart.service'
install -Dm644 settings.conf "$root/etc/systemd/user/$unit.d/70-sysvoid.conf"
install -Dm644 sysvoid-efi-reset.service "$root/usr/lib/systemd/system/sysvoid-efi-reset.service"
install -Dm644 70-sysvoid.preset "$root/usr/lib/systemd/system-preset/70-sysvoid.preset"
mkdir -p "$root/etc/systemd/system/multi-user.target.wants"
ln -sfn /usr/lib/systemd/system/sysvoid-efi-reset.service \
    "$root/etc/systemd/system/multi-user.target.wants/sysvoid-efi-reset.service"
