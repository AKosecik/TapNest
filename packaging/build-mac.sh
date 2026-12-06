#!/bin/bash
# TapNest.app ve .dmg üretir: dist/TapNest.app, dist/TapNest.dmg
set -e
cd "$(dirname "$0")/.."
PY="${PYTHON:-.venv/bin/python}"

mkdir -p build/icon.iconset
for size in 16 32 64 128 256 512; do
  sips -z $size $size tapnest/web/panel/icon.png --out build/icon.iconset/icon_${size}x${size}.png >/dev/null
  sips -z $((size*2)) $((size*2)) tapnest/web/panel/icon.png --out build/icon.iconset/icon_${size}x${size}@2x.png >/dev/null
done
iconutil -c icns build/icon.iconset -o build/TapNest.icns

"$PY" -m PyInstaller --noconfirm --clean --workpath build/pyi --distpath dist packaging/TapNest.spec

STAGE=build/dmg
rm -rf "$STAGE" dist/TapNest.dmg
mkdir -p "$STAGE"
cp -R dist/TapNest.app "$STAGE/"
ln -s /Applications "$STAGE/Applications"
hdiutil create -quiet -volname TapNest -srcfolder "$STAGE" -ov -format UDZO dist/TapNest.dmg
echo "Hazır: dist/TapNest.dmg"
