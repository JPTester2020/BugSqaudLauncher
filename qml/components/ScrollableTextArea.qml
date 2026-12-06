import QtQuick
import QtQuick.Controls
import BugSquad 1.0

Flickable {
    id: root

    property alias text: editor.text
    property alias placeholderText: editor.placeholderText

    implicitHeight: 100
    clip: true
    flickableDirection: Flickable.VerticalFlick
    boundsBehavior: Flickable.StopAtBounds

    ScrollBar.vertical: ScrollBar {
        policy: ScrollBar.AsNeeded
    }

    TextArea.flickable: TextArea {
        id: editor
        wrapMode: TextEdit.Wrap
        selectByMouse: true
        background: Rectangle {
            color: Theme.surface
            border.color: editor.activeFocus ? Theme.accent : Theme.border
            radius: 4
        }
    }
}
