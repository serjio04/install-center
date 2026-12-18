import QtQuick

// Карточка программы — точь-в-точь как эталон v1.1.3:
//   верх: иконка 44 + название/описание + чекбокс 18 (справа вверху)
//   низ:  точка статуса + статус-текст + кнопка действия (справа внизу)
// `item` — ProgramItem (из backend.programs).
Rectangle {
    id: root
    property var item
    Theme { id: theme }

    readonly property bool sel: item ? item.selected : false
    readonly property int instState: item ? item.installedState : -1

    implicitWidth: 300
    implicitHeight: 124
    radius: 10
    color: sel ? theme.accentSoft : (hover.hovered ? theme.surfaceHover : theme.surface)
    border.color: sel ? theme.accent : (hover.hovered ? theme.borderStrong : theme.border)
    border.width: sel ? 2 : 1

    Behavior on color { ColorAnimation { duration: 110 } }
    Behavior on border.color { ColorAnimation { duration: 110 } }

    // Клик по любой части карточки (кроме кнопки действия) — переключить выбор.
    MouseArea {
        id: hover
        anchors.fill: parent
        hoverEnabled: true
        cursorShape: Qt.PointingHandCursor
        onClicked: if (root.item) root.item.toggle()
        onHoveredChanged: {
            if (hover.hovered) tipTimer.restart()
            else { tip.opacity = 0.0; tipTimer.stop() }
        }
    }

    // Самодостаточный тултип с полным описанием (длинные описания вроде ArtCraft).
    Timer { id: tipTimer; interval: 450; repeat: false
        onTriggered: if (hover.hovered && root.item && root.item.description.length > 62) tip.opacity = 1.0 }

    Rectangle {
        id: tip
        z: 60
        opacity: 0.0
        visible: opacity > 0.01
        width: Math.min(tipText.implicitWidth + 22, 300)
        height: tipText.implicitHeight + 16
        radius: 8
        color: theme.tooltipBg
        border.color: theme.borderStrong
        border.width: 1
        x: Math.max(6, Math.min(hover.mouseX + 16, root.width - width - 6))
        y: (hover.mouseY - height - 12 < 6) ? Math.min(hover.mouseY + 22, root.height - height - 6)
                                            : hover.mouseY - height - 12
        Text {
            id: tipText
            anchors.centerIn: parent
            width: parent.width - 22
            text: root.item ? root.item.description : ""
            color: theme.tooltipFg
            font.pixelSize: 11
            wrapMode: Text.WordWrap
            renderType: Text.NativeRendering
        }
        Behavior on opacity { NumberAnimation { duration: 120 } }
    }

    // ---------- НИЗ: точка + статус + кнопка действия ----------
    Item {
        id: bottomRow
        anchors.bottom: parent.bottom
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.bottomMargin: 12
        anchors.leftMargin: 14
        anchors.rightMargin: 12
        height: 26

        Rectangle {
            id: statusDot
            width: 8; height: 8
            radius: 4
            anchors.left: parent.left
            anchors.verticalCenter: parent.verticalCenter
            color: {
                var d = root.item ? root.item.dotColor : "muted";
                if (d === "success") return theme.success;
                if (d === "accent")  return theme.accent;
                return theme.fgDisabled;
            }
        }

        // Кнопка действия: «Открыть сайт» / «Установить» / «В Загрузки»
        Item {
            id: actionBtn
            anchors.right: parent.right
            anchors.verticalCenter: parent.verticalCenter
            width: actionLabel.implicitWidth + 36
            height: 26

            Rectangle {
                anchors.fill: parent
                radius: 6
                readonly property string kind: root.item ? root.item.actionKind : "ghost"
                color: kind === "primary"
                       ? (am.pressed ? theme.accentPressed : (am.containsMouse ? theme.accentHover : theme.accent))
                       : (am.pressed ? theme.surfacePressed : (am.containsMouse ? theme.surfaceHover : "transparent"))
                border.color: kind === "secondary" ? theme.borderStrong : "transparent"
                border.width: kind === "secondary" ? 1 : 0
            }

            Row {
                anchors.centerIn: parent
                spacing: 5
                Text {
                    anchors.verticalCenter: parent.verticalCenter
                    text: root.item ? root.item.actionIcon : ""
                    font.family: "Segoe MDL2 Assets"
                    font.pixelSize: 11
                    color: (root.item && root.item.actionKind === "primary") ? "#ffffff" : theme.accentText
                }
                Text {
                    id: actionLabel
                    anchors.verticalCenter: parent.verticalCenter
                    text: root.item ? root.item.actionText : ""
                    font.pixelSize: 11
                    color: (root.item && root.item.actionKind === "primary") ? "#ffffff" : theme.accentText
                }
            }

            MouseArea {
                id: am
                anchors.fill: parent
                hoverEnabled: true
                cursorShape: Qt.PointingHandCursor
                onClicked: if (root.item) root.item.doAction()
            }
        }

        Text {
            anchors.left: statusDot.right
            anchors.leftMargin: 7
            anchors.right: actionBtn.left
            anchors.rightMargin: 7
            anchors.verticalCenter: parent.verticalCenter
            text: root.item ? root.item.statusText : ""
            color: theme.fgMuted
            font.pixelSize: 11
            elide: Text.ElideRight
            renderType: Text.NativeRendering
        }
    }

    // ---------- ВЕРХ: иконка + название/описание + чекбокс ----------
    Item {
        id: topRow
        anchors.top: parent.top
        anchors.topMargin: 13
        anchors.left: parent.left
        anchors.leftMargin: 14
        anchors.right: parent.right
        anchors.rightMargin: 12
        anchors.bottom: bottomRow.top
        anchors.bottomMargin: 4

        Rectangle {
            id: iconTile
            width: 44; height: 44
            anchors.left: parent.left
            anchors.verticalCenter: parent.verticalCenter
            radius: 10
            color: "#ffffff"
            border.color: Qt.rgba(0, 0, 0, 0.08)
            border.width: 1

            Image {
                id: programIcon
                anchors.centerIn: parent
                width: 32; height: 32
                source: (root.item && root.item.hasIcon) ? root.item.iconPath : ""
                sourceSize: Qt.size(64, 64)
                smooth: true
                mipmap: true
                visible: status === Image.Ready
            }
            Text {
                anchors.centerIn: parent
                text: root.item ? root.item.letter : "?"
                color: root.item ? root.item.color1 : theme.accent
                font.pixelSize: 18
                font.bold: true
                visible: !programIcon.visible
            }
        }

        // Чекбокс выбора (вверху справа, как в эталоне)
        Rectangle {
            id: chk
            width: 18; height: 18
            radius: 4
            anchors.right: parent.right
            anchors.top: parent.top
            color: root.sel ? theme.accent : "transparent"
            border.color: root.sel ? theme.accent : theme.borderStrong
            border.width: root.sel ? 0 : 1.5
            Behavior on color { ColorAnimation { duration: 120 } }
            Behavior on border.color { ColorAnimation { duration: 120 } }
            
            Text {
                anchors.centerIn: parent
                text: "\uE73E"
                font.family: "Segoe MDL2 Assets"
                font.pixelSize: 11
                color: "#ffffff"
                visible: root.sel
                scale: root.sel ? 1.0 : 0.0
                Behavior on scale { NumberAnimation { duration: 150; easing.type: Easing.OutBack } }
            }
        }

        Column {
            anchors.left: iconTile.right
            anchors.leftMargin: 11
            anchors.right: chk.left
            anchors.rightMargin: 9
            anchors.verticalCenter: parent.verticalCenter
            spacing: 3

            Text {
                width: parent.width
                text: root.item ? root.item.name : ""
                color: theme.fg
                font.pixelSize: 14
                font.bold: true
                elide: Text.ElideRight
                renderType: Text.NativeRendering
            }
            Text {
                id: descText
                width: parent.width
                text: root.item ? root.item.description : ""
                color: theme.fgMuted
                font.pixelSize: 11
                wrapMode: Text.WordWrap
                maximumLineCount: 3
                elide: Text.ElideRight
                renderType: Text.NativeRendering
            }
        }
    }
}
