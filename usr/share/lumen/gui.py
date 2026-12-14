"""Lumen main window: Monitors and Keyboard tabs."""

import subprocess

from qt_compat import QtCore, QtWidgets
from gamma import GammaController
from keyboard import find_kbd_leds, get_scroll_lock, scroll_lock_available, set_scroll_lock
from nightlight import (
    TEMP_DEFAULT,
    disable_external_night_light,
    external_night_lights,
    temperature_to_rgb,
)
from settings import load_settings, save_settings
from translations import LANGUAGES, TEXT
from widgets import ToggleSwitch, make_temperature_slider

Qt = QtCore.Qt
QTimer = QtCore.QTimer
QLabel = QtWidgets.QLabel
QHBoxLayout = QtWidgets.QHBoxLayout
QVBoxLayout = QtWidgets.QVBoxLayout

PREVIEW_MS = 5000       # night light preview duration
DDC_DEBOUNCE_MS = 400   # ddcutil is slow: write only after the slider stops
KBD_DEBOUNCE_MS = 80
KBD_POLL_MS = 2000      # follow Fn / Scroll Lock keys, "keep on" check


def _separator():
    line = QtWidgets.QFrame()
    line.setFrameShape(QtWidgets.QFrame.Shape.HLine)
    line.setFrameShadow(QtWidgets.QFrame.Shadow.Sunken)
    return line


def _switch_row(layout, text):
    row = QHBoxLayout()
    label = QLabel(text)
    row.addWidget(label, 1)
    switch = ToggleSwitch()
    row.addWidget(switch)
    layout.addLayout(row)
    return label, switch


def _hint(text):
    label = QLabel(text)
    label.setWordWrap(True)
    label.setEnabled(False)     # rendered in the disabled (grey) text colour
    return label


def _set_silently(widget, setter, value):
    widget.blockSignals(True)
    setter(value)
    widget.blockSignals(False)


def _debounce_timer(parent, msec, callback):
    timer = QTimer(parent)
    timer.setSingleShot(True)
    timer.setInterval(msec)
    timer.timeout.connect(callback)
    return timer


class LumenWindow(QtWidgets.QMainWindow):
    def __init__(self, monitors):
        super().__init__()
        self.settings = load_settings()
        lang = self.settings.get("_language", "en")
        self.current_lang = lang if lang in TEXT else "en"

        self.monitors = sorted(monitors, key=lambda m: not m.active)
        self.widgets = []
        self.kbd_rows = []
        self.external_night_lights = []

        self.gamma = GammaController()
        if not self.gamma.available:
            print(f"[INFO] Night light unavailable: {self.gamma.error}")

        self.setWindowTitle("Lumen")
        self.resize(600, 560)

        central = QtWidgets.QWidget()
        top = QVBoxLayout(central)
        self.setCentralWidget(central)

        self.lang_combo = QtWidgets.QComboBox()
        for code in LANGUAGES:
            self.lang_combo.addItem(self.t(f"language_{code}"), code)
        # Set before connecting: the rest of the window does not exist yet.
        self.lang_combo.setCurrentIndex(self.lang_combo.findData(self.current_lang))
        self.lang_combo.currentIndexChanged.connect(self.switch_language)
        top.addWidget(self.lang_combo)

        self.tabs = QtWidgets.QTabWidget()
        top.addWidget(self.tabs, 1)
        self.main_layout = self._add_tab(self.t("tab_monitors"))
        self.kbd_layout = self._add_tab(self.t("tab_keyboard"))

        self._build_monitors_tab()
        self._build_keyboard_tab()

        self._load_monitor_settings()
        self._load_keyboard_settings()
        self.check_external_night_lights()
        self.tabs.setCurrentIndex(self.settings.get("_tab", 0))

    def t(self, key):
        return TEXT[self.current_lang][key]

    def _add_tab(self, title):
        area = QtWidgets.QScrollArea()
        area.setWidgetResizable(True)
        area.setFrameShape(QtWidgets.QFrame.Shape.NoFrame)
        container = QtWidgets.QWidget()
        layout = QVBoxLayout(container)
        area.setWidget(container)
        self.tabs.addTab(area, title)
        return layout

    # ------------------------------------------------------------------ monitors

    def _build_monitors_tab(self):
        self.show_inactive_checkbox = QtWidgets.QCheckBox(self.t("show_inactive_ports"))
        self.show_inactive_checkbox.stateChanged.connect(self.update_visible_ports)
        self.main_layout.addWidget(self.show_inactive_checkbox)

        # Shown when Cinnamon / GNOME night light, redshift etc. is active.
        self.conflict_box = QtWidgets.QFrame()
        self.conflict_box.setFrameShape(QtWidgets.QFrame.Shape.StyledPanel)
        conflict_layout = QHBoxLayout(self.conflict_box)
        self.conflict_label = QLabel()
        self.conflict_label.setWordWrap(True)
        conflict_layout.addWidget(self.conflict_label, 1)
        self.conflict_button = QtWidgets.QPushButton()
        self.conflict_button.clicked.connect(self.disable_external_night_lights)
        conflict_layout.addWidget(self.conflict_button)
        self.conflict_box.setVisible(False)
        self.main_layout.addWidget(self.conflict_box)

        for mon in self.monitors:
            self._create_monitor_group(mon)
        self.main_layout.addStretch()
        self.update_visible_ports()

    def _create_monitor_group(self, mon):
        w = {"monitor": mon}
        w["group_box"] = group = QtWidgets.QGroupBox(mon.display_name())
        layout = QVBoxLayout(group)

        w["status_label"] = QLabel()
        layout.addWidget(w["status_label"])

        w["alias_edit"] = QtWidgets.QLineEdit()
        w["alias_edit"].textChanged.connect(lambda text, w=w: self.rename_monitor(w, text))
        layout.addWidget(w["alias_edit"])

        # Software brightness (gamma ramp)
        w["software_label"] = QLabel()
        layout.addWidget(w["software_label"])
        w["slider_software"] = slider = QtWidgets.QSlider(Qt.Orientation.Horizontal)
        slider.setRange(5, 100)
        slider.setValue(mon.software_brightness)
        layout.addWidget(slider)
        w["slider_software_label"] = QLabel()
        layout.addWidget(w["slider_software_label"])
        slider.valueChanged.connect(lambda value, w=w: self.on_software_slider(w, value))

        # Hardware brightness (DDC/CI)
        w["hardware_label"] = QLabel()
        layout.addWidget(w["hardware_label"])
        w["slider_hardware"] = slider = QtWidgets.QSlider(Qt.Orientation.Horizontal)
        slider.setRange(0, 100)
        slider.setValue(mon.hardware_brightness)
        layout.addWidget(slider)
        w["slider_hardware_label"] = QLabel()
        layout.addWidget(w["slider_hardware_label"])
        w["ddc_timer"] = _debounce_timer(
            self, DDC_DEBOUNCE_MS,
            lambda w=w: self.change_hardware_brightness(w["monitor"], w["slider_hardware"].value()),
        )
        slider.valueChanged.connect(lambda value, w=w: self.on_hardware_slider(w, value))

        # Night light
        layout.addWidget(_separator())
        w["night_label"], w["night_toggle"] = _switch_row(layout, "")
        w["night_toggle"].setChecked(mon.night_light)
        w["night_toggle"].toggled.connect(lambda on, mon=mon: self.set_night_light(mon, on))

        w["temp_label"] = QLabel()
        layout.addWidget(w["temp_label"])
        w["slider_temp"] = make_temperature_slider()
        w["slider_temp"].setValue(mon.temperature)
        layout.addWidget(w["slider_temp"])
        w["slider_temp_label"] = QLabel()
        layout.addWidget(w["slider_temp_label"])
        w["slider_temp"].valueChanged.connect(lambda value, w=w: self.on_temperature_slider(w, value))

        w["preview_button"] = QtWidgets.QPushButton()
        w["preview_button"].clicked.connect(lambda _=False, w=w: self.start_preview(w))
        layout.addWidget(w["preview_button"])

        w["remember_checkbox"] = QtWidgets.QCheckBox()
        layout.addWidget(w["remember_checkbox"])

        self.main_layout.addWidget(group)
        self.widgets.append(w)
        self._update_monitor_texts(w)

    def _update_monitor_texts(self, w):
        mon, t = w["monitor"], self.t
        w["group_box"].setTitle(mon.display_name())
        w["status_label"].setText(f"{t('status')}: {t('active') if mon.active else t('inactive')}")
        w["alias_edit"].setPlaceholderText(t("enter_custom_name"))
        w["software_label"].setText(t("software_brightness"))
        w["slider_software_label"].setText(f"{t('current_value')}: {w['slider_software'].value()}%")
        w["hardware_label"].setText(t("hardware_brightness"))
        w["slider_hardware_label"].setText(f"{t('current_value')}: {w['slider_hardware'].value()}%")
        w["night_label"].setText(t("enable_night_light"))
        w["temp_label"].setText(t("color_temperature"))
        w["slider_temp_label"].setText(f"{t('current_value')}: {w['slider_temp'].value()} K")
        w["preview_button"].setText(t("preview_running") if mon.preview else t("click_preview"))
        w["remember_checkbox"].setText(t("remember_settings"))

    def _load_monitor_settings(self):
        for w in self.widgets:
            mon = w["monitor"]
            s = self.settings.get(mon.name)
            if not isinstance(s, dict):
                continue
            w["alias_edit"].setText(s.get("alias", ""))
            w["slider_software"].setValue(s.get("software_brightness", mon.software_brightness))
            w["slider_hardware"].setValue(s.get("hardware_brightness", mon.hardware_brightness))
            w["ddc_timer"].stop()
            w["slider_temp"].setValue(s.get("night_light_temperature", TEMP_DEFAULT))
            w["night_toggle"].setChecked(s.get("night_light", False))
            w["remember_checkbox"].setChecked(s.get("remember", True))
            if mon.active:
                self.apply_screen(mon)
                self.change_hardware_brightness(mon, mon.hardware_brightness)

    def update_visible_ports(self, *_):
        show_inactive = self.show_inactive_checkbox.isChecked()
        for w in self.widgets:
            mon = w["monitor"]
            w["group_box"].setVisible(mon.active or show_inactive)
            w["slider_software"].setEnabled(mon.active)
            w["slider_hardware"].setEnabled(mon.active)
            night_ok = mon.active and self.gamma.available
            for key in ("night_toggle", "slider_temp", "preview_button"):
                w[key].setEnabled(night_ok)

    def rename_monitor(self, w, text):
        w["monitor"].alias = text.strip() or None
        w["group_box"].setTitle(w["monitor"].display_name())

    def on_software_slider(self, w, value):
        w["slider_software_label"].setText(f"{self.t('current_value')}: {value}%")
        self.change_software_brightness(w["monitor"], value)

    def on_hardware_slider(self, w, value):
        w["monitor"].hardware_brightness = value
        w["slider_hardware_label"].setText(f"{self.t('current_value')}: {value}%")
        w["ddc_timer"].start()

    def on_temperature_slider(self, w, value):
        w["slider_temp_label"].setText(f"{self.t('current_value')}: {value} K")
        self.change_temperature(w["monitor"], value)

    def change_software_brightness(self, mon, value):
        mon.software_brightness = value
        self.apply_screen(mon)

    def apply_screen(self, mon):
        """Software brightness and colour temperature share one gamma ramp."""
        if not mon.active:
            return
        warm = mon.night_light or mon.preview
        rgb = temperature_to_rgb(mon.temperature) if warm else (1.0, 1.0, 1.0)
        brightness = mon.software_brightness / 100

        if self.gamma.available:
            if self.gamma.set(mon.name, brightness, rgb):
                return
            print(f"[ERROR] Cannot set gamma ramp for {mon.name}")

        try:  # fallback without colour temperature
            subprocess.run(
                ["xrandr", "--output", mon.name, "--brightness", str(brightness)], check=True
            )
        except (OSError, subprocess.CalledProcessError) as e:
            print(f"[ERROR] xrandr brightness for {mon.name}: {e}")

    def change_hardware_brightness(self, mon, value):
        mon.hardware_brightness = value
        cmd = ["ddcutil", "setvcp", "10", str(value)]
        if mon.edid:
            cmd += ["--edid", mon.edid]
        try:
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
        except (OSError, subprocess.SubprocessError) as e:
            print(f"[ERROR] ddcutil for {mon.name}: {e}")
            return
        if "DDCRC_NULL_RESPONSE" in result.stderr:
            print(f"[INFO] No DDC/CI response from {mon.name}")
        elif result.returncode != 0:
            print(f"[ERROR] ddcutil for {mon.name}: {result.stderr.strip()}")

    # --------------------------------------------------------------- night light

    def set_night_light(self, mon, enabled):
        mon.night_light = enabled
        self.apply_screen(mon)
        if enabled:
            self.check_external_night_lights()

    def change_temperature(self, mon, value):
        mon.temperature = value
        if mon.night_light or mon.preview:
            self.apply_screen(mon)

    def start_preview(self, w):
        mon, button = w["monitor"], w["preview_button"]
        mon.preview = True
        button.setEnabled(False)
        button.setText(self.t("preview_running"))
        self.apply_screen(mon)
        QTimer.singleShot(PREVIEW_MS, lambda: self.end_preview(w))

    def end_preview(self, w):
        mon, button = w["monitor"], w["preview_button"]
        if not mon.preview:
            return
        mon.preview = False
        self.apply_screen(mon)
        button.setEnabled(mon.active and self.gamma.available)
        button.setText(self.t("click_preview"))

    def check_external_night_lights(self):
        self.external_night_lights = external_night_lights()
        self.update_conflict_box()

    def update_conflict_box(self):
        found = self.external_night_lights
        self.conflict_box.setVisible(bool(found))
        if not found:
            return
        names = ", ".join(name for name, _ in found)
        self.conflict_label.setText(self.t("night_light_conflict").format(names=names))
        self.conflict_button.setVisible(any(can for _, can in found))
        self.conflict_button.setText(self.t("disable"))

    def disable_external_night_lights(self, *_):
        for name, can_disable in self.external_night_lights:
            if can_disable:
                disable_external_night_light(name)
        QTimer.singleShot(1000, self._reapply_after_external)

    def _reapply_after_external(self):
        for mon in self.monitors:
            self.apply_screen(mon)
        self.check_external_night_lights()

    # ------------------------------------------------------------------ keyboard

    def _build_keyboard_tab(self):
        self.kbd_group = QtWidgets.QGroupBox()
        layout = QVBoxLayout(self.kbd_group)

        for led in find_kbd_leds():
            row = {"led": led, "desired": led.get()}
            row["title"] = QLabel(led.label())
            row["title"].setToolTip(led.name)
            if led.max == 1:
                line = QHBoxLayout()
                line.addWidget(row["title"], 1)
                row["toggle"] = ToggleSwitch()
                row["toggle"].setChecked(row["desired"] > 0)
                row["toggle"].toggled.connect(
                    lambda on, row=row: self.set_kbd_led(row, 1 if on else 0)
                )
                line.addWidget(row["toggle"])
                layout.addLayout(line)
            else:
                layout.addWidget(row["title"])
                row["slider"] = QtWidgets.QSlider(Qt.Orientation.Horizontal)
                row["slider"].setRange(0, led.max)
                row["slider"].setPageStep(max(1, led.max // 4))
                row["slider"].setValue(row["desired"])
                layout.addWidget(row["slider"])
                row["value_label"] = QLabel()
                layout.addWidget(row["value_label"])
                row["timer"] = _debounce_timer(
                    self, KBD_DEBOUNCE_MS,
                    lambda row=row: self.set_kbd_led(row, row["slider"].value()),
                )
                row["slider"].valueChanged.connect(
                    lambda _value, row=row: (self.update_kbd_label(row), row["timer"].start())
                )
            self.kbd_rows.append(row)

        self.kbd_none_label = QLabel()
        self.kbd_none_label.setWordWrap(True)
        self.kbd_none_label.setVisible(not self.kbd_rows)
        layout.addWidget(self.kbd_none_label)

        layout.addWidget(_separator())
        self.scroll_label, self.scroll_toggle = _switch_row(layout, "")
        self.scroll_desired = False
        self.scroll_toggle.setEnabled(scroll_lock_available())
        if self.scroll_toggle.isEnabled():
            self.scroll_desired = get_scroll_lock()
            self.scroll_toggle.setChecked(self.scroll_desired)
        self.scroll_toggle.toggled.connect(self.change_scroll_lock)
        self.scroll_hint = _hint("")
        layout.addWidget(self.scroll_hint)

        layout.addWidget(_separator())
        self.keep_on = False
        self.keep_on_label, self.keep_on_toggle = _switch_row(layout, "")
        self.keep_on_toggle.toggled.connect(self.set_keep_on)
        self.keep_on_hint = _hint("")
        layout.addWidget(self.keep_on_hint)

        self.kbd_status = QLabel()
        self.kbd_status.setWordWrap(True)
        self.kbd_status.setVisible(False)
        layout.addWidget(self.kbd_status)

        self.kbd_remember = QtWidgets.QCheckBox()
        layout.addWidget(self.kbd_remember)

        self.kbd_layout.addWidget(self.kbd_group)
        self.kbd_layout.addStretch()
        self._update_keyboard_texts()

        self.kbd_poll = QTimer(self)
        self.kbd_poll.setInterval(KBD_POLL_MS)
        self.kbd_poll.timeout.connect(self.poll_keyboard)
        if self.kbd_rows or self.scroll_toggle.isEnabled():
            self.kbd_poll.start()

    def _update_keyboard_texts(self):
        t = self.t
        self.kbd_group.setTitle(t("keyboard_backlight"))
        self.kbd_none_label.setText(t("kbd_none"))
        self.scroll_label.setText(t("scroll_lock_backlight"))
        self.scroll_hint.setText(t("scroll_lock_hint"))
        self.keep_on_label.setText(t("kbd_keep_on"))
        self.keep_on_hint.setText(t("kbd_keep_on_hint"))
        self.kbd_remember.setText(t("remember_settings"))
        for row in self.kbd_rows:
            if "slider" in row:
                self.update_kbd_label(row)

    def update_kbd_label(self, row):
        led, value = row["led"], row["slider"].value()
        percent = round(value * 100 / led.max)
        row["value_label"].setText(f"{self.t('current_value')}: {value} / {led.max} ({percent}%)")

    def _show_kbd_error(self, text):
        print(f"[ERROR] {text}")
        self.kbd_status.setText(text)
        self.kbd_status.setVisible(True)

    def set_kbd_led(self, row, value):
        row["desired"] = value
        ok, err = row["led"].set(value)
        if ok:
            self.kbd_status.setVisible(False)
        else:
            self._show_kbd_error(f"{self.t('kbd_error')} {row['led'].name}: {err}")

    def change_scroll_lock(self, on, *_):
        self.scroll_desired = on
        ok, err = set_scroll_lock(on)
        if not ok:
            self._show_kbd_error(f"{self.t('scroll_lock_error')}: {err}")

    def set_keep_on(self, on, *_):
        self.keep_on = on
        if on:
            self.poll_keyboard()

    def poll_keyboard(self, *_):
        """Follow changes made with keys and, with "keep on", restore a backlight
        that the system switched off (idle, suspend, VT switch, replug)."""
        for row in self.kbd_rows:
            current = row["led"].get()
            if self.keep_on and row["desired"] > 0 and current == 0:
                self.set_kbd_led(row, row["desired"])
                continue
            if current > 0 or not self.keep_on:
                row["desired"] = current

            if "slider" in row:
                slider = row["slider"]
                if slider.isSliderDown() or row["timer"].isActive() or slider.value() == current:
                    continue
                _set_silently(slider, slider.setValue, current)
                self.update_kbd_label(row)
            elif row["toggle"].isChecked() != (current > 0):
                _set_silently(row["toggle"], row["toggle"].setChecked, current > 0)
                row["toggle"].update()

        if self.scroll_toggle.isEnabled():
            state = get_scroll_lock()
            if self.keep_on and self.scroll_desired and not state:
                self.change_scroll_lock(True)
            elif state != self.scroll_toggle.isChecked():
                self.scroll_desired = state
                _set_silently(self.scroll_toggle, self.scroll_toggle.setChecked, state)
                self.scroll_toggle.update()

    def _load_keyboard_settings(self):
        k = self.settings.get("_keyboard")
        if not isinstance(k, dict) or not k.get("remember"):
            return
        self.kbd_remember.setChecked(True)
        saved = k.get("leds", {})
        for row in self.kbd_rows:
            if row["led"].name not in saved:
                continue
            value = saved[row["led"].name]
            if "slider" in row:
                row["slider"].setValue(value)
                row["timer"].stop()
            else:
                _set_silently(row["toggle"], row["toggle"].setChecked, value > 0)
            self.set_kbd_led(row, value)

        self.keep_on = bool(k.get("keep_on", False))
        _set_silently(self.keep_on_toggle, self.keep_on_toggle.setChecked, self.keep_on)
        if "scroll_lock" in k and self.scroll_toggle.isEnabled():
            _set_silently(self.scroll_toggle, self.scroll_toggle.setChecked, k["scroll_lock"])
            self.change_scroll_lock(k["scroll_lock"])

    def keyboard_settings(self):
        leds = {}
        for row in self.kbd_rows:
            if "slider" in row:
                leds[row["led"].name] = row["slider"].value()
            else:
                leds[row["led"].name] = 1 if row["toggle"].isChecked() else 0
        return {
            "remember": True,
            "leds": leds,
            "scroll_lock": self.scroll_toggle.isChecked(),
            "keep_on": self.keep_on,
        }

    # -------------------------------------------------------------------- window

    def switch_language(self, index):
        self.current_lang = self.lang_combo.itemData(index)
        for i, code in enumerate(LANGUAGES):
            self.lang_combo.setItemText(i, self.t(f"language_{code}"))
        self.tabs.setTabText(0, self.t("tab_monitors"))
        self.tabs.setTabText(1, self.t("tab_keyboard"))
        self.show_inactive_checkbox.setText(self.t("show_inactive_ports"))
        for w in self.widgets:
            self._update_monitor_texts(w)
        self.update_conflict_box()
        self._update_keyboard_texts()

    def closeEvent(self, event):
        for w in self.widgets:
            self.end_preview(w)
            if w["ddc_timer"].isActive():
                w["ddc_timer"].stop()
                self.change_hardware_brightness(w["monitor"], w["slider_hardware"].value())

        self.kbd_poll.stop()
        for row in self.kbd_rows:
            if "timer" in row and row["timer"].isActive():
                row["timer"].stop()
                self.set_kbd_led(row, row["slider"].value())

        data = {"_language": self.current_lang, "_tab": self.tabs.currentIndex()}
        for w in self.widgets:
            if w["remember_checkbox"].isChecked():
                data[w["monitor"].name] = {
                    "alias": w["alias_edit"].text(),
                    "software_brightness": w["slider_software"].value(),
                    "hardware_brightness": w["slider_hardware"].value(),
                    "night_light": w["night_toggle"].isChecked(),
                    "night_light_temperature": w["slider_temp"].value(),
                    "remember": True,
                }
        if self.kbd_remember.isChecked():
            data["_keyboard"] = self.keyboard_settings()
        save_settings(data)

        self.gamma.close()      # the gamma ramps stay applied after exit
        super().closeEvent(event)
