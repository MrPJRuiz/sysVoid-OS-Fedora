# sysVoid OS 45 KDE • PCI reset refresh

Use Build 7 for new installations. Builds 1–6 are archived variants
with the restart service added. Original release checksums apply only
to the original images. Run `sha256sum -c SHA256SUMS` in the directory
containing all seven refreshed ISOs to verify them.

The service selects PCI cold reset on the Gigabyte Z790 AORUS ELITE AX
with BIOS FQb when booted via UEFI with default ACPI cold reset.
The physical test PC completed two restarts using this setting.
Virtual machines retain their normal restart behavior.

All seven images passed media checks and reached the live KDE desktop
in QEMU. Builds 1–6 logged GRUB syntax errors before the boot menu.
Build 1 reached KDE on a second attempt with 5 GiB of RAM after the
first test timed out. These tests cover live boot only.

Existing installations can use `sudo bash scripts/install-pci-reset.sh`
from the updated source checkout. The service checks the hardware at
the next boot. To opt out, create /etc/sysvoid/disable-pci-reset.
