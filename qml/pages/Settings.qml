import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import BugSquad 1.0

Item {
    Component.onCompleted: {
        if (appController.setting("sessions/autoSave") === "")
            appController.set_setting("sessions/autoSave", "true")
    }
    ColumnLayout {
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.top: parent.top
        anchors.margins: 34
        spacing: 18
        Label { text: "General"; color: Theme.text; font.pixelSize: 15; font.bold: true }
        Rectangle {
            Layout.fillWidth: true
            implicitHeight: 82
            radius: 11
            color: Theme.surface
            border.color: Theme.border
            RowLayout {
                anchors.fill: parent
                anchors.margins: 18
                ColumnLayout {
                    Layout.fillWidth: true
                    spacing: 4
                    Label { text: "Save testing sessions"; color: Theme.text; font.pixelSize: 12 }
                    Label { text: "Keep session summaries on this computer."; color: Theme.muted; font.pixelSize: 10 }
                }
                Switch {
                    checked: appController.setting("sessions/autoSave") !== "false"
                    onToggled: appController.set_setting("sessions/autoSave", checked ? "true" : "false")
                }
            }
        }
        Label { text: "Preferences are stored in your operating system's standard application settings location."; color: Theme.muted; font.pixelSize: 10; wrapMode: Text.WordWrap; Layout.fillWidth: true }
    }
}
