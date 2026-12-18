#!/usr/bin/env bash
# Recreate the Build 12 live media from the pinned Fedora KDE x86_64 ISO.
set -euo pipefail
umask 022
[[ $EUID == 0 ]] || { echo "Run this script as root on a Linux filesystem." >&2; exit 1; }
for tool in i686-w64-mingw32-gcc x86_64-w64-mingw32-gcc; do
    command -v "$tool" >/dev/null || { echo "Missing $tool in the build user's PATH" >&2; exit 1; }
done
repo=$(cd "$(dirname "$0")/.." && pwd)
base=$(realpath "${1:?Supply the Fedora KDE 45 x86_64 ISO}")
work=$(realpath -m "${2:?Supply a new build directory}")
bash "$repo/tests/hardware-compatibility.sh"
sha=79703d9f3b21a4f7873f2874ec129d6511cb00a08532d8f9b36daacaa96e97a5
printf '%s  %s\n' "$sha" "$base" | sha256sum -c -
mkdir -m 700 "$work"
cd "$work"
iso=sysVoid-OS-45-KDE-Live-x86_64-Build-12.iso
rpmbuild --define "_topdir $work/rpmbuild" --define "_sourcedir $repo/branding" \
    -bb "$repo/branding/sysvoid-branding.spec"
xorriso -osirrox on -indev "$base" \
    -extract /LiveOS/squashfs.img base.img -extract /boot/grub2/grub.cfg grub.orig \
    -extract /boot/x86_64/loader/initrd initrd
fsck.erofs --xattrs --extract="$work/root" base.img

# Fedora's EROFS extraction can lose capabilities when it restores ownership.
# Restore only capabilities declared by installed packages.
chroot root rpm -qa --qf '[%{FILENAMES} %{FILECAPS}\n]' > files.txt
while read -r file cap; do
    if [[ $cap == cap_* ]]; then setcap "$cap" "root$file"; fi
done < files.txt

# Preserve modes and ownership on existing Fedora directories.
tar -C "$repo/kiwi/root" --owner=0 --group=0 --mode='u=rwX,go=rX' -cf - usr |
    tar -C root --no-overwrite-dir -xf -
find "$repo/kiwi/root/usr" -type f -printf '%P\0' |
    while IFS= read -r -d '' file; do chmod 0644 "root/usr/$file"; done
bash "$repo/scripts/update-graphics.sh" "$work/root"
bash "$repo/scripts/stage-desktop.sh" "$work/root"
bash "$repo/scripts/stage-wine.sh" "$work/root"
sed -n '/^if .*KDE-Desktop-Live/,/^fi$/p' "$repo/kiwi/config.sh" > branding.sh
test -s branding.sh
chroot root /usr/bin/env kiwi_profiles=KDE-Desktop-Live bash -eu < branding.sh
for pair in wine-launch.py:/usr/local/bin/wine wine-edid.py:/usr/libexec/sysvoid-wine-edid; do
    test -x "root${pair#*:}"
    cmp "$repo/scripts/${pair%:*}" "root${pair#*:}"
done
grep -Fxq 'krunner_appstreamEnabled=false' root/etc/xdg/krunnerrc
grep -Fxq 'AnimationDurationFactor=0.5' root/etc/xdg/kdeglobals
wallpaper=usr/share/plasma/wallpapers/org.sysvoid.live/contents/ui/main.qml
cmp "$repo/kiwi/root/$wallpaper" "root/$wallpaper"
systemctl --root="$work/root" is-enabled sysvoid-pci-reset.service
test ! -e root/usr/lib/systemd/system/sysvoid-efi-reset.service
# Install the RPM in the live root so the disk installation inherits the
# transaction trigger. Only this locally built package uses digest verification.
bash "$repo/scripts/nvidia/install.sh" "$work/root"
cp rpmbuild/RPMS/noarch/sysvoid-branding-*.rpm root/tmp/sysvoid-branding.rpm
chroot root rpm --define '_pkgverify_level digest' -U /tmp/sysvoid-branding.rpm
rm root/tmp/sysvoid-branding.rpm
chroot root rpm -V --noscripts sysvoid-branding
chroot root rpm -q --filetriggers sysvoid-branding | grep 'transfiletriggerin'
test -x root/usr/lib/kernel/install.d/15-sysvoid.install
chroot root /usr/libexec/sysvoid-branding
cmp "$repo/branding/setup-characters.png" root/usr/share/sysvoid/setup-characters.png
grep -Fxq '    available: false' root/usr/share/plasma/packages/org.kde.plasmasetup.prepare/contents/ui/main.qml
grep -Fq 'file:///usr/share/sysvoid/setup-characters.png' root/usr/share/plasma/packages/org.kde.plasmasetup.finished/contents/ui/main.qml
grep -Fq 'SysVoid.GraphicsChoice' root/usr/share/plasma/packages/org.kde.plasmasetup.finished/contents/ui/main.qml
grep -q '^NAME="sysVoid OS"$' root/etc/os-release
# The wallpaper uses Plasma's existing tools, without an extra service.
test -x root/usr/bin/plasma-apply-colorscheme
test -x root/usr/bin/plasma-apply-desktoptheme
test -f root/usr/lib64/qt6/plugins/plasma5support/dataengine/plasma_engine_executable.so
test -s root/usr/share/plasma/wallpapers/org.sysvoid.live/contents/ui/ThemeSync.qml
test -s root/usr/share/plasma/wallpapers/org.sysvoid.live/contents/ui/Clouds.qml
bash "$repo/scripts/bundle-nvidia.sh" "$work/root" "$work"
bash "$repo/scripts/desktop-install.sh" "$work/root"
test -x root/usr/bin/sysvoid-windows
test -d root/etc/skel/.local/share/icons/hicolor/128x128/apps
cmp "$repo/scripts/windows.py" root/usr/bin/sysvoid-windows
cmp "$repo/scripts/nvidia/enable-dlss.sh" root/usr/libexec/sysvoid-enable-dlss
test -s root/usr/lib/udev/rules.d/60-steam-input.rules
test -x root/usr/bin/kioclient
test -s root/usr/lib64/qt6/plugins/kf6/thumbcreator/windowsexethumbnail.so
test -s root/opt/wine-devel/lib64/wine/x86_64-windows/winemenubuilder.exe
test -s root/usr/lib64/qt6/plugins/plasma/kcms/systemsettings/kcm_gamecontroller.so
test -x root/etc/NetworkManager/dispatcher.d/04-iscsi
for module in joydev xpad hid-playstation hid-nintendo hid-sony hid-microsoft hid-steam uinput; do
    modinfo -b "$work/root" -k "$(cat root/usr/share/sysvoid/nvidia/kernel)" -F filename "$module"
done
# Confirm that the image contains the graphics helpers we tested.
for pair in nvidia/choice.sh:/usr/libexec/sysvoid-graphics-choice \
            nvidia/recover.sh:/usr/libexec/sysvoid-nouveau \
            nvidia/session.sh:/etc/xdg/plasma-workspace/env/90-sysvoid-nouveau.sh \
            install-nvidia.sh:/usr/bin/sysvoid-nvidia-install; do
    cmp "$repo/scripts/${pair%:*}" "root${pair#*:}"
done
# The live initramfs runs before the root image is mounted. Append a newc
# archive containing the same three Plymouth files as the installed system.
(
    cd root
    printf '%s\n' usr/share/plymouth/themes/{bgrt/bgrt.plymouth,spinner/spinner.plymouth,spinner/watermark.png} |
        cpio -o -H newc --owner=0:0
) >> initrd
mkfs.erofs -zzstd,level=6 -C65536 --workers=12 \
    --file-contexts="$work/root/etc/selinux/targeted/contexts/files/file_contexts" live.img root
fsck.erofs --extract live.img
sed 's/Fedora-KDE-Desktop-Live/sysVoid OS 45/g;s/Fedora-KDE-Live-45/sysVoid-OS-KDE-Live-45/g' \
    grub.orig > grub.cfg
grep -q 'CDLABEL=sysVoid-OS-KDE-Live-45' grub.cfg
xorriso -indev "$base" -outdev "$iso" -volid sysVoid-OS-KDE-Live-45 \
    -publisher 'sysVoid OS' -application_id sysVoid-OS-KDE_Desktop-Live-45 \
    -map live.img /LiveOS/squashfs.img -map grub.cfg /boot/grub2/grub.cfg \
    -map initrd /boot/x86_64/loader/initrd \
    -boot_image any replay -commit -end
implantisomd5 --force "$iso"
checkisomd5 "$iso"
sha256sum "$iso" > "$iso.sha256"
