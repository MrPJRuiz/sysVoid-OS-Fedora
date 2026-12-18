#!/usr/bin/python3 -I
"""KDE file handler for local Windows programs, with one prefix per source."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

DATA = Path(os.getenv("XDG_DATA_HOME") or Path.home() / ".local/share")
ROOT = DATA / "sysvoid/windows"
MENU = DATA / "applications"
ICONS = DATA / "icons/hicolor/128x128/apps"
WINE = "/usr/local/bin/wine"


def digest(value):
    return hashlib.sha256(os.fsencode(value)).hexdigest()[:24]


def ask(*args):
    result = subprocess.run(["/usr/bin/kdialog", "--title", "sysVoid Windows Applications", *args],
                            text=True, stdout=subprocess.PIPE)
    if result.returncode:
        sys.exit(0)
    return result.stdout.strip()


def label(name):
    return re.sub(r"[\x00-\x1f\\<>]", "_", name)[:100]


def load(key):
    if not re.fullmatch("[0-9a-f]{24}", key):
        raise ValueError("Invalid application identifier")
    return json.loads((ROOT / key / "app.json").read_text())


def write_changed(path, data):
    if path.is_file() and path.read_bytes() == data:
        return
    with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
        staged = Path(tmp) / path.name
        staged.write_bytes(data)
        staged.replace(path)


def shortcut_icon(folder, item, path):
    """Keep a persistent copy of KDE's EXE preview or Wine's Shell Link icon."""
    target = folder / (item + ".png")
    try:
        if not target.is_file() or target.stat().st_mtime_ns < path.stat().st_mtime_ns:
            with tempfile.TemporaryDirectory(dir=folder) as tmp:
                png = Path(tmp) / "icon.png"
                if path.suffix.lower() == ".lnk":
                    env = dict(os.environ, WINEPREFIX=str(folder / "prefix"),
                               WINEDEBUG="-all", WINEDLLOVERRIDES="winemenubuilder.exe=b")
                    subprocess.run(["/usr/bin/wine", "winemenubuilder.exe", "-t", str(path), str(png)],
                                   env=env, cwd=tmp, timeout=15, check=True,
                                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                elif path.suffix.lower() == ".exe":
                    with png.open("wb") as output:
                        subprocess.run(["/usr/bin/kioclient", "cat", "thumbnail:" + path.as_uri()[5:]],
                                       stdout=output, stderr=subprocess.DEVNULL, timeout=10, check=True)
                with png.open("rb") as image:
                    if image.read(8) == b"\x89PNG\r\n\x1a\n":
                        png.replace(target)
    except (OSError, subprocess.SubprocessError, ValueError):
        pass  # An unavailable preview must never prevent publishing a launcher.
    if target.is_file() and not any(c in str(target) for c in "\r\n"):
        # Kickoff search resolves icon names through the theme.
        name = f"sysvoid-{folder.name}-{item}"
        try:
            ICONS.mkdir(parents=True, exist_ok=True)
            write_changed(ICONS / (name + ".png"), target.read_bytes())
            return name
        except OSError:
            return str(target).replace("\\", "\\\\")
    return "application-x-ms-dos-executable"


def publish(key, meta):
    folder = ROOT / key
    prefix = folder / "prefix"
    c = prefix / "drive_c"
    links = {}
    for start in (c / "ProgramData/Microsoft/Windows/Start Menu/Programs",
                  c / "users" / os.environ["USER"] / "AppData/Roaming/Microsoft/Windows/Start Menu/Programs"):
        for link in start.rglob("*.lnk"):
            if (link.is_file() and link.resolve().is_relative_to(c)
                    and not link.name.lower().startswith(("unins", "remove "))):
                links[digest(link)] = str(link)
    if not links and not meta["installer"] and Path(meta["source"]).is_file():
        links["portable"] = meta["source"]
    meta["links"] = links
    temp = folder / "new.json"
    temp.write_text(json.dumps(meta))
    temp.replace(folder / "app.json")
    MENU.mkdir(parents=True, exist_ok=True)
    for item, path in links.items():
        category = "Game" if meta["game"] else "Utility"
        icon = shortcut_icon(folder, item, Path(path))
        entry = (
            f"[Desktop Entry]\nType=Application\nIcon={icon}\n"
            f"Name={label(Path(path).stem)} (Windows)\nCategories={category};\n"
            f"Exec=/usr/bin/sysvoid-windows --launch {key} {item}\n")
        write_changed(MENU / f"sysvoid-{key}-{item}.desktop", entry.encode())
    for old in MENU.glob(f"sysvoid-{key}-*.desktop"):
        if old.stem.split("-")[-1] not in links:
            old.unlink()
            (ICONS / (old.stem + ".png")).unlink(missing_ok=True)


def run(key, meta, path=None):
    folder = ROOT / key
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    prefix = folder / "prefix"
    env = dict(os.environ, WINEPREFIX=str(prefix), WINEDLLOVERRIDES="winemenubuilder.exe=d")
    if path is None:
        args = ["uninstaller"]
    elif path.suffix.lower() == ".msi":
        args = ["msiexec", "/i", "Z:" + str(path).replace("/", "\\")]
    elif path.suffix.lower() == ".lnk":
        args = ["start", "/wait", "/unix", str(path)]
    else:
        args = [str(path)]
    command = [WINE, *args]
    if meta["game"] and path and (path.suffix.lower() == ".lnk" or not meta["installer"]):
        env["SYSVOID_GAME_ID"] = key
        command.insert(0, "/usr/bin/sysvoid-game")
    code = subprocess.call(command, cwd=path.parent if path else folder, env=env)
    if prefix.is_dir():
        # Wine may only write system.reg on exit from the first session.
        subprocess.run(["/usr/bin/wineserver", "-w"], env=env)
    if (prefix / "system.reg").exists():
        publish(key, meta)
    # Wine's Add/Remove Programs dialog returns 1 when closed with the window X.
    if path is None and code == 1 and (prefix / "system.reg").is_file():
        return 0
    return code


def main(args):
    if os.geteuid() == 0:
        sys.exit("Run Windows programs as a regular user.")
    if args == ["--manage"]:
        choices = []
        for file in sorted(ROOT.glob("*/app.json")):
            key = file.parent.name
            app = load(key)
            choices.extend([key, label(Path(app["source"]).name) + "  ·  " + key[:6]])
        if not choices:
            ask("--msgbox", "There are no managed Windows applications yet.")
            return 0
        key = ask("--menu", "Choose a Windows environment.", *choices)
        meta = load(key)
        action = ask("--menu", label(Path(meta["source"]).name),
                     "uninstall", "Change or uninstall programs",
                     "toggle", ("Disable" if meta["game"] else "Enable") + " gaming mode",
                     "update", "Run another trusted installer in this environment")
        if action == "toggle":
            meta["game"] = not meta["game"]
            publish(key, meta)
            return 0
        if action == "update":
            path = Path(ask("--getopenfilename", str(Path.home()), "*.exe *.msi")).resolve(strict=True)
            if not path.is_file() or path.suffix.lower() not in (".exe", ".msi"):
                raise ValueError("Select a local EXE or MSI installer.")
            return run(key, meta, path)
        return run(key, meta)
    if len(args) == 3 and args[0] == "--launch":
        key, item = args[1:]
        meta = load(key)
        path = Path(meta["links"][item])
        if not path.is_file():
            raise ValueError("This application was moved or removed.")
        return run(key, meta, path)
    if len(args) != 1:
        raise ValueError("Select a local EXE or MSI file.")
    path = Path(args[0]).resolve(strict=True)
    if not path.is_file() or path.suffix.lower() not in (".exe", ".msi"):
        raise ValueError("Only local EXE and MSI files are supported.")
    key = digest(path)
    kind = ask("--menu", f"Run {label(path.name)}? Only open software you trust. Wine can access "
               "your files. Each program has separate settings.",
               "app", "Windows application", "game", "Game (automatic performance mode)")
    installer = path.suffix.lower() == ".msi" or bool(re.search("setup|install", path.stem, re.I))
    return run(key, dict(source=str(path), game=kind == "game", installer=installer), path)


if __name__ == "__main__":
    try:
        result = main(sys.argv[1:])
        if result:
            ask("--error", f"Windows program exited with code {result}.")
        sys.exit(result)
    except (ValueError, KeyError, OSError) as exc:
        ask("--error", str(exc))
        sys.exit(1)
