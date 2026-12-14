# Lumen

**Jasność monitorów, nocne światło i podświetlenie klawiatury dla Linuksa (X11).**

[English version](README.md)

Lumen to niewielki program w Qt, który reguluje jasność każdego podłączonego
monitora, programowo i sprzętowo, dodaje nocne światło dla każdego monitora
osobno i steruje podświetleniem klawiatury. Powstał dla Linux Minta i innych
systemów opartych na Ubuntu i Debianie; dopasowuje się do motywu pulpitu.

| Monitory | Klawiatura |
|---|---|
| ![Karta Monitory](screenshots/lumen-1.png) | ![Karta Klawiatura](screenshots/lumen-2.png) |

## Funkcje

- **Jasność programowa** (5–100%) przez krzywą gamma monitora
- **Jasność sprzętowa** (0–100%) przez DDC/CI (`ddcutil`); każdy monitor jest
  wskazywany po EDID, więc działa także przy kilku monitorach
- **Nocne światło** 1700–6500 K z 5-sekundowym podglądem, osobno dla każdego monitora
- Jasność i temperatura barwowa tworzą jedną krzywą gamma, więc można
  jednocześnie przyciemnić i ocieplić ekran, w dowolnej kolejności
- Ostrzeżenie, gdy działa inne nocne światło (Cinnamon, GNOME, redshift,
  gammastep), z możliwością wyłączenia tego z Cinnamona / GNOME
- **Podświetlenie klawiatury**
  - laptopy i klawiatury ze sterownikiem w jądrze (`/sys/class/leds/*kbd_backlight*`),
    bez roota, przez systemd-logind / elogind
  - klawiatury do PC, których podświetlenie włącza dioda **Scroll Lock**
  - **Zapobiegaj wyłączaniu podświetlenia**: dopóki Lumen działa, ponownie
    włącza podświetlenie po bezczynności, uśpieniu lub zmianie konsoli
- Zapamiętywanie ustawień, własne nazwy monitorów, interfejs polski i angielski

## Instalacja

### Ubuntu 24.04, Linux Mint 22.x (PPA)

```bash
sudo add-apt-repository ppa:nosparrow/lumen
sudo apt update
sudo apt install lumen
```

Lumen pojawi się w menu w *Akcesoriach / Ustawieniach*; można też wpisać `lumen`.

### Z pobranego pakietu

```bash
sudo apt install ./lumen_1.1.0-1_all.deb
```

`apt` (w przeciwieństwie do `dpkg -i`) doinstaluje też zależności.

### Uruchomienie ze źródeł

```bash
sudo apt install python3-pyqt6 ddcutil x11-xserver-utils
git clone https://github.com/NoSparrow/Lumen.git
cd Lumen/usr/share/lumen
python3 main.py
```

## Wymagania

- Sesja **X11** (Wayland nie jest obsługiwany)
- Python 3.12 lub nowszy z **PyQt6** (`python3-pyqt6`) albo PySide6
- `x11-xserver-utils` (xrandr, xset), `libx11-6`, `libxrandr2`
- `ddcutil` do jasności sprzętowej: włącz DDC/CI w menu monitora; moduł jądra
  `i2c-dev` musi być załadowany (`sudo modprobe i2c-dev`)
- Zalecane: `qt6-gtk-platformtheme` (natywne okna wyboru plików i ikony),
  `libglib2.0-bin` (gsettings, do odczytu motywu pulpitu)

## Uwagi

- Ustawienia są zapisywane w `~/.config/lumen/settings.json`, gdy zaznaczone jest
  *Pamiętaj ustawienia*, i nakładane przy następnym uruchomieniu Lumena.
- Jasność i temperatura barwowa zostają po zamknięciu Lumena; zerują się po
  wylogowaniu.
- Używaj jednego nocnego światła naraz: wyłącz nocne światło Cinnamona
  (*Ustawienia systemowe → Nocne światło*) albo kliknij *Wyłącz* w ostrzeżeniu Lumena.
- *Zapobiegaj wyłączaniu podświetlenia* działa tylko, gdy Lumen jest uruchomiony.
  Wyłączenie podświetlenia klawiszem też zostanie cofnięte, więc wyłączaj je w Lumenie.
- Niektóre klawiatury regulują podświetlenie wyłącznie swoimi klawiszami (np.
  A4Tech Fstyler: Fn + ◄ / ▶) i nie udostępniają komputerowi żadnego sterowania.

### Wiersz poleceń

```
lumen [--terminal] [--version] [--help]
```

| Zmienna | Wartości | Znaczenie |
|---|---|---|
| `LUMEN_QT` | `pyqt6`, `pyside6` | wymuszenie biblioteki Qt |
| `LUMEN_THEME` | `system`, `dark`, `light`, `native` | motyw okna |
| `LUMEN_DEBUG` | `1` | informacje o Qt i wykrytym motywie |

## Odinstalowanie

```bash
sudo apt purge lumen
```

Usunięcie pakietu kasuje też `~/.config/lumen` wszystkich użytkowników oraz
katalog `/usr/share/lumen`, więc nic nie zostaje w systemie.

## Budowanie

```bash
sudo apt install build-essential debhelper dh-python devscripts lintian dput
scripts/build-deb.sh            # lokalny .deb w katalogu nadrzędnym
scripts/build-ppa.sh noble      # podpisany pakiet źródłowy wysłany do PPA
```

## Licencja

[MIT](LICENSE) © 2025–2026 Marcin Wróblewski
