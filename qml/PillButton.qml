import QtQuick

// Стильная кнопка: primary / secondary / ghost / danger, опционально MDL2-иконка.
// Свойство `active` (не `enabled` — чтобы не перекрывать встроенное у Rectangle).
Rectangle {
    id: root
    property string text: ""
    property string icon: ""
    property string kind: "secondary"
    property bool active: true
    property int fontSize: 11
    signal clicked()

    Theme { id: theme }

    readonly property color _fill: kind === "primary" ? theme.accent
                                : kind === "danger" ? theme.danger
                                : kind === "ghost" ? "transparent" : theme.surface
    readonly property color _hover: kind === "primary" ? theme.accentHover
                                 : kind === "danger" ? Qt.darker(theme.danger, 1.12)
                                 : kind === "ghost" ? theme.chipBg : theme.surfaceHover
    readonly property color _fg: !root.active ? theme.fgSecondary
                                 : ((kind === "primary" || kind === "danger") ? "#ffffff" : theme.fg)

    implicitHeight: 34
    implicitWidth: row.implicitWidth + (icon !== "" ? 32 : 26)
    radius: 8
    color: !root.active ? theme.surfacePressed : (ma.containsMouse ? _hover : _fill)
    border.color: !root.active ? theme.borderStrong : ((kind === "secondary" || kind === "ghost") ? theme.border : "transparent")
    border.width: 1
    opacity: 1.0
    Behavior on color { ColorAnimation { duration: 90 } }
    Behavior on opacity { NumberAnimation { duration: 150 } }

    Row {
        id: row
        anchors.centerIn: parent
        spacing: 7
        Text {
            visible: root.icon !== ""
            text: root.icon
            font.family: "Segoe MDL2 Assets"
            font.pixelSize: root.fontSize + 2
            color: root._fg
            anchors.verticalCenter: parent.verticalCenter
        }
        Text {
            text: root.text
            color: root._fg
            font.pixelSize: root.fontSize
            font.bold: root.kind === "primary"
            anchors.verticalCenter: parent.verticalCenter
            renderType: Text.NativeRendering
        }
    }

    MouseArea {
        id: ma
        anchors.fill: parent
        enabled: root.active
        hoverEnabled: true
        cursorShape: Qt.PointingHandCursor
        onClicked: root.clicked()
    }
}
