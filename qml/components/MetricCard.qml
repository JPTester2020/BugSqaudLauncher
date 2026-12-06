import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import BugSquad 1.0

Rectangle {
    property string heading: ""
    property string valueText: ""
    property string detailText: ""
    property real progress: 0
    property bool showProgress: true
    property color meterColor: Theme.accent

    Layout.fillWidth: true
    Layout.preferredHeight: 142
    radius: 6
    color: Theme.surface
    border.color: Theme.border

    ColumnLayout {
        anchors.fill: parent
        anchors.margins: 14
        spacing: 8
        Label { text: heading; color: Theme.muted; font.pixelSize: 10; font.letterSpacing: 0.4 }
        Label { text: valueText; color: Theme.text; font.pixelSize: 20; font.weight: Font.Medium; elide: Text.ElideRight; Layout.fillWidth: true }
        Rectangle {
            Layout.fillWidth: true
            height: 5
            radius: 3
            color: Theme.background
            visible: showProgress
            Rectangle { width: parent.width * Math.max(0, Math.min(100, progress)) / 100; height: parent.height; radius: 3; color: meterColor }
        }
        Label { text: detailText; color: Theme.muted; font.pixelSize: 10; wrapMode: Text.WordWrap; Layout.fillWidth: true; Layout.fillHeight: true; verticalAlignment: Text.AlignVCenter }
    }
}
