#!/usr/bin/python3 -I
"""Choose graphics for WineHQ launches without changing global Wine settings."""
import filecmp
import fcntl
import hashlib
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time

WINE = "/usr/bin/wine"
ROOT = Path("/usr/share/sysvoid/d3d")
BUILTIN = Path("/opt/wine-devel/lib64/wine")
DXVK = ("dxgi", "d3d8", "d3d9", "d3d10core", "d3d11")
PROTON = ("d3d12", "d3d12core")
MODE = os.getenv("SYSVOID_WINE_RENDERER", "auto")
PREFIX = Path(os.getenv("WINEPREFIX", str(Path.home() / ".wine")))


class Adapters(list):
    """Keep the driver, UUID and Vulkan inventory alongside the eligible devices."""
    report = ""


def hardware():
    """Return eligible Vulkan adapters as (name, NVIDIA driver) pairs."""
    devices = Adapters()
    info = subprocess.run(["/usr/bin/vulkaninfo", "--summary"], timeout=8,
                          stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                          env=dict(os.environ, LC_ALL="C"), text=True)
    if info.returncode:
        return devices
    devices.report = info.stdout
    for gpu in re.split(r"(?m)^GPU\d+:", info.stdout)[1:]:
        version = re.search(r"apiVersion\s*=\s*(\d+)\.(\d+)", gpu)
        if (version and tuple(map(int, version.groups())) >= (1, 3)
                and re.search(r"deviceType\s*=\s*PHYSICAL_DEVICE_TYPE_(DISCRETE|INTEGRATED|VIRTUAL)_GPU", gpu)):
            name = re.search(r"(?m)^\s*deviceName[ \t]*=[ \t]*(.*)$", gpu)
            nvidia = bool(re.search(r"vendorID\s*=\s*0x10de\b", gpu, re.I)
                          and re.search(r"driverID\s*=\s*DRIVER_ID_NVIDIA_PROPRIETARY\b", gpu))
            devices.append((name[1].strip() if name else "", nvidia))
    return devices


def nvidia_target(devices):
    # A loaded NVIDIA module alone says nothing about a hybrid laptop's
    # selected Vulkan adapter. Leave ambiguous selections to the application.
    selector = os.getenv("VKD3D_FILTER_DEVICE_NAME", "")
    selected = [nv for name, nv in devices if selector in name]
    return bool(selected) and all(selected)


def probe(api, nvidia=False):
    # The probe sits beside the native DLLs. Never retry a user's program.
    env = dict(os.environ, WINEDLLOVERRIDES=",".join(DXVK + PROTON) + "=n",
               WINEDEBUG="-all", DXVK_LOG_LEVEL="none", VKD3D_DEBUG="none")
    if nvidia:
        configure_nvidia_d3d12(env)
    try:
        return subprocess.run([WINE, str(ROOT / "x64/probe.exe"), api],
                              env=env, timeout=25, cwd=PREFIX,
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0
    except subprocess.TimeoutExpired:
        return False


def configure_nvidia_d3d12(env):
    # VKD3D-Proton 3.2's VK_EXT_descriptor_heap path caused Xids with
    # DLSS 310.9.16 on NVIDIA 620.85.02. Keep DXR and DLSS available.
    if (not Path("/sys/module/nvidia").is_dir()
            or env.get("SYSVOID_WINE_DESCRIPTOR_HEAP") == "auto"):
        return
    config = env.get("VKD3D_CONFIG", "")
    if "no_descriptor_heap" not in re.split(r"[,;\s]+", config):
        env["VKD3D_CONFIG"] = ",".join(filter(None, (config, "no_descriptor_heap")))


def probe_stamp(devices):
    # Always enumerate Vulkan first. Never reuse results for forced tests,
    # ambiguous adapters, or disabled/unsupported graphics.
    if (MODE != "auto" or len(devices) != 1 or not getattr(devices, "report", "")
            or os.getenv("SYSVOID_WINE_PROBE_CACHE") == "off"):
        return None
    try:
        runtime = Path("/run/user") / str(os.getuid())
        if not runtime.is_dir():
            return None
        prefix = PREFIX.resolve()
        label = hashlib.sha256(os.fsencode(prefix)).hexdigest()
        env = sorted((k, v) for k, v in os.environ.items() if k.startswith(
            ("VK", "DX", "WINE", "MESA", "DRI", "__", "NVIDIA", "LD_", "SYSVOID",
             "DISPLAY", "WAYLAND_DISPLAY", "XAUTHORITY", "XDG_SESSION_TYPE")))
        files = [Path(WINE), prefix, ROOT / "x64/probe.exe", Path(__file__)]
        files.extend(ROOT / "x64" / (name + ".dll") for name in DXVK + PROTON if name != "d3d8")
        stamps = [(s.st_dev, s.st_ino, s.st_ctime_ns) for s in map(Path.stat, files)]
        data = repr((devices.report, env, stamps, Path("/sys/module/nvidia").is_dir()))
        return runtime / ("sysvoid-d3d-" + label), hashlib.sha256(data.encode()).hexdigest()
    except OSError:
        return None


def recent_success(stamp):
    if stamp:
        path, key = stamp
        try:
            if path.is_file() and not path.is_symlink() and path.stat().st_size < 128:
                when, saved = path.read_text().split()
                return saved == key and 0 <= time.monotonic() - float(when) < 120
        except (ValueError, OSError):
            pass
    return False


def remember(stamp):
    path, key = stamp
    try:
        with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
            marker = Path(tmp) / "success"
            marker.write_text(f"{time.monotonic()} {key}")
            marker.replace(path)
    except OSError:
        pass


def setup(devices=None):
    if MODE == "wined3d":
        return ()
    if devices is None:
        devices = hardware()
    if MODE != "probe" and not devices:
        return ()
    if not (PREFIX / "system.reg").exists():
        subprocess.run([WINE, "wineboot.exe", "-i"], check=True, timeout=120)
    stamp = probe_stamp(devices)
    cached = recent_success(stamp)
    if not cached and not probe("11"):
        return ()
    # Do not leak the workaround to a failed probe or a customized prefix.
    use_workaround = nvidia_target(devices)
    names = DXVK + PROTON if cached or probe("12", use_workaround) else DXVK
    changes = []
    for arch, target, source in (("x64", "system32", "x86_64"), ("x32", "syswow64", "i386")):
        directory = PREFIX / "drive_c/windows" / target
        if not directory.is_dir():
            return ()
        for name in names:
            if name == "d3d8" and arch == "x64":
                continue
            dll = name + ".dll"
            native = ROOT / arch / dll
            dest = directory / dll
            builtin = BUILTIN / (source + "-windows") / dll
            if not native.is_file():
                return ()
            if dest.is_symlink() and dest.readlink() == native:
                continue
            # Leave foreign DLLs, displaced files and customized prefixes alone.
            if not dest.is_file() or not filecmp.cmp(dest, builtin, shallow=False):
                return ()
            changes.append((native, dest))
    for native, dest in changes:
        with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
            link = Path(tmp) / dest.name
            link.symlink_to(native)
            link.replace(dest)
    if stamp and not cached and "d3d12" in names:
        remember(stamp)
    if use_workaround and "d3d12" in names:
        configure_nvidia_d3d12(os.environ)
    return names


NGX = Path("/usr/lib64/nvidia/wine")


def dlss_ready(devices, manual):
    """Provision NGX once per prefix, without forcing a GPU or a quality mode."""
    if (os.getenv("SYSVOID_WINE_DLSS") == "off" or "nvapi" in manual.lower()
            or "nvngx" in manual.lower() or not Path("/sys/module/nvidia").is_dir()):
        return False
    filters = [os.getenv(k, "") for k in ("DXVK_FILTER_DEVICE_NAME", "VKD3D_FILTER_DEVICE_NAME")]
    visible = [name for name, nv in devices if nv and all(f in name for f in filters)]
    marker = PREFIX / ".sysvoid-ngx"
    if not visible or (not marker.is_file() and not any("RTX" in n.upper() for n in visible)):
        return False
    try:
        missing = False
        for src in (ROOT / "nvapi.dll", ROOT / "nvapi64.dll", NGX / "nvngx.dll", NGX / "_nvngx.dll"):
            dest = PREFIX / "drive_c/windows" / ("syswow64" if src.name == "nvapi.dll" else "system32") / src.name
            if not src.is_file() or not src.stat().st_size:
                return False
            if dest.is_symlink() or dest.exists():
                if not dest.samefile(src) and not filecmp.cmp(src, dest, shallow=False):
                    return False
            else:
                missing = True
        if missing or not marker.is_file():
            # The existing helper takes the prefix lock itself. Run after setup releases it.
            subprocess.run(["/usr/libexec/sysvoid-enable-dlss"], check=True, timeout=30,
                           env=dict(os.environ, WINEPREFIX=str(PREFIX), WINEDEBUG="-all"),
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return marker.is_file()
    except (OSError, subprocess.SubprocessError) as error:
        print("sysVoid Wine DLSS setup skipped:", error, file=sys.stderr)
        return False


def disable_overlays():
    # Apply before vulkaninfo, wineboot and both device probes. MangoHud's
    # NVIDIA worker can outlive a short probe and crash during teardown.
    for key in ("MANGOHUD", "DXVK_HUD", "VKD3D_HUD", "VK_LAYER_MESA_OVERLAY_CONFIG"):
        os.environ.pop(key, None)
    os.environ["DISABLE_MANGOHUD"] = "1"
    for key in ("VK_INSTANCE_LAYERS", "VK_LOADER_LAYERS_ENABLE"):
        separator = ":" if key == "VK_INSTANCE_LAYERS" else ","
        if key in os.environ:
            layers = [s for s in os.environ[key].split(separator)
                      if s and "mangohud" not in s.lower() and "mesa_overlay" not in s.lower()]
            if layers:
                os.environ[key] = separator.join(layers)
            else:
                del os.environ[key]


def evercold_display(args, devices):
    # GraphAdapterDesc reuses the adapter buffer for the monitor name.
    # A suffix after DISPLAY1's NUL truncates Mono's CreateProcess command.
    # Shorten only the helper's label. Keep the game's DXGI identity intact.
    if (not args or Path(args[0]).name.lower() != "ffxiv-evercold-bench.exe"
            or len(devices) != 1 or "DXVK_CONFIG_FILE" in os.environ
            or "dxgi.customDeviceDesc" in os.getenv("DXVK_CONFIG", "")):
        return
    exe = Path(args[0])
    if (not (exe.parent / "game/GraphAdapterDesc.exe").is_file()
            or (exe.parent / "dxvk.conf").exists() or Path("dxvk.conf").exists()):
        return
    name = re.sub(r"^(NVIDIA (GeForce )?|AMD (Radeon )?|Intel\(R\) )", "", devices[0][0])
    label = re.sub(r"[^A-Za-z0-9 +.-]", "", name)[:12].strip()
    if not label:
        return
    try:
        target = PREFIX / ".sysvoid-evercold.conf"
        with tempfile.TemporaryDirectory(dir=PREFIX) as tmp:
            config = Path(tmp) / "dxvk.conf"
            config.write_text(f'[GraphAdapterDesc.exe]\ndxgi.customDeviceDesc = "{label}"\n')
            config.replace(target)
        os.environ["DXVK_CONFIG_FILE"] = str(target.absolute())
    except OSError:
        pass


def game_target(args):
    if not args or os.getenv("SYSVOID_GAME_ACTIVE") or os.getenv("SYSVOID_GAME_MODE") == "off":
        return False
    name = Path(args[0]).name.lower()
    if not name.endswith(".exe") or name.startswith(("setup", "install", "unins", "msiexec")):
        return False
    if os.getenv("SYSVOID_GAME_MODE") == "on" or (PREFIX / ".sysvoid-game").is_file():
        return True
    if name in {"rtxpt.exe", "introsample.exe", "ffxiv_dx11.exe", "ffxiv.exe", "spaceship.exe"}:
        return True
    exe = Path(args[0])
    return (exe.with_name(exe.stem + "_Data").is_dir() and (exe.parent / "UnityPlayer.dll").is_file()
            or name.endswith("-win64-shipping.exe"))


def main():
    disable_overlays()
    manual = os.getenv("WINEDLLOVERRIDES", "")
    if (len(sys.argv) < 2 or sys.argv[1].startswith("-") or os.geteuid() == 0
            or not PREFIX.is_absolute() or os.getenv("WINEARCH") == "win32"
            or any(name in manual.lower() for name in DXVK + PROTON)):
        os.execv(WINE, [WINE, *sys.argv[1:]])
    # Supply missing Xwayland monitor info before Wine creates its display devices.
    if (os.getenv("XDG_SESSION_TYPE") == "wayland" and os.getenv("WAYLAND_DISPLAY")
            and re.fullmatch(r":\d+(?:\.\d+)?", os.getenv("DISPLAY", ""))):
        try:
            subprocess.run(["/usr/libexec/sysvoid-wine-edid"], timeout=3,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except (OSError, subprocess.TimeoutExpired):
            pass  # Optional display metadata must never prevent launching a game.
    active = ()
    try:
        PREFIX.mkdir(mode=0o700, parents=True, exist_ok=True)
        with (PREFIX / ".sysvoid-d3d.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            devices = hardware() if MODE != "wined3d" else []
            active = setup(devices)
    except (OSError, subprocess.SubprocessError) as error:
        print("sysVoid Wine graphics check failed:", error, file=sys.stderr)
    overrides = [manual] if manual else []
    if active:
        overrides.append(",".join(active) + "=n,b")
        if "dxgi" in active:
            evercold_display(sys.argv[1:], devices)
        if dlss_ready(devices, manual):
            overrides.append("nvapi64,nvapi,nvngx,_nvngx=n")
            os.environ.setdefault("DXVK_CONFIG", "dxgi.hideNvidiaGpu = False;dxgi.enableNVAPI = True")
    # A builtin override also works when a previously capable GPU disappears.
    for group in (DXVK, PROTON):
        if group[0] not in active and any(
                (PREFIX / "drive_c/windows/system32" / (name + ".dll")).is_symlink()
                and (PREFIX / "drive_c/windows/system32" / (name + ".dll")).readlink()
                == ROOT / "x64" / (name + ".dll") for name in group):
            overrides.append(",".join(group) + "=b")
    if overrides:
        os.environ["WINEDLLOVERRIDES"] = ";".join(overrides)
    if os.getenv("SYSVOID_WINE_DEBUG"):
        print("sysVoid:", "DXVK" if active else "WineD3D",
              "+ VKD3D-Proton" if "d3d12" in active else "+ Wine D3D12", file=sys.stderr)
    if game_target(sys.argv[1:]) and Path("/usr/bin/sysvoid-game").is_file():
        os.environ.setdefault("SYSVOID_GAME_ID", str(Path(sys.argv[1]).resolve()))
        os.execv("/usr/bin/sysvoid-game", ["sysvoid-game", WINE, *sys.argv[1:]])
    os.execv(WINE, [WINE, *sys.argv[1:]])


if __name__ == "__main__":
    main()
