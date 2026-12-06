import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import BugSquad 1.0

Dialog {
    id: dialog
    modal: true
    width: 540
    anchors.centerIn: Overlay.overlay
    title: "Launch profiles"
    standardButtons: Dialog.Save | Dialog.Cancel
    property string gameId: ""

    function openForGame(id, gameName) {
        gameId = id
        title = "Launch profiles · " + gameName
        profileName.text = ""
        argsArea.text = ""
        workingDirectory.text = ""
        environmentArea.text = ""
        dialog.open()
    }

    onAccepted: {
        if (profileName.text.trim() !== "")
            gameLibrary.create_profile(gameId, profileName.text, argsArea.text, workingDirectory.text, environmentArea.text)
    }

    contentItem: ColumnLayout {
        spacing: 10
        Label { text: "Create a named configuration. Enter one argument or KEY=VALUE override per line."; color: Theme.muted; font.pixelSize: 11; wrapMode: Text.WordWrap; Layout.fillWidth: true }
        Label { text: "Profile name"; color: Theme.text; font.pixelSize: 10 }
        TextField { id: profileName; Layout.fillWidth: true; placeholderText: "Debug launch" }
        Label { text: "Arguments (one per line)"; color: Theme.text; font.pixelSize: 10 }
        ScrollView {
            Layout.fillWidth: true
            Layout.preferredHeight: 90
            TextArea { id: argsArea; placeholderText: "--windowed\nvalue with spaces"; wrapMode: TextEdit.NoWrap }
        }
        Label { text: "Working directory (optional)"; color: Theme.text; font.pixelSize: 10 }
        TextField { id: workingDirectory; Layout.fillWidth: true; placeholderText: "Uses the executable folder by default" }
        Label { text: "Environment overrides (optional)"; color: Theme.text; font.pixelSize: 10 }
        ScrollView {
            Layout.fillWidth: true
            Layout.preferredHeight: 72
            TextArea { id: environmentArea; placeholderText: "QA_MODE=1"; wrapMode: TextEdit.NoWrap }
        }
    }
}
