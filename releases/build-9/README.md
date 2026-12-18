# sysVoid OS 45 KDE · Alpha 4 (Build 9)

[Download the release files](https://github.com/MrPJRuiz/sysVoid-OS-Fedora/releases/tag/v0.1.0-alpha.4)

## Download and verify

Save the three numbered parts, `parts.sha256` and the ISO checksum in one
empty folder. The complete ISO is 5,838,929,920 bytes. Only the joined ISO
can be written to a USB drive. Leave the source archives on GitHub.

### Windows PowerShell

Open PowerShell in that folder. This checks each part, creates a new ISO
and verifies it against the full checksum.

```powershell
$iso = 'sysVoid-OS-45-KDE-Live-x86_64-Build-9.iso'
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
iso=sysVoid-OS-45-KDE-Live-x86_64-Build-9.iso
sha256sum -c parts.sha256 &&
  (set -C && cat "$iso".00{1,2,3} > "$iso") &&
  sha256sum -c "$iso.sha256"
```

Expect SHA-256 `6c75db8f5da9f8686f0a649559a262fc756db1f6f2dc05160df1b5f52ccaf425`.
Use Fedora Media Writer to write the verified image to a spare 8 GB or
larger USB drive. Writing erases the selected drive. Back up important
data before installing this alpha. Try the live desktop first.

## Changes since Alpha 3

- Wine on KDE can now read missing Xwayland monitor metadata from the
  matching kernel display connector. The helper leaves existing EDID data
  alone and skips displays without valid data.
- With the NVIDIA kernel module loaded, the Wine launcher sets
  `no_descriptor_heap` before the Direct3D 12 probe. This avoids a GPU
  fault seen with VKD3D-Proton 3.2 on our RTX 3090. The launcher preserves
  existing VKD3D flags. Set `SYSVOID_WINE_DESCRIPTOR_HEAP=auto` to skip
  the workaround for a particular application.
- The [RTXPT test instructions](../../tests/rtxpt/README.md) cover the
  Windows compatibility builds used in our [RTX 3090 benchmarks](https://www.sysvoid.com/sysvoid-os-features-benchmarks/#nvidia-rtx).
  The original NVIDIA samples still triggered driver faults in testing.
  The ISO does not include the samples or their assets.

The image keeps the Fedora KDE 45 base, automatic wallpaper and color changes,
Wine 12.0-rc2, local Mono and Gecko, DXVK 3.2.1 and VKD3D-Proton 3.2.
NVIDIA driver setup remains optional. With Secure Boot enabled, installing
the driver requires enrolling a key at reboot. CUDA and PhysX are optional
downloads. See the [setup guide](../../README.md#cuda-physx-and-dlss).

## Installation checks

[Live desktop](screens/live.webp) · [Installation](screens/installed.webp) ·
[First boot](screens/firstboot.webp) · [Setup](screens/setup.webp) ·
[Login](screens/login.webp) · [Desktop after reboot](screens/desktop.webp)

We verified the Fedora input checksum and embedded media check, installed
offline to a blank 64 GiB QEMU/KVM disk, removed the ISO and completed
Plasma setup online. After a second disk boot we confirmed Secure Boot,
SELinux enforcing, Btrfs, Xwayland, Baloo, the sysVoid live wallpaper and
the dark scheme with its wallpaper accent. No system or user units failed.

The installed Wine launcher, monitor helper, NVAPI libraries and NVIDIA
setup tools matched the expected hashes. Wine, Mono and Gecko ran 32-bit
and 64-bit programs in a new Wine prefix. Python 3.15.3 created a virtual
environment and loaded SSL, SQLite and Expat.

The [Direct3D test](../../tests/direct3d.sh) created 32-bit and 64-bit
D3D11 and D3D12 devices using DXVK and VKD3D-Proton in probe mode. Automatic
selection used WineD3D for D3D11 on the software GPU and with Vulkan
disabled. The first test harness expected a different DXVK log prefix.
We reran the suite with the repository version and it passed.

The VM reached sysvoid.com and received weather, sunrise and sunset data
from Open-Meteo. We verified the offline NVIDIA package checksums and
the SELinux label for 32-bit Wine. The virtual GPU uses Mesa llvmpipe.
Hardware acceleration, DLSS and MOK enrollment were outside this VM test.
The physical RTX 3090 results linked above used the launcher changes on
an existing installation.
