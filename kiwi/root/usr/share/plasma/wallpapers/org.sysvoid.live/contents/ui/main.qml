import QtQuick
import org.kde.plasma.plasmoid
import "Scene.js" as Scene

WallpaperItem {
    id: root
    property date clock: new Date()
    property var weather: null
    property var pending: null
    readonly property string locationQuery: Scene.coordinates(configuration?.Location || "") || ""
    readonly property var current: Scene.scene(clock, weather)
    property string displayed: ""
    readonly property bool moving: visible && width > 0 && height > 0

    function refresh() {
        if (pending) {
            const old = pending
            pending = null
            old.abort()
        }
        if (!locationQuery) return
        const request = new XMLHttpRequest()
        pending = request
        request.onreadystatechange = function() {
            if (request.readyState !== XMLHttpRequest.DONE || request !== root.pending) return
            root.pending = null
            if (request.status !== 200) return
            try {
                const result = Scene.forecast(JSON.parse(request.responseText), Date.now() / 1000)
                if (result) root.weather = result
            } catch (error) {
                // Keep the last fresh forecast until it expires.
            }
        }
        request.open("GET", "https://api.open-meteo.com/v1/forecast?" + locationQuery
                     + "&current=weather_code&daily=sunrise,sunset&timezone=auto&timeformat=unixtime&forecast_days=1")
        request.send()
    }

    onLocationQueryChanged: {
        weather = null
        refresh()
    }
    Component.onDestruction: {
        if (pending) pending.abort()
    }
    Timer {
        interval: 30000
        running: true
        repeat: true
        onTriggered: root.clock = new Date()
    }
    Timer {
        interval: 1800000
        running: !!root.locationQuery
        repeat: true
        onTriggered: root.refresh()
    }

    Rectangle {
        anchors.fill: parent
        color: "#12091b"
    }
    Repeater {
        model: ["night", "dawn", "day", "sun", "sunset"]
        Image {
            required property string modelData
            anchors.fill: parent
            fillMode: Image.PreserveAspectCrop
            asynchronous: true
            readonly property bool selected: modelData === root.current.name
            // Keep the old image underneath until the new one finishes fading in.
            source: selected || opacity > 0 ? "file:///usr/share/backgrounds/sysvoid/" + modelData + ".png" : ""
            opacity: root.displayed === modelData ? 1 : 0
            z: selected ? 1 : 0
            Behavior on opacity {
                SequentialAnimation {
                    PauseAnimation { duration: selected ? 0 : 1800 }
                    NumberAnimation { duration: selected ? 1800 : 0; easing.type: Easing.InOutSine }
                }
            }
            onStatusChanged: if (status === Image.Ready && selected) showImage()
            onSelectedChanged: if (selected && status === Image.Ready) showImage()
            function showImage() {
                root.displayed = modelData
                root.accentColor = root.current.accent
            }
            SequentialAnimation on scale {
                running: root.moving && selected
                loops: Animation.Infinite
                NumberAnimation { from: 1; to: 1.035; duration: 42000; easing.type: Easing.InOutSine }
                NumberAnimation { from: 1.035; to: 1; duration: 42000; easing.type: Easing.InOutSine }
            }
        }
    }
    Rectangle {
        anchors.fill: parent
        z: 2
        color: root.current.fog ? "#cedae3" : "#172438"
        opacity: root.current.fog ? 0.36 : root.current.cloudy ? 0.24 : 0
        Behavior on opacity { NumberAnimation { duration: 1800 } }
    }
    Repeater {
        model: root.current.rain ? 110 : root.current.snow ? 75 : 0
        Rectangle {
            id: drop
            z: 3
            readonly property bool rain: root.current.rain
            readonly property real depth: Math.random()
            x: Math.random() * root.width
            width: rain ? 1.3 : 2 + depth * 4
            height: rain ? 12 + depth * 16 : width
            radius: width / 2
            color: "white"
            opacity: (rain ? 0.12 : 0.28) + depth * 0.35
            readonly property real offset: Math.random()
            property real progress: 0
            y: ((progress + offset) % 1) * (root.height + height) - height
            NumberAnimation on progress {
                running: root.moving
                loops: Animation.Infinite
                from: 0
                to: 1
                duration: (drop.rain ? 700 : 8000) * (1.5 - drop.depth * 0.75)
            }
        }
    }
}
