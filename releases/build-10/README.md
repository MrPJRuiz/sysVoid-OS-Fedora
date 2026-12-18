# sysVoid OS 45 KDE · Alpha 5 (Build 10)

[Download the release files](https://github.com/MrPJRuiz/sysVoid-OS-Fedora/releases/tag/v0.1.0-alpha.5)

## Download and verify

Save the three numbered parts, `parts.sha256` and the ISO checksum in one
empty folder. The complete ISO is 5,840,044,032 bytes. Only the joined ISO
can be written to a USB drive. Leave the source archives on GitHub.

### Windows PowerShell

Open PowerShell in that folder. This checks each part, creates a new ISO
and verifies it against the full checksum.

```powershell
$iso = 'sysVoid-OS-45-KDE-Live-x86_64-Build-10.iso'
$parts = '.001','.002','.003' | ForEach-Object { "$iso$_" }
foreach ($part in $parts) {
    $hash = (Get-FileHash -LiteralPath $part -Algorithm SHA256 -ErrorAction Stop).Hash
    if ((Get-Content parts.sha256) -notcontains "$hash  $part") { throw "Check $part" }
}
$out = [IO.File]::Open((Join-Path $PWD $iso), 'CreateNew')
try {
    foreach ($part in $parts) {
        $inputFile = [IO.File]::OpenRead((Join-Path $PWD $part))
        try { $inputFile.CopyTo($out) } finally { $inputFile.Dispose() }
    }
} finally { $out.Dispose() }
if ((Get-FileHash $iso).Hash -ne ((Get-Content "$iso.sha256") -split ' ')[0]) { throw 'ISO verification failed' }
Write-Output 'ISO verified'
```

### Linux (Bash)

```bash
iso=sysVoid-OS-45-KDE-Live-x86_64-Build-10.iso
sha256sum -c parts.sha256 &&
  (set -C && cat "$iso".00{1,2,3} > "$iso") &&
  sha256sum -c "$iso.sha256"
```

Expect SHA-256 `313a4fa7f24f86aaefd43bb20a928cf4e1c87cc714109eb9eff78b789482a2b6`.
Use Fedora Media Writer to write the verified image to a spare 8 GB or
larger USB drive. Writing erases the selected drive. Back up important
data before installing this alpha. Try the live desktop first.

## Changes since Alpha 4

- On the standard installed Btrfs layout, sysVoid can save the system root and matching boot files before DNF5 transactions, offline PackageKit updates and NVIDIA setup. Read the [recovery instructions](../../README.md#recovery). Personal files remain shared and need a separate backup.
- Open trusted EXE and MSI files from Dolphin. Manage Windows Applications keeps installers in separate Wine environments and lets you run updates and uninstallers. Wine programs can access your personal files.
- Games can temporarily request Fedora’s performance profile on AC power and reuse shader caches. Use `sysvoid-game %command%` in Steam. The Steam client is a separate download.
- Fedora supplies the joystick modules and controller access rules. Pair Bluetooth controllers in KDE or connect a compatible USB pad.
- The wallpaper shares an animation clock. Wine can reuse successful graphics checks for two minutes on eligible single-GPU systems. An idle iSCSI service no longer delays login on unconfigured machines.
- Graphics workarounds check the hardware before running. NVIDIA setup remains optional. Secure Boot can require key enrollment. The original NVIDIA RTXPT samples can still trigger driver faults. Our [benchmarks](https://www.sysvoid.com/sysvoid-os-features-benchmarks/#results) use compatibility builds.

## Installation checks

[Live session](screens/live.webp) · [Installer](screens/installed.webp) · [First boot](screens/firstboot.webp) · [Setup](screens/setup.webp) · [Login](screens/login.webp) · [Desktop](screens/desktop.webp) · [Reboot](screens/reboot.webp)

We installed offline on a blank 90 GiB KVM disk, removed the ISO and finished setup online. Secure Boot and SELinux enforcing stayed enabled. Wine 12.0-rc2, Mono, Gecko, DXVK 3.2.1, VKD3D-Proton 3.2 and WineD3D fallback passed checks with software graphics. We also checked Python 3.15.3, weather data, KDE indexing and the bundled NVIDIA package checksums. A signed package transaction created a recovery point. The VM rebooted to Plasma login. Install available Fedora updates after setup.

A virtual controller passed SDL3 and Windows XInput tests. Physical controllers, Bluetooth reconnect and laptop battery behavior still need hardware testing. On an existing RTX 3090 installation updated to Build 10, 32-bit and 64-bit Direct3D 11 and 12 tests each rendered 4,096 correct pixels after reboot.

See the [hardware report](../../tests/hardware-compatibility.md) and [development benchmark data](benchmarks/). Evercold and NVIDIA include both runs per resolution. These measurements predate the final ISO.
