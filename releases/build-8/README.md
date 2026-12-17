# sysVoid OS 45 KDE · Build 8 graphics refresh

The development image was assembled from the verified Build 7 filesystem
with the Build 8 changes. The [ISO checksum](sysVoid-OS-45-KDE-Live-x86_64-Build-8.iso.sha256)
identifies the tested image. See [setup and test commands](../../README.md#build-8-for-x86_64).

## Post-reboot VM checks

The image passed the media check. A fresh UEFI installation to a 64 GiB
disk booted without the ISO and completed Plasma setup. After another
restart the user signed in to KDE with Secure Boot enabled, SELinux enforcing
and working internet access. No failed system units or SELinux access
denials were reported at the end of the tests.

- Both Python commands reported 3.15.3. SSL, SQLite and Expat imported and a
  virtual environment created without pip ran Python 3.15.3.
- Wine 12.0-rc2 initialized a new default prefix. Windows command processing,
  Wine Mono and Wine Gecko passed the 32-bit and 64-bit tests.
- The VM provided Mesa software rendering. Automatic selection used WineD3D.
  Allowing software Vulkan with the diagnostic probe produced successful
  32-bit and 64-bit Direct3D 11 devices with DXVK 3.2.1 and Direct3D 12
  devices with VKD3D-Proton 3.2.
- With the Vulkan driver path set to a nonexistent file in the same prefix,
  automatic selection returned to WineD3D for both Direct3D 11 tests.

These checks exercise device creation. Physical GPU performance, individual
games and hardware-specific driver behavior remain unverified. WineD3D
does not provide a Direct3D 12 implementation.
