import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../components"
import BugSquad 1.0

Item {
    ColumnLayout {
        anchors.fill: parent
        anchors.margins: 30
        spacing: 16
        RowLayout {
            Layout.fillWidth: true
            ColumnLayout {
                spacing: 4
                Label { text: "System hardware"; color: Theme.text; font.pixelSize: 18; font.bold: true }
                Label { text: "Live readings sampled in the background every second."; color: Theme.muted; font.pixelSize: 11 }
            }
            Item { Layout.fillWidth: true }
            Rectangle {
                radius: 8
                color: Theme.surface
                implicitWidth: statusLabel.implicitWidth + 22
                implicitHeight: 32
                RowLayout {
                    anchors.centerIn: parent
                    spacing: 8
                    Rectangle { width: 7; height: 7; radius: 4; color: Theme.accent }
                    Label { id: statusLabel; text: "Live"; color: Theme.muted; font.pixelSize: 10 }
                }
            }
        }

        GridLayout {
            Layout.fillWidth: true
            columns: width >= 760 ? 2 : 1
            rowSpacing: 14
            columnSpacing: 14

            MetricCard {
                heading: "CPU UTILIZATION"
                valueText: hardwareMonitor.cpu_percent.toFixed(0) + "%"
                progress: hardwareMonitor.cpu_percent
                detailText: hardwareMonitor.cpu_logical_count + " logical · " + hardwareMonitor.cpu_physical_count + " physical" +
                    (hardwareMonitor.cpu_clock_mhz >= 0 ? " · " + hardwareMonitor.cpu_clock_mhz.toFixed(0) + " MHz" : "") +
                    (hardwareMonitor.cpu_temperature >= 0 ? " · " + hardwareMonitor.cpu_temperature.toFixed(0) + " °C" : " · Temperature sensor unavailable")
            }
            MetricCard {
                heading: "SYSTEM MEMORY"
                valueText: hardwareMonitor.memory_used_gb.toFixed(1) + " / " + hardwareMonitor.memory_total_gb.toFixed(1) + " GB"
                progress: hardwareMonitor.memory_percent
                meterColor: Theme.info
                detailText: hardwareMonitor.memory_available_gb.toFixed(1) + " GB available"
            }
            MetricCard {
                heading: "GPU"
                valueText: hardwareMonitor.gpu_available && hardwareMonitor.gpu_percent >= 0 ? hardwareMonitor.gpu_percent.toFixed(0) + "%" : "Provider unavailable"
                progress: hardwareMonitor.gpu_percent >= 0 ? hardwareMonitor.gpu_percent : 0
                meterColor: Theme.gpu
                detailText: hardwareMonitor.gpu_available
                    ? hardwareMonitor.gpu_name +
                        (hardwareMonitor.gpu_temperature >= 0 ? " · " + hardwareMonitor.gpu_temperature + " °C" : "") +
                        (hardwareMonitor.gpu_clock_mhz >= 0 ? " · " + hardwareMonitor.gpu_clock_mhz + " MHz" : "") +
                        (hardwareMonitor.gpu_memory_used_gb >= 0 ? " · " + hardwareMonitor.gpu_memory_used_gb.toFixed(1) + " / " + hardwareMonitor.gpu_memory_total_gb.toFixed(1) + " GB VRAM" : "") +
                        (hardwareMonitor.gpu_power_watts >= 0 ? " · " + hardwareMonitor.gpu_power_watts.toFixed(0) + " W" : "")
                    : hardwareMonitor.status
            }
            MetricCard {
                heading: "FPS / FRAMETIME"
                valueText: "Not connected"
                showProgress: false
                detailText: hardwareMonitor.fps_status
            }
        }

        Rectangle {
            Layout.fillWidth: true
            Layout.fillHeight: true
            Layout.minimumHeight: 90
            radius: 12
            color: Theme.surface
            border.color: Theme.border
            ColumnLayout {
                anchors.fill: parent
                anchors.margins: 16
                spacing: 5
                Label { text: "Sensor provider status"; color: Theme.text; font.pixelSize: 11; font.bold: true }
                Label { text: hardwareMonitor.status; color: Theme.muted; font.pixelSize: 10; wrapMode: Text.WordWrap; Layout.fillWidth: true }
            }
        }
    }
}
