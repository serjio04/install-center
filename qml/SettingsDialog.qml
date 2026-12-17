import QtQuick
import QtQuick.Dialogs

// Диалог «Настройки» — модальный оверлей поверх главного окна.
Item {
    id: root
    property bool opened: false
    signal closed()
    Theme { id: theme }
    visible: opened
    z: 200

    // затемнение
    Rectangle {
        anchors.fill: parent
        color: "#000000"
        opacity: root.opened ? 0.45 : 0.0
        visible: root.opened
        Behavior on opacity { NumberAnimation { duration: 150 } }
        MouseArea { anchors.fill: parent; onClicked: root.closed() }
    }

    Rectangle {
        id: card
        anchors.centerIn: parent
        width: Math.min(560, parent.width - 40)
        height: Math.min(660, parent.height - 40)
        radius: 14
        color: theme.bg
        border.color: theme.border
        border.width: 1
        visible: root.opened
        opacity: root.opened ? 1.0 : 0.0
        scale: root.opened ? 1.0 : 0.96
        Behavior on opacity { NumberAnimation { duration: 160 } }
        Behavior on scale { NumberAnimation { duration: 170; easing.type: Easing.OutCubic } }

        Column {
            anchors.fill: parent
            spacing: 0

            // --- шапка ---
            Item {
                width: parent.width
                height: 74
                Column {
                    anchors.left: parent.left
                    anchors.leftMargin: 24
                    anchors.verticalCenter: parent.verticalCenter
                    spacing: 2
                    Text { text: backend.t("settings_title"); color: theme.fg; font.pixelSize: 18; font.bold: true; renderType: Text.NativeRendering }
                    Text { text: backend.t("subtitle"); color: theme.fgMuted; font.pixelSize: 10; renderType: Text.NativeRendering }
                }
            }

            // --- тело (скролл) ---
            Flickable {
                id: body
                width: parent.width
                height: parent.height - 74 - 62
                contentHeight: col.implicitHeight + 8
                clip: true
                boundsBehavior: Flickable.StopAtBounds

                Column {
                    id: col
                    width: body.width
                    spacing: 0
                    leftPadding: 24
                    rightPadding: 24

                    // ===== Оформление =====
                    Text { text: backend.t("appearance"); color: theme.fg; font.pixelSize: 12; font.bold: true; topPadding: 4; bottomPadding: 8; renderType: Text.NativeRendering }
                    Rectangle {
                        width: col.width - 48
                        height: themeCol.implicitHeight + 20
                        radius: 10
                        color: theme.surface
                        border.color: theme.border; border.width: 1
                        Column {
                            id: themeCol
                            anchors.left: parent.left; anchors.right: parent.right
                            anchors.verticalCenter: parent.verticalCenter
                            anchors.margins: 10
                            spacing: 0
                            RadioRow { width: parent.width; text: backend.t("theme_dark_label");   selected: backend.themeChoice === "dark";   onClicked: backend.setTheme("dark") }
                            RadioRow { width: parent.width; text: backend.t("theme_light_label");  selected: backend.themeChoice === "light";  onClicked: backend.setTheme("light") }
                            RadioRow { width: parent.width; text: backend.t("theme_system_label"); selected: backend.themeChoice === "system"; onClicked: backend.setTheme("system") }
                        }
                    }

                    // ===== Язык =====
                    Text { text: backend.t("lang"); color: theme.fg; font.pixelSize: 12; font.bold: true; topPadding: 16; bottomPadding: 8; renderType: Text.NativeRendering }
                    Rectangle {
                        width: col.width - 48
                        height: langCol.implicitHeight + 20
                        radius: 10
                        color: theme.surface
                        border.color: theme.border; border.width: 1
                        Column {
                            id: langCol
                            anchors.left: parent.left; anchors.right: parent.right
                            anchors.verticalCenter: parent.verticalCenter
                            anchors.margins: 10
                            spacing: 0
                            RadioRow { width: parent.width; text: backend.t("lang_ru"); selected: backend.lang === "ru"; onClicked: backend.setLang("ru") }
                            RadioRow { width: parent.width; text: backend.t("lang_en"); selected: backend.lang === "en"; onClicked: backend.setLang("en") }
                        }
                    }

                    // ===== Папка кэша =====
                    Text { text: backend.t("cache_folder"); color: theme.fg; font.pixelSize: 12; font.bold: true; topPadding: 16; bottomPadding: 8; renderType: Text.NativeRendering }
                    Rectangle {
                        width: col.width - 48
                        height: cacheCol.implicitHeight + 20
                        radius: 10
                        color: theme.surface
                        border.color: theme.border; border.width: 1
                        Column {
                            id: cacheCol
                            anchors.left: parent.left; anchors.right: parent.right
                            anchors.verticalCenter: parent.verticalCenter
                            anchors.margins: 12
                            spacing: 10
                            Text {
                                width: parent.width
                                text: backend.cacheDir
                                color: theme.fgSecondary
                                font.pixelSize: 10
                                wrapMode: Text.WrapAnywhere
                                renderType: Text.NativeRendering
                            }
                            Row {
                                spacing: 8
                                PillButton { text: backend.t("choose_folder"); icon: "\uE838"; kind: "secondary"; fontSize: 9; onClicked: folderDialog.open() }
                                PillButton { text: backend.t("default"); kind: "secondary"; fontSize: 9; onClicked: backend.resetCacheDir() }
                            }
                        }
                    }

                    // ===== Обновления =====
                    Text { text: backend.t("updates"); color: theme.fg; font.pixelSize: 12; font.bold: true; topPadding: 16; bottomPadding: 8; renderType: Text.NativeRendering }
                    Rectangle {
                        width: col.width - 48
                        height: updCol.implicitHeight + 20
                        radius: 10
                        color: theme.surface
                        border.color: theme.border; border.width: 1
                        Column {
                            id: updCol
                            anchors.left: parent.left; anchors.right: parent.right
                            anchors.verticalCenter: parent.verticalCenter
                            anchors.margins: 12
                            spacing: 10
                            Row {
                                spacing: 8
                                PillButton {
                                    text: backend.t("check_updates"); icon: "\uE72C"; kind: "secondary"; fontSize: 9
                                    active: !backend.checkingUpdates
                                    onClicked: backend.checkUpdates()
                                }
                                PillButton {
                                    text: backend.t("updates_open"); icon: "\uE8A7"; kind: "ghost"; fontSize: 9
                                    visible: backend.updateUrl !== ""
                                    active: backend.updateUrl !== ""
                                    onClicked: backend.openRelease()
                                }
                            }
                            Text {
                                width: parent.width
                                visible: backend.updateStatus !== ""
                                text: backend.updateStatus
                                color: backend.updateStatus === backend.t("updates_error") ? theme.danger
                                     : (backend.updateStatus === backend.t("updates_none") ? theme.fgMuted : theme.success)
                                font.pixelSize: 10
                                wrapMode: Text.WordWrap
                                renderType: Text.NativeRendering
                            }
                        }
                    }

                    // ===== О программе =====
                    Text { text: backend.t("about"); color: theme.fg; font.pixelSize: 12; font.bold: true; topPadding: 16; bottomPadding: 8; renderType: Text.NativeRendering }
                    Rectangle {
                        width: col.width - 48
                        height: aboutCol.implicitHeight + 20
                        radius: 10
                        color: theme.surface
                        border.color: theme.border; border.width: 1
                        Column {
                            id: aboutCol
                            anchors.left: parent.left; anchors.right: parent.right
                            anchors.verticalCenter: parent.verticalCenter
                            anchors.margins: 12
                            spacing: 6
                            Text {
                                width: parent.width
                                text: backend.t("about_text")
                                color: theme.fgSecondary
                                font.pixelSize: 12
                                lineHeight: 1.25
                                wrapMode: Text.WordWrap
                                renderType: Text.NativeRendering
                            }
                            Text { text: backend.appName + "  ·  v" + backend.version; color: theme.fgMuted; font.pixelSize: 10; renderType: Text.NativeRendering }
                        }
                    }

                    Item { width: 1; height: 18 }
                }
            }

            // --- подвал ---
            Item {
                width: parent.width
                height: 62
                PillButton {
                    anchors.right: parent.right
                    anchors.rightMargin: 24
                    anchors.verticalCenter: parent.verticalCenter
                    text: backend.t("close")
                    kind: "primary"
                    onClicked: root.closed()
                }
                Text {
                    anchors.left: parent.left
                    anchors.leftMargin: 24
                    anchors.verticalCenter: parent.verticalCenter
                    text: "v" + backend.version
                    color: theme.fgMuted
                    font.pixelSize: 10
                    renderType: Text.NativeRendering
                }
            }
        }
    }

    FileDialog {
        id: folderDialog
        fileMode: FileDialog.Directory
        title: backend.t("choose_cache")
        onAccepted: {
            var u = selectedFile.toString()
            if (u.indexOf("file:///") === 0) u = u.substring(8)
            else if (u.indexOf("file://") === 0) u = u.substring(7)
            u = decodeURIComponent(u)
            backend.setCacheDir(u)
        }
    }
}