#!/usr/bin/env bash
set -euo pipefail

PREFIX="${PREFIX:-$HOME/.local}"
APP_DIR="$PREFIX/share/applications"
ICON_BASE="$PREFIX/share/icons/hicolor"

rm -f "$PREFIX/bin/lucky-calc"
rm -f "$APP_DIR/lucky-calc.desktop"
rm -f "$PREFIX/share/metainfo/io.github.dezaetterg.LuckyCalc.metainfo.xml"

for size in 48 128 256; do
  rm -f "$ICON_BASE/${size}x${size}/apps/lucky-calc.png"
done

if command -v update-desktop-database >/dev/null 2>&1; then
  update-desktop-database "$APP_DIR" >/dev/null 2>&1 || true
fi
if command -v gtk-update-icon-cache >/dev/null 2>&1; then
  gtk-update-icon-cache -f -t "$ICON_BASE" >/dev/null 2>&1 || true
fi

echo "Removed Lucky Calc from $PREFIX"
