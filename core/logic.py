# -*- coding: utf-8 -*-
"""
Ядро логики Install Center: каталог программ, локализация, конфиг,
скачивание, установка, детект, обновления. Чистый Python — без UI/Tkinter.
Извлечено из install_center_gui.py.
"""
import io
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
from urllib.error import HTTPError
import urllib.request as urllib


APP_NAME = "Install Center"


APP_VERSION = "1.2"


APP_REPO = "serjio04/install-center"


RELEASES_API = "https://api.github.com/repos/%s/releases" % APP_REPO


RESOLVE_TTL = 6 * 3600


_DOWNLOADS_DIR = os.path.join(os.path.expanduser("~"), "Downloads")


def _sort_programs(items):
    def key(row):
        name = row[0]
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
    ("Rufus", "https://github.com/pbatard/rufus/releases/download/v4.16/rufus-4.16.exe", "rufus-4.16.exe", "install", "github.com/pbatard", "https://rufus.ie/ru/"),
    ("VLC Media Player", "https://download.videolan.org/pub/videolan/vlc/last/win64/vlc-3.0.24-win64.exe", "vlc-3.0.24-win64.exe", "install", "videolan.org", "https://www.videolan.org/vlc/"),
    ("LibreOffice", "https://download.documentfoundation.org/libreoffice/stable/26.8.3/win/x86_64/LibreOffice_26.8.3_Win_x86-64.msi", "LibreOffice_26.8.3_Win_x86-64.msi", "install", "libreoffice.org", "https://www.libreoffice.org/"),
    ("Яндекс Браузер", "https://browser.yandex.ru/download", "Yandex.exe", "install", "browser.yandex.ru", "https://browser.yandex.ru"),
    ("Яндекс Музыка", "https://desktop.app.music.yandex.net/stable/Yandex_Music_x64_5.130.1.exe", "Yandex_Music_x64_5.130.1.exe", "install", "music.yandex.ru", "https://music.yandex.ru"),
    ("NVIDIA App", "https://us.download.nvidia.com/nvapp/client/11.0.9.585/x64/NVIDIA_app_v11.0.9.585_x64.exe", "NVIDIA_app_v11.0.9.585_x64.exe", "install", "nvidia.com/nvidia-app", "https://www.nvidia.com/ru-ru/software/nvidia-app/"),
    ("Happ", "https://github.com/Happ-proxy/happ-desktop/releases/latest/download/setup-Happ.x64.exe", "setup-Happ.x64.exe", "install", "github.com/Happ-proxy", "https://github.com/Happ-proxy/happ-desktop"),
    ("Behringer 2902 Driver", "BEHRINGER_2902_X64_2.8.40.zip", "BEHRINGER_2902_X64_2.8.40.zip", "download", "behringer.com", "https://www.behringer.com"),
    ("OBS Studio", "https://cdn-fastly.obsproject.com/downloads/OBS-Studio-33.0.3-Windows-x64-Installer.exe", "OBS-Studio-33.0.3-Windows-x64-Installer.exe", "install", "obsproject.com", "https://obsproject.com"),
    ("ArtCraft", "https://github.com/storytold/craft-launcher/releases/download/v0.20.7/artcraft-launcher-0.20.7-windows-x64.msi", "artcraft-launcher-0.20.7-windows-x64.msi", "install", "github.com/storytold", "https://github.com/storytold/craft-launcher"),
    ("INCY", "https://github.com/INCY-DEV/incy-platforms/releases/latest/download/incy-windows-setup.exe", "incy-windows-setup.exe", "install", "github.com/INCY-DEV", "https://github.com/INCY-DEV/incy-platforms"),
])


SILENT_ARGS = {
    "Telegram": ["/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART"],
    "Google Chrome": ["/silent", "--do-not-launch-chrome"],
    "Visual Studio Code": ["/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART", "/MERGETASKS=!runcode"],
    "Discord": ["-s"],
    "Steam": ["/S"],
    "7-Zip": ["/S"],
    "qBittorrent": ["/S"],
    "Rufus": [],
    "VLC Media Player": ["/S"],
    "LibreOffice": ["/qn"],
    "Яндекс Браузер": ["--silent"],
    "Яндекс Музыка": ["/S"],
    "NVIDIA App": ["-s"],
    "Happ": ["/S"],
    "Behringer 2902 Driver": [],
    "OBS Studio": ["/S"],
    "ArtCraft": ["/qn"],
    "INCY": ["/S"],
}


_DYNAMIC_SOURCES = {
    "7-Zip": ("github", "ip7z/7zip", r"^7z\d+-x64\.exe$"),
    "qBittorrent": ("github", "qbittorrent/qBittorrent", r"^qbittorrent_[\d.]+_x64_setup\.exe$"),
    "OBS Studio": ("github", "obsproject/obs-studio", r"^OBS-Studio-[\d.]+-Windows-x64-Installer\.exe$"),
    "ArtCraft": ("github", "storytold/craft-launcher", r"^artcraft-launcher-[\d.]+-windows-x64\.msi$"),
    "Rufus": ("github", "pbatard/rufus", r"^rufus-[\d.]+\.exe$"),
    "VLC Media Player": ("vlc", "https://get.videolan.org/vlc/last/win64/", None),
    "LibreOffice": ("libreoffice", "https://download.documentfoundation.org/libreoffice/stable/", None),
    "NVIDIA App": ("nvidia", "https://www.nvidia.com/en-us/software/nvidia-app/", None),
    "Яндекс Музыка": ("yandex_music", "https://desktop.app.music.yandex.net/stable/latest.yml", None),
}


LANG_STR = {
    "ru": {
        "subtitle": "Программы напрямую с официальных сайтов",
        "theme_dark": "Тёмная тема",
        "theme_light": "Светлая тема",
        "settings": "Настройки",
        "help": "Справка",
        "search_placeholder": "Поиск программ…",
        "select_all": "Выбрать все",
        "deselect_all": "Снять все",
        "clear_cache": "Очистить кэш",
        "silent_install": "Тихая установка",
        "delete_after_install": "Удалять после установки",
        "available_header": "Доступные программы",
        "available_count": "Доступно программ: {n}",
        "found_count": "Найдено: {n} из {total}",
        "install_btn": "Скачать и установить",
        "install_count": "Скачать и установить · {n}",
        "cancel_btn": "Отменить",
        "installing": "Установка…",
        "cancelling": "Отмена…",
        "cancelled": "Отменено",
        "ready": "Готово",
        "phase_download": "Скачивание",
        "phase_check": "Проверка версии",
        "phase_install": "Установка",
        "phase_copy": "Копирование",
        "empty_title": "Ничего не найдено",
        "empty_hint": "Попробуйте изменить поисковый запрос",
        "reset_search": "Сбросить поиск",
        "empty_list": "Программы не найдены.",
        "log_title": "Журнал операций",
        "clear_log": "Очистить",
        "resize_log_hint": "Колесом мыши — изменить размер",
        "status_in_stock": "В наличии",
        "status_downloaded": "Скачан",
        "status_installed": "Установлено",
        "status_not_installed": "Не установлено",
        "checking": "Проверка…",
        "open_site": "Открыть сайт",
        "install_short": "Установить",
        "download_short": "В Загрузки",
        "tip_theme": "Переключить тему  (Ctrl+T)",
        "tip_settings": "Настройки  (Ctrl+,)",
        "tip_help": "Справка  (F1)",
        "tip_refresh": "Обновить размеры  (F5)",
        "tip_cancel": "Остановить скачивание и оставшиеся программы  (Esc)",
        "settings_title": "Настройки",
        "help_title": "Справка",
        "close": "Закрыть",
        "appearance": "Оформление",
        "theme": "Тема",
        "theme_dark_label": "Тёмная",
        "theme_light_label": "Светлая",
        "theme_system_label": "Как в системе",
        "lang": "Язык",
        "lang_ru": "Русский",
        "lang_en": "English",
        "cache_folder": "Папка кэша установщиков",
        "choose_folder": "Выбрать папку…",
        "default": "По умолчанию",
        "choose_cache": "Выберите папку для кэша",
        "create_folder_fail": "Не удалось создать папку.",
        "updates": "Обновления",
        "updates_current": "Текущая версия: {ver}",
        "check_updates": "Проверить обновления",
        "updates_checking": "Проверяю…",
        "updates_none": "Обновлений нет — установлена последняя версия.",
        "updates_available": "Доступна новая версия: {tag}",
        "updates_error": "Не удалось проверить обновления.",
        "updates_open": "Открыть релиз",
        "about": "О программе",
        "about_text": (
            "Загрузка и установка популярных программ напрямую с их официальных сайтов.\n"
            "Приложение собирается в автономный exe и не требует установки Python."
        ),
        "help_text": (
            "Install Center скачивает программы напрямую с их официальных веб-сайтов. "
            "Для некоторых сервисов может потребоваться доступ к зарубежным серверам.\n\n"
            "Для загрузки Telegram и Discord может потребоваться подключение к VPN — "
            "эти сервисы могут быть недоступны напрямую из вашего региона.\n\n"
            "Если скачивание не начинается, проверьте:\n"
            "• подключение к интернету;\n"
            "• работу VPN (при необходимости);\n"
            "• настройки антивируса и файрвола."
        ),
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
        "install_failed": "Завершено с ошибками. Проверьте журнал операций.",
        "log_done_all": "Все выбранные программы обработаны.",
        "log_cancelled": "Операция отменена пользователем.",
        "log_silent_fallback": "Тихая установка не удалась: {name}. Запускаю обычную.",
        "open_site_fail": "Не удалось открыть сайт: {e}",
        "toast_copied": "Скопировано в «Загрузки»",
        "version_label": "Версия {ver}",
        "cache_label": "Кэш",
        "updated_sizes": "Размеры обновлены.",
        "versions_checking": "Проверка последних версий…",
        "versions_checked": "Проверены последние версии: {n} из {total} программ.",
        "selected_none": "Ничего не выбрано",
        "selected_some": "Выбрано: {n}",
    },
    "en": {
        "subtitle": "Programs straight from official websites",
        "theme_dark": "Dark theme",
        "theme_light": "Light theme",
        "settings": "Settings",
        "help": "Help",
        "search_placeholder": "Search programs…",
        "select_all": "Select all",
        "deselect_all": "Deselect all",
        "clear_cache": "Clear cache",
        "silent_install": "Silent install",
        "delete_after_install": "Delete after install",
        "available_header": "Available programs",
        "available_count": "Programs available: {n}",
        "found_count": "Found: {n} of {total}",
        "install_btn": "Download and install",
        "install_count": "Download and install · {n}",
        "cancel_btn": "Cancel",
        "installing": "Installing…",
        "cancelling": "Cancelling…",
        "cancelled": "Cancelled",
        "ready": "Ready",
        "phase_download": "Downloading",
        "phase_check": "Checking version",
        "phase_install": "Installing",
        "phase_copy": "Copying",
        "empty_title": "Nothing found",
        "empty_hint": "Try a different search query",
        "reset_search": "Reset search",
        "empty_list": "No programs found.",
        "log_title": "Activity log",
        "clear_log": "Clear",
        "resize_log_hint": "Scroll wheel to resize",
        "status_in_stock": "In stock",
        "status_downloaded": "Downloaded",
        "status_installed": "Installed",
        "status_not_installed": "Not installed",
        "checking": "Checking…",
        "open_site": "Open website",
        "install_short": "Install",
        "download_short": "To Downloads",
        "tip_theme": "Switch theme  (Ctrl+T)",
        "tip_settings": "Settings  (Ctrl+,)",
        "tip_help": "Help  (F1)",
        "tip_refresh": "Refresh sizes  (F5)",
        "tip_cancel": "Stop downloading and remaining programs  (Esc)",
        "settings_title": "Settings",
        "help_title": "Help",
        "close": "Close",
        "appearance": "Appearance",
        "theme": "Theme",
        "theme_dark_label": "Dark",
        "theme_light_label": "Light",
        "theme_system_label": "System",
        "lang": "Language",
        "lang_ru": "Русский",
        "lang_en": "English",
        "cache_folder": "Installer cache folder",
        "choose_folder": "Choose folder…",
        "default": "Default",
        "choose_cache": "Choose cache folder",
        "create_folder_fail": "Could not create the folder.",
        "updates": "Updates",
        "updates_current": "Current version: {ver}",
        "check_updates": "Check for updates",
        "updates_checking": "Checking…",
        "updates_none": "No updates — you have the latest version.",
        "updates_available": "New version available: {tag}",
        "updates_error": "Could not check for updates.",
        "updates_open": "Open release",
        "about": "About",
        "about_text": (
            "Download and install popular programs straight from their official websites.\n"
            "The app is built as a standalone exe and does not require Python."
        ),
        "help_text": (
            "Install Center downloads programs directly from their official websites. "
            "Some services may require access to foreign servers.\n\n"
            "Downloading Telegram and Discord may require a VPN connection — "
            "these services may be unavailable directly from your region.\n\n"
            "If downloading does not start, check:\n"
            "• internet connection;\n"
            "• VPN (if needed);\n"
            "• antivirus and firewall settings."
        ),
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
        "install_failed": "Completed with errors. Check the activity log.",
        "log_done_all": "All selected programs processed.",
        "log_cancelled": "Operation cancelled by user.",
        "log_silent_fallback": "Silent install failed: {name}. Running the normal installer.",
        "open_site_fail": "Failed to open website: {e}",
        "toast_copied": "Copied to Downloads",
        "version_label": "Version {ver}",
        "cache_label": "Cache",
        "updated_sizes": "Sizes refreshed.",
        "versions_checking": "Checking latest versions…",
        "versions_checked": "Latest versions checked: {n} of {total} programs.",
        "selected_none": "Nothing selected",
        "selected_some": "Selected: {n}",
    },
}


PROGRAM_DESC = {
    "ru": {
        "Telegram": "Мессенджер и облачный сервис обмена сообщениями.",
        "Google Chrome": "Быстрый и безопасный браузер от Google.",
        "Visual Studio Code": "Лёгкий, но мощный редактор кода от Microsoft.",
        "Discord": "Голосовые и текстовые чаты для сообществ и геймеров.",
        "Steam": "Платформа для покупки, запуска и общения в играх.",
        "7-Zip": "Бесплатный архиватор со сжатием большинства форматов.",
        "qBittorrent": "Быстрый и свободный BitTorrent-клиент.",
        "Rufus": "Создание загрузочных USB-флешек и образов дисков.",
        "VLC Media Player": "Бесплатный мультимедиаплеер для аудио и видео.",
        "LibreOffice": "Бесплатный офисный пакет: документы, таблицы, презентации.",
        "Яндекс Браузер": "Браузер от Яндекса с голосовым ассистентом Алиса.",
        "Яндекс Музыка": "Музыкальный стриминговый сервис Яндекса.",
        "NVIDIA App": "Настройка драйверов и оптимизация игр на GeForce.",
        "Happ": "Утилита для работы с онлайн-прокси и приватностью.",
        "Behringer 2902 Driver": "Драйвер аудиоинтерфейса Behringer U-Phoria UM2.",
        "OBS Studio": "Бесплатная программа для записи и стриминга экрана.",
        "ArtCraft": "Открытая программная платформа и набор приложений с ИИ-функциями для работы с графикой, видео и документами.",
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
        "Rufus": "Create bootable USB flash drives and disk images.",
        "VLC Media Player": "Free multimedia player for audio and video.",
        "LibreOffice": "Free office suite: documents, spreadsheets, presentations.",
        "Яндекс Браузер": "Yandex browser with Alisa voice assistant.",
        "Яндекс Музыка": "Yandex music streaming service.",
        "NVIDIA App": "Driver setup and game optimization for GeForce.",
        "Happ": "Utility for online proxy and privacy.",
        "Behringer 2902 Driver": "Audio interface driver for Behringer U-Phoria UM2.",
        "OBS Studio": "Free software for screen recording and streaming.",
        "ArtCraft": "Open software platform and suite of apps with AI features for graphics, video and documents.",
        "INCY": "INCY installer for Windows from GitHub (INCY-DEV).",
    },
}


_CURRENT_LANG = "ru"


def _lang_strings():
    return LANG_STR.get(_CURRENT_LANG, LANG_STR["ru"])


def _set_lang(lang):
    global _CURRENT_LANG
    if lang in LANG_STR:
        _CURRENT_LANG = lang
    return _CURRENT_LANG


def _t(key, **kwargs):
    s = _lang_strings().get(key, key)
    if kwargs:
        try:
            return s.format(**kwargs)
        except Exception:
            return s
    return s


BASE_DIR = os.path.dirname(sys.executable) if getattr(sys, "frozen", False) else os.path.dirname(os.path.abspath(__file__))


FROZEN = bool(getattr(sys, "frozen", False))


CACHE_DIR = os.path.join(BASE_DIR, "cache")


_MEIPASS = getattr(sys, "_MEIPASS", None)


ICON_DIR = _MEIPASS if (FROZEN and _MEIPASS) else BASE_DIR


ICON_ICO = os.path.join(ICON_DIR, "app.ico")


ICON64 = os.path.join(ICON_DIR, "icon64.png")


SETTINGS_ICON = os.path.join(ICON_DIR, "settings_icon.png")


ICON_CACHE_DIR = os.path.join(os.environ.get("LOCALAPPDATA") or BASE_DIR, "InstallCenter", "icons")


CONFIG_FILE = os.path.join(BASE_DIR, "config.json")

_CONFIG_LOCK = threading.RLock()


DEFAULT_CACHE = os.path.join(BASE_DIR, "cache")


def resource_path(name):
    if FROZEN and _MEIPASS and os.path.exists(os.path.join(_MEIPASS, name)):
        return os.path.join(_MEIPASS, name)
    return os.path.join(BASE_DIR, name)


def _load_config():
    defaults = {"theme": "dark", "lang": "ru", "cache_dir": DEFAULT_CACHE, "geometry": "", "settings_geometry": "", "help_geometry": "", "resolved": {}, "silent": False, "auto_clear": False}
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
    tmp = CONFIG_FILE + ".tmp"
    try:
        with _CONFIG_LOCK:
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(settings, f, ensure_ascii=False, indent=2)
                f.flush()
                os.fsync(f.fileno())
            os.replace(tmp, CONFIG_FILE)
    except OSError:
        try:
            if os.path.exists(tmp):
                os.remove(tmp)
        except OSError:
            pass


def _system_is_dark():
    try:
        import winreg
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize")
        val, _ = winreg.QueryValueEx(key, "AppsUseLightTheme")
        winreg.CloseKey(key)
        return val == 0
    except Exception:
        return True


def _resolve_theme(choice):
    if choice == "system":
        return "dark" if _system_is_dark() else "light"
    return choice


class DownloadCancelled(Exception):
    """Raised when the user cancels an active download."""


def download(url, dest_dir, filename=None, progress=None, cancel_event=None,
             force=False):
    os.makedirs(dest_dir, exist_ok=True)
    if filename:
        name = filename
    else:
        name = url.split("/")[-1].split("?")[0] or "installer.exe"
    dest = os.path.join(dest_dir, name)
    if os.path.exists(dest) and not force:
        if progress:
            progress(1)
        return dest

    def is_cancelled():
        return cancel_event is not None and cancel_event.is_set()

    if is_cancelled():
        raise DownloadCancelled()

    tmp = dest + ".part"
    try:
        req = urllib.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.urlopen(req, timeout=20) as resp, open(tmp, "wb") as f:
            total = int(resp.headers.get("Content-Length") or 0)
            done = 0
            read = getattr(resp, "read1", resp.read)
            while True:
                if is_cancelled():
                    raise DownloadCancelled()
                chunk = read(65536)
                if not chunk:
                    break
                f.write(chunk)
                done += len(chunk)
                if progress and total:
                    progress(min(done / total, 1))
        if is_cancelled():
            raise DownloadCancelled()
        os.replace(tmp, dest)
    except BaseException:
        try:
            if os.path.exists(tmp):
                os.remove(tmp)
        except OSError:
            pass
        raise
    if progress:
        progress(1)
    return dest


def run_elevated(path, workdir=None, args=None, wait=False):
    ps = "C:\\Windows\\System32\\WindowsPowerShell\\v1.0\\powershell.exe"
    extra = ""
    if workdir:
        extra = " -WorkingDirectory {0}".format(_ps_quote(workdir))
    arg_part = ""
    if args:
        arg_part = " -ArgumentList @({0})".format(", ".join(_ps_quote(a) for a in args))
    command = "Start-Process -FilePath {0}{1}{2} -Verb RunAs".format(_ps_quote(path), arg_part, extra)
    if wait:
        command += " -Wait -PassThru | ForEach-Object { $_.ExitCode }"
    ps_args = ["-NoProfile", "-WindowStyle", "Hidden", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-Command", command]
    creationflags = 0x08000000 if os.name == "nt" else 0
    if not wait:
        subprocess.Popen([ps] + ps_args, creationflags=creationflags)
        return None
    try:
        proc = subprocess.run([ps] + ps_args, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, creationflags=creationflags, timeout=3600)
        lines = (proc.stdout or "").strip().splitlines()
        return int(lines[-1]) if lines else None
    except Exception:
        return None


def _ps_quote(s):
    return "'" + s.replace("'", "''") + "'"


def _fmt_size(num):
    try:
        num = float(num)
    except (TypeError, ValueError):
        return "—"
    if num < 0:
        return "—"
    if _CURRENT_LANG == "en":
        units = ("B", "KB", "MB", "GB", "TB")
    else:
        units = ("Б", "КБ", "МБ", "ГБ", "ТБ")
    for unit in units:
        if num < 1024 or unit == units[-1]:
            return f"{num:.0f} {unit}" if unit == units[0] else f"{num:.1f} {unit}"
        num /= 1024
    return f"{num:.1f} {units[-1]}"


def _parse_version(text):
    try:
        s = str(text or "").strip()
        # принимает и «1.2», и «1.2.0», и «v1.1.3», и «1.1.2-beta»
        m = re.match(r"^v?(\d+)\.(\d+)(?:\.(\d+))?", s, re.I)
        if not m:
            return None
        beta = 0 if "-" in s else 1
        return (int(m.group(1)), int(m.group(2)), int(m.group(3) or 0), beta)
    except Exception:
        return None


def _fetch_releases(timeout=15):
    req = urllib.Request(RELEASES_API, headers={"User-Agent": "InstallCenter/" + APP_VERSION, "Accept": "application/vnd.github+json"})
    with urllib.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _find_update(current_version, releases):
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


def _get_json(url, timeout=15):
    req = urllib.Request(url, headers={"User-Agent": "InstallCenter/" + APP_VERSION, "Accept": "application/vnd.github+json"})
    with urllib.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _latest_github_asset(repo, pattern):
    data = _get_json("https://api.github.com/repos/%s/releases/latest" % repo)
    for asset in data.get("assets") or []:
        name = asset.get("name") or ""
        if re.match(pattern, name, re.I):
            return asset.get("browser_download_url") or None
    return None


def _latest_nvidia_url(page_url):
    req = urllib.Request(page_url, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"})
    with urllib.urlopen(req, timeout=20) as resp:
        html = resp.read().decode("utf-8", "replace")
    found = re.findall(r"https://us\.download\.nvidia\.com/nvapp/client/[^\"'\s]+/x64/NVIDIA_app_[^\"'\s]+_x64\.exe", html)
    return found[0] if found else None


def _latest_vlc_url(listing_url):
    req = urllib.Request(listing_url, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"})
    with urllib.urlopen(req, timeout=20) as resp:
        html = resp.read().decode("utf-8", "replace")
    found = re.findall(r'href="(vlc-[\d.]+-win64\.exe)"', html)
    if not found:
        return None
    return "https://download.videolan.org/pub/videolan/vlc/last/win64/" + found[0]


def _latest_libreoffice_url(listing_url):
    req = urllib.Request(listing_url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.urlopen(req, timeout=20) as resp:
        html = resp.read().decode("utf-8", "replace")
    versions = []
    for m in re.finditer(r'href="(\d+)\.(\d+)\.(\d+)/"', html):
        versions.append((int(m.group(1)), int(m.group(2)), int(m.group(3))))
    if not versions:
        return None
    ver = ".".join(str(x) for x in max(versions))
    base = listing_url.rstrip("/")
    return "%s/%s/win/x86_64/LibreOffice_%s_Win_x86-64.msi" % (base, ver, ver)


_ROOTS_CACHE = None


def _all_roots():
    global _ROOTS_CACHE
    if _ROOTS_CACHE is None:
        import string as _string
        roots = []
        for d in _string.ascii_uppercase:
            root = d + ":\\"
            if os.path.isdir(root):
                roots.append(root)
        _ROOTS_CACHE = roots
    return _ROOTS_CACHE


def _programdata_roots():
    roots = []
    env_dir = os.environ.get("ProgramData")
    if env_dir:
        roots.append(env_dir)
    if os.name == "nt":
        for base in _all_roots():
            pd = os.path.join(base, "ProgramData")
            if all(os.path.normcase(pd) != os.path.normcase(r) for r in roots):
                roots.append(pd)
    if not roots and os.name == "nt":
        roots.append(r"C:\ProgramData")
    return roots


def _exists_in_programdata(rel):
    if not rel:
        return False
    for base in _programdata_roots():
        try:
            if os.path.exists(os.path.join(base, rel)):
                return True
        except OSError:
            continue
    return False


_START_MENU_CACHE = None


def _start_menu_names():
    global _START_MENU_CACHE
    if _START_MENU_CACHE is not None:
        return _START_MENU_CACHE
    names = []
    if os.name == "nt":
        dirs = []
        for pd in _programdata_roots():
            dirs.append(os.path.join(pd, "Microsoft", "Windows", "Start Menu", "Programs"))
        appdata = os.environ.get("APPDATA")
        if appdata:
            dirs.append(os.path.join(appdata, "Microsoft", "Windows", "Start Menu", "Programs"))
        seen = set()
        for d in dirs:
            key = os.path.normcase(os.path.normpath(d))
            if key in seen or not os.path.isdir(d):
                continue
            seen.add(key)
            try:
                for _root, _subdirs, files in os.walk(d):
                    for fn in files:
                        if fn.lower().endswith(".lnk"):
                            names.append(os.path.splitext(fn)[0].lower())
            except OSError:
                continue
    _START_MENU_CACHE = names
    return names


def _installed_by_start_menu(name):
    aliases = {
        "Telegram": ("telegram",),
        "Google Chrome": ("google chrome",),
        "Visual Studio Code": ("visual studio code",),
        "Discord": ("discord",),
        "Steam": ("steam",),
        "7-Zip": ("7-zip",),
        "qBittorrent": ("qbittorrent",),
        "Rufus": ("rufus",),
        "VLC Media Player": ("vlc media player", "vlc"),
        "LibreOffice": ("libreoffice",),
        "Яндекс Браузер": ("яндекс браузер", "yandex browser"),
        "Яндекс Музыка": ("яндекс музыка", "yandex music"),
        "NVIDIA App": ("nvidia app",),
        "Happ": ("happ",),
        "Behringer 2902 Driver": ("behringer 2902", "behringer um2", "2902"),
        "OBS Studio": ("obs studio",),
        "ArtCraft": ("artcraft",),
        "INCY": ("incy",),
    }.get(name, ())
    if not aliases:
        return False
    for stem in _start_menu_names():
        for alias in aliases:
            if stem == alias or stem.startswith(alias + " ") or stem.startswith(alias + " -") or stem.startswith(alias + " (") or stem.startswith(alias + "_"):
                return True
    if name == "Яндекс Браузер" and any(stem == "yandex" for stem in _start_menu_names()):
        return True
    return False


def _file_exists_in_roots(rel):
    if not rel:
        return False
    for base in _all_roots():
        candidates = [
            os.path.join(base, "Program Files", rel),
            os.path.join(base, "Program Files (x86)", rel),
        ]
        if os.name == "nt":
            for pd in _programdata_roots():
                candidates.append(os.path.join(pd, rel))
            candidates.append(os.path.join(os.path.expandvars(r"%LOCALAPPDATA%"), rel))
        for c in candidates:
            try:
                if os.path.isfile(c):
                    return True
            except OSError:
                continue
    return False


def _is_program_installed(name):
    checks = {
        "Telegram": ([r"Software\Telegram Desktop"], [r"Telegram Desktop\Telegram.exe"], [r"Telegram Desktop"]),
        "Google Chrome": ([r"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\chrome.exe"], [r"Google\Chrome\Application\chrome.exe"], [r"Google\Chrome"]),
        "Visual Studio Code": ([r"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\Code.exe"], [r"Microsoft VS Code\Code.exe", r"Programs\Microsoft VS Code\Code.exe"], [r"Microsoft VS Code"]),
        "Discord": ([r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\Discord"], [r"Discord\Update.exe"], [r"Discord"]),
        "Steam": ([r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\Steam"], [r"Steam\steam.exe"], [r"Steam"]),
        "7-Zip": ([r"SOFTWARE\7-Zip"], [r"7-Zip\7zFM.exe"], [r"7-Zip"]),
        "qBittorrent": ([r"SOFTWARE\qBittorrent"], [r"qBittorrent\qbittorrent.exe"], [r"qBittorrent"]),
        "Rufus": ([r"Software\Rufus"], [r"Rufus\rufus.exe"], [r"Rufus"]),
        "VLC Media Player": ([r"SOFTWARE\VideoLAN\VLC"], [r"VideoLAN\VLC\vlc.exe"], [r"VideoLAN\VLC"]),
        "LibreOffice": ([r"SOFTWARE\LibreOffice\LibreOffice"], [r"LibreOffice\program\soffice.exe"], [r"LibreOffice"]),
        "Яндекс Браузер": ([r"SOFTWARE\Yandex\YandexBrowser"], [], [r"Yandex\YandexBrowser"]),
        "Яндекс Музыка": ([r"SOFTWARE\Yandex\YandexMusic"], [], [r"Yandex\YandexMusic", r"YandexMusic"]),
        "NVIDIA App": ([r"SOFTWARE\NVIDIA Corporation\NVIDIA app"], [], [r"NVIDIA Corporation\NVIDIA App"]),
        "Happ": ([r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\Happ"], [], [r"Happ"]),
        "OBS Studio": ([r"SOFTWARE\OBS Studio"], [r"obs-studio\bin\64bit\obs64.exe", r"Programs\obs-studio\bin\64bit\obs64.exe"], [r"obs-studio"]),
        "ArtCraft": ([r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\ArtCraft"], [], [r"ArtCraft"]),
        "Behringer 2902 Driver": ([], [r"Behringer\UM2\Um2.exe"], [r"Behringer\UM2", r"Behringer\2902"]),
        "INCY": ([], [], [r"INCY"]),
    }
    reg_keys, exe_paths, programdata_paths = checks.get(name, ([], [], []))
    try:
        import winreg
        for k in reg_keys:
            for hive in (winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER):
                try:
                    key = winreg.OpenKey(hive, k)
                    winreg.CloseKey(key)
                    return True
                except OSError:
                    pass
    except Exception:
        pass
    for rel in exe_paths:
        if _file_exists_in_roots(rel):
            return True
    for rel in programdata_paths:
        if _exists_in_programdata(rel):
            return True
    if _installed_by_start_menu(name):
        return True
    if reg_keys or exe_paths or programdata_paths:
        return False
    return None


def _size_for_row(row, cache_dir):
    name, ref, filename, mode, src, site = row
    if filename and os.path.isfile(os.path.join(cache_dir, filename)):
        try:
            return os.path.getsize(os.path.join(cache_dir, filename))
        except OSError:
            pass
    if mode in ("download", "local_install") and filename:
        try:
            p = resource_path(filename)
            if os.path.isfile(p):
                return os.path.getsize(p)
        except OSError:
            pass
    return None


def _build_descriptions():
    return dict(PROGRAM_DESC.get(_CURRENT_LANG, PROGRAM_DESC["ru"]))


BRAND_COLORS = {
    "Telegram": ("#2AABEE", "#1E8FD0", "#ffffff"),
    "Google Chrome": ("#4285F4", "#2B6FD8", "#ffffff"),
    "Visual Studio Code": ("#0A84D8", "#0067B0", "#ffffff"),
    "Discord": ("#5865F2", "#4752C4", "#ffffff"),
    "Steam": ("#2A475E", "#171A21", "#ffffff"),
    "7-Zip": ("#1A6FC4", "#0F4F92", "#ffffff"),
    "qBittorrent": ("#3A7BC8", "#2B5F9E", "#ffffff"),
    "Rufus": ("#2563EB", "#1D4ED8", "#ffffff"),
    "VLC Media Player": ("#FF8800", "#E06C00", "#ffffff"),
    "LibreOffice": ("#18A303", "#0E7A00", "#ffffff"),
    "Яндекс Браузер": ("#FC3F1D", "#D62E10", "#ffffff"),
    "Яндекс Музыка": ("#FFDB4D", "#FFCC00", "#1a1a1a"),
    "NVIDIA App": ("#76B900", "#5A8F00", "#ffffff"),
    "Happ": ("#6C5CE7", "#4B3BC7", "#ffffff"),
    "Behringer 2902 Driver": ("#E4002B", "#B00022", "#ffffff"),
    "OBS Studio": ("#3D3D3D", "#1F1F1F", "#ffffff"),
    "ArtCraft": ("#7C4DFF", "#5A2EE6", "#ffffff"),
    "INCY": ("#12B886", "#0B8F68", "#ffffff"),
}


ICON_OVERRIDES = {
    "Happ": "https://github.com/Happ-proxy.png?size=128",
    "ArtCraft": "https://github.com/storytold.png?size=128",
    "INCY": "https://github.com/INCY-DEV.png?size=128",
    # Логотип Яндекс Браузера с icon-icons.com (id 152939)
    "Яндекс Браузер": "https://images.icon-icons.com/2552/PNG/512/yandex_browser_logo_icon_152939.png",
}


ICON_FILES = {
    "Яндекс Браузер": "yandex_browser.png",
}


ICON_SLUGS = {
    "Яндекс Браузер": "yandex-browser",
    "Яндекс Музыка": "yandex-music",
}


def _slug(name):
    if name in ICON_SLUGS:
        return ICON_SLUGS[name]
    s = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    if not s:
        import hashlib
        s = hashlib.md5(name.encode("utf-8")).hexdigest()[:10]
    return s


CARD_HEIGHT = 124


CARD_ICON = 44


LOG_HEIGHT = 112
