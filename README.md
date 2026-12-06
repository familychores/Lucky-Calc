# Lucky-Calc
Lucky Calc — калькулятор на Python с математическими функциями (тригонометрия, степени, логарифмы, факториал, модуль, π, e, Ans), кастомным оформлением, звуками и музыкой. Встроенный персонаж Коната добавляет интерактивности и рассказывает факты во время счёта.

## Запуск из исходников

```bash
pip install -r requirements.txt
python calculator.py
```

или через модуль:

```bash
python -m lucky_calc --no-music --scale 0.9
```

Флаги запуска:
- `--no-music` — отключить фоновую музыку при старте;
- `--scale <коэффициент>` — задать масштаб интерфейса вручную (можно также через `LUCKY_CALC_SCALE`).

## Установка и сборка на Linux

Зависимости на Linux: Python 3.10+, `tk` (`python3-tk`), `pillow` (`python3-pil.imagetk`), `fontconfig`, опционально `pygame` (или `mpv`/`ffmpeg` для звука) и `sympy`.

- Локальная установка ярлыка `.desktop`, иконок и команды `lucky-calc` в `~/.local`:
  ```bash
  ./packaging/linux/install.sh
  ```
- Arch Linux (`makepkg`):
  ```bash
  cd packaging/arch && makepkg -si
  ```
- Debian / Ubuntu / Mint (`.deb`):
  ```bash
  ./packaging/deb/build-deb.sh
  ```
- Fedora / openSUSE (`.rpm`):
  ```bash
  rpmbuild -bb --define "_sourcedir $(pwd)" packaging/rpm/lucky-calc.spec
  ```
- AppImage:
  ```bash
  ./packaging/appimage/build-appimage.sh
  ```
