#!/bin/bash
set -euo pipefail
base=$(mktemp -d)
trap 'rm -rf -- "$base"' EXIT
mkdir "$base/nodes" "$base/sessions"
sed -e "s|^vendor=.*|vendor=$base/vendor|" -e "s|/var/lib/iscsi/nodes|$base/nodes|g" \
    -e "s|/sys/class/iscsi_session|$base/sessions|g" \
    -e 's|/usr/bin/systemctl show iscsi.service -p ActiveState --value|echo "$state"|' \
    scripts/desktop/04-iscsi > "$base/test"
printf '#!/bin/sh\necho "$@"\n' > "$base/vendor"
chmod 755 "$base/vendor"
export state=inactive
test -z "$(sh "$base/test" lo up)"
test "$(sh "$base/test" eth0 down)" = "eth0 down"
test "$(state=active sh "$base/test" eth0 up)" = "eth0 up"
touch "$base/sessions/session1"
test "$(sh "$base/test" vpn vpn-up)" = "vpn vpn-up"
rm "$base/sessions/session1"
touch "$base/nodes/target"
test "$(sh "$base/test" eth0 up)" = "eth0 up"
echo 'PASS: no-op iSCSI reload skipped only for inactive, unconfigured systems'
