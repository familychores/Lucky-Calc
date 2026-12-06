#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
PREFIX="${PREFIX:-$HOME/.local}"
BIN_DIR="$PREFIX/bin"
APP_DIR="$PREFIX/share/applications"
META_DIR="$PREFIX/share/metainfo"
ICON_BASE="$PREFIX/share/icons/hicolor"

if [[ -x "$ROOT_DIR/.venv/bin/python" ]]; then
  PYTHON_BIN="$ROOT_DIR/.venv/bin/python"
else
  PYTHON_BIN="$(command -v python3)"
fi

mkdir -p "$BIN_DIR" "$APP_DIR" "$META_DIR"

cat > "$BIN_DIR/lucky-calc" <<EOF
#!/usr/bin/env bash
export PYTHONPATH="$ROOT_DIR\${PYTHONPATH:+:\$PYTHONPATH}"
export LUCKY_CALC_ASSETS_DIR="$ROOT_DIR/assets"
exec "$PYTHON_BIN" -m lucky_calc "\$@"
EOF
chmod +x "$BIN_DIR/lucky-calc"

sed "s|^Exec=.*|Exec=$BIN_DIR/lucky-calc|" \
  "$ROOT_DIR/packaging/linux/lucky-calc.desktop" > "$APP_DIR/lucky-calc.desktop"
chmod 644 "$APP_DIR/lucky-calc.desktop"
install -m 644 "$ROOT_DIR/packaging/linux/io.github.dezaetterg.LuckyCalc.metainfo.xml" "$META_DIR/io.github.dezaetterg.LuckyCalc.metainfo.xml"

for size in 48 128 256; do
  mkdir -p "$ICON_BASE/${size}x${size}/apps"
  install -m 644 \
    "$ROOT_DIR/packaging/linux/icons/${size}x${size}/lucky-calc.png" \
    "$ICON_BASE/${size}x${size}/apps/lucky-calc.png"
done

if command -v update-desktop-database >/dev/null 2>&1; then
  update-desktop-database "$APP_DIR" >/dev/null 2>&1 || true
fi
if command -v gtk-update-icon-cache >/dev/null 2>&1; then
  gtk-update-icon-cache -f -t "$ICON_BASE" >/dev/null 2>&1 || true
fi

echo "Installed Lucky Calc to $PREFIX"
