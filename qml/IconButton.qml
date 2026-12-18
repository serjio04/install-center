import QtQuick

// Круглая/скруглённая иконка-кнопка для шапки (тема/настройки/справка).
// Иконки — шрифт Segoe MDL2 Assets (нативные для Win10/11).
Rectangle {
    id: root
    property string glyph: ""
    property color glyphColor: theme.fgSecondary
    property int size: 34
    property color hoverBg: theme.chipBg
    property bool circle: true
    signal clicked()

    Theme { id: theme }

    implicitWidth: size
    implicitHeight: size
    radius: circle ? width / 2 : 8
    color: ma.pressed ? theme.surfacePressed : (ma.containsMouse ? hoverBg : "transparent")
    Behavior on color { ColorAnimation { duration: 90 } }
    scale: ma.pressed ? 0.95 : (ma.containsMouse ? 1.05 : 1.0)
    Behavior on scale { NumberAnimation { duration: 120; easing.type: Easing.OutCubic } }

    Text {
        id: ico
        anchors.centerIn: parent
        text: root.glyph
        font.family: "Segoe MDL2 Assets"
        font.pixelSize: Math.round(root.size * 0.5)
        color: ma.containsMouse || ma.pressed ? theme.fg : root.glyphColor
        renderType: Text.NativeRendering
    }

    MouseArea {
        id: ma
        anchors.fill: parent
        hoverEnabled: true
        cursorShape: Qt.PointingHandCursor
        onClicked: root.clicked()
    }

    // лёгкий фокус-ободок
    Rectangle {
        anchors.fill: parent
        radius: parent.radius
        color: "transparent"
        border.color: root.activeFocus ? theme.accent : "transparent"
        border.width: root.activeFocus ? 2 : 0
    }
}