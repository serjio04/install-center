# Install Center

Графическое приложение на **Python + tkinter** для скачивания и установки популярных
программ напрямую с их официальных сайтов. Собирается в автономный `.exe` (PyInstaller)
и не требует установки Python на целевой ПК.

## Возможности

- Список программ из официальных источников (Telegram, Google Chrome, VS Code,
  Discord, Steam, 7-Zip, qBittorrent, Яндекс Браузер, Яндекс Музыка, NVIDIA App, Happ,
  Behringer Driver, OBS Studio, ArtCraft). Программы отсортированы по алфавиту:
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
- Режимы: `install` (скачивание и установка), `download` (копирование встроенного
  файла в «Загрузки»), `local_install` (встроенный установщик из программы).
- Тёмная / светлая тема / «как в системе», настраиваемая папка кэша.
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

**⬇️ [Скачать InstallCenter v1.1.0](https://github.com/serjio04/install-center/releases/download/v1.1.0/InstallCenter.exe)**
— собранный бинарник (≈ 36 МБ, Python 3.13, PyInstaller, `--onefile`).

**⬇️ [Скачать InstallCenter v1.1.1](https://github.com/serjio04/install-center/releases/download/v1.1.1/InstallCenter.exe)**
— стабильная версия (проверка установки на всех дисках ПК).

**⬇️ [Скачать InstallCenter v1.1.2-beta](https://github.com/serjio04/install-center/releases/download/v1.1.2-beta/InstallCenter.exe)**
— бета-версия (окна по центру, проверка обновлений).

Также доступен раздел **[Releases](https://github.com/serjio04/install-center/releases)**
со всеми версиями и историей изменений.

### Как установить

1. Нажмите кнопку выше — браузер скачает `InstallCenter.exe` из Release.
2. Запустите `.exe` — это автономное приложение, установка не нужна.
3. Для последующих запусков можно вынести ярлык на рабочий стол или в меню «Пуск».

> **SmartScreen / антивирус.** Так как файл собирается PyInstaller и не подписан
> цифровой подписью, Windows SmartScreen и антивирусы могут показывать предупреждение.
> Нажмите **«Дополнительно» → «Выполнить в любом случае»**. При желании добавьте
> файл в исключения антивируса — это безопасный самосодержащийся архив приложения.

> **Примечание.** Установщики Chrome (`ChromeSetup.exe`) и Behringer
> (`BEHRINGER_2902_X64_2.8.40.zip`) **встроены в собранный бинарник**
> (`dist/InstallCenter.exe`) и отдельно скачивать/класть рядом **не нужно**. В репозиторий
> они намеренно не включены (крупные бинарные файлы). При сборке из исходников положите
> их локально и укажите `--add-data` (см. раздел «Сборка»).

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
