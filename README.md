# sysVoid-OS-Fedora
sysVoid OS starts from Fedora KDE Plasma Desktop 45. The KDE live image
keeps Fedora's desktop layout and default graphics stack. Build 12 includes
the sysVoid character pair on the final setup screen and an optional
offline NVIDIA driver bundle for installed systems.

[Download Alpha 6 (Build 12)](https://github.com/MrPJRuiz/sysVoid-OS-Fedora/releases/tag/v0.1.0-alpha.6) · [Join and verify the ISO](releases/build-12/README.md#download-and-verify) · [Features and benchmarks](https://www.sysvoid.com/sysvoid-os-features-benchmarks/)

[Release notes and test limits](releases/build-12/README.md#changes-since-alpha-5) · [Changelog](https://www.sysvoid.com/sysvoid-os-changelog/)

## What's new in Alpha 6

- Plasma search skips the Discover catalog by default. You can still open
  Discover to install software or turn Software Center back on in Plasma Search.
  Desktop animations use half the previous duration by default.
- Wine automatically connects DLSS components on eligible RTX systems.
  The Evercold launcher workaround keeps a stray monitor name suffix from
  cutting off resolution and graphics options. It applies to a single eligible
  GPU with the standard DXVK configuration.
- Windows shortcuts use named KDE icons and avoid unnecessary rewrites.
  The wallpaper redraws slow-moving clouds less often.

### Other desktop features

sysVoid includes recovery checkpoints, Windows installers in Dolphin, temporary
performance profiles for games and controller support through Fedora packages.

The live wallpaper uses a shared animation clock. It updates the slow zoom
five times per second and moves clouds, snow and rain more frequently.
Weather polling, solar transitions and accent selection run independently.

Wine still enumerates Vulkan devices on each automatic launch. On systems
with one eligible adapter it can reuse successful Direct3D 11 and 12 checks
for up to two minutes per prefix. Changes to the driver report, graphics
environment or graphics libraries trigger fresh checks. Forced renderer
tests always bypass the cache. Set `SYSVOID_WINE_PROBE_CACHE=off` to
troubleshoot a game with fresh probes on each launch.

### Recovery

On the standard installed Fedora layout (Btrfs `root` and `home` subvolumes on
the same filesystem, separate ext4 `/boot`, Fedora GRUB entries), sysVoid saves
a writable root snapshot and copies the running kernel and initramfs before
host DNF5 transactions, PackageKit offline updates and sysVoid NVIDIA setup.
The newest three automatic or manual points normally remain available.
Snapshots are best effort. A missing boot entry or low space can skip a point.
The free-space checks reserve 8 GiB on root and 512 MiB on boot.
Direct RPM installs, firmware, EFI changes and personal files are outside
this protection. Keep independent backups.

1. Use `sudo sysvoid-recovery create` for a manual point and
   `sudo sysvoid-recovery list` to check the UTC timestamps.
2. During startup press Esc to show GRUB and select **sysVoid OS recovery**
   with the desired timestamp. This starts a writable copy with the same
   home folder. Any changes to personal files persist. Restart normally to
   leave the copy. Avoid system updates while testing it.
3. Only to make the recovered system permanent, close applications, run
   `sudo sysvoid-recovery restore` from that recovery session, then restart.
   This replaces the normal root and restores its matching boot files.
   The displaced root remains under `sysvoid-recovery/previous-<timestamp>`
   on Btrfs top level 5 and requires manual cleanup. Verify the restored
   system before removing any retained data.

### Windows programs and games

Open a trusted local EXE or MSI in Dolphin. Choose application or game.
Wine creates a separate environment for each source path under
`~/.local/share/sysvoid/windows`. Wine programs still have your access to
personal files. Start Menu shortcuts appear in KDE after the installer exits.
Keep portable executables at their original paths. Use **Manage Windows
Applications** to run an updater in the same environment, change gaming
mode or use Wine's uninstaller. Uninstalling leaves the environment and
its saved data intact.

Menu entries use the
embedded EXE preview from KDE or the icon specified by a Windows shortcut.
Files without usable artwork get a generic Windows executable icon.
In Dolphin, enable previews to see embedded icons on the EXE files.

The Wine wrapper also recognizes common Unreal shipping binaries, Unity
player layouts, FFXIV and the two NVIDIA test programs. For other games
use `sysvoid-game PROGRAM [arguments]` or the Steam launch option
`sysvoid-game %command%`. On eligible AC-powered sessions it requests a
temporary performance profile, groups game processes with higher relative
CPU and I/O weights and directs supported shader caches to
`~/.cache/sysvoid/games`. The desktop manages GPU clocks. Power saver is
respected, and the wrapper skips tuning on discharging batteries.
Set `SYSVOID_GAME_MODE=off` to opt out or `SYSVOID_GAME_BACKEND=gamemode`
to choose Fedora's GameMode instead of the desktop profile lease.

The default launcher releases its temporary performance profile within
about 15 seconds of detecting a laptop running on battery. Peripheral
batteries are ignored. Games launched with a Steam App ID keep the same
cache directory across runtime upgrades. Existing shader cache paths take
precedence. When free space falls to 2 GiB or less, the launcher leaves
cache placement to the game.

### Controllers and Fedora defaults

Connect a supported USB controller or pair a Bluetooth controller through
KDE System Settings. Build 12 includes Fedora's `joystick-support` and
`steam-devices` packages. The latter supplies device rules without installing
the Steam client. Games use their existing Linux input or Wine XInput support.
Hardware that needs additional firmware or a vendor receiver may need setup.

Fedora continues to manage zram, SSD maintenance, power profiles and
background scheduling. On machines without configured iSCSI nodes or
sessions, sysVoid skips a redundant network dispatcher reload when the
iSCSI service is inactive. Network startup and remote mounts remain enabled.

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

Build 7 switches the primary desktop to sysVoid Light at sunrise
and sysVoid Dark at sunset. The panel, KDE apps and applications that
follow the system appearance switch together. Both schemes use Breeze
with a 10% tint. The accent follows the displayed image, so the dawn
and sunset colors stay consistent through each change. The wallpaper
adds drifting clouds, fog, rain or snow according to the same forecast.

In **Desktop and Wallpaper → sysVoid Live**, turn off **Switch the desktop
between light and dark at sunrise and sunset** to choose a scheme manually.
This leaves the live weather effects and wallpaper accent active. The
switch uses the local 06:00 and 18:00 fallback when weather is off or stale.
Applications with a fixed theme can override the system preference.

Run `python3 tests/wallpaper.py` with PySide6-Essentials on a development
machine for offline checks. This substitutes a Qt item for the Plasma host.
In a fresh Plasma session also check the launcher mascot, login and lock
images, wallpaper settings, color changes and persistence after login.

## Restart compatibility

Both the live image and KIWI builds enable sysvoid-pci-reset.service
independently of NVIDIA setup. On a physical UEFI Gigabyte Z790 AORUS
ELITE AX with BIOS FQb, the service switches the default ACPI cold reset
to PCI. It respects explicit reboot options, forced resets and the
opt-out files /etc/sysvoid/disable-pci-reset and /etc/sysvoid/disable-efi-reset.
Other boards, BIOS versions and VMs keep their existing settings.

For an older installed sysVoid system, run `sudo bash scripts/install-pci-reset.sh`
from this checkout. It enables the service for the next boot without restarting.
See [updated media and checksums](releases/pci-reset/README.md).
Run `python3 tests/pci-reset.py` on Linux to test the hardware checks.

## Source

Commit `0036e7d` contains the original [Fedora f45 source](https://forge.fedoraproject.org/releng/kiwi-descriptions/commit/daf359394913068f4fc18a8b7aafc404caeb8257).
Keep the shared files together because the KDE live profile includes other
profiles. See [the KDE team profiles](kiwi/teams/kde.xml) for live media
and [the desktop definition](kiwi/components/desktops/kde.xml) for packages.
Upstream license terms are in [COPYING](kiwi/COPYING).

## Build 12 for x86_64

Build 12 includes Fedora's **Python 3.15.3** and **Wine 12.0-rc2** in the live image and on systems
installed from it. Run `wine --version` or launch a trusted Windows
program with `wine program.exe` as your normal user. Wine creates its
per-user environment on first use. Applications may need extra components.

The build uses the [WineHQ Fedora 45 development packages](https://dl.winehq.org/wine-builds/fedora/45/x86_64/)
and Fedora's unixODBC dependencies. Both build paths verify the pinned
[checksums](scripts/wine.sha256) and RPM signatures. The official WineHQ Fedora 45
repository is enabled for subsequent updates. Updating the system can move
Wine past 12.0-rc2. The image includes [Wine Mono 11.3.0](https://dl.winehq.org/wine/wine-mono/11.3.0/)
under `/usr/share/wine/mono`. Wine can initialize a new prefix offline
without prompting to download Mono. Some apps still require Microsoft
.NET or other components.

Both 32-bit and 64-bit [Wine Gecko 2.47.4](https://dl.winehq.org/wine/wine-gecko/2.47.4/)
runtimes are installed under `/usr/share/wine/gecko`. Applications that use
Wine's MSHTML engine can display embedded HTML without downloading Gecko.

The image uses Fedora's existing SELinux file type for 32-bit Wine modules
under `/opt/wine-devel` and both sets of Gecko DLLs in the runtime directories.
In a live session, a new Wine prefix can fill the temporary filesystem.
Use a writable location with enough free space for the prefix.

For an offline Wine build step, set `WINE_RPM_DIR` to an absolute directory
with all sixteen files listed in the manifest. Run `bash tests/wine.sh` in
a normal desktop session to check both Windows architectures.

For an offline .NET test, compile `tests/WineMonoTest.cs` twice using
`csc /platform:x86 /out:mono-x86.exe tests/WineMonoTest.cs` and
`csc /platform:x64 /out:mono-x64.exe tests/WineMonoTest.cs`. Copy both
executables to the test VM and run
`bash tests/wine-mono.sh ./mono-x86.exe ./mono-x64.exe` with networking
disabled. Both programs must report Wine Mono in a fresh Wine prefix
without user intervention.

To test embedded HTML, build the two Windows programs with MinGW-w64.
Copy the executables and `tests/wine-gecko.sh` to an offline VM and run
the last command from the desktop. Each test checks that Gecko loaded
and decoded HTML markup and an entity into the expected text.

```bash
i686-w64-mingw32-gcc tests/WineGeckoTest.c -o gecko32.exe -lole32 -loleaut32 -luuid
x86_64-w64-mingw32-gcc tests/WineGeckoTest.c -o gecko64.exe -lole32 -loleaut32 -luuid
bash tests/wine-gecko.sh ./gecko32.exe ./gecko64.exe
```

### Direct3D and automatic fallback

Run `wine program.exe` as your desktop user. The launcher in
`/usr/local/bin/wine` checks for a hardware Vulkan 1.3 or newer device.
A small 64-bit Windows test checks device creation before launching the
application. The launcher never restarts the application to change drivers.

- [DXVK 3.2.1](https://github.com/doitsujin/dxvk/releases/tag/v3.2.1)
  handles Direct3D 8–11 when the Direct3D 11 check passes.
- [VKD3D-Proton 3.2](https://github.com/HansKristian-Work/vkd3d-proton/releases/tag/v3.2)
  handles Direct3D 12 if the Direct3D 12 check also succeeds.
- With software Vulkan alone, an unavailable driver or a failed Direct3D
  11 check, Wine uses WineD3D for Direct3D 8–11. Direct3D 12 returns to
  Wine's built-in implementation and still requires suitable Vulkan support.

The launcher links the preinstalled DLLs into standard WineHQ WoW64
prefixes only after checking the corresponding files against Wine's own
copies. It leaves third-party DLLs alone and respects explicit Direct3D
overrides. Apps with private Wine runners or absolute paths to
`/usr/bin/wine` may bypass the launcher. Steam and Proton manage their
own runtimes. No system-wide driver changes are made.

Use `SYSVOID_WINE_DEBUG=1 wine program.exe` to see the selection or
`SYSVOID_WINE_RENDERER=wined3d wine program.exe` to request fallback.
The diagnostic option `SYSVOID_WINE_RENDERER=probe` permits testing
on software Vulkan and still checks device creation.

When Wine identifies an eligible NVIDIA GPU, the sysVoid Wine
launcher adds `no_descriptor_heap` to `VKD3D_CONFIG` before the DX12
probe. This avoids GPU faults seen with VKD3D-Proton 3.2, NVIDIA 620.85.02
and DLSS 310.9.16 on an RTX 3090. It keeps DXR and DLSS available.
Existing VKD3D options are preserved. For a controlled comparison with
the upstream defaults, `SYSVOID_WINE_DESCRIPTOR_HEAP=auto` skips this
addition. It does not remove flags you have set yourself.

Run `python3 -B tests/wine-renderer.py` for the selection tests.
In a disposable desktop session with both Vulkan and OpenGL available,
run `bash tests/direct3d.sh`. The script uses a separate Wine prefix,
checks both architectures and simulates Vulkan loss in the same prefix.
It retains the test prefix and logs under the printed directory.

### CUDA, PhysX and DLSS

Once the NVIDIA driver is loaded, open **sysVoid NVIDIA Setup** from
Plasma. CUDA and PhysX download directly from NVIDIA over HTTPS and
the installers check the SHA-256 hashes before use. Both require internet.

- **Install CUDA runtime** adds Linux x86_64 libcudart 13.5.76 under
  `/usr/local/cuda-13.5` and updates the system library cache. It requires
  administrator authorization. The compiler and development tools are separate.
- **Install PhysX for Wine** opens NVIDIA's 9.26.0703 installer in the
  current user's Wine prefix (normally `~/.wine`). Review the terms there.
  A game in a different prefix needs its own installation.
- **DLSS in Wine** is automatic in Alpha 6. When DXVK is active and a compatible RTX GPU is visible through
  the NVIDIA driver, sysVoid connects DXVK-NVAPI and NGX to each new or
  existing Wine prefix on launch. This includes games opened from Dolphin.
  Close and reopen an already running launcher to refresh GPU detection.
  Select DLSS in the game. Each title controls its own presets.
  Custom DLLs and explicit overrides take priority. Set
  `SYSVOID_WINE_DLSS=off` to skip the automatic integration for one launch.
  Alpha 5 still requires **Enable DLSS support in Wine** for each prefix.

### Previous releases

[Alpha 5 (Build 10)](releases/build-10/README.md) · [Alpha 4 (Build 9)](releases/build-9/README.md)

[Alpha 2 (Build 7)](https://github.com/MrPJRuiz/sysVoid-OS-Fedora/releases/tag/v0.1.0-alpha.2) · [Checksums](releases/build-7/parts.sha256)

See the [Build 7 test notes](releases/build-7/README.md) or the
[Build 6 release and checksums](releases/build-6/README.md).
The sysVoid Plymouth splash starts after the firmware hands off to the OS.
The first logo shown by UEFI depends on the computer or VM firmware.

### Optional NVIDIA open kernel modules

The live session uses Fedora graphics. On a supported PC, select **Install
NVIDIA open kernel drivers** on the final Plasma Setup screen. Sign in as
the new administrator and approve the installation. To do it later, open
**sysVoid NVIDIA Setup** from the application menu.

If prompted, write down the temporary PIN before restarting. Press a key at
the blue MOK prompt, choose **Enroll MOK → Continue → Yes**, type the PIN
and press Enter. The digits stay hidden. Choose **Reboot**. Leave Secure
Boot enabled. If you skip enrollment and Nouveau loads, the login manager
and Plasma skip the inactive NVIDIA Vulkan driver to prevent an Xwayland
startup hang. Open **sysVoid NVIDIA Setup** to retry.

For manual installation only, check the hardware and package checksums
with `sysvoid-nvidia-install --check`, then run the following in Konsole.

```bash
sudo sysvoid-nvidia-install
```

This opts into RPM Fusion's NVIDIA driver repository for future updates.
It installs NVIDIA's open kernel modules, matching proprietary user-space
libraries and the nvidia-smi tool. The installer uses the local, signed
RPM bundle on the original ISO kernel. Updated kernels need internet access
and matching kernel-devel packages. Each machine generates its own signing key.

With Secure Boot enabled, if the command-line installer reports an unenrolled key,
run this **at the PC** when you are ready to restart.

```bash
sudo mokutil --import /etc/pki/akmods/certs/public_key.der
```

Choose a temporary password. Restart, select **Enroll MOK**, **Continue**,
then **Yes**, enter that password and reboot. Verify the active driver with
`nvidia-smi` and `cat /proc/driver/nvidia/version`. Look for the GPU model
and **Open Kernel Module**. The installer enables the Nouveau fallback
service and never restarts the computer itself.

See [Build 5 verification](releases/build-5/README.md) for earlier module build tests.

### Branding across updates

Since Build 4, the live filesystem includes a local `sysvoid-branding` RPM.
In Build 6 the package includes [the setup artwork](branding/setup-characters.png)
and restores its reference when Plasma Setup is updated.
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

### Hardware compatibility checks

Starting with Build 10, every sysVoid live build runs the
[hardware compatibility suite](tests/hardware-compatibility.md#required-for-every-build)
before staging packages. Install PySide6 Essentials on the build host and run
`bash tests/hardware-compatibility.sh` to check a checkout separately.
The [release checklist](tests/hardware-compatibility.md#required-before-each-release)
also requires fresh installation and reboot testing.

Build 12 uses the [Fedora KDE 45 live ISO](https://download.fedoraproject.org/pub/fedora/linux/releases/45/KDE/x86_64/iso/Fedora-KDE-Desktop-Live-45-1.4.x86_64.iso)
as its package snapshot. The build script checks the input SHA-256, extracts
the EROFS filesystem, applies the KDE branding from this repository,
adds a Plymouth overlay to the live initramfs, and replays the original
hybrid boot layout. Fedora's signed kernel, shim and GRUB are preserved.

On a Linux build host use a new directory on an xattr-capable filesystem
with at least 35 GiB available. The build uses Fedora 45 rpmbuild,
DNF5 with the download command, mingw32-gcc, mingw64-gcc, curl, rpmkeys, rpm2cpio, createrepo_c, Python 3, xz,
Bash, GNU tar and coreutils,
erofs-utils 1.9.4 with SELinux and Zstandard support, GNU cpio, xorriso, setcap and
isomd5sum. The output directory contains the ISO and its SHA-256 file.

```bash
sudo bash scripts/build-live.sh Fedora-KDE-Desktop-Live-45-1.4.x86_64.iso /var/tmp/sysvoid-build12
```

The build resolves the NVIDIA packages against the Fedora live root.
To reuse a previously verified package set, pass `NVIDIA_RPM_DIR` as an
absolute path to the RPM directory. The build verifies package signatures
with the Fedora and RPM Fusion keys from the pinned image.
The output hash varies with package versions, timestamps and filesystem UUIDs. Write the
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
