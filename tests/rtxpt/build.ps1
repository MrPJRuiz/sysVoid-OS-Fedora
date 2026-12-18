$ErrorActionPreference = 'Stop'
$env:GIT_LFS_SKIP_SMUDGE = '1'
git clone --depth 1 --branch v.1.9.0 https://github.com/NVIDIA-RTX/RTXPT.git src
if ($LASTEXITCODE -ne 0) {throw 'Source clone failed'}
Set-Location src
if ((git rev-parse HEAD) -ne '303b408ab81790a5051abd7573830b7a4112eb8e') {throw 'Unexpected revision'}
git submodule update --init --recursive --jobs 4 -- External
if ($LASTEXITCODE -ne 0) {throw 'Dependency checkout failed'}
# DXR 1.1 has no opacity micromaps. Select the original RayQuery overload.
Get-ChildItem Rtxpt -Recurse -File -Include *.hlsl,*.hlsli | ForEach-Object {
  $s = [IO.File]::ReadAllText($_.FullName)
  $fixed = $s.Replace(', RAYQUERY_FLAG_ALLOW_OPACITY_MICROMAPS>', '>')
  if ($s -ne $fixed) { [IO.File]::WriteAllText($_.FullName,$fixed) }
}
$header = (Resolve-Path Rtxpt/SampleCommon/ExtendedScene.h).Path
[IO.File]::WriteAllText($header, [IO.File]::ReadAllText($header).Replace('virtual [[nodiscard]]', '[[nodiscard]] virtual'))
# Use the sample's individual BLAS builder when Wine returns zero compaction sizes.
$blas = (Resolve-Path Rtxpt/SampleCommon/BlasCompactor.cpp).Path
$code = [IO.File]::ReadAllText($blas).Replace('m_available = m_device->getGraphicsAPI() == nvrhi::GraphicsAPI::D3D12;', 'm_available = false;')
[IO.File]::WriteAllText($blas,$code)
# Shared payload headers need explicit qualifiers for cs_6_6 too.
$shader = (Resolve-Path Rtxpt/SampleCommon/ShaderCompilerUtils.cpp).Path
$code = [IO.File]::ReadAllText($shader).Replace('if (options.Profile == ShaderProfile::Library_6_6)', 'if (options.Profile == ShaderProfile::Library_6_6 || options.Profile == ShaderProfile::Compute_6_6)')
[IO.File]::WriteAllText($shader,$code)
cmake --version
cmake -S . -B build -G 'Visual Studio 18 2026' -A x64 '-DRTXPT_D3D_AGILITY_SDK_VERSION_NAME:STRING=' -DDONUT_WITH_VULKAN=OFF
if ($LASTEXITCODE -ne 0) {throw 'Configure failed'}
if (!(Select-String -LiteralPath build/CMakeCache.txt -Pattern '^NVRHI_D3D12_WITH_DXR12_OPACITY_MICROMAP:BOOL=OFF$' -Quiet)) {throw 'DXR 1.2 opacity micromaps enabled'}
cmake --build build --config Release --target Rtxpt IntroSample --parallel 3
if ($LASTEXITCODE -ne 0) {throw 'Compile failed'}
foreach ($file in 'bin/Rtxpt.exe','bin/IntroSample.exe','bin/ShaderPrecompiled/Rtxpt/dxil') {
  if (!(Test-Path -LiteralPath $file)) {throw "Missing $file"}
}
Get-FileHash bin/*.exe
Push-Location bin
try {
    Compress-Archive -Path Rtxpt.exe,IntroSample.exe,ShaderPrecompiled -DestinationPath ../../rtxpt-dxr11.zip
} finally {
    Pop-Location
}
