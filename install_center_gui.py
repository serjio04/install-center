# -*- coding: utf-8 -*-
"""
Install Center v1.1.2-beta — современный интерфейс в стиле Windows 11 / Fluent 2.

Загрузка и установка популярных программ напрямую с официальных сайтов.

Интерфейс: собственные отрисованные компоненты (кнопки со скруглением,
чекбоксы, полосы прокрутки, прогресс, карточки), настоящие иконки программ,
адаптивная сетка и полностью проработанные тёмная и светлая темы.

Вся бизнес-логика (скачивание, установка, кэш, обновления, настройки)
сохранена без изменений.
"""

import io
import json
import math
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import tkinter as tk
import tkinter.font as tkfont
from tkinter import messagebox, filedialog
from urllib.error import HTTPError
import urllib.request as urllib
from PIL import Image, ImageTk, ImageDraw, ImageFont

# ---------------------------------------------------------------------------
# Константы приложения
# ---------------------------------------------------------------------------
APP_NAME = "Install Center"
APP_VERSION = "1.1.3"
APP_REPO = "serjio04/install-center"
RELEASES_API = "https://api.github.com/repos/%s/releases" % APP_REPO
RESOLVE_TTL = 6 * 3600
_DOWNLOADS_DIR = os.path.join(os.path.expanduser("~"), "Downloads")


# ---------------------------------------------------------------------------
# Масштабирование под DPI
# ---------------------------------------------------------------------------
def _enable_dpi_awareness():
    if os.name != "nt":
        return
    try:
        import ctypes
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            ctypes.windll.user32.SetProcessDPIAware()
    except Exception:
        pass


_enable_dpi_awareness()

UI_SCALE = 1.0


def S(value):
    """Пиксели с учётом масштаба экрана."""
    return int(round(value * UI_SCALE))


# ---------------------------------------------------------------------------
# Цветовые палитры — Fluent 2, тёмная и светлая темы
# ---------------------------------------------------------------------------
PALETTE = {
    "dark": {
        "bg": "#0b0e15",
        "bg_alt": "#0e121b",
        "header": "#0f131c",
        "panel": "#0f131c",
        "surface": "#141a26",
        "surface_hover": "#1a2130",
        "surface_pressed": "#202a3c",
        "surface_alt": "#111621",
        "border": "#222b3b",
        "border_strong": "#33405a",
        "fg": "#f3f6fb",
        "fg_secondary": "#b3bdce",
        "fg_muted": "#7c879b",
        "fg_disabled": "#566074",
        "accent": "#0b7ad6",
        "accent_hover": "#1a8ae8",
        "accent_pressed": "#0a6bbd",
        "accent_fg": "#ffffff",
        "accent_soft": "#12283f",
        "accent_text": "#4fb3ff",
        "success": "#3fb950",
        "success_soft": "#11291a",
        "danger": "#f85149",
        "warning": "#d29922",
        "log_bg": "#0a0e15",
        "chip_bg": "#1a2231",
        "chip_fg": "#c3cddd",
        "tooltip_bg": "#e9eef7",
        "tooltip_fg": "#0b0e15",
        "shadow": "#000000",
    },
    "light": {
        "bg": "#f4f6fa",
        "bg_alt": "#eef1f6",
        "header": "#ffffff",
        "panel": "#ffffff",
        "surface": "#ffffff",
        "surface_hover": "#f6f9fd",
        "surface_pressed": "#ebf1f9",
        "surface_alt": "#f8fafc",
        "border": "#e3e8f0",
        "border_strong": "#c6cfdc",
        "fg": "#0f172a",
        "fg_secondary": "#4a5567",
        "fg_muted": "#7d889b",
        "fg_disabled": "#a3acbb",
        "accent": "#0f6cbd",
        "accent_hover": "#115ea3",
        "accent_pressed": "#0c4a80",
        "accent_fg": "#ffffff",
        "accent_soft": "#e8f2fb",
        "accent_text": "#0f6cbd",
        "success": "#0f7b0f",
        "success_soft": "#e7f4e7",
        "danger": "#c42b1c",
        "warning": "#9d5d00",
        "log_bg": "#fbfcfe",
        "chip_bg": "#eef2f7",
        "chip_fg": "#3d4a5c",
        "tooltip_bg": "#1f2633",
        "tooltip_fg": "#f5f8fc",
        "shadow": "#000000",
    },
}

FONT_UI = "Segoe UI"
FONT_SEMI = "Segoe UI Semibold"
FONT_MONO = "Consolas"


def F(size, semi=False):
    return (FONT_SEMI if semi else FONT_UI, size)


def _init_fonts(root):
    global FONT_UI, FONT_SEMI, FONT_MONO
    try:
        families = set(tkfont.families(root))
    except Exception:
        return
    for name in ("Segoe UI Variable Text", "Segoe UI"):
        if name in families:
            FONT_UI = name
            break
    for name in ("Segoe UI Semibold", "Segoe UI Variable Display", FONT_UI):
        if name in families:
            FONT_SEMI = name
            break
    for name in ("Cascadia Mono", "Consolas", "Courier New"):
        if name in families:
            FONT_MONO = name
            break


# ---------------------------------------------------------------------------
# Список программ
# ---------------------------------------------------------------------------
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
    ("Яндекс Музыка", "https://desktop.app.music.yandex.net/stable/Yandex_Music_x64_5.129.0.exe", "Yandex_Music_x64_5.129.0.exe", "install", "music.yandex.ru", "https://music.yandex.ru"),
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
}

# ---------------------------------------------------------------------------
# Локализация
# ---------------------------------------------------------------------------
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
        "empty_title": "Ничего не найдено",
        "empty_hint": "Попробуйте изменить поисковый запрос",
        "reset_search": "Сбросить поиск",
        "empty_list": "Программы не найдены.",
        "log_title": "Журнал операций",
        "clear_log": "Очистить",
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
        "log_done_all": "Все выбранные программы обработаны.",
        "log_cancelled": "Операция отменена пользователем.",
        "log_silent_fallback": "Тихая установка не удалась: {name}. Запускаю обычную.",
        "open_site_fail": "Не удалось открыть сайт: {e}",
        "toast_copied": "Скопировано в «Загрузки»",
        "version_label": "Версия {ver}",
        "cache_label": "Кэш",
        "updated_sizes": "Размеры обновлены.",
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
        "empty_title": "Nothing found",
        "empty_hint": "Try a different search query",
        "reset_search": "Reset search",
        "empty_list": "No programs found.",
        "log_title": "Activity log",
        "clear_log": "Clear",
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
        "log_done_all": "All selected programs processed.",
        "log_cancelled": "Operation cancelled by user.",
        "log_silent_fallback": "Silent install failed: {name}. Running the normal installer.",
        "open_site_fail": "Failed to open website: {e}",
        "toast_copied": "Copied to Downloads",
        "version_label": "Version {ver}",
        "cache_label": "Cache",
        "updated_sizes": "Sizes refreshed.",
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


# ---------------------------------------------------------------------------
# Пути и ресурсы
# ---------------------------------------------------------------------------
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
DEFAULT_CACHE = os.path.join(BASE_DIR, "cache")


def resource_path(name):
    if FROZEN and _MEIPASS and os.path.exists(os.path.join(_MEIPASS, name)):
        return os.path.join(_MEIPASS, name)
    return os.path.join(BASE_DIR, name)


# ---------------------------------------------------------------------------
# Конфигурация
# ---------------------------------------------------------------------------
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
    try:
        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(settings, f, ensure_ascii=False, indent=2)
    except Exception:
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


# ---------------------------------------------------------------------------
# Сетевые и файловые утилиты
# ---------------------------------------------------------------------------
class DownloadCancelled(Exception):
    """Raised when the user cancels an active download."""


def download(url, dest_dir, filename=None, progress=None, cancel_event=None):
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


def _parse_wxh(geom, default_w, default_h):
    try:
        m = re.match(r"^\s*(\d{2,5})x(\d{2,5})", str(geom or ""))
        if m:
            return int(m.group(1)), int(m.group(2))
    except Exception:
        pass
    return default_w, default_h


def _work_area(win):
    try:
        import ctypes

        class RECT(ctypes.Structure):
            _fields_ = [("left", ctypes.c_long), ("top", ctypes.c_long), ("right", ctypes.c_long), ("bottom", ctypes.c_long)]

        rect = RECT()
        if ctypes.windll.user32.SystemParametersInfoW(0x0030, 0, ctypes.byref(rect), 0):
            if rect.right > rect.left and rect.bottom > rect.top:
                return rect.left, rect.top, rect.right, rect.bottom
    except Exception:
        pass
    return 0, 0, win.winfo_screenwidth(), win.winfo_screenheight()


def _center_geometry(win, width, height):
    left, top, right, bottom = _work_area(win)
    width = max(240, min(int(width), right - left))
    height = max(240, min(int(height), bottom - top))
    x = left + max(0, (right - left - width) // 2)
    y = top + max(0, (bottom - top - height) // 2)
    return "%dx%d+%d+%d" % (width, height, x, y)


def _valid_geometry(s):
    if not isinstance(s, str) or not s:
        return False
    return bool(re.match(r"^\d{2,5}x\d{2,5}([+-]\d{1,5})?([+-]\d{1,5})?$", s.strip()))


# ---------------------------------------------------------------------------
# Обновления
# ---------------------------------------------------------------------------
def _parse_version(text):
    try:
        s = str(text or "").strip()
        m = re.match(r"^v?(\d+)\.(\d+)\.(\d+)", s, re.I)
        if not m:
            return None
        beta = 0 if "-" in s else 1
        return (int(m.group(1)), int(m.group(2)), int(m.group(3)), beta)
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


# ---------------------------------------------------------------------------
# Проверка установки
# ---------------------------------------------------------------------------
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


# ---------------------------------------------------------------------------
# Графика: скругления, иконки интерфейса
# ---------------------------------------------------------------------------
_IMG_CACHE = {}


def _clear_image_cache():
    _IMG_CACHE.clear()


def _hex_to_rgb(value):
    value = value.lstrip("#")
    return tuple(int(value[i:i + 2], 16) for i in (0, 2, 4))


def _blend(color_a, color_b, t):
    a = _hex_to_rgb(color_a)
    b = _hex_to_rgb(color_b)
    t = max(0.0, min(1.0, t))
    return "#%02x%02x%02x" % tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


def _rounded_photo(w, h, radius, fill=None, outline=None, outline_w=0):
    """Скруглённый прямоугольник с сглаживанием (Pillow + суперсэмплинг)."""
    w = max(1, int(w))
    h = max(1, int(h))
    radius = max(0, min(int(radius), w // 2, h // 2))
    key = ("rr", w, h, radius, fill, outline, outline_w)
    cached = _IMG_CACHE.get(key)
    if cached is not None:
        return cached
    ss = 3
    img = Image.new("RGBA", (w * ss, h * ss), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    box = [0, 0, w * ss - 1, h * ss - 1]
    if fill:
        d.rounded_rectangle(box, radius=radius * ss, fill=fill)
    if outline and outline_w:
        d.rounded_rectangle(box, radius=radius * ss, outline=outline, width=max(1, int(round(outline_w * ss))))
    img = img.resize((w, h), Image.LANCZOS)
    photo = ImageTk.PhotoImage(img)
    if len(_IMG_CACHE) > 800:
        _IMG_CACHE.clear()
    _IMG_CACHE[key] = photo
    return photo


def _ui_icon(kind, size, color, stroke=1.7):
    """Векторная иконка интерфейса, отрисованная через Pillow."""
    size = max(6, int(size))
    key = ("ui", kind, size, color, round(stroke, 2))
    cached = _IMG_CACHE.get(key)
    if cached is not None:
        return cached

    ss = 4
    N = size * ss
    img = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    lw = max(1, int(round(stroke * N / 24.0)))

    def P(x, y):
        return (x * N, y * N)

    def line(pts, width=None, fill=None):
        wd = width or lw
        fl = fill or color
        d.line([P(x, y) for x, y in pts], fill=fl, width=wd, joint="curve")
        r = max(0.5, wd / 2.0 - 0.5)
        for x, y in pts:
            px, py = P(x, y)
            d.ellipse([px - r, py - r, px + r, py + r], fill=fl)

    def ell(cx, cy, rx, ry=None, fill=None, outline=None, width=None):
        ry = rx if ry is None else ry
        d.ellipse([P(cx - rx, cy - ry), P(cx + rx, cy + ry)], fill=fill,
                  outline=outline, width=width or lw)

    try:
        if kind == "search":
            ell(0.42, 0.42, 0.27, outline=color, width=lw)
            line([(0.63, 0.63), (0.87, 0.87)])
        elif kind == "close":
            line([(0.24, 0.24), (0.76, 0.76)])
            line([(0.76, 0.24), (0.24, 0.76)])
        elif kind == "check":
            line([(0.18, 0.54), (0.42, 0.76), (0.84, 0.26)], width=max(1, int(lw * 1.2)))
        elif kind == "sun":
            ell(0.5, 0.5, 0.17, fill=color)
            for i in range(8):
                a = i * math.pi / 4
                line([(0.5 + math.cos(a) * 0.29, 0.5 + math.sin(a) * 0.29),
                      (0.5 + math.cos(a) * 0.42, 0.5 + math.sin(a) * 0.42)])
        elif kind == "moon":
            mask = Image.new("L", (N, N), 0)
            md = ImageDraw.Draw(mask)
            md.ellipse([0.14 * N, 0.1 * N, 0.86 * N, 0.82 * N], fill=255)
            md.ellipse([0.38 * N, -0.04 * N, 1.02 * N, 0.6 * N], fill=0)
            layer = Image.new("RGBA", (N, N), color)
            layer.putalpha(mask)
            img = Image.alpha_composite(img, layer)
            d = ImageDraw.Draw(img)
        elif kind == "settings":
            teeth_w = max(1, int(round(N * 0.085)))
            rr = teeth_w / 2.0
            for i in range(8):
                a = i * math.pi / 4
                px0, py0 = P(0.5 + math.cos(a) * 0.24, 0.5 + math.sin(a) * 0.24)
                px1, py1 = P(0.5 + math.cos(a) * 0.40, 0.5 + math.sin(a) * 0.40)
                d.line([px0, py0, px1, py1], fill=color, width=teeth_w)
                d.ellipse([px1 - rr, py1 - rr, px1 + rr, py1 + rr], fill=color)
            cx, cy = P(0.5, 0.5)
            br = N * 0.30
            d.ellipse([cx - br, cy - br, cx + br, cy + br], fill=color)
            hr = N * 0.115
            d.ellipse([cx - hr, cy - hr, cx + hr, cy + hr], fill=(0, 0, 0, 0))
        elif kind == "help":
            ell(0.5, 0.5, 0.36, outline=color, width=lw)
            try:
                font = ImageFont.truetype("segoeuib.ttf", int(N * 0.5))
            except Exception:
                font = ImageFont.load_default()
            d.text(P(0.5, 0.5), "?", font=font, fill=color, anchor="mm")
        elif kind == "external":
            line([(0.44, 0.18), (0.18, 0.18), (0.18, 0.82), (0.82, 0.82), (0.82, 0.56)])
            line([(0.54, 0.46), (0.85, 0.15)])
            line([(0.61, 0.15), (0.85, 0.15), (0.85, 0.39)])
        elif kind == "download":
            line([(0.5, 0.16), (0.5, 0.64)])
            line([(0.31, 0.46), (0.5, 0.65), (0.69, 0.46)])
            line([(0.18, 0.72), (0.18, 0.84), (0.82, 0.84), (0.82, 0.72)])
        elif kind == "trash":
            line([(0.18, 0.28), (0.82, 0.28)])
            line([(0.4, 0.28), (0.4, 0.17), (0.6, 0.17), (0.6, 0.28)])
            line([(0.27, 0.28), (0.32, 0.84), (0.68, 0.84), (0.73, 0.28)])
            line([(0.43, 0.42), (0.45, 0.7)])
            line([(0.57, 0.42), (0.55, 0.7)])
        elif kind == "refresh":
            d.arc([0.18 * N, 0.18 * N, 0.82 * N, 0.82 * N], start=40, end=330, fill=color, width=lw)
            line([(0.71, 0.14), (0.85, 0.33), (0.62, 0.37)])
        elif kind == "folder":
            line([(0.13, 0.31), (0.4, 0.31), (0.48, 0.41), (0.87, 0.41), (0.87, 0.83), (0.13, 0.83), (0.13, 0.31)])
        elif kind == "info":
            ell(0.5, 0.5, 0.36, outline=color, width=lw)
            ell(0.5, 0.32, 0.045, fill=color)
            line([(0.5, 0.45), (0.5, 0.7)])
        elif kind == "warning":
            line([(0.5, 0.13), (0.9, 0.84), (0.1, 0.84), (0.5, 0.13)])
            line([(0.5, 0.38), (0.5, 0.6)])
            ell(0.5, 0.72, 0.035, fill=color)
        elif kind == "chevron-down":
            line([(0.24, 0.38), (0.5, 0.64), (0.76, 0.38)])
        elif kind == "chevron-up":
            line([(0.24, 0.62), (0.5, 0.36), (0.76, 0.62)])
        elif kind == "arrow-right":
            line([(0.16, 0.5), (0.82, 0.5)])
            line([(0.6, 0.28), (0.84, 0.5), (0.6, 0.72)])
        elif kind == "sparkle":
            pts = []
            for i in range(8):
                a = i * math.pi / 4 - math.pi / 2
                r = 0.42 if i % 2 == 0 else 0.15
                pts.append(P(0.5 + math.cos(a) * r, 0.5 + math.sin(a) * r))
            d.polygon(pts, fill=color)
    except Exception:
        pass

    photo = ImageTk.PhotoImage(img.resize((size, size), Image.LANCZOS))
    if len(_IMG_CACHE) > 800:
        _IMG_CACHE.clear()
    _IMG_CACHE[key] = photo
    return photo


# ---------------------------------------------------------------------------
# Иконки программ: настоящие favicon + аккуратный запасной вариант
# ---------------------------------------------------------------------------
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

# Локальные иконки-ассеты (лежат рядом с программой и попадают в сборку)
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


class IconProvider:
    """Настоящие логотипы программ: сеть + дисковый кэш + запасная иконка."""

    def __init__(self, app):
        self.app = app
        self._raw = {}
        self._mem = {}
        self._pending = set()
        self._failed = set()

    def get(self, name, size):
        size = int(size)
        key = (name, size)
        photo = self._mem.get(key)
        if photo is not None:
            return photo
        raw = self._load_raw(name)
        if raw is not None:
            photo = self._tile(raw, size)
        else:
            self._request(name)
            photo = self._fallback(name, size)
        self._mem[key] = photo
        return photo

    # -- диск ---------------------------------------------------------------
    def _path(self, name):
        return os.path.join(ICON_CACHE_DIR, _slug(name) + ".png")

    def _load_raw(self, name):
        if name in self._raw:
            return self._raw[name]
        asset_name = ICON_FILES.get(name)
        if asset_name:
            try:
                asset_path = resource_path(asset_name)
                if os.path.isfile(asset_path):
                    raw = Image.open(asset_path).convert("RGBA")
                    if raw.width >= 8 and raw.height >= 8:
                        self._raw[name] = raw
                        return raw
            except Exception:
                pass
        try:
            path = self._path(name)
            if os.path.isfile(path):
                raw = Image.open(path).convert("RGBA")
                if raw.width >= 8 and raw.height >= 8:
                    self._raw[name] = raw
                    return raw
        except Exception:
            try:
                os.remove(self._path(name))
            except Exception:
                pass
        return None

    # -- сеть ---------------------------------------------------------------
    def _urls(self, name):
        urls = []
        override = ICON_OVERRIDES.get(name)
        if override:
            urls.append(override)
        site = ""
        for row in PROGRAMS:
            if row[0] == name:
                site = row[5] or ""
                break
        host = re.sub(r"^https?://", "", site).split("/")[0]
        if host:
            urls.append("https://www.google.com/s2/favicons?domain=%s&sz=128" % host)
            urls.append("https://icons.duckduckgo.com/ip3/%s.ico" % host)
        return urls

    def _request(self, name):
        if name in self._pending or name in self._failed:
            return
        self._pending.add(name)

        def worker():
            raw = None
            for url in self._urls(name):
                try:
                    req = urllib.Request(url, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"})
                    with urllib.urlopen(req, timeout=7) as resp:
                        data = resp.read(512 * 1024)
                    if not data:
                        continue
                    img = Image.open(io.BytesIO(data)).convert("RGBA")
                    w, h = img.size
                    if w < 8 or h < 8:
                        continue
                    scale = min(128.0 / w, 128.0 / h)
                    nw, nh = max(1, int(w * scale)), max(1, int(h * scale))
                    canvas = Image.new("RGBA", (128, 128), (0, 0, 0, 0))
                    canvas.alpha_composite(img.resize((nw, nh), Image.LANCZOS), ((128 - nw) // 2, (128 - nh) // 2))
                    raw = canvas
                    break
                except Exception:
                    continue
            self._pending.discard(name)
            if raw is None:
                self._failed.add(name)
                return
            try:
                os.makedirs(ICON_CACHE_DIR, exist_ok=True)
                raw.save(self._path(name))
            except Exception:
                pass
            self._raw[name] = raw
            for key in [k for k in self._mem if k[0] == name]:
                self._mem.pop(key, None)
            try:
                self.app.after(0, self.app._on_icon_ready, name)
            except Exception:
                pass

        threading.Thread(target=worker, daemon=True).start()

    # -- отрисовка ----------------------------------------------------------
    def _tile(self, raw, size):
        ss = 2
        W = max(16, size * ss)
        radius = max(3, int(W * 0.23))
        mask = Image.new("L", (W, W), 0)
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, W - 1, W - 1], radius=radius, fill=255)
        base = Image.new("RGBA", (W, W), (0, 0, 0, 0))
        base.paste(Image.new("RGBA", (W, W), (255, 255, 255, 255)), (0, 0), mask)
        inset = int(W * 0.13)
        inner = raw.resize((W - inset * 2, W - inset * 2), Image.LANCZOS)
        base.alpha_composite(inner, (inset, inset))
        out = Image.new("RGBA", (W, W), (0, 0, 0, 0))
        out.paste(base, (0, 0), mask)
        try:
            ImageDraw.Draw(out).rounded_rectangle([0, 0, W - 1, W - 1], radius=radius,
                                                  outline=(0, 0, 0, 22), width=max(1, ss // 2))
        except Exception:
            pass
        return ImageTk.PhotoImage(out.resize((size, size), Image.LANCZOS))

    def _fallback(self, name, size):
        c1, c2, fg = BRAND_COLORS.get(name, (self.app.C("accent"), self.app.C("accent_hover"), "#ffffff"))
        ss = 4
        W = max(24, size * ss)
        grad = Image.new("RGBA", (W, W), (0, 0, 0, 0))
        gd = ImageDraw.Draw(grad)
        a = _hex_to_rgb(c1)
        b = _hex_to_rgb(c2)
        for y in range(W):
            t = y / max(1, W - 1)
            col = tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3)) + (255,)
            gd.line([(0, y), (W, y)], fill=col)
        mask = Image.new("L", (W, W), 0)
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, W - 1, W - 1], radius=max(4, int(W * 0.23)), fill=255)
        out = Image.new("RGBA", (W, W), (0, 0, 0, 0))
        out.paste(grad, (0, 0), mask)
        letter = name[0].upper() if name else "?"
        try:
            font = ImageFont.truetype("segoeuib.ttf", int(W * 0.5))
        except Exception:
            font = ImageFont.load_default()
        ImageDraw.Draw(out).text((W / 2, W / 2 - W * 0.02), letter, font=font,
                                 fill=fg, anchor="mm")
        return ImageTk.PhotoImage(out.resize((size, size), Image.LANCZOS))


# ===========================================================================
# Базовые элементы интерфейса
# ===========================================================================
class RoundedFrame(tk.Canvas):
    """Панель со скруглёнными углами и тонкой рамкой."""

    def __init__(self, parent, app, radius=10, fill="surface", border="border", border_w=1,
                 pad=(14, 12), height=None, width=None, bg_key="bg", autosize=False,
                 min_height=None):
        try:
            parent_bg = parent.cget("bg")
        except Exception:
            parent_bg = app.C(bg_key)
        opts = {"bg": parent_bg, "highlightthickness": 0, "bd": 0, "takefocus": 0}
        self._autosize = bool(autosize)
        self._min_height = S(min_height) if min_height is not None else 0
        if height is not None:
            opts["height"] = S(height)
        elif self._autosize:
            opts["height"] = max(1, self._min_height)
        if width is not None:
            opts["width"] = S(width)
        super().__init__(parent, **opts)
        self.app = app
        self._radius = S(radius)
        self._fill_hex = app.C(fill) if fill else None
        self._border_hex = app.C(border) if border else None
        self._border_w = max(1, S(border_w)) if (border and border_w) else 0
        self._pad = (S(pad[0]), S(pad[1]))
        self._bg_photo = None
        self._bg_item = self.create_image(0, 0, anchor="nw")
        self.inner = tk.Frame(self, bg=self._fill_hex or parent_bg)
        self._cwin = self.create_window(self._pad[0], self._pad[1], window=self.inner, anchor="nw")
        self.bind("<Configure>", self._on_configure)
        if self._autosize:
            self.inner.bind("<Configure>", self._on_inner_configure)

    def _on_inner_configure(self, event=None):
        if not self._autosize:
            return
        try:
            self.after_idle(self.fit_height)
        except Exception:
            pass

    def _pack_pady(self, widget):
        try:
            info = widget.pack_info()
        except Exception:
            return 0
        pady = info.get("pady", 0)
        if isinstance(pady, (tuple, list)):
            vals = [int(float(v)) for v in pady]
        else:
            s = str(pady).strip()
            if not s:
                return 0
            vals = [int(float(v)) for v in s.split()]
        if not vals:
            return 0
        return sum(vals[:2]) if len(vals) >= 2 else vals[0] * 2

    def fit_height(self):
        if not self._autosize:
            return
        try:
            if not self.winfo_exists():
                return
            total = 0
            for child in self.inner.winfo_children():
                if not child.winfo_manager():
                    continue
                total += int(child.winfo_reqheight()) + self._pack_pady(child)
            need = max(1, total + 2 * self._pad[1] + S(1), self._min_height)
            cur = int(self.cget("height"))
            if abs(need - cur) > 1:
                self.configure(height=need)
                self._render()
        except Exception:
            pass

    def _on_configure(self, event):
        self._render(event.width, event.height)

    def _render(self, w=None, h=None):
        if w is None:
            w = self.winfo_width()
        if h is None:
            h = self.winfo_height()
        if w < 2 or h < 2:
            return
        self._bg_photo = _rounded_photo(w, h, self._radius, self._fill_hex, self._border_hex, self._border_w)
        self.itemconfigure(self._bg_item, image=self._bg_photo)
        self.coords(self._cwin, self._pad[0], self._pad[1])
        self.itemconfigure(self._cwin, width=max(1, w - 2 * self._pad[0]), height=max(1, h - 2 * self._pad[1]))

    def set_colors(self, fill_hex, border_hex):
        if fill_hex == self._fill_hex and border_hex == self._border_hex:
            return
        self._fill_hex = fill_hex
        self._border_hex = border_hex
        self.inner.configure(bg=fill_hex)
        self._render()

    def set_border(self, border_hex):
        if border_hex == self._border_hex:
            return
        self._border_hex = border_hex
        self._render()

    def set_height(self, logical_px):
        self.configure(height=S(logical_px))
        self.update_idletasks()
        self._render()


class Tooltip:
    def __init__(self, widget, app, text):
        self.widget = widget
        self.app = app
        self.text = text
        self._job = None
        self._tip = None
        widget.bind("<Enter>", self._schedule, add="+")
        widget.bind("<Leave>", self._hide, add="+")
        widget.bind("<ButtonPress>", self._hide, add="+")

    def _schedule(self, event=None):
        self._cancel()
        try:
            self._job = self.widget.after(450, self._show)
        except Exception:
            pass

    def _cancel(self):
        if self._job is not None:
            try:
                self.widget.after_cancel(self._job)
            except Exception:
                pass
            self._job = None

    def _show(self):
        if self._tip is not None:
            return
        try:
            if not self.widget.winfo_exists() or not self.widget.winfo_viewable():
                return
            tip = tk.Toplevel(self.widget)
            tip.wm_overrideredirect(True)
            try:
                tip.attributes("-topmost", True)
            except Exception:
                pass
            bg = self.app.C("tooltip_bg")
            fg = self.app.C("tooltip_fg")
            frame = tk.Frame(tip, bg=bg, padx=S(9), pady=S(5))
            frame.pack()
            tk.Label(frame, text=self.text, bg=bg, fg=fg, font=F(8)).pack()
            tip.update_idletasks()
            w = tip.winfo_reqwidth()
            x = self.widget.winfo_rootx() + (self.widget.winfo_width() - w) // 2
            y = self.widget.winfo_rooty() + self.widget.winfo_height() + S(6)
            x = max(4, min(x, self.widget.winfo_screenwidth() - w - 4))
            tip.geometry("+%d+%d" % (x, y))
            self._tip = tip
        except Exception:
            self._tip = None

    def _hide(self, event=None):
        self._cancel()
        if self._tip is not None:
            try:
                self._tip.destroy()
            except Exception:
                pass
            self._tip = None


class Button(tk.Canvas):
    """Кнопка со скруглёнными углами: primary / secondary / ghost, иконка, состояния."""

    def __init__(self, parent, app, text="", command=None, kind="secondary", icon=None,
                 icon_size=14, height=32, padx=14, radius=8, font_size=10, semi=True,
                 min_width=0, bg_key=None):
        self.app = app
        self._kind = kind
        self._text = text or ""
        self._icon_name = icon
        self._icon_px = S(icon_size)
        self._h = S(height)
        self._padx = S(padx)
        self._radius = S(radius)
        self._font = F(font_size, semi)
        self._min_w = S(min_width)
        self._command = command
        self._enabled = True
        self._hover = False
        self._pressed = False
        self._focused = False
        self._cw = 1
        try:
            self._parent_bg = parent.cget("bg")
        except Exception:
            self._parent_bg = app.C(bg_key or "bg")
        super().__init__(parent, bg=self._parent_bg, highlightthickness=0, bd=0, takefocus=1)
        self._bg_img = None
        self._icon_photo = None
        self._bg_item = self.create_image(0, 0, anchor="nw")
        self._icon_item = self.create_image(0, 0, state="hidden")
        self._text_item = self.create_text(0, 0, anchor="w", font=self._font)
        self._measure()
        self._render()
        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        self.bind("<ButtonPress-1>", self._on_press)
        self.bind("<ButtonRelease-1>", self._on_release)
        self.bind("<FocusIn>", self._on_focus_in)
        self.bind("<FocusOut>", self._on_focus_out)
        self.bind("<KeyPress-space>", self._on_key)
        self.bind("<KeyPress-Return>", self._on_key)

    # -- геометрия ----------------------------------------------------------
    def _measure(self):
        try:
            tw = tkfont.Font(family=self._font[0], size=self._font[1]).measure(self._text) if self._text else 0
        except Exception:
            tw = len(self._text) * 7
        iw = self._icon_px if self._icon_name else 0
        gap = S(7) if (tw and iw) else 0
        w = self._padx * 2 + tw + iw + gap
        w = max(w, self._min_w, 1)
        self._tw, self._iw, self._gap, self._cw = tw, iw, gap, w
        self.configure(width=w, height=self._h)

    def _palette(self):
        C = self.app.C
        if not self._enabled:
            return C("surface"), C("border"), C("fg_disabled"), C("fg_disabled")
        k = self._kind
        h, p, f = self._hover, self._pressed, self._focused
        if k == "primary":
            fill = C("accent_pressed") if p else (C("accent_hover") if h else C("accent"))
            border = C("accent_fg") if f else None
            return fill, border, C("accent_fg"), C("accent_fg")
        if k == "danger":
            fill = C("danger")
            return fill, None, "#ffffff", "#ffffff"
        if k == "secondary":
            fill = C("surface_pressed") if p else (C("surface_hover") if h else C("surface"))
            border = C("accent") if (f or h) else C("border_strong")
            return fill, border, C("fg"), C("fg_secondary")
        fill = C("surface_pressed") if p else (C("chip_bg") if h else None)
        border = C("accent") if f else None
        return fill, border, C("fg"), C("fg_secondary")

    def _render(self):
        fill, border, fg, icon_color = self._palette()
        if fill or border:
            photo = _rounded_photo(self._cw, self._h, self._radius, fill, border, S(1) if border else 0)
            self._bg_img = photo
            self.itemconfigure(self._bg_item, image=photo)
        else:
            self._bg_img = None
            self.itemconfigure(self._bg_item, image="")
        total = self._iw + self._gap + self._tw
        x = max(0, (self._cw - total) // 2)
        cy = self._h / 2.0
        if self._iw:
            self._icon_photo = _ui_icon(self._icon_name, self._iw, icon_color)
            self.itemconfigure(self._icon_item, image=self._icon_photo, state="normal")
            self.coords(self._icon_item, x, cy)
            x += self._iw + self._gap
        else:
            self.itemconfigure(self._icon_item, state="hidden")
        self.itemconfigure(self._text_item, text=self._text, fill=fg, font=self._font,
                           state="normal" if self._text else "hidden")
        self.coords(self._text_item, x, cy)

    # -- события ------------------------------------------------------------
    def _on_enter(self, event=None):
        self._hover = True
        if self._enabled:
            self.configure(cursor="hand2")
        self._render()

    def _on_leave(self, event=None):
        self._hover = False
        self._pressed = False
        self._render()

    def _on_press(self, event=None):
        if not self._enabled:
            return
        self._pressed = True
        self._render()

    def _on_release(self, event=None):
        if not self._enabled:
            return
        was = self._pressed
        self._pressed = False
        inside = True
        if event is not None:
            inside = (0 <= event.x <= self._cw) and (0 <= event.y <= self._h)
        self._render()
        if was and inside and self._command:
            self._command()

    def _on_focus_in(self, event=None):
        self._focused = True
        self._render()

    def _on_focus_out(self, event=None):
        self._focused = False
        self._pressed = False
        self._render()

    def _on_key(self, event=None):
        if self._enabled and self._command:
            self._command()
        return "break"

    # -- API ----------------------------------------------------------------
    def set_enabled(self, enabled):
        enabled = bool(enabled)
        if enabled == self._enabled:
            return
        self._enabled = enabled
        self._pressed = False
        self._hover = False
        if not enabled:
            self._focused = False
        self.configure(cursor="hand2" if enabled else "arrow", takefocus=1 if enabled else 0)
        self._render()

    def set_command(self, command):
        self._command = command

    def set_text(self, text):
        text = text or ""
        if text == self._text:
            return
        self._text = text
        self._measure()
        self._render()

    def set_parent_bg(self, hex_color):
        if hex_color == self._parent_bg:
            return
        self._parent_bg = hex_color
        self.configure(bg=hex_color)
        self._render()


class CheckBox(tk.Canvas):
    """Кастомный чекбокс со скруглённым квадратом и галочкой."""

    def __init__(self, parent, app, text="", variable=None, command=None, font_size=9, box=16):
        self.app = app
        self._text = text or ""
        self.variable = variable if variable is not None else tk.BooleanVar(value=False)
        self._command = command
        self._font = F(font_size)
        self._box = S(box)
        self._hover = False
        try:
            self._parent_bg = parent.cget("bg")
        except Exception:
            self._parent_bg = app.C("bg")
        super().__init__(parent, bg=self._parent_bg, highlightthickness=0, bd=0, cursor="hand2", takefocus=1)
        self._measure()
        self.bind("<Button-1>", self._toggle)
        self.bind("<Enter>", self._enter)
        self.bind("<Leave>", self._leave)
        self.bind("<space>", self._toggle)
        self.bind("<Destroy>", self._on_destroy)
        self._trace = self.variable.trace_add("write", self._on_var)
        self._redraw()

    def _measure(self):
        try:
            tw = tkfont.Font(family=self._font[0], size=self._font[1]).measure(self._text) if self._text else 0
        except Exception:
            tw = len(self._text) * 7
        gap = S(8) if self._text else 0
        self._h = self._box + S(6)
        self._gap = gap
        self._cw = self._box + gap + tw + S(2)
        self.configure(width=self._cw, height=self._h)

    def _redraw(self):
        try:
            if not self.winfo_exists():
                return
        except Exception:
            return
        self.delete("all")
        C = self.app.C
        checked = bool(self.variable.get())
        x0 = S(1)
        y0 = (self._h - self._box) // 2
        if checked:
            fill = C("accent_hover") if self._hover else C("accent")
            box_img = _rounded_photo(self._box, self._box, S(4), fill=fill)
            self.create_image(x0, y0, anchor="nw", image=box_img)
            self._box_img = box_img
            chk = _ui_icon("check", max(8, int(self._box * 0.72)), C("accent_fg"), stroke=2.6)
            self.create_image(x0 + self._box / 2.0, y0 + self._box / 2.0, image=chk)
            self._chk_img = chk
        else:
            border = C("accent") if self._hover else C("border_strong")
            fill = C("surface_pressed") if self._hover else C("surface")
            box_img = _rounded_photo(self._box, self._box, S(4), fill=fill, outline=border, outline_w=max(1, S(1)))
            self.create_image(x0, y0, anchor="nw", image=box_img)
            self._box_img = box_img
        if self._text:
            fg = C("fg") if self._hover else C("fg_secondary")
            self.create_text(x0 + self._box + self._gap, self._h / 2.0, text=self._text,
                             anchor="w", font=self._font, fill=fg)

    def _toggle(self, event=None):
        self.variable.set(not bool(self.variable.get()))
        if self._command:
            try:
                self._command()
            except Exception:
                pass
        return "break"

    def _on_var(self, *args):
        try:
            self.after_idle(self._redraw)
        except Exception:
            pass

    def _enter(self, event=None):
        self._hover = True
        self._redraw()

    def _leave(self, event=None):
        self._hover = False
        self._redraw()

    def _on_destroy(self, event=None):
        if event is not None and event.widget is not self:
            return
        try:
            self.variable.trace_remove("write", self._trace)
        except Exception:
            pass

    def set_parent_bg(self, hex_color):
        if hex_color == self._parent_bg:
            return
        self._parent_bg = hex_color
        self.configure(bg=hex_color)
        self._redraw()


class RadioRow(tk.Canvas):
    """Строка с радиокнопкой (для окна настроек)."""

    def __init__(self, parent, app, text, value, variable, command=None, font_size=10, height=34):
        self.app = app
        self._text = text
        self._value = value
        self.variable = variable
        self._command = command
        self._font = F(font_size)
        self._hover = False
        self._h = S(height)
        try:
            parent_bg = parent.cget("bg")
        except Exception:
            parent_bg = app.C("bg")
        self._parent_bg = parent_bg
        try:
            tw = tkfont.Font(family=self._font[0], size=self._font[1]).measure(text)
        except Exception:
            tw = len(text) * 7
        self._cw = S(32) + tw + S(8)
        super().__init__(parent, bg=parent_bg, width=self._cw, height=self._h,
                         highlightthickness=0, bd=0, cursor="hand2", takefocus=1)
        self.bind("<Button-1>", self._select)
        self.bind("<Enter>", self._enter)
        self.bind("<Leave>", self._leave)
        self.bind("<space>", self._select)
        self.bind("<Destroy>", self._on_destroy)
        self._trace = self.variable.trace_add("write", self._on_var)
        self._redraw()

    def _redraw(self):
        try:
            if not self.winfo_exists():
                return
        except Exception:
            return
        self.delete("all")
        C = self.app.C
        size = S(16)
        cx = S(10)
        cy = self._h / 2.0
        selected = str(self.variable.get()) == self._value
        x0 = int(cx - size / 2)
        y0 = int(cy - size / 2)
        if selected:
            ring = _rounded_photo(size, size, size // 2, fill=C("accent"))
            self.create_image(x0, y0, anchor="nw", image=ring)
            self._ring = ring
            dot_size = max(4, S(6))
            dot = _rounded_photo(dot_size, dot_size, dot_size // 2, fill=C("accent_fg"))
            self.create_image(cx, int(cy), image=dot)
            self._dot = dot
        else:
            border = C("accent") if self._hover else C("border_strong")
            fill = C("surface_pressed") if self._hover else C("surface")
            ring = _rounded_photo(size, size, size // 2, fill=fill, outline=border, outline_w=max(1, S(1)))
            self.create_image(x0, y0, anchor="nw", image=ring)
            self._ring = ring
        self.create_text(S(32), cy, text=self._text, anchor="w", font=self._font,
                         fill=C("fg") if (selected or self._hover) else C("fg_secondary"))

    def _select(self, event=None):
        changed = str(self.variable.get()) != self._value
        self.variable.set(self._value)
        if changed and self._command:
            try:
                self._command()
            except Exception:
                pass
        return "break"

    def _on_var(self, *args):
        try:
            self.after_idle(self._redraw)
        except Exception:
            pass

    def _enter(self, event=None):
        self._hover = True
        self._redraw()

    def _leave(self, event=None):
        self._hover = False
        self._redraw()

    def _on_destroy(self, event=None):
        if event is not None and event.widget is not self:
            return
        try:
            self.variable.trace_remove("write", self._trace)
        except Exception:
            pass


class Chip(tk.Canvas):
    """Небольшая скруглённая плашка-счётчик."""

    def __init__(self, parent, app, text="", fg="chip_fg", bg="chip_bg", border=None,
                 font_size=8, semi=False, padx=10, height=24):
        try:
            parent_bg = parent.cget("bg")
        except Exception:
            parent_bg = app.C("bg")
        self.app = app
        self._h = S(height)
        self._padx = S(padx)
        self._text = text
        self._font = F(font_size, semi)
        self._fg_key = fg
        self._bg_key = bg
        self._border_key = border
        super().__init__(parent, bg=parent_bg, height=self._h, highlightthickness=0, bd=0)
        self._img = None
        self._measure()
        self._render()

    def _measure(self):
        try:
            tw = tkfont.Font(family=self._font[0], size=self._font[1]).measure(self._text)
        except Exception:
            tw = len(self._text) * 7
        self._cw = max(self._h, tw + self._padx * 2)
        self.configure(width=self._cw, height=self._h)

    def _render(self):
        self.delete("all")
        C = self.app.C
        img = _rounded_photo(self._cw, self._h, self._h // 2, fill=C(self._bg_key),
                             outline=C(self._border_key) if self._border_key else None,
                             outline_w=S(1) if self._border_key else 0)
        self._img = img
        self.create_image(0, 0, anchor="nw", image=img)
        self.create_text(self._cw / 2.0, self._h / 2.0, text=self._text, font=self._font, fill=C(self._fg_key))

    def set_text(self, text):
        if text == self._text:
            return
        self._text = text
        self._measure()
        self._render()


class ProgressBar(tk.Canvas):
    def __init__(self, parent, app, height=4, bg_key="panel", track="border", fill="accent"):
        super().__init__(parent, bg=app.C(bg_key), height=S(height), highlightthickness=0, bd=0)
        self.app = app
        self._h = S(height)
        self._track = track
        self._fill = fill
        self._value = 0.0
        self._track_img = None
        self._fill_img = None
        self.bind("<Configure>", lambda e: self._render())

    def set(self, value):
        value = max(0.0, min(100.0, float(value)))
        if abs(value - self._value) < 0.05:
            return
        self._value = value
        self._render()

    def get(self):
        return self._value

    def _render(self):
        w = self.winfo_width()
        h = self._h
        if w < 4 or h < 1:
            return
        self.delete("all")
        track = _rounded_photo(w, h, h // 2, fill=self.app.C(self._track))
        self._track_img = track
        self.create_image(0, 0, anchor="nw", image=track)
        if self._value > 0:
            fw = int(round(w * self._value / 100.0))
            fw = max(h, min(w, fw))
            fill = _rounded_photo(fw, h, h // 2, fill=self.app.C(self._fill))
            self._fill_img = fill
            self.create_image(0, 0, anchor="nw", image=fill)


class SlimScrollbar(tk.Canvas):
    """Тонкая скруглённая полоса прокрутки с перетаскиванием и автоприжатием."""

    def __init__(self, parent, app, command=None, bg_key="bg", width=10):
        try:
            parent_bg = parent.cget("bg")
        except Exception:
            parent_bg = app.C(bg_key)
        super().__init__(parent, width=S(width), bg=parent_bg, highlightthickness=0, bd=0)
        self.app = app
        self.command = command
        self._first = 0.0
        self._last = 1.0
        self._hover = False
        self._drag = None
        self._photo = None
        self.bind("<Configure>", lambda e: self._redraw())
        self.bind("<Enter>", self._enter)
        self.bind("<Leave>", self._leave)
        self.bind("<ButtonPress-1>", self._press)
        self.bind("<B1-Motion>", self._motion)
        self.bind("<ButtonRelease-1>", self._release)

    def update_view(self, first, last):
        self._first = max(0.0, min(1.0, float(first)))
        self._last = max(self._first, min(1.0, float(last)))
        self._redraw()

    def _metrics(self):
        h = self.winfo_height()
        pad = S(2)
        track = max(1, h - 2 * pad)
        fh = int(track * (self._last - self._first))
        fh = max(S(26), min(track, fh))
        top = pad + int(track * self._first)
        top = min(top, max(pad, h - pad - fh))
        return pad, track, fh, top

    def _redraw(self):
        self.delete("all")
        self._photo = None
        if self._last - self._first >= 0.999:
            return
        h = self.winfo_height()
        w = self.winfo_width()
        if h < 10 or w < 4:
            return
        pad, track, fh, top = self._metrics()
        active = self._hover or self._drag is not None
        tw = S(6) if active else S(4)
        color = self.app.C("fg_muted") if active else self.app.C("border_strong")
        photo = _rounded_photo(tw, fh, max(1, tw // 2), fill=color)
        self._photo = photo
        self.create_image((w - tw) // 2, top, anchor="nw", image=photo)

    def _enter(self, event=None):
        self._hover = True
        self._redraw()

    def _leave(self, event=None):
        self._hover = False
        self._redraw()

    def _press(self, event):
        pad, track, fh, top = self._metrics()
        if top <= event.y <= top + fh:
            self._drag = event.y - top
        else:
            self._drag = fh // 2
            self._motion(event)

    def _motion(self, event):
        if self._drag is None:
            return
        pad, track, fh, top = self._metrics()
        y = event.y - self._drag - pad
        frac = max(0.0, min(1.0, y / max(1.0, float(track))))
        if self.command:
            try:
                self.command(frac)
            except Exception:
                pass
        self._redraw()

    def _release(self, event=None):
        self._drag = None
        self._redraw()


class SearchBox(RoundedFrame):
    """Строка поиска со скруглением, иконкой, плейсхолдером и кнопкой очистки."""

    def __init__(self, parent, app, width=280, placeholder="", on_change=None, initial=""):
        super().__init__(parent, app, radius=8, fill="surface", border="border", pad=(10, 6),
                         height=34, width=width, bg_key="header")
        self._on_change = on_change
        self._placeholder = placeholder
        self._active = not initial
        self._cwidth = S(width)
        C = app.C
        self.icon_photo = _ui_icon("search", S(14), C("fg_muted"))
        self.icon_lbl = tk.Label(self.inner, image=self.icon_photo, bg=C("surface"), bd=0)
        self.icon_lbl.pack(side="left", padx=(0, S(8)))
        self.entry = tk.Entry(self.inner, relief="flat", bd=0, highlightthickness=0,
                              bg=C("surface"), fg=C("fg_muted") if self._active else C("fg"),
                              insertbackground=C("accent"), font=F(9),
                              selectbackground=C("accent"), selectforeground=C("accent_fg"))
        self.entry.pack(side="left", fill="both", expand=True)
        self.clear_btn = Button(self.inner, app, text="", icon="close", kind="ghost",
                                icon_size=10, height=22, padx=0, radius=5, min_width=22,
                                command=self._clear)
        if initial:
            self.entry.insert(0, initial)
        else:
            self.entry.insert(0, placeholder)
        self.entry.bind("<FocusIn>", self._focus_in)
        self.entry.bind("<FocusOut>", self._focus_out)
        self.entry.bind("<KeyRelease>", self._key)
        self.entry.bind("<Escape>", self._escape)
        self._clear_visible = False
        if initial:
            self._show_clear(True)

    def _show_clear(self, flag):
        flag = bool(flag)
        if flag == self._clear_visible:
            return
        self._clear_visible = flag
        if flag:
            self.clear_btn.pack(side="right", padx=(S(4), 0))
        else:
            self.clear_btn.pack_forget()

    def _notify(self, text):
        if self._on_change:
            try:
                self._on_change(text)
            except Exception:
                pass

    def _focus_in(self, event=None):
        self.set_border(self.app.C("accent"))
        if self._active:
            self._active = False
            self.entry.delete(0, "end")
            self.entry.configure(fg=self.app.C("fg"))

    def _focus_out(self, event=None):
        self.set_border(self.app.C("border"))
        if not self.entry.get():
            self._active = True
            self.entry.insert(0, self._placeholder)
            self.entry.configure(fg=self.app.C("fg_muted"))
            self._show_clear(False)
            self._notify("")

    def _key(self, event=None):
        if self._active:
            return
        text = self.entry.get()
        self._show_clear(bool(text))
        self._notify(text)

    def _escape(self, event=None):
        if not self._active and self.entry.get():
            self.entry.delete(0, "end")
            self._show_clear(False)
            self._notify("")
        return "break"

    def _clear(self):
        if self._active:
            return
        self.entry.delete(0, "end")
        self._show_clear(False)
        self._notify("")
        try:
            self.entry.focus_set()
        except Exception:
            pass

    def query(self):
        return "" if self._active else self.entry.get()

    def set_query(self, q):
        self.entry.delete(0, "end")
        if q:
            self._active = False
            self.entry.insert(0, q)
            self.entry.configure(fg=self.app.C("fg"))
            self._show_clear(True)
        else:
            self._active = True
            self.entry.insert(0, self._placeholder)
            self.entry.configure(fg=self.app.C("fg_muted"))
            self._show_clear(False)

    def set_width(self, logical_px):
        self._cwidth = S(logical_px)
        self.configure(width=self._cwidth)

    def focus_entry(self):
        try:
            self.entry.focus_set()
        except Exception:
            pass


class ScrollPanel(tk.Frame):
    """Прокручиваемая область для содержимого диалогов."""

    def __init__(self, parent, app, bg_key="bg"):
        super().__init__(parent, bg=app.C(bg_key))
        self.app = app
        self.canvas = tk.Canvas(self, bg=app.C(bg_key), highlightthickness=0, bd=0)
        self.sb = SlimScrollbar(self, app, self.canvas.yview_moveto, bg_key=bg_key)
        self.sb.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)
        self.body = tk.Frame(self.canvas, bg=app.C(bg_key))
        self._cwin = self.canvas.create_window((0, 0), window=self.body, anchor="nw")
        self.body.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfigure(self._cwin, width=e.width))
        self.canvas.configure(yscrollcommand=lambda f, l: self.sb.update_view(float(f), float(l)))
        self.canvas.bind("<MouseWheel>", self._wheel)

    def _wheel(self, event):
        self.canvas.yview_scroll(int(-event.delta / 40), "units")

    def scroll_wheel(self, event):
        self.canvas.yview_scroll(int(-event.delta / 40), "units")


# ===========================================================================
# Карточка программы
# ===========================================================================
CARD_HEIGHT = 124
CARD_ICON = 44
LOG_HEIGHT = 112


class ProgramCard(RoundedFrame):
    def __init__(self, parent, app, row):
        super().__init__(parent, app, radius=10, fill="surface", border="border", border_w=1,
                         pad=(14, 12), height=CARD_HEIGHT, min_height=CARD_HEIGHT,
                         bg_key="bg", autosize=True)
        self.name, self.ref, self.filename, self.mode, self.src, self.site = row
        self._hover = False
        self._icon_size = S(CARD_ICON)
        self._desc_text = app._descriptions.get(self.name, "")
        self._cwrap = S(180)
        self._dot_color = app.C("fg_muted")
        self._dot_size = S(8)
        C = app.C
        fill = C("surface")
        self._fill_hex = fill

        # Верх: иконка + название/описание + чекбокс
        self._top = tk.Frame(self.inner, bg=fill)
        self._top.pack(fill="x")
        self.icon_photo = app.icons.get(self.name, self._icon_size)
        self.icon_lbl = tk.Label(self._top, image=self.icon_photo, bg=fill, bd=0)
        self.icon_lbl.pack(side="left", padx=(0, S(10)), anchor="n")
        self.chk_var = tk.BooleanVar(value=self.name in app.selected)
        self.chk = CheckBox(self._top, app, text="", variable=self.chk_var,
                            command=self._on_toggle, box=18)
        self.chk.pack(side="right", anchor="n", padx=(S(8), 0))
        self._info = tk.Frame(self._top, bg=fill)
        self._info.pack(side="left", fill="x", expand=True)
        self.name_lbl = tk.Label(self._info, text=self.name, font=F(10, semi=True),
                                 bg=fill, fg=C("fg"), anchor="w", justify="left")
        self.name_lbl.pack(fill="x")
        self.desc_lbl = tk.Label(self._info, text=self._desc_text, font=F(8),
                                 bg=fill, fg=C("fg_muted"), anchor="nw", justify="left",
                                 wraplength=self._cwrap)
        self.desc_lbl.pack(fill="x", pady=(S(3), 0))

        # Низ: статус + кнопка действия
        self._bottom = tk.Frame(self.inner, bg=fill)
        self._bottom.pack(side="bottom", fill="x")
        self.dot_lbl = tk.Label(self._bottom, bg=fill, bd=0)
        self.status_lbl = tk.Label(self._bottom, text="", font=F(8), bg=fill,
                                   fg=C("fg_muted"), anchor="w")

        if self.mode == "local_install":
            text, icon, kind, cmd = _t("install_short"), "download", "primary", self._install_local
        elif self.mode == "download":
            text, icon, kind, cmd = _t("download_short"), "download", "secondary", self._copy_to_downloads
        else:
            text, icon, kind, cmd = _t("open_site"), "external", "ghost", self._open_site
        self.action_btn = Button(self._bottom, app, text=text, icon=icon, kind=kind,
                                 icon_size=12, height=26, padx=10, radius=6, font_size=8,
                                 semi=False, command=cmd)
        self.action_btn.pack(side="right")
        self.dot_lbl.pack(side="left", padx=(0, S(6)))
        self.status_lbl.pack(side="left", fill="x", expand=True, padx=(0, S(6)))

        self._bg_widgets = [self.inner, self._top, self._info, self._bottom,
                            self.name_lbl, self.desc_lbl, self.status_lbl]
        self._bind_interactions()
        self.refresh_selection()
        self.refresh_status()

    # -- взаимодействие -----------------------------------------------------
    def _iter_widgets(self, widget):
        yield widget
        for child in widget.winfo_children():
            yield from self._iter_widgets(child)

    def _bind_interactions(self):
        for w in list(self._iter_widgets(self.inner)):
            if isinstance(w, (Button, CheckBox)):
                w.bind("<Enter>", self._on_enter, add="+")
                w.bind("<Leave>", self._on_leave, add="+")
                continue
            try:
                w.configure(cursor="hand2")
            except Exception:
                pass
            w.bind("<Enter>", self._on_enter, add="+")
            w.bind("<Leave>", self._on_leave, add="+")
            w.bind("<Button-1>", self._on_click, add="+")
        self.bind("<Enter>", self._on_enter, add="+")
        self.bind("<Leave>", self._on_leave, add="+")

    def _on_click(self, event=None):
        self.app._toggle_program(self.name)

    def _on_toggle(self):
        self.app._toggle_program(self.name)

    def _on_enter(self, event=None):
        if not self._hover:
            self._hover = True
            self._apply_state()

    def _on_leave(self, event=None):
        try:
            self.after(25, self._recheck_hover)
        except Exception:
            pass

    def _recheck_hover(self):
        try:
            if not self.winfo_exists():
                return
            widget = self.winfo_containing(*self.winfo_pointerxy())
        except Exception:
            widget = None
        inside = False
        while widget is not None:
            if widget is self:
                inside = True
                break
            widget = getattr(widget, "master", None)
        if inside != self._hover:
            self._hover = inside
            self._apply_state()

    # -- состояние ----------------------------------------------------------
    def _apply_state(self):
        C = self.app.C
        selected = self.name in self.app.selected
        if selected:
            fill = C("accent_soft")
            border = C("accent_hover") if self._hover else C("accent")
        elif self._hover:
            fill = C("surface_hover")
            border = C("border_strong")
        else:
            fill = C("surface")
            border = C("border")
        self.set_colors(fill, border)
        for w in self._bg_widgets:
            try:
                w.configure(bg=fill)
            except Exception:
                pass
        self.chk.set_parent_bg(fill)
        self.action_btn.set_parent_bg(fill)
        self._render_dot(fill)

    def _render_dot(self, fill):
        try:
            photo = _rounded_photo(self._dot_size, self._dot_size, self._dot_size // 2, fill=self._dot_color)
            self.dot_lbl.configure(image=photo, bg=fill)
            self.dot_lbl.image = photo
        except Exception:
            pass

    def refresh_selection(self):
        sel = self.name in self.app.selected
        if bool(self.chk_var.get()) != sel:
            self.chk_var.set(sel)
        self._apply_state()

    def refresh_status(self):
        C = self.app.C
        parts = []
        dot = C("fg_muted")
        file_state = ""
        if self.mode in ("download", "local_install") and self.filename:
            try:
                if os.path.isfile(resource_path(self.filename)):
                    file_state = _t("status_in_stock")
                    dot = C("accent")
            except Exception:
                pass
        elif self.filename and os.path.isfile(os.path.join(self.app.cache_dir, self.filename)):
            file_state = _t("status_downloaded")
            dot = C("accent")
        if file_state:
            parts.append(file_state)
        inst = self.app._installed.get(self.name, "pending")
        if inst == "pending":
            parts.append(_t("checking"))
        elif inst is True:
            parts.append(_t("status_installed"))
            dot = C("success")
        elif inst is False:
            parts.append(_t("status_not_installed"))
        sz = self.app._sizes.get(self.name)
        if sz:
            parts.append(_fmt_size(sz))
        try:
            self.status_lbl.configure(text="  ·  ".join(parts) if parts else "—")
        except Exception:
            pass
        self._dot_color = dot
        self._render_dot(self._fill_hex)

    def set_width(self, card_w):
        wrap = max(S(90), int(card_w) - S(112))
        if abs(wrap - self._cwrap) < 2:
            return
        self._cwrap = wrap
        try:
            self.desc_lbl.configure(wraplength=wrap)
            self.name_lbl.configure(wraplength=wrap + S(28))
        except Exception:
            pass

    def set_icon(self, photo):
        self.icon_photo = photo
        try:
            self.icon_lbl.configure(image=photo)
        except Exception:
            pass

    # -- действия -----------------------------------------------------------
    def _open_site(self):
        if self.site:
            import webbrowser
            try:
                webbrowser.open(self.site)
            except Exception as e:
                self.app._log(_t("open_site_fail", e=e), "danger")

    def _install_local(self):
        src_path = resource_path(self.filename)
        if not os.path.isfile(src_path):
            messagebox.showwarning(APP_NAME, f"Файл не найден: {self.filename}", parent=self.app)
            return
        s_args = SILENT_ARGS.get(self.name) if self.app.silent_var.get() else None
        try:
            run_elevated(src_path, args=s_args, wait=True)
        except Exception as e:
            self.app._log(_t("log_error", e=e), "danger")

    def _copy_to_downloads(self):
        src_path = resource_path(self.filename)
        if not os.path.isfile(src_path):
            messagebox.showwarning(APP_NAME, f"Файл не найден: {self.filename}", parent=self.app)
            return
        try:
            os.makedirs(_DOWNLOADS_DIR, exist_ok=True)
            dest = os.path.join(_DOWNLOADS_DIR, self.filename)
            shutil.copy2(src_path, dest)
            self.app._log(_t("log_copied_dl", dest=dest), "success")
            self.app._show_toast(_t("toast_copied"), kind="success")
        except Exception as e:
            self.app._log(_t("log_error", e=e), "danger")


# ===========================================================================
# Основное окно
# ===========================================================================
class InstallCenterApp(tk.Tk):
    def __init__(self):
        global UI_SCALE
        _set_app_user_model_id()
        self.config_data = _load_config()
        _set_lang(self.config_data.get("lang", "ru"))
        self.lang = self.config_data.get("lang", "ru")
        self.theme_choice = self.config_data.get("theme", "dark")
        if self.theme_choice not in ("dark", "light", "system"):
            self.theme_choice = "dark"
        self.real_theme = _resolve_theme(self.theme_choice)

        super().__init__()
        try:
            dpi = float(self.winfo_fpixels("1i"))
        except Exception:
            dpi = 96.0
        UI_SCALE = max(1.0, min(2.5, dpi / 96.0))
        try:
            self.tk.call("tk", "scaling", dpi / 72.0)
        except Exception:
            pass
        _init_fonts(self)

        self.title(APP_NAME)
        self.minsize(S(760), S(580))
        self.configure(bg=PALETTE[self.real_theme]["bg"])
        self.geometry(self._initial_geometry())
        self.protocol("WM_DELETE_WINDOW", self.on_close)
        self._set_window_icon()

        # Состояние
        self.rows = list(PROGRAMS)
        self.selected = set()
        self.running = False
        self._cancel_event = None
        self.auto_clear_var = tk.BooleanVar(value=bool(self.config_data.get("auto_clear", False)))
        self.silent_var = tk.BooleanVar(value=bool(self.config_data.get("silent", False)))
        self._destroyed = False
        self._poll_after = None
        self._search_job = None
        self._layout_job = None
        self._resize_job = None
        self._responsive_job = None
        self._last_resize_w = None
        self._compact_tb = None
        self._compact_header = None
        self._sizes = {}
        self._pending = set()
        self._updated = set()
        self._size_probing = set()
        self._installed = {}
        self._descriptions = _build_descriptions()
        self._card_widgets = {}
        self._cards_frame = None
        self._canvas = None
        self._log_lines = []
        self._log_collapsed = False
        self._toasts = []
        self._settings_win = None
        self._help_win = None
        self._query = ""
        self._cols = 0
        self._last_cw = 0
        self._cwheel_acc = 0
        self._progress_job = None

        # Папка кэша
        cache_dir = self.config_data.get("cache_dir") or DEFAULT_CACHE
        try:
            os.makedirs(cache_dir, exist_ok=True)
        except Exception:
            cache_dir = DEFAULT_CACHE
            try:
                os.makedirs(cache_dir, exist_ok=True)
            except Exception:
                pass
        self.cache_dir = cache_dir

        for row in PROGRAMS:
            sz = _size_for_row(row, self.cache_dir)
            if sz is not None:
                self._sizes[row[0]] = sz

        self.icons = IconProvider(self)
        self._installed_probe_done = False
        self._visible_rows = list(self.rows)
        self._cwheel_accum = 0

        self._build_ui()
        self._apply_filter(reset_scroll=True)
        self._update_selection_ui()
        self._apply_responsive(self.winfo_width() or S(1120))

        self.bind("<Configure>", self._on_root_resize)
        self.bind_all("<MouseWheel>", self._on_mousewheel, add="+")
        self._bind_shortcuts()

        self.after(80, lambda: _apply_titlebar_theme(self, self.real_theme == "dark"))
        # ???????? ????????? ?????? ??? ????? ????????? ????: ????? ??????
        # ????? Windows 11 ????? ???????? ?????? ??????????? ?????? Tk.
        self.after(150, self._refresh_taskbar_icon)
        self.after(200, self._start_installed_probe)
        self.after(300, self._fetch_remote_sizes)

    # ------------------------------------------------------------------
    # Окно, геометрия, иконка
    # ------------------------------------------------------------------
    def _set_window_icon(self):
        if os.path.exists(ICON_ICO):
            try:
                self.iconbitmap(ICON_ICO)
            except Exception:
                pass
        try:
            if os.path.exists(ICON64):
                img = Image.open(ICON64).convert("RGBA").resize((64, 64), Image.LANCZOS)
                self._app_icon_img = ImageTk.PhotoImage(img)
                self.iconphoto(True, self._app_icon_img)
        except Exception:
            self._app_icon_img = None

    def _refresh_taskbar_icon(self):
        """????????? ?????? ???? ????? ??? ??????????? ? ?????? ?????."""
        if getattr(self, "_destroyed", False):
            return
        self._set_window_icon()

    def _initial_geometry(self):
        saved = self.config_data.get("geometry") or ""
        left, top, right, bottom = _work_area(self)
        aw, ah = right - left, bottom - top
        default_w = min(S(1220), aw)
        default_h = min(S(800), ah)
        if _valid_geometry(saved):
            m = re.match(r"^(\d{2,5})x(\d{2,5})(?:([+-]\d{1,5})([+-]\d{1,5}))?$", saved.strip())
            if m:
                w = max(S(760), min(int(m.group(1)), aw))
                h = max(S(580), min(int(m.group(2)), ah))
                if m.group(3) is not None and m.group(4) is not None:
                    x = max(left, min(int(m.group(3)), right - w))
                    y = max(top, min(int(m.group(4)), bottom - h))
                else:
                    x = left + max(0, (aw - w) // 2)
                    y = top + max(0, (ah - h) // 2)
                return "%dx%d+%d+%d" % (w, h, x, y)
        return "%dx%d+%d+%d" % (default_w, default_h, left + max(0, (aw - default_w) // 2), top + max(0, (ah - default_h) // 2))

    def C(self, key):
        return PALETTE[self.real_theme][key]

    # ------------------------------------------------------------------
    # Служебные методы
    # ------------------------------------------------------------------
    def _ui_call(self, func, *args):
        """Безопасно выполнить действие в UI-потоке."""
        if self._destroyed:
            return
        try:
            self.after(0, lambda: None if self._destroyed else func(*args))
        except Exception:
            pass

    def _log(self, text, level="info"):
        if self._destroyed:
            return
        self._log_lines.append((text, level))
        if len(self._log_lines) > 400:
            del self._log_lines[:100]
        try:
            self.log_text.configure(state="normal")
            self.log_text.insert("end", text + "\n", level)
            self.log_text.see("end")
            self.log_text.configure(state="disabled")
        except Exception:
            pass

    def _render_log(self):
        try:
            self.log_text.configure(state="normal")
            self.log_text.delete("1.0", "end")
            for text, level in self._log_lines:
                self.log_text.insert("end", text + "\n", level)
            self.log_text.see("end")
            self.log_text.configure(state="disabled")
        except Exception:
            pass

    def _clear_log(self):
        self._log_lines.clear()
        try:
            self.log_text.configure(state="normal")
            self.log_text.delete("1.0", "end")
            self.log_text.configure(state="disabled")
        except Exception:
            pass

    def _toggle_log(self):
        self._log_collapsed = not self._log_collapsed
        if self._log_collapsed:
            self.log_text.pack_forget()
        else:
            self.log_text.pack(fill="both", expand=True, pady=(S(4), 0))
        self.log_toggle_btn._icon_name = "chevron-up" if self._log_collapsed else "chevron-down"
        self.log_toggle_btn._measure()
        self.log_toggle_btn._render()
        self.log_panel.set_height(40 if self._log_collapsed else LOG_HEIGHT)

    def _set_status(self, text):
        try:
            if hasattr(self, "status_var"):
                self.status_var.set(text)
        except Exception:
            pass

    def _set_status_dot(self, key):
        try:
            C = self.C
            d = S(8)
            photo = _rounded_photo(d, d, d // 2, fill=C(key))
            self.status_dot.configure(image=photo)
            self.status_dot.image = photo
        except Exception:
            pass

    def _show_toast(self, message, duration=2600, kind="info"):
        if self._destroyed:
            return
        try:
            C = self.C
            accent = {"info": C("accent"), "success": C("success"),
                      "danger": C("danger"), "warning": C("warning")}.get(kind, C("accent"))
            icon_name = {"success": "check", "danger": "warning", "warning": "warning"}.get(kind, "info")
            toast = tk.Toplevel(self)
            toast.withdraw()
            toast.wm_overrideredirect(True)
            try:
                toast.attributes("-topmost", True)
            except Exception:
                pass
            outer = tk.Frame(toast, bg=C("border_strong"), padx=1, pady=1)
            outer.pack()
            inner = tk.Frame(outer, bg=C("panel"))
            inner.pack(fill="both", expand=True)
            tk.Frame(inner, bg=accent, width=S(4)).pack(side="left", fill="y")
            icon_photo = _ui_icon(icon_name, S(16), accent, stroke=2.0)
            ic = tk.Label(inner, image=icon_photo, bg=C("panel"), bd=0)
            ic.image = icon_photo
            ic.pack(side="left", padx=(S(12), S(8)), pady=S(10))
            tk.Label(inner, text=message, bg=C("panel"), fg=C("fg"), font=F(9, semi=True)).pack(
                side="left", padx=(0, S(16)), pady=S(10))
            toast.update_idletasks()
            self._toasts = [t for t in self._toasts if t.winfo_exists()]
            offset = 0
            for t in self._toasts:
                offset += t.winfo_reqheight() + S(8)
            w = toast.winfo_reqwidth()
            h = toast.winfo_reqheight()
            x = self.winfo_rootx() + self.winfo_width() - w - S(24)
            y = self.winfo_rooty() + self.winfo_height() - h - S(56) - offset
            toast.geometry("+%d+%d" % (max(0, x), max(0, y)))
            toast.attributes("-alpha", 0.0)
            toast.deiconify()
            self._toasts.append(toast)

            def fade(step, direction):
                try:
                    if not toast.winfo_exists():
                        return
                    alpha = (step / 6.0) if direction > 0 else (1.0 - step / 6.0)
                    toast.attributes("-alpha", max(0.0, min(1.0, alpha)))
                    if step < 6:
                        toast.after(16, lambda: fade(step + 1, direction))
                    elif direction < 0:
                        toast.destroy()
                except Exception:
                    pass

            fade(0, 1)
            toast.after(duration, lambda: fade(0, -1))
        except Exception:
            pass

    # ------------------------------------------------------------------
    # Построение интерфейса
    # ------------------------------------------------------------------
    def _build_ui(self):
        self._build_header()
        self._build_toolbar()
        self._build_statusbar()
        self._build_progress()
        self._build_log_panel()
        self._build_content()

    def _build_header(self):
        C = self.C
        header = tk.Frame(self, bg=C("header"), height=S(72))
        header.pack(fill="x")
        header.pack_propagate(False)
        inner = tk.Frame(header, bg=C("header"))
        inner.pack(fill="both", expand=True, padx=S(24))

        # Кнопки-иконки справа
        btns = tk.Frame(inner, bg=C("header"))
        btns.pack(side="right")
        theme_icon = "sun" if self.real_theme == "dark" else "moon"
        self.theme_btn = Button(btns, self, icon=theme_icon, kind="ghost", icon_size=18,
                                height=34, padx=0, radius=8, min_width=34, command=self.toggle_theme)
        self.theme_btn.pack(side="left", padx=(0, S(2)))
        Tooltip(self.theme_btn, self, _t("tip_theme"))
        self.settings_btn = Button(btns, self, icon="settings", kind="ghost", icon_size=18,
                                   height=34, padx=0, radius=8, min_width=34, command=self.open_settings)
        self.settings_btn.pack(side="left", padx=(0, S(2)))
        Tooltip(self.settings_btn, self, _t("tip_settings"))
        self.help_btn = Button(btns, self, icon="help", kind="ghost", icon_size=18,
                               height=34, padx=0, radius=8, min_width=34, command=self.open_help)
        self.help_btn.pack(side="left")
        Tooltip(self.help_btn, self, _t("tip_help"))

        # Поиск
        self.search = SearchBox(inner, self, width=280, placeholder=_t("search_placeholder"),
                                on_change=self._on_search_change, initial=self._query)
        self.search.pack(side="right", padx=(0, S(12)))

        # Логотип и название
        brand = tk.Frame(inner, bg=C("header"))
        brand.pack(side="left")
        self._header_logo_img = None
        if os.path.exists(ICON64):
            try:
                logo_px = S(36)
                img = Image.open(ICON64).convert("RGBA").resize((logo_px, logo_px), Image.LANCZOS)
                self._header_logo_img = ImageTk.PhotoImage(img)
                tk.Label(brand, image=self._header_logo_img, bg=C("header"), bd=0).pack(
                    side="left", padx=(0, S(12)))
            except Exception:
                self._header_logo_img = None
        title_col = tk.Frame(brand, bg=C("header"))
        title_col.pack(side="left")
        tk.Label(title_col, text=APP_NAME, font=F(16, semi=True), bg=C("header"),
                 fg=C("fg"), anchor="w").pack(anchor="w")
        self.subtitle_lbl = tk.Label(title_col, text=_t("subtitle"), font=F(8),
                                     bg=C("header"), fg=C("fg_muted"), anchor="w")
        self.subtitle_lbl.pack(anchor="w")

        tk.Frame(self, height=max(1, S(1)), bg=C("border")).pack(fill="x")

    def _build_toolbar(self):
        C = self.C
        self._tb_wrap = tk.Frame(self, bg=C("bg"))
        self._tb_wrap.pack(fill="x", padx=S(24), pady=(S(12), S(2)))
        self._tb_wrap.grid_columnconfigure(0, weight=1)

        self._tb_left = tk.Frame(self._tb_wrap, bg=C("bg"))
        self._tb_left.grid(row=0, column=0, sticky="w")
        self._tb_right = tk.Frame(self._tb_wrap, bg=C("bg"))
        self._tb_right.grid(row=0, column=1, sticky="e")

        self.install_btn = Button(self._tb_left, self, text=_t("install_btn"), icon="download",
                                  kind="primary", height=34, padx=14, radius=8, semi=True,
                                  command=self.run_selected)
        self.install_btn.pack(side="left", padx=(0, S(8)))
        self.cancel_btn = Button(self._tb_left, self, text=_t("cancel_btn"), icon="close",
                                 kind="secondary", height=34, padx=12, radius=8,
                                 command=self.cancel_download)
        self.cancel_btn.pack(side="left", padx=(0, S(8)))
        self.cancel_btn.set_enabled(False)
        Tooltip(self.cancel_btn, self, _t("tip_cancel"))
        self.select_all_btn = Button(self._tb_left, self, text=_t("select_all"), kind="secondary",
                                     height=34, padx=12, radius=8, command=lambda: self.set_all(True))
        self.select_all_btn.pack(side="left", padx=(0, S(6)))
        self.deselect_btn = Button(self._tb_left, self, text=_t("deselect_all"), kind="secondary",
                                   height=34, padx=12, radius=8, command=lambda: self.set_all(False))
        self.deselect_btn.pack(side="left", padx=(0, S(6)))
        self.clear_cache_btn = Button(self._tb_left, self, text=_t("clear_cache"), icon="trash",
                                      kind="secondary", height=34, padx=12, radius=8,
                                      command=self.clear_cache)
        self.clear_cache_btn.pack(side="left")

        self.silent_chk = CheckBox(self._tb_right, self, text=_t("silent_install"),
                                   variable=self.silent_var, command=self._save_silent)
        self.silent_chk.pack(side="left", padx=(0, S(14)))
        self.auto_clear_chk = CheckBox(self._tb_right, self, text=_t("delete_after_install"),
                                       variable=self.auto_clear_var, command=self._save_auto_clear)
        self.auto_clear_chk.pack(side="left", padx=(0, S(14)))
        self.count_chip = Chip(self._tb_right, self, text=_t("available_count", n=len(self.rows)))
        self.count_chip.pack(side="left")

    def _build_statusbar(self):
        C = self.C
        self.status_var = tk.StringVar(value=_t("ready"))
        bar = tk.Frame(self, bg=C("panel"), height=S(30))
        bar.pack(side="bottom", fill="x")
        bar.pack_propagate(False)
        self.statusbar = bar
        self.status_dot = tk.Label(bar, bg=C("panel"), bd=0)
        self.status_dot.pack(side="left", padx=(S(24), S(8)))
        self._set_status_dot("accent")
        self.status_lbl = tk.Label(bar, textvariable=self.status_var, font=F(8),
                                   bg=C("panel"), fg=C("fg_secondary"), anchor="w")
        self.status_lbl.pack(side="left")
        tk.Label(bar, text="v" + APP_VERSION, font=F(8), bg=C("panel"),
                 fg=C("fg_muted"), anchor="e").pack(side="right", padx=(S(16), S(24)))
        tk.Frame(self, height=max(1, S(1)), bg=C("border")).pack(side="bottom", fill="x")

    def _build_progress(self):
        self.progress_bar = ProgressBar(self, self, height=4, bg_key="panel", track="border", fill="accent")
        self.progress_bar.pack(side="bottom", fill="x")

    def _build_log_panel(self):
        C = self.C
        self.log_panel = RoundedFrame(self, self, radius=10, fill="surface", border="border",
                                      pad=(12, 8), height=LOG_HEIGHT, bg_key="bg")
        self.log_panel.pack(side="bottom", fill="x", padx=S(24), pady=(S(6), S(10)))
        inner = self.log_panel.inner
        head = tk.Frame(inner, bg=C("surface"))
        head.pack(fill="x")
        tk.Label(head, text=_t("log_title"), font=F(8, semi=True),
                 bg=C("surface"), fg=C("fg_secondary")).pack(side="left")
        self.log_clear_btn = Button(head, self, text=_t("clear_log"), kind="ghost", height=22,
                                    padx=8, radius=6, font_size=8, semi=False, command=self._clear_log)
        self.log_clear_btn.pack(side="right")
        self.log_toggle_btn = Button(head, self, icon="chevron-down", kind="ghost", icon_size=12,
                                     height=22, padx=0, radius=6, min_width=22, command=self._toggle_log)
        self.log_toggle_btn.pack(side="right", padx=(0, S(2)))
        self.log_text = tk.Text(inner, height=3, state="disabled", relief="flat", bd=0,
                                highlightthickness=0, bg=C("surface"), fg=C("fg_secondary"),
                                insertbackground=C("fg"), selectbackground=C("accent"),
                                selectforeground=C("accent_fg"), font=(FONT_MONO, 8),
                                wrap="word", padx=S(2), pady=S(2), spacing1=S(1), spacing3=S(1))
        self.log_text.pack(fill="both", expand=True, pady=(S(4), 0))
        for tag, key in (("info", "fg_secondary"), ("success", "success"),
                         ("danger", "danger"), ("warning", "warning")):
            self.log_text.tag_config(tag, foreground=C(key))
        self._render_log()
        if self._log_collapsed:
            self.log_text.pack_forget()
            self.log_panel.configure(height=S(40))

    def _build_content(self):
        C = self.C
        content = tk.Frame(self, bg=C("bg"))
        content.pack(fill="both", expand=True, padx=S(24), pady=(S(6), S(2)))
        self._content = content
        head = tk.Frame(content, bg=C("bg"))
        head.pack(fill="x", pady=(0, S(4)))
        self.list_header = tk.Label(head, text=_t("available_header"), font=F(10, semi=True),
                                    bg=C("bg"), fg=C("fg"), anchor="w")
        self.list_header.pack(side="left")
        self.refresh_btn = Button(head, self, icon="refresh", kind="ghost", icon_size=14,
                                  height=26, padx=0, radius=6, min_width=26, command=self._manual_refresh)
        self.refresh_btn.pack(side="right")
        Tooltip(self.refresh_btn, self, _t("tip_refresh"))

        body = tk.Frame(content, bg=C("bg"))
        body.pack(fill="both", expand=True)
        self._canvas = tk.Canvas(body, bg=C("bg"), highlightthickness=0, bd=0)
        self._scrollbar = SlimScrollbar(body, self, self._canvas.yview_moveto)
        self._scrollbar.pack(side="right", fill="y", padx=(S(2), 0))
        self._canvas.pack(side="left", fill="both", expand=True)
        self._canvas.configure(yscrollcommand=self._on_yscroll)

        self._cards_frame = tk.Frame(self._canvas, bg=C("bg"))
        self._canvas_window = self._canvas.create_window((0, 0), window=self._cards_frame, anchor="nw")
        self._cards_frame.bind("<Configure>", self._on_cards_configure)
        self._canvas.bind("<Configure>", self._on_canvas_configure)

    def _on_cards_configure(self, event=None):
        try:
            self._canvas.configure(scrollregion=self._canvas.bbox("all"))
        except Exception:
            pass

    def _on_canvas_configure(self, event):
        try:
            self._canvas.itemconfigure(self._canvas_window, width=event.width)
        except Exception:
            pass
        if self._layout_job:
            try:
                self.after_cancel(self._layout_job)
            except Exception:
                pass
        self._layout_job = self.after(40, self._relayout_cards)

    def _on_yscroll(self, first, last):
        try:
            self._scrollbar.update_view(float(first), float(last))
        except Exception:
            pass

    # ------------------------------------------------------------------
    # Адаптивность
    # ------------------------------------------------------------------
    def _on_root_resize(self, event):
        if event.widget is not self:
            return
        w = event.width
        if w == self._last_resize_w:
            return
        self._last_resize_w = w
        if self._responsive_job:
            try:
                self.after_cancel(self._responsive_job)
            except Exception:
                pass
        self._responsive_job = self.after(30, self._apply_responsive)

    # ------------------------------------------------------------------
    # Настройки и закрытие
    # ------------------------------------------------------------------
    def _save_silent(self):
        try:
            self.config_data["silent"] = bool(self.silent_var.get())
            _save_config(self.config_data)
        except Exception:
            pass

    def _save_auto_clear(self):
        try:
            self.config_data["auto_clear"] = bool(self.auto_clear_var.get())
            _save_config(self.config_data)
        except Exception:
            pass

    def _cancel_job(self, attr):
        job = getattr(self, attr, None)
        if job:
            try:
                self.after_cancel(job)
            except Exception:
                pass
        setattr(self, attr, None)

    def on_close(self):
        try:
            geom = self.geometry()
            if geom and self.state() in ("normal", ""):
                self.config_data["geometry"] = geom
                _save_config(self.config_data)
        except Exception:
            pass
        ev = getattr(self, "_cancel_event", None)
        if ev is not None:
            try:
                ev.set()
            except Exception:
                pass
        self._destroyed = True
        for attr in ("_poll_after", "_search_job", "_layout_job", "_resize_job",
                     "_responsive_job", "_progress_job"):
            self._cancel_job(attr)
        for toast in list(getattr(self, "_toasts", [])):
            try:
                toast.destroy()
            except Exception:
                pass
        self._toasts = []
        try:
            self.destroy()
        except Exception:
            pass

    # ------------------------------------------------------------------
    # Тема, язык, перестройка интерфейса
    # ------------------------------------------------------------------
    def _set_theme_choice(self, choice):
        if choice not in ("dark", "light", "system"):
            return
        self.theme_choice = choice
        self.real_theme = _resolve_theme(choice)
        self.config_data["theme"] = choice
        _save_config(self.config_data)
        self._rebuild_main_ui(preserve_scroll=True)

    def toggle_theme(self):
        self._set_theme_choice("light" if self.real_theme == "dark" else "dark")

    def _set_language(self, lang):
        if lang not in LANG_STR or lang == self.lang:
            return
        self.lang = lang
        _set_lang(lang)
        self.config_data["lang"] = lang
        _save_config(self.config_data)
        self._descriptions = _build_descriptions()
        self._rebuild_main_ui(preserve_scroll=True)

    def _rebuild_main_ui(self, preserve_scroll=False):
        if self._destroyed:
            return
        try:
            query = self.search.query()
        except Exception:
            query = self._query
        try:
            frac = float(self._canvas.yview()[0])
        except Exception:
            frac = 0.0
        for attr in ("_search_job", "_layout_job", "_responsive_job"):
            self._cancel_job(attr)
        try:
            self.configure(bg=PALETTE[self.real_theme]["bg"])
        except Exception:
            pass
        _apply_titlebar_theme(self, self.real_theme == "dark")
        for w in list(self.winfo_children()):
            if isinstance(w, tk.Toplevel):
                continue
            try:
                w.destroy()
            except Exception:
                pass
        self._card_widgets = {}
        self._cards_frame = None
        self._empty_frame = None
        self._compact_tb = None
        self._compact_header = None
        self._last_resize_w = None
        self._cols = 0
        self._last_cw = 0
        self._query = (query or "").strip()
        self._toasts = []
        self._build_ui()
        self._apply_filter(reset_scroll=not preserve_scroll)
        self._update_selection_ui()
        self._apply_responsive(self.winfo_width())
        if preserve_scroll and frac > 0 and not self._query:
            self.after(50, lambda: self._safe_yview(frac))

    def _safe_yview(self, frac):
        if self._destroyed:
            return
        try:
            self._canvas.yview_moveto(frac)
        except Exception:
            pass

    def _apply_responsive(self, width=None):
        if self._destroyed:
            return
        try:
            if not self.winfo_exists():
                return
        except Exception:
            return
        if width is None:
            width = self.winfo_width()
        try:
            need_w = self._tb_left.winfo_reqwidth() + self._tb_right.winfo_reqwidth() + S(76)
        except Exception:
            need_w = S(960)
        compact_tb = width < need_w
        if compact_tb != self._compact_tb:
            self._compact_tb = compact_tb
            if compact_tb:
                self._tb_right.grid_configure(row=1, column=0, columnspan=2, sticky="w", pady=(S(10), 0))
            else:
                self._tb_right.grid_configure(row=0, column=1, columnspan=1, sticky="e", pady=0)
        compact_h = width < S(1000)
        if compact_h != self._compact_header:
            self._compact_header = compact_h
            if compact_h:
                self.subtitle_lbl.pack_forget()
                self.search.set_width(200)
            else:
                self.subtitle_lbl.pack(anchor="w")
                self.search.set_width(280)

    # ------------------------------------------------------------------
    # Поиск, фильтрация, выбор
    # ------------------------------------------------------------------
    def _on_search_change(self, text):
        self._query = (text or "").strip()
        if self._search_job:
            try:
                self.after_cancel(self._search_job)
            except Exception:
                pass
        self._search_job = self.after(110, self._run_filter_job)

    def _run_filter_job(self):
        self._search_job = None
        if not self._destroyed:
            self._apply_filter(reset_scroll=True)

    def _filtered_rows(self):
        q = (self._query or "").casefold().strip()
        if not q:
            return list(self.rows)
        tokens = [tok for tok in q.split() if tok]
        result = []
        for row in self.rows:
            name, ref, filename, mode, src, site = row
            desc = self._descriptions.get(name, "")
            hay = " ".join((name, desc, src or "", filename or "")).casefold()
            if all(tok in hay for tok in tokens):
                result.append(row)
        return result

    def _apply_filter(self, reset_scroll=True):
        if self._destroyed or self._cards_frame is None:
            return
        try:
            if not self._cards_frame.winfo_exists():
                return
        except Exception:
            return
        for w in list(self._cards_frame.winfo_children()):
            try:
                w.destroy()
            except Exception:
                pass
        self._card_widgets = {}
        self._empty_frame = None
        C = self.C
        filtered = self._filtered_rows()
        self._visible_rows = filtered

        if not filtered:
            box = tk.Frame(self._cards_frame, bg=C("bg"))
            self._empty_frame = box
            try:
                ic_img = _ui_icon("search", S(42), C("fg_disabled"), stroke=1.6)
                ic = tk.Label(box, image=ic_img, bg=C("bg"), bd=0)
                ic.image = ic_img
                ic.pack()
            except Exception:
                pass
            tk.Label(box, text=_t("empty_title"), font=F(14, semi=True),
                     bg=C("bg"), fg=C("fg")).pack(pady=(S(14), S(4)))
            tk.Label(box, text=_t("empty_hint"), font=F(9),
                     bg=C("bg"), fg=C("fg_muted")).pack()
            Button(box, self, text=_t("reset_search"), kind="secondary", height=32, padx=16,
                   radius=8, font_size=9, semi=False, command=self._reset_search).pack(pady=(S(18), 0))

        for row in filtered:
            try:
                card = ProgramCard(self._cards_frame, self, row)
                self._card_widgets[row[0]] = card
            except Exception:
                pass

        try:
            if self._query:
                self.count_chip.set_text(_t("found_count", n=len(filtered), total=len(self.rows)))
            else:
                self.count_chip.set_text(_t("available_count", n=len(self.rows)))
        except Exception:
            pass
        self._relayout_cards(reset_scroll=reset_scroll)

    def _reset_search(self):
        try:
            self.search.set_query("")
        except Exception:
            pass
        self._query = ""
        self._apply_filter(reset_scroll=True)

    def _relayout_cards(self, reset_scroll=False):
        self._layout_job = None
        if self._destroyed or self._cards_frame is None:
            return
        try:
            if not self._cards_frame.winfo_exists():
                return
        except Exception:
            return
        w = self._canvas.winfo_width()
        if w <= 20:
            rw = self.winfo_width()
            w = max(S(480), (rw if rw > 20 else S(1220)) - S(84))
        gap = S(12)
        minw = S(300)
        cols = int((w + gap) // (minw + gap))
        cols = max(1, min(4, cols))
        self._cols = cols
        self._last_cw = w
        try:
            frac = float(self._canvas.yview()[0])
        except Exception:
            frac = 0.0

        grid = self._cards_frame
        for c in range(6):
            grid.grid_columnconfigure(c, weight=1 if c < cols else 0,
                                      uniform="cards" if c < cols else "")
        try:
            self._canvas.itemconfigure(self._canvas_window, width=w)
        except Exception:
            pass
        cards = [c for c in self._card_widgets.values() if c.winfo_exists()]
        if self._empty_frame is not None and self._empty_frame.winfo_exists():
            for card in cards:
                card.grid_remove()
            self._empty_frame.grid(row=0, column=0, columnspan=cols, sticky="nsew", pady=S(48))
        else:
            col_w = (w - gap * (cols + 1)) // cols
            col_w = max(S(180), col_w)
            for i, card in enumerate(cards):
                r, c = divmod(i, cols)
                card.grid(row=r, column=c, sticky="nsew", padx=gap // 2, pady=gap // 2)
                card.set_width(col_w)
        try:
            self._cards_frame.update_idletasks()
            self._canvas.configure(scrollregion=self._canvas.bbox("all"))
        except Exception:
            pass
        if reset_scroll:
            self._canvas.yview_moveto(0.0)
        elif frac > 0:
            self.after_idle(lambda f=frac: self._safe_yview(f))

    def _toggle_program(self, name):
        if name in self.selected:
            self.selected.discard(name)
        else:
            self.selected.add(name)
        card = self._card_widgets.get(name)
        if card is not None:
            try:
                card.refresh_selection()
            except Exception:
                pass
        self._update_selection_ui()

    def set_all(self, value):
        visible = [r[0] for r in getattr(self, "_visible_rows", self.rows)]
        if value:
            self.selected.update(visible)
        else:
            self.selected.difference_update(visible)
        for name in visible:
            card = self._card_widgets.get(name)
            if card is not None:
                try:
                    card.refresh_selection()
                except Exception:
                    pass
        self._update_selection_ui()

    def _update_selection_ui(self):
        n = len(self.selected)
        try:
            self.install_btn.set_text(_t("install_count", n=n) if n else _t("install_btn"))
            self.install_btn.set_enabled(n > 0 and not self.running)
        except Exception:
            pass
        try:
            ev = getattr(self, "_cancel_event", None)
            self.cancel_btn.set_enabled(bool(self.running and ev is not None and not ev.is_set()))
        except Exception:
            pass
        try:
            self._apply_responsive(self.winfo_width())
        except Exception:
            pass

    # ------------------------------------------------------------------
    # Иконки, статусы, размеры
    # ------------------------------------------------------------------
    def _on_icon_ready(self, name):
        if self._destroyed:
            return
        card = self._card_widgets.get(name)
        if card is None:
            return
        try:
            if card.winfo_exists():
                card.set_icon(self.icons.get(name, S(CARD_ICON)))
        except Exception:
            pass

    def _start_installed_probe(self):
        if self._destroyed:
            return
        for row in self.rows:
            self._installed[row[0]] = "pending"
        for card in list(self._card_widgets.values()):
            try:
                card.refresh_status()
            except Exception:
                pass
        names = [row[0] for row in self.rows]

        def worker():
            for name in names:
                if self._destroyed:
                    return
                try:
                    val = _is_program_installed(name)
                except Exception:
                    val = None
                self._ui_call(self._apply_installed, name, val)

        threading.Thread(target=worker, daemon=True).start()

    def _apply_installed(self, name, value):
        if self._destroyed:
            return
        self._installed[name] = value
        card = self._card_widgets.get(name)
        if card is not None:
            try:
                card.refresh_status()
            except Exception:
                pass

    def _refresh_card_status(self, name):
        card = self._card_widgets.get(name)
        if card is not None:
            try:
                if card.winfo_exists():
                    card.refresh_status()
            except Exception:
                pass

    def _fetch_remote_sizes(self, force=False):
        if self._destroyed:
            return
        targets = []
        resolved = self.config_data.get("resolved") or {}
        for row in self.rows:
            name, ref, filename, mode, _src, _site = row
            if mode == "install" and isinstance(ref, str) and ref.startswith("http"):
                entry = resolved.get(name) or {}
                url = entry.get("url") or ref
                if (force or not self._sizes.get(name)) and name not in self._pending:
                    targets.append((name, url))
        if not targets:
            return
        self._pending = {name for name, _ in targets}
        for name, _ in targets:
            self._updated.discard(name)

        def probe(name, url):
            try:
                req = urllib.Request(url, headers={"User-Agent": "Mozilla/5.0", "Range": "bytes=0-0"})
                with urllib.urlopen(req, timeout=18) as resp:
                    size = None
                    cr = resp.headers.get("Content-Range")
                    if cr and "/" in cr:
                        tail = cr.rsplit("/", 1)[1].strip()
                        if tail.isdigit():
                            size = int(tail)
                    if size is None:
                        clen = resp.headers.get("Content-Length")
                        size = int(clen) if clen and clen.isdigit() else None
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
        if self._destroyed:
            return
        try:
            if self._poll_after:
                self.after_cancel(self._poll_after)
        except Exception:
            pass
        try:
            self._poll_after = self.after(250, self._poll_sizes_once)
        except Exception:
            self._poll_after = None

    def _poll_sizes_once(self):
        self._poll_after = None
        if self._destroyed:
            return
        for name in list(self._updated):
            self._refresh_card_status(name)
            self._updated.discard(name)
        if self._updated or self._pending:
            self._schedule_poll_sizes()

    def _refresh_downloaded(self, name_path):
        try:
            name, path = name_path
            if path and os.path.isfile(path):
                self._sizes[name] = os.path.getsize(path)
                self._refresh_card_status(name)
        except Exception:
            pass

    def _manual_refresh(self):
        if self._destroyed:
            return
        self._updated = set()
        self._pending = set()
        self._start_installed_probe()
        self._fetch_remote_sizes(force=True)
        try:
            self._log(_t("updated_sizes"), "info")
            self._show_toast(_t("updated_sizes"), kind="info")
        except Exception:
            pass

    # ------------------------------------------------------------------
    # Прокрутка и горячие клавиши
    # ------------------------------------------------------------------
    def _on_mousewheel(self, event):
        if self._destroyed:
            return
        try:
            widget = self.winfo_containing(event.x_root, event.y_root)
        except Exception:
            widget = getattr(event, "widget", None)
        if widget is None:
            return
        target = widget
        inside = False
        while target is not None:
            if target is self._cards_frame or target is self._canvas:
                inside = True
                break
            target = getattr(target, "master", None)
        if not inside:
            return
        try:
            first, last = self._canvas.yview()
            if last - first >= 0.999:
                return
            delta = int(getattr(event, "delta", 0) or 0)
            if delta == 0:
                return
            if abs(delta) >= 120:
                step = -int(round(delta / 120.0)) * 3
            else:
                self._cwheel_accum += delta
                if abs(self._cwheel_accum) < 120:
                    return
                step = -1 if self._cwheel_accum > 0 else 1
                self._cwheel_accum = 0
            self._canvas.yview_scroll(step, "units")
        except Exception:
            pass

    def _bind_shortcuts(self):
        for seq in ("<Control-t>", "<Control-T>"):
            self.bind(seq, self._sc_theme)
        self.bind("<Control-comma>", self._sc_settings)
        self.bind("<F1>", self._sc_help)
        self.bind("<F5>", self._sc_refresh)
        self.bind("<Escape>", self._sc_cancel)
        for seq in ("<Control-f>", "<Control-F>"):
            self.bind(seq, self._sc_search)

    def _sc_theme(self, event=None):
        self.toggle_theme()
        return "break"

    def _sc_settings(self, event=None):
        self.open_settings()
        return "break"

    def _sc_help(self, event=None):
        self.open_help()
        return "break"

    def _sc_refresh(self, event=None):
        self._manual_refresh()
        return "break"

    def _sc_cancel(self, event=None):
        self.cancel_download()
        return "break"

    def _sc_search(self, event=None):
        try:
            self.search.focus_entry()
            self.search.entry.selection_range(0, "end")
        except Exception:
            pass
        return "break"


    # ------------------------------------------------------------------
    # Кэш
    # ------------------------------------------------------------------
    def clear_cache(self):
        if self._destroyed:
            return
        if not os.path.isdir(self.cache_dir):
            self._set_status(_t("cache_clear_empty"))
            return
        try:
            entries = os.listdir(self.cache_dir)
        except Exception as e:
            self._set_status(_t("cache_read_fail", e=e))
            return
        if not entries:
            self._set_status(_t("cache_clear_empty"))
            return
        ok = messagebox.askyesno(APP_NAME, _t("cache_clear_ask", dir=self.cache_dir, n=len(entries)), parent=self)
        if not ok:
            return
        try:
            shutil.rmtree(self.cache_dir, ignore_errors=True)
            os.makedirs(self.cache_dir, exist_ok=True)
            self._set_status(_t("cache_cleared"))
            self._log(_t("cache_cleared") + ": " + self.cache_dir, "success")
            self._reset_sizes_and_status()
            self._show_toast(_t("cache_cleared"), kind="success")
        except Exception as e:
            self._set_status(_t("cache_read_fail", e=e))

    def _clear_cache_silent(self):
        try:
            shutil.rmtree(self.cache_dir, ignore_errors=True)
            os.makedirs(self.cache_dir, exist_ok=True)
            self._ui_call(self._after_cache_cleared, None)
        except Exception as e:
            self._ui_call(self._after_cache_cleared, e)

    def _after_cache_cleared(self, err):
        if self._destroyed:
            return
        if err is not None:
            self._log(_t("cache_clear_fail", e=err), "danger")
            return
        self._log(_t("cache_del_after"), "info")
        self._reset_sizes_and_status()

    def _reset_sizes_and_status(self):
        for row in self.rows:
            name = row[0]
            sz = _size_for_row(row, self.cache_dir)
            if sz is not None:
                self._sizes[name] = sz
        for name in list(self._card_widgets):
            self._refresh_card_status(name)

    def _set_cache_dir(self, path):
        self.cache_dir = path
        self.config_data["cache_dir"] = path
        _save_config(self.config_data)
        self._reset_sizes_and_status()

    # ------------------------------------------------------------------
    # Динамические ссылки
    # ------------------------------------------------------------------
    def _resolve_url(self, name, fallback):
        entry = _DYNAMIC_SOURCES.get(name)
        if not entry:
            return fallback
        cache = self.config_data.setdefault("resolved", {})
        if not isinstance(cache, dict):
            cache = {}
            self.config_data["resolved"] = cache
        item = cache.get(name) or {}
        now = time.time()
        try:
            fresh = item.get("url") and (now - float(item.get("ts") or 0) < RESOLVE_TTL)
        except Exception:
            fresh = False
        if fresh:
            return item["url"]
        try:
            kind = entry[0]
            if kind == "github":
                url = _latest_github_asset(entry[1], entry[2])
            elif kind == "vlc":
                url = _latest_vlc_url(entry[1])
            elif kind == "libreoffice":
                url = _latest_libreoffice_url(entry[1])
            else:
                url = _latest_nvidia_url(entry[1])
            if url:
                cache[name] = {"url": url, "ts": now}
                _save_config(self.config_data)
                return url
        except Exception:
            pass
        return item.get("url") or fallback

    # ------------------------------------------------------------------
    # Скачивание и установка
    # ------------------------------------------------------------------
    def cancel_download(self):
        if self._destroyed or not self.running:
            return
        ev = getattr(self, "_cancel_event", None)
        if ev is None or ev.is_set():
            return
        ev.set()
        self._set_status(_t("cancelling"))
        self._set_status_dot("warning")
        self._update_selection_ui()

    def run_selected(self):
        if self._destroyed:
            return
        if not self.selected:
            messagebox.showinfo(APP_NAME, _t("none_selected"), parent=self)
            return
        if self.running:
            messagebox.showwarning(APP_NAME, _t("busy"), parent=self)
            return
        confirm = messagebox.askyesno(APP_NAME, _t("confirm_run", n=len(self.selected)), parent=self)
        if not confirm:
            return
        self.running = True
        self._cancel_event = threading.Event()
        cancel_event = self._cancel_event
        self._update_selection_ui()
        self._set_status(_t("installing"))
        self._set_status_dot("accent")
        self._progress_set(0)

        items = [r for r in self.rows if r[0] in self.selected]
        total = len(items)
        try:
            silent_on = bool(self.silent_var.get())
        except Exception:
            silent_on = False
        try:
            auto_clear = bool(self.auto_clear_var.get())
        except Exception:
            auto_clear = False

        def worker():
            cancelled = False
            try:
                for i, (name, ref, filename, mode, _src, _site) in enumerate(items):
                    if self._destroyed:
                        return
                    if cancel_event.is_set():
                        cancelled = True
                        break
                    self._ui_call(self._log, _t("log_start", i=i + 1, total=total, name=name), "info")
                    base = i / float(total) * 100.0
                    span = 100.0 / total
                    s_args = (SILENT_ARGS.get(name) or None) if silent_on else None

                    if mode == "download":
                        src_path = resource_path(filename)
                        os.makedirs(_DOWNLOADS_DIR, exist_ok=True)
                        dest = os.path.join(_DOWNLOADS_DIR, filename)
                        self._ui_call(self._set_status, _t("log_copying", name=name, i=i + 1, total=total))
                        shutil.copy2(src_path, dest)
                        self._ui_call(self._log, _t("log_copied_dl", dest=dest), "success")
                        self._ui_call(self._refresh_downloaded, (name, dest))
                        self._ui_call(self._progress_set, base + span)
                        continue

                    if mode == "local_install":
                        src_path = resource_path(filename)
                        self._ui_call(self._set_status, _t("status_start_local", name=name, i=i + 1, total=total))
                        self._ui_call(self._log, _t("log_installer", path=src_path), "info")
                        if cancel_event.is_set():
                            cancelled = True
                            break
                        if s_args:
                            rc = run_elevated(src_path, args=s_args, wait=True)
                            if rc not in (0, None):
                                self._ui_call(self._log, _t("log_silent_fallback", name=name), "warning")
                                run_elevated(src_path)
                        else:
                            run_elevated(src_path)
                        self._ui_call(self._progress_set, base + span)
                        continue

                    self._ui_call(self._set_status, _t("status_downloading", name=name, i=i + 1, total=total))

                    def make_progress(idx, nm, base_v, span_v, total_v):
                        def cb(fraction):
                            self._ui_call(self._set_status, _t("status_download_pct", name=nm,
                                                               pct=f"{(idx + fraction) / total_v:.0%}"))
                            self._ui_call(self._progress_set, base_v + span_v * fraction)
                        return cb

                    ref_url = self._resolve_url(name, ref)
                    if cancel_event.is_set():
                        cancelled = True
                        break
                    path = download(ref_url, self.cache_dir, filename,
                                    progress=make_progress(i, name, base, span, total),
                                    cancel_event=cancel_event)
                    self._ui_call(self._log, _t("log_downloaded", file=os.path.basename(path)), "success")
                    self._ui_call(self._refresh_downloaded, (name, path))
                    if cancel_event.is_set():
                        cancelled = True
                        break
                    self._ui_call(self._set_status, _t("status_start_install", name=name))
                    if s_args:
                        rc = run_elevated(path, args=s_args, wait=True)
                        if rc not in (0, None):
                            self._ui_call(self._log, _t("log_silent_fallback", name=name), "warning")
                            run_elevated(path)
                    else:
                        run_elevated(path)
                    self._ui_call(self._progress_set, base + span)
            except DownloadCancelled:
                cancelled = True
            except Exception as e:
                if cancel_event.is_set():
                    cancelled = True
                else:
                    self._ui_call(self._log, _t("log_error", e=e), "danger")
            finally:
                if auto_clear and not cancelled and not self._destroyed:
                    self._clear_cache_silent()
                self._ui_call(self._on_run_finished, cancelled)

        threading.Thread(target=worker, daemon=True).start()

    def _on_run_finished(self, cancelled=False):
        if self._destroyed:
            return
        self.running = False
        self._cancel_event = None
        self._update_selection_ui()
        if cancelled:
            self._set_status(_t("cancelled"))
            self._set_status_dot("warning")
            self._log(_t("log_cancelled"), "warning")
        else:
            self._set_status(_t("ready"))
            self._log(_t("log_done_all"), "info")
        self._progress_job = self.after(900, self._progress_hide)
        self.after(1600, self._start_installed_probe)

    def _progress_show(self, value=0):
        self._progress_set(value)

    def _progress_set(self, value):
        if self._destroyed:
            return
        try:
            self.progress_bar.set(value)
        except Exception:
            pass

    def _progress_hide(self):
        self._progress_job = None
        if self._destroyed:
            return
        try:
            self.progress_bar.set(0)
        except Exception:
            pass


    # ------------------------------------------------------------------
    # Диалоговые окна
    # ------------------------------------------------------------------
    def _dialog_geometry(self, win, key, dw, dh, minw, minh):
        try:
            left, top, right, bottom = _work_area(win)
        except Exception:
            left, top, right, bottom = 0, 0, win.winfo_screenwidth(), win.winfo_screenheight()
        aw, ah = right - left, bottom - top
        dw, dh, minw, minh = S(dw), S(dh), S(minw), S(minh)
        saved = self.config_data.get(key) or ""
        if _valid_geometry(saved):
            m = re.match(r"^(\d{2,5})x(\d{2,5})(?:([+-]\d{1,5})([+-]\d{1,5}))?$", saved.strip())
            if m:
                w = max(minw, min(int(m.group(1)), aw))
                h = max(minh, min(int(m.group(2)), ah))
                if m.group(3) is not None and m.group(4) is not None:
                    x = max(left, min(int(m.group(3)), right - w))
                    y = max(top, min(int(m.group(4)), bottom - h))
                else:
                    x = left + max(0, (aw - w) // 2)
                    y = top + max(0, (ah - h) // 2)
                return "%dx%d+%d+%d" % (w, h, x, y)
        return _center_geometry(win, dw, dh)

    def _save_dialog_geometry(self, win, key):
        try:
            g = win.geometry()
            if g and win.state() in ("normal", ""):
                self.config_data[key] = g
                _save_config(self.config_data)
        except Exception:
            pass

    def open_help(self):
        if self._destroyed:
            return
        existing = getattr(self, "_help_win", None)
        if existing is not None:
            try:
                if existing.winfo_exists():
                    existing.deiconify()
                    existing.lift()
                    existing.focus_set()
                    return
            except Exception:
                pass
        C = self.C
        win = tk.Toplevel(self)
        self._help_win = win
        win.title(_t("help_title") + " — " + APP_NAME)
        win.configure(bg=C("bg"))
        win.transient(self)
        win.minsize(S(480), S(440))
        win.geometry(self._dialog_geometry(win, "help_geometry", 560, 600, 480, 440))
        win.resizable(True, True)
        _apply_titlebar_theme(win, self.real_theme == "dark")

        def on_close():
            self._save_dialog_geometry(win, "help_geometry")
            self._help_win = None
            try:
                win.grab_release()
            except Exception:
                pass
            try:
                win.destroy()
            except Exception:
                pass

        win.protocol("WM_DELETE_WINDOW", on_close)

        outer = tk.Frame(win, bg=C("bg"))
        outer.pack(fill="both", expand=True)

        head = tk.Frame(outer, bg=C("bg"))
        head.pack(fill="x", padx=S(24), pady=(S(20), S(12)))
        self._help_logo_img = None
        try:
            if os.path.exists(ICON64):
                px = S(42)
                img = Image.open(ICON64).convert("RGBA").resize((px, px), Image.LANCZOS)
                self._help_logo_img = ImageTk.PhotoImage(img)
                tk.Label(head, image=self._help_logo_img, bg=C("bg"), bd=0).pack(side="left", padx=(0, S(12)))
        except Exception:
            self._help_logo_img = None
        title_col = tk.Frame(head, bg=C("bg"))
        title_col.pack(side="left", fill="x", expand=True)
        tk.Label(title_col, text=_t("help_title"), font=F(18, semi=True), bg=C("bg"), fg=C("fg"), anchor="w").pack(anchor="w")
        tk.Label(title_col, text=APP_NAME + "  ·  v" + APP_VERSION, font=F(9), bg=C("bg"), fg=C("fg_muted"), anchor="w").pack(anchor="w", pady=(S(1), 0))

        card = RoundedFrame(outer, self, radius=12, fill="surface", border="border", border_w=1,
                            pad=(18, 16), bg_key="bg")
        card.pack(fill="both", expand=True, padx=S(24), pady=(0, S(4)))
        panel = ScrollPanel(card.inner, self, bg_key="surface")
        panel.pack(fill="both", expand=True)
        body = panel.body
        wrap_labels = []
        blocks = [b.strip() for b in _t("help_text").split("\n\n") if b.strip()]

        def add_help_label(text, first=False, bullet=False):
            if bullet:
                lbl = tk.Label(body, text=text, font=F(9), bg=C("surface"), fg=C("fg_secondary"),
                               anchor="w", justify="left")
                lbl.pack(fill="x", padx=S(2), pady=(0, S(6)))
            else:
                lbl = tk.Label(body, text=text, font=F(10 if first else 9, semi=first),
                               bg=C("surface"), fg=C("fg") if first else C("fg_secondary"),
                               anchor="w", justify="left")
                lbl.pack(fill="x", padx=S(2), pady=(0, S(12)))
            wrap_labels.append(lbl)
            return lbl

        for bi, block in enumerate(blocks):
            lines = [ln.strip() for ln in block.split("\n") if ln.strip()]
            intro = [ln for ln in lines if not ln.startswith("•")]
            bullets = [ln for ln in lines if ln.startswith("•")]
            if intro:
                add_help_label(" ".join(intro), first=(bi == 0))
            if bullets:
                txt = "\n".join("•  " + ln.lstrip("• ").strip() for ln in bullets)
                lbl = add_help_label(txt, bullet=True)
                lbl.pack_configure(pady=(0, S(12)))

        def update_wrap(event=None):
            w = panel.canvas.winfo_width()
            if w <= 40:
                w = S(440)
            wrap = max(S(180), w - S(10))
            for lbl in wrap_labels:
                try:
                    lbl.configure(wraplength=wrap)
                except Exception:
                    pass

        panel.canvas.bind("<Configure>", update_wrap, add="+")
        win.bind("<MouseWheel>", panel.scroll_wheel, add="+")

        footer = tk.Frame(outer, bg=C("bg"))
        footer.pack(fill="x", padx=S(24), pady=(S(10), S(18)))
        Button(footer, self, text=_t("close"), kind="primary", height=34, padx=24, radius=8,
               command=on_close).pack(side="right")
        tk.Label(footer, text="© " + APP_NAME, font=F(8), bg=C("bg"), fg=C("fg_muted")).pack(side="left")

        try:
            win.update_idletasks()
            update_wrap()
            win.grab_set()
        except Exception:
            pass
        win.focus_set()
        win.wait_window()
        self._help_win = None

    def open_settings(self):
        if self._destroyed:
            return
        existing = getattr(self, "_settings_win", None)
        if existing is not None:
            try:
                if existing.winfo_exists():
                    existing.deiconify()
                    existing.lift()
                    existing.focus_set()
                    return
            except Exception:
                pass
        C = self.C
        win = tk.Toplevel(self)
        self._settings_win = win
        win.title(_t("settings_title") + " — " + APP_NAME)
        win.configure(bg=C("bg"))
        win.transient(self)
        win.minsize(S(480), S(520))
        win.geometry(self._dialog_geometry(win, "settings_geometry", 540, 680, 480, 520))
        win.resizable(True, True)
        _apply_titlebar_theme(win, self.real_theme == "dark")
        reopen = {"flag": False}

        def on_close():
            self._save_dialog_geometry(win, "settings_geometry")
            try:
                win.grab_release()
            except Exception:
                pass
            try:
                win.destroy()
            except Exception:
                pass

        win.protocol("WM_DELETE_WINDOW", on_close)

        outer = tk.Frame(win, bg=C("bg"))
        outer.pack(fill="both", expand=True)

        head = tk.Frame(outer, bg=C("bg"))
        head.pack(fill="x", padx=S(24), pady=(S(18), S(4)))
        tk.Label(head, text=_t("settings_title"), font=F(18, semi=True), bg=C("bg"),
                 fg=C("fg"), anchor="w").pack(anchor="w")
        tk.Label(head, text=_t("subtitle"), font=F(9), bg=C("bg"),
                 fg=C("fg_muted"), anchor="w").pack(anchor="w", pady=(S(1), 0))

        footer = tk.Frame(outer, bg=C("bg"))
        footer.pack(side="bottom", fill="x", padx=S(24), pady=(S(8), S(16)))
        Button(footer, self, text=_t("close"), kind="primary", height=34, padx=24, radius=8,
               command=on_close).pack(side="right")
        tk.Label(footer, text="v" + APP_VERSION, font=F(8), bg=C("bg"),
                 fg=C("fg_muted")).pack(side="left")

        panel = ScrollPanel(outer, self, bg_key="bg")
        panel.pack(fill="both", expand=True, padx=(S(20), S(10)), pady=(S(4), 0))
        body = panel.body
        wrap_labels = []
        pad_x = S(4)

        def section(text, first=False):
            lbl = tk.Label(body, text=text, font=F(11, semi=True), bg=C("bg"), fg=C("fg"), anchor="w")
            lbl.pack(fill="x", padx=pad_x, pady=((S(2) if first else S(16)), S(8)))
            return lbl

        def make_card(pady=(0, 0), bg_key="surface"):
            card = RoundedFrame(body, self, radius=10, fill=bg_key, border="border", border_w=1,
                                pad=(16, 12), bg_key="bg", autosize=True)
            card.pack(fill="x", padx=pad_x, pady=pady)
            return card

        # --- Оформление ---
        section(_t("appearance"), first=True)
        theme_card = make_card()
        theme_var = tk.StringVar(value=self.theme_choice)

        def on_theme_change():
            new = theme_var.get()
            if new == self.theme_choice:
                return
            reopen["flag"] = True
            self._set_theme_choice(new)
            on_close()

        for val, key in (("dark", "theme_dark_label"), ("light", "theme_light_label"),
                         ("system", "theme_system_label")):
            RadioRow(theme_card.inner, self, _t(key), val, theme_var, command=on_theme_change,
                     height=36).pack(fill="x")

        # --- Язык ---
        section(_t("lang"))
        lang_card = make_card()
        lang_var = tk.StringVar(value=self.lang)

        def on_lang_change():
            new = lang_var.get()
            if new == self.lang:
                return
            reopen["flag"] = True
            self._set_language(new)
            on_close()

        for val, key in (("ru", "lang_ru"), ("en", "lang_en")):
            RadioRow(lang_card.inner, self, _t(key), val, lang_var, command=on_lang_change,
                     height=36).pack(fill="x")

        # --- Кэш ---
        section(_t("cache_folder"))
        cache_card = make_card()
        cache_lbl = tk.Label(cache_card.inner, text=self.cache_dir, font=F(9), bg=C("surface"),
                             fg=C("fg_secondary"), anchor="w", justify="left")
        cache_lbl.pack(fill="x")
        wrap_labels.append(cache_lbl)
        cache_row = tk.Frame(cache_card.inner, bg=C("surface"))
        cache_row.pack(fill="x", pady=(S(12), 0))

        def choose_cache():
            d = filedialog.askdirectory(title=_t("choose_cache"), initialdir=self.cache_dir, parent=win)
            if not d:
                return
            try:
                os.makedirs(d, exist_ok=True)
            except Exception:
                messagebox.showerror(APP_NAME, _t("create_folder_fail"), parent=win)
                return
            self._set_cache_dir(d)
            cache_lbl.configure(text=d)
            try:
                cache_card.fit_height()
            except Exception:
                pass
            self._log(_t("cache_changed", d=d), "info")

        def reset_cache():
            self._set_cache_dir(DEFAULT_CACHE)
            cache_lbl.configure(text=DEFAULT_CACHE)
            try:
                cache_card.fit_height()
            except Exception:
                pass
            self._log(_t("cache_reset"), "info")

        Button(cache_row, self, text=_t("choose_folder"), kind="secondary", height=32, padx=12,
               radius=8, icon="folder", icon_size=13, font_size=9, semi=False,
               command=choose_cache).pack(side="left")
        Button(cache_row, self, text=_t("default"), kind="secondary", height=32, padx=12,
               radius=8, font_size=9, semi=False, command=reset_cache).pack(side="left", padx=(S(8), 0))

        # --- Обновления ---
        section(_t("updates"))
        upd_card = make_card()
        tk.Label(upd_card.inner, text=_t("updates_current", ver=APP_VERSION), font=F(9),
                 bg=C("surface"), fg=C("fg"), anchor="w").pack(fill="x")
        upd_row = tk.Frame(upd_card.inner, bg=C("surface"))
        upd_row.pack(fill="x", pady=(S(10), 0))
        upd_status = tk.Label(upd_card.inner, text="", font=F(8), bg=C("surface"),
                              fg=C("fg_muted"), anchor="w", justify="left")
        upd_status.pack(fill="x", pady=(S(10), 0))
        wrap_labels.append(upd_status)
        state = {"open": None, "busy": False}

        def refit_upd():
            try:
                upd_card.fit_height()
            except Exception:
                pass

        def open_release():
            url = state.get("open")
            if url:
                try:
                    import webbrowser
                    webbrowser.open(url)
                except Exception:
                    pass

        def do_check_updates():
            if state["busy"]:
                return
            state["busy"] = True
            upd_check.set_enabled(False)
            upd_open.set_enabled(False)
            upd_status.configure(text=_t("updates_checking"), fg=self.C("fg_muted"))
            try:
                upd_card.fit_height()
            except Exception:
                pass
            result = {}

            def worker():
                try:
                    result["found"] = _find_update(APP_VERSION, _fetch_releases())
                except Exception as e:
                    result["err"] = e

            def apply_result():
                state["busy"] = False
                try:
                    upd_check.set_enabled(True)
                except Exception:
                    pass
                if result.get("err") is not None:
                    upd_status.configure(text=_t("updates_error"), fg=self.C("danger"))
                    refit_upd()
                    return
                found = result.get("found")
                if not found:
                    upd_status.configure(text=_t("updates_none"), fg=self.C("success"))
                    refit_upd()
                    return
                tag, html, _asset = found
                state["open"] = html
                upd_status.configure(text=_t("updates_available", tag=tag), fg=self.C("success"))
                refit_upd()
                if html:
                    upd_open.set_enabled(True)

            def poll():
                try:
                    if not win.winfo_exists():
                        return
                except Exception:
                    return
                if "found" in result or "err" in result:
                    apply_result()
                else:
                    try:
                        win.after(150, poll)
                    except Exception:
                        pass

            threading.Thread(target=worker, daemon=True).start()
            try:
                win.after(150, poll)
            except Exception:
                pass

        upd_open = Button(upd_row, self, text=_t("updates_open"), kind="ghost", height=32, padx=10,
                          radius=8, icon="external", icon_size=12, font_size=9, semi=False,
                          command=open_release)
        upd_open.pack(side="right")
        upd_open.set_enabled(False)
        upd_check = Button(upd_row, self, text=_t("check_updates"), kind="secondary", height=32,
                           padx=12, radius=8, icon="refresh", icon_size=13, font_size=9, semi=False,
                           command=do_check_updates)
        upd_check.pack(side="left")

        # --- О программе ---
        section(_t("about"))
        about_card = make_card()
        about_lbl = tk.Label(about_card.inner, text=_t("about_text"), font=F(9), bg=C("surface"),
                             fg=C("fg_secondary"), anchor="w", justify="left")
        about_lbl.pack(fill="x")
        wrap_labels.append(about_lbl)
        tk.Label(about_card.inner, text=APP_NAME + "  ·  v" + APP_VERSION, font=F(8),
                 bg=C("surface"), fg=C("fg_muted"), anchor="w").pack(fill="x", pady=(S(8), 0))
        tk.Frame(body, bg=C("bg"), height=S(18)).pack()

        def update_wrap(event=None):
            w = panel.canvas.winfo_width()
            if w <= 40:
                w = S(440)
            wrap = max(S(180), w - S(80))
            for lbl in wrap_labels:
                try:
                    lbl.configure(wraplength=wrap)
                except Exception:
                    pass
            for card in (theme_card, lang_card, cache_card, upd_card, about_card):
                try:
                    card.fit_height()
                except Exception:
                    pass

        panel.canvas.bind("<Configure>", update_wrap, add="+")
        win.bind("<MouseWheel>", panel.scroll_wheel, add="+")

        try:
            win.update_idletasks()
            update_wrap()
            win.grab_set()
        except Exception:
            pass
        win.focus_set()
        win.wait_window()
        self._settings_win = None
        if reopen["flag"] and not self._destroyed:
            self.after(20, self.open_settings)


def _apply_titlebar_theme(win, dark):
    """Тёмная/светлая системная строка заголовка (Windows 10 1809+ / Windows 11)."""
    if os.name != "nt":
        return
    try:
        import ctypes
        win.update_idletasks()
        hwnd = ctypes.windll.user32.GetParent(win.winfo_id())
        if not hwnd:
            hwnd = win.winfo_id()
        value = ctypes.c_int(1 if dark else 0)
        for attr in (20, 19):
            try:
                res = ctypes.windll.dwmapi.DwmSetWindowAttribute(
                    hwnd, attr, ctypes.byref(value), ctypes.sizeof(value))
            except Exception:
                res = -1
            if res == 0:
                break
    except Exception:
        pass


def _set_app_user_model_id(app_id="Serjio.InstallCenter"):
    """Явный AppUserModelID процесса.

    Без него Windows объединяет окно Tk в общую группу (в панели задач
    показывается иконка Tk «перо» или Python вместо иконки приложения).
    С явным идентификатором панель задач и меню «Пуск» берут иконку окна
    (icon64.png / app.ico).
    """
    if os.name != "nt":
        return
    try:
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(app_id)
    except Exception:
        pass


def main():
    app = InstallCenterApp()
    app.mainloop()


if __name__ == "__main__":
    main()
