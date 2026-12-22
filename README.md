<div align="center">
  <img src="assets/icon64.png" width="80" height="80" alt="Логотип Install Center" />
  <h1>Install Center</h1>
  <p>Пакетная установка программ для Windows</p>
  <p><b>Windows 10 и 11 (x64)</b> · Переносимый EXE · PySide6 / QML</p>
  <p><img src="https://img.shields.io/github/v/release/serjio04/install-center?label=%D0%A0%D0%B5%D0%BB%D0%B8%D0%B7&amp;color=16A3A3&amp;style=for-the-badge" alt="Последний релиз Install Center" /></p>
  <a href="https://github.com/serjio04/install-center/releases/latest/download/InstallCenter.exe">
    <img src="https://img.shields.io/badge/%D0%A1%D0%BA%D0%B0%D1%87%D0%B0%D1%82%D1%8C-Windows_x64-2563EB?style=for-the-badge&amp;logo=windows&amp;logoColor=white" alt="Скачать Install Center для Windows x64" />
  </a>
  <p>
    <a href="https://github.com/serjio04/install-center/releases/latest">Страница релиза</a> ·
    <a href="https://github.com/serjio04/install-center/releases">Все релизы</a> ·
    <a href="https://github.com/serjio04/install-center/issues">Сообщить об ошибке</a>
  </p>
</div>

<p align="center">
  <a href="#quick-start">Быстрый старт</a> ·
  <a href="#catalog">Каталог программ</a> ·
  <a href="#settings">Настройки</a> ·
  <a href="#build">Запуск и сборка</a> ·
  <a href="#license">Лицензия</a>
</p>

## О программе

Install Center помогает установить набор программ за один запуск. Выберите нужные позиции, и приложение скачает установщики из источников разработчиков и запустит их по очереди. В каталоге работают поиск, проверка установленных программ и отображение размера загрузки, если источник сообщает его.

<p align="center">
  <img src="assets/screenshot-main.png" width="900" alt="Главное окно Install Center в тёмной теме — поиск, карточки программ и журнал операций" />
</p>

<a name="quick-start"></a>

## Быстрый старт

Понадобятся Windows 10 или 11 (x64) и доступ в интернет. Готовый `InstallCenter.exe` запускается без установки Install Center и Python.

1. Скачайте [InstallCenter.exe](https://github.com/serjio04/install-center/releases/latest/download/InstallCenter.exe) и запустите его.
2. Найдите и отметьте нужные программы. В карточках отображаются размер установщика, если он известен, и статус установки.
3. Нажмите **«Скачать и установить»**. Windows может запросить подтверждение UAC при запуске установщиков.
4. Следите за этапами и ошибками в журнале. **«Отменить»** или `Esc` прерывает загрузку и останавливает очередь. Уже запущенный установщик завершает работу отдельно.

При включённой **«Тихой установке»** Install Center передаёт соответствующие параметры поддерживаемым установщикам. При ошибке тихого запуска приложение пробует обычный режим. Сбой отдельного установщика фиксируется в журнале, и очередь продолжает работу.

<a name="catalog"></a>

## Каталог программ

Для части программ Install Center определяет ссылку на актуальный установщик перед загрузкой через GitHub Releases или сайт разработчика.

| Программа | Источник |
| --- | --- |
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
| VLC Media Player | [videolan.org/vlc](https://www.videolan.org/vlc/) |
| Яндекс Браузер | [browser.yandex.ru](https://browser.yandex.ru/) |
| Яндекс Музыка | [music.yandex.ru](https://music.yandex.ru/) |

Пункт **Behringer 2902 Driver** копирует встроенный ZIP-архив в папку «Загрузки» для ручной установки.

<a name="settings"></a>

## Настройки

- Русский и английский интерфейс, светлая, тёмная и системная темы.
- Папка `cache` рядом с приложением используется по умолчанию. В настройках можно выбрать другую папку. Опция **«Удалять после установки»** очищает кэш после успешного завершения очереди.
- `config.json` рядом с приложением хранит настройки. Иконки каталога кэшируются в `%LOCALAPPDATA%\InstallCenter\icons`.
- В разделе **«Обновления»** можно проверить новые версии Install Center и открыть страницу релиза.

<a name="build"></a>

## Запуск и сборка

### Запуск из исходников

Откройте PowerShell на Windows. Команды рассчитаны на 64-битный Python 3.13.

```powershell
git clone https://github.com/serjio04/install-center.git
Set-Location install-center
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

### Сборка для Windows

Из корня репозитория выполните команды в том же окружении.

```powershell
.\.venv\Scripts\python.exe -m pip install pyinstaller
.\.venv\Scripts\python.exe -m PyInstaller --noconfirm --clean --distpath .\build\release InstallCenter-onefile.spec
```

Готовый файл появится в `build/release/InstallCenter.exe`. Для сборки в папку с библиотеками используйте `InstallCenter.spec` вместо `InstallCenter-onefile.spec`. Результат будет в `build/release/InstallCenter/`.

Чтобы включить драйвер Behringer в свою сборку, положите `BEHRINGER_2902_X64_2.8.40.zip` в корень репозитория перед запуском PyInstaller. Архив добавляется в сборку при наличии файла.

### Структура проекта

| Путь | Назначение |
| --- | --- |
| [`main.py`](main.py) | Запуск приложения и загрузка QML |
| [`backend.py`](backend.py) | Связь между интерфейсом и логикой установки |
| [`core/logic.py`](core/logic.py) | Каталог, загрузка, запуск установщиков и проверки Windows |
| [`qml/`](qml/) | Интерфейс на Qt Quick |
| [`legacy/`](legacy/) | Предыдущая версия интерфейса на tkinter |

<a name="license"></a>

## Лицензия

Исходный код Install Center распространяется по [лицензии MIT](LICENSE). Для сторонних компонентов, включая Qt/PySide6, программы из каталога, их установщики, драйверы и товарные знаки, действуют условия соответствующих правообладателей. [Лицензии Qt for Python](https://doc.qt.io/qtforpython-6/licenses.html).
