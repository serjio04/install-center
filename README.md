# Install Center

Графическое приложение на **Python + tkinter** для скачивания и установки популярных
программ напрямую с их официальных сайтов. Собирается в автономный `.exe` (PyInstaller)
и не требует установки Python на целевой ПК.

## Возможности

- Список программ из официальных источников (Telegram, Google Chrome, VS Code,
  Discord, Steam, 7-Zip, qBittorrent, Rufus, VLC Media Player, LibreOffice,
  Яндекс Браузер, Яндекс Музыка, NVIDIA App, Happ, Behringer Driver, OBS Studio,
  ArtCraft, INCY). Программы отсортированы по алфавиту:
  сначала латинские названия, затем кириллические.
- **Адаптивный список** с колонками **Программа | Размер | Статус** (Treeview).
- **Определение размера установщика** по ссылке (фоновый HTTP-запрос с `Range`),
  отображение фактического размера в кэше.
- **Статус установщика**: «В наличии», «✓ Скачан» или «—» (обновляется в реальном
  времени при скачивании и очистке кэша).
- **Подсказки (tooltip)** при наведении на программу — описание, размер, действие.
- Выбор программ кликом, «Выбрать все» / «Снять все», галочки ✔.
- Скачивание установщика в кэш с прогрессом и запуск от имени администратора
  (установщик запускается без блокировки кнопки).
- **Отмена скачивания** кнопкой «Отменить» или клавишей `Esc`: загрузка
  останавливается, незавершённый `.part` удаляется, оставшиеся программы
  из очереди пропускаются.
- Режимы: `install` (скачивание и установка), `download` (копирование встроенного
  файла в «Загрузки»), `local_install` (встроенный установщик из программы).
- Тёмная / светлая тема / «как в системе», настраиваемая папка кэша.
- **Проверка установленных программ** по реестру, папкам `Program Files` / `Program Files (x86)` / `%LOCALAPPDATA%`, а также по `C:\ProgramData` и ярлыкам в меню «Пуск» (включая `ProgramData\Microsoft\Windows\Start Menu\Programs`).
- **Окно помнит размер и позицию** (и главное, и окно настроек).
- **Уникальная иконка** приложения и настроек.
- Лог операций, очистка кэша, авто-очистка после установки.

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
| Yandex Browser | [browser.yandex.ru](https://browser.yandex.ru) |
| Yandex Music | [music.yandex.ru](https://music.yandex.ru) |
| NVIDIA App | [nvidia.com](https://www.nvidia.com/ru-ru/software/nvidia-app/) |
| INCY | [github.com/INCY-DEV](https://github.com/INCY-DEV/incy-platforms) |
| Happ | [github.com/Happ-proxy](https://github.com/Happ-proxy/happ-desktop) |
| Behringer 2902 Driver | [behringer.com](https://www.behringer.com) |
| OBS Studio | [obsproject.com](https://obsproject.com) |
| ArtCraft | [github.com/storytold](https://github.com/storytold/craft-launcher) |

## 📥 Скачивание

Готовая программа для Windows скачивается из **Release** — никакой установки Python
не требуется. Файл скачивается сразу (кнопкой, а не открывается в браузере).

**⬇️ [Скачать InstallCenter v1.1.3](https://github.com/serjio04/install-center/releases/download/v1.1.3/InstallCenter.exe)**
— актуальная стабильная версия (обновлённый интерфейс и иконки, отмена скачивания, тёмная/светлая тема, поиск и адаптивная сетка).

Также доступен раздел **[Releases](https://github.com/serjio04/install-center/releases)**
со всеми версиями и историей изменений.

**Инструкция:** [как пользоваться программой](INSTRUCTION.md) — запуск, установка, тихий режим, настройки и частые вопросы.

### Как установить

1. Нажмите кнопку выше — браузер скачает `InstallCenter.exe` из Release.
2. Запустите `.exe` — это автономное приложение, установка не нужна.
3. Для последующих запусков можно вынести ярлык на рабочий стол или в меню «Пуск».

> **SmartScreen / антивирус.** Так как файл собирается PyInstaller и не подписан
> цифровой подписью, Windows SmartScreen и антивирусы могут показывать предупреждение.
> Нажмите **«Дополнительно» → «Выполнить в любом случае»**. При желании добавьте
> файл в исключения антивируса — это безопасный самосодержащийся архив приложения.

> **Примечание.** Установщик Behringer (`BEHRINGER_2902_X64_2.8.40.zip`)
> **встроен в собранный бинарник** (`dist/InstallCenter.exe`) и отдельно
> скачивать/класть рядом **не нужно**. В репозиторий он намеренно не включён
> (крупный бинарный файл). При сборке из исходников положите его локально
> и укажите `--add-data` (см. раздел «Сборка»).

## Запуск из исходников

```bash
pip install -r requirements.txt
python install_center_gui.py
```

Зависимости: [Pillow](https://python-pillow.org) (для графики, иконок).

## Сборка в exe (PyInstaller)

```bash
pyinstaller --noconfirm --clean --onefile --windowed \
    --name "InstallCenter" \
    --icon "app.ico" \
    --version-file "file_version_info.txt" \
    --add-data "app.ico;." \
    --add-data "icon64.png;." \
    --add-data "settings_icon.png;." \
    --add-data "BEHRINGER_2902_X64_2.8.40.zip;." \
    --add-data "ChromeSetup.exe;." \
    install_center_gui.py
```

Результат — `dist/InstallCenter.exe`. Ресурсы (`app.ico`, `icon64.png`,
`settings_icon.png`) и встроенные установщики кладутся в ресурсы приложения
и доступны через `resource_path()`.

## Структура проекта

```
install_center_gui.py          # основной код приложения
requirements.txt               # зависимости (Pillow)
app.ico                        # иконка приложения (Windows)
icon64.png                     # логотип в шапке
settings_icon.png              # иконка окна настроек
file_version_info.txt          # версия и метаданные для Windows
dist/InstallCenter.exe         # собранный бинарник (установщики встроены)
```

> Для сборки из исходников локально дополнительно нужны `ChromeSetup.exe`
> и `BEHRINGER_2902_X64_2.8.40.zip` (в репозиторий не включены, см. примечание выше).

## Настройки

- **`config.json`** создаётся рядом с exe/скриптом и хранит тему, папку кэша,
  размер/позицию главного окна и окна настроек.
- Папка кэша по умолчанию — `./cache` (скачанные установщики).

## История

Приложение восстановлено из бинарника `InstallCenter.exe` (PyInstaller, Python 3.13):
исходный код реконструирован вручную по дизассемблеру `pycdas` и расширен новыми
возможностями (адаптивный список, размеры, статусы, поиск, настройки).
