Name:           lucky-calc
Version:        1.0.0
Release:        1%{?dist}
Summary:        Scientific calculator with Konata
License:        MIT
URL:            https://github.com/dezaetterg/Lucky-Calc
BuildArch:      noarch

Requires:       python3 >= 3.10
Requires:       fontconfig
%if 0%{?suse_version}
Requires:       python3-tk
Requires:       python3-Pillow
Requires:       python3-Pillow-tk
%else
Requires:       python3-tkinter
Requires:       python3-pillow
Requires:       python3-pillow-tk
%endif
Recommends:     python3-pygame
Recommends:     python3-sympy

%description
Lucky Calc is a scientific calculator with trigonometry, logarithms,
complex numbers, symbolic math, custom UI, audio, and Konata facts.

%install
rm -rf %{buildroot}
install -dm755 %{buildroot}%{_datadir}/lucky-calc %{buildroot}%{_bindir}
cp -a %{_sourcedir}/lucky_calc %{buildroot}%{_datadir}/lucky-calc/
cp -a %{_sourcedir}/assets %{buildroot}%{_datadir}/lucky-calc/
find %{buildroot}%{_datadir}/lucky-calc -type d -name '__pycache__' -exec rm -rf {} +

cat > %{buildroot}%{_bindir}/lucky-calc <<'EOF'
#!/usr/bin/env bash
export PYTHONPATH="/usr/share/lucky-calc${PYTHONPATH:+:$PYTHONPATH}"
export LUCKY_CALC_ASSETS_DIR="/usr/share/lucky-calc/assets"
exec python3 -m lucky_calc "$@"
EOF
chmod 755 %{buildroot}%{_bindir}/lucky-calc

install -Dm644 %{_sourcedir}/packaging/linux/lucky-calc.desktop \
  %{buildroot}%{_datadir}/applications/lucky-calc.desktop
install -Dm644 %{_sourcedir}/packaging/linux/io.github.dezaetterg.LuckyCalc.metainfo.xml \
  %{buildroot}%{_datadir}/metainfo/io.github.dezaetterg.LuckyCalc.metainfo.xml

for size in 48 128 256; do
  install -Dm644 %{_sourcedir}/packaging/linux/icons/${size}x${size}/lucky-calc.png \
    %{buildroot}%{_datadir}/icons/hicolor/${size}x${size}/apps/lucky-calc.png
done

%files
%{_bindir}/lucky-calc
%{_datadir}/lucky-calc
%{_datadir}/applications/lucky-calc.desktop
%{_datadir}/metainfo/io.github.dezaetterg.LuckyCalc.metainfo.xml
%{_datadir}/icons/hicolor/*/apps/lucky-calc.png
