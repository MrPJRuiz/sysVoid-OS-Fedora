#!/usr/bin/bash
set -eu
root=${1:?target root}
cd "$(dirname "$0")"
unit='app-nvidia\x2dsettings\x2duser@autostart.service'
install -Dm644 settings.conf "$root/etc/systemd/user/$unit.d/70-sysvoid.conf"
install -Dm644 70-sysvoid.preset "$root/usr/lib/systemd/system-preset/70-sysvoid.preset"
