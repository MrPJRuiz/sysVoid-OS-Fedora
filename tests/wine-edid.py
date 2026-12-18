"""Regression tests for missing Xwayland EDID on KDE."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import runpy
import unittest

helper = runpy.run_path(str(Path(__file__).resolve().parents[1] / "scripts/wine-edid.py"))


class MonitorTest(unittest.TestCase):
    def test_only_missing_connected_outputs(self):
        report = ("Screen 0: current 1920 x 1080\n"
                  "DP-1 connected primary 1920x1080\n\tIdentifier: 0x21\n"
                  "DP-2 disconnected normal\n\tIdentifier: 0x22\n"
                  "HDMI-A-1 connected 1920x1080\n\tIdentifier: 0x23\n\tEDID:\n")
        self.assertEqual(list(helper["missing"](report)), [("DP-1", 33)])

    def test_unplug_does_not_skip_other_outputs(self):
        report = ("DP-1 connected normal\n  Identifier: 0x21\n"
                  "DP-2 connected normal\n  Identifier: 0x22\n")
        seen = []

        def read(name):
            seen.append(name)
            if name == "DP-1":
                raise FileNotFoundError(name)

        with patch("subprocess.check_output", return_value=report), \
                patch.dict(helper["main"].__globals__, read_edid=read):
            helper["main"]()
        self.assertEqual(seen, ["DP-1", "DP-2"])

    def test_require_unique_connector_and_valid_blocks(self):
        with TemporaryDirectory() as tmp:
            drm = Path(tmp)
            port = drm / "card1-DP-1"
            port.mkdir()
            (port / "status").write_text("connected\n")
            data = bytearray(256)
            data[1:7] = b"\xff" * 6
            data[126] = 1
            data[127] = -sum(data) % 256
            read = helper["read_edid"]
            for invalid in (b"", data[:128], data[:-1] + b"\x01"):
                (port / "edid").write_bytes(invalid)
                self.assertIsNone(read("DP-1", drm))
            (port / "edid").write_bytes(data)
            self.assertEqual(read("DP-1", drm), data)
            other = drm / "card2-DP-1"
            other.mkdir()
            (other / "status").write_text("connected\n")
            self.assertIsNone(read("DP-1", drm))


if __name__ == "__main__":
    unittest.main()
