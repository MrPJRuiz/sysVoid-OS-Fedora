# sysVoid OS 45 KDE Live • Build 1

The x86_64 image is 4,480,630,784 bytes. The [SHA-256 file](sysVoid-OS-45-KDE-Live-x86_64-Build-1.iso.sha256)
identifies the tested binary. The source snapshot is `c7b8498`. The
image uses Fedora KDE 45-1.4, Plasma 6.8.1 and kernel 7.2.11-300.fc45.

## Verification

Place the checksum next to the ISO and run this from that directory.

```sh
sha256sum -c sysVoid-OS-45-KDE-Live-x86_64-Build-1.iso.sha256
```

Use a spare USB drive of at least 8 GB. Write the image directly with a
disk imaging tool. The ISO exceeds the single-file limit of FAT32.
Boot the USB and choose the media test. Close Welcome to explore the
desktop without installing.

## VM checks

The image passed the embedded media check and EROFS decompression test.
QEMU/KVM reached the live KDE desktop under legacy BIOS and UEFI with
Secure Boot. SELinux was enforcing. The UEFI VM installed onto a blank
52 GiB VirtIO disk, booted with the ISO disconnected, completed Plasma
Setup and reached the branded desktop. The sysVoid Live settings page
opened with the location blank.

In the offline live session the clock change from night to
noon switched the background and changed the accent from `#6b368e` to
`#037df7`. Weather effects were tested with simulated conditions.

Fedora's original signed boot components, kernel and live initramfs are
preserved. The early boot splash and UEFI entry retain Fedora branding.
The first-run wizard and login screen use the stock background.
Fedora remains the package and update provider. No physical hardware or online
weather service was used in the VM tests.
