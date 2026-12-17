# sysVoid OS 45 KDE Live · Build 7

The image uses Fedora KDE 45, kernel 7.2.11-300.fc45.x86_64 and the signed
NVIDIA 620.85.02 RPM bundle. [SHA-256 checksum](sysVoid-OS-45-KDE-Live-x86_64-Build-7.iso.sha256)

## Changes

- Plasma Setup hides the manual theme page. Local sunrise and sunset drive
  the light and dark styles. The wallpaper supplies the accent and local
  weather effects.
- On compatible hardware, the final setup page offers the NVIDIA open
  kernel modules. Approve installation at first administrator sign-in.
  A temporary PIN and instructions appear when enrollment is needed.
  The launcher also contains **sysVoid NVIDIA Setup**.
- When Nouveau is bound, a boot service prepares a Vulkan driver exclusion
  before Plasma Login starts. It prevents the inactive NVIDIA library from
  opening Xwayland's own display while Xwayland is starting. The setting
  lives in /run and is recreated on each applicable boot.
- The NVIDIA Settings autostart loads a saved profile only when the NVIDIA
  module is present and the user has a nonempty ~/.nvidia-settings-rc.
  Opening NVIDIA Settings manually remains available.
- On physical Gigabyte Z790 AORUS ELITE AX boards with BIOS FQb, the
  sysvoid-efi-reset service selects the EFI restart method when Linux
  defaults to ACPI. It leaves other machines, virtual machines and explicit
  reboot kernel options alone. To opt out, create the empty file
  /etc/sysvoid/disable-efi-reset before boot. No firmware is flashed.

## Refresh verification

The RTX 3090 desktop skipped NVIDIA Settings with no saved profile and
loaded a temporary test profile successfully. Both user and system service
managers reported no failures. Linux accepted the EFI reset selection on
the physical board. A physical reboot is still needed to verify that the
machine completes a warm restart. The shutdown journal alone did not
identify where the previous restart stopped.

The installed VM retained its ACPI reset method. The refreshed ISO passed
the media check and booted to the KDE desktop with Secure Boot enabled.
Both sysVoid boot services were enabled in the live session and the VM
still used ACPI. The installation
and skipped enrollment tests below refer to the original Build 7 ISO.

## Original Build 7 VM verification

The ISO passed checkisomd5 and a fresh UEFI installation to an empty 64 GiB
QEMU disk. The virtual GPU skipped the NVIDIA option. On a disposable overlay
the setup component ran under the plasma-setup account with simulated RTX 3090
PCI identification. It displayed the option and saved and cleared the selection.

The installed helper built the real open modules, checked their signatures
against the machine key and queued a real MOK request. The VM timed out at
the blue prompt. Secure Boot remained enabled and mokutil confirmed the key
was not enrolled. The recovery service saw a simulated Nouveau binding
in a private mount namespace. The VM continued rendering through VirtIO.

The login screen, desktop, panel, sysVoid Live wallpaper and recovery dialog
appeared. Xwayland answered xdpyinfo at 1280×800. Vulkan reported that it
skipped the NVIDIA driver. The same checks passed after dismissing recovery.
This test exposed an NVIDIA Settings autostart failure when the driver
was unloaded. The refreshed image includes the startup conditions above.

Run [the fixture test](../../tests/nvidia-fallback.sh) without privileges.
Run [the session checks](../../tests/check-graphics.sh) from a logged-in
fallback desktop. Physical NVIDIA initialization, display output on the
RTX 3090 and successful firmware enrollment still require hardware testing.
