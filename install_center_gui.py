# -*- coding: utf-8 -*-
"""Install Center — загрузка и установка программ напрямую с официальных сайтов.

PyInstaller-приложение на Python + tkinter.
Восстановлено из InstallCenter.exe (байткод Python 3.13, pycdas).
"""

import json
import os
import shutil
import subprocess
import sys
import threading
import time
import urllib.request as urllib
from urllib.error import HTTPError
import tkinter as tk
from tkinter import ttk, messagebox, filedialog, simpledialog, font as tkfont
from PIL import Image, ImageTk

APP_NAME = "Install Center"
APP_VERSION = "1.1.2-beta"
FROZEN = bool(getattr(sys, "frozen", False))

# ------------------------ Локализация (ru / en) ------------------------
# Словарь сообщений интерфейса по ключам. Изменение языка — через config.json → "lang".
LANG_STR = {
    "ru": {
        "subtitle": "Программы напрямую с официальных сайтов",
        "theme_dark": "🌙 Тёмная",
        "theme_light": "☀️ Светлая",
        "settings": " Настройки",
        "help": "❓ Справка",
        "select_count": "Выбрано: {n}",
        "select_all": "Выбрать все",
        "deselect_all": "Снять все",
        "clear_cache": "🗑 Очистить кэш",
        "delete_after_install": "Удалять после установки",
        "available_header": "ДОСТУПНЫЕ ПРОГРАММЫ",
        "col_program": "Программа",
        "col_size": "Размер",
        "col_status": "Статус",
        "source_hint": "Выберите программу, чтобы увидеть источник или действие.",
        "open_site": "Открыть сайт ↗",
        "install_btn": "  Скачать и установить выбранное",
        "ready": "Готово.",
        "empty_list": "Список пуст.",
        "available_count": "Доступно программ: {n}",
        "status_in_stock": "В наличии",
        "status_downloaded": "✓ Скачан",
        "status_dash": "—",
        "status_installed": "Установлено",
        "status_not_installed": "Не установлено",
        "size_label": "Размер: {size}",
        "action_download_copy": "Действие: копирование в «Загрузки»",
        "action_local_install": "Действие: встроенный установщик",
        "action_download_install": "Действие: скачивание и установка",
        "src_download_copy": "{name} · {src}\nПри установке файл будет скопирован в папку «Загрузки».",
        "src_local_install": "{name}\nВстроенный установщик запускается из программы.\nОфициальный сайт: {site}",
        "src_official": "Источник: {name}\nОфициальный сайт: {site}",
        "open_site_fail": "Не удалось открыть сайт: {e}",
        "cache_clear_empty": "Кэш пуст — удалять нечего.",
        "cache_clear_ask": "Удалить скачанные установщики из кэша?\n\nПапка: {dir}\nФайлов: {n}",
        "cache_cleared": "Кэш очищен.",
        "cache_read_fail": "Не удалось прочитать кэш: {e}",
        "cache_del_after": "Кэш установщиков удалён после установки.",
        "cache_clear_fail": "Не удалось очистить кэш: {e}",
        "cache_changed": "Папка кэша изменена: {d}",
        "cache_reset": "Папка кэша сброшена.",
        "none_selected": "Не выбрано ни одной программы.",
        "busy": "Операция уже выполняется. Дождитесь завершения.",
        "confirm_run": "Скачать и установить {n} программ?\n\nКаждая будет скачана с официального сайта и запущена по очереди.",
        "log_start": "=== [{i}/{total}] {name} ===",
        "log_copying": "Копирование: {name} ({i}/{total})",
        "log_copied_dl": "Скопировано в Загрузки: {dest}",
        "status_start_local": "Запуск установки (встроенный файл): {name} ({i}/{total})",
        "log_installer": "Установщик: {path}",
        "status_downloading": "Скачивание: {name} ({i}/{total})",
        "status_download_pct": "Скачивание: {name} ({pct})",
        "log_downloaded": "Скачано: {file}",
        "status_start_install": "Запуск установки: {name}",
        "log_error": "Ошибка: {e}",
        "log_done_all": "=== Все выбранные программы обработаны ===",
        # окно справки
        "help_title": "Справка",
        "help_close": "Закрыть",
        "help_text": (
            "Install Center скачивает программы напрямую с их официальных веб-сайтов.\n"
            "Для некоторых сервисов может потребоваться доступ к зарубежным серверам.\n\n"
            "⚠️  Для загрузки Telegram и Discord может потребоваться "
            "подключение к VPN — эти сервисы могут быть недоступны напрямую из вашего региона.\n\n"
            "Если скачивание не начинается, проверьте:\n"
            "• подключение к интернету;\n"
            "• работу VPN (при необходимости);\n"
            "• настройки антивируса и файрвола.\n"
        ),
        # окно настроек
        "settings_title": "Настройки",
        "theme": "Тема",
        "theme_dark_label": "Тёмная",
        "theme_light_label": "Светлая",
        "theme_system_label": "Как в системе",
        "lang": "Язык",
        "lang_ru": "Русский",
        "lang_en": "English",
        "cache_folder": "Папка кэша (установщики)",
        "choose_folder": "Выбрать папку…",
        "default": "По умолчанию",
        "choose_cache": "Выберите папку для кэша",
        "create_folder_fail": "Не удалось создать папку.",
        "about": "О программе",
        "about_text": (
            "{app} {ver}\n\n"
            "Загрузка и установка популярных программ\n"
            "напрямую с их официальных сайтов.\n\n"
            "Приложение собирается в автономный exe\n"
            "и не требует установки Python на целевой ПК."
        ),
        "updates": "Обновления",
        "updates_current": "Текущая версия: {ver}",
        "check_updates": "Проверить обновления",
        "updates_checking": "Проверяю…",
        "updates_none": "Обновлений нет — установлена последняя версия.",
        "updates_available": "Доступна новая версия: {tag}",
        "updates_error": "Не удалось проверить обновления.",
        "updates_open": "Открыть релиз",
        "log_silent_fallback": "Тихая установка не удалась: {name}. Запускаю обычную.",
        "silent_install": "Тихая установка",
        "close": "Закрыть",
    },
    "en": {
        "subtitle": "Programs straight from official websites",
        "theme_dark": "🌙 Dark",
        "theme_light": "☀️ Light",
        "settings": " Settings",
        "help": "❓ Help",
        "select_count": "Selected: {n}",
        "select_all": "Select all",
        "deselect_all": "Deselect all",
        "clear_cache": "🗑 Clear cache",
        "delete_after_install": "Delete after install",
        "available_header": "AVAILABLE PROGRAMS",
        "col_program": "Program",
        "col_size": "Size",
        "col_status": "Status",
        "source_hint": "Select a program to see its source or action.",
        "open_site": "Open website ↗",
        "install_btn": "  Download and install selected",
        "ready": "Done.",
        "empty_list": "List is empty.",
        "available_count": "Programs available: {n}",
        "status_in_stock": "In stock",
        "status_downloaded": "✓ Downloaded",
        "status_dash": "—",
        "status_installed": "Installed",
        "status_not_installed": "Not installed",
        "size_label": "Size: {size}",
        "action_download_copy": "Action: copy to Downloads",
        "action_local_install": "Action: built-in installer",
        "action_download_install": "Action: download and install",
        "src_download_copy": "{name} · {src}\nThe file will be copied to the Downloads folder.",
        "src_local_install": "{name}\nThe built-in installer runs from the app.\nOfficial website: {site}",
        "src_official": "Source: {name}\nOfficial website: {site}",
        "open_site_fail": "Failed to open website: {e}",
        "cache_clear_empty": "Cache is empty — nothing to delete.",
        "cache_clear_ask": "Delete downloaded installers from cache?\n\nFolder: {dir}\nFiles: {n}",
        "cache_cleared": "Cache cleared.",
        "cache_read_fail": "Failed to read cache: {e}",
        "cache_del_after": "Installer cache removed after install.",
        "cache_clear_fail": "Failed to clear cache: {e}",
        "cache_changed": "Cache folder changed: {d}",
        "cache_reset": "Cache folder reset.",
        "none_selected": "No programs selected.",
        "busy": "An operation is already running. Please wait.",
        "confirm_run": "Download and install {n} programs?\n\nEach will be downloaded from the official website and run one by one.",
        "log_start": "=== [{i}/{total}] {name} ===",
        "log_copying": "Copying: {name} ({i}/{total})",
        "log_copied_dl": "Copied to Downloads: {dest}",
        "status_start_local": "Starting installer (built-in file): {name} ({i}/{total})",
        "log_installer": "Installer: {path}",
        "status_downloading": "Downloading: {name} ({i}/{total})",
        "status_download_pct": "Downloading: {name} ({pct})",
        "log_downloaded": "Downloaded: {file}",
        "status_start_install": "Starting installer: {name}",
        "log_error": "Error: {e}",
        "log_done_all": "=== All selected programs processed ===",
        # help window
        "help_title": "Help",
        "help_close": "Close",
        "help_text": (
            "Install Center downloads programs directly from their official websites.\n"
            "Some services may require access to foreign servers.\n\n"
            "⚠️  Downloading Telegram and Discord may require a VPN connection — "
            "these services may be unavailable directly from your region.\n\n"
            "If downloading does not start, check:\n"
            "• internet connection;\n"
            "• VPN (if needed);\n"
            "• antivirus and firewall settings.\n"
        ),
        # settings window
        "settings_title": "Settings",
        "theme": "Theme",
        "theme_dark_label": "Dark",
        "theme_light_label": "Light",
        "theme_system_label": "System",
        "lang": "Language",
        "lang_ru": "Русский",
        "lang_en": "English",
        "cache_folder": "Cache folder (installers)",
        "choose_folder": "Choose folder…",
        "default": "Default",
        "choose_cache": "Choose cache folder",
        "create_folder_fail": "Could not create the folder.",
        "about": "About",
        "about_text": (
            "{app} {ver}\n\n"
            "Download and install popular programs\n"
            "straight from their official websites.\n\n"
            "The app is built as a standalone exe\n"
            "and does not require Python on the target PC."
        ),
        "updates": "Updates",
        "updates_current": "Current version: {ver}",
        "check_updates": "Check for updates",
        "updates_checking": "Checking…",
        "updates_none": "No updates — you have the latest version.",
        "updates_available": "New version available: {tag}",
        "updates_error": "Could not check for updates.",
        "updates_open": "Open release",
        "log_silent_fallback": "Silent install failed: {name}. Running the normal installer.",
        "silent_install": "Silent install",
        "close": "Close",
    },
}


# Описания программ для тултипов (ключ = имя программы из PROGRAMS)
PROGRAM_DESC = {
    "ru": {
        "Telegram": "Мессенджер и облачный сервис обмена сообщениями.",
        "Google Chrome": "Быстрый и безопасный браузер от Google.",
        "Visual Studio Code": "Лёгкий, но мощный редактор кода от Microsoft.",
        "Discord": "Голосовые и текстовые чаты для сообществ и геймеров.",
        "Steam": "Платформа для покупки, запуска и общения в играх.",
        "7-Zip": "Бесплатный архиватор со сжатием большинства форматов.",
        "qBittorrent": "Быстрый и свободный BitTorrent-клиент.",
        "Яндекс Браузер": "Браузер от Яндекса с голосовым ассистентом Алиса.",
        "Яндекс Музыка": "Музыкальный стриминговый сервис Яндекса.",
        "NVIDIA App": "Настройка драйверов и оптимизация игр на GeForce.",
        "Happ": "Утилита для работы с онлайн-прокси и приватностью.",
        "Behringer 2902 Driver": "Драйвер аудиоинтерфейса Behringer U-Phoria UM2.",
        "OBS Studio": "Бесплатная программа для записи и стриминга экрана.",
        "ArtCraft": "Лаунчер для игры ArtCraft с автообновлением.",
        "INCY": "Установщик INCY для Windows с GitHub (INCY-DEV).",
    },
    "en": {
        "Telegram": "Messenger and cloud messaging service.",
        "Google Chrome": "Fast and secure browser by Google.",
        "Visual Studio Code": "Lightweight yet powerful code editor by Microsoft.",
        "Discord": "Voice and text chats for communities and gamers.",
        "Steam": "Platform for buying, launching and chatting in games.",
        "7-Zip": "Free file archiver supporting most formats.",
        "qBittorrent": "Fast and free BitTorrent client.",
        "Яндекс Браузер": "Yandex browser with Alisa voice assistant.",
        "Яндекс Музыка": "Yandex music streaming service.",
        "NVIDIA App": "Driver setup and game optimization for GeForce.",
        "Happ": "Utility for online proxy and privacy.",
        "Behringer 2902 Driver": "Audio interface driver for Behringer U-Phoria UM2.",
        "OBS Studio": "Free software for screen recording and streaming.",
        "ArtCraft": "Launcher for the ArtCraft game with auto-update.",
        "INCY": "INCY installer for Windows from GitHub (INCY-DEV).",
    },
}


_CURRENT_LANG = "ru"   # кэш активного языка, обновляется при старте/смене в настройках


def _lang_strings():
    """Возвращает словарь строк для текущего языка (по умолчанию русский)."""
    return LANG_STR.get(_CURRENT_LANG, LANG_STR["ru"])


def _set_lang(lang):
    """Устанавливает активный язык для локализации."""
    global _CURRENT_LANG
    if lang in LANG_STR:
        _CURRENT_LANG = lang
    return _CURRENT_LANG


def _t(key, **kwargs):
    """Возвращает локализованную строку; подставляет {kwargs} через format.

    Ключи берутся из активного языка (_CURRENT_LANG). Если переданные
    kwargs не известны, возвращается оригинальная строка без подстановки.
    """
    s = _lang_strings().get(key, key)
    if kwargs:
        try:
            return s.format(**kwargs)
        except Exception:
            return s
    return s

BASE_DIR = os.path.dirname(sys.executable) if FROZEN else os.path.dirname(os.path.abspath(__file__))
CACHE_DIR = os.path.join(BASE_DIR, "cache")

_MEIPASS = getattr(sys, "_MEIPASS", None)
ICON_DIR = _MEIPASS if (FROZEN and _MEIPASS) else BASE_DIR
ICON_ICO = os.path.join(ICON_DIR, "app.ico")
ICON64 = os.path.join(ICON_DIR, "icon64.png")
SETTINGS_ICON = os.path.join(ICON_DIR, "settings_icon.png")

THEMES = {
    "dark": {
        "bg": "#0b1020",
        "panel": "#121a2e",
        "card": "#18223a",
        "card_alt": "#1c2740",
        "fg": "#eef2fb",
        "muted": "#93a0ba",
        "border": "#26314d",
        "accent": "#4f8cff",
        "accent_hover": "#6b9dff",
        "accent_fg": "#ffffff",
        "accent_soft": "#1b2b4d",
        "sel_bg": "#26406e",
        "log_bg": "#0e1526",
        "track": "#26314d",
        "hover": "#20304f",
        "success": "#34d399",
        "danger": "#f87171",
        "shadow": "#050810",
    },
    "light": {
        "bg": "#eef1f8",
        "panel": "#ffffff",
        "card": "#ffffff",
        "card_alt": "#f6f8fc",
        "fg": "#131a26",
        "muted": "#5c6577",
        "border": "#dfe5ef",
        "accent": "#2563eb",
        "accent_hover": "#1d4ed8",
        "accent_fg": "#ffffff",
        "accent_soft": "#e8effd",
        "sel_bg": "#dbe7fd",
        "log_bg": "#f8fafd",
        "track": "#dfe5ef",
        "hover": "#eef2f9",
        "success": "#059669",
        "danger": "#dc2626",
        "shadow": "#c9d2e2",
    },
}

# Единая типографика интерфейса (размеры подобраны под современный вид).
FONTS = {
    "title": ("Segoe UI Semibold", 16),
    "subtitle": ("Segoe UI", 9),
    "h2": ("Segoe UI Semibold", 12),
    "body": ("Segoe UI", 10),
    "small": ("Segoe UI", 9),
    "small_bold": ("Segoe UI Semibold", 9),
    "button": ("Segoe UI Semibold", 9),
    "button_big": ("Segoe UI Semibold", 12),
    "log": ("Consolas", 9),
}


def _rounded_points(x1, y1, x2, y2, r):
    """Точки для сглаженного полигона — визуально скруглённый прямоугольник."""
    r = max(0, min(r, (x2 - x1) / 2, (y2 - y1) / 2))
    return [
        x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r,
        x2, y2 - r, x2, y2, x2 - r, y2, x1 + r, y2,
        x1, y2, x1, y2 - r, x1, y1 + r, x1, y1,
    ]


class Card(tk.Frame):
    """Скруглённая панель: Canvas-фон + внутренний Frame для содержимого."""

    def __init__(self, parent, colors, radius=14, pad=1, height=None,
                 bg_key="bg", fill_key="card", border_key="border", fit=False):
        super().__init__(parent, bd=0, highlightthickness=0, bg=colors()[bg_key])
        self._colors = colors
        self._radius = radius
        self._pad = pad
        self._fit = fit
        self._bg_key, self._fill_key, self._border_key = bg_key, fill_key, border_key
        self.canvas = tk.Canvas(self, bd=0, highlightthickness=0, bg=colors()[bg_key])
        self.canvas.pack(fill="both", expand=True)
        self.inner = tk.Frame(self.canvas, bd=0, highlightthickness=0,
                              bg=colors()[fill_key])
        self._win = self.canvas.create_window(pad, pad, anchor="nw", window=self.inner)
        self.canvas.bind("<Configure>", self._on_resize)
        if fit:
            # авто-высота: карточка подстраивается под содержимое
            self.inner.bind("<Configure>", self._on_inner_configure)
        if height is not None:
            self.configure(height=height)
            self.canvas.configure(height=height)
            self.pack_propagate(False)

    def _on_inner_configure(self, event=None):
        """Подгоняет высоту карточки под требуемую высоту содержимого."""
        if not self._fit:
            return
        try:
            need = self.inner.winfo_reqheight() + 2 * self._pad
            if abs(self.canvas.winfo_reqheight() - need) > 1:
                self.canvas.configure(height=need)
        except Exception:
            pass

    def _draw(self, w, h):
        if w <= 2 or h <= 2:
            return
        c = self._colors()
        self.canvas.delete("bgshape")
        self.canvas.create_polygon(
            _rounded_points(0, 0, w - 1, h - 1, self._radius), smooth=True,
            fill=c[self._fill_key], outline=c[self._border_key], tags="bgshape")
        self.canvas.tag_lower("bgshape")
        self.canvas.coords(self._win, self._pad, self._pad)
        if self._fit:
            # высоту не фиксируем — её задаёт содержимое
            self.canvas.itemconfigure(self._win, width=max(1, w - 2 * self._pad))
        else:
            self.canvas.itemconfigure(self._win, width=max(1, w - 2 * self._pad),
                                      height=max(1, h - 2 * self._pad))

    def _on_resize(self, event):
        self._draw(event.width, event.height)

    def recolor(self):
        c = self._colors()
        self.configure(bg=c[self._bg_key])
        self.canvas.configure(bg=c[self._bg_key])
        self.inner.configure(bg=c[self._fill_key])
        self._draw(self.canvas.winfo_width(), self.canvas.winfo_height())


class Segmented(tk.Canvas):
    """Современный сегментированный переключатель со скруглением и наведением."""

    def __init__(self, parent, options, value, command, colors,
                 height=38, font=None, pad=4, bg_key="bg"):
        super().__init__(parent, height=height, bd=0, highlightthickness=0,
                         bg=colors()[bg_key])
        self.options = list(options)      # [(value, label), ...]
        self.value = value
        self.command = command
        self._colors = colors
        self._h = height
        self._pad = pad
        self._font = font or FONTS["button"]
        self._bg_key = bg_key
        self._hover = None
        self.bind("<Configure>", lambda e: self.redraw())
        self.bind("<Button-1>", self._on_click)
        self.bind("<Motion>", self._on_motion)
        self.bind("<Leave>", lambda e: self._set_hover(None))
        self.after(10, self.redraw)

    def _seg_width(self):
        n = max(1, len(self.options))
        return max(1.0, (self.winfo_width() - 2 * self._pad) / n)

    def _index_at(self, x):
        if not self.options:
            return None
        i = int((x - self._pad) // self._seg_width())
        return max(0, min(len(self.options) - 1, i))

    def _on_motion(self, event):
        self._set_hover(self._index_at(event.x))

    def _set_hover(self, idx):
        if idx != self._hover:
            self._hover = idx
            self.redraw()

    def _on_click(self, event):
        i = self._index_at(event.x)
        if i is None:
            return
        val = self.options[i][0]
        if val != self.value:
            self.set_value(val, notify=True)

    def set_value(self, val, notify=False):
        self.value = val
        self.redraw()
        if notify and self.command:
            self.command(val)

    def redraw(self):
        self.delete("all")
        c = self._colors()
        w = self.winfo_width()
        h = self._h
        if w <= 2:
            w = 320
        self.configure(bg=c[self._bg_key])
        pad = self._pad
        track_r = (h / 2)
        self.create_polygon(_rounded_points(0, 0, w - 1, h - 1, track_r), smooth=True,
                            fill=c["card_alt"], outline=c["border"])
        n = max(1, len(self.options))
        seg = (w - 2 * pad) / n
        inner_r = (h - 2 * pad) / 2
        for i, (val, label) in enumerate(self.options):
            x1 = pad + i * seg
            x2 = x1 + seg
            selected = (val == self.value)
            if selected:
                self.create_polygon(
                    _rounded_points(x1 + 1, pad + 1, x2 - 1, h - pad - 1, inner_r),
                    smooth=True, fill=c["accent"], outline="")
            elif self._hover == i:
                self.create_polygon(
                    _rounded_points(x1 + 1, pad + 1, x2 - 1, h - pad - 1, inner_r),
                    smooth=True, fill=c["hover"], outline="")
            fg = c["accent_fg"] if selected else c["fg"]
            self.create_text((x1 + x2) / 2, h / 2, text=label, fill=fg,
                             font=self._font)


class Badge(tk.Canvas):
    """Компактный бейдж-«пилюля» с автоматической шириной по тексту."""

    def __init__(self, parent, text, colors, bg_key="bg", fill_key="accent_soft",
                 fg_key="accent", font=None, padx=12, height=30):
        super().__init__(parent, height=height, bd=0, highlightthickness=0,
                         bg=colors()[bg_key])
        self.text = text
        self._colors = colors
        self._bg_key = bg_key
        self._fill_key = fill_key
        self._fg_key = fg_key
        self._font = font or FONTS["small_bold"]
        self._padx = padx
        self._h = height
        self._font_obj = tkfont.Font(font=self._font)
        self._resize_to_text()
        self.after(5, self.redraw)

    def _resize_to_text(self):
        w = self._font_obj.measure(self.text) + 2 * self._padx
        self.configure(width=max(44, w))

    def set_text(self, text):
        self.text = text
        self._resize_to_text()
        self.redraw()

    def redraw(self):
        self.delete("all")
        c = self._colors()
        self.configure(bg=c[self._bg_key])
        w = self.winfo_width()
        if w <= 2:
            w = self._font_obj.measure(self.text) + 2 * self._padx
        h = self._h
        self.create_polygon(_rounded_points(0, 0, w - 1, h - 1, h / 2), smooth=True,
                            fill=c[self._fill_key], outline="")
        self.create_text(w / 2, h / 2, text=self.text, fill=c[self._fg_key],
                         font=self._font)

_DOWNLOADS_DIR = os.path.join(os.path.expanduser("~"), "Downloads")

# (имя, ссылка_загрузки, имя_файла, режим, источник, официальный_сайт)
#
# Список отсортирован: сначала программы с латинскими (ASCII) названиями
# по алфавиту, затем — с кириллическими названиями.
def _sort_programs(items):
    def key(row):
        name = row[0]
        # длина 0: латиница/ASCII идут раньше кириллицы
        group = 0 if all(ord(c) < 128 for c in name) else 1
        return (group, name.lower())
    return sorted(items, key=key)

PROGRAMS = _sort_programs([
    ("Telegram", "https://telegram.org/dl/desktop/win64", "TelegramDesktop.exe", "install", "telegram.org", "https://telegram.org"),
    ("Google Chrome", "https://dl.google.com/chrome/install/latest/chrome_installer.exe", "ChromeSetup.exe", "install", "dl.google.com", "https://www.google.com/intl/ru_ru/chrome/"),
    ("Visual Studio Code", "https://update.code.visualstudio.com/latest/win32-x64-user/stable", "VSCodeSetup.exe", "install", "code.visualstudio.com", "https://code.visualstudio.com"),
    ("Discord", "https://discord.com/api/downloads/distributions/app/installers/latest?channel=stable&platform=win&arch=x64", "DiscordSetup.exe", "install", "discord.com", "https://discord.com"),
    ("Steam", "https://cdn.fastly.steamstatic.com/client/installer/SteamSetup.exe", "SteamSetup.exe", "install", "store.steampowered.com", "https://store.steampowered.com"),
    ("7-Zip", "https://www.7-zip.org/a/7z2606-x64.exe", "7z2606-x64.exe", "install", "7-zip.org", "https://www.7-zip.org"),
    ("qBittorrent", "https://github.com/qbittorrent/qBittorrent/releases/download/release-5.3.1/qbittorrent_5.3.1_x64_setup.exe", "qbittorrent_5.3.1_x64_setup.exe", "install", "qbittorrent.org", "https://www.qbittorrent.org"),
    ("Яндекс Браузер", "https://browser.yandex.ru/download", "Yandex.exe", "install", "browser.yandex.ru", "https://browser.yandex.ru"),
    ("Яндекс Музыка", "https://desktop.app.music.yandex.net/stable/Yandex_Music_x64_5.129.0.exe", "Yandex_Music_x64_5.129.0.exe", "install", "music.yandex.ru", "https://music.yandex.ru"),
    ("NVIDIA App", "https://us.download.nvidia.com/nvapp/client/11.0.9.585/x64/NVIDIA_app_v11.0.9.585_x64.exe", "NVIDIA_app_v11.0.9.585_x64.exe", "install", "nvidia.com/nvidia-app", "https://www.nvidia.com/ru-ru/software/nvidia-app/"),
    ("Happ", "https://github.com/Happ-proxy/happ-desktop/releases/latest/download/setup-Happ.x64.exe", "setup-Happ.x64.exe", "install", "github.com/Happ-proxy", "https://github.com/Happ-proxy/happ-desktop"),
    ("Behringer 2902 Driver", "BEHRINGER_2902_X64_2.8.40.zip", "BEHRINGER_2902_X64_2.8.40.zip", "download", "behringer.com", "https://www.behringer.com"),
    ("OBS Studio", "https://cdn-fastly.obsproject.com/downloads/OBS-Studio-33.0.3-Windows-x64-Installer.exe", "OBS-Studio-33.0.3-Windows-x64-Installer.exe", "install", "obsproject.com", "https://obsproject.com"),
    ("ArtCraft", "https://github.com/storytold/craft-launcher/releases/download/v0.20.7/artcraft-launcher-0.20.7-windows-x64.msi", "artcraft-launcher-0.20.7-windows-x64.msi", "install", "github.com/storytold", "https://github.com/storytold/craft-launcher"),
    ("INCY", "https://github.com/INCY-DEV/incy-platforms/releases/download/latest/incy-windows-setup.exe", "incy-windows-setup.exe", "install", "github.com/INCY-DEV", "https://github.com/INCY-DEV/incy-platforms"),
])

# Флаги тихой установки. Пустой список — установщик ставится обычным способом.
SILENT_ARGS = {
    "Telegram": ["/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART"],
    "Google Chrome": ["/silent", "--do-not-launch-chrome"],
    "Visual Studio Code": ["/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART",
                           "/MERGETASKS=!runcode"],
    "Discord": ["-s"],
    "Steam": ["/S"],
    "7-Zip": ["/S"],
    "qBittorrent": ["/S"],
    "Яндекс Браузер": ["--silent"],
    "Яндекс Музыка": ["/S"],
    "NVIDIA App": ["-s"],
    "Happ": ["/S"],
    "Behringer 2902 Driver": [],
    "OBS Studio": ["/S"],
    "ArtCraft": ["/qn"],
    "INCY": ["/S"],
}

CONFIG_FILE = os.path.join(BASE_DIR, "config.json")
DEFAULT_CACHE = os.path.join(BASE_DIR, "cache")


def _load_config():
    """Загружает настройки из config.json рядом с exe (или возвращает значения по умолчанию)."""
    defaults = {"theme": "dark", "lang": "ru", "cache_dir": DEFAULT_CACHE, "geometry": "", "settings_geometry": "", "help_geometry": "", "resolved": {}, "silent": False}
    try:
        if os.path.exists(CONFIG_FILE):
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict):
                defaults.update({k: v for k, v in data.items() if k in defaults})
    except Exception:
        pass
    return defaults


def _save_config(settings):
    """Сохраняет настройки в config.json."""
    try:
        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(settings, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


def _system_is_dark():
    """Определяет цветовую схему Windows (тёмная/светлая) по реестру."""
    try:
        import winreg
        key = winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize",
        )
        val, _ = winreg.QueryValueEx(key, "AppsUseLightTheme")
        winreg.CloseKey(key)
        return val == 0
    except Exception:
        return True


def _resolve_theme(choice):
    """Возвращает реальную тему для применения: 'dark' или 'light'."""
    if choice == "system":
        return "dark" if _system_is_dark() else "light"
    return choice


def resource_path(name):
    """Возвращает путь к ресурсу: из bundle (_MEIPASS) или рядом с exe/скриптом."""
    if FROZEN and _MEIPASS and os.path.exists(os.path.join(_MEIPASS, name)):
        return os.path.join(_MEIPASS, name)
    return os.path.join(BASE_DIR, name)


def download(url, dest_dir, filename=None, progress=None):
    """Скачивает файл по URL. progress — опциональный колбэк с долей 0..1."""
    os.makedirs(dest_dir, exist_ok=True)
    if filename:
        name = filename
    else:
        name = url.split("/")[-1].split("?")[0] or "installer.exe"

    dest = os.path.join(dest_dir, name)
    if os.path.exists(dest):
        if progress:
            progress(1)
        return dest

    tmp = dest + ".part"
    req = urllib.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.urlopen(req) as resp, open(tmp, "wb") as f:
        total = int(resp.headers.get("Content-Length") or 0)
        done = 0
        while True:
            chunk = resp.read(65536)
            if not chunk:
                break
            f.write(chunk)
            done += len(chunk)
            if progress and total:
                progress(min(done / total, 1))
    os.rename(tmp, dest)
    if progress:
        progress(1)
    return dest


def run_elevated(path, workdir=None, args=None, wait=False):
    """Запускает установщик от имени администратора (UAC).

    wait=False — отдаёт управление сразу (обычная установка).
    wait=True  — ждёт завершения и возвращает код выхода (тихая установка).
    """
    ps = "C:\\Windows\\System32\\WindowsPowerShell\\v1.0\\powershell.exe"
    extra = ""
    if workdir:
        extra = " -WorkingDirectory {0}".format(_ps_quote(workdir))
    arg_part = ""
    if args:
        arg_part = " -ArgumentList @({0})".format(
            ", ".join(_ps_quote(a) for a in args))

    command = "Start-Process -FilePath {0}{1}{2} -Verb RunAs".format(
        _ps_quote(path), arg_part, extra)
    if wait:
        command += " -Wait -PassThru | ForEach-Object { $_.ExitCode }"

    ps_args = [
        "-NoProfile", "-WindowStyle", "Hidden", "-NonInteractive",
        "-ExecutionPolicy", "Bypass", "-Command", command,
    ]

    creationflags = 0x08000000 if os.name == "nt" else 0  # CREATE_NO_WINDOW
    if not wait:
        subprocess.Popen([ps] + ps_args, creationflags=creationflags)
        return None
    try:
        proc = subprocess.run([ps] + ps_args, stdout=subprocess.PIPE,
                              stderr=subprocess.DEVNULL, text=True,
                              creationflags=creationflags, timeout=3600)
        lines = (proc.stdout or "").strip().splitlines()
        return int(lines[-1]) if lines else None
    except Exception:
        return None


def _ps_quote(s):
    """Оборачивает строку в одинарные кавычки PowerShell, экранируя кавычки."""
    return "'" + s.replace("'", "''") + "'"


def _fmt_size(num):
    """Форматирует размер в байтах как удобную строку (КБ/МБ/ГБ)."""
    try:
        num = float(num)
    except (TypeError, ValueError):
        return "—"
    if num < 0:
        return "—"
    units = ("Б", "КБ", "МБ", "ГБ", "ТБ")
    for unit in units:
        if num < 1024 or unit == units[-1]:
            return f"{num:.0f} {unit}" if unit == "Б" else f"{num:.1f} {unit}"
        num /= 1024
    return f"{num:.1f} ГБ"


def _valid_geometry(s):
    """Проверяет, что строка геометрии выглядит как WxH+X+Y (или WxH)."""
    if not isinstance(s, str) or not s:
        return False
    import re
    return bool(re.match(r"^\d{2,5}x\d{2,5}([+-]\d{1,5})?([+-]\d{1,5})?$", s.strip()))


def _parse_wxh(geom, default_w, default_h):
    """Достаёт ширину и высоту из строки геометрии; позиция игнорируется."""
    try:
        import re
        m = re.match(r"^\s*(\d{2,5})x(\d{2,5})", str(geom or ""))
        if m:
            return int(m.group(1)), int(m.group(2))
    except Exception:
        pass
    return default_w, default_h


def _work_area(win):
    """Рабочая область основного монитора (без панели задач)."""
    try:
        import ctypes

        class RECT(ctypes.Structure):
            _fields_ = [
                ("left", ctypes.c_long),
                ("top", ctypes.c_long),
                ("right", ctypes.c_long),
                ("bottom", ctypes.c_long),
            ]

        rect = RECT()
        if ctypes.windll.user32.SystemParametersInfoW(0x0030, 0, ctypes.byref(rect), 0):
            if rect.right > rect.left and rect.bottom > rect.top:
                return rect.left, rect.top, rect.right, rect.bottom
    except Exception:
        pass
    return 0, 0, win.winfo_screenwidth(), win.winfo_screenheight()


def _center_geometry(win, width, height):
    """Геометрия WxH+X+Y: окно по центру рабочей области."""
    left, top, right, bottom = _work_area(win)
    width = max(240, min(int(width), right - left))
    height = max(240, min(int(height), bottom - top))
    x = left + max(0, (right - left - width) // 2)
    y = top + max(0, (bottom - top - height) // 2)
    return "%dx%d+%d+%d" % (width, height, x, y)


APP_REPO = "serjio04/install-center"
RELEASES_API = "https://api.github.com/repos/%s/releases" % APP_REPO


def _parse_version(text):
    """'v1.1.2-beta' -> (1, 1, 2, 0); '1.1.1' -> (1, 1, 1, 1). Иначе None."""
    try:
        import re
        s = str(text or "").strip()
        m = re.match(r"^v?(\d+)\.(\d+)\.(\d+)", s, re.I)
        if not m:
            return None
        beta = 0 if "-" in s else 1
        return (int(m.group(1)), int(m.group(2)), int(m.group(3)), beta)
    except Exception:
        return None


def _fetch_releases(timeout=15):
    """Список релизов GitHub (публичный API, без токена)."""
    req = urllib.Request(RELEASES_API, headers={
        "User-Agent": "InstallCenter/" + APP_VERSION,
        "Accept": "application/vnd.github+json",
    })
    with urllib.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _find_update(current_version, releases):
    """Новейший релиз новее текущей версии: (tag, html_url, asset_url) или None."""
    cur = _parse_version(current_version)
    if cur is None:
        return None
    best = None
    for rel in releases or []:
        if rel.get("draft"):
            continue
        tag = rel.get("tag_name") or ""
        ver = _parse_version(tag)
        if ver is None or ver <= cur:
            continue
        if best is None or ver > best[0]:
            asset = ""
            for a in rel.get("assets") or []:
                if str(a.get("name", "")).lower().endswith(".exe"):
                    asset = a.get("browser_download_url") or ""
                    break
            best = (ver, tag, rel.get("html_url") or "", asset)
    if not best:
        return None
    return best[1], best[2], best[3]


# Программы, у которых ссылка на установщик меняется от релиза к релизу.
_DYNAMIC_SOURCES = {
    "7-Zip": ("github", "ip7z/7zip", r"^7z\d+-x64\.exe$"),
    "qBittorrent": ("github", "qbittorrent/qBittorrent", r"^qbittorrent_[\d.]+_x64_setup\.exe$"),
    "OBS Studio": ("github", "obsproject/obs-studio", r"^OBS-Studio-[\d.]+-Windows-x64-Installer\.exe$"),
    "ArtCraft": ("github", "storytold/craft-launcher", r"^artcraft-launcher-[\d.]+-windows-x64\.msi$"),
    "NVIDIA App": ("nvidia", "https://www.nvidia.com/en-us/software/nvidia-app/", None),
}

RESOLVE_TTL = 6 * 3600


def _get_json(url, timeout=15):
    req = urllib.Request(url, headers={
        "User-Agent": "InstallCenter/" + APP_VERSION,
        "Accept": "application/vnd.github+json",
    })
    with urllib.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _latest_github_asset(repo, pattern):
    """Прямая ссылка на подходящий ассет последнего релиза GitHub."""
    import re
    data = _get_json("https://api.github.com/repos/%s/releases/latest" % repo)
    for asset in data.get("assets") or []:
        name = asset.get("name") or ""
        if re.match(pattern, name, re.I):
            return asset.get("browser_download_url") or None
    return None


def _latest_nvidia_url(page_url):
    """Ссылка на x64-установщик NVIDIA App с официальной страницы."""
    import re
    req = urllib.Request(page_url, headers={
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
    })
    with urllib.urlopen(req, timeout=20) as resp:
        html = resp.read().decode("utf-8", "replace")
    found = re.findall(
        r"https://us\.download\.nvidia\.com/nvapp/client/[^\"'\s]+/x64/NVIDIA_app_[^\"'\s]+_x64\.exe",
        html,
    )
    return found[0] if found else None


def _text_width(s):
    """Приблизительная ширина строки в пикселях (моноширинная оценка по символам)."""
    try:
        return sum(12 if ord(c) > 127 else 8 for c in s)
    except Exception:
        return len(s) * 8


def _all_roots():
    """Возвращает список корневых папок всех логических дисков (например C:\\, D:\\)."""
    import string as _string
    roots = []
    for d in _string.ascii_uppercase:
        root = d + ":\\"
        if os.path.isdir(root):
            roots.append(root)
    return roots


def _file_exists_in_roots(rel):
    """Быстро проверяет наличие относительного пути exe в типовых корнях всех дисков.

    Проверяются на каждом логическом диске: корень диска, Program Files,
    Program Files (x86) и локальная папка пользователя.
    """
    if not rel:
        return False
    for base in _all_roots():
        candidates = [
            os.path.join(base, "Program Files", rel),
            os.path.join(base, "Program Files (x86)", rel),
        ]
        if os.name == "nt":
            candidates.append(os.path.join(os.path.expandvars(r"%LOCALAPPDATA%"), rel))
        for c in candidates:
            if not c:
                continue
            try:
                if os.path.isfile(c):
                    return True
            except OSError:
                continue
    return False


def _build_descriptions():
    """Возвращает словарь: имя программы -> локализованное описание (для тултипа)."""
    return dict(PROGRAM_DESC.get(_CURRENT_LANG, PROGRAM_DESC["ru"]))


def _size_for_row(row, cache_dir):
    """Возвращает известный размер установщика (байты) или None.

    Порядок: скачанный файл в кэше -> встроенный ресурс -> None.
    """
    name, ref, filename, mode, src, site = row
    # 1) файл уже скачан в кэш
    if filename and os.path.isfile(os.path.join(cache_dir, filename)):
        try:
            return os.path.getsize(os.path.join(cache_dir, filename))
        except OSError:
            pass
    # 2) встроенный ресурс (bundle/рядом с exe)
    if mode in ("download", "local_install") and filename:
        try:
            p = resource_path(filename)
            if os.path.isfile(p):
                return os.path.getsize(p)
        except OSError:
            pass
    return None


class InstallCenter(tk.Tk):
    def __init__(self):
        super().__init__()
        self.config = _load_config()
        _set_lang(self.config.get("lang", "ru"))
        self.lang = self.config.get("lang", "ru")
        self.title(APP_NAME)
        self.minsize(680, 500)
        saved_geom = self.config.get("geometry") or ""
        # размер берём из сохранённого, позицию всегда центрируем на рабочем столе
        w, h = _parse_wxh(saved_geom, 820, 640)
        self.geometry(_center_geometry(self, w, h))
        self.protocol("WM_DELETE_WINDOW", self.on_close)
        self.theme = self.config.get("theme", "dark")
        self.theme_choice = self.theme
        self.rows = list(PROGRAMS)
        self.selected = set()
        self.running = False

        cache_dir = self.config.get("cache_dir") or DEFAULT_CACHE
        try:
            os.makedirs(cache_dir, exist_ok=True)
        except Exception:
            cache_dir = DEFAULT_CACHE
            os.makedirs(cache_dir, exist_ok=True)
        self.cache_dir = cache_dir

        self._sizes = {}        # имя -> размер в байтах (известный/скачанный)
        self._pending = set()
        self._updated = set()
        self._poll_after = None
        self._destroyed = False
        self._descriptions = _build_descriptions()
        self._tooltip = None        # текущее окно подсказки
        self._tooltip_job = None    # after-id задержки показа
        self._hover_index = None
        self._max_name_w = 0        # ширина самого длинного имени (для выравнивания размера)

        if os.path.exists(ICON_ICO):
            try:
                self.iconbitmap(ICON_ICO)
            except Exception:
                pass
        # дублируем через iconphoto — надёжно для панели задач и заголовка
        try:
            if os.path.exists(ICON64):
                _icon_im = Image.open(ICON64).resize((64, 64), Image.LANCZOS)
                self._app_icon_img = ImageTk.PhotoImage(_icon_im)
                self.iconphoto(True, self._app_icon_img)
            elif os.path.exists(ICON_ICO):
                self._app_icon_img = tk.PhotoImage(file=ICON_ICO)
                self.iconphoto(True, self._app_icon_img)
        except Exception:
            self._app_icon_img = None

        self._build_ui()
        self._apply_theme()
        self.refresh_list()

        # адаптивность: реагируем на изменение размера окна
        self._last_size = None
        self._resize_job = None
        self._log_shown = True
        self.bind("<Configure>", self._on_root_resize)

    def _on_root_resize(self, event):
        """Обработчик ресайза: применяет раскладку с небольшой задержкой."""
        if event.widget is not self:
            return
        size = (event.width, event.height)
        if size == self._last_size:
            return
        self._last_size = size
        try:
            if self._resize_job:
                self.after_cancel(self._resize_job)
        except Exception:
            pass
        self._resize_job = self.after(70, lambda: self._apply_layout(*size))

    def _apply_layout(self, w, h):
        """Подстраивает размеры элементов под текущий размер окна."""
        self._resize_job = None
        # колонки таблицы: «Программа» растягивается, остальные фиксированы
        try:
            size_w = 110
            status_w = max(160, min(260, int(w * 0.26)))
            name_w = max(180, w - size_w - status_w - 90)
            self.tree.column("name", width=name_w)
            self.tree.column("size", width=size_w)
            self.tree.column("status", width=status_w)
        except Exception:
            pass
        # перенос текста в карточке источника
        try:
            self.source_lbl.configure(wraplength=max(140, w - 340))
        except Exception:
            pass
        # на узких окнах скрываем подзаголовок
        try:
            if w < 780:
                if self.subtitle_lbl.winfo_manager():
                    self.subtitle_lbl.pack_forget()
            elif not self.subtitle_lbl.winfo_manager():
                self.subtitle_lbl.pack(fill="x", pady=(2, 0))
        except Exception:
            pass
        # на низких окнах скрываем журнал, чтобы не давить таблицу
        try:
            if h < 640:
                if self.log_wrap.winfo_manager():
                    self.log_wrap.pack_forget()
                    self._log_shown = False
            elif not self._log_shown:
                self.log_wrap.pack(fill="x", padx=18, pady=(0, 10))
                self._log_shown = True
        except Exception:
            pass

    def C(self, key):
        return THEMES[self._resolved_theme()][key]

    def _resolved_theme(self):
        return _resolve_theme(self.theme)

    def _set_status(self, text):
        self.status_lbl.configure(text=text)

    def _log(self, text):
        self.log.configure(state="normal")
        self.log.insert("end", text + "\n")
        self.log.see("end")
        self.log.configure(state="disabled")

    def _mk_button(self, parent, text=None, command=None, style="secondary",
                   font_key="button", padx=14, pady=7, image=None, compound="left",
                   width=None, anchor="center"):
        """Создаёт плоскую кнопку с современным видом и эффектом наведения.

        style: 'primary' (акцент), 'secondary' (карточка), 'ghost' (прозрачная).
        Возвращает готовый tk.Button; цвета применяются в _style_button().
        """
        b = tk.Button(parent, text=text, command=command, relief="flat",
                      cursor="hand2", font=FONTS.get(font_key, FONTS["button"]),
                      padx=padx, pady=pady, bd=0, highlightthickness=0,
                      compound=compound, anchor=anchor)
        if image is not None:
            b.configure(image=image)
        if width is not None:
            b.configure(width=width)
        b._btn_style = style
        b.bind("<Enter>", lambda e, w=b: self._style_button(w, hover=True))
        b.bind("<Leave>", lambda e, w=b: self._style_button(w, hover=False))
        self._style_button(b, hover=False)
        return b

    def _style_button(self, b, hover=False, disabled=False):
        """Применяет цвета кнопки в зависимости от стиля и состояния."""
        p = THEMES[_resolve_theme(self.theme)]
        style = getattr(b, "_btn_style", "secondary")
        if disabled:
            b.configure(bg=p["card_alt"], fg=p["muted"], state="disabled",
                        disabledforeground=p["muted"])
            return
        if style == "primary":
            bg = p["accent_hover"] if hover else p["accent"]
            b.configure(bg=bg, fg=p["accent_fg"],
                        activebackground=p["accent_hover"],
                        activeforeground=p["accent_fg"])
        elif style == "ghost":
            bg = p["hover"] if hover else p["panel"]
            b.configure(bg=bg, fg=p["fg"],
                        activebackground=p["hover"], activeforeground=p["fg"])
        else:  # secondary
            bg = p["hover"] if hover else p["card"]
            b.configure(bg=bg, fg=p["fg"],
                        activebackground=p["hover"], activeforeground=p["fg"],
                        highlightthickness=1, highlightbackground=p["border"])

    def _apply_theme(self):
        cur = _resolve_theme(self.theme)
        p = THEMES[cur]
        self.configure(bg=p["bg"])

        if cur == "dark":
            try:
                import ctypes
                val = ctypes.c_int(1)
                ctypes.windll.dwmapi.DwmSetWindowAttribute(
                    self.winfo_id(), 20, ctypes.byref(val), ctypes.sizeof(val)
                )
            except Exception:
                pass

        self.header.configure(bg=p["panel"])
        self.titlebox.configure(bg=p["panel"])
        self.title_lbl.configure(bg=p["panel"], fg=p["fg"])
        self.subtitle_lbl.configure(bg=p["panel"], fg=p["muted"])
        self.accent_bar.configure(bg=p["accent"])
        self.header_sep.configure(bg=p["border"])
        if self._logo_label is not None:
            self._logo_label.configure(bg=p["panel"])

        for b in (self.theme_btn, self.settings_btn, self.help_btn):
            try:
                b._btn_style = "ghost"
                self._style_button(b, hover=False)
            except Exception:
                pass

        self.actions.configure(bg=p["bg"])
        try:
            self.sel_badge.redraw()
        except Exception:
            pass
        for b in getattr(self, "_secondary_buttons", []):
            try:
                b._btn_style = "secondary"
                self._style_button(b, hover=False)
            except Exception:
                pass
        self.auto_clear_chk.configure(
            bg=p["bg"], fg=p["fg"], activebackground=p["bg"],
            activeforeground=p["fg"], selectcolor=p["card"],
            highlightbackground=p["bg"],
        )
        self.silent_chk.configure(
            bg=p["bg"], fg=p["fg"], activebackground=p["bg"],
            activeforeground=p["fg"], selectcolor=p["card"],
            highlightbackground=p["bg"],
        )
        self.list_header.configure(bg=p["bg"], fg=p["muted"])
        try:
            self.table_card.recolor()
        except Exception:
            pass

        style = ttk.Style(self)
        style.configure("App.Treeview",
                        background=p["card"], foreground=p["fg"],
                        fieldbackground=p["card"], borderwidth=0,
                        rowheight=40, font=FONTS["body"])
        style.map("App.Treeview",
                  background=[("selected", p["sel_bg"])],
                  foreground=[("selected", p["fg"])])
        style.configure("App.Treeview.Heading",
                        background=p["card"], foreground=p["muted"],
                        borderwidth=0, relief="flat",
                        font=FONTS["small_bold"], padding=(10, 8))
        style.map("App.Treeview.Heading",
                  background=[("active", p["hover"])])
        style.configure("App.Vertical.TScrollbar",
                        background=p["card_alt"], troughcolor=p["card"],
                        borderwidth=0, arrowsize=14)
        style.configure("App.Horizontal.TProgressbar",
                        background=p["accent"], troughcolor=p["card_alt"],
                        bordercolor=p["card_alt"], lightcolor=p["accent"],
                        darkcolor=p["accent"], borderwidth=0, thickness=6)
        try:
            self.tree.configure(style="App.Treeview")
            self.vsb.configure(style="App.Vertical.TScrollbar")
            self.tree.tag_configure("odd", background=p["card"])
            self.tree.tag_configure("even", background=p["card_alt"])
        except Exception:
            pass

        self.install_btn.configure(
            bg=p["accent"], fg=p["accent_fg"], activebackground=p["accent_hover"],
            activeforeground=p["accent_fg"],
        )
        try:
            self.source_wrap.recolor()
        except Exception:
            pass
        self.source_card.configure(bg=p["card"])
        self.source_lbl.configure(bg=p["card"], fg=p["muted"])
        self.source_btn.configure(
            bg=p["card"], fg=p["accent"], activebackground=p["hover"],
            activeforeground=p["accent"], highlightthickness=0, bd=0,
        )
        try:
            self.log_wrap.recolor()
        except Exception:
            pass
        self.log.configure(
            bg=p["log_bg"], fg=p["muted"], insertbackground=p["fg"],
            selectbackground=p["sel_bg"], selectforeground=p["fg"],
            highlightthickness=0, bd=0,
        )
        self.statusbar.configure(bg=p["panel"])
        self.status_lbl.configure(bg=p["panel"], fg=p["muted"])
        self._refresh_colors()

    def _build_ui(self):
        style = ttk.Style(self)
        try:
            style.theme_use("clam")
        except Exception:
            pass

        colors = lambda: THEMES[_resolve_theme(self.theme)]

        # ---------- Шапка ----------
        self.header = tk.Frame(self, height=96, bd=0, highlightthickness=0,
                               bg=self.C("panel"))
        self.header.pack(fill="x")
        self.header.pack_propagate(False)

        self._logo_img = None
        self._logo_label = None
        if os.path.exists(ICON64):
            try:
                img = Image.open(ICON64).resize((44, 44), Image.LANCZOS)
                self._logo_img = ImageTk.PhotoImage(img)
                self._logo_label = tk.Label(self.header, image=self._logo_img,
                                            bg=self.C("panel"), bd=0)
                self._logo_label.pack(side="left", padx=(20, 14))
            except Exception:
                self._logo_img = None

        self.titlebox = tk.Frame(self.header, bg=self.C("panel"), bd=0)
        self.titlebox.pack(side="left", pady=(18, 16))

        self.title_lbl = tk.Label(self.titlebox, text=APP_NAME,
                                  font=FONTS["title"],
                                  bg=self.C("panel"), fg=self.C("fg"), anchor="w")
        self.title_lbl.pack(fill="x")

        self.subtitle_lbl = tk.Label(self.titlebox, text=_t("subtitle"),
                                     font=FONTS["subtitle"],
                                     bg=self.C("panel"), fg=self.C("muted"),
                                     anchor="w")
        self.subtitle_lbl.pack(fill="x", pady=(2, 0))

        # кнопки шапки (справа)
        self.theme_btn = self._mk_button(self.header, text=self._theme_btn_label(),
                                         command=self.toggle_theme, style="ghost",
                                         padx=12, pady=7)
        self.theme_btn.pack(side="right", padx=(0, 18))

        self._settings_icon_img = None
        if os.path.exists(SETTINGS_ICON):
            try:
                sicon = Image.open(SETTINGS_ICON).resize((16, 16), Image.LANCZOS)
                self._settings_icon_img = ImageTk.PhotoImage(sicon)
            except Exception:
                self._settings_icon_img = None
        self.settings_btn = self._mk_button(self.header, text=_t("settings").strip(),
                                            command=self.open_settings, style="ghost",
                                            padx=12, pady=7,
                                            image=self._settings_icon_img)
        self.settings_btn.pack(side="right", padx=(0, 6))

        self.help_btn = self._mk_button(self.header, text=_t("help").strip(),
                                        command=self.open_help, style="ghost",
                                        padx=12, pady=7)
        self.help_btn.pack(side="right", padx=(0, 6))

        self.header_sep = tk.Frame(self, height=1, bd=0, highlightthickness=0,
                                   bg=self.C("border"))
        self.header_sep.pack(fill="x")

        self.accent_bar = tk.Frame(self, height=3, bd=0, highlightthickness=0,
                                   bg=self.C("accent"))
        self.accent_bar.pack(fill="x")

        # иконка окна настроек (шестерёнка) в заголовке Toplevel
        self._settings_title_icon = None
        if os.path.exists(SETTINGS_ICON):
            try:
                ticon = Image.open(SETTINGS_ICON).resize((16, 16), Image.LANCZOS)
                self._settings_title_icon = ImageTk.PhotoImage(ticon)
            except Exception:
                self._settings_title_icon = None

        # ---------- Строка состояния (внизу, резервируем место) ----------
        self.statusbar = tk.Frame(self, bd=0, highlightthickness=0, bg=self.C("panel"))
        self.statusbar.pack(fill="x", side="bottom")
        self.status_lbl = tk.Label(self.statusbar, text=_t("ready"),
                                   font=FONTS["small"], bg=self.C("panel"),
                                   fg=self.C("muted"), anchor="w", padx=20, pady=6)
        self.status_lbl.pack(fill="x")

        # ---------- Панель действий ----------
        self.actions = tk.Frame(self, bd=0, bg=self.C("bg"))
        self.actions.pack(fill="x", padx=18, pady=(14, 8))

        self.sel_badge = Badge(self.actions, _t("select_count", n=0), colors,
                               height=32, padx=14)
        self.sel_badge.pack(side="left")

        self._secondary_buttons = []
        for txt_key, cmd in (("select_all", lambda: self.set_all(True)),
                             ("deselect_all", lambda: self.set_all(False))):
            b = self._mk_button(self.actions, text=_t(txt_key), command=cmd,
                                style="secondary", padx=12, pady=6)
            b.pack(side="right", padx=(6, 0))
            self._secondary_buttons.append(b)

        self.clear_btn = self._mk_button(self.actions, text=_t("clear_cache"),
                                         command=self.clear_cache, style="secondary",
                                         padx=12, pady=6)
        self.clear_btn.pack(side="right", padx=(6, 0))
        self._secondary_buttons.append(self.clear_btn)

        self.auto_clear_var = tk.BooleanVar(value=False)
        self.auto_clear_chk = tk.Checkbutton(
            self.actions, text=_t("delete_after_install"), variable=self.auto_clear_var,
            font=FONTS["small"], relief="flat", cursor="hand2",
            onvalue=True, offvalue=False, bd=0, highlightthickness=0,
            activebackground=self.C("bg"),
        )
        self.auto_clear_chk.pack(side="right", padx=(0, 12))

        self.silent_var = tk.BooleanVar(value=bool(self.config.get("silent", False)))
        self.silent_chk = tk.Checkbutton(
            self.actions, text=_t("silent_install"), variable=self.silent_var,
            font=FONTS["small"], relief="flat", cursor="hand2",
            onvalue=True, offvalue=False, bd=0, highlightthickness=0,
            activebackground=self.C("bg"), command=self._save_silent,
        )
        self.silent_chk.pack(side="right", padx=(0, 14))

        # ---------- Заголовок списка ----------
        self.list_header = tk.Label(self, text=_t("available_header"),
                                    font=FONTS["small_bold"], fg=self.C("muted"),
                                    bg=self.C("bg"), anchor="w", padx=20)
        self.list_header.pack(fill="x", pady=(2, 6))

        # ---------- Таблица в скруглённой карточке ----------
        self.table_card = Card(self, colors, radius=16, pad=1)
        self.table_card.pack(fill="both", expand=True, padx=18, pady=(0, 10))

        self.tree = ttk.Treeview(
            self.table_card.inner,
            columns=("name", "size", "status"),
            show="headings",
            selectmode="none",
        )
        self.tree.heading("name", text=_t("col_program"))
        self.tree.heading("size", text=_t("col_size"))
        self.tree.heading("status", text=_t("col_status"))
        self.tree.column("name", width=330, anchor="w")
        self.tree.column("size", width=110, anchor="center")
        self.tree.column("status", width=210, anchor="w")

        self.vsb = ttk.Scrollbar(self.table_card.inner, orient="vertical",
                                 command=self.tree.yview)
        self.tree.configure(yscrollcommand=self.vsb.set)
        self.tree.pack(side="left", fill="both", expand=True, padx=(10, 0), pady=8)
        self.vsb.pack(side="right", fill="y", padx=(0, 6), pady=8)

        self.tree.bind("<Button-1>", self._toggle_from_click)
        self.tree.bind("<Motion>", self._on_hover)
        self.tree.bind("<Leave>", self._on_leave_all)

        # ---------- Карточка источника ----------
        self.source_wrap = Card(self, colors, radius=14, height=64, pad=1)
        self.source_wrap.pack(fill="x", padx=18, pady=(0, 10))
        self.source_card = self.source_wrap.inner

        self.source_lbl = tk.Label(
            self.source_card, text=_t("source_hint"),
            font=FONTS["small"], fg=self.C("muted"), bg=self.C("card"),
            justify="left", anchor="w", wraplength=620,
        )
        self.source_lbl.pack(side="left", fill="x", expand=True, padx=(16, 8), pady=10)

        self.source_btn = tk.Button(self.source_card, text=_t("open_site"),
                                    command=self.open_source,
                                    font=FONTS["small_bold"], relief="flat",
                                    cursor="hand2", padx=10, pady=4, bd=0,
                                    highlightthickness=0,
                                    bg=self.C("card"), fg=self.C("accent"))
        self.source_btn.pack(side="right", padx=16)

        self._current_source_url = None
        self.install_icon = None
        try:
            self.install_icon = self._make_download_icon(22, self.C("accent_fg"))
        except Exception:
            self.install_icon = None

        # ---------- Главная кнопка установки ----------
        self.install_btn = tk.Button(
            self, text=_t("install_btn"), command=self.run_selected,
            font=FONTS["button_big"], relief="flat", cursor="hand2",
            padx=18, pady=14, compound="left", bd=0, highlightthickness=0,
            bg=self.C("accent"), fg=self.C("accent_fg"),
            activebackground=self.C("accent_hover"), activeforeground=self.C("accent_fg"),
        )
        if self.install_icon is not None:
            try:
                self.install_btn.configure(image=self.install_icon)
            except Exception:
                pass
        self.install_btn.pack(fill="x", padx=18, pady=(0, 10))

        # ---------- Прогресс выполнения ----------
        self.progress = ttk.Progressbar(self, style="App.Horizontal.TProgressbar",
                                        mode="determinate", maximum=100, value=0)
        # изначально скрыт; показывается во время скачивания/установки
        self._progress_visible = False

        # ---------- Журнал в скруглённой карточке ----------
        self.log_wrap = Card(self, colors, radius=14, height=104, pad=1)
        self.log_wrap.pack(fill="x", padx=18, pady=(0, 10))
        self.log = tk.Text(self.log_wrap.inner, height=4, state="disabled", relief="flat",
                           font=FONTS["log"], padx=12, pady=8, bd=0,
                           highlightthickness=0, bg=self.C("log_bg"),
                           fg=self.C("muted"), wrap="word")
        self.log.pack(fill="both", expand=True, padx=8, pady=6)

    def _save_silent(self):
        """Запоминает выбор тихой установки между запусками."""
        try:
            self.config["silent"] = bool(self.silent_var.get())
            _save_config(self.config)
        except Exception:
            pass

    def on_close(self):
        """Закрытие: сохраняем размер/позицию окна, останавливаем фоновые коллбэки."""
        self._destroyed = True
        try:
            geom = self.geometry()  # напр. "820x640+100+40"
            # не сохраняем, если окно развёрнуто/свёрнуто — сохраняем только обычный размер
            if geom and self.state() in ("normal", ""):
                self.config["geometry"] = geom
                _save_config(self.config)
        except Exception:
            pass
        if self._tooltip_job:
            try:
                self.after_cancel(self._tooltip_job)
            except Exception:
                pass
            self._tooltip_job = None
        if self._poll_after:
            try:
                self.after_cancel(self._poll_after)
            except Exception:
                pass
            self._poll_after = None
        self._hide_tooltip()
        self.destroy()

    def toggle_theme(self):
        # быстрый переключатель: из текущего состояния на противоположное
        self.theme = "light" if _resolve_theme(self.theme) == "dark" else "dark"
        self.config["theme"] = self.theme
        _save_config(self.config)
        self.theme_btn.configure(text=_t("theme_dark" if self.theme == "light" else "theme_light"))
        self._apply_theme()

    def refresh_list(self):
        self._clear_tree()
        if not self.rows:
            self.status_lbl.configure(text=_t("empty_list"))
            return

        # вычисляем известные размеры для всех
        for row in self.rows:
            name = row[0]
            sz = _size_for_row(row, self.cache_dir)
            self._sizes[name] = sz if sz is not None else self._sizes.get(name)
        # заполняем таблицу
        self._rebuild_rows()
        self.status_lbl.configure(text=_t("available_count", n=len(self.rows)))
        self._update_source(None)
        # в фоне пробуем узнать размеры для тех, где он ещё неизвестен
        self._fetch_remote_sizes()

    # ---------- Размер в списке и тултипы ----------
    def _clear_tree(self):
        try:
            self.tree.delete(*self.tree.get_children())
        except Exception:
            pass

    def _rebuild_rows(self):
        self._clear_tree()
        for idx, row in enumerate(self.rows):
            self.tree.insert("", "end", iid=str(idx))
            self._write_row(idx)

    def _size_label(self, row):
        name = row[0]
        known = self._sizes.get(name)
        if known:
            return _fmt_size(known)
        return "…"

    def _write_row(self, idx):
        if not (0 <= idx < len(self.rows)):
            return
        row = self.rows[idx]
        name = row[0]
        mark = "✔  " if name in self.selected else "   "
        caption = mark + name
        size = self._size_label(row)
        status = self._install_status(row)
        try:
            self.tree.item(str(idx), values=(caption, size, status),
                           tags=("even" if idx % 2 else "odd",))
        except Exception:
            pass

    def _install_status(self, row):
        """Статус в колонке: скачан ли установщик / есть ли файл в папке + установленность.

        - «В наличии» / «✓ Скачан» / «—» — про установщик.
        - «· Установлено» / «· Не установлено» — про установку на ПК (если известно).
        """
        try:
            name, ref, filename, mode, _src, _site = row
        except ValueError:
            return ""
        parts = []
        # --- признак наличия установщика ---
        if mode in ("download", "local_install") and filename:
            try:
                if os.path.isfile(resource_path(filename)):
                    parts.append(_t("status_in_stock"))
            except Exception:
                pass
        elif filename and os.path.isfile(os.path.join(self.cache_dir, filename)):
            parts.append(_t("status_downloaded"))
        else:
            parts.append(_t("status_dash"))
        # --- признак установленности на ПК ---
        inst = self._is_program_installed(name)
        if inst is not None:
            parts.append(_t("status_installed" if inst else "status_not_installed"))
        return " · ".join(parts)

    def _is_program_installed(self, name):
        """Проверяет, установлена ли программа (по реестру Windows или наличию exe)."""
        # карта: имя -> (реестровые ключи для проверки, известные пути к exe)
        checks = {
            "Telegram": ([r"Software\Telegram Desktop"], [r"Telegram Desktop\Telegram.exe"]),
            "Google Chrome": ([r"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\chrome.exe"],
                              [r"Google\Chrome\Application\chrome.exe"]),
            "Visual Studio Code": ([r"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\Code.exe"],
                                   [r"Microsoft VS Code\Code.exe",
                                    r"Programs\Microsoft VS Code\Code.exe"]),
            "Discord": ([r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\Discord"],
                        [r"Discord\Update.exe",
                         r"Discord\app-1.0.9205\Discord.exe"]),
            "Steam": ([r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\Steam"],
                      [r"Steam\steam.exe"]),
            "7-Zip": ([r"SOFTWARE\7-Zip"], [r"7-Zip\7zFM.exe"]),
            "qBittorrent": ([r"SOFTWARE\qBittorrent"], [r"qBittorrent\qbittorrent.exe"]),
            "Яндекс Браузер": ([r"SOFTWARE\Yandex\YandexBrowser"], []),
            "Яндекс Музыка": ([r"SOFTWARE\Yandex\YandexMusic"], []),
            "NVIDIA App": ([r"SOFTWARE\NVIDIA Corporation\NVIDIA app"],
                           [r"Program Files\NVIDIA Corporation\NVIDIA app\CEF\NVDisplay.Container.exe"]),
            "Happ": ([r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\Happ"], []),
            "OBS Studio": ([r"SOFTWARE\OBS Studio"], [r"obs-studio\bin\64bit\obs64.exe",
                                                     r"Programs\obs-studio\bin\64bit\obs64.exe"]),
            "ArtCraft": ([r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\ArtCraft"], []),
            "Behringer 2902 Driver": ([], [r"Behringer\UM2\Um2.exe"]),
            "INCY": ([], []),
        }
        reg_keys, exe_paths = checks.get(name, ([], []))
        # 1) реестр
        import winreg
        for k in reg_keys:
            for hive in (winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER):
                try:
                    key = winreg.OpenKey(hive, k)
                    winreg.CloseKey(key)
                    return True
                except OSError:
                    pass
        # 2) поиск exe по известным путям во всех типовых корнях на всех дисках
        for rel in exe_paths:
            if _file_exists_in_roots(rel):
                return True
        if reg_keys or exe_paths:
            return False
        return None

    def _max_name_width(self):
        """Ширина самого длинного имени (в пикселях) для выравнивания размера справа."""
        try:
            f = tkfont.Font(font=("Segoe UI", 11))
            return max(f.measure(name) for name, *_ in self.rows)
        except Exception:
            return 0

    def _fetch_remote_sizes(self):
        """В фоне параллельно определяет размеры установщиков по ссылкам (Range 1 байт)."""
        targets = []
        resolved = self.config.get("resolved") or {}
        for row in self.rows:
            name, ref, filename, mode, _src, _site = row
            if mode == "install" and isinstance(ref, str) and ref.startswith("http"):
                entry = resolved.get(name) or {}
                url = entry.get("url") or ref
                if not self._sizes.get(name):
                    targets.append((name, url))
        if not targets:
            return

        self._pending = {name for name, _ in targets}
        self._updated = set()

        def probe(name, url):
            try:
                req = urllib.Request(url, headers={
                    "User-Agent": "Mozilla/5.0",
                    "Range": "bytes=0-0",
                })
                resp = urllib.urlopen(req, timeout=18)
                size = None
                cr = resp.headers.get("Content-Range")
                if cr and "/" in cr:
                    tail = cr.rsplit("/", 1)[1].strip()
                    if tail.isdigit():
                        size = int(tail)
                if size is None:
                    clen = resp.headers.get("Content-Length")
                    size = int(clen) if clen and clen.isdigit() else None
                try:
                    resp.read(1)
                except Exception:
                    pass
                resp.close()
                if size and size > 1:
                    self._sizes[name] = size
                    self._updated.add(name)
            except Exception:
                pass
            self._pending.discard(name)

        for name, url in targets:
            threading.Thread(target=probe, args=(name, url), daemon=True).start()

        self._schedule_poll_sizes()

    def _schedule_poll_sizes(self):
        try:
            if getattr(self, "_poll_after", None):
                self.after_cancel(self._poll_after)
        except Exception:
            pass
        self._poll_after = self.after(250, self._poll_sizes_once)

    def _poll_sizes_once(self):
        if getattr(self, "_destroyed", False):
            return
        self._poll_after = None
        # применяем появившиеся размеры к строкам (в главном потоке)
        for name in list(getattr(self, "_updated", set())):
            self._refresh_single(name)
            self._updated.discard(name)
        # если ещё идёт обработка — продолжаем опрашивать
        if getattr(self, "_updated", set()) or getattr(self, "_pending", set()):
            self._schedule_poll_sizes()

    def _refresh_single(self, name):
        if getattr(self, "_destroyed", False):
            return
        for idx, row in enumerate(self.rows):
            if row[0] == name:
                self._write_row(idx)
                break

    def _refresh_downloaded(self, name_path):
        """После скачивания/копирования фиксирует реальный размер файла в списке."""
        try:
            name, path = name_path
            if path and os.path.isfile(path):
                self._sizes[name] = os.path.getsize(path)
                self._refresh_single(name)
        except Exception:
            pass

    # --- Тултип ---
    def _on_hover(self, event):
        iid = self.tree.identify_row(event.y)
        if iid and iid.isdigit():
            index = int(iid)
            if 0 <= index < len(self.rows):
                self._hover_index = index
                if self._tooltip_job:
                    self.after_cancel(self._tooltip_job)
                self._tooltip_job = self.after(450, self._show_tooltip_for, index)
                return
        self._hover_index = None
        self._schedule_hide()

    def _on_leave_all(self, event):
        self._schedule_hide()

    def _schedule_hide(self):
        if self._tooltip_job:
            self.after_cancel(self._tooltip_job)
            self._tooltip_job = None
        if self._tooltip is not None:
            self._hide_tooltip()

    def _show_tooltip_for(self, index):
        self._tooltip_job = None
        if not (0 <= index < len(self.rows)):
            return
        row = self.rows[index]
        name, ref, filename, mode, src, site = row
        desc = self._descriptions.get(name, "")
        size = self._size_label(row)
        lines = [name]
        if desc:
            lines.append(desc)
        lines.append("")
        lines.append(_t("size_label", size=size))
        if mode == "download":
            lines.append(_t("action_download_copy"))
        elif mode == "local_install":
            lines.append(_t("action_local_install"))
        else:
            lines.append(_t("action_download_install"))
        self._show_tooltip("\n".join(lines))

    def _show_tooltip(self, text):
        self._hide_tooltip()
        try:
            x = self.winfo_pointerx() + 14
            y = self.winfo_pointery() + 12
        except Exception:
            x, y = 20, 20
        top = tk.Toplevel(self)
        top.wm_overrideredirect(True)
        top.attributes("-topmost", True)
        try:
            top.wm_geometry(f"+{max(0, x)}+{max(0, y)}")
        except Exception:
            pass
        card = self.C("card")
        border = self.C("border")
        fg = self.C("fg")
        muted = self.C("muted")
        box = tk.Frame(top, bg=border)
        box.pack()
        inner = tk.Frame(box, bg=card, padx=12, pady=8)
        inner.pack()
        # первая строка — название (жирное), остальные обычным
        rows_text = text.split("\n")
        for i, line in enumerate(rows_text):
            weight = "bold" if i == 0 else "normal"
            color = fg if i == 0 else (muted if line.startswith("Действие") else fg)
            tk.Label(inner, text=line, bg=card, fg=color,
                     font=("Segoe UI", 9, weight), justify="left").pack(anchor="w")
        self._tooltip = top

    def _hide_tooltip(self):
        if self._tooltip is not None:
            try:
                self._tooltip.destroy()
            except Exception:
                pass
            self._tooltip = None

    def _toggle_from_click(self, event):
        region = self.tree.identify("region", event.x, event.y)
        iid = self.tree.identify_row(event.y)
        if iid and iid.isdigit() and region in ("cell", "tree"):
            index = int(iid)
            if 0 <= index < len(self.rows):
                self._toggle(index)
        return "break"

    def _toggle(self, index):
        name, ref, _fname, mode, src, site = self.rows[index]
        if name in self.selected:
            self.selected.discard(name)
        else:
            self.selected.add(name)
        self._refresh_colors()
        self.sel_badge.set_text(_t("select_count", n=len(self.selected)))
        self._update_source((name, ref, src, mode, site))

    def _update_source(self, row):
        if not row:
            self.source_lbl.configure(text=_t("source_hint"))
            self.source_btn.configure(state="disabled")
            self._current_source_url = None
            return
        name, ref, src, mode, site = row
        if mode == "download":
            self._current_source_url = None
            self.source_lbl.configure(text=_t("src_download_copy", name=name, src=src))
            self.source_btn.configure(state="disabled")
            return
        if mode == "local_install":
            self._current_source_url = site or None
            self.source_lbl.configure(text=_t("src_local_install", name=name, site=site))
            self.source_btn.configure(state=("normal" if site else "disabled"))
            return
        self._current_source_url = site
        self.source_lbl.configure(text=_t("src_official", name=name, site=site))
        self.source_btn.configure(state="normal")

    def open_source(self):
        if not self._current_source_url:
            return
        try:
            import webbrowser
            webbrowser.open(self._current_source_url)
        except Exception as e:
            self._log(_t("open_site_fail", e=e))

    # ---------- Справка ----------
    def open_help(self):
        """Открывает окно справки с полезной информацией."""
        win = tk.Toplevel(self)
        win.title(_t("help_title") + " — " + APP_NAME)
        if getattr(self, "_settings_title_icon", None) is not None:
            try:
                win.iconphoto(True, self._settings_title_icon)
            except Exception:
                pass
        win.transient(self)
        win.grab_set()
        cur = _resolve_theme(self.theme)
        p = THEMES[cur]
        win.configure(bg=p["bg"])
        win.minsize(460, 420)
        w, h = _parse_wxh(self.config.get("help_geometry"), 520, 540)
        win.geometry(_center_geometry(win, w, h))
        win.resizable(True, True)

        def on_help_close(ev=None):
            try:
                g = win.geometry()
                if g and win.state() in ("normal", ""):
                    self.config["help_geometry"] = g
                    _save_config(self.config)
            except Exception:
                pass
            win.destroy()

        win.protocol("WM_DELETE_WINDOW", on_help_close)
        win._on_close_cb = on_help_close

        body = tk.Frame(win, bg=p["bg"])
        body.pack(fill="both", expand=True, padx=24, pady=(20, 12))

        # шапка окна: иконка + заголовок
        head = tk.Frame(body, bg=p["bg"])
        head.pack(fill="x", pady=(0, 14))
        self._help_title_icon = None
        try:
            if os.path.exists(ICON64):
                _him = Image.open(ICON64).resize((24, 24), Image.LANCZOS)
                self._help_title_icon = ImageTk.PhotoImage(_him)
        except Exception:
            self._help_title_icon = None
        if getattr(self, "_help_title_icon", None) is not None:
            try:
                tk.Label(head, image=self._help_title_icon, bg=p["bg"]).pack(side="left", padx=(0, 10))
            except Exception:
                pass
        tk.Label(head, text=_t("help_title"), font=FONTS["h2"],
                 bg=p["bg"], fg=p["fg"], anchor="w").pack(side="left")

        card = tk.Frame(body, bg=p["border"])
        card.pack(fill="both", expand=True)
        help_lbl = tk.Label(card, text=_t("help_text"), bg=p["card"], fg=p["fg"],
                            font=FONTS["body"], justify="left", anchor="nw",
                            wraplength=460, padx=18, pady=16)
        help_lbl.pack(fill="both", expand=True, padx=1, pady=1)

        def adapt_wrap(event):
            try:
                w = event.width - 56
                if w > 80:
                    help_lbl.configure(wraplength=w)
            except Exception:
                pass

        win.bind("<Configure>", adapt_wrap)

        close_btn = self._mk_button(body, text=_t("help_close"),
                                    command=on_help_close, style="primary",
                                    padx=22, pady=8)
        close_btn.pack(pady=(16, 4))

        win.wait_window()

    # ---------- Настройки ----------
    def open_settings(self):
        """Современное окно настроек: Тема, Язык, Кэш, О программе."""
        win = tk.Toplevel(self)
        win.title(_t("settings_title") + " — " + APP_NAME)
        if getattr(self, "_settings_title_icon", None) is not None:
            try:
                win.iconphoto(True, self._settings_title_icon)
            except Exception:
                pass
        win.transient(self)
        win.grab_set()

        colors = lambda: THEMES[_resolve_theme(self.theme)]
        p = colors()
        win.configure(bg=p["bg"])
        win.minsize(440, 460)
        w, h = _parse_wxh(self.config.get("settings_geometry"), 500, 600)
        win.geometry(_center_geometry(win, w, h))
        win.resizable(True, True)

        def on_settings_close(ev=None):
            try:
                g = win.geometry()
                if g and win.state() in ("normal", ""):
                    self.config["settings_geometry"] = g
                    _save_config(self.config)
            except Exception:
                pass
            win.destroy()

        win.protocol("WM_DELETE_WINDOW", on_settings_close)
        win._on_close_cb = on_settings_close

        body = tk.Frame(win, bg=p["bg"])
        body.pack(fill="both", expand=True, padx=24, pady=(18, 14))

        _labels = []
        _cards = []
        _buttons = []

        def section(text):
            lbl = tk.Label(body, text=text, font=FONTS["h2"],
                           bg=p["bg"], fg=p["fg"], anchor="w")
            lbl.pack(fill="x", padx=2, pady=(0, 8))
            _labels.append(lbl)
            return lbl

        def separator(pady=(16, 14)):
            sep = tk.Frame(body, bg=p["border"], height=1, bd=0, highlightthickness=0)
            sep.pack(fill="x", pady=pady)
            return sep

        _seps = []
        _separators_before = len(body.winfo_children())

        # --- Тема ---
        section(_t("theme"))
        theme_options = [
            ("dark", "🌙 " + _t("theme_dark_label")),
            ("light", "☀️ " + _t("theme_light_label")),
            ("system", "💻 " + _t("theme_system_label")),
        ]
        seg_theme = Segmented(body, theme_options, self.theme,
                              lambda v: apply_theme_setting(v), colors, height=42)
        seg_theme.pack(fill="x", padx=2)
        _seps.append(separator())

        # --- Язык ---
        section(_t("lang"))
        lang_options = [("ru", _t("lang_ru")), ("en", _t("lang_en"))]
        seg_lang = Segmented(body, lang_options, self.lang,
                             lambda v: apply_lang_setting(v), colors, height=42)
        seg_lang.pack(fill="x", padx=2)
        _seps.append(separator())

        # --- Кэш ---
        section(_t("cache_folder"))
        cache_card = Card(body, colors, radius=12, pad=1, fit=True)
        cache_card.pack(fill="x", padx=2, pady=(0, 8))
        cache_lbl = tk.Label(cache_card.inner, text=self.cache_dir, bg=p["card"],
                             fg=p["muted"], font=FONTS["small"], anchor="w",
                             justify="left", padx=14, pady=12, wraplength=380)
        cache_lbl.pack(fill="both", expand=True)
        _cards.append((cache_card, cache_lbl, "muted"))

        def choose_cache():
            d = filedialog.askdirectory(title=_t("choose_cache"),
                                        initialdir=self.cache_dir)
            if d:
                try:
                    os.makedirs(d, exist_ok=True)
                except Exception:
                    messagebox.showerror(APP_NAME, _t("create_folder_fail"),
                                         parent=win)
                    return
                self.cache_dir = d
                self.config["cache_dir"] = d
                _save_config(self.config)
                cache_lbl.configure(text=d)
                self._log(_t("cache_changed", d=d))

        def reset_cache():
            self.cache_dir = DEFAULT_CACHE
            self.config["cache_dir"] = DEFAULT_CACHE
            _save_config(self.config)
            cache_lbl.configure(text=DEFAULT_CACHE)
            self._log(_t("cache_reset"))

        btns_row = tk.Frame(body, bg=p["bg"])
        btns_row.pack(fill="x", padx=2)
        b1 = self._mk_button(btns_row, text=_t("choose_folder"), command=choose_cache,
                             style="secondary", padx=14, pady=7)
        b1.pack(side="left")
        b2 = self._mk_button(btns_row, text=_t("default"), command=reset_cache,
                             style="secondary", padx=14, pady=7)
        b2.pack(side="left", padx=(8, 0))
        _buttons.extend([b1, b2])
        _seps.append(separator())

        # --- Обновления ---
        section(_t("updates"))
        upd_info = tk.Label(body, text=_t("updates_current", ver=APP_VERSION),
                            bg=p["bg"], fg=p["muted"], font=FONTS["small"], anchor="w")
        upd_info.pack(fill="x", padx=2)

        upd_row = tk.Frame(body, bg=p["bg"])
        upd_row.pack(fill="x", padx=2, pady=(8, 0))

        upd_check = self._mk_button(upd_row, text=_t("check_updates"),
                                    style="secondary", padx=12, pady=6)
        upd_check.pack(side="left")

        upd_open = self._mk_button(upd_row, text=_t("updates_open"),
                                   style="ghost", padx=10, pady=6)
        upd_open.pack(side="right")
        upd_open.configure(state="disabled")

        upd_status = tk.Label(body, text="", bg=p["bg"], fg=p["muted"],
                              font=FONTS["small"], anchor="w", justify="left",
                              wraplength=380)
        upd_status.pack(fill="x", padx=2, pady=(6, 0))

        def do_check_updates():
            upd_check.configure(state="disabled")
            upd_open.configure(state="disabled")
            upd_status.configure(text=_t("updates_checking"), fg=p["muted"])

            result = {}

            def worker():
                try:
                    result["found"] = _find_update(APP_VERSION, _fetch_releases())
                except Exception as e:
                    result["err"] = e

            def apply_result():
                if not win.winfo_exists():
                    return
                upd_check.configure(state="normal")
                if result.get("err") is not None:
                    upd_status.configure(text=_t("updates_error"), fg=p["danger"])
                    return
                found = result.get("found")
                if not found:
                    upd_status.configure(text=_t("updates_none"), fg=p["success"])
                    return
                tag, html, _asset = found
                upd_status.configure(text=_t("updates_available", tag=tag),
                                     fg=p["success"])
                if html:
                    def open_release():
                        import webbrowser
                        webbrowser.open(html)
                    upd_open.configure(state="normal", command=open_release)

            def poll():
                if not win.winfo_exists():
                    return
                if "found" in result or "err" in result:
                    apply_result()
                else:
                    win.after(150, poll)

            threading.Thread(target=worker, daemon=True).start()
            win.after(150, poll)

        upd_check.configure(command=do_check_updates)
        _buttons.extend([upd_check, upd_open])
        _seps.append(separator())

        # --- О программе ---
        section(_t("about"))
        about_card = Card(body, colors, radius=12, pad=1, fit=True)
        about_card.pack(fill="x", padx=2)
        about_lbl = tk.Label(about_card.inner,
                             text=_t("about_text", app=APP_NAME, ver=APP_VERSION),
                             bg=p["card"], fg=p["fg"], font=FONTS["small"],
                             justify="left", anchor="nw", padx=14, pady=12,
                             wraplength=380)
        about_lbl.pack(fill="both", expand=True)
        _cards.append((about_card, about_lbl, "fg"))

        close_btn = self._mk_button(win, text=_t("close"), command=on_settings_close,
                                    style="primary", padx=28, pady=10)
        close_btn.pack(pady=(4, 16))

        def recolor_settings():
            p2 = colors()
            win.configure(bg=p2["bg"])
            body.configure(bg=p2["bg"])
            btns_row.configure(bg=p2["bg"])
            for lbl in _labels:
                lbl.configure(bg=p2["bg"], fg=p2["fg"])
            upd_info.configure(bg=p2["bg"], fg=p2["muted"])
            upd_status.configure(bg=p2["bg"])
            upd_row.configure(bg=p2["bg"])
            for sep in _seps:
                sep.configure(bg=p2["border"])
            for card, lbl, fgkey in _cards:
                card.recolor()
                lbl.configure(bg=p2["card"], fg=p2[fgkey])
            for b in _buttons:
                self._style_button(b, hover=False)
            self._style_button(close_btn, hover=False)
            seg_theme.redraw()
            seg_lang.redraw()

        def adapt_wrap(event):
            try:
                w = event.width - 90
                if w > 100:
                    cache_lbl.configure(wraplength=w)
                    about_lbl.configure(wraplength=w)
                    upd_status.configure(wraplength=w)
            except Exception:
                pass

        win.bind("<Configure>", adapt_wrap)

        def apply_theme_setting(new_theme):
            if new_theme == self.theme:
                return
            self.theme = new_theme
            self.config["theme"] = new_theme
            _save_config(self.config)
            self.theme_btn.configure(text=self._theme_btn_label())
            self._apply_theme()
            recolor_settings()

        def apply_lang_setting(new_lang):
            if new_lang == self.lang:
                return
            self.lang = new_lang
            self.config["lang"] = new_lang
            _save_config(self.config)
            _set_lang(new_lang)
            # перестраиваем главное окно под новый язык (дочерние окна не трогаем)
            try:
                for w in list(self.winfo_children()):
                    if isinstance(w, tk.Toplevel):
                        continue
                    w.destroy()
            except Exception:
                pass
            self._descriptions = _build_descriptions()
            self._build_ui()
            self._apply_theme()
            self.refresh_list()

        # если новое содержимое выше окна — подрастаем и остаёмся по центру
        def fit_height(tries=0):
            try:
                if not win.winfo_exists():
                    return
                if not win.winfo_ismapped():
                    if tries < 15:
                        win.after(80, lambda: fit_height(tries + 1))
                    return
                need_h = max(win.winfo_reqheight(), h)
                if abs(need_h - win.winfo_height()) > 4:
                    win.geometry(_center_geometry(win, win.winfo_width(), need_h))
                    if tries < 6:
                        win.after(120, lambda: fit_height(tries + 1))
            except Exception:
                pass

        win.after(80, fit_height)

        win.after(80, fit_height)

        win.wait_window()

    def _theme_btn_label(self):
        return _t("theme_dark" if _resolve_theme(self.theme) == "dark" else "theme_light")

    def _make_download_icon(self, size, color):
        """Рисует белую стрелку вниз с подложкой (иконка 'скачать'/'установить')."""
        img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        from PIL import ImageDraw
        d = ImageDraw.Draw(img)
        s = size
        cx = s * 0.5
        d.rounded_rectangle([cx - s * 0.06, s * 0.16, cx + s * 0.06, s * 0.52],
                            radius=s * 0.08, fill=color)
        d.polygon([(cx - s * 0.22, s * 0.48), (cx + s * 0.22, s * 0.48),
                   (cx, s * 0.72)], fill=color)
        d.rounded_rectangle([cx - s * 0.32, s * 0.70, cx + s * 0.32, s * 0.80],
                            radius=s * 0.05, fill=color)
        return ImageTk.PhotoImage(img)

    def set_all(self, value):
        if not self.rows:
            return
        if value:
            self.selected = {r[0] for r in self.rows}
        else:
            self.selected = set()
        self._refresh_colors()
        self.sel_badge.set_text(_t("select_count", n=len(self.selected)))

    def clear_cache(self):
        if not os.path.isdir(self.cache_dir):
            self._set_status(_t("cache_clear_empty"))
            return
        try:
            entries = os.listdir(self.cache_dir)
            if not entries:
                self._set_status(_t("cache_clear_empty"))
                return
            ok = messagebox.askyesno(
                APP_NAME,
                _t("cache_clear_ask", dir=self.cache_dir, n=len(entries))
            )
            if not ok:
                return
            shutil.rmtree(self.cache_dir, ignore_errors=True)
            os.makedirs(self.cache_dir, exist_ok=True)
            self._set_status(_t("cache_cleared"))
            self._log(_t("cache_cleared") + f": {self.cache_dir}")
            self._reset_sizes_and_status()
        except Exception as e:
            self._set_status(_t("cache_read_fail", e=e))

    def _clear_cache_silent(self):
        try:
            shutil.rmtree(self.cache_dir, ignore_errors=True)
            os.makedirs(self.cache_dir, exist_ok=True)
            self._log(_t("cache_del_after"))
            self._reset_sizes_and_status()
        except Exception as e:
            self._log(_t("cache_clear_fail", e=e))

    def _reset_sizes_and_status(self):
        """После изменения кэша пересчитываем размеры и статусы в таблице."""
        for row in self.rows:
            name = row[0]
            sz = _size_for_row(row, self.cache_dir)
            # локально известный размер берём заново; удалённые оставляем как были
            if sz is not None:
                self._sizes[name] = sz
        for idx in range(len(self.rows)):
            self._write_row(idx)

    def _refresh_colors(self):
        # обновляем текст каждой строки (галочка/размер/статус) с учётом выбора
        for idx in range(len(self.rows)):
            self._write_row(idx)

    def _resolve_url(self, name, fallback):
        """Актуальная ссылка на установщик: кэш 6 часов, иначе — запасная."""
        entry = _DYNAMIC_SOURCES.get(name)
        if not entry:
            return fallback
        cache = self.config.setdefault("resolved", {})
        item = cache.get(name) or {}
        now = time.time()
        try:
            fresh = item.get("url") and (now - float(item.get("ts") or 0) < RESOLVE_TTL)
        except Exception:
            fresh = False
        if fresh:
            return item["url"]
        try:
            if entry[0] == "github":
                url = _latest_github_asset(entry[1], entry[2])
            else:
                url = _latest_nvidia_url(entry[1])
            if url:
                cache[name] = {"url": url, "ts": now}
                _save_config(self.config)
                return url
        except Exception:
            pass
        return item.get("url") or fallback

    def run_selected(self):
        if not self.selected:
            messagebox.showinfo(APP_NAME, _t("none_selected"))
            return
        if self.running:
            messagebox.showwarning(APP_NAME, _t("busy"))
            return

        confirm = messagebox.askyesno(
            APP_NAME,
            _t("confirm_run", n=len(self.selected))
        )
        if not confirm:
            return

        self.running = True
        self.install_btn.configure(state="disabled")
        self._progress_show(0)

        items = [r for r in self.rows if r[0] in self.selected]
        total = len(items)

        def bg_worker():
            try:
                for i, (name, ref, filename, mode, _src, _site) in enumerate(items):
                    self.after(0, self._log, _t("log_start", i=i + 1, total=total, name=name))
                    base = i / total * 100
                    span = 100 / total
                    s_args = None
                    if getattr(self, "silent_var", None) and self.silent_var.get():
                        s_args = SILENT_ARGS.get(name) or None
                    if mode == "download":
                        src_path = resource_path(filename)
                        os.makedirs(_DOWNLOADS_DIR, exist_ok=True)
                        dest = os.path.join(_DOWNLOADS_DIR, filename)
                        self.after(0, self._set_status, _t("log_copying", name=name, i=i + 1, total=total))
                        shutil.copy2(src_path, dest)
                        self.after(0, self._log, _t("log_copied_dl", dest=dest))
                        self.after(0, self._refresh_downloaded, (name, dest))
                        self.after(0, self._progress_set, base + span)
                        continue

                    if mode == "local_install":
                        src_path = resource_path(filename)
                        self.after(0, self._set_status,
                                   _t("status_start_local", name=name, i=i + 1, total=total))
                        self.after(0, self._log, _t("log_installer", path=src_path))
                        if s_args:
                            rc = run_elevated(src_path, args=s_args, wait=True)
                            if rc not in (0, None):
                                self.after(0, self._log, _t("log_silent_fallback", name=name))
                                run_elevated(src_path)
                        else:
                            run_elevated(src_path)
                        self.after(0, self._progress_set, base + span)
                        continue

                    self.after(0, self._set_status, _t("status_downloading", name=name, i=i + 1, total=total))

                    def make_progress(idx, name, self, base, span):
                        def cb(fraction):
                            self.after(0, self._set_status,
                                       _t("status_download_pct", name=name,
                                          pct=f"{idx + fraction:.0%}"))
                            self.after(0, self._progress_set, base + span * fraction)
                        return cb

                    ref = self._resolve_url(name, ref)
                    path = download(ref, self.cache_dir, filename,
                                    progress=make_progress(i, name, self, base, span))
                    self.after(0, self._log, _t("log_downloaded", file=os.path.basename(path)))
                    self.after(0, self._refresh_downloaded, (name, path))
                    self.after(0, self._set_status, _t("status_start_install", name=name))
                    if s_args:
                        rc = run_elevated(path, args=s_args, wait=True)
                        if rc not in (0, None):
                            self.after(0, self._log, _t("log_silent_fallback", name=name))
                            run_elevated(path)
                    else:
                        run_elevated(path)
                    self.after(0, self._progress_set, base + span)
            except Exception as e:
                self.after(0, self._log, _t("log_error", e=e))
            finally:
                if self.auto_clear_var.get():
                    self._clear_cache_silent()
                self.after(0, self._set_status, _t("ready"))
                self.after(0, self._log, _t("log_done_all"))
                self.running = False
                self.after(0, lambda: self.install_btn.configure(state="normal"))
                self.after(900, self._progress_hide)

        threading.Thread(target=bg_worker, daemon=True).start()

    def _progress_show(self, value=0):
        try:
            self.progress.configure(value=value)
            if not self._progress_visible:
                # вставляем перед журналом, если он показан; иначе — в конец
                if self.log_wrap.winfo_manager():
                    self.progress.pack(fill="x", padx=18, pady=(0, 10),
                                       before=self.log_wrap)
                else:
                    self.progress.pack(fill="x", padx=18, pady=(0, 10))
                self._progress_visible = True
        except Exception:
            pass

    def _progress_set(self, value):
        try:
            self.progress.configure(value=max(0, min(100, value)))
        except Exception:
            pass

    def _progress_hide(self):
        try:
            if self._progress_visible:
                self.progress.pack_forget()
                self._progress_visible = False
            self.progress.configure(value=0)
        except Exception:
            pass


if __name__ == "__main__":
    app = InstallCenter()
    app.mainloop()
