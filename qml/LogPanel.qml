import QtQuick

// Сворачиваемая панель журнала операций. Модель — backend.logs ({text, kind}).
// Высоту меняют колесом мыши по верхней кромке (наведите на «ручку»); шеврон
// сворачивает/разворачивает панель. (Drag по пикселям не работает в этой сборке
// Qt — у mouse-события нет абсолютных координат, только относительные x/y.)
Rectangle {
    id: root
    property bool collapsed: true   // по умолчанию свёрнут — списку больше места; разворачивается шевроном
    property int expandedHeight: 150        // текущая высота в развёрнутом виде (регулируемая)
    readonly property int minH: 90
    readonly property int maxH: 360
    Theme { id: theme }

    color: theme.surface
    border.color: theme.border
    border.width: 1
    radius: 10
    height: collapsed ? 38 : expandedHeight
    clip: true

    // --- шапка ---
    Item {
        id: header
        anchors.top: parent.top
        anchors.left: parent.left
        anchors.right: parent.right
        height: 38

        Text {
            id: logTitle
            anchors.left: parent.left
            anchors.leftMargin: 14
            anchors.verticalCenter: parent.verticalCenter
            text: backend.t("log_title")
            color: theme.fgSecondary
            font.pixelSize: 12
            font.bold: true
            renderType: Text.NativeRendering
        }

        // свернуть/развернуть
        Text {
            id: chev
            anchors.right: parent.right
            anchors.rightMargin: 12
            anchors.verticalCenter: parent.verticalCenter
            text: root.collapsed ? "\uE744" : "\uE711"   // свёрнут: ChevronUp; развёрнут: крестик (скрыть)
            font.family: "Segoe MDL2 Assets"
            font.pixelSize: 12
            color: chMa.containsMouse ? theme.fg : theme.fgMuted
            MouseArea {
                id: chMa
                anchors.fill: parent
                hoverEnabled: true
                cursorShape: Qt.PointingHandCursor
                onClicked: root.collapsed = !root.collapsed
            }
        }

        // очистить
        Text {
            anchors.right: chev.left
            anchors.rightMargin: 12
            anchors.verticalCenter: parent.verticalCenter
            text: backend.t("clear_log")
            color: clMa.containsMouse ? theme.fg : theme.fgMuted
            font.pixelSize: 10
            renderType: Text.NativeRendering
            MouseArea {
                id: clMa
                anchors.fill: parent
                hoverEnabled: true
                cursorShape: Qt.PointingHandCursor
                onClicked: backend.clearLogs()
            }
        }
    }

    // --- тело: список записей ---
    ListView {
        id: logList
        anchors.top: header.bottom
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.bottom: parent.bottom
        anchors.margins: 6
        anchors.topMargin: 0
        clip: true
        boundsBehavior: Flickable.StopAtBounds
        model: backend.logs
        spacing: 2

        delegate: Text {
            width: logList.width - 4
            text: modelData.text
            color: root.kindColor(modelData.kind)
            font.pixelSize: 11
            wrapMode: Text.WordWrap
            renderType: Text.NativeRendering
        }
    }

    function kindColor(k) {
        if (k === "success") return theme.success
        if (k === "danger")  return theme.danger
        if (k === "warning") return theme.warning
        return theme.fgSecondary
    }

    // --- изменение размера: колесом мыши по верхней кромке / шапке ---
    // (drag по пикселям не работает в этой сборке Qt — у mouse-события нет
    //  абсолютных координат, только относительные x/y; поэтому wheel.)
    MouseArea {
        id: resizeHandle
        anchors.top: parent.top
        anchors.left: parent.left
        anchors.right: parent.right
        height: 12
        z: 20
        enabled: !root.collapsed
        cursorShape: Qt.SizeVerCursor
        onWheel: function (wheel) {
            var d = wheel.angleDelta.y
            if (d === 0) return
            root.expandedHeight = Math.max(root.minH, Math.min(root.maxH,
                root.expandedHeight + Math.round(d / 10)))
        }

        // индикатор-ручка по центру верхней кромки
        Rectangle {
            anchors.centerIn: parent
            width: 44; height: 3
            radius: 2
            color: resizeHandle.containsMouse ? theme.fgMuted : theme.borderStrong
            visible: !root.collapsed
            Behavior on color { ColorAnimation { duration: 120 } }
        }

        // подсказка при наведении на кромку
        Rectangle {
            visible: resizeHandle.containsMouse && !root.collapsed
            anchors.top: parent.top
            anchors.topMargin: 16
            anchors.horizontalCenter: parent.horizontalCenter
            width: resizeTipText.implicitWidth + 22
            height: resizeTipText.implicitHeight + 12
            radius: 7
            color: theme.tooltipBg
            border.color: theme.borderStrong
            border.width: 1
            z: 40
            Text {
                id: resizeTipText
                anchors.centerIn: parent
                text: backend.t("resize_log_hint")
                color: theme.tooltipFg
                font.pixelSize: 11
                renderType: Text.NativeRendering
            }
        }
    }

    // автопрокрутка к последним записям
    Connections {
        target: backend
        function onLogsChanged() {
            Qt.callLater(function () {
                if (logList.count > 0 && !root.collapsed)
                    logList.positionViewAtEnd()
            })
        }
    }
}