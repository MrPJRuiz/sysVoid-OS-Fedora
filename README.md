# sysVoid-OS-Fedora
sysVoid OS starts from Fedora KDE Plasma Desktop 45. The KDE live image
keeps the Fedora package selection, repositories and desktop layout.
Only the visual identity, wallpaper and related color settings change.

## Desktop

The original Alpha 1 artwork lives under `kiwi/root/usr/share`. The
Plasma wallpaper gently zooms and crossfades between scenes. With no
location it uses local time, with dawn centered at 06:00 and sunset at
18:00. No location request is made by default.

In the desktop wallpaper settings select **sysVoid Live** and enter
approximate city latitude and longitude, for example `48.86, 2.35`.
The wallpaper sends those coordinates rounded to two decimals to
[Open-Meteo](https://open-meteo.com/) every 30 minutes for sunrise,
sunset and current conditions. Clear the field to disable weather.
When the forecast expires the wallpaper returns to local time.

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

## Build the KDE live image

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
