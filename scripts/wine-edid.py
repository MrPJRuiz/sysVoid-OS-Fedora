#!/usr/bin/python3 -I
"""Fill missing local Xwayland EDID properties for Wine's X11 driver."""
import ctypes as c
import os
from pathlib import Path
import re
import subprocess


def read_edid(name, drm=Path("/sys/class/drm")):
    if not re.fullmatch(r"[\w.-]+", name):
        return None
    matches = []
    for port in drm.glob("card[0-9]*-" + name):
        if (re.fullmatch(r"card\d+-" + re.escape(name), port.name)
                and (port / "status").read_text().strip() == "connected"):
            matches.append(port)
    if len(matches) != 1:
        return None
    data = (matches[0] / "edid").read_bytes()
    if (len(data) >= 128 and data[:8] == b"\0" + b"\xff" * 6 + b"\0"
            and len(data) == 128 * (1 + data[126])
            and all(sum(data[i:i+128]) % 256 == 0 for i in range(0, len(data), 128))):
        return data


def missing(report):
    for block in re.split(r"(?m)(?=^\S)", report):
        port = re.match(r"(\S+) connected ", block)
        xid = re.search(r"(?m)^\s+Identifier:\s+(0x[\da-fA-F]+)", block)
        if port and xid and not re.search(r"(?m)^\s+EDID:", block):
            yield port[1], int(xid[1], 16)


def main():
    report = subprocess.check_output(["/usr/bin/xrandr", "--verbose"], text=True,
                                     env=dict(os.environ, LC_ALL="C"), timeout=2)
    for name, xid in missing(report):
        try:
            data = read_edid(name)
        except OSError:
            # A hotplug can remove one connector while we inspect the others.
            continue
        if data is None:
            continue
        x = c.CDLL("libX11.so.6")
        randr = c.CDLL("libXrandr.so.2")
        x.XOpenDisplay.restype = c.c_void_p
        display = c.c_void_p(x.XOpenDisplay(None))
        if not display:
            return
        x.XInternAtom.restype = c.c_ulong
        atom = c.c_ulong(x.XInternAtom(display, b"EDID", 0))
        # XA_INTEGER, format 8, PropModeReplace. Only affects this X server.
        randr.XRRChangeOutputProperty(display, c.c_ulong(xid), atom, c.c_ulong(19),
                                      8, 0, data, len(data))
        x.XCloseDisplay(display)


if __name__ == "__main__":
    main()
