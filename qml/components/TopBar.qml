import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import BugSquad 1.0

Rectangle {
    color: "transparent"
    implicitHeight: 56
    property string pageTitle: "Dashboard"
    RowLayout {
        anchors.fill: parent
        anchors.leftMargin: 24
        anchors.rightMargin: 22
        spacing: 12
        Label { text: "BUGSQUAD"; color: Theme.muted; font.pixelSize: 9; font.letterSpacing: 1.0 }
        Rectangle { width: 1; height: 18; color: Theme.border }
        Label { text: pageTitle; color: Theme.text; font.pixelSize: 14; font.weight: Font.Medium }
        Item { Layout.fillWidth: true }
        RowLayout {
            spacing: 14
            Label { text: "CPU  " + hardwareMonitor.cpu_percent.toFixed(0) + "%"; color: Theme.muted; font.pixelSize: 10; font.family: Theme.monoFontFamily }
            Rectangle { width: 1; height: 14; color: Theme.border }
            Label { text: "RAM  " + hardwareMonitor.memory_percent.toFixed(0) + "%"; color: Theme.muted; font.pixelSize: 10; font.family: Theme.monoFontFamily }
        }
        Item { Layout.fillWidth: true }
    }
}
