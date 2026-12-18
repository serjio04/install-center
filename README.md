# Install Center

> **Установите базовый набор программ для Windows в одном приложении.**
>
> Install Center скачивает программы с официальных источников, показывает их статус и размер, а затем устанавливает выбранные приложения по очереди.

<p align="center">
  <a href="https://github.com/serjio04/install-center/releases/download/v1.2.0/InstallCenter.exe"><strong>⬇ Скачать Install Center v1.2</strong></a>
  ·
  <a href="https://github.com/serjio04/install-center/releases">Все релизы</a>
</p>

<p align="center">
  <img src="assets/screenshot-main.png" alt="Главное окно Install Center: поиск, карточки программ, статусы установки и журнал операций" width="900">
</p>

<p align="center"><sub>Главное окно Install Center · тёмная тема</sub></p>

## Что умеет

- **18 программ** с официальных сайтов и репозиториев. Где источник предоставляет подходящий механизм, ссылка на актуальный установщик определяется перед загрузкой.
- **Установка пакетом** с индикатором текущей программы, этапа и процента загрузки. Ошибка одного установщика отображается в журнале, остальные выбранные программы продолжают обрабатываться.
- **Тихая установка**, запрос прав через UAC, отмена операции и автоочистка кэша.
- **Карточки программ** с поиском, описаниями, иконками, размерами, статусом установки и кнопкой перехода на сайт.
- **Журнал операций** можно сворачивать и менять его высоту колесом мыши.
- **Тёмная, светлая и системная темы**, русский и английский языки.
- **Проверка установленных программ** по системным данным Windows, настройка папки кэша и проверка обновлений Install Center.
- Интерфейс на **PySide6 / Qt Quick (QML)** с адаптивной сеткой и плавной отрисовкой.



## Возможности

### 🚀 Плавный интерфейс на Qt 6 / QML
- GPU-рендеринг, плавные анимации, мгновенное переключение темы
- Адаптивная сетка карточек (1–4 колонки в зависимости от ширины окна)
- Мгновенный отклик при ресайзе и прокрутке

### 📊 Прогресс-бар загрузки
- Имя программы, фаза (Скачивание / Установка / Копирование) и точный процент
- Отмена (Esc / кнопка «Отменить») с корректной очисткой .part-файлов

### 🔄 Всегда последние версии
- Ссылки резолвятся заново перед установкой через GitHub API и официальные сайты
- Поддержка: 7-Zip, qBittorrent, Rufus, VLC, LibreOffice, NVIDIA App, OBS Studio, ArtCraft, Яндекс Музыка
- Программы с «плавающими» ссылками (Telegram, Chrome, VS Code, Discord, Steam, Happ, INCY) всегда скачивают свежую версию

### 🛠 Надёжная установка
- Тихие аргументы для каждого установщика (/S, /VERYSILENT, /qn и др.)
- Fallback на обычный запуск при сбое тихой установки
- Ошибка одного установщика не прерывает очередь
- Последовательный запуск установщиков

### 📦 Прочее
- Самодостаточный .exe со встроенным VC++ runtime
- Кэширование иконок с фолбэком (Google → DuckDuckGo)
- Проверка установленных программ по реестру, файлам и меню Пуск
- Проверка обновлений самого Install Center через GitHub Releases

> **Для Telegram и Discord может потребоваться VPN** — эти сервисы могут быть недоступны напрямую из вашего региона.

## Каталог программ

| Программа | Официальный источник |
|---|---|
| 7-Zip | [7-zip.org](https://www.7-zip.org/) |
| ArtCraft | [GitHub](https://github.com/storytold/craft-launcher) |
| Behringer 2902 Driver | [behringer.com](https://www.behringer.com/) |
| Discord | [discord.com](https://discord.com/) |
| Google Chrome | [google.com/chrome](https://www.google.com/chrome/) |
| Happ | [GitHub](https://github.com/Happ-proxy/happ-desktop) |
| INCY | [GitHub](https://github.com/INCY-DEV/incy-platforms) |
| LibreOffice | [libreoffice.org](https://www.libreoffice.org/) |
| NVIDIA App | [nvidia.com](https://www.nvidia.com/software/nvidia-app/) |
| OBS Studio | [obsproject.com](https://obsproject.com/) |
| qBittorrent | [qbittorrent.org](https://www.qbittorrent.org/) |
| Rufus | [rufus.ie](https://rufus.ie/) |
| Steam | [store.steampowered.com](https://store.steampowered.com/) |
| Telegram | [telegram.org](https://telegram.org/) |
| Visual Studio Code | [code.visualstudio.com](https://code.visualstudio.com/) |
| VLC Media Player | [videolan.org](https://www.videolan.org/vlc/) |
| Яндекс Браузер | [browser.yandex.ru](https://browser.yandex.ru/) |
| Яндекс Музыка | [music.yandex.ru](https://music.yandex.ru/) |

## Установка

1. Скачайте **[InstallCenter.exe из релиза v1.2](https://github.com/serjio04/install-center/releases/download/v1.2.0/InstallCenter.exe)**.
2. Запустите файл в Windows 10 или Windows 11. Установки Python не требуется.
3. Выберите программы и нажмите **«Скачать и установить»**. Для установки Windows может запросить подтверждение UAC.

> Windows SmartScreen может предупредить о неизвестном издателе: приложение собрано PyInstaller и не подписано кодовым сертификатом.

## Запуск из исходников

```powershell
python -m pip install -r requirements.txt
python main.py
```

Для сборки нужен PyInstaller:

```powershell
python -m pip install pyinstaller

# Один переносимый exe; стартует с распаковкой во временную папку
pyinstaller --noconfirm --clean InstallCenter-onefile.spec

# Или папка с exe и библиотеками; запускается быстрее
pyinstaller --noconfirm --clean InstallCenter.spec
```

Архив драйвера Behringer `BEHRINGER_2902_X64_2.8.40.zip` не хранится в Git. Для сборки с поддержкой этого пункта каталога положите архив в корень проекта; в опубликованном exe он уже включён.

## Структура проекта

```text
main.py                     запуск приложения
backend.py                  мост между Python и QML
core/logic.py               каталог, загрузка, установка и системные проверки
qml/                        интерфейс и компоненты
assets/                     иконки приложения и скриншот для README
InstallCenter-onefile.spec  сборка в один exe
InstallCenter.spec          сборка в папку
legacy/                     исходная версия на tkinter
```

Настройки сохраняются в `config.json` рядом с приложением. По умолчанию установщики кэшируются в папке `cache`, иконки — в `%LOCALAPPDATA%\InstallCenter\icons`.

## История

- **v1.2** — интерфейс на PySide6 / QML, прогресс загрузки, журнал с изменяемой высотой, обновление источников установщиков, исправления установки и кэширования.
- **v1.1.3** — версия на tkinter: поиск, темы, адаптивная сетка, журнал и отмена скачивания.

[История релизов](https://github.com/serjio04/install-center/releases) · [Инструкция](INSTRUCTION.md)
