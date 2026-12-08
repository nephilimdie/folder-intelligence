#!/bin/sh
# Builds "Folder Intelligence.app" in mac/build/, linked to this project's Python engine.
#   ./build.sh            build only
#   ./build.sh --install  also copy it to ~/Applications and refresh the Finder Services menu
set -eu
cd "$(dirname "$0")"
ROOT="$(cd .. && pwd)"
ENGINE="$ROOT/.venv/bin/folder-intelligence"
VERSION="$(sed -n 's/^__version__ = "\(.*\)"/\1/p' "$ROOT/src/folder_intelligence/__init__.py")"
APP="build/Folder Intelligence.app"

swift build -c release --arch arm64
rm -rf "$APP"
mkdir -p "$APP/Contents/MacOS" "$APP/Contents/Resources"
cp "$(swift build -c release --arch arm64 --show-bin-path)/FolderIntelligence" "$APP/Contents/MacOS/"
sed -e "s|__VERSION__|$VERSION|g" -e "s|__ENGINE__|$ENGINE|g" Resources/Info.plist > "$APP/Contents/Info.plist"
cp -R Resources/en.lproj Resources/it.lproj "$APP/Contents/Resources/"

# icon
ICONSET="build/AppIcon.iconset"
rm -rf "$ICONSET" && mkdir -p "$ICONSET"
swift scripts/make-icon.swift build/icon-1024.png folder
for s in 16 32 128 256 512; do
  sips -z $s $s build/icon-1024.png --out "$ICONSET/icon_${s}x${s}.png" >/dev/null
  sips -z $((s*2)) $((s*2)) build/icon-1024.png --out "$ICONSET/icon_${s}x${s}@2x.png" >/dev/null
done
iconutil -c icns "$ICONSET" -o "$APP/Contents/Resources/AppIcon.icns"

# A local signing certificate keeps the same identity across builds, so macOS remembers the
# permissions (Contacts, Photos…); without it the app is signed ad hoc and asks again every build.
IDENTITY="Folder Intelligence Local Signing"
if security find-identity -p codesigning 2>/dev/null | grep -q "$IDENTITY"; then
  codesign --force --sign "$IDENTITY" --timestamp=none "$APP"
else
  codesign --force --sign - --timestamp=none "$APP"
fi
echo "Built: $APP (engine: $ENGINE)"
[ -x "$ENGINE" ] || echo "Warning: engine not found at $ENGINE (create the .venv first)"

if [ "${1:-}" = "--install" ]; then
  mkdir -p "$HOME/Applications"
  rm -rf "$HOME/Applications/Folder Intelligence.app"
  cp -R "$APP" "$HOME/Applications/"
  /System/Library/CoreServices/pbs -update || true
  echo "Installed: ~/Applications/Folder Intelligence.app"
fi
