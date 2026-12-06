#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
VERSION="${1:-1.0.0}"
STAGE_DIR="$ROOT_DIR/build/deb/lucky-calc_${VERSION}_all"
OUT_DEB="$ROOT_DIR/dist/lucky-calc_${VERSION}_all.deb"

rm -rf "$STAGE_DIR"
mkdir -p "$STAGE_DIR/DEBIAN" "$STAGE_DIR/usr/bin" "$STAGE_DIR/usr/share/lucky-calc"
mkdir -p "$STAGE_DIR/usr/share/applications" "$STAGE_DIR/usr/share/metainfo"
mkdir -p "$ROOT_DIR/dist"

cp -a "$ROOT_DIR/lucky_calc" "$STAGE_DIR/usr/share/lucky-calc/"
cp -a "$ROOT_DIR/assets" "$STAGE_DIR/usr/share/lucky-calc/"
find "$STAGE_DIR/usr/share/lucky-calc" -type d -name '__pycache__' -exec rm -rf {} +

cat > "$STAGE_DIR/usr/bin/lucky-calc" <<'EOF'
#!/usr/bin/env bash
export PYTHONPATH="/usr/share/lucky-calc${PYTHONPATH:+:$PYTHONPATH}"
export LUCKY_CALC_ASSETS_DIR="/usr/share/lucky-calc/assets"
exec python3 -m lucky_calc "$@"
EOF
chmod 755 "$STAGE_DIR/usr/bin/lucky-calc"

install -m 644 "$ROOT_DIR/packaging/linux/lucky-calc.desktop" \
  "$STAGE_DIR/usr/share/applications/lucky-calc.desktop"
install -m 644 "$ROOT_DIR/packaging/linux/io.github.dezaetterg.LuckyCalc.metainfo.xml" \
  "$STAGE_DIR/usr/share/metainfo/io.github.dezaetterg.LuckyCalc.metainfo.xml"

for size in 48 128 256; do
  mkdir -p "$STAGE_DIR/usr/share/icons/hicolor/${size}x${size}/apps"
  install -m 644 \
    "$ROOT_DIR/packaging/linux/icons/${size}x${size}/lucky-calc.png" \
    "$STAGE_DIR/usr/share/icons/hicolor/${size}x${size}/apps/lucky-calc.png"
done

cat > "$STAGE_DIR/DEBIAN/control" <<EOF
Package: lucky-calc
Version: ${VERSION}
Section: math
Priority: optional
Architecture: all
Maintainer: dezaetterg <315249099+dezaetterg@users.noreply.github.com>
Depends: python3 (>= 3.10), python3-tk, python3-pil, python3-pil.imagetk, fontconfig
Recommends: python3-pygame, python3-sympy
Description: Lucky Calc scientific calculator with Konata
 Scientific calculator with trigonometry, logarithms, complex numbers,
 symbolic math, custom UI, audio, and Konata facts.
EOF

dpkg-deb --build --root-owner-group "$STAGE_DIR" "$OUT_DEB"
echo "Built $OUT_DEB"
