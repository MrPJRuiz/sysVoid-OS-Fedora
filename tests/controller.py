"""Opt-in QA in an isolated Fedora x86_64 VM. Creates a temporary gamepad only."""
import ctypes as c
import fcntl
import os
from pathlib import Path
import struct
import subprocess
import time

if os.getuid() == 0 or subprocess.run(["systemd-detect-virt", "--vm", "--quiet"]).returncode:
    raise SystemExit("Run from the active, unprivileged test desktop in a VM")


def send(fd, event, code, value):
    fd.write(struct.pack("llHHi", 0, 0, event, code, value))


with open("/dev/uinput", "wb", buffering=0) as fd:
    for ev in (1, 3):
        fcntl.ioctl(fd, 0x40045564, ev)
    for button in (304, 305, 307, 308, 310, 311, 314, 315, 316, 317, 318):
        fcntl.ioctl(fd, 0x40045565, button)
    limits = [0] * 256
    for axis in (0, 1, 2, 3, 4, 5, 16, 17):
        fcntl.ioctl(fd, 0x40045567, axis)
        limits[axis], limits[64 + axis] = ((1, -1) if axis >= 16 else
                                            (255, 0) if axis in (2, 5) else (32767, -32768))
    fd.write(struct.pack("80sHHHHI256i", b"sysVoid QA Controller", 3, 0x045e, 0x028e,
                         0x114, 0, *limits))
    fcntl.ioctl(fd, 0x5501)
    time.sleep(2)
    sdl = c.CDLL("libSDL3.so.0")
    sdl.SDL_Init.restype = c.c_bool
    assert sdl.SDL_Init(0x2000)
    count = c.c_int()
    sdl.SDL_GetGamepads.restype = c.POINTER(c.c_uint)
    ids = sdl.SDL_GetGamepads(c.byref(count))
    assert count.value == 1, count.value
    sdl.SDL_OpenGamepad.restype = c.c_void_p
    pad = c.c_void_p(sdl.SDL_OpenGamepad(ids[0]))
    assert pad.value
    sdl.SDL_GetGamepadAxis.restype = c.c_short
    sdl.SDL_GetGamepadButton.restype = c.c_bool
    env = dict(os.environ, WINEDEBUG="-all", SYSVOID_WINE_RENDERER="wined3d")
    exe = Path(__file__).with_name("controller.exe").resolve()
    with subprocess.Popen(["wine", str(exe)], env=env) as proc:
        seen = set()
        for i in range(60):
            pressed = (i // 2) % 2
            send(fd, 1, 304, pressed)
            send(fd, 3, 0, 24000 * pressed)
            send(fd, 0, 0, 0)
            time.sleep(0.25)
            sdl.SDL_PumpEvents()
            if sdl.SDL_GetGamepadButton(pad, 0) == bool(pressed) and (
                    sdl.SDL_GetGamepadAxis(pad, 0) > 10000) == bool(pressed):
                seen.add(pressed)
            if proc.poll() is not None and len(seen) == 2:
                break
        assert seen == {0, 1}, seen
        print("PASS: SDL3 gamepad button, release and analog axis")
        assert proc.wait(timeout=15) == 0
    sdl.SDL_CloseGamepad(pad)
    sdl.SDL_Quit()
    fcntl.ioctl(fd, 0x5502)
