#!/usr/bin/python3 -I
"""Privileged, fixed-operation helper. Only the GUI receives the one-time PIN."""
import os
from pathlib import Path
import secrets
import subprocess
import sys
import fcntl

CERT = "/etc/pki/akmods/certs/public_key.der"


def run(*args, **kwargs):
    return subprocess.run(args, check=True, stdout=subprocess.PIPE, text=True,
                          **kwargs).stdout.strip()


def prepare():
    if Path("/sys/firmware/efi").exists() and run("mokutil", "--list-new"):
        return "pending"
    subprocess.run(["/usr/bin/sysvoid-nvidia-install"], stdout=sys.stderr, check=True)
    if not Path("/sys/firmware/efi").exists():
        return "ready"
    state = run("mokutil", "--sb-state")
    if "SecureBoot disabled" in state:
        return "ready"
    if "SecureBoot enabled" not in state:
        raise RuntimeError("Unknown Secure Boot state")
    result = run("mokutil", "--test-key", CERT)
    if result.endswith(" is already enrolled") or result.endswith(" is enrolled"):
        return "ready"
    if not result.endswith(" is not enrolled"):
        raise RuntimeError("Unknown enrollment state")
    if run("mokutil", "--list-new"):
        return "pending"
    pin = str(10000000 + secrets.randbelow(90000000))
    run("mokutil", "--import", CERT, input=(pin + "\n") * 2, start_new_session=True)
    if not run("mokutil", "--list-new"):
        raise RuntimeError("Firmware did not record the enrollment request")
    return "pin " + pin


if __name__ == "__main__":
    if os.geteuid() or len(sys.argv) != 1:
        sys.exit(2)
    os.environ.clear()
    os.environ.update(PATH="/usr/sbin:/usr/bin", LC_ALL="C", HOME="/root")
    os.chdir("/")
    with open("/run/sysvoid-nvidia.lock", "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        print(prepare())
