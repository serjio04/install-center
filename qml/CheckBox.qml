import QtQuick

// Fluent-чекбокс: скруглённый квадратик + галочка + подпись.
Item {
    id: root
    property string text: ""
    property bool checked: false
    property bool interactive: true
    property color textColor: theme.fgSecondary
    signal toggled()

    Theme { id: theme }

    implicitWidth: box.width + 8 + label.implicitWidth
    implicitHeight: 26

    Rectangle {
        id: box
        width: 18; height: 18
        radius: 5
        anchors.left: parent.left
        anchors.verticalCenter: parent.verticalCenter
        color: root.checked ? theme.accent : "transparent"
        border.color: root.checked ? theme.accent : theme.borderStrong
        border.width: root.checked ? 0 : 1.5
        Behavior on color { ColorAnimation { duration: 120 } }
        Behavior on border.color { ColorAnimation { duration: 120 } }

        Text {
            anchors.centerIn: parent
            text: "\uE73E"
            font.family: "Segoe MDL2 Assets"
            font.pixelSize: 12
            color: "#ffffff"
            visible: root.checked
            scale: root.checked ? 1.0 : 0.0
            Behavior on scale { NumberAnimation { duration: 150; easing.type: Easing.OutBack } }
        }
    }

    Text {
        id: label
        anchors.left: box.right
        anchors.leftMargin: 8
        anchors.verticalCenter: parent.verticalCenter
        text: root.text
        color: !root.interactive ? theme.fgDisabled : (ma.containsMouse ? theme.fg : root.textColor)
        font.pixelSize: 11
        renderType: Text.NativeRendering
    }

    MouseArea {
        id: ma
        anchors.fill: parent
        enabled: root.interactive
        hoverEnabled: true
        cursorShape: root.interactive ? Qt.PointingHandCursor : Qt.ArrowCursor
        onClicked: root.toggled()
    }
}
