# -*- coding: utf-8 -*-
"""Backend-мост: ядро логики (core.logic) -> QML.

ProgramItem — QObject-карточка программы (точечные свойства с notify).
Backend — состояние (тема/язык/поиск/прогресс/журнал/настройки) и действия
(установка/отмена/кэш/обновления/подгрузка размеров и иконок).
Потоковый ввод-вывод маршалигится в GUI-поток через сигналы (queued connection).
"""
import os
import io
import time
import json
import re
import shutil
import threading
import urllib.request as urllib
from urllib.parse import urljoin
from urllib.error import HTTPError

from PySide6.QtCore import QObject, Property, Signal, Slot, QUrl
from PySide6.QtGui import QIcon

from core import logic as L

ICON_URL_TTL = 6 * 3600


def _brand(name):
    c = L.BRAND_COLORS.get(name)
    if c and len(c) >= 3:
        return c[0], c[1], c[2]
    return "#0b7ad6", "#1a8ae8", "#ffffff"


def _icon_urls(name):
    urls = []
    ov = getattr(L, "ICON_OVERRIDES", {}).get(name)
    if ov:
        urls.append(ov)
    site = ""
    for row in L.PROGRAMS:
        if row[0] == name:
            site = row[5] or ""
            break
    import re
    host = re.sub(r"^https?://", "", site).split("/")[0]
    if host:
        urls.append("https://www.google.com/s2/favicons?domain=%s&sz=128" % host)
        urls.append("https://icons.duckduckgo.com/ip3/%s.ico" % host)
    return urls


class ProgramItem(QObject):
    """Одна карточка программы."""
    changed = Signal()
    selectedChanged = Signal()

    def __init__(self, row, backend):
        super().__init__()
        self._b = backend
        (self._name, self._ref, self._filename, self._mode,
         self._src, self._site) = row
        self._selected = False
        self._installed = None
        self._size = None

    def g_name(self):     return self._name
    def g_desc(self):     return self._b.descriptions.get(self._name, "")
    def g_site(self):     return self._site
    def g_selected(self): return self._selected
    def g_mode(self):     return self._mode
    def g_letter(self):   return (self._name[0].upper() if self._name else "?")
    def g_color1(self):   return _brand(self._name)[0]
    def g_color2(self):   return _brand(self._name)[1]

    def g_iconpath(self):
        return self._b.icon_path(self._name)

    def g_hasicon(self):
        return bool(self._b.icon_path(self._name))

    def g_installed_state(self):
        return -1 if self._installed is None else (1 if self._installed else 0)

    def _status_parts(self):
        """Как в эталоне: [файл] · [установка] · [размер], плюс цвет точки."""
        import os as _os
        parts = []
        dot = "muted"
        if self._mode in ("download", "local_install") and self._filename:
            try:
                if _os.path.isfile(L.resource_path(self._filename)):
                    parts.append(self._b.t("status_in_stock")); dot = "accent"
            except Exception:
                pass
        elif self._filename and _os.path.isfile(
                _os.path.join(self._b.cache_dir, self._filename)):
            parts.append(self._b.t("status_downloaded")); dot = "accent"
        if self._installed is None:
            parts.append(self._b.t("checking"))
        elif self._installed is True:
            parts.append(self._b.t("status_installed")); dot = "success"
        elif self._installed is False:
            parts.append(self._b.t("status_not_installed"))
        if self._size:
            parts.append(L._fmt_size(self._size))
        return parts, dot

    def g_status(self):
        parts, _ = self._status_parts()
        return "  ·  ".join(parts) if parts else "—"

    def g_dotColor(self):
        return self._status_parts()[1]

    def g_size(self):
        return L._fmt_size(self._size) if self._size else ""

    # --- кнопка действия на карточке ---
    def g_actionText(self):
        if self._mode == "local_install":
            return self._b.t("install_short")
        if self._mode == "download":
            return self._b.t("download_short")
        return self._b.t("open_site")

    def g_actionIcon(self):
        return "\uE896" if self._mode in ("download", "local_install") else "\uE8A7"

    def g_actionKind(self):
        if self._mode == "local_install":
            return "primary"
        if self._mode == "download":
            return "secondary"
        return "ghost"

    @Slot()
    def doAction(self):
        if self._mode == "install":
            self.openSite()
        elif self._mode == "download":
            self._b.copyToDownloads(self._name)
        elif self._mode == "local_install":
            self._b.installLocal(self._name)

    @Slot()
    def toggle(self):
        if self._b._running:
            return
        self._selected = not self._selected
        self.selectedChanged.emit()
        self._b._selection_changed()

    @Slot()
    def openSite(self):
        import webbrowser
        try:
            webbrowser.open(self._site)
        except Exception:
            pass

    def set_installed(self, val):
        if self._installed != val:
            self._installed = val
            self.changed.emit()

    def set_size(self, val):
        if self._size != val:
            self._size = val
            self.changed.emit()

    def notify(self):
        self.changed.emit()

    name = Property(str, g_name, constant=True)
    description = Property(str, g_desc, notify=changed)
    website = Property(str, g_site, constant=True)
    installedState = Property(int, g_installed_state, notify=changed)
    selected = Property(bool, g_selected, notify=selectedChanged)
    mode = Property(str, g_mode, constant=True)
    letter = Property(str, g_letter, constant=True)
    color1 = Property(str, g_color1, constant=True)
    color2 = Property(str, g_color2, constant=True)
    iconPath = Property(str, g_iconpath, notify=changed)
    hasIcon = Property(bool, g_hasicon, notify=changed)
    statusText = Property(str, g_status, notify=changed)
    sizeText = Property(str, g_size, notify=changed)
    dotColor = Property(str, g_dotColor, notify=changed)
    actionText = Property(str, g_actionText, constant=True)
    actionIcon = Property(str, g_actionIcon, constant=True)
    actionKind = Property(str, g_actionKind, constant=True)


class Backend(QObject):
    # --- сигналы для QML ---
    themeChanged = Signal()
    langChanged = Signal()
    programsChanged = Signal()
    selectionChanged = Signal()
    statusChanged = Signal()
    progressChanged = Signal()
    currentChanged = Signal()          # текущая программа/процент/фаза загрузки
    installingChanged = Signal()
    logsChanged = Signal()
    toastRequested = Signal(str, str)          # (message, kind)
    updateStatusChanged = Signal()
    silentChanged = Signal()
    autoClearChanged = Signal()
    cacheDirChanged = Signal()

    # --- маршалинг из worker-потоков (queued -> GUI) ---
    _sig_progress = Signal(float)
    _sig_current = Signal(str, str, float)   # (name, phase, percent) — прогресс-бар
    _sig_status = Signal(str)
    _sig_log = Signal(str, str)
    _sig_download_done = Signal(str, str)
    _sig_install_done = Signal(bool, bool)  # cancelled, had_errors
    _sig_icon_done = Signal(str)
    _sig_size_done = Signal(str, int)
    _sig_update_done = Signal(bool, str, str, str)  # (found, tag, url, err)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._destroyed = False
        self._cfg_lock = threading.RLock()
        self.cfg = L._load_config()
        self._lang = self.cfg.get("lang", "ru")
        L._set_lang(self._lang)
        self._theme_choice = self.cfg.get("theme", "dark")
        if self._theme_choice not in ("dark", "light", "system"):
            self._theme_choice = "dark"
        self._real_theme = L._resolve_theme(self._theme_choice)
        self._search = ""
        self.descriptions = L._build_descriptions()
        self.cache_dir = self.cfg.get("cache_dir") or L.DEFAULT_CACHE
        try:
            os.makedirs(self.cache_dir, exist_ok=True)
        except Exception:
            pass

        self._logs = []          # [{text, kind}]
        self._silent = bool(self.cfg.get("silent", False))
        self._auto_clear = bool(self.cfg.get("auto_clear", False))

        # размеры из локального кэша + config (показываем сразу)
        self._sizes = {}
        for row in L.PROGRAMS:
            sz = L._size_for_row(row, self.cache_dir)
            if sz is not None:
                self._sizes[row[0]] = sz
        cs = self.cfg.get("sizes")
        if isinstance(cs, dict):
            for n, s in cs.items():
                if n not in self._sizes:
                    try:
                        self._sizes[n] = int(s)
                    except (TypeError, ValueError):
                        pass

        self._items = [ProgramItem(row, self) for row in L.PROGRAMS]
        self._by_name = {it.g_name(): it for it in self._items}
        self._running = False
        self._cancel_event = None
        if self._running:
            self._status = self.t("cancelling" if self._cancel_event and self._cancel_event.is_set()
                                  else "installing")
        else:
            self._status = self.t("ready")
        self._progress = 0.0
        # текущая загружаемая/устанавливаемая программа (для прогресс-бара)
        self._current_name = ""
        self._current_percent = 0.0
        self._current_phase = ""       # "download" / "install" / "copy"

        # обновления
        self._checking_updates = False
        self._update_status = ""
        self._update_url = ""
        self._update_tag = ""

        # маршалинг-соединения
        self._sig_progress.connect(self._on_progress)
        self._sig_current.connect(self._on_current)
        self._sig_status.connect(self._on_status)
        self._sig_log.connect(self._on_log)
        self._sig_download_done.connect(self._on_download_done)
        self._sig_install_done.connect(self._on_install_done)
        self._sig_icon_done.connect(self._on_icon_done)
        self._sig_size_done.connect(self._on_size_done)
        self._sig_update_done.connect(self._on_update_done)

    # ================= свойства =================
    def g_isDark(self):     return self._real_theme == "dark"
    def g_themeChoice(self): return self._theme_choice
    def g_lang(self):       return self._lang
    def g_search(self):     return self._search
    def g_version(self):    return L.APP_VERSION
    def g_appName(self):    return L.APP_NAME
    def g_status(self):     return self._status
    def g_progress(self):   return self._progress
    def g_installing(self): return self._running
    def g_currentName(self):    return self._current_name
    def g_currentPercent(self): return self._current_percent
    def g_currentPhase(self):   return self._current_phase
    def g_total(self):      return len(self._items)
    def g_silent(self):     return self._silent
    def g_autoClear(self):  return self._auto_clear
    def g_cacheDir(self):   return self.cache_dir
    def g_checkingUpdates(self): return self._checking_updates
    def g_updateStatus(self):   return self._update_status
    def g_updateUrl(self):      return self._update_url

    def _save_cfg(self, updates=None):
        with self._cfg_lock:
            if updates:
                self.cfg.update(updates)
            L._save_config(self.cfg)

    def g_selectedCount(self):
        return sum(1 for it in self._items if it.g_selected())

    def g_visibleCount(self):
        return len(self.g_programs())

    def g_programs(self):
        q = (self._search or "").casefold().strip()
        if not q:
            return list(self._items)
        tokens = [t for t in q.split() if t]
        out = []
        for it in self._items:
            hay = " ".join((it.g_name(), it.g_desc(), it._src or "",
                            it._filename or "")).casefold()
            if all(t in hay for t in tokens):
                out.append(it)
        return out

    def g_logs(self):
        return list(self._logs)

    def g_hasLogs(self):
        return len(self._logs) > 0

    def g_countText(self):
        vis = self.g_visibleCount()
        try:
            if (self._search or "").strip():
                return L._t("found_count", n=vis, total=self.g_total())
            return L._t("available_count", n=vis)
        except Exception:
            return str(vis)

    def g_installText(self):
        n = self.g_selectedCount()
        if n > 0:
            try:
                return L._t("install_count", n=n)
            except Exception:
                pass
        return self.t("install_btn")

    def g_appIconPath(self):
        here = os.path.dirname(os.path.abspath(__file__))
        cands = []
        try:
            cands.append(L.resource_path("icon64.png"))
        except Exception:
            pass
        cands += [os.path.join(here, "assets", "icon64.png"),
                  os.path.join(here, "icon64.png"),
                  os.path.join(here, "assets", "app.ico")]
        for p in cands:
            try:
                if p and os.path.isfile(p):
                    return QUrl.fromLocalFile(p).toString()
            except Exception:
                pass
        return ""

    # ================= i18n =================
    @Slot(str, result=str)
    def t(self, key):
        try:
            return L._t(key)
        except Exception:
            return key

    @Slot(str, result=str)
    def tf(self, key, n):
        try:
            return L._t(key, n=int(n))
        except Exception:
            return key

    # ================= тема / язык / поиск =================
    @Slot()
    def toggleTheme(self):
        self.setTheme("light" if self._real_theme == "dark" else "dark")

    @Slot(str)
    def setTheme(self, choice):
        if choice not in ("dark", "light", "system"):
            return
        self._theme_choice = choice
        self._real_theme = L._resolve_theme(choice)
        self._save_cfg({"theme": choice})
        self.themeChanged.emit()

    @Slot(str)
    def setLang(self, lang):
        if lang not in ("ru", "en") or lang == self._lang:
            return
        self._lang = lang
        L._set_lang(lang)
        self._save_cfg({"lang": lang})
        self.descriptions = L._build_descriptions()
        self._status = self.t("ready")
        self.langChanged.emit()
        self.programsChanged.emit()
        self.statusChanged.emit()
        self.logsChanged.emit()
        for it in self._items:
            it.notify()

    @Slot(str)
    def setSearch(self, q):
        self._search = q or ""
        self.programsChanged.emit()

    # ================= выбор =================
    @Slot()
    def selectAll(self):
        if self._running:
            return
        for it in self.g_programs():
            if not it.g_selected():
                it.toggle()

    @Slot()
    def deselectAll(self):
        if self._running:
            return
        for it in self.g_programs():
            if it.g_selected():
                it.toggle()

    def _selection_changed(self):
        self.selectionChanged.emit()

    # ================= настройки =================
    @Slot(bool)
    def setSilent(self, v):
        if self._running:
            return
        self._silent = bool(v)
        self._save_cfg({"silent": self._silent})
        self.silentChanged.emit()

    @Slot(bool)
    def setAutoClear(self, v):
        if self._running:
            return
        self._auto_clear = bool(v)
        self._save_cfg({"auto_clear": self._auto_clear})
        self.autoClearChanged.emit()

    @Slot(str, result=bool)
    def setCacheDir(self, path):
        if self._running or not path:
            return False
        try:
            os.makedirs(path, exist_ok=True)
        except Exception:
            return False
        self.cache_dir = path
        self._save_cfg({"cache_dir": path})
        self._reset_sizes()
        self.cacheDirChanged.emit()
        self._log(self._tr("cache_changed", d=path), "info")
        return True

    @Slot()
    def resetCacheDir(self):
        if self._running:
            return
        try:
            os.makedirs(L.DEFAULT_CACHE, exist_ok=True)
        except OSError as e:
            message = self._tr("cache_clear_fail", e=e)
            self._log(message, "danger")
            self._show_toast(message, "danger")
            return
        self.cache_dir = L.DEFAULT_CACHE
        self._save_cfg({"cache_dir": L.DEFAULT_CACHE})
        self._reset_sizes()
        self.cacheDirChanged.emit()

    @Slot(result=bool)
    def clearCache(self):
        if self._running:
            self._show_toast(self.t("busy"), "warning")
            return False
        if not os.path.isdir(self.cache_dir):
            self._show_toast(self.t("cache_clear_empty"), "info")
            return False
        try:
            entries = os.listdir(self.cache_dir)
        except OSError as e:
            message = self._tr("cache_read_fail", e=e)
            self._log(message, "danger")
            self._show_toast(message, "danger")
            return False
        if not entries:
            self._show_toast(self.t("cache_clear_empty"), "info")
            return False
        try:
            shutil.rmtree(self.cache_dir)
            os.makedirs(self.cache_dir, exist_ok=True)
        except OSError as e:
            message = self._tr("cache_clear_fail", e=e)
            self._log(message, "danger")
            self._show_toast(message, "danger")
            return False
        self._reset_sizes()
        self._show_toast(self.t("cache_cleared"), "success")
        self._log(self.t("cache_cleared"), "success")
        return True

    @Slot(str)
    def copyToDownloads(self, name):
        if self._running:
            self._show_toast(self.t("busy"), "warning")
            return
        item = self._by_name.get(name)
        if not item or item.g_mode() != "download":
            return
        try:
            source = L.resource_path(item._filename)
            if not os.path.isfile(source):
                raise FileNotFoundError(source)
            os.makedirs(L._DOWNLOADS_DIR, exist_ok=True)
            destination = os.path.join(L._DOWNLOADS_DIR, item._filename)
            shutil.copy2(source, destination)
            size = os.path.getsize(destination)
            self._sizes[name] = size
            item.set_size(size)
            self._log(self._tr("log_copied_dl", dest=destination), "success")
            self._show_toast(self.t("toast_copied"), "success")
        except Exception as e:
            self._log(self._tr("log_error", e=e), "danger")
            self._show_toast(self._tr("log_error", e=e), "danger")

    @Slot(str)
    def installLocal(self, name):
        if self._running:
            self._show_toast(self.t("busy"), "warning")
            return
        item = self._by_name.get(name)
        if not item or item.g_mode() != "local_install":
            return
        try:
            installer = L.resource_path(item._filename)
            if not os.path.isfile(installer):
                raise FileNotFoundError(installer)
            L.run_elevated(installer)
            self._log(self._tr("log_installer", path=installer), "info")
        except Exception as e:
            self._log(self._tr("log_error", e=e), "danger")
            self._show_toast(self._tr("log_error", e=e), "danger")

    def _reset_sizes(self):
        self._sizes.clear()
        for row in L.PROGRAMS:
            sz = L._size_for_row(row, self.cache_dir)
            if sz is not None:
                self._sizes[row[0]] = sz
        self._save_cfg({"sizes": dict(self._sizes)})
        for it in self._items:
            it.notify()

    # ================= журнал =================
    def _log(self, text, kind="info"):
        # можно вызывать из любого потока — маршалим через сигнал
        try:
            self._sig_log.emit(str(text), str(kind))
        except Exception:
            pass

    def _on_log(self, text, kind):
        self._logs.append({"text": text, "kind": kind})
        if len(self._logs) > 400:
            del self._logs[:100]
        self.logsChanged.emit()

    @Slot()
    def clearLogs(self):
        self._logs.clear()
        self.logsChanged.emit()

    # ================= тосты =================
    def _show_toast(self, message, kind="info"):
        try:
            self.toastRequested.emit(str(message), str(kind))
        except Exception:
            pass

    # ================= иконки / размеры / статусы =================
    def icon_path(self, name):
        p = os.path.join(L.ICON_CACHE_DIR, L._slug(name) + ".png")
        if os.path.isfile(p):
            return QUrl.fromLocalFile(p).toString()
        return ""

    @Slot(str, result=str)
    def iconPath(self, name):
        return self.icon_path(name)

    def refresh_installed(self):
        for it in self._items:
            try:
                val = L._is_program_installed(it.g_name())
            except Exception:
                val = None
            it.set_installed(val)

    def refresh_sizes(self):
        for it in self._items:
            sz = self._sizes.get(it.g_name())
            if sz:
                it.set_size(sz)

    @Slot()
    def refreshAll(self):
        """Ручное обновление: статусы + размеры + последние версии."""
        self.refresh_installed()
        self.refresh_sizes()
        self._log(self.t("updated_sizes"), "info")
        self._show_toast(self.t("updated_sizes"), "info")
        threading.Thread(target=self._probe_sizes, args=(True,), daemon=True).start()
        self.refreshVersions()

    @Slot()
    def refreshVersions(self):
        """Принудительно перепроверить последние версии всех динамических программ."""
        names = list(L._DYNAMIC_SOURCES.keys())
        if not names:
            return
        self._log(self.t("versions_checking"), "info")

        def worker():
            ok = 0
            for name in names:
                if self._destroyed:
                    return
                if self._resolve_url(name, None, force=True):
                    ok += 1
            self._log(self._tr("versions_checked", n=ok, total=len(names)), "info")
        threading.Thread(target=worker, daemon=True).start()

    def start_background(self):
        """Фоновая подгрузка размеров и недостающих иконок (после показа окна)."""
        threading.Thread(target=self._probe_sizes, daemon=True).start()
        threading.Thread(target=self._fetch_icons, daemon=True).start()

    def _probe_sizes(self, force=False):
        resolved = self.cfg.get("resolved") or {}
        targets = []
        for it in self._items:
            name = it.g_name()
            _have_file = bool(it._filename) and os.path.isfile(
                os.path.join(self.cache_dir, it._filename))
            if it._mode == "install" and isinstance(it._ref, str) and it._ref.startswith("http"):
                if not _have_file and (force or name not in self._sizes):
                    url = self._resolve_url(name, it._ref)
                    if url:
                        targets.append((name, url))
        for name, url in targets:
            if self._destroyed:
                return
            try:
                req = urllib.Request(url, headers={"User-Agent": "Mozilla/5.0",
                                                   "Range": "bytes=0-0"})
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
                    self._sig_size_done.emit(name, size)
            except Exception:
                pass
        # сохраняем кэш размеров
        try:
            self._save_cfg({"sizes": dict(self._sizes)})
        except Exception:
            pass

    def _on_size_done(self, name, size):
        it = self._by_name.get(name)
        if it:
            it.set_size(size)

    def _fetch_icons(self):
        os.makedirs(L.ICON_CACHE_DIR, exist_ok=True)
        for it in self._items:
            if self._destroyed:
                return
            name = it.g_name()
            if os.path.isfile(os.path.join(L.ICON_CACHE_DIR, L._slug(name) + ".png")):
                continue
            for url in _icon_urls(name):
                try:
                    req = urllib.Request(url, headers={
                        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"})
                    with urllib.urlopen(req, timeout=8) as resp:
                        data = resp.read(512 * 1024)
                    if not data or len(data) < 100:
                        continue
                    # сохраняем как PNG (Google favicon sz=128 отдаёт PNG)
                    dest = os.path.join(L.ICON_CACHE_DIR, L._slug(name) + ".png")
                    with open(dest, "wb") as f:
                        f.write(data)
                    self._sig_icon_done.emit(name)
                    break
                except Exception:
                    continue

    def _on_icon_done(self, name):
        it = self._by_name.get(name)
        if it:
            it.notify()

    # ================= обновления =================
    @Slot()
    def checkUpdates(self):
        if self._checking_updates:
            return
        self._checking_updates = True
        self._update_status = self.t("updates_checking")
        self._update_url = ""
        self.updateStatusChanged.emit()

        def worker():
            found = None
            err = ""
            try:
                found = L._find_update(L.APP_VERSION, L._fetch_releases())
            except Exception as e:
                err = str(e)
            tag = url = ""
            if found:
                tag, url = found[0], (found[1] if len(found) > 1 else "")
            self._sig_update_done.emit(bool(found), tag or "", url or "", err)

        threading.Thread(target=worker, daemon=True).start()

    def _on_update_done(self, found, tag, url, err):
        self._checking_updates = False
        if err:
            self._update_status = self.t("updates_error")
            self._update_url = ""
        elif not found:
            self._update_status = self.t("updates_none")
            self._update_url = ""
        else:
            self._update_status = self.t("updates_available", tag=tag)
            self._update_url = url or ""
        self.updateStatusChanged.emit()

    @Slot()
    def openRelease(self):
        if self._update_url:
            import webbrowser
            try:
                webbrowser.open(self._update_url)
            except Exception:
                pass

    # ================= установка =================
    @Slot()
    def startInstall(self):
        if self._running:
            return
        items = [it for it in self._items if it.g_selected()]
        if not items:
            self._set_status(self.t("none_selected"))
            return
        self._running = True
        self._cancel_event = threading.Event()
        cancel = self._cancel_event
        self.installingChanged.emit()
        self._set_progress(0.0)
        silent = self._silent
        auto_clear = self._auto_clear
        rows = [(it.g_name(), it._ref, it._filename, it._mode, it._src, it._site)
                for it in items]

        def worker():
            cancelled = False
            had_errors = False
            try:
                total = len(rows)

                def run_installer(path, args, name):
                    success_codes = (0, 1641, 3010)
                    rc = L.run_elevated(path, args=args, wait=True) if args else None
                    if args and rc is None:
                        raise RuntimeError("Запуск установщика отменён или не вернул код завершения")
                    if args and rc not in success_codes:
                        self._log(self._tr("log_silent_fallback", name=name), "warning")
                        rc = L.run_elevated(path, wait=True)
                    elif not args:
                        rc = L.run_elevated(path, wait=True)
                    if rc not in success_codes:
                        raise RuntimeError(f"Установщик завершился с кодом {rc}")

                def install_one(i, row):
                    name, ref, filename, mode, _s, _site = row
                    base = i / float(total) * 100.0
                    span = 100.0 / total
                    self._log(self._tr("log_start", i=i + 1, total=total, name=name), "info")
                    s_args = (L.SILENT_ARGS.get(name) or None) if silent else None

                    if mode == "download":
                        self._sig_current.emit(name, "copy", 0.0)
                        src = L.resource_path(filename)
                        os.makedirs(L._DOWNLOADS_DIR, exist_ok=True)
                        dest = os.path.join(L._DOWNLOADS_DIR, filename)
                        self._log(self._tr("log_copying", name=name, i=i + 1, total=total))
                        shutil.copy2(src, dest)
                        self._sig_current.emit(name, "copy", 100.0)
                        self._log(self._tr("log_copied_dl", dest=dest), "success")
                        self._sig_download_done.emit(name, dest)
                        self._sig_progress.emit(base + span)
                        return

                    if mode == "local_install":
                        self._sig_current.emit(name, "install", 0.0)
                        src = L.resource_path(filename)
                        self._log(self._tr("log_installer", path=src), "info")
                        run_installer(src, s_args, name)
                        self._sig_current.emit(name, "install", 100.0)
                        self._sig_progress.emit(base + span)
                        return

                    self._sig_current.emit(name, "check", 0.0)
                    self._log(self._tr("versions_checking"), "info")
                    # force=True — всегда тянем последнюю версию при установке.
                    url = self._resolve_url(name, ref, force=True)
                    if not url:
                        raise RuntimeError("Не удалось проверить последнюю версию")
                    if cancel.is_set():
                        raise L.DownloadCancelled()

                    self._sig_current.emit(name, "download", 0.0)
                    self._log(self._tr("status_downloading", name=name, i=i + 1, total=total))

                    def mk_progress():
                        last = [-1]
                        def cb(frac):
                            if cancel.is_set():
                                raise L.DownloadCancelled()
                            self._sig_progress.emit(base + span * frac)
                            percent = int(frac * 100)
                            if percent != last[0]:
                                last[0] = percent
                                self._sig_current.emit(name, "download", float(percent))
                        return cb

                    path = L.download(url, self.cache_dir, filename,
                                      progress=mk_progress(), cancel_event=cancel,
                                      force=True)
                    if cancel.is_set():
                        raise L.DownloadCancelled()
                    self._sig_current.emit(name, "download", 100.0)
                    self._log(self._tr("log_downloaded", file=os.path.basename(path)), "success")
                    self._sig_download_done.emit(name, path)
                    self._sig_current.emit(name, "install", 100.0)
                    self._log(self._tr("status_start_install", name=name))
                    run_installer(path, s_args, name)
                    self._sig_progress.emit(base + span)

                for i, (name, ref, filename, mode, _s, _site) in enumerate(rows):
                    if self._destroyed or cancel.is_set():
                        cancelled = True
                        break
                    try:
                        install_one(i, rows[i])
                    except L.DownloadCancelled:
                        cancelled = True
                        break
                    except Exception as e:
                        had_errors = True
                        self._log(self._tr("log_error", e=f"{name}: {e}"), "danger")
                        self._sig_progress.emit((i + 1) / float(total) * 100.0)
            except L.DownloadCancelled:
                cancelled = True
            except Exception as e:
                had_errors = True
                if not (cancel and cancel.is_set()):
                    self._log(self._tr("log_error", e=e), "danger")
            finally:
                if auto_clear and not cancelled and not had_errors and not self._destroyed:
                    try:
                        shutil.rmtree(self.cache_dir, ignore_errors=True)
                        os.makedirs(self.cache_dir, exist_ok=True)
                    except Exception:
                        pass
                self._sig_install_done.emit(cancelled, had_errors)

        threading.Thread(target=worker, daemon=True).start()

    def _tr(self, key, **kw):
        try:
            return L._t(key, **kw)
        except Exception:
            return key

    @Slot()
    def cancelInstall(self):
        if self._running and self._cancel_event is not None:
            self._cancel_event.set()
            self._set_status(self.t("cancelling"))

    def _on_progress(self, v):
        self._set_progress(v)

    def _on_current(self, name, phase, percent):
        self._current_name = name
        self._current_phase = phase
        self._current_percent = percent
        self.currentChanged.emit()

    def _on_status(self, s):
        self._set_status(s)

    def _on_download_done(self, name, path):
        try:
            it = self._by_name.get(name)
            if it and os.path.isfile(path):
                sz = os.path.getsize(path)
                self._sizes[name] = sz
                it.set_size(sz)
        except Exception:
            pass

    def _on_install_done(self, cancelled, had_errors):
        self._running = False
        self._cancel_event = None
        self._current_name = ""
        self._current_phase = ""
        self._current_percent = 0.0
        self.currentChanged.emit()
        self.installingChanged.emit()
        if cancelled:
            self._set_status(self.t("cancelled"))
            self._log(self.t("log_cancelled"), "warning")
        elif had_errors:
            self._set_status(self.t("install_failed"))
            self._log(self.t("install_failed"), "danger")
            self._show_toast(self.t("install_failed"), "danger")
        else:
            self._set_status(self.t("ready"))
            self._progress = 100.0
            self.progressChanged.emit()
            self._log(self.t("log_done_all"), "info")
            self._show_toast(self.t("log_done_all"), "success")
        self.selectionChanged.emit()
        self.refresh_installed()

    def _resolve_url(self, name, fallback, force=False):
        entry = L._DYNAMIC_SOURCES.get(name)
        if not entry:
            return fallback
        with self._cfg_lock:
            cache = self.cfg.setdefault("resolved", {})
            item = dict(cache.get(name) or {})
        now = time.time()
        try:
            fresh = item.get("url") and (now - float(item.get("ts") or 0) < L.RESOLVE_TTL)
        except Exception:
            fresh = False
        if fresh and not force:
            return item["url"]
        try:
            kind = entry[0]
            if kind == "github":
                url = L._latest_github_asset(entry[1], entry[2])
            elif kind == "vlc":
                url = L._latest_vlc_url(entry[1])
            elif kind == "libreoffice":
                url = L._latest_libreoffice_url(entry[1])
            elif kind == "yandex_music":
                url = self._latest_yandex_music_url(entry[1])
            else:
                url = L._latest_nvidia_url(entry[1])
            if url:
                with self._cfg_lock:
                    self.cfg.setdefault("resolved", {})[name] = {"url": url, "ts": now}
                    L._save_config(self.cfg)
                return url
        except Exception:
            if force:
                return None
        if force:
            return None
        return item.get("url") or fallback

    @staticmethod
    def _latest_yandex_music_url(metadata_url):
        req = urllib.Request(metadata_url, headers={"User-Agent": "InstallCenter/" + L.APP_VERSION})
        with urllib.urlopen(req, timeout=15) as response:
            text = response.read(256 * 1024).decode("utf-8", "replace")
        match = re.search(r"(?m)^path:\s*(Yandex_Music_x64_[\d.]+\.exe)\s*$", text)
        if not match:
            raise ValueError("Yandex Music latest.yml has no x64 installer path")
        return urljoin(metadata_url, match.group(1))

    # --- утилиты ---
    def _set_status(self, text):
        if self._status != text:
            self._status = text
            self.statusChanged.emit()

    def _set_progress(self, v):
        self._progress = v
        self.progressChanged.emit()

    def shutdown(self):
        self._destroyed = True
        if self._cancel_event is not None:
            self._cancel_event.set()

    # ================= Property-дескрипторы =================
    isDark = Property(bool, g_isDark, notify=themeChanged)
    themeChoice = Property(str, g_themeChoice, notify=themeChanged)
    lang = Property(str, g_lang, notify=langChanged)
    searchQuery = Property(str, g_search, notify=programsChanged)
    version = Property(str, g_version, constant=True)
    appName = Property(str, g_appName, constant=True)
    statusText = Property(str, g_status, notify=statusChanged)
    progress = Property(float, g_progress, notify=progressChanged)
    isInstalling = Property(bool, g_installing, notify=installingChanged)
    currentName = Property(str, g_currentName, notify=currentChanged)
    currentPercent = Property(float, g_currentPercent, notify=currentChanged)
    currentPhase = Property(str, g_currentPhase, notify=currentChanged)
    totalCount = Property(int, g_total, constant=True)
    selectedCount = Property(int, g_selectedCount, notify=selectionChanged)
    visibleCount = Property(int, g_visibleCount, notify=programsChanged)
    programs = Property("QVariantList", g_programs, notify=programsChanged)
    countText = Property(str, g_countText, notify=programsChanged)
    installText = Property(str, g_installText, notify=selectionChanged)
    appIconPath = Property(str, g_appIconPath, constant=True)
    silent = Property(bool, g_silent, notify=silentChanged)
    autoClear = Property(bool, g_autoClear, notify=autoClearChanged)
    cacheDir = Property(str, g_cacheDir, notify=cacheDirChanged)
    logs = Property("QVariantList", g_logs, notify=logsChanged)
    hasLogs = Property(bool, g_hasLogs, notify=logsChanged)
    checkingUpdates = Property(bool, g_checkingUpdates, notify=updateStatusChanged)
    updateStatus = Property(str, g_updateStatus, notify=updateStatusChanged)
    updateUrl = Property(str, g_updateUrl, notify=updateStatusChanged)
