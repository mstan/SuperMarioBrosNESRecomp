#!/usr/bin/env bash
# Title policy only; platform orchestration belongs to the pinned engine.
set -euo pipefail
REPO="$(cd "$(dirname "$0")/.." && pwd)"
NES_ENGINE="${NESRECOMP_ROOT:-$REPO/nesrecomp}"
APP_NAME="SuperMarioBros"
RELEASE_SLUG="SuperMarioBrosRecomp"
CMAKE_TARGET="SuperMarioBrosRecomp"
ROM_EXTS="nes"                             # AppRun auto-finds *.nes next to the AppImage
EXTRA_ARGS=""
REGEN_CMD=""                               # code generation runs at CMake configure, into the build tree
PREBUILD_CMD=""
POSTBUILD_CMD=""
# prod/debug -> extra cmake flags (the engine decides the build profile).
PROD_CMAKE_FLAGS=( -DNESRECOMP_REQUIRE_FALCON_OWNER_HELPER=ON )
[ -z "${SHADER_PRESET_DIR:-}" ] || PROD_CMAKE_FLAGS+=( "-DNESRECOMP_SHADER_PRESET_DIR:PATH=$SHADER_PRESET_DIR" )
DEBUG_CMAKE_FLAGS=( -DNESRECOMP_DEV_UI=ON )
REQUIRED_MOD_MANIFESTS=(
  "packages/super-mario-bros.enhancement.voxel-first-person/1.0.0/manifest.toml"
  "packages/nesrecomp.widescreen/1.0.0/manifest.toml"
  "packages/super-mario-bros.gameplay.free-backtracking/1.0.0/manifest.toml"
  "packages/super-mario-bros.gameplay.metroid-samus-player-replacement/1.0.0/manifest.toml"
  "packages/super-mario-bros.gameplay.s3k-sonic-player-replacement/1.0.0/manifest.toml"
  "packages/super-mario-bros.gameplay.simultaneous-coop/1.0.0/manifest.toml"
  "packages/super-mario-bros.gameplay.smash64-player-replacement/1.0.0/manifest.toml"
  "packages/super-mario-bros.gameplay.zelda2-link-player-replacement/1.0.0/manifest.toml"
)
nes_platform_stage() {
    local destination="$1" BUILT_DIR="$2"
[ -x "$BUILT_DIR/falcon_owner_assets" ] || { echo "ERROR: Linux Falcon owner-ROM helper missing" >&2; exit 1; }
[ -x "$BUILT_DIR/smb_hdpack_importer" ] || { echo "ERROR: HD Mod importer missing" >&2; exit 1; }
mkdir -p "$destination/assets"
(
  shopt -s dotglob nullglob
  for asset in "$BUILT_DIR/assets/"*; do
    if [[ ${asset##*/} == shaders ]]; then continue; fi
    cp -r -- "$asset" "$destination/assets/"
  done
)
# Shared engine staging already includes the configured shader assets.
cp "$BUILT_DIR/falcon_owner_assets" "$destination/falcon_owner_assets"
chmod 0755 "$destination/falcon_owner_assets"
cp "$BUILT_DIR/smb_hdpack_importer" "$destination/smb_hdpack_importer"
chmod 0755 "$destination/smb_hdpack_importer"
mkdir -p "$destination/THIRD-PARTY-LICENSES" "$destination/third_party/ymfm"
cp "$REPO/THIRD-PARTY-LICENSES/README.md" "$destination/THIRD-PARTY-LICENSES/README.md"
cp "$REPO/third_party/ymfm/LICENSE" "$destination/third_party/ymfm/LICENSE"

# Keep the component and font notices with the exact packaged assets.
ENGINE_SOURCE="${NESRECOMP_ROOT:-$REPO/nesrecomp}"
UI_SOURCE="${NESRECOMP_RECOMP_UI:-$REPO/recomp-ui}"
mkdir -p "$destination/licenses"
cp "$REPO/LICENSE" "$destination/licenses/Game-LICENSE.txt"
cp "$REPO/PERMISSIONS.md" "$destination/licenses/Game-PERMISSIONS.md"
cp "$ENGINE_SOURCE/LICENSE" "$destination/licenses/NESRecomp-LICENSE.txt"
cp "$ENGINE_SOURCE/runner/external/SDL2/COPYING.txt" "$destination/licenses/SDL2-COPYING.txt"
cp "$UI_SOURCE/LICENSE" "$destination/licenses/RecompUI-LICENSE.txt"
cp "$UI_SOURCE/src/third_party/imgui/LICENSE.txt" "$destination/licenses/ImGui-LICENSE.txt"
cp "$ENGINE_SOURCE/lib/recomp-net/LICENSE" "$destination/licenses/RecompNet-LICENSE.txt"
cp "$ENGINE_SOURCE/lib/retcomm-rbengine/LICENSE" "$destination/licenses/RBEngine-LICENSE.txt"
for notice in LatoLatin-OFL.txt NotoSansSymbols2-OFL.txt OpenMoji-LICENSE.txt; do
  cp "$REPO/tools/release-licenses/$notice" "$destination/licenses/$notice"
done

for manifest in "${REQUIRED_MOD_MANIFESTS[@]}"; do
  [ -f "$BUILT_DIR/mods/$manifest" ] || {
    echo "ERROR: built-in mod manifest missing: $manifest" >&2
    exit 1
  }
done


}
nes_platform_verify() {
    local shader_source="${SHADER_PRESET_DIR:-}"
    [ -n "$shader_source" ] || {
        echo "ERROR: display filters are required in releases; set SHADER_PRESET_DIR to the shared shader preset directory" >&2
        return 1
    }
    bash "$REPO/tools/test_appimage_layout.sh" "$1" "$shader_source"
}
source "$NES_ENGINE/tools/build_cycle_linux.sh" "$@"
