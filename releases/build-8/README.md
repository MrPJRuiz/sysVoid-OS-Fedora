# sysVoid OS 45 KDE · Alpha 3 (Build 8)

[Download the release files](https://github.com/MrPJRuiz/sysVoid-OS-Fedora/releases/tag/v0.1.0-alpha.3)

## Download and verify

Save the three numbered parts, `parts.sha256` and the ISO checksum in one
empty folder. The complete ISO is 5,839,192,064 bytes. Only the joined ISO
can be written to a USB drive. Leave the source archives on GitHub.

### Windows PowerShell

Open PowerShell in that folder. This checks each part, creates a new ISO
and verifies it against the full checksum.

```powershell
$iso = 'sysVoid-OS-45-KDE-Live-x86_64-Build-8.iso'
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
iso=sysVoid-OS-45-KDE-Live-x86_64-Build-8.iso
sha256sum -c parts.sha256 &&
  (set -C && cat "$iso".00{1,2,3} > "$iso") &&
  sha256sum -c "$iso.sha256"
```

Expect SHA-256 `737e9f55cdeafa1f85c4109585ccd529d0066a238f12b970f19560f74e5d031f`.
Use Fedora Media Writer to write the verified image to a spare 8 GB or
larger USB drive. Writing erases the selected drive. Back up important
data before installing this alpha. Try the live desktop first.

## Changes since Alpha 2

- Python 3.15.3 and Wine 12.0-rc2 with local Mono 11.3.0 and Gecko 2.47.4.
- DXVK 3.2.1 and VKD3D-Proton 3.2 with device checks and WineD3D fallback
  for Direct3D 8–11. Direct3D 12 still requires Vulkan.
- A graphics stack refresh and optional NVIDIA setup actions described below.
- A startup ordering fix for the KDE Baloo file indexer. On the first
  test installation Plasma could drop the indexing job during login.
  The new systemd drop-in orders Baloo after the workspace starts.

The development image was assembled from the verified Build 7 filesystem
with the Build 8 changes. The [ISO checksum](sysVoid-OS-45-KDE-Live-x86_64-Build-8.iso.sha256)
identifies Alpha 3. See [setup and test commands](../../README.md#build-8-for-x86_64).

## NVIDIA refresh

The image includes [NVIDIA Setup options](../../README.md#cuda-physx-and-dlss)
for the CUDA runtime and PhysX for Wine, which download on request, plus
DLSS support through DXVK-NVAPI. The refreshed ISO passed the embedded
media check and filesystem verification. The RTX 3090 tests used an
updated installation. The virtual GPU cannot exercise the NVIDIA hardware
or the Secure Boot enrollment path for that driver.

## Physical RTX 3090 tests · 17 December 2026

[Published measurements and features](https://www.sysvoid.com/sysvoid-os-features-benchmarks/#results)
· [Nine final runs and GPU samples summarized by run](rtx3090.csv)

The test PC used an i7-14700KF, 16 GB RAM and driver 620.85.02.
Each row represents one windowed run without external overlays. Unity
Spaceship used High quality and DLSS Performance at 50% on each axis.
The 1440p and 4K Spaceship tests used GPU-backed virtual displays.
Evercold used DX11 and reported Balanced even with a Performance request
and a 50% scaling override. NGX recommended half the output width and
height. Actual internal resolution can vary. GPU readings cover the
whole board at 500 ms intervals, including startup and shutdown.

Run `bash tests/nvidia-runtimes.sh` after installing the two optional
runtimes. On the test PC, CUDA allocated and released GPU memory and
the default Wine prefix contained PhysX 9.26.0703 and both loaders.

## Installation checks

[Live session](screens/live.webp) · [Installation](screens/installed.webp) ·
[First boot](screens/firstboot.webp) · [Setup](screens/setup.webp) ·
[Login](screens/login.webp) · [Installed desktop](screens/desktop.webp)

The image passed the media check. A fresh UEFI installation to a 64 GiB
disk booted without the ISO and completed Plasma setup. After another
restart the user signed in to KDE with Secure Boot enabled, SELinux enforcing
and working internet access. No failed system units or SELinux access
denials were reported at the end of the tests.

- The test account and a file in its home directory persisted across
  different boot IDs. The Baloo indexer started on both logins, with
  zero files failing to index. Plasma and Xwayland responded. Live
  weather selected the sunset scene and the matching orange accent.
- The installed Wine launcher, NVAPI DLLs, NVIDIA setup helpers and
  Baloo drop-in matched their hashes in the release filesystem.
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

These VM checks exercise device creation. WineD3D
does not provide a Direct3D 12 implementation.
