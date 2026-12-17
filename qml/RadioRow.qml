import QtQuick

// Радио-строка: кружок + подпись. Для выбора темы/языка в настройках.
Item {
    id: root
    property string text: ""
    property bool selected: false
    signal clicked()

    Theme { id: theme }

    implicitHeight: 34
    implicitWidth: 180

    Rectangle {
        anchors.fill: parent
        anchors.leftMargin: 2
        anchors.rightMargin: 2
        radius: 8
        color: ma.containsMouse ? theme.surfaceHover : "transparent"
        Behavior on color { ColorAnimation { duration: 90 } }
    }

    Rectangle {
        id: circle
        width: 18; height: 18; radius: 9
        anchors.left: parent.left
        anchors.leftMargin: 10
        anchors.verticalCenter: parent.verticalCenter
        color: "transparent"
        border.color: root.selected ? theme.accent : theme.borderStrong
        border.width: 2

        Rectangle {
            anchors.centerIn: parent
            width: 9; height: 9; radius: 5
            color: theme.accent
            visible: root.selected
            scale: root.selected ? 1.0 : 0.0
            Behavior on scale { NumberAnimation { duration: 130; easing.type: Easing.OutBack } }
        }
    }

    Text {
        anchors.left: circle.right
        anchors.leftMargin: 10
        anchors.verticalCenter: parent.verticalCenter
        text: root.text
        color: theme.fg
        font.pixelSize: 11
        renderType: Text.NativeRendering
    }

    MouseArea {
        id: ma
        anchors.fill: parent
        hoverEnabled: true
        cursorShape: Qt.PointingHandCursor
        onClicked: root.clicked()
    }
}