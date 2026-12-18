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

## Repeat the automated checks

Run from the repository root as a normal user on Fedora with the desktop
test dependencies installed. The graphics recovery test uses fake sysfs
and a stub module loader.

```bash
set -e
python3 -B tests/pci-reset.py
bash tests/nvidia-fallback.sh
python3 -B tests/wine-renderer.py
python3 -B tests/wine-edid.py
python3 -B tests/wallpaper.py
```

## Before releasing Build 10

Test a fresh ISO install and reboot with Secure Boot enabled. Check driver
enrollment and recovery on spare equipment. Exercise real Intel and AMD
GPUs, NVIDIA hybrid laptops with both render paths, passthrough, docking
and monitor hotplug. On hybrid systems check which GPU the game actually
uses. An ambiguous selection leaves the automatic descriptor workaround
off. If a game needs it, set VKD3D_CONFIG=no_descriptor_heap for that game
or append the flag to the existing configuration. Synthetic tests cannot
establish driver stability or performance on those machines.
