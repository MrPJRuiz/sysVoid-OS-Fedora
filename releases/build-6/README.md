# sysVoid OS 45 KDE Live · Build 6

This x86_64 test build uses Fedora KDE 45 and kernel `7.2.11-300.fc45.x86_64`.
The complete ISO is 5,101,060,096 bytes. Check its [SHA-256](sysVoid-OS-45-KDE-Live-x86_64-Build-6.iso.sha256)
before writing a USB drive.

## Changes since Alpha 1

- The two sysVoid characters appear on the **Completed!** page of Plasma Setup.
- The branding package restores the setup artwork, splash and desktop defaults
  after relevant Fedora package updates.
- Supported NVIDIA computers can install the bundled 620.85.02 open kernel
  modules and matching proprietary user-space libraries after installing
  sysVoid. See the [installation and Secure Boot steps](../../README.md#optional-nvidia-open-kernel-modules).
  The live session retains Fedora's graphics defaults.

The animated wallpaper, automatic weather location and matching accent
colors remain enabled. [Desktop settings](../../README.md#desktop) explains
the weather requests and how to disable them.

## Installation checks

The Fedora base checksum, embedded media check and all 84 bundled package
signatures passed. The three joined ISO parts matched the original SHA-256.

In a new QEMU/KVM VM, the installer used an empty 48 GiB disk. The installed
system booted with the ISO disconnected, UEFI Secure Boot enabled and SELinux
enforcing. Plasma Setup displayed both characters. Reinstalling the signed
Fedora Plasma Setup package restored the sysVoid artwork automatically.
After reboot, the account and a test file persisted. KDE started with
no failed system or user services, and live weather refreshed again.

![Plasma Setup completion screen](completed.png)

The installed desktop obtained live weather without manual coordinates.
The sunny scene requested `#39a2fb` and Plasma applied RGB 57, 162, 251.
The offline wallpaper tests also passed. VirtIO remained active after the
NVIDIA bundle check. Both the RTX 3090 and RTX 5070 Ti are in the support
list. This VM does not exercise NVIDIA hardware acceleration.

![Installed sysVoid desktop](sun.png)

## Download and verify

If you already have the complete ISO, skip the join step. For the split
download, save all three parts in the same folder. Open a terminal in that
folder and run the commands for your operating system.

### Windows PowerShell

```powershell
cmd /c copy /b sysVoid-OS-45-KDE-Live-x86_64-Build-6.iso.001+sysVoid-OS-45-KDE-Live-x86_64-Build-6.iso.002+sysVoid-OS-45-KDE-Live-x86_64-Build-6.iso.003 sysVoid-OS-45-KDE-Live-x86_64-Build-6.iso
Get-FileHash .\sysVoid-OS-45-KDE-Live-x86_64-Build-6.iso -Algorithm SHA256
```

### Linux

Download both checksum files alongside the three parts.

```bash
sha256sum -c parts.sha256 &&
cat sysVoid-OS-45-KDE-Live-x86_64-Build-6.iso.00{1,2,3} > sysVoid-OS-45-KDE-Live-x86_64-Build-6.iso &&
sha256sum -c sysVoid-OS-45-KDE-Live-x86_64-Build-6.iso.sha256
```

Expected SHA-256 is `50626f846d544569928264476c6f506f00981f301c0a5b7dc90cf6ebe9ec6e1e`.
Write only the verified, joined ISO as a disk image. Writing the image erases
the selected USB drive. Choose **Test this media & start sysVoid OS 45**.
