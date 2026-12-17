# sysVoid OS 45 KDE Live • Build 2

The [SHA-256 checksum](sysVoid-OS-45-KDE-Live-x86_64-Build-2.iso.sha256)
identifies the 4,482,531,328-byte x86_64 ISO.

The live and installed Plymouth splash displays the sysVoid mascot.
Plasma Setup uses a separately framed dawn scene to accommodate its
opening zoom. Plasma Login uses the night scene with KDE's normal blur.
The original desktop artwork and package selection are unchanged.

## Verification

The final ISO passed the media and EROFS checks and booted in QEMU/KVM
with both legacy BIOS and UEFI Secure Boot. A clean installation to a
52 GiB virtual disk booted with the ISO disconnected. The VM reached
Plasma Setup, accepted a new account, displayed the branded login screen
and reached the KDE desktop. Secure Boot was enabled and SELinux was
enforcing after login. The 1280 × 800 VM displayed the full wordmark on
the setup landing screen. Physical hardware was not tested.

Fedora's kernel, shim and GRUB binaries matched the upstream ISO byte for
byte. The firmware entry still uses Fedora's name and signed boot path.
Future Fedora updates to Plymouth or Plasma Setup may replace branding
files supplied by those packages.
