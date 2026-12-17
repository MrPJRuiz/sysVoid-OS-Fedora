# sysVoid OS 45 KDE Live • Build 4

The [ISO checksum](sysVoid-OS-45-KDE-Live-x86_64-Build-4.iso.sha256)
identifies the 4,482,531,328-byte test image. This is a development build.
The public Alpha 1 release remains Build 3.

## Checks on December 17, 2026

- The embedded media check passed. The image booted in QEMU/KVM
  with UEFI Secure Boot enabled and SELinux enforcing.
- In the disposable live VM, the kernel hook restored the sysVoid name
  after replacing /etc/os-release with Fedora's stock symlink.
- In a separate live boot, [the RPM test](../../tests/branding.sh)
  installed the signed Fedora 45 release update from 45-13 to 45-14
  and reinstalled Fedora logos, spinner, KDE defaults and Welcome.
  The transaction trigger restored the OS name, boot theme and desktop
  defaults automatically. Fedora's vendor identity remained intact.
  A second refresh made no changes.
- In a disposable extracted filesystem, replacing Plasma Setup 6.8.1
  with 6.8.4 restored the setup artwork path. That file replacement test
  skipped dependency resolution because the newer Qt packages were absent.
  It did not run the setup wizard.
- The existing physical installation received the same RPM as the ISO.
  The package verified, and running both hooks preserved all eleven
  previously repaired files. No kernel update or reboot was forced.

## Repeating the RPM test

Use a disposable Build 4 live VM. Mount a read-only folder or test disk
with Fedora 45 x86_64 or noarch RPMs for fedora-release-common,
fedora-release-kde-desktop, fedora-release-identity-kde-desktop,
fedora-logos, plymouth-theme-spinner, kde-settings,
kde-settings-plasmalogin and plasma-welcome-fedora.
Run `sudo bash tests/branding.sh /path/to/rpms` from a checkout in that VM.
The test changes packages in the live overlay. Discard it after testing.

The archived local RPM is `sysvoid-branding-1.0-1.noarch.rpm` with SHA-256
`9e104b087a67a15860d5c67e3f36fcae8a2461f740bc30166a3a1a95553acc13`.
The build uses digest verification for this locally built package alone.
It leaves the system's Fedora signature policy unchanged.
