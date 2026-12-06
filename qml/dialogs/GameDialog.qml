import QtQuick
import QtQuick.Controls
import QtQuick.Dialogs
import QtQuick.Layouts
import BugSquad 1.0

Dialog {
    id: dialog
    modal: true
    width: 540
    anchors.centerIn: Overlay.overlay
    title: gameId === "" ? "Add a game" : "Edit game"
    standardButtons: Dialog.Save | Dialog.Cancel
    property string gameId: ""

    function openForAdd() {
        gameId = ""
        nameField.text = ""
        executableField.text = ""
        categoryField.text = ""
        artworkField.text = ""
        dialog.open()
    }

    function openForEdit(game) {
        gameId = game.gameId
        nameField.text = game.name
        executableField.text = game.executablePath
        categoryField.text = game.category === "Uncategorized" ? "" : game.category
        artworkField.text = game.artworkPath
        dialog.open()
    }

    onAccepted: {
        if (gameId === "")
            gameLibrary.add_game(nameField.text, executableField.text, categoryField.text, artworkField.text)
        else
            gameLibrary.update_game(gameId, nameField.text, executableField.text, categoryField.text, artworkField.text)
    }

    contentItem: ColumnLayout {
        spacing: 12
        Label { text: "Register any executable you use for testing."; color: Theme.muted; font.pixelSize: 11; wrapMode: Text.WordWrap; Layout.fillWidth: true }
        Label { text: "Display name"; color: Theme.text; font.pixelSize: 10 }
        TextField { id: nameField; Layout.fillWidth: true; placeholderText: "Game name" }
        Label { text: "Executable"; color: Theme.text; font.pixelSize: 10 }
        RowLayout {
            Layout.fillWidth: true
            TextField { id: executableField; Layout.fillWidth: true; placeholderText: "Path to executable"; readOnly: true }
            Button { text: "Browse…"; onClicked: executablePicker.open() }
        }
        Label { text: "Category (optional)"; color: Theme.text; font.pixelSize: 10 }
        TextField { id: categoryField; Layout.fillWidth: true; placeholderText: "For example: Regression" }
        Label { text: "Artwork (optional)"; color: Theme.text; font.pixelSize: 10 }
        RowLayout {
            Layout.fillWidth: true
            TextField { id: artworkField; Layout.fillWidth: true; placeholderText: "Image file"; readOnly: true }
            Button { text: "Browse…"; onClicked: artworkPicker.open() }
        }
    }

    FileDialog {
        id: executablePicker
        title: "Select a game executable"
        nameFilters: ["Executable files (*.exe)", "All files (*)"]
        onAccepted: {
            const executablePath = gameLibrary.local_path(String(selectedFile))
            executableField.text = executablePath
            if (nameField.text.trim() === "") {
                const path = executablePath.replace(/\\/g, "/")
                nameField.text = path.substring(path.lastIndexOf("/") + 1).replace(/\.[^.]+$/, "")
            }
        }
    }
    FileDialog {
        id: artworkPicker
        title: "Select game artwork"
        nameFilters: ["Images (*.png *.jpg *.jpeg *.webp)", "All files (*)"]
        onAccepted: artworkField.text = gameLibrary.local_path(String(selectedFile))
    }
}
