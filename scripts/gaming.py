#!/usr/bin/python3 -I
"""Temporary gaming policy. Never retry an application after launching it."""
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import sys


def system_batteries():
    # Bluetooth gamepads, headsets and mice also expose power_supply batteries.
    for supply in Path("/sys/class/power_supply").glob("*"):
        if (supply / "type").read_text().strip() != "Battery":
            continue
        scope = supply / "scope"
        if scope.exists() and scope.read_text().strip() == "Device":
            continue
        yield supply


def eligible():
    try:
        return all((supply / "status").read_text().strip() in ("Full", "Charging")
                   for supply in system_batteries())
    except OSError:
        return False


def portable():
    try:
        return any(system_batteries())
    except OSError:
        return True


def hold():
    import dbus
    name = "org.freedesktop.UPower.PowerProfiles"
    obj = dbus.SystemBus().get_object(name, "/" + name.replace(".", "/"))
    props = dbus.Interface(obj, "org.freedesktop.DBus.Properties").GetAll(name, timeout=2)
    shared = any(h.get("ApplicationId") == "org.sysvoid.Game" for h in props.get("ActiveProfileHolds", []))
    if ((props["ActiveProfile"] == "balanced" or (shared and props["ActiveProfile"] == "performance"))
            and not props.get("PerformanceDegraded")
            and any(p["Profile"] == "performance" for p in props["Profiles"])):
        api = dbus.Interface(obj, name)
        cookie = api.HoldProfile("performance", "Running a game", "org.sysvoid.Game", timeout=2)
        return api, cookie


def shader_cache(args):
    # Cache identity stays stable on battery and across Steam runtime updates.
    app = os.getenv("SteamAppId", "")
    identity = os.getenv("SYSVOID_GAME_ID") or (
        "steam:" + app if app.isdecimal() and app != "0" else os.path.abspath(args[0]))
    key = hashlib.sha256(os.fsencode(identity)).hexdigest()[:20]
    folder = Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache") / "sysvoid/games" / key
    try:
        if not folder.is_absolute():
            return
        folder.mkdir(mode=0o700, parents=True, exist_ok=True)
        if shutil.disk_usage(folder).free > 2 * 1024**3:
            for prefix in ("VKD3D", "DXVK"):
                os.environ.setdefault(prefix + "_SHADER_CACHE_PATH", str(folder))
    except OSError:
        pass


def main(args):
    if not args or os.geteuid() == 0:
        sys.exit("Usage: sysvoid-game PROGRAM [ARGUMENTS...] as a desktop user")
    if os.getenv("SYSVOID_GAME_ACTIVE") or os.getenv("SYSVOID_GAME_MODE") == "off":
        os.execvp(args[0], args)
    os.environ["SYSVOID_GAME_ACTIVE"] = "1"
    for key in ("DXVK_HUD", "MANGOHUD", "VKD3D_HUD"):
        os.environ.pop(key, None)
    os.environ["DISABLE_MANGOHUD"] = "1"
    shader_cache(args)
    if not eligible():
        os.execvp(args[0], args)
    lease = None
    try:
        if os.getenv("SYSVOID_GAME_BACKEND") == "gamemode" and Path("/usr/bin/gamemoderun").exists():
            args = ["/usr/bin/gamemoderun", *args]
        else:
            lease = hold()
    except Exception as exc:
        print("Optional performance profile unavailable:", exc, file=sys.stderr)
    try:
        # Child inherits the scope, including launchers that spawn a second executable.
        # Only use systemd-run from an existing user manager.
        if (Path(f"/run/user/{os.getuid()}/systemd/private").exists()
                and shutil.which("systemd-run") and not os.getenv("SYSVOID_GAME_NO_SCOPE")):
            scope = ["/usr/bin/systemd-run", "--user", "--scope", "--quiet", "--collect",
                     "--slice=sysvoidgames.slice"]
            # Propagate explicit stops of a launching user service to the game.
            group = Path("/proc/self/cgroup").read_text().strip()
            parent = group.rsplit("/", 1)[-1]
            if f"/user@{os.getuid()}.service/" in group and parent.endswith(".service"):
                scope.extend(["-p", "PartOf=" + parent, "-p", "TimeoutStopSec=10s"])
            args = [*scope, "--", *args]
        # Only a laptop with an active hold needs an unplug check. Release
        # it without writing a profile or overriding subsequent user choices.
        if lease and portable():
            with subprocess.Popen(args) as child:
                while eligible():
                    try:
                        return child.wait(timeout=15)
                    except subprocess.TimeoutExpired:
                        continue
                release(lease)
                lease = None
                return child.wait()
        return subprocess.call(args)
    finally:
        release(lease)


def release(lease):
    if lease:
        api, cookie = lease
        try:
            api.ReleaseProfile(cookie, timeout=2)
        except Exception:
            pass  # D-Bus also drops the lease when the client disconnects.


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
