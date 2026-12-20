# -*- coding: utf-8 -*-
"""Install Center (QML) — точка входа.

QGuiApplication + QQmlApplicationEngine; backend (QObject) проброшен в QML
как контекстное свойство `backend`.
"""
import sys
import os

# Рендер-бэкенд Qt Quick: OpenGL вместо Direct3D по умолчанию.
# На части Windows-драйверов D3D-путь вызывал мерцание окна/рабочего
# стола при наведении курсора. OpenGL рендерит стабильно.
os.environ.setdefault("QSG_RHI_BACKEND", "opengl")

BASE = os.path.dirname(os.path.abspath(__file__))
if BASE not in sys.path:
    sys.path.insert(0, BASE)

from PySide6.QtGui import QGuiApplication, QIcon
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtCore import QUrl, QTimer

from backend import Backend


def main():
    app = QGuiApplication(sys.argv)
    app.setApplicationName("Install Center")
    app.setOrganizationName("InstallCenter")

    backend = Backend()
    app.setApplicationVersion(backend.version)

    # Иконка приложения (панель задач)
    for cand in (os.path.join(BASE, "assets", "app.ico"),
                 os.path.join(BASE, "app.ico")):
        if os.path.isfile(cand):
            app.setWindowIcon(QIcon(cand))
            break

    engine = QQmlApplicationEngine()
    engine.rootContext().setContextProperty("backend", backend)

    qml = os.path.join(BASE, "qml", "Main.qml")
    engine.load(QUrl.fromLocalFile(qml))
    if not engine.rootObjects():
        sys.stderr.write("QML LOAD FAILED\n")
        return 2

    # Синхронный детект установленных программ (быстро) — статусы сразу,
    # без «проверки…» и последующей подгрузки.
    backend.refresh_installed()
    # Фоновая подгрузка размеров и недостающих иконок (не блокирует старт).
    backend.start_background()

    rc = app.exec()
    backend.shutdown()
    return rc


if __name__ == "__main__":
    sys.exit(main())
