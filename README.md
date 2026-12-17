# sysVoid-OS-Fedora
sysVoid OS starts from Fedora KDE Plasma Desktop 45. The KDE live image
keeps the Fedora package selection, repositories and desktop layout.
Only the visual identity, wallpaper and related color settings change.

## Desktop

The original Alpha 1 artwork lives under `kiwi/root/usr/share`. The
Plasma wallpaper gently zooms and crossfades between scenes. Starting
with Build 3, **sysVoid Live** automatically asks [GeoJS](https://www.geojs.io/docs/v1/endpoints/geo/)
to estimate your location from your public IP address. It sends latitude
and longitude rounded to two decimal places to [Open-Meteo](https://open-meteo.com/)
for sunrise, sunset and current conditions. Both services see your public IP.
The wallpaper checks every 30 minutes and retries failures after one minute.
It does not save the detected coordinates.

A VPN or ISP gateway can place you in another city. In wallpaper settings,
enter approximate coordinates such as `48.86, 2.35` to bypass GeoJS or
clear the field to restore automatic detection. Turn off **Use live weather
and local sunrise and sunset** to stop both requests. With weather off or
no fresh forecast, the wallpaper uses local time with dawn centered at
06:00 and sunset at 18:00.

The primary screen supplies Plasma's accent color. The sysVoid Light
and Dark schemes are Breeze with a 10% tint. Changing the wallpaper
or color scheme manually is supported.

Run `python3 tests/wallpaper.py` with PySide6-Essentials on a development
machine for offline checks. This substitutes a Qt item for the Plasma host.
In a fresh Plasma session also check the launcher mascot, login and lock
images, wallpaper settings, color changes and persistence after login.

## Source

Commit `0036e7d` contains the original [Fedora f45 source](https://forge.fedoraproject.org/releng/kiwi-descriptions/commit/daf359394913068f4fc18a8b7aafc404caeb8257).
Keep the shared files together because the KDE live profile includes other
profiles. See [the KDE team profiles](kiwi/teams/kde.xml) for live media
and [the desktop definition](kiwi/components/desktops/kde.xml) for packages.
Upstream license terms are in [COPYING](kiwi/COPYING).

## Build 4 for x86_64

Build 4 installs the local `sysvoid-branding` RPM in the live filesystem.
Its [transaction trigger](branding/sysvoid-branding.spec) refreshes the
sysVoid defaults after relevant Fedora RPM installations and updates.
The [kernel hook](branding/15-sysvoid.install) runs before Fedora's
20-grub and 50-dracut hooks so a combined release and kernel update
uses the sysVoid name and mascot. It leaves existing boot entries,
kernel arguments and initramfs images alone. No background service runs.

The [refresh script](branding/refresh.py) reads Fedora's current version
and metadata from `/usr/lib/os-release`. It keeps `ID=fedora` and updates
only the display fields in the generated `/etc/os-release`. To customize
system branding, edit the source and rebuild the package. Personal Plasma
preferences under home directories are untouched. Verify after a Fedora
major upgrade, since vendor paths, launch commands and hooks can change.
See the [Build 4 verification notes](releases/build-4/README.md).

Build 3 retains the mascot during Plymouth startup, the dawn scene for
Plasma Setup, and the night scene for Plasma Login. The setup wizard
has its own wallpaper search path. The stock wallpaper collection is
unchanged. See [Build 3 weather tests](releases/build-3/README.md),
[Build 2 verification](releases/build-2/README.md) and
the [Build 1 results](releases/build-1/README.md).

Build 4 uses the [Fedora KDE 45 live ISO](https://download.fedoraproject.org/pub/fedora/linux/releases/45/KDE/x86_64/iso/Fedora-KDE-Desktop-Live-45-1.4.x86_64.iso)
as its package snapshot. The build script checks the input SHA-256, extracts
the EROFS filesystem, applies the KDE branding from this repository,
adds a Plymouth overlay to the live initramfs, and replays the original
hybrid boot layout. Fedora's signed kernel, shim and GRUB are preserved.

On a Linux build host use a new directory on an xattr-capable filesystem
with at least 30 GiB available. The build uses Fedora 45 rpmbuild,
Bash, GNU tar and coreutils,
erofs-utils 1.9.4 with SELinux and Zstandard support, GNU cpio, xorriso, setcap and
isomd5sum. The output directory contains the ISO and its SHA-256 file.

```bash
sudo bash scripts/build-live.sh Fedora-KDE-Desktop-Live-45-1.4.x86_64.iso /var/tmp/sysvoid-build4
```

The output hash varies with timestamps and filesystem UUIDs. Write the
ISO as a disk image to a spare USB drive. This erases the USB drive.
Choose **Test this media & start sysVoid OS 45** to run the integrity
check before exploring the live session.

### Refreshing the boot and setup artwork

The two derived assets are checked in. To refresh them after changing
the artwork, run the following from the repository root with librsvg
and JPEG XL tools on the build host. The setup layout adds space around
the dawn scene for Plasma's 120% zoom on the first screen.

```bash
art=kiwi/root/usr/share
work=$(mktemp -d)
rsvg-convert -w 192 -h 192 "$art/pixmaps/sysvoid-mascot.svg" -o "$art/sysvoid/mascot-boot.png"
cp scripts/setup-layout.svg "$art/backgrounds/sysvoid/dawn.png" "$work/"
rsvg-convert "$work/setup-layout.svg" -o "$work/setup.png"
cjxl "$work/setup.png" "$work/setup.jxl" -d 0 -e 6
cp "$work/setup.jxl" "$art/sysvoid/setup.jxl"
```

## Alternative KIWI build from repositories

Use a clean Git checkout on a Fedora 45 Linux filesystem so executable
bits and the `kiwi/repositories/core.xml` symlink are preserved. A Windows
checkout may represent that link as a plain text file.

```bash
cd kiwi
test -L repositories/core.xml || exit 1
sudo dnf install kiwi kiwi-systemdeps distribution-gpg-keys
sudo ./kiwi-build --kiwi-file=Fedora.kiwi --image-type=iso --image-profile=KDE-Desktop-Live --output-dir ../outdir --image-release=1
```

The recipe is pinned to a Git revision. Package versions can change as
Fedora updates its repositories.
