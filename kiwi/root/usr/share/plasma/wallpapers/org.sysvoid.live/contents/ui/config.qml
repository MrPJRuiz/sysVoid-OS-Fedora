import QtQuick
import QtQuick.Controls as QQC
import org.kde.kirigami as Kirigami
import "Scene.js" as Scene

Kirigami.FormLayout {
    id: form
    twinFormLayouts: parentLayout
    property alias formLayout: form
    property alias cfg_Location: location.text
    property alias cfg_WeatherEnabled: weather.checked
    property alias cfg_AutoTheme: autoTheme.checked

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
    QQC.CheckBox {
        id: autoTheme
        text: "Switch the desktop between light and dark at sunrise and sunset"
    }
    QQC.CheckBox {
        id: weather
        text: "Use live weather and local sunrise and sunset"
    }
    QQC.TextField {
        id: location
        enabled: weather.checked
        Kirigami.FormData.label: "Weather location"
        placeholderText: "Automatic (public IP)"
        selectByMouse: true
    }
    QQC.Label {
        text: !weather.checked ? "Local clock only. No weather or location requests."
            : !location.text.trim() ? "GeoJS estimates your location from your public IP. A VPN can change the result."
            : !Scene.coordinates(location.text) ? "Invalid location. Enter latitude, longitude (for example 48.86, 2.35)."
            : "Using manual coordinates. Clear the field for automatic detection."
    }
    QQC.Label {
        visible: weather.checked
        text: "Approximate coordinates are sent to <a href='https://open-meteo.com/'>Open-Meteo</a> every 30 minutes."
        onLinkActivated: link => Qt.openUrlExternally(link)
    }
    QQC.Label {
        visible: weather.checked && !location.text.trim()
        text: "To override, enter latitude, longitude (for example 48.86, 2.35)."
    }
}
