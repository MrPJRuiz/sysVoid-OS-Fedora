# sysVoid OS 45 KDE Build 5

Internal x86_64 test image, 5,046,272,000 bytes. The [SHA-256 file](sysVoid-OS-45-KDE-Live-x86_64-Build-5.iso.sha256)
matches the local and NAS copies. The embedded media check passed.

## NVIDIA support

The image carries 84 signed RPMs for kernel `7.2.11-300.fc45.x86_64`.
NVIDIA 620.85.02 combines [open kernel modules](https://github.com/NVIDIA/open-gpu-kernel-modules)
with proprietary user-space components packaged by RPM Fusion. Allow
several GiB of free space for installation and compilation.

The live desktop retains Fedora graphics. On an installed system run
`sysvoid-nvidia-install --check` first, then `sudo sysvoid-nvidia-install`
to opt in. Updated kernels require internet access. Follow the
[Secure Boot steps](../../README.md#optional-nvidia-open-kernel-modules)
if the key is unenrolled, even if the installer only prints the key status.

## Checks and limitations

- Booted KDE in a disconnected VM with Secure Boot enabled and SELinux
  enforcing. The hardware check left the virtual display alone. No private
  signing key was present on the image.
- For an offline compilation test only, a disposable copy of the installer
  bypassed the live session and hardware checks. The first transaction ran
  short of space. After increasing the VM's temporary /run filesystem to
  6 GiB, installation and compilation completed. The module reported
  version 620.85.02, Dual MIT/GPL and a local signer. This test did not
  exercise a fresh disk install or GPU acceleration.
- On a physical RTX 3090 system running kernel 7.3.9-300.fc45.x86_64,
  all five module signatures verified against the local certificate.
  Secure Boot enrollment, reboot and runtime testing remain pending.
