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

## Final Build 10 checks on December 18, 2026

- ISO SHA-256 `313a4fa7f24f86aaefd43bb20a928cf4e1c87cc714109eb9eff78b789482a2b6`.
  Media verification and the saved copy's checksum passed.
- KVM, 6 GiB RAM, four vCPUs, virtio graphics, Secure Boot and enforcing
  SELinux. Installed offline to a blank disk, booted online without the
  ISO, completed setup and signed in. Wine, Mono, Gecko, both Direct3D
  APIs, software fallback, online weather and the NVIDIA bundle checksum
  passed. A signed package reinstall created a checkpoint. The VM then
  rebooted to Plasma login. Discover offered updates on the pinned Fedora base.
- A virtual gamepad passed both SDL3 and Wine XInput tests. Two game launches
  reused one cache directory and restored Balanced. Battery tests used mocks.
  No physical controller, laptop or network storage target was available.
- A 64 MiB sample of libraries and zero pages in a separate VM zram device
  took a median 86 ms with both lzo-rle and lz4, using 29.91 and 30.98 MiB
  respectively. Zstd used 23.29 MiB and took 208.9 ms. Kept Fedora defaults.
  This microbenchmark does not measure game frame times.
- The physical RTX 3090 PC rebooted with its installed 7.3.9 kernel, Secure
  Boot and NVIDIA 620.85.02. The Plasma login service started 9.21 seconds
  after kernel start, previously 16.45. Total startup including firmware
  was 35.85 seconds, previously 35.73. Network-dependent services still
  waited for connectivity. This is a single boot comparison. All four
  32/64-bit Direct3D 11/12 pixel tests passed, 4096/4096 each.
  The performance profile worked in the desktop session. A standalone SSH
  launch could not request the optional profile and continued without it.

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
- Confirm the NetworkManager dispatcher passes configured iSCSI targets,
  active sessions, and other events through to Fedora. Compare the graphical
  startup chain before and after a reboot. Verify remote storage on a host
  with an actual target before claiming coverage of that configuration.

### Gamepad smoke test

On the build host, compile the Windows test with
`x86_64-w64-mingw32-gcc tests/controller-xinput.c -o controller.exe -lxinput`.
Place it next to `controller.py` on a disposable x86_64 VM with an active
KDE desktop, a ready Wine prefix and no other controllers attached. Run
`python3 controller.py` as the desktop user. The test creates a temporary
virtual Xbox-style pad via uinput and exercises press, release and stick
movement in SDL3 and Windows XInput. Require both PASS lines and exit code
zero. Never grant global input-device access to make this test pass.

Separately check USB hotplug, Bluetooth pairing and reconnect, vibration
and suspend/resume on physical devices. Check that a discharging controller
does not disable the performance profile on AC power.
