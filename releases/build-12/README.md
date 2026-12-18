# sysVoid OS 45 KDE · Alpha 6 (Build 12)

[Download the release files](https://github.com/MrPJRuiz/sysVoid-OS-Fedora/releases/tag/v0.1.0-alpha.6)

## Download and verify

Save the three numbered parts, `parts.sha256` and the ISO checksum in one
empty folder. The complete ISO is 5,906,694,144 bytes. Only the joined ISO
can be written to a USB drive. Leave the source archives on GitHub.

### Windows PowerShell

Open PowerShell in that folder. This checks each part, creates a new ISO
and verifies it against the full checksum.

```powershell
$iso = 'sysVoid-OS-45-KDE-Live-x86_64-Build-12.iso'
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
iso=sysVoid-OS-45-KDE-Live-x86_64-Build-12.iso
sha256sum -c parts.sha256 &&
  (set -C && cat "$iso".00{1,2,3} > "$iso") &&
  sha256sum -c "$iso.sha256"
```

Expect SHA-256 `b180ab956357546b734d83863b53e46e64df394c26d248972f23723c2cb6c2db`.
Use Fedora Media Writer to write the verified image to a spare 8 GB or
larger USB drive. Writing erases the selected drive. Back up important
data before installing this alpha. Try the live desktop first.

## Changes since Alpha 5

- Plasma searches installed applications, settings and files without querying the software catalog by default. Open Discover to install software or enable Software Center in Plasma Search to restore those suggestions.
- Desktop animations default to half their former duration. The live wallpaper redraws slow-moving clouds less often while keeping the same travel time.
- KDE launchers for Windows programs use named icons from EXE previews or Windows shortcuts when available. Reopening a program skips unnecessary shortcut rewrites.
- Wine connects DLSS components automatically for compatible RTX hardware and drivers. Select DLSS in supported games. Manual DLL overrides take priority.
- Evercold's display helper uses a shorter GPU label to preserve the settings passed to the game. This workaround requires one eligible GPU and the default DXVK configuration.

## Installation checks

[Live session](screens/live.webp) · [Disk layout](screens/review.webp) · [Installer](screens/installed.webp) · [First boot](screens/firstboot.webp) · [Setup](screens/setup.webp) · [Login](screens/login.webp) · [Welcome](screens/welcome.webp) · [Desktop](screens/desktop.webp) · [Windows icon search](screens/icon.webp) · [Reboot](screens/reboot.webp)

We installed offline on a blank 90 GiB KVM disk with 6 GiB RAM, four virtual CPUs and virtio graphics. We removed the ISO, enabled networking and completed first-run setup. The first Windows shortcut displayed its embedded icon in Plasma search before reboot or a manual cache refresh. The installed kernel was 7.2.11-300.fc45.x86_64. Install available Fedora updates after setup.

After reboot, Secure Boot stayed enabled and SELinux stayed enforcing. Plasma, KWin, Xwayland, indexing, automatic colors, Python 3.15.3 and online weather checks passed. We verified the bundled NVIDIA files and tested Wine 12.0-rc2, Mono, Gecko, DXVK 3.2.1, VKD3D-Proton 3.2 and automatic WineD3D fallback in 32-bit and 64-bit programs. A virtual controller passed SDL3 and Wine XInput tests. The gaming profile returned to its original setting. We created and listed a recovery checkpoint without changing the default kernel. We did not perform a full rollback.

No system or user units failed. The VM logged empty virtual DVD reads, unsupported TDX and an inactive Stratis generator. The installed Btrfs disk reported zero errors.

## Physical hardware and limitations

On a separate, existing sysVoid installation with the same Wine launcher, an RTX 3090, NVIDIA 620.85.02 and kernel 7.3.9-300.fc45.x86_64, we ran Evercold twice per resolution through its launcher. All six runs used Maximum, full-screen virtual displays and DLSS Balanced without external overlays. The best scores were 20,550 at 1080p, 18,618 at 1440p and 12,981 at 4K. [Both runs per resolution](benchmarks/Evercold.csv) are included.

The VM used software rendering. The hardware suite simulated mixed GPU, unsupported device and fallback cases. We did not retest physical Intel or AMD GPUs, hybrid laptops, GPU passthrough, docking, monitor hotplug, physical controllers or Secure Boot enrollment on this ISO. NVIDIA installation remains optional and may require key enrollment. The original NVIDIA RTXPT samples can still trigger driver faults. The intermittent desktop icon disappearance after dragging was not reproduced in the VM.
