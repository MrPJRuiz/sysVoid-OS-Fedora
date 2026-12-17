import QtQuick
import QtQuick.Controls as QQC
import org.kde.kirigami as Kirigami
import "Scene.js" as Scene

Kirigami.FormLayout {
    id: form
    twinFormLayouts: parentLayout
    property alias formLayout: form
    property alias cfg_Location: location.text

    Rectangle {
        implicitWidth: 190
        implicitHeight: 48
        radius: 5
        color: "#1a1027"
        Image {
            anchors.fill: parent
            fillMode: Image.PreserveAspectFit
            source: "file:///usr/share/sysvoid/wordmark.svg"
        }
    }
    QQC.TextField {
        id: location
        Kirigami.FormData.label: "Weather location"
        placeholderText: "Latitude, longitude"
        selectByMouse: true
    }
    QQC.Label {
        text: location.text.trim() && !Scene.coordinates(location.text)
            ? "Enter decimal coordinates, for example 48.86, 2.35."
            : "Leave blank for local time only. Use approximate city coordinates."
    }
    QQC.Label {
        text: "Weather data by <a href='https://open-meteo.com/'>Open-Meteo</a>. Coordinates are sent every 30 minutes."
        onLinkActivated: link => Qt.openUrlExternally(link)
    }
}
