"""Exercise the actual systemd commands against a temporary, fake sysfs."""
from pathlib import Path
import shlex
import subprocess
import tempfile

base = Path(__file__).resolve().parents[1]
systemd = base / "kiwi/root/usr/lib/systemd"
name = "sysvoid-pci-reset.service"
unit = (systemd / "system" / name).read_text().splitlines()
for condition in (
    "ConditionVirtualization=no",
    "ConditionPathExists=/sys/firmware/efi/runtime",
    "ConditionKernelCommandLine=!reboot",
    "ConditionPathExists=!/etc/sysvoid/disable-pci-reset",
    "ConditionPathExists=!/etc/sysvoid/disable-efi-reset",
    "WantedBy=multi-user.target",
):
    assert condition in unit, condition
assert "enable " + name in (systemd / "system-preset/69-sysvoid-reset.preset").read_text().splitlines()
assert name in (base / "kiwi/config.sh").read_text()

defaults = {
    "class/dmi/id/board_vendor": "Gigabyte Technology Co., Ltd.",
    "class/dmi/id/board_name": "Z790 AORUS ELITE AX",
    "class/dmi/id/bios_version": "FQb",
    "kernel/reboot/type": "acpi",
    "kernel/reboot/mode": "cold",
    "kernel/reboot/force": "0",
}


def check(changes, expected):
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        for key, value in (defaults | changes).items():
            path = root / key
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(value + "\n")
        for line in unit:
            if not line.startswith(("ExecCondition=", "ExecStart=")):
                continue
            cmd = line.split("=", 1)[1]
            if cmd.startswith("/usr/bin/sh "):
                assert cmd == "/usr/bin/sh -c 'echo pci > /sys/kernel/reboot/type'"
            else:
                assert cmd.startswith("/usr/bin/grep -Fxq ")
            args = shlex.split(cmd.replace("/sys/", temp + "/"))
            result = subprocess.run(args)
            if line.startswith("ExecCondition=") and result.returncode == 1:
                break
            result.check_returncode()
        assert (root / "kernel/reboot/type").read_text().strip() == expected
        for key, value in (defaults | changes).items():
            if key != "kernel/reboot/type":
                assert (root / key).read_text().strip() == value


check({}, "pci")
for key, value in (
    ("class/dmi/id/board_vendor", "Other"),
    ("class/dmi/id/board_name", "Z790 AORUS ELITE"),
    ("class/dmi/id/bios_version", "FQc"),
    ("kernel/reboot/mode", "warm"),
    ("kernel/reboot/force", "1"),
):
    check({key: value}, "acpi")
for method in ("efi", "kbd", "pci"):
    check({"kernel/reboot/type": method}, method)
print("PASS: PCI cold reset and eight exclusion or repeat cases")
