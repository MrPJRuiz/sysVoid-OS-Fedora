# RTXPT 1.9.0 compatibility test

These optional QA steps rebuild NVIDIA's two Windows samples for DX12 under
Wine. The ISO does not ship the demos, assets or proprietary DLLs. Use
[NVIDIA's release](https://github.com/NVIDIA-RTX/RTXPT/releases/tag/v.1.9.0)
and follow its licensing terms. Keep the originals separate.

On the RTX 3090 with driver 620.85.02, the stock path tracer and hybrid
sample triggered Xid 13 or 109. The compatibility build uses the older DXR
path without the Agility SDK, omits the opacity micromap flag from ray
queries, enables payload qualifiers for compute shaders and builds geometry
individually. Wine returned zero compacted sizes for 777 meshes during
diagnosis. These changes were tested together, so the results do not
identify a single root cause.

1. In a new empty directory on Windows, run `pwsh -File /path/to/build.ps1`
   with Git, CMake 4.5, Visual Studio 2026 C++ tools and the Windows SDK.
   The script fetches the pinned source and dependencies and produces
   `rtxpt-dxr11.zip`. Use a fresh PowerShell process for the build.
2. Extract NVIDIA's matching x64 release on Linux. From this directory run
   `bash prepare.sh /path/to/rtxpt_v.1.9.0_binaries /path/to/rtxpt-dxr11.zip /path/to/new-folder`.
   This uses the original assets and runtime libraries with fresh shader caches.
3. Enable DLSS for the test prefix in sysVoid NVIDIA Setup. Use the Build 9
   Wine launcher with its default NVIDIA descriptor workaround. Run
   `bash run.sh /path/to/new-folder path` or `bash run.sh /path/to/new-folder hybrid`.
   Both use the 1080p Bistro scene. The first uses DLSS Super Resolution,
   the second uses Ray Reconstruction. The launcher sets a per-process
   Shader Model 6.8 cap and disables shader execution reordering.
4. Check for a visible rendered scene, sustained frame updates, DLSS activity
   and no new NVIDIA Xids in the kernel journal. Stop on a GPU fault. A
   successful device creation alone is insufficient. These are compatibility
   checks, not standardized game benchmark scores.
