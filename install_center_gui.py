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
import urllib.request as urllib
from urllib.error import HTTPError
import tkinter as tk
from tkinter import ttk, messagebox, filedialog, simpledialog, font as tkfont
from PIL import Image, ImageTk

APP_NAME = "Install Center"
APP_VERSION = "1.1.1-beta"
FROZEN = bool(getattr(sys, "frozen", False))

BASE_DIR = os.path.dirname(sys.executable) if FROZEN else os.path.dirname(os.path.abspath(__file__))
CACHE_DIR = os.path.join(BASE_DIR, "cache")

_MEIPASS = getattr(sys, "_MEIPASS", None)
ICON_DIR = _MEIPASS if (FROZEN and _MEIPASS) else BASE_DIR
ICON_ICO = os.path.join(ICON_DIR, "app.ico")
ICON64 = os.path.join(ICON_DIR, "icon64.png")
SETTINGS_ICON = os.path.join(ICON_DIR, "settings_icon.png")

THEMES = {
    "dark": {
        "bg": "#0f1420",
        "panel": "#171d2e",
        "card": "#1e2538",
        "fg": "#e8ecf4",
        "muted": "#98a1b3",
        "border": "#2a3350",
        "accent": "#3b82f6",
        "accent_hover": "#2563eb",
        "accent_fg": "#ffffff",
        "sel_bg": "#1d4ed8",
        "log_bg": "#141a2a",
        "track": "#2a3350",
        "hover": "#2a3350",
    },
    "light": {
        "bg": "#f1f4f9",
        "panel": "#ffffff",
        "card": "#ffffff",
        "fg": "#1f2733",
        "muted": "#6b7280",
        "border": "#d9e0ea",
        "accent": "#2563eb",
        "accent_hover": "#1d4ed8",
        "accent_fg": "#ffffff",
        "sel_bg": "#bfdbfe",
        "log_bg": "#f7f9fc",
        "track": "#d9e0ea",
        "hover": "#d9e0ea",
    },
}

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
    ("Google Chrome", "ChromeSetup.exe", "ChromeSetup.exe", "local_install", "google.com/chrome", "https://www.google.com/chrome"),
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

CONFIG_FILE = os.path.join(BASE_DIR, "config.json")
DEFAULT_CACHE = os.path.join(BASE_DIR, "cache")


def _load_config():
    """Загружает настройки из config.json рядом с exe (или возвращает значения по умолчанию)."""
    defaults = {"theme": "dark", "cache_dir": DEFAULT_CACHE, "geometry": "", "settings_geometry": "", "help_geometry": ""}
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


def run_elevated(path, workdir=None):
    """Запускает установщик от имени администратора (UAC) и возвращает управление сразу.

    Не ждём завершения установки (-Wait убран): иначе кнопка «Скачать» остаётся
    заблокированной, пока открыт установщик/UAC-диалог.
    """
    ps = "C:\\Windows\\System32\\WindowsPowerShell\\v1.0\\powershell.exe"
    extra = ""
    if workdir:
        extra = " -WorkingDirectory {0}".format(_ps_quote(workdir))

    args = [
        "-NoProfile", "-WindowStyle", "Hidden", "-NonInteractive",
        "-ExecutionPolicy", "Bypass", "-Command",
        "Start-Process -FilePath {0}{1} -Verb RunAs".format(_ps_quote(path), extra),
    ]

    creationflags = 0x08000000 if os.name == "nt" else 0  # CREATE_NO_WINDOW
    subprocess.Popen([ps] + args, creationflags=creationflags)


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
    """Возвращает словарь: имя программы -> краткое описание (для тултипа)."""
    return {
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
    }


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
        self.title(APP_NAME)
        self.minsize(680, 500)
        saved_geom = self.config.get("geometry") or "820x640"
        # применяем сохранённый размер окна (если корректный формат WxH+X+Y)
        if _valid_geometry(saved_geom):
            self.geometry(saved_geom)
        else:
            self.geometry("820x640")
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

        self._build_ui()
        self._apply_theme()
        self.refresh_list()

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
        self.title_lbl.configure(bg=p["panel"], fg=p["fg"])
        self.subtitle_lbl.configure(bg=p["panel"], fg=p["muted"])
        self.accent_bar.configure(bg=p["accent"])
        if self._logo_label is not None:
            self._logo_label.configure(bg=p["panel"])
        self.theme_btn.configure(
            bg=p["card"], fg=p["fg"], activebackground=p["sel_bg"],
            activeforeground=p["fg"], highlightthickness=1,
            highlightbackground=p["border"],
        )
        for hb in (self.settings_btn, self.help_btn):
            try:
                hb.configure(
                    bg=p["card"], fg=p["fg"], activebackground=p["sel_bg"],
                    activeforeground=p["fg"], highlightthickness=1,
                    highlightbackground=p["border"],
                )
            except Exception:
                pass
        self.actions.configure(bg=p["bg"])
        self.sel_label.configure(bg=p["bg"], fg=p["fg"])
        self.clear_btn.configure(
            bg=p["card"], fg=p["fg"], activebackground=p["sel_bg"],
            activeforeground=p["fg"], highlightthickness=1,
            highlightbackground=p["border"],
        )
        self.auto_clear_chk.configure(
            bg=p["bg"], fg=p["fg"], activebackground=p["card"],
            activeforeground=p["fg"], selectcolor=p["card"],
            highlightbackground=p["bg"],
        )
        for child in self.actions.winfo_children():
            if isinstance(child, tk.Button):
                child.configure(
                    bg=p["card"], fg=p["fg"], activebackground=p["sel_bg"],
                    activeforeground=p["fg"], highlightthickness=1,
                    highlightbackground=p["border"],
                )
        self.list_header.configure(bg=p["bg"], fg=p["muted"])
        self.list_container.configure(bg=p["bg"])
        style = ttk.Style(self)
        style.configure("App.Treeview",
                        background=p["card"], foreground=p["fg"],
                        fieldbackground=p["card"], borderwidth=0,
                        rowheight=34, font=("Segoe UI", 10))
        style.map("App.Treeview",
                  background=[("selected", p["sel_bg"])],
                  foreground=[("selected", p["fg"])])
        style.configure("App.Treeview.Heading",
                        background=p["card"], foreground=p["muted"],
                        borderwidth=0, font=("Segoe UI", 9, "bold"))
        style.map("App.Treeview.Heading",
                  background=[("active", p["bg"])])
        style.configure("App.Vertical.TScrollbar", background=p["card"])
        try:
            self.tree.configure(style="App.Treeview")
            self.vsb.configure(style="App.Vertical.TScrollbar")
        except Exception:
            pass
        self.install_btn.configure(
            bg=p["accent"], fg=p["accent_fg"], activebackground=p["accent_hover"],
            activeforeground=p["accent_fg"],
        )
        self.source_card.configure(bg=p["card"])
        self.source_lbl.configure(bg=p["card"], fg=p["muted"])
        self.source_btn.configure(
            bg=p["card"], fg=p["accent"], activebackground=p["sel_bg"],
            activeforeground=p["fg"], highlightthickness=1,
            highlightbackground=p["border"],
        )
        self.log.configure(
            bg=p["log_bg"], fg=p["fg"], insertbackground=p["fg"],
            highlightbackground=p["border"], highlightcolor=p["border"],
        )
        self.status_lbl.configure(bg=p["bg"], fg=p["muted"])
        self._refresh_colors()

    def _build_ui(self):
        style = ttk.Style(self)
        try:
            style.theme_use("clam")
        except Exception:
            pass

        self.header = tk.Frame(self, height=60, bd=0, highlightthickness=0)
        self.header.pack(fill="x")
        self.header.pack_propagate(False)

        self._logo_img = None
        self._logo_label = None
        if os.path.exists(ICON64):
            try:
                img = Image.open(ICON64).resize((38, 38), Image.LANCZOS)
                self._logo_img = ImageTk.PhotoImage(img)
                self._logo_label = tk.Label(self.header, image=self._logo_img,
                                            bg=self.C("panel"), bd=0)
                self._logo_label.pack(side="left", padx=(16, 8))
            except Exception:
                self._logo_img = None

        titlebox = tk.Frame(self.header, bg=self.C("panel"), bd=0)
        titlebox.pack(side="left", pady=8)

        self.title_lbl = tk.Label(titlebox, text=APP_NAME,
                                  font=("Segoe UI", 15, "bold"),
                                  bg=self.C("panel"), anchor="w")
        self.title_lbl.pack(fill="x")

        self.subtitle_lbl = tk.Label(titlebox, text="Программы напрямую с официальных сайтов",
                                     font=("Segoe UI", 9),
                                     bg=self.C("panel"), anchor="w")
        self.subtitle_lbl.pack(fill="x")

        self.theme_btn = tk.Button(self.header, text="🌙 Тёмная", command=self.toggle_theme,
                                   font=("Segoe UI", 9), relief="flat", cursor="hand2",
                                   padx=10, pady=4)
        self.theme_btn.pack(side="right", padx=14)

        self._settings_icon_img = None
        if os.path.exists(SETTINGS_ICON):
            try:
                sicon = Image.open(SETTINGS_ICON).resize((18, 18), Image.LANCZOS)
                self._settings_icon_img = ImageTk.PhotoImage(sicon)
            except Exception:
                self._settings_icon_img = None
        self.settings_btn = tk.Button(self.header, text=" Настройки", command=self.open_settings,
                                      font=("Segoe UI", 9), relief="flat", cursor="hand2",
                                      padx=10, pady=4)
        if self._settings_icon_img is not None:
            try:
                self.settings_btn.configure(image=self._settings_icon_img, compound="left")
            except Exception:
                pass
        self.settings_btn.pack(side="right")

        # --- Кнопка «Справка» ---
        self.help_btn = tk.Button(self.header, text="❓ Справка", command=self.open_help,
                                  font=("Segoe UI", 9), relief="flat", cursor="hand2",
                                  padx=10, pady=4)
        self.help_btn.pack(side="right", padx=(0, 8))

        # иконка окна настроек (шестерёнка) в заголовке Toplevel
        self._settings_title_icon = None
        if os.path.exists(SETTINGS_ICON):
            try:
                ticon = Image.open(SETTINGS_ICON).resize((16, 16), Image.LANCZOS)
                self._settings_title_icon = ImageTk.PhotoImage(ticon)
            except Exception:
                self._settings_title_icon = None

        self.accent_bar = tk.Frame(self, height=3, bd=0, highlightthickness=0)
        self.accent_bar.pack(fill="x")

        self.actions = tk.Frame(self, bd=0)
        self.actions.pack(fill="x", padx=16, pady=(10, 6))

        self.sel_label = tk.Label(self.actions, text="Выбрано: 0",
                                  font=("Segoe UI", 10, "bold"))
        self.sel_label.pack(side="left")

        for txt, cmd in (("Выбрать все", lambda: self.set_all(True)),
                         ("Снять все", lambda: self.set_all(False))):
            tk.Button(self.actions, text=txt, command=cmd,
                      font=("Segoe UI", 9), relief="flat", cursor="hand2",
                      padx=12, pady=5).pack(side="right", padx=4)

        self.clear_btn = tk.Button(self.actions, text="🗑 Очистить кэш",
                                   command=self.clear_cache,
                                   font=("Segoe UI", 9), relief="flat", cursor="hand2",
                                   padx=10, pady=5)
        self.clear_btn.pack(side="right", padx=4)

        self.auto_clear_var = tk.BooleanVar(value=False)
        self.auto_clear_chk = tk.Checkbutton(
            self.actions, text="Удалять после установки", variable=self.auto_clear_var,
            font=("Segoe UI", 9), relief="flat", cursor="hand2",
            onvalue=True, offvalue=False, bd=0, highlightthickness=0,
            activebackground=self.C("card"),
        )
        self.auto_clear_chk.pack(side="right", padx=(0, 8))

        self.list_header = tk.Label(self, text="ДОСТУПНЫЕ ПРОГРАММЫ",
                                    font=("Segoe UI", 9, "bold"),
                                    anchor="w", padx=18)
        self.list_header.pack(fill="x")

        self.list_container = tk.Frame(self, bd=0)
        self.list_container.pack(fill="both", expand=True, padx=16, pady=(4, 8))

        # --- Таблица (Treeview) с колонками: Программа, Размер, Статус ---
        self.tree = ttk.Treeview(
            self.list_container,
            columns=("name", "size", "status"),
            show="headings",
            selectmode="none",
        )
        self.tree.heading("name", text="Программа")
        self.tree.heading("size", text="Размер")
        self.tree.heading("status", text="Статус")
        self.tree.column("name", width=330, anchor="w")
        self.tree.column("size", width=110, anchor="center")
        self.tree.column("status", width=210, anchor="w")

        self.vsb = ttk.Scrollbar(self.list_container, orient="vertical",
                                 command=self.tree.yview)
        self.tree.configure(yscrollcommand=self.vsb.set)
        self.tree.pack(side="left", fill="both", expand=True)
        self.vsb.pack(side="right", fill="y")

        self.tree.bind("<Button-1>", self._toggle_from_click)
        self.tree.bind("<Motion>", self._on_hover)
        self.tree.bind("<Leave>", self._on_leave_all)

        self.source_card = tk.Frame(self, bd=0)
        self.source_card.pack(fill="x", padx=16, pady=(0, 4))

        self.source_lbl = tk.Label(
            self.source_card, text="Выберите программу, чтобы увидеть источник или действие.",
            font=("Segoe UI", 9), justify="left", anchor="w", wraplength=680,
        )
        self.source_lbl.pack(side="left", fill="x", expand=True, padx=(10, 6), pady=6)

        self.source_btn = tk.Button(self.source_card, text="Открыть сайт ↗",
                                    command=self.open_source,
                                    font=("Segoe UI", 9), relief="flat", cursor="hand2",
                                    padx=10, pady=4)
        self.source_btn.pack(side="right", padx=10)

        self._current_source_url = None
        self.install_icon = None
        try:
            self.install_icon = self._make_download_icon(24, self.C("accent_fg"))
        except Exception:
            self.install_icon = None

        self.install_btn = tk.Button(
            self, text="  Скачать и установить выбранное", command=self.run_selected,
            font=("Segoe UI", 12, "bold"), relief="flat", cursor="hand2",
            pady=12, compound="left",
        )
        if self.install_icon is not None:
            try:
                self.install_btn.configure(image=self.install_icon)
            except Exception:
                pass
        self.install_btn.pack(fill="x", padx=16, pady=(4, 8))

        self.log = tk.Text(self, height=6, state="disabled", relief="flat",
                           font=("Consolas", 9), padx=10, pady=6)
        self.log.pack(fill="both", expand=False, padx=16, pady=(0, 4))

        self.status_lbl = tk.Label(self, text="Готово.", font=("Segoe UI", 9),
                                   anchor="w", padx=16, pady=4)
        self.status_lbl.pack(fill="x", side="bottom")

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
        self.theme_btn.configure(text="🌙 Тёмная" if self.theme == "light" else "☀️ Светлая")
        self._apply_theme()

    def refresh_list(self):
        self._clear_tree()
        if not self.rows:
            self.status_lbl.configure(text="Список пуст.")
            return

        # вычисляем известные размеры для всех
        for row in self.rows:
            name = row[0]
            sz = _size_for_row(row, self.cache_dir)
            self._sizes[name] = sz if sz is not None else self._sizes.get(name)
        # заполняем таблицу
        self._rebuild_rows()
        self.status_lbl.configure(text=f"Доступно программ: {len(self.rows)}")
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
            self.tree.item(str(idx), values=(caption, size, status))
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
                    parts.append("В наличии")
            except Exception:
                pass
        elif filename and os.path.isfile(os.path.join(self.cache_dir, filename)):
            parts.append("✓ Скачан")
        else:
            parts.append("—")
        # --- признак установленности на ПК ---
        inst = self._is_program_installed(name)
        if inst is not None:
            parts.append("Установлено" if inst else "Не установлено")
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
        for row in self.rows:
            name, ref, filename, mode, _src, _site = row
            if mode == "install" and isinstance(ref, str) and ref.startswith("http"):
                if not self._sizes.get(name):
                    targets.append((name, ref))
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
        lines.append(f"Размер: {size}")
        if mode == "download":
            lines.append("Действие: копирование в «Загрузки»")
        elif mode == "local_install":
            lines.append("Действие: встроенный установщик")
        else:
            lines.append("Действие: скачивание и установка")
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
        self.sel_label.configure(text=f"Выбрано: {len(self.selected)}")
        self._update_source((name, ref, src, mode, site))

    def _update_source(self, row):
        if not row:
            self.source_lbl.configure(text="Выберите программу, чтобы увидеть источник или действие.")
            self.source_btn.configure(state="disabled")
            self._current_source_url = None
            return
        name, ref, src, mode, site = row
        if mode == "download":
            self._current_source_url = None
            self.source_lbl.configure(text=f"{name} · {src}\nПри установке файл будет скопирован в папку «Загрузки».")
            self.source_btn.configure(state="disabled")
            return
        if mode == "local_install":
            self._current_source_url = None
            self.source_lbl.configure(text=f"{name}\nВстроенный установщик запускается из программы.")
            self.source_btn.configure(state="disabled")
            return
        self._current_source_url = site
        self.source_lbl.configure(text=f"Источник: {name}\nОфициальный сайт: {site}")
        self.source_btn.configure(state="normal")

    def open_source(self):
        if not self._current_source_url:
            return
        try:
            import webbrowser
            webbrowser.open(self._current_source_url)
        except Exception as e:
            self._log(f"Не удалось открыть сайт: {e}")

    # ---------- Справка ----------
    def open_help(self):
        """Открывает окно справки с полезной информацией."""
        win = tk.Toplevel(self)
        win.title("Справка — " + APP_NAME)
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
        saved = self.config.get("help_geometry")
        if _valid_geometry(saved):
            win.geometry(saved)
        else:
            win.geometry("520x540")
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
        body.pack(fill="both", expand=True, padx=20, pady=(16, 8))

        tk.Label(body, text="Справка", font=("Segoe UI", 14, "bold"),
                 bg=p["bg"], fg=p["fg"]).pack(anchor="w", pady=(0, 8))

        help_text = (
            "Install Center скачивает программы напрямую с их официальных веб-сайтов.\n"
            "Для некоторых сервисов может потребоваться доступ к зарубежным серверам.\n\n"
            "⚠️  Для загрузки Telegram и Discord может потребоваться "
            "подключение к VPN — эти сервисы могут быть недоступны напрямую из вашего региона.\n\n"
            "Если скачивание не начинается, проверьте:\n"
            "• подключение к интернету;\n"
            "• работу VPN (при необходимости);\n"
            "• настройки антивируса и файрвола.\n"
        )
        help_lbl = tk.Label(body, text=help_text, bg=p["card"], fg=p["fg"],
                            font=("Segoe UI", 10), justify="left", anchor="nw",
                            wraplength=460, padx=14, pady=12)
        help_lbl.pack(fill="both", expand=True)

        def adapt_wrap(event):
            try:
                w = event.width - 40
                if w > 80:
                    help_lbl.configure(wraplength=w)
            except Exception:
                pass

        win.bind("<Configure>", adapt_wrap)

        tk.Button(body, text="Закрыть", command=on_help_close,
                  font=("Segoe UI", 10, "bold"), relief="flat", cursor="hand2",
                  bg=p["accent"], fg=p["accent_fg"], activebackground=p["accent_hover"],
                  activeforeground=p["accent_fg"]).pack(pady=(14, 4))

        win.wait_window()

    # ---------- Настройки ----------
    def open_settings(self):
        """Открывает окно настроек с разделами: Тема, Кэш, О программе."""
        win = tk.Toplevel(self)
        win.title("Настройки — " + APP_NAME)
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
        # окно настроек можно растягивать; применяем/сохраняем его геометрию
        win.minsize(430, 420)
        saved = self.config.get("settings_geometry")
        if _valid_geometry(saved):
            win.geometry(saved)
        else:
            win.geometry("480x520")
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

        # --- Адаптивный каркас: единственная колонка, растягивающаяся ---
        body = tk.Frame(win, bg=p["bg"])
        body.pack(fill="both", expand=True, padx=16, pady=(14, 8))
        body.rowconfigure(0, weight=0)   # Тема
        body.rowconfigure(1, weight=0)   # разделитель
        body.rowconfigure(2, weight=0)   # Заголовок Кэш
        body.rowconfigure(3, weight=0)   # cache_lbl
        body.rowconfigure(4, weight=0)   # кнопки кэша
        body.rowconfigure(5, weight=0)   # разделитель
        body.rowconfigure(6, weight=0)   # Заголовок О программе
        body.rowconfigure(7, weight=1)   # about_lbl (растёт)
        body.rowconfigure(8, weight=0)   # Закрыть
        body.columnconfigure(0, weight=1)

        # --- Тема ---
        theme_box = tk.Frame(body, bg=p["bg"])
        theme_box.grid(row=0, column=0, sticky="ew")
        theme_box.columnconfigure(0, weight=0)
        theme_box.columnconfigure(1, weight=1)
        tk.Label(theme_box, text="Тема", font=("Segoe UI", 12, "bold"),
                 bg=p["bg"], fg=p["fg"]).grid(row=0, column=0, sticky="w", padx=(2, 14))
        theme_var = tk.StringVar(value=self.theme)
        radios = tk.Frame(theme_box, bg=p["bg"])
        radios.grid(row=0, column=1, sticky="w")
        for val, label in (("dark", "Тёмная"), ("light", "Светлая"), ("system", "Как в системе")):
            tk.Radiobutton(radios, text=label, variable=theme_var, value=val,
                           bg=p["bg"], fg=p["fg"], selectcolor=p["card"],
                           activebackground=p["bg"], activeforeground=p["fg"],
                           font=("Segoe UI", 10)).pack(side="left", padx=(0, 12))

        tk.Frame(body, bg=p["border"], height=1).grid(
            row=1, column=0, sticky="ew", pady=(10, 4))

        # --- Кэш ---
        tk.Label(body, text="Папка кэша (установщики)", font=("Segoe UI", 12, "bold"),
                 bg=p["bg"], fg=p["fg"]).grid(row=2, column=0, sticky="w", padx=2, pady=(6, 2))
        cache_lbl = tk.Label(body, text=self.cache_dir, bg=p["card"], fg=p["fg"],
                             font=("Segoe UI", 9), anchor="w", justify="left",
                             wraplength=400)
        cache_lbl.grid(row=3, column=0, sticky="ew", pady=2)

        def choose_cache():
            d = filedialog.askdirectory(title="Выберите папку для кэша",
                                        initialdir=self.cache_dir)
            if d:
                try:
                    os.makedirs(d, exist_ok=True)
                except Exception:
                    messagebox.showerror(APP_NAME, "Не удалось создать папку.",
                                         parent=win)
                    return
                self.cache_dir = d
                self.config["cache_dir"] = d
                _save_config(self.config)
                cache_lbl.configure(text=d)
                self._log(f"Папка кэша изменена: {d}")

        def reset_cache():
            self.cache_dir = DEFAULT_CACHE
            self.config["cache_dir"] = DEFAULT_CACHE
            _save_config(self.config)
            cache_lbl.configure(text=DEFAULT_CACHE)
            self._log("Папка кэша сброшена.")

        btns_cache = tk.Frame(body, bg=p["bg"])
        btns_cache.grid(row=4, column=0, sticky="w", pady=(4, 2))
        tk.Button(btns_cache, text="Выбрать папку…", command=choose_cache,
                  font=("Segoe UI", 9), relief="flat", cursor="hand2",
                  bg=p["card"], fg=p["fg"], activebackground=p["sel_bg"],
                  activeforeground=p["fg"]).pack(side="left", padx=(0, 6))
        tk.Button(btns_cache, text="По умолчанию", command=reset_cache,
                  font=("Segoe UI", 9), relief="flat", cursor="hand2",
                  bg=p["card"], fg=p["fg"], activebackground=p["sel_bg"],
                  activeforeground=p["fg"]).pack(side="left")

        tk.Frame(body, bg=p["border"], height=1).grid(
            row=5, column=0, sticky="ew", pady=(8, 4))

        # --- О программе ---
        tk.Label(body, text="О программе", font=("Segoe UI", 12, "bold"),
                 bg=p["bg"], fg=p["fg"]).grid(row=6, column=0, sticky="w", padx=2, pady=(6, 2))
        about_text = (
            f"{APP_NAME} {APP_VERSION}\n\n"
            "Загрузка и установка популярных программ\n"
            "напрямую с их официальных сайтов.\n\n"
            "Приложение собирается в автономный exe\n"
            "и не требует установки Python на целевой ПК."
        )
        about_lbl = tk.Label(body, text=about_text, bg=p["card"], fg=p["fg"],
                             font=("Segoe UI", 9), justify="left", anchor="nw",
                             wraplength=400, padx=12, pady=10)
        about_lbl.grid(row=7, column=0, sticky="nsew")

        # адаптивный перенос текста под ширину окна
        def adapt_wrap(event):
            try:
                w = event.width - 32
                if w > 80:
                    cache_lbl.configure(wraplength=w)
                    about_lbl.configure(wraplength=w)
            except Exception:
                pass

        win.bind("<Configure>", adapt_wrap)

        tk.Button(body, text="Закрыть", command=on_settings_close,
                  font=("Segoe UI", 10, "bold"), relief="flat", cursor="hand2",
                  bg=p["accent"], fg=p["accent_fg"], activebackground=p["accent_hover"],
                  activeforeground=p["accent_fg"]).grid(row=8, column=0, pady=(14, 6))

        def apply_theme_setting():
            new_theme = theme_var.get()
            self.theme = new_theme
            self.config["theme"] = new_theme
            _save_config(self.config)
            self.theme_btn.configure(text=self._theme_btn_label())
            self._apply_theme()
            # обновляем цвета диалога рекурсивно
            cur2 = _resolve_theme(self.theme)
            p2 = THEMES[cur2]
            win.configure(bg=p2["bg"])

            def recolor(widget):
                try:
                    if isinstance(widget, tk.Label):
                        bold = widget.cget("font") == ("Segoe UI", 12, "bold")
                        widget.configure(bg=p2["card"] if not bold else p2["bg"],
                                         fg=p2["fg"])
                    elif isinstance(widget, tk.Frame) and widget is not win:
                        widget.configure(bg=p2["bg"])
                    elif isinstance(widget, tk.Radiobutton):
                        widget.configure(bg=p2["bg"], fg=p2["fg"], selectcolor=p2["card"])
                    elif isinstance(widget, tk.Button) and widget.cget("text") not in (
                            "Закрыть",):
                        widget.configure(bg=p2["card"], fg=p2["fg"],
                                         activebackground=p2["sel_bg"],
                                         activeforeground=p2["fg"])
                    if widget is not win:
                        for c in widget.winfo_children():
                            recolor(c)
                except Exception:
                    pass

            for c in win.winfo_children():
                recolor(c)

        theme_var.trace_add("write", lambda *a: apply_theme_setting())
        win.wait_window()

    def _theme_btn_label(self):
        return "🌙 Тёмная" if _resolve_theme(self.theme) == "dark" else "☀️ Светлая"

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
        self.sel_label.configure(text=f"Выбрано: {len(self.selected)}")

    def clear_cache(self):
        if not os.path.isdir(self.cache_dir):
            self._set_status("Кэш пуст — удалять нечего.")
            return
        try:
            entries = os.listdir(self.cache_dir)
            if not entries:
                self._set_status("Кэш пуст — удалять нечего.")
                return
            ok = messagebox.askyesno(
                APP_NAME,
                f"Удалить скачанные установщики из кэша?\n\nПапка: {self.cache_dir}\nФайлов: {len(entries)}"
            )
            if not ok:
                return
            shutil.rmtree(self.cache_dir, ignore_errors=True)
            os.makedirs(self.cache_dir, exist_ok=True)
            self._set_status("Кэш очищен.")
            self._log(f"Очищен кэш: {self.cache_dir}")
            self._reset_sizes_and_status()
        except Exception as e:
            self._set_status(f"Не удалось прочитать кэш: {e}")

    def _clear_cache_silent(self):
        try:
            shutil.rmtree(self.cache_dir, ignore_errors=True)
            os.makedirs(self.cache_dir, exist_ok=True)
            self._log("Кэш установщиков удалён после установки.")
            self._reset_sizes_and_status()
        except Exception as e:
            self._log(f"Не удалось очистить кэш: {e}")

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

    def run_selected(self):
        if not self.selected:
            messagebox.showinfo(APP_NAME, "Не выбрано ни одной программы.")
            return
        if self.running:
            messagebox.showwarning(APP_NAME, "Операция уже выполняется. Дождитесь завершения.")
            return

        confirm = messagebox.askyesno(
            APP_NAME,
            f"Скачать и установить {len(self.selected)} программ?\n\n"
            "Каждая будет скачана с официального сайта и запущена по очереди."
        )
        if not confirm:
            return

        self.running = True
        self.install_btn.configure(state="disabled")

        items = [r for r in self.rows if r[0] in self.selected]
        total = len(items)

        def bg_worker():
            try:
                for i, (name, ref, filename, mode, _src, _site) in enumerate(items):
                    self.after(0, self._log, f"=== [{i + 1}/{total}] {name} ===")
                    if mode == "download":
                        src_path = resource_path(filename)
                        os.makedirs(_DOWNLOADS_DIR, exist_ok=True)
                        dest = os.path.join(_DOWNLOADS_DIR, filename)
                        self.after(0, self._set_status, f"Копирование: {name} ({i + 1}/{total})")
                        shutil.copy2(src_path, dest)
                        self.after(0, self._log, f"Скопировано в Загрузки: {dest}")
                        self.after(0, self._refresh_downloaded, (name, dest))
                        continue

                    if mode == "local_install":
                        src_path = resource_path(filename)
                        self.after(0, self._set_status,
                                   f"Запуск установки (встроенный файл): {name} ({i + 1}/{total})")
                        self.after(0, self._log, f"Установщик: {src_path}")
                        run_elevated(src_path)
                        continue

                    self.after(0, self._set_status, f"Скачивание: {name} ({i + 1}/{total})")

                    def make_progress(idx, name, self):
                        def cb(fraction):
                            self.after(0, self._set_status,
                                       f"Скачивание: {name} ({idx + fraction:.0%})")
                        return cb

                    path = download(ref, self.cache_dir, filename,
                                    progress=make_progress(i, name, self))
                    self.after(0, self._log, f"Скачано: {os.path.basename(path)}")
                    self.after(0, self._refresh_downloaded, (name, path))
                    self.after(0, self._set_status, f"Запуск установки: {name}")
                    run_elevated(path)
            except Exception as e:
                self.after(0, self._log, f"Ошибка: {e}")
            finally:
                if self.auto_clear_var.get():
                    self._clear_cache_silent()
                self.after(0, self._set_status, "Готово.")
                self.after(0, self._log, "=== Все выбранные программы обработаны ===")
                self.running = False
                self.after(0, lambda: self.install_btn.configure(state="normal"))

        threading.Thread(target=bg_worker, daemon=True).start()


if __name__ == "__main__":
    app = InstallCenter()
    app.mainloop()