param(
    [string]$Rom,
    [string]$BuildDir = 'build_release',
    [string]$EngineRoot,
    [string]$RecompUi
)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
if (-not $EngineRoot) { $EngineRoot = Join-Path $root 'nesrecomp' }
if (-not $Rom) {
    foreach ($name in 'baserom.nes','Super Mario Bros. (USA).nes','Super Mario Bros. (World).nes') {
        $candidate = Join-Path $root $name
        if (Test-Path -LiteralPath $candidate -PathType Leaf) { $Rom = $candidate; break }
    }
}
if (-not $Rom) { throw 'Supply -Rom with the original USA/World NTSC ROM path.' }
$build = if ([IO.Path]::IsPathRooted($BuildDir)) { $BuildDir } else { Join-Path $root $BuildDir }
$flags=@('-DNESRECOMP_REQUIRE_FALCON_OWNER_HELPER=ON')
& (Join-Path $EngineRoot 'tools/build_cycle_windows.ps1') -ProjectRoot $root -Rom $Rom -BuildDir $build -EngineRoot $EngineRoot -RecompUi $RecompUi -CMakeArgs $flags
