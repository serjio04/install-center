# Install Center

Графическое приложение для скачивания и установки популярных программ напрямую
с их официальных сайтов. Начиная с **v1.2** интерфейс полностью переработан на
**PySide6 (Qt 6) + QML** с GPU-рендерингом — программа стала заметно быстрее и
плавнее. Собирается в автономный `.exe` (PyInstaller) и не требует установки
Python или библиотек на целевой ПК.

## Возможности

- **Плавный интерфейс на Qt 6 / QML** — GPU-рендеринг, анимации, быстрый
  отзывчивый ресайз окна без «дёрганий» и наезжания элементов.
- **18 программ с официальных источников** (см. таблицу ниже). Always-последние
  версии: ссылки на актуальные сборки подтягиваются автоматически (GitHub API и
  официальные сайты), а при установке версия перепроверяется заново.
- **Карточки программ** с логотипом, описанием, статусом установки, размером
  и кнопкой действия («Открыть сайт» / «Установить» / «В Загрузки»).
- **Прогресс-бар загрузки** — имя программы, фаза (скачивание / установка /
  копирование) и точный процент.
- **Определение статуса установки** по реестру, папкам `Program Files` /
  `Program Files (x86)` / `%LOCALAPPDATA%`, `C:\ProgramData` и ярлыкам меню
  «Пуск». Статус «В наличии» / «Скачан» / «Установлено» + размер.
- **Скачивание с прогрессом и отменой** (`Esc` / кнопка «Отменить»):
  незавершённый `.part` удаляется, очередь прерывается.
- **Тихая установка** ( `/S`, `/VERYSILENT`, `/qn` и др.) и запуск установщика
  от имени администратора (UAC).
- **Панель журнала операций** — сворачиваемая, **регулируемая по высоте колесом
  мыши**, с очисткой. Всплывающие уведомления (тосты), тултипы.
- **Поиск** по названию/описанию в реальном времени. **Адаптивная сетка**
  карточек (1–4 колонки по ширине окна).
- **Тёмная / светлая / системная тема** — переключение на месте, без пересборки
  интерфейса (сохраняются прокрутка и выбор).
- **Локализация ru / en.** Настройка папки кэша, авто-очистка после установки.
- **Иконки программ** подгружаются с официальных сайтов и кэшируются; при
  недоступности сети — аккуратный фолбэк с буквой и фирменным градиентом.
- **Проверка обновлений самого Install Center** через GitHub Releases.

## Список программ

| Программа | Источник |
|---|---|
| Telegram | [telegram.org](https://telegram.org) |
| Google Chrome | [google.com/chrome](https://www.google.com/chrome) |
| Visual Studio Code | [code.visualstudio.com](https://code.visualstudio.com) |
| Discord | [discord.com](https://discord.com) |
| Steam | [store.steampowered.com](https://store.steampowered.com) |
| 7-Zip | [7-zip.org](https://www.7-zip.org) |
| qBittorrent | [qbittorrent.org](https://www.qbittorrent.org) |
| Rufus | [rufus.ie](https://rufus.ie/ru/) |
| VLC Media Player | [videolan.org/vlc](https://www.videolan.org/vlc/) |
| LibreOffice | [libreoffice.org](https://www.libreoffice.org/) |
| Яндекс Браузер | [browser.yandex.ru](https://browser.yandex.ru) |
| Яндекс Музыка | [music.yandex.ru](https://music.yandex.ru) |
| NVIDIA App | [nvidia.com](https://www.nvidia.com/ru-ru/software/nvidia-app/) |
| Happ | [github.com/Happ-proxy](https://github.com/Happ-proxy/happ-desktop) |
| Behringer 2902 Driver | [behringer.com](https://www.behringer.com) |
| OBS Studio | [obsproject.com](https://obsproject.com) |
| ArtCraft | [github.com/storytold](https://github.com/storytold/craft-launcher) |
| INCY | [github.com/INCY-DEV](https://github.com/INCY-DEV/incy-platforms) |

## 📥 Скачивание

Готовая программа для Windows скачивается из **Release** — никакой установки
Python или библиотек не требуется.

**⬇️ [Скачать InstallCenter v1.2.1](https://github.com/serjio04/install-center/releases/download/v1.2.1/InstallCenter.exe)**
— переработанный интерфейс на Qt 6 / QML (плавность, GPU-рендер), прогресс-бар
загрузки, всегда последние версии программ, регулируемая панель журнала.

Также доступен раздел **[Releases](https://github.com/serjio04/install-center/releases)**
со всеми версиями и историей изменений.

**Инструкция:** [как пользоваться программой](INSTRUCTION.md) — запуск,
установка, тихий режим, настройки и частые вопросы.

### Как установить

1. Нажмите кнопку выше — браузер скачает `InstallCenter.exe` из Release.
2. Запустите `.exe` — это автономное приложение, установка не нужна.
3. Для последующих запусков можно вынести ярлык на рабочий стол или в меню «Пуск».

> **SmartScreen / антивирус.** Файл собирается PyInstaller и не подписан
> цифровой подписью, поэтому Windows SmartScreen и антивирусы могут показывать
> предупреждение. Нажмите **«Подробнее» → «Выполнить в любом случае»**.

> **Примечание.** Установщик Behringer (`BEHRINGER_2902_X64_2.8.40.zip`)
> **встроен в собранный бинарник** и отдельно скачивать/класть рядом не нужно.
> В репозиторий он намеренно не включён (крупный бинарный файл, см.
> `.gitignore`). При сборке из исходников положите его локально в корень проекта.

## Запуск из исходников

```bash
pip install -r requirements.txt   # PySide6
python main.py
```

## Сборка в exe (PyInstaller)

```bash
pip install pyinstaller

# один файл (удобно переносить):
pyinstaller --noconfirm --clean InstallCenter-onefile.spec
# → dist/InstallCenter.exe

# или папкой (быстрый старт, без распаковки):
pyinstaller --noconfirm --clean InstallCenter.spec
# → dist/InstallCenter/InstallCenter.exe
```

Спеки pakуют `qml/`, `assets/`, `core/`, `backend.py`, иконки и встроенный
установщик Behringer. Неиспользуемые тяжёлые модули Qt (WebEngine/Chromium и
др.) вычищаются фильтром в спеке, а runtime Visual C++ (msvcp140/concrt140)
встраивается явно — для запуска на «чистой» Windows.

## Структура проекта

```
main.py                    # точка входа (QGuiApplication + QQmlApplicationEngine)
backend.py                 # QObject-мост между Python-логикой и QML
core/logic.py              # чистая логика: список программ, загрузка, детект, версии
qml/                       # интерфейс (Main, ProgramCard, Theme, диалоги, панель журнала)
assets/                    # иконки приложения (app.ico, icon64.png)
InstallCenter-onefile.spec # сборка в один .exe
InstallCenter.spec         # сборка в папку (onedir)
legacy/                    # исходная версия на tkinter (v1.1.x)
dist/                      # собранный бинарник
```

## Настройки

- **`config.json`** создаётся рядом с exe и хранит тему, язык, папку кэша,
  кэш разрешённых ссылок на последние версии и размеры.
- Папка кэша по умолчанию — `cache` рядом с exe (скачанные установщики).
- Иконки кэшируются в `%LOCALAPPDATA%\InstallCenter\icons`.

## История версий

- **v1.2.1** — патч: в развёрнутом журнале операций кнопка сворачивания показывается крестиком; версия поднята, чтобы «Проверка обновлений» предлагала патч установкам v1.2.0.
- **v1.2** — переработка интерфейса на PySide6 (Qt 6) + QML: GPU-рендеринг и
  плавность, прогресс-бар загрузки, проверка последних версий при установке,
  регулируемая панель журнала, укрупнённые шрифты, самодостаточный `.exe`
  (встроен VC++ runtime), уменьшенный размер и ускоренный запуск.
- **v1.1.3** — обновлённый интерфейс на tkinter, отмена скачивания, мгновенное
  переключение темы, поиск, адаптивная сетка, журнал и тосты, иконки с кэшем.
- Более ранние версии — см. [Releases](https://github.com/serjio04/install-center/releases).