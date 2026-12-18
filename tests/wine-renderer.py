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

    @patch.dict("os.environ", {}, clear=True)
    def test_evercold_display(self):
        exe = renderer.PREFIX / "ffxiv-evercold-bench.exe"
        helper = exe.parent / "game/GraphAdapterDesc.exe"
        helper.parent.mkdir()
        helper.touch()
        gpu = [("NVIDIA GeForce RTX 3090", True)]
        env = renderer.os.environ
        renderer.evercold_display(["other.exe"], gpu)
        renderer.evercold_display([exe], gpu + [("Intel", False)])
        self.assertNotIn("DXVK_CONFIG_FILE", env)
        renderer.evercold_display([exe], gpu)
        config = Path(env["DXVK_CONFIG_FILE"])
        self.assertEqual(config.read_text(),
                         '[GraphAdapterDesc.exe]\ndxgi.customDeviceDesc = "RTX 3090"\n')
        env["DXVK_CONFIG_FILE"] = "custom"
        renderer.evercold_display([exe], gpu)
        self.assertEqual(env.pop("DXVK_CONFIG_FILE"), "custom")
        (exe.parent / "dxvk.conf").touch()
        renderer.evercold_display([exe], gpu)
        self.assertNotIn("DXVK_CONFIG_FILE", env)

    def test_probe_cache(self):
        gpu = renderer.Adapters([("AMD", False)])
        gpu.report = "adapter A"
        marker = renderer.PREFIX / "result"
        stamp = (marker, "good")
        with patch.object(renderer, "probe_stamp", return_value=stamp), \
                patch.object(renderer, "probe", return_value=True) as probe, \
                patch("time.monotonic", return_value=100) as clock:
            self.assertEqual(renderer.setup(gpu), renderer.DXVK + renderer.PROTON)
            self.assertEqual(probe.call_count, 2)
            clock.return_value = 219
            self.assertEqual(renderer.setup(gpu), renderer.DXVK + renderer.PROTON)
            self.assertEqual(probe.call_count, 2)
            self.assertEqual(renderer.setup([]), ())
            self.assertFalse(renderer.recent_success((marker, "different")))
            clock.return_value = 220
            probe.return_value = False
            self.assertFalse(renderer.setup(gpu))
            self.assertFalse(renderer.setup(gpu))
            self.assertEqual(probe.call_count, 4)
            marker.write_text("invalid")
            self.assertFalse(renderer.recent_success(stamp))

    def test_probe_identity(self):
        gpu = renderer.Adapters([("Intel", False)])
        gpu.report = "driver A"
        (renderer.ROOT / "x64/probe.exe").touch()
        with patch.object(renderer, "WINE", __file__), patch.object(Path, "is_dir", return_value=True), \
                patch.dict(renderer.os.environ, {}, clear=True):
            original = renderer.probe_stamp(gpu)
            self.assertIsNotNone(original)
            gpu.report = "driver B"
            self.assertNotEqual(original, renderer.probe_stamp(gpu))
            gpu.report = "driver A"
            renderer.os.environ["VK_DRIVER_FILES"] = "/different"
            self.assertNotEqual(original, renderer.probe_stamp(gpu))
            renderer.os.environ.clear()
            (renderer.ROOT / "x64/dxgi.dll").write_text("changed")
            self.assertNotEqual(original, renderer.probe_stamp(gpu))
            renderer.MODE = "probe"
            self.assertIsNone(renderer.probe_stamp(gpu))
            renderer.MODE = "auto"
            gpu.append(("NVIDIA", True))
            self.assertIsNone(renderer.probe_stamp(gpu))

    def test_hardware(self):
        for version, kind, expected in (("1.2", "DISCRETE_GPU", False), ("1.4", "CPU", False),
                                        ("1.3", "INTEGRATED_GPU", True), ("1.4", "DISCRETE_GPU", True),
                                        ("1.3", "VIRTUAL_GPU", True)):
            output = f"GPU0:\n apiVersion = {version}.1\n deviceType = PHYSICAL_DEVICE_TYPE_{kind}"
            with patch("subprocess.run", return_value=CompletedProcess([], 0, output)):
                self.assertEqual(bool(renderer.hardware()), expected)

    def test_vulkan_selection(self):
        def gpu(name, vendor, driver, kind="DISCRETE_GPU"):
            return (f"GPU0:\n apiVersion = 1.4.1\n deviceName = {name}\n"
                    f" vendorID = {vendor}\n driverID = DRIVER_ID_{driver}\n"
                    f" deviceType = PHYSICAL_DEVICE_TYPE_{kind}\n")

        intel = gpu("Intel", "0x8086", "INTEL_OPEN_SOURCE_MESA", "INTEGRATED_GPU")
        amd = gpu("AMD Radeon", "0x1002", "MESA_RADV")
        nv = gpu("NVIDIA RTX", "0x10de", "NVIDIA_PROPRIETARY")
        software = gpu("llvmpipe", "0x10005", "MESA_LLVMPIPE", "CPU")
        for report, selector, expected in (
                (nv + software, "", True), (nv + nv, "", True),
                (intel, "", False), (amd, "", False),
                (gpu("NVIDIA", "0x10de", "MESA_NVK"), "", False),
                (nv + intel, "", False), (intel + nv, "RTX", True),
                (nv + amd, "AMD", False), (nv + amd, "missing", False),
                (software, "", False)):
            with self.subTest(report=report, selector=selector), \
                    patch("subprocess.run", return_value=CompletedProcess([], 0, report)), \
                    patch.dict(renderer.os.environ, {"VKD3D_FILTER_DEVICE_NAME": selector}):
                self.assertEqual(renderer.nvidia_target(renderer.hardware()), expected)

    def test_failed_dx12_does_not_change_user_config(self):
        with patch.object(renderer, "hardware", return_value=[("RTX", True)]), \
                patch.object(Path, "is_dir", return_value=True), \
                patch.dict(renderer.os.environ, {"VKD3D_CONFIG": "debug"}, clear=True), \
                patch("subprocess.run", side_effect=[CompletedProcess([], 0), CompletedProcess([], 1)]) as run:
            self.assertEqual(renderer.setup(), renderer.DXVK)
            self.assertEqual(run.call_args.kwargs["env"]["VKD3D_CONFIG"], "debug,no_descriptor_heap")
            self.assertEqual(renderer.os.environ["VKD3D_CONFIG"], "debug")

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
                renderer.configure_nvidia_d3d12(renderer.os.environ)
                renderer.configure_nvidia_d3d12(renderer.os.environ)
                self.assertEqual(renderer.os.environ["VKD3D_CONFIG"], expected)

    def test_dx12_probe_inherits_nvidia_workaround(self):
        with patch.object(renderer, "hardware", return_value=[("RTX 3090", True)]), \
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
        with patch.object(renderer, "hardware", return_value=[("RTX 3090", True)]), patch.object(renderer, "probe", return_value=False):
            self.assertFalse(renderer.setup())
            self.assertFalse((self.system / "dxgi.dll").is_symlink())

    def test_probe_timeout(self):
        with patch("subprocess.run", side_effect=TimeoutExpired("wine", 25)):
            self.assertFalse(renderer.probe("11"))

    def test_dxvk_only(self):
        with patch.object(renderer, "hardware", return_value=[("RTX 3090", True)]), patch.object(renderer, "probe", side_effect=[True, False]):
            self.assertEqual(renderer.setup(), renderer.DXVK)
            self.assertTrue((self.system / "dxgi.dll").is_symlink())
            self.assertFalse((self.system / "d3d12.dll").is_symlink())

    def test_foreign_dll(self):
        foreign = self.system / "d3d11.dll"
        foreign.write_text("custom")
        with patch.object(renderer, "hardware", return_value=[("RTX 3090", True)]), patch.object(renderer, "probe", return_value=True):
            self.assertFalse(renderer.setup())
            self.assertEqual(foreign.read_text(), "custom")
            self.assertFalse((self.system / "dxgi.dll").is_symlink())

    def test_auto_dlss(self):
        devices = [("Intel", False), ("GeForce RTX 3090", True)]
        with patch.object(renderer, "NGX", renderer.ROOT), \
                patch.object(Path, "is_dir", return_value=True), \
                patch.dict("os.environ", {}, clear=True), patch("subprocess.run") as helper:
            libs = ["nvapi.dll", "nvapi64.dll", "nvngx.dll", "_nvngx.dll"]
            self.assertFalse(renderer.dlss_ready(devices, ""))
            for name in libs:
                (renderer.ROOT / name).write_text("driver")
            for excluded in ([], [("AMD", False)], [("RTX", False)], [("GTX 1080", True)]):
                self.assertFalse(renderer.dlss_ready(excluded, ""))
            for key, value in (("SYSVOID_WINE_DLSS", "off"), ("DXVK_FILTER_DEVICE_NAME", "Intel"),
                               ("VKD3D_FILTER_DEVICE_NAME", "Intel")):
                with patch.dict("os.environ", {key: value}):
                    self.assertFalse(renderer.dlss_ready(devices, ""))
            self.assertFalse(renderer.dlss_ready(devices, "nvapi64=b"))
            foreign = self.system / "nvngx.dll"
            foreign.write_text("custom")
            self.assertFalse(renderer.dlss_ready(devices, ""))
            self.assertEqual(foreign.read_text(), "custom")
            foreign.unlink()
            helper.assert_not_called()
            helper.side_effect = TimeoutExpired("helper", 30)
            self.assertFalse(renderer.dlss_ready(devices, ""))
            helper.reset_mock()

            def install(*args, **kwargs):
                self.assertEqual(kwargs["env"]["WINEPREFIX"], str(renderer.PREFIX))
                for name in libs:
                    folder = self.system.parent / "syswow64" if name == "nvapi.dll" else self.system
                    (folder / name).symlink_to(renderer.ROOT / name)
                (renderer.PREFIX / ".sysvoid-ngx").touch()

            helper.side_effect = install
            self.assertTrue(renderer.dlss_ready(devices, "winemenubuilder.exe=d"))
            self.assertTrue(renderer.dlss_ready(devices, ""))
            helper.assert_called_once()

    def test_dlss_launch_preserves_prefix_settings(self):
        with patch.object(renderer, "hardware", return_value=[("RTX 3090", True)]), \
                patch.object(renderer, "setup", return_value=renderer.DXVK), \
                patch.object(renderer, "dlss_ready", return_value=True) as ready, \
                patch("os.geteuid", return_value=1000), patch("os.execv"), \
                patch("sys.argv", ["wine", "launcher.exe"]), \
                patch.dict("os.environ", {"WINEDLLOVERRIDES": "winemenubuilder.exe=d"}, clear=True):
            renderer.main()
            ready.assert_called_once()
            env = renderer.os.environ
            self.assertIn("winemenubuilder.exe=d;", env["WINEDLLOVERRIDES"])
            self.assertIn("nvapi64,nvapi,nvngx,_nvngx=n", env["WINEDLLOVERRIDES"])
            self.assertIn("dxgi.hideNvidiaGpu = False", env["DXVK_CONFIG"])
            self.assertIn("dxgi.enableNVAPI = True", env["DXVK_CONFIG"])
            self.assertEqual(env["DISABLE_MANGOHUD"], "1")

    def test_hidden_nvidia_adapter_does_not_force_nvapi(self):
        (renderer.PREFIX / ".sysvoid-ngx").touch()
        with patch.object(renderer, "hardware", return_value=[("AMD", False)]), \
                patch.object(renderer, "probe", return_value=True), \
                patch.object(Path, "is_dir", return_value=True), \
                patch("os.geteuid", return_value=1000), patch("os.execv"), \
                patch("sys.argv", ["wine", "test.exe"]), patch.dict("os.environ", {}, clear=True):
            renderer.main()
            self.assertNotIn("nvapi", renderer.os.environ["WINEDLLOVERRIDES"])
            self.assertNotIn("VKD3D_CONFIG", renderer.os.environ)
            self.assertNotIn("DXVK_CONFIG", renderer.os.environ)

    def test_gpu_removed(self):
        with patch.object(renderer, "hardware", return_value=[("RTX 3090", True)]), patch.object(renderer, "probe", return_value=True):
            for _ in range(2):
                self.assertEqual(renderer.setup(), renderer.DXVK + renderer.PROTON)
        with patch.object(renderer, "hardware", return_value=[]), patch("os.geteuid", return_value=1000), \
                patch("sys.argv", ["wine", "test.exe"]), patch.dict("os.environ", {}, clear=True), patch("os.execv"):
            renderer.main()
            self.assertEqual(renderer.os.environ["WINEDLLOVERRIDES"],
                             "dxgi,d3d8,d3d9,d3d10core,d3d11=b;d3d12,d3d12core=b")


if __name__ == "__main__":
    unittest.main()
