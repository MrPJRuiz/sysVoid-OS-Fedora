#!/usr/bin/python3 -I
"""Repair Fedora-owned defaults. Never edit a user's Plasma configuration."""
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import tempfile

ART = Path("/usr/share/sysvoid")
THEMES = Path("/usr/share/plymouth/themes")
FEDORA = "file:///usr/share/wallpapers/Fedora/"
NIGHT = "file:///usr/share/backgrounds/sysvoid/night.png"


def replace(path, data):
    # os-release is normally a symlink. The watermark may be a hard link.
    # Replace the directory entry, never the vendor file behind either link.
    if not path.is_symlink() and path.is_file() and path.read_bytes() == data:
        return
    mode = stat.S_IMODE(path.stat().st_mode) if path.is_file() else 0o644
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        try:
            tmp.write(data)
            tmp.flush()
            os.fchmod(tmp.fileno(), mode & 0o777)
            os.replace(tmp.name, path)
        finally:
            Path(tmp.name).unlink(missing_ok=True)
    subprocess.run(["/usr/sbin/restorecon", str(path)], check=True)
    print("sysVoid restored", path)


def edit(name, transform):
    path = Path(name)
    if path.is_file() and not path.is_symlink():
        replace(path, transform(path.read_text()).encode())


def fields(text, values):
    for key, value in values.items():
        text = re.sub(r"^" + key + r"=.*$", lambda _: key + "=" + value, text, flags=re.M)
    return text


def boot():
    vendor = Path("/usr/lib/os-release").read_text()
    if not re.search(r'^ID="?fedora"?$', vendor, re.M):
        raise ValueError("Expected the Fedora base image")
    version = re.search(r'^VERSION_ID="?([0-9]+)"?$', vendor, re.M)[1]
    replace(Path("/etc/os-release"), fields(vendor, {
        "NAME": '"sysVoid OS"',
        "PRETTY_NAME": f'"sysVoid OS {version} (KDE Plasma Desktop)"',
        "LOGO": "sysvoid-mascot",
    }).encode())

    def grub(text):
        if not re.search(r"^GRUB_DISTRIBUTOR=", text, re.M):
            return text.rstrip("\n") + '\nGRUB_DISTRIBUTOR="sysVoid OS"\n'
        return fields(text, {"GRUB_DISTRIBUTOR": '"sysVoid OS"'})

    edit("/etc/default/grub", grub)
    for theme in ("spinner", "bgrt"):
        edit(THEMES / theme / (theme + ".plymouth"), lambda text: fields(text, {
            "WatermarkVerticalAlignment": ".32",
            "UseFirmwareBackground": "false",
            "BackgroundStartColor": "0x1a1027",
            "BackgroundEndColor": "0x080510",
        }))
    watermark = THEMES / "spinner/watermark.png"
    if watermark.parent.is_dir():
        replace(watermark, (ART / "mascot-boot.png").read_bytes())
    return version


def skip_theme_page(text):
    # Plasma Setup 6.8 enumerates modules by their "available" property.
    # Its prepare page only offers Dark Theme. Leave unfamiliar modules alone.
    if "id: darkThemeSwitch" not in text or re.search(r"^\s*available\s*:", text, re.M):
        return text
    return text.replace("PlasmaSetupComponents.SetupModule {",
                        "PlasmaSetupComponents.SetupModule {\n    available: false", 1)


def graphics_choice(text):
    if "SysVoid.GraphicsChoice" in text or not (ART / "GraphicsChoice.qml").is_file():
        return text
    return text.replace("import QtQuick\n", 'import QtQuick\nimport "file:///usr/share/sysvoid" as SysVoid\n', 1).replace(
        "            Image {", """            SysVoid.GraphicsChoice {
                id: graphics
                Layout.alignment: Qt.AlignHCenter
            }

            Image {""", 1).replace("mainColumn.height - finishedMessage.height",
                                  "mainColumn.height - (graphics.visible ? graphics.height : 0) - finishedMessage.height").replace(
        "nextEnabled: true", "nextEnabled: !graphics.busy")


def desktop(version):
    edit("/etc/xdg/kcm-about-distrorc", lambda text: text.replace(
        "LogoPath=/usr/share/pixmaps/system-logo-white.png",
        "LogoPath=/usr/share/pixmaps/sysvoid-mascot.svg"))
    edit("/usr/share/plasma-setup/plasma-setup.desktop", lambda text: re.sub(
        r"^Exec=/usr/libexec/plasma-setup$",
        "Exec=/usr/bin/env XDG_DATA_DIRS=/usr/share/sysvoid/setup:/usr/local/share:/usr/share /usr/libexec/plasma-setup",
        text, flags=re.M))
    edit("/usr/share/plasma/packages/org.kde.plasmasetup.prepare/contents/ui/main.qml",
         skip_theme_page)
    # Keep KDE's layout, translations and original artwork intact.
    if (ART / "setup-characters.png").is_file():
        edit("/usr/share/plasma/packages/org.kde.plasmasetup.finished/contents/ui/main.qml",
             lambda text: graphics_choice(text.replace('"konqi-calling.png"',
                                       '"file:///usr/share/sysvoid/setup-characters.png"')))
    edit("/usr/share/kde-settings/kde-profile/default/xdg/kscreenlockerrc",
         lambda text: text.replace(FEDORA, "file:///usr/share/backgrounds/sysvoid.png"))
    edit("/usr/lib/plasmalogin/defaults.conf", lambda text: text.replace(FEDORA, NIGHT))

    def login(text):
        group = "[Greeter][Wallpaper][org.kde.image][General]"
        if group not in text and "[Greeter][Wallpaper]" not in text:
            return text.rstrip("\n") + f"\n\n{group}\nImage={NIGHT}\nPreviewImage={NIGHT}\n"
        return text.replace(FEDORA, NIGHT)

    edit("/etc/plasmalogin.conf", login)

    def welcome(text):
        text = re.sub(r"^Name.*$", lambda m: m[0].replace("Fedora", "sysVoid OS"), text, flags=re.M)
        text = re.sub(r"^Comment\[.*\]=.*\n?", "", text, flags=re.M)
        return fields(text, {
            "Icon": "sysvoid-mascot", "Comment": f"sysVoid OS {version} with KDE Plasma",
            "URL": "https://github.com/MrPJRuiz/sysVoid-OS-Fedora",
        })

    edit("/usr/share/plasma/plasma-welcome/intro-customization.desktop", welcome)


if __name__ == "__main__" and (ART / "mascot-boot.png").is_file():
    version = boot()
    if "--boot" not in sys.argv:
        desktop(version)
