#!/usr/bin/env bash
set -euo pipefail
# Repack the .deb as dist/Pararena2-<version>-linux.flatpak. Usage:
#   scripts/build-flatpak.sh path/to/pararena2_1.2.3_amd64.deb [--install]
#
# Needs dpkg-deb, flatpak and flatpak-builder. The runtime comes from Flathub
# (user installation) on the first build, and installing the bundle fetches
# it from there too.
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
readonly APP_ID=com.softdorothy.pararena2
readonly MANIFEST="$ROOT/flatpak/$APP_ID.yml"
readonly FLATHUB_REPO=https://dl.flathub.org/repo/flathub.flatpakrepo
readonly WORK="$ROOT/dist/flatpak"

die() { echo "build-flatpak.sh: $*" >&2; exit 1; }

(($# >= 1)) || die "usage: scripts/build-flatpak.sh app.deb [--install]"
DEB="$1"
[[ -f "$DEB" ]] || die ".deb not found: $DEB"
for tool in dpkg-deb flatpak flatpak-builder; do
  command -v "$tool" >/dev/null 2>&1 || die "$tool not found"
done

rm -rf "$WORK/debroot" "$WORK/stage" "$WORK/build" "$WORK/repo"
mkdir -p "$WORK"
dpkg-deb -x "$DEB" "$WORK/debroot"
mv "$WORK/debroot/usr" "$WORK/stage"

flatpak remote-add --user --if-not-exists flathub "$FLATHUB_REPO"
# --disable-rofiles-fuse: containers (CI) have no FUSE, and a copy-only build
# gains nothing from it.
flatpak-builder --user --install-deps-from=flathub --force-clean \
  --disable-rofiles-fuse \
  --state-dir="$WORK/state" --repo="$WORK/repo" \
  "$WORK/build" "$MANIFEST"

# The game has to start in the runtime and find its asset pack.
flatpak-builder --run "$WORK/build" "$MANIFEST" \
  pararena2 --headless --cpu-demo --frames 900 --fast 8

VERSION="$(dpkg-deb -f "$DEB" Version)"
BUNDLE="$ROOT/dist/Pararena2-$VERSION-linux.flatpak"
flatpak build-bundle --runtime-repo="$FLATHUB_REPO" "$WORK/repo" "$BUNDLE" "$APP_ID"
if [[ "${2:-}" == --install ]]; then
  flatpak install --user -y --noninteractive "$BUNDLE"
fi
echo "Built ${BUNDLE#"$ROOT"/}"
