"""Exercise the installed Wine launch policy without a real GPU or prefix."""
import importlib.util
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from subprocess import CompletedProcess, TimeoutExpired
import unittest

path = Path(__file__).resolve().parents[1] / "scripts/wine-launch.py"
spec = importlib.util.spec_from_file_location("renderer", path)
renderer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(renderer)


class RendererTest(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        base = Path(temp.name)
        renderer.PREFIX = base / "prefix"
        renderer.ROOT = base / "graphics"
        renderer.BUILTIN = base / "builtin"
        renderer.MODE = "auto"
        renderer.PREFIX.mkdir()
        (renderer.PREFIX / "system.reg").touch()
        self.system = renderer.PREFIX / "drive_c/windows/system32"
        for arch, folder, wine in (("x64", "system32", "x86_64"), ("x32", "syswow64", "i386")):
            for name in renderer.DXVK + renderer.PROTON:
                for directory in (renderer.BUILTIN / (wine + "-windows"),
                                  renderer.ROOT / arch, self.system.parent / folder):
                    directory.mkdir(parents=True, exist_ok=True)
                    (directory / (name + ".dll")).write_text(name)

    def test_hardware(self):
        for version, kind, expected in (("1.2", "DISCRETE_GPU", False), ("1.4", "CPU", False),
                                        ("1.3", "INTEGRATED_GPU", True), ("1.4", "DISCRETE_GPU", True)):
            output = f"GPU0:\n apiVersion = {version}.1\n deviceType = PHYSICAL_DEVICE_TYPE_{kind}"
            with patch("subprocess.run", return_value=CompletedProcess([], 0, output)):
                self.assertEqual(renderer.hardware(), expected)

    def test_nvidia_descriptor_policy(self):
        for nvidia, opt, initial, expected in (
                (True, "", "", "no_descriptor_heap"),
                (True, "", "debug", "debug,no_descriptor_heap"),
                (True, "", "no_descriptor_heap,debug", "no_descriptor_heap,debug"),
                (True, "auto", "debug", "debug"),
                (False, "", "debug", "debug")):
            with self.subTest(nvidia=nvidia, opt=opt, initial=initial), \
                    patch.object(Path, "is_dir", return_value=nvidia), \
                    patch.dict(renderer.os.environ, dict(VKD3D_CONFIG=initial,
                               SYSVOID_WINE_DESCRIPTOR_HEAP=opt), clear=True):
                renderer.configure_nvidia_d3d12()
                renderer.configure_nvidia_d3d12()
                self.assertEqual(renderer.os.environ["VKD3D_CONFIG"], expected)

    def test_dx12_probe_inherits_nvidia_workaround(self):
        with patch.object(renderer, "hardware", return_value=True), \
                patch.dict(renderer.os.environ, {}, clear=True), \
                patch.object(Path, "is_dir", return_value=True), \
                patch("subprocess.run", return_value=CompletedProcess([], 0)) as run:
            self.assertEqual(renderer.setup(), renderer.DXVK + renderer.PROTON)
            self.assertEqual(run.call_args.args[0][-1], "12")
            self.assertEqual(run.call_args.kwargs["env"]["VKD3D_CONFIG"], "no_descriptor_heap")

    def test_overlay_isolation(self):
        env = dict(MANGOHUD="1", DXVK_HUD="fps", VKD3D_HUD="full",
                   VK_INSTANCE_LAYERS="VK_LAYER_MANGOHUD_overlay_x86_64:other",
                   VK_LOADER_LAYERS_ENABLE="VK_LAYER_MESA_overlay")
        with patch.dict(renderer.os.environ, env, clear=True):
            renderer.disable_overlays()
            with patch("subprocess.run", return_value=CompletedProcess([], 0)) as run:
                self.assertTrue(renderer.probe("12"))
                for actual in (renderer.os.environ, run.call_args.kwargs["env"]):
                    self.assertEqual(actual["DISABLE_MANGOHUD"], "1")
                    self.assertEqual(actual["VK_INSTANCE_LAYERS"], "other")
                    for key in env.keys() - {"VK_INSTANCE_LAYERS"}:
                        self.assertNotIn(key, actual)

    def test_failed_d3d11(self):
        with patch.object(renderer, "hardware", return_value=True), patch.object(renderer, "probe", return_value=False):
            self.assertFalse(renderer.setup())
            self.assertFalse((self.system / "dxgi.dll").is_symlink())

    def test_probe_timeout(self):
        with patch("subprocess.run", side_effect=TimeoutExpired("wine", 25)):
            self.assertFalse(renderer.probe("11"))

    def test_dxvk_only(self):
        with patch.object(renderer, "hardware", return_value=True), patch.object(renderer, "probe", side_effect=[True, False]):
            self.assertEqual(renderer.setup(), renderer.DXVK)
            self.assertTrue((self.system / "dxgi.dll").is_symlink())
            self.assertFalse((self.system / "d3d12.dll").is_symlink())

    def test_foreign_dll(self):
        foreign = self.system / "d3d11.dll"
        foreign.write_text("custom")
        with patch.object(renderer, "hardware", return_value=True), patch.object(renderer, "probe", return_value=True):
            self.assertFalse(renderer.setup())
            self.assertEqual(foreign.read_text(), "custom")
            self.assertFalse((self.system / "dxgi.dll").is_symlink())

    def test_gpu_removed(self):
        with patch.object(renderer, "hardware", return_value=True), patch.object(renderer, "probe", return_value=True):
            for _ in range(2):
                self.assertEqual(renderer.setup(), renderer.DXVK + renderer.PROTON)
        with patch.object(renderer, "hardware", return_value=False), patch("os.geteuid", return_value=1000), \
                patch("sys.argv", ["wine", "test.exe"]), patch.dict("os.environ", {}, clear=True), patch("os.execv"):
            renderer.main()
            self.assertEqual(renderer.os.environ["WINEDLLOVERRIDES"],
                             "dxgi,d3d8,d3d9,d3d10core,d3d11=b;d3d12,d3d12core=b")


if __name__ == "__main__":
    unittest.main()
