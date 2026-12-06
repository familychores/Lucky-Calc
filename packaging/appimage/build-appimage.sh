#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
ARCH="$(uname -m)"
APPDIR="$ROOT_DIR/build/AppDir"
OUT_IMAGE="$ROOT_DIR/dist/Lucky-Calc-${ARCH}.AppImage"
PYTHON_BIN="${PYTHON_BIN:-python3}"

if [[ -x "$ROOT_DIR/.venv/bin/python" ]] && [[ -z "${PYTHON_BIN_EXPLICIT:-}" ]]; then
  PYTHON_BIN="$ROOT_DIR/.venv/bin/python"
fi

rm -rf "$APPDIR" "$ROOT_DIR/build/pyinstaller" "$ROOT_DIR/dist/lucky-calc"
mkdir -p "$APPDIR/usr/lib/lucky-calc" "$APPDIR/usr/bin"
mkdir -p "$APPDIR/usr/share/applications" "$APPDIR/usr/share/metainfo"
mkdir -p "$APPDIR/usr/share/icons/hicolor/256x256/apps" "$ROOT_DIR/dist"

"$PYTHON_BIN" -m PyInstaller --noconfirm --onedir --windowed \
  --workpath "$ROOT_DIR/build/pyinstaller" \
  --distpath "$ROOT_DIR/dist" \
  --add-data "$ROOT_DIR/assets:assets" \
  --hidden-import PIL._tkinter_finder \
  --hidden-import sympy \
  --hidden-import pygame \
  --collect-submodules lucky_calc \
  --name lucky-calc \
  "$ROOT_DIR/calculator.py"

cp -a "$ROOT_DIR/dist/lucky-calc/." "$APPDIR/usr/lib/lucky-calc/"

cat > "$APPDIR/AppRun" <<'EOF'
#!/usr/bin/env bash
HERE="$(dirname "$(readlink -f "$0")")"
if [[ -d "${HERE}/usr/lib/lucky-calc/_internal/assets" ]]; then
  export LUCKY_CALC_ASSETS_DIR="${HERE}/usr/lib/lucky-calc/_internal/assets"
elif [[ -d "${HERE}/usr/lib/lucky-calc/assets" ]]; then
  export LUCKY_CALC_ASSETS_DIR="${HERE}/usr/lib/lucky-calc/assets"
fi
exec "${HERE}/usr/lib/lucky-calc/lucky-calc" "$@"
EOF
chmod 755 "$APPDIR/AppRun"

ln -sf ../lib/lucky-calc/lucky-calc "$APPDIR/usr/bin/lucky-calc"
install -m 644 "$ROOT_DIR/packaging/linux/lucky-calc.desktop" "$APPDIR/lucky-calc.desktop"
install -m 644 "$ROOT_DIR/packaging/linux/lucky-calc.desktop" "$APPDIR/usr/share/applications/lucky-calc.desktop"
install -m 644 "$ROOT_DIR/packaging/linux/io.github.dezaetterg.LuckyCalc.metainfo.xml" \
  "$APPDIR/usr/share/metainfo/io.github.dezaetterg.LuckyCalc.metainfo.xml"
install -m 644 "$ROOT_DIR/packaging/linux/icons/256x256/lucky-calc.png" "$APPDIR/lucky-calc.png"
install -m 644 "$ROOT_DIR/packaging/linux/icons/256x256/lucky-calc.png" \
  "$APPDIR/usr/share/icons/hicolor/256x256/apps/lucky-calc.png"

APPIMAGETOOL="${APPIMAGETOOL:-$(command -v appimagetool || true)}"
if [[ -z "$APPIMAGETOOL" ]]; then
  echo "appimagetool not found in PATH; AppDir prepared at $APPDIR" >&2
  exit 1
fi

ARCH="$ARCH" "$APPIMAGETOOL" "$APPDIR" "$OUT_IMAGE"
echo "Built $OUT_IMAGE"
