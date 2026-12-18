"""Hardware-independent launch, power, shortcut and recovery tests."""
import os
from pathlib import Path
import runpy
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch, Mock

ROOT = Path(__file__).resolve().parents[1] / "scripts"


def script(name):
    return runpy.run_path(str(ROOT / (name + ".py")))["main"].__globals__


class Desktop(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        env = patch.dict(os.environ, HOME=tmp.name, USER="tester",
                         XDG_DATA_HOME=tmp.name, XDG_CACHE_HOME=tmp.name)
        env.start()
        self.addCleanup(env.stop)
        for name in ("SYSVOID_GAME_MODE", "SYSVOID_GAME_ACTIVE", "SYSVOID_GAME_BACKEND"):
            os.environ.pop(name, None)

    def test_game_detection(self):
        game = script("wine-launch")["game_target"]
        for name in ("IntroSample.exe", "RTxPt.exe", "Demo-Win64-Shipping.exe", "ffxiv_dx11.exe"):
            self.assertTrue(game([name]))
        for name in ("notepad.exe", "install.exe", "msiexec", "update.bat"):
            self.assertFalse(game([name]))
        os.environ["SYSVOID_GAME_MODE"] = "off"
        self.assertFalse(game(["Rtxpt.exe"]))

    def test_battery(self):
        gaming = script("gaming")
        power = self.home / "BAT0"
        power.mkdir()
        (power / "type").write_text("Battery")
        (power / "status").write_text("Discharging")
        with patch.object(Path, "glob", return_value=[power]):
            self.assertFalse(gaming["eligible"]())
            (power / "scope").write_text("Device")
            self.assertTrue(gaming["eligible"]())
            self.assertFalse(gaming["portable"]())

    def test_unplug(self):
        gaming = script("gaming")
        api = Mock()
        gaming.update(hold=lambda: (api, 99), eligible=Mock(side_effect=[True, True, False]),
                      portable=lambda: True)
        with patch("os.geteuid", return_value=1000), patch("subprocess.Popen") as process:
            child = process.return_value.__enter__.return_value
            child.wait.side_effect = [gaming["subprocess"].TimeoutExpired("demo", 15), 0]
            self.assertEqual(gaming["main"](["/bin/true"]), 0)
            api.ReleaseProfile.assert_called_once_with(99, timeout=2)

    def test_cache(self):
        gaming = script("gaming")
        with patch.dict(os.environ, {"XDG_CACHE_HOME": str(self.home), "SteamAppId": "123",
                                     "DXVK_SHADER_CACHE_PATH": "/custom"}, clear=True), \
                patch("shutil.disk_usage", return_value=Mock(free=4 * 1024**3)):
            gaming["shader_cache"](["runtime-1"])
            cache = os.environ.pop("VKD3D_SHADER_CACHE_PATH")
            gaming["shader_cache"](["runtime-2"])
            self.assertEqual(cache, os.environ["VKD3D_SHADER_CACHE_PATH"])
            self.assertEqual(os.environ["DXVK_SHADER_CACHE_PATH"], "/custom")

    def test_game_exit(self):
        gaming = script("gaming")
        api = Mock()
        gaming.update(hold=lambda: (api, 42), eligible=lambda: True, portable=lambda: False)
        with patch("os.geteuid", return_value=1000), patch("subprocess.call", return_value=7) as call:
            self.assertEqual(gaming["main"](["/bin/false"]), 7)
            call.assert_called_once()
            api.ReleaseProfile.assert_called_once_with(42, timeout=2)
        self.assertEqual(os.environ["DISABLE_MANGOHUD"], "1")

    def test_exe_icon(self):
        app = script("windows")
        exe = self.home / "Example #1.exe"
        exe.touch()
        key = app["digest"](exe)
        folder = app["ROOT"] / key
        folder.mkdir(parents=True)
        meta = dict(installer=False, game=True, source=str(exe))

        def preview(cmd, **kwargs):
            self.assertEqual(cmd, ["/usr/bin/kioclient", "cat", "thumbnail:" + exe.as_uri()[5:]])
            kwargs["stdout"].write(b"\x89PNG\r\n\x1a\n")

        with patch("subprocess.run", side_effect=preview) as render:
            app["publish"](key, meta)
            launcher = next(app["MENU"].glob("*.desktop"))
            icon = app["ICONS"] / (launcher.stem + ".png")
            before = (launcher.stat().st_ino, icon.stat().st_ino)
            app["publish"](key, meta)
            render.assert_called_once()
            self.assertEqual(before, (launcher.stat().st_ino, icon.stat().st_ino))
        text = next(app["MENU"].glob("*.desktop")).read_text()
        self.assertIn(f"Icon={launcher.stem}\n", text)
        self.assertEqual(icon.read_bytes(), (folder / "portable.png").read_bytes())
        exe.unlink()
        app["publish"](key, meta)
        self.assertFalse(icon.exists())

    @patch("subprocess.run", side_effect=OSError)
    def test_shortcuts(self, render):
        app = script("windows")
        key = app["digest"]("installer")
        target = app["ROOT"] / key / "prefix/drive_c/ProgramData/Microsoft/Windows/Start Menu/Programs"
        target.mkdir(parents=True)
        link = target / "test\nExec=bad.lnk"
        link.touch()
        meta = dict(installer=True, game=True)
        app["publish"](key, meta)
        text = next(app["MENU"].glob("*.desktop")).read_text()
        self.assertEqual(text.count("\nExec="), 1)
        self.assertIn("Categories=Game;", text)
        self.assertIn("Icon=application-x-ms-dos-executable\n", text)
        self.assertEqual(render.call_args.args[0][1:4], ["winemenubuilder.exe", "-t", str(link)])
        link.unlink()
        app["publish"](key, meta)
        self.assertFalse(list(app["MENU"].glob("*.desktop")))
        with self.assertRaises(ValueError):
            app["load"]("../../untrusted")

    def test_skip_other_filesystems(self):
        recovery = script("recovery")
        recovery.update(field=lambda *args: "ext4", run=Mock())
        with patch("os.getuid", return_value=0):
            recovery["main"]("update")
            recovery["run"].assert_not_called()


unittest.main()
