# Build 10 hardware compatibility review

The changes below are in the development source. The published Alpha 4
image is unchanged. The live PC and VM ran staged scripts in separate
Wine prefixes without replacing their installed drivers or launchers.

| Area | Behavior under review | Evidence |
| --- | --- | --- |
| Reboot | PCI cold reset requires physical UEFI, Gigabyte Z790 AORUS ELITE AX, BIOS FQb and the expected default reboot settings. Kernel overrides and opt-out files take precedence. | Matched the live service to source. Exercised the matching path and eight exclusion or repeat cases with simulated sysfs. |
| Driver setup | Only supported NVIDIA display devices qualify. Decline mixed supported and unsupported cards, foreign bindings such as vfio-pci, explicit driver overrides, live sessions and missing hardware. | Setup probe and installer checks on the RTX 3090 and the VM. Simulated mixed cards, audio-only functions, Intel, AMD and passthrough. |
| Graphics recovery | Require the sysVoid driver installation marker. Respect nomodeset. Inspect all display devices before loading Nouveau or disabling an inactive NVIDIA Vulkan driver. Keep an active NVIDIA card visible. | Simulated skipped enrollment, repeat runs, stale state, driver overrides, user filters and simultaneous Nouveau and NVIDIA. No physical enrollment changes. |
| Wine | Check Vulkan driver identity before adding the NVIDIA descriptor workaround. If eligible adapters have different drivers, skip automatic selection unless VKD3D_FILTER_DEVICE_NAME isolates NVIDIA. Manual VKD3D_CONFIG flags remain available. Only apply opted-in NVAPI overrides when an NVIDIA Vulkan device is visible. | Simulated integrated, discrete, hybrid, software and virtual adapters. Checked failed probes and customized prefixes. |
| Displays | Preserve existing EDID, skip invalid or ambiguous connectors and continue when one disconnects. | Synthetic multi-monitor tests and physical display helper smoke test. |
| Desktop | Existing branding hooks change artwork and labels. The Baloo drop-in orders indexing after Plasma. Only the primary containment drives automatic theme changes. | Reviewed branding, Plasma and startup files. Wallpaper tests cover transitions, weather, offline operation and location settings. Verified Plasma, KWin and Baloo on the running VM. |

## Runs on December 17, 2026

- Physical Fedora 45 installation, RTX 3090 with NVIDIA 620.85.02. All four
  Direct3D 11 and 12 pixel tests passed at 32 and 64 bits, 4096/4096 pixels
  each. Both DX12 logs confirmed no_descriptor_heap. No new NVIDIA Xid
  during testing.
- Installed Alpha 4 QEMU/KVM guest with virtio graphics. The candidate
  launcher selected WineD3D and both D3D11 device tests succeeded. The
  NVIDIA installer check found no supported card.
- No firmware changes, warning filters or new motherboard quirks.
  The GIGABYTE certificate and I²C messages are outside this change.

## Required for every build

Starting with Build 10, both scripts/build-live.sh and the KDE-Desktop-Live
profile in kiwi/kiwi-build run this suite before staging packages. Any test
failure or missing dependency stops the build. Install PySide6 Essentials
on the Fedora build host for the offscreen wallpaper tests. When running
as root, make the checkout readable by the invoking sudo user or nobody.
The tests run unprivileged with a temporary home directory. The recovery
test uses fake sysfs and a stub module loader.

Run the same checks locally from the repository root.

```bash
bash tests/hardware-compatibility.sh
```

## Required before each release

Record the image checksum, test hardware, results and any untested cases in
the build notes. Do not publish with failed checks. Keep simulation results
separate from physical tests. For changes to graphics or boot behavior,
repeat the affected tests on physical hardware and record the kernel and
driver versions.

Test a fresh ISO install and reboot with Secure Boot enabled. Check driver
enrollment and recovery on spare equipment. Exercise real Intel and AMD
GPUs, NVIDIA hybrid laptops with both render paths, passthrough, docking
and monitor hotplug. On hybrid systems check which GPU the game actually
uses. An ambiguous selection leaves the automatic descriptor workaround
off. If a game needs it, set VKD3D_CONFIG=no_descriptor_heap for that game
or append the flag to the existing configuration. Synthetic tests cannot
establish driver stability or performance on those machines.

## Build 10 desktop checks

- On a disposable standard-layout installation, make a checkpoint and add
  marker files under both /etc and /home. Boot the recovery entry, check that
  only the home marker remains, restore, and reboot to the normal root. Confirm
  the displaced root still exists. Exercise DNF and offline updates, check the
  matching boot files, free space and rotation, and confirm the normal GRUB
  default stays unchanged. Check that unsupported disks are skipped.
- Open trusted EXE and MSI fixtures from Dolphin. Check separate prefixes, KDE
  shortcuts, update and uninstall behavior, and the existing graphics fallback.
- Test gaming mode on AC, battery, power saver and systems without profile
  support. Check the effective CPU and I/O weights, cache writes, profile
  restoration and process cleanup after normal exit and explicit service stop.
  Compare matched, warmed runs with and without the policy. Keep overlays off.
