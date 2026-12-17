import QtQuick

// Диалог «Справка» — модальный оверлей с текстом справки.
Item {
    id: root
    property bool opened: false
    signal closed()
    Theme { id: theme }
    visible: opened
    z: 200

    readonly property var paragraphs: {
        var t = backend.t("help_text")
        return t ? t.split("\n\n") : []
    }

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
        height: Math.min(600, parent.height - 40)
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

            Item {
                width: parent.width
                height: 78
                Row {
                    anchors.left: parent.left
                    anchors.leftMargin: 24
                    anchors.verticalCenter: parent.verticalCenter
                    spacing: 12
                    Rectangle {
                        width: 42; height: 42; radius: 10
                        color: theme.accentSoft
                        anchors.verticalCenter: parent.verticalCenter
                        Text {
                            anchors.centerIn: parent
                            text: "\uE897"
                            font.family: "Segoe MDL2 Assets"
                            font.pixelSize: 20
                            color: theme.accent
                        }
                    }
                    Column {
                        anchors.verticalCenter: parent.verticalCenter
                        spacing: 2
                        Text { text: backend.t("help_title"); color: theme.fg; font.pixelSize: 18; font.bold: true; renderType: Text.NativeRendering }
                        Text { text: backend.appName + "  ·  v" + backend.version; color: theme.fgMuted; font.pixelSize: 10; renderType: Text.NativeRendering }
                    }
                }
            }

            Flickable {
                id: body
                width: parent.width
                height: parent.height - 78 - 62
                contentHeight: col.implicitHeight + 8
                clip: true
                boundsBehavior: Flickable.StopAtBounds

                Column {
                    id: col
                    width: body.width
                    leftPadding: 24
                    rightPadding: 24
                    spacing: 0

                    Repeater {
                        model: root.paragraphs
                        delegate: Text {
                            required property var modelData
                            width: col.width - 48
                            text: modelData
                            color: theme.fgSecondary
                            font.pixelSize: 12
                            lineHeight: 1.25
                            wrapMode: Text.WordWrap
                            bottomPadding: 14
                            renderType: Text.NativeRendering
                        }
                    }
                    Item { width: 1; height: 8 }
                }
            }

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
                    text: "© " + backend.appName
                    color: theme.fgMuted
                    font.pixelSize: 10
                    renderType: Text.NativeRendering
                }
            }
        }
    }
}