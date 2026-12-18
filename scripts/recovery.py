#!/usr/bin/python3 -I
"""Bootable Btrfs checkpoints for the standard installed Fedora KDE layout."""
import ctypes
import datetime
import fcntl
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import time

BOOT = Path("/boot")
ENTRIES = BOOT / "loader/entries"
STORE = "sysvoid-recovery"
ID = r"[0-9]{8}-[0-9]{6}"
os.environ.update(PATH="/usr/sbin:/usr/bin", LC_ALL="C")


def run(*args):
    return subprocess.check_output(args, text=True).strip()


def field(path, name):
    return run("findmnt", "-nro", name, "-M", path)


def entry(key):
    return ENTRIES / f"0-sysvoid-{key}.conf"


def atomic(path, data):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as fp:
        fp.write(data.encode())
        fp.flush()
        os.fsync(fp.fileno())
    os.replace(fp.name, path)
    run("restorecon", path)


def remove(store, key):
    entry(key).unlink(missing_ok=True)
    run("btrfs", "subvolume", "delete", store / key)
    shutil.rmtree(BOOT / STORE / key)


def create(store, action):
    if field("/", "FSROOT") != "/root":
        return
    kernel = os.uname().release
    machine = Path("/etc/machine-id").read_text().strip()
    source = ENTRIES / f"{machine}-{kernel}.conf"
    original = source.read_text()
    linux, initrd = "vmlinuz-" + kernel, f"initramfs-{kernel}.img"
    if (not re.search(r"^options .*\brootflags=subvol=root(?: |$)", original, re.M)
            or f"linux /{linux}\n" not in original or f"initrd /{initrd}" not in original):
        raise ValueError("unsupported boot entry")
    existing = sorted(p.name for p in store.iterdir() if re.fullmatch(ID, p.name)
                      and entry(p.name).is_file() and (BOOT / STORE / p.name / "source").is_file())
    if (existing and action == "update" and "(driver)" in entry(existing[-1]).read_text()
            and 0 <= time.time() - entry(existing[-1]).stat().st_mtime < 180):
        return
    needed = sum((BOOT / name).stat().st_size for name in (linux, initrd))
    if shutil.disk_usage("/").free < 8 * 1024**3:
        raise ValueError("less than 8 GiB free on root")
    # Retain at least the two newest copies when rotating on smaller ESP-era layouts.
    reserve = 512 * 1024**2
    if (len(existing) >= 3 and shutil.disk_usage(BOOT).free < needed + reserve
            and existing[0] not in run("grub2-editenv", "-", "list")):
        remove(store, existing.pop(0))
    if shutil.disk_usage(BOOT).free < needed + reserve:
        raise ValueError("preserving 512 MiB of boot space")
    key = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%d-%H%M%S")
    snapshot = store / key
    files = BOOT / STORE / key
    files.mkdir(mode=0o700, parents=True)
    created = False
    try:
        for name in linux, initrd:
            shutil.copy2(BOOT / name, files / name)
        (files / "source").write_text(original)
        run("btrfs", "subvolume", "snapshot", "/", snapshot)
        created = True
        fstab = snapshot / "etc/fstab"
        data, count = re.subn(r"^(\S+\s+/\s+btrfs\s+\S*?\bsubvol=)/?root(?=,|\s)",
                              rf"\g<1>{STORE}/{key}", fstab.read_text(), flags=re.M)
        if count != 1:
            raise ValueError("unsupported fstab")
        fstab.write_text(data)
        for link in ("system-update", "etc/system-update"):
            if (snapshot / link).is_symlink():
                (snapshot / link).unlink()
        data = re.sub("^title .*", f"title sysVoid OS recovery {key} UTC ({action})",
                      original, flags=re.M)
        data = re.sub("^version .*", "version 0", data, flags=re.M)
        data = data.replace("rootflags=subvol=root", f"rootflags=subvol={STORE}/{key}")
        for name in linux, initrd:
            data = data.replace("/" + name, f"/{STORE}/{key}/{name}")
        run("sync", "-f", files)
        atomic(entry(key), data)
    except Exception:
        entry(key).unlink(missing_ok=True)
        if created:
            run("btrfs", "subvolume", "delete", snapshot)
        shutil.rmtree(files)
        raise
    print("Created", key, file=sys.stderr)
    defaults = run("grub2-editenv", "-", "list")
    for old in existing[:-2]:
        if old not in defaults:
            remove(store, old)


def promote(store):
    # Only from a separately booted copy. Keep the displaced root for inspection.
    match = re.fullmatch(f"/{STORE}/({ID})", field("/", "FSROOT"))
    if not match:
        raise ValueError("boot a recovery entry first")
    key = match[1]
    files = BOOT / STORE / key
    kernel = os.uname().release
    original = (files / "source").read_text()
    machine = Path("/etc/machine-id").read_text().strip()
    normal = ENTRIES / f"{machine}-{kernel}.conf"
    if f"linux /vmlinuz-{kernel}\n" not in original:
        raise ValueError("kernel mismatch")
    root = store.parent / "root"
    if run("btrfs", "subvolume", "list", "-o", root):
        raise ValueError("nested root subvolumes require manual recovery")
    backup = store / ("previous-" + key)
    run("btrfs", "subvolume", "snapshot", "/", backup)
    fstab = backup / "etc/fstab"
    fstab.write_text(fstab.read_text().replace(f"subvol={STORE}/{key}", "subvol=root"))
    for name in f"vmlinuz-{kernel}", f"initramfs-{kernel}.img":
        tmp = files / (name + ".tmp")
        shutil.copy2(files / name, tmp)
        os.replace(tmp, BOOT / name)
    atomic(normal, original)
    run("grub2-set-default", normal.stem)
    exchange = ctypes.CDLL(None, use_errno=True).renameat2
    if exchange(-100, os.fsencode(backup), -100, os.fsencode(root), 2):
        raise OSError(ctypes.get_errno(), "root exchange failed")
    run("sync")
    print("Root restored. Restart to finish. Previous root retained at", backup.name)


def main(action):
    if action not in ("create", "update", "driver", "list", "restore"):
        raise ValueError("use create, list or restore")
    if os.getuid() != 0:
        raise ValueError("run with sudo")
    if (field("/", "FSTYPE") != "btrfs" or not os.path.ismount("/home")
            or not os.path.ismount(BOOT) or field("/home", "FSROOT") != "/home"
            or field(BOOT, "FSTYPE") != "ext4"
            or field("/", "UUID") != field("/home", "UUID")):
        if action in ("update", "driver"):
            return
        raise ValueError("requires standard Btrfs root and home with separate /boot")
    with open("/run/sysvoid-recovery.lock", "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        tmp = tempfile.mkdtemp(dir="/run")
        run("mount", "-t", "btrfs", "-o", "subvolid=5", "UUID=" + field("/", "UUID"), tmp)
        try:
            store = Path(tmp) / STORE
            store.mkdir(mode=0o700, exist_ok=True)
            if store.is_symlink() or store.stat().st_uid or store.stat().st_mode & 0o077:
                raise ValueError("unsafe recovery directory")
            if action == "restore":
                promote(store)
            elif action == "list":
                for p in sorted(store.iterdir()):
                    print(p.name)
            else:
                create(store, action)
        finally:
            run("umount", tmp)
            os.rmdir(tmp)


if __name__ == "__main__":
    try:
        main(sys.argv[1] if len(sys.argv) == 2 else "list")
    except (ValueError, OSError, subprocess.SubprocessError) as error:
        print("sysVoid recovery:", error, file=sys.stderr)
        sys.exit(1)
