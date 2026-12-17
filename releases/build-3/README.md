# sysVoid OS 45 KDE Live • Build 3

The [SHA-256 checksum](sysVoid-OS-45-KDE-Live-x86_64-Build-3.iso.sha256)
identifies the 4,482,531,328-byte x86_64 ISO. Its embedded media check passed.

## Live network verification

On December 17, 2026 a fresh QEMU/KVM live session booted with UEFI,
virtio networking and user-mode NAT. The default sysVoid Live wallpaper
had weather enabled and an empty location field. No coordinates were entered.

1. Plasma logged an automatic forecast with weather code 0 at 07:00:07 UTC.
   It selected the night scene and the purple accent `#6b368e`.
2. Turning weather off and applying the change displayed the daytime
   scene and blue accent based on the VM clock.
3. Turning weather back on fetched another automatic forecast at 07:01:32 UTC.
   The night scene returned. Plasma's kdeglobals reported RGB 107, 54, 142,
   matching the wallpaper's requested accent.

To repeat the checks, open **Desktop and Wallpaper** and toggle live weather.
Use these commands in the live session to check the results.

```sh
journalctl --user -b | grep 'sysVoid weather'
grep '^AccentColor=' ~/.config/kdeglobals
```

The test verified the live lookup and color changes. It did not establish
city accuracy or cover a full 30-minute refresh interval. The offline Qt
tests use simulated responses for rain, snow, fog and service failures.
