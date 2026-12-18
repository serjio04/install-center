import QtQuick
import QtQuick.Window
import QtQuick.Layouts

Window {
    id: win
    width: 1120
    height: 760
    minimumWidth: 760
    minimumHeight: 560
    visible: true
    title: backend.appName
    color: theme.bg

    Theme { id: theme }

    property bool settingsOpen: false
    property bool helpOpen: false

    // Каркас окна на якорях (не ColumnLayout): в этой сборке Qt лейаут
    // ненадёжно пересчитывается при смене высоты журнала, из-за чего список
    // программ уезжал под панель журнала. Якоря пересчитываются мгновенно:
    // content.bottom -> logPanel.top, и список всегда заканчивается над журналом.
    Item {
        id: frame
        anchors.fill: parent

        // ================= ШАПКА =================
        Rectangle {
            id: header
            anchors.top: parent.top
            anchors.left: parent.left
            anchors.right: parent.right
            height: 68
            color: theme.header
            Rectangle { anchors.bottom: parent.bottom; width: parent.width; height: 1; color: theme.border }

            RowLayout {
                anchors.fill: parent
                anchors.leftMargin: 20
                anchors.rightMargin: 16
                spacing: 10

                Image {
                    Layout.preferredWidth: 32; Layout.preferredHeight: 32
                    source: backend.appIconPath
                    sourceSize: Qt.size(64, 64)
                    smooth: true
                    visible: status === Image.Ready
                }
                ColumnLayout {
                    spacing: 1
                    Text { text: backend.appName; color: theme.fg; font.pixelSize: 16; font.bold: true; renderType: Text.NativeRendering }
                    Text { text: backend.t("subtitle"); color: theme.fgMuted; font.pixelSize: 10; renderType: Text.NativeRendering }
                }
                Item { Layout.fillWidth: true }

                Rectangle {
                    Layout.preferredWidth: 220
                    Layout.preferredHeight: 32
                    radius: 8
                    color: theme.surface
                    border.color: searchIn.activeFocus ? theme.accent : theme.border
                    border.width: 1
                    RowLayout {
                        anchors.fill: parent
                        anchors.leftMargin: 10; anchors.rightMargin: 8
                        spacing: 6
                        Text { text: "\uE721"; font.family: "Segoe MDL2 Assets"; font.pixelSize: 13; color: theme.fgMuted }
                        TextInput {
                            id: searchIn
                            Layout.fillWidth: true
                            color: theme.fg
                            selectionColor: theme.accent
                            selectedTextColor: theme.accentFg
                            font.pixelSize: 11
                            clip: true
                            verticalAlignment: TextInput.AlignVCenter
                            onTextChanged: backend.setSearch(text)
                            Text {
                                visible: !searchIn.text && !searchIn.activeFocus
                                anchors.verticalCenter: parent.verticalCenter
                                text: backend.t("search_placeholder")
                                color: theme.fgMuted
                                font.pixelSize: 11
                            }
                        }
                        Text {
                            visible: searchIn.text.length > 0
                            text: "\uE711"
                            font.family: "Segoe MDL2 Assets"
                            font.pixelSize: 12
                            color: theme.fgMuted
                            MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: { searchIn.text = ""; searchIn.focus = true } }
                        }
                    }
                }

                IconButton { glyph: backend.isDark ? "\uE706" : "\uE708"; onClicked: backend.toggleTheme() }
                IconButton { glyph: "\uE713"; onClicked: win.settingsOpen = true }
                IconButton { glyph: "\uE897"; onClicked: win.helpOpen = true }
            }
        }

        // ================= ТУЛБАР =================
        Rectangle {
            id: toolbar
            anchors.top: header.bottom
            anchors.left: parent.left
            anchors.right: parent.right
            height: 54
            color: theme.bg

            RowLayout {
                anchors.fill: parent
                anchors.leftMargin: 20; anchors.rightMargin: 20
                spacing: 10

                Rectangle {
                    Layout.preferredHeight: 32
                    Layout.preferredWidth: selTxt.implicitWidth + 24
                    radius: 8
                    color: selMa.containsMouse ? theme.surfaceHover : theme.surface
                    border.color: theme.border; border.width: 1
                    Text {
                        id: selTxt
                        anchors.centerIn: parent
                        text: backend.selectedCount > 0 ? backend.t("deselect_all") : backend.t("select_all")
                        color: theme.fgSecondary
                        font.pixelSize: 11
                        renderType: Text.NativeRendering
                    }
                    MouseArea { id: selMa; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                        enabled: !backend.isInstalling
                        onClicked: backend.selectedCount > 0 ? backend.deselectAll() : backend.selectAll() }
                }

                PillButton {
                    text: backend.t("clear_cache"); icon: "\uE74D"; kind: "secondary"; fontSize: 11
                    Layout.preferredHeight: 32
                    active: !backend.isInstalling
                    onClicked: backend.clearCache()
                }

                CheckBox {
                    text: backend.t("silent_install")
                    interactive: !backend.isInstalling
                    checked: backend.silent
                    onToggled: backend.setSilent(!backend.silent)
                }
                CheckBox {
                    text: backend.t("delete_after_install")
                    interactive: !backend.isInstalling
                    checked: backend.autoClear
                    onToggled: backend.setAutoClear(!backend.autoClear)
                }

                Rectangle {
                    Layout.preferredHeight: 26
                    Layout.preferredWidth: countTxt.implicitWidth + 20
                    radius: 13
                    color: theme.chipBg
                    Text {
                        id: countTxt
                        anchors.centerIn: parent
                        text: backend.countText
                        color: theme.chipFg
                        font.pixelSize: 10
                        renderType: Text.NativeRendering
                    }
                }

                Item { Layout.fillWidth: true }

                Rectangle {
                    visible: backend.isInstalling
                    Layout.preferredHeight: 32
                    Layout.preferredWidth: cancelTxt.implicitWidth + 24
                    radius: 8
                    color: cancelMa.containsMouse ? Qt.darker(theme.danger, 1.12) : theme.danger
                    Text { id: cancelTxt; anchors.centerIn: parent; text: backend.t("cancel_btn"); color: "#fff"; font.pixelSize: 11; font.bold: true; renderType: Text.NativeRendering }
                    MouseArea { id: cancelMa; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: backend.cancelInstall() }
                }

                PillButton {
                    text: backend.installText
                    icon: "\uE896"
                    kind: "primary"
                    active: backend.selectedCount > 0 && !backend.isInstalling
                    onClicked: backend.startInstall()
                }
            }
        }

        // ================= КОНТЕНТ =================
        ColumnLayout {
            id: content
            anchors.top: toolbar.bottom
            anchors.left: parent.left
            anchors.right: parent.right
            anchors.bottom: backend.isInstalling ? progressPanel.top : logPanel.top
            anchors.leftMargin: 20
            anchors.rightMargin: 12
            anchors.topMargin: 4
            anchors.bottomMargin: 6
            spacing: 2

            // заголовок списка + кнопка обновления размеров/статусов
            RowLayout {
                Layout.fillWidth: true
                spacing: 8
                Text {
                    text: backend.t("available_header")
                    color: theme.fg
                    font.pixelSize: 12
                    font.bold: true
                    Layout.fillWidth: true
                    renderType: Text.NativeRendering
                }
                IconButton { glyph: "\uE72C"; onClicked: backend.refreshAll() }
            }

            Item {
                id: gridArea
                Layout.fillWidth: true
                Layout.fillHeight: true

                GridView {
                    id: grid
                    objectName: "programsGrid"
                    anchors.fill: parent
                    anchors.rightMargin: 10
                    bottomMargin: 6
                    topMargin: 2
                    boundsBehavior: Flickable.StopAtBounds
                    // адаптивная сетка: 1–4 колонки в зависимости от ширины
                    property int cols: Math.max(1, Math.min(4, Math.floor((width + 14) / 316)))
                    cellWidth: Math.floor(width / cols)
                    cellHeight: 134          // карточка 124 + зазор 10
                    model: backend.programs
                    cacheBuffer: 0           // без кэша — без «прыжков»/pop-in при скролле
                    clip: true

                    delegate: ProgramCard {
                        item: modelData
                        width: grid.cellWidth - 14   // горизонтальный зазор 14
                        height: 124                  // ровно под implicitHeight карточки
                    }
                }

                Rectangle {
                    id: scrollbar
                    width: 8
                    radius: 4
                    color: theme.borderStrong
                    opacity: (grid.moving || scrollbarMa.containsMouse) ? 0.9 : 0.0
                    visible: opacity > 0.01
                    Behavior on opacity { NumberAnimation { duration: 150 } }
                    anchors.right: parent.right
                    anchors.top: parent.top
                    anchors.bottom: parent.bottom
                    readonly property real trackH: height
                    readonly property real thumbH: Math.max(30, trackH * grid.visibleArea.heightRatio)
                    y: (trackH - thumbH) * grid.visibleArea.yPosition
                    height: thumbH
                    MouseArea { id: scrollbarMa; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor }
                }

                Column {
                    anchors.centerIn: parent
                    visible: backend.visibleCount === 0
                    spacing: 8
                    Text { anchors.horizontalCenter: parent.horizontalCenter; text: "\uE721"; font.family: "Segoe MDL2 Assets"; font.pixelSize: 40; color: theme.fgDisabled }
                    Text { anchors.horizontalCenter: parent.horizontalCenter; text: backend.t("empty_title"); color: theme.fgSecondary; font.pixelSize: 14; font.bold: true; renderType: Text.NativeRendering }
                    Text { anchors.horizontalCenter: parent.horizontalCenter; text: backend.t("empty_hint"); color: theme.fgMuted; font.pixelSize: 10; renderType: Text.NativeRendering }
                }
            }
        }

        // ================= ЖУРНАЛ =================
        LogPanel {
            id: logPanel
            objectName: "logPanel"
            anchors.left: parent.left
            anchors.right: parent.right
            anchors.bottom: statusBar.top
            anchors.leftMargin: 20
            anchors.rightMargin: 12
            anchors.bottomMargin: 6
        }

        // ================= СТАТУС-БАР =================
        Rectangle {
            id: statusBar
            anchors.left: parent.left
            anchors.right: parent.right
            anchors.bottom: parent.bottom
            height: 30
            color: theme.panel
            Rectangle { anchors.top: parent.top; width: parent.width; height: 1; color: theme.border }

            RowLayout {
                anchors.fill: parent
                anchors.leftMargin: 20; anchors.rightMargin: 20
                spacing: 8
                Rectangle { 
                    width: 8; height: 8; radius: 4 
                    color: backend.isInstalling ? theme.accent : theme.fgDisabled
                    Behavior on color { ColorAnimation { duration: 200 } }
                }
                Text { text: backend.statusText; color: theme.fgSecondary; font.pixelSize: 11; Layout.fillWidth: true; elide: Text.ElideRight; renderType: Text.NativeRendering }
                Text { text: "v" + backend.version; color: theme.fgMuted; font.pixelSize: 10; renderType: Text.NativeRendering }
            }
        }

        // ============ ПРОГРЕСС ЗАГРУЗКИ (между списком и журналом) ============
        // Сиблинг logPanel внутри frame: content.bottom -> progressPanel.top,
        // progressPanel.bottom -> logPanel.top. Никогда не перекрывает журнал
        // и не «уезжает» под него: список прижат к верху прогресс-панели.
        Rectangle {
            id: progressPanel
            objectName: "progressPanel"
            anchors.left: parent.left
            anchors.right: parent.right
            anchors.bottom: logPanel.top
            anchors.leftMargin: 20
            anchors.rightMargin: 12
            anchors.bottomMargin: 6
            height: backend.isInstalling ? 48 : 0
            visible: backend.isInstalling
            clip: true
            radius: 10
            color: theme.panel
            border.color: theme.borderStrong
            border.width: 1
            
            // Анимация появления
            Behavior on height { NumberAnimation { duration: 200; easing.type: Easing.OutCubic } }
            Behavior on opacity { NumberAnimation { duration: 150 } }
            opacity: backend.isInstalling ? 1.0 : 0.0

            ColumnLayout {
                anchors.fill: parent
                anchors.leftMargin: 14
                anchors.rightMargin: 14
                anchors.topMargin: 7
                anchors.bottomMargin: 8
                spacing: 6

                RowLayout {
                    Layout.fillWidth: true
                    spacing: 9
                    Text {
                        text: "\uE896"
                        font.family: "Segoe MDL2 Assets"
                        font.pixelSize: 15
                        color: theme.accent
                    }
                    Text {
                        text: {
                            var ph = backend.currentPhase
                            var nm = backend.currentName
                            var lbl = ph === "check" ? backend.t("phase_check")
                                    : ph === "install" ? backend.t("phase_install")
                                    : ph === "copy" ? backend.t("phase_copy")
                                    : backend.t("phase_download")
                            return nm ? (lbl + " · " + nm) : lbl
                        }
                        color: theme.fg
                        font.pixelSize: 12
                        font.bold: true
                        elide: Text.ElideRight
                        Layout.fillWidth: true
                        renderType: Text.NativeRendering
                    }
                    Text {
                        text: Math.round(backend.currentPercent) + "%"
                        color: theme.accentText
                        font.pixelSize: 13
                        font.bold: true
                        renderType: Text.NativeRendering
                    }
                }

                Rectangle {
                    Layout.fillWidth: true
                    height: 8
                    radius: 4
                    color: theme.bgAlt
                    clip: true
                    Rectangle {
                        anchors.left: parent.left
                        anchors.top: parent.top
                        anchors.bottom: parent.bottom
                        width: parent.width * (backend.currentPercent / 100.0)
                        color: theme.accent
                        radius: 4
                        Behavior on width { NumberAnimation { duration: 120 } }
                    }
                }
            }
        }
    }

    // ================= ТОСТ =================
    Rectangle {
        id: toast
        property string msg: ""
        property string kind: "info"
        property bool shown: false
        width: toastRow.implicitWidth + 34
        height: 46
        radius: 10
        color: theme.panel
        border.color: theme.borderStrong
        border.width: 1
        anchors.right: parent.right
        anchors.bottom: parent.bottom
        anchors.rightMargin: 24
        anchors.bottomMargin: 52
        opacity: shown ? 1.0 : 0.0
        visible: opacity > 0.01
        z: 300
        Behavior on opacity { NumberAnimation { duration: 180 } }
        Behavior on anchors.bottomMargin { NumberAnimation { duration: 180 } }

        Row {
            id: toastRow
            anchors.centerIn: parent
            spacing: 10
            Rectangle {
                width: 4; height: 26; radius: 2
                color: toast.kind === "success" ? theme.success
                     : toast.kind === "danger" ? theme.danger
                     : toast.kind === "warning" ? theme.warning : theme.accent
                anchors.verticalCenter: parent.verticalCenter
            }
            Text {
                text: toast.kind === "success" ? "\uE73E" : toast.kind === "danger" ? "\uE783"
                    : toast.kind === "warning" ? "\uE7BA" : "\uE946"
                font.family: "Segoe MDL2 Assets"
                font.pixelSize: 15
                color: toast.kind === "success" ? theme.success
                     : toast.kind === "danger" ? theme.danger
                     : toast.kind === "warning" ? theme.warning : theme.accent
                anchors.verticalCenter: parent.verticalCenter
            }
            Text {
                text: toast.msg
                color: theme.fg
                font.pixelSize: 11
                anchors.verticalCenter: parent.verticalCenter
                renderType: Text.NativeRendering
            }
        }
    }

    Timer { id: toastTimer; interval: 2800; onTriggered: toast.shown = false }

    // ================= ДИАЛОГИ =================
    SettingsDialog {
        id: settingsDialog
        anchors.fill: parent
        opened: win.settingsOpen
        onClosed: win.settingsOpen = false
    }
    HelpDialog {
        id: helpDialog
        anchors.fill: parent
        opened: win.helpOpen
        onClosed: win.helpOpen = false
    }

    Connections {
        target: backend
        function onToastRequested(message, kind) {
            toast.msg = message
            toast.kind = kind
            toast.shown = true
            toastTimer.restart()
        }
    }
}
