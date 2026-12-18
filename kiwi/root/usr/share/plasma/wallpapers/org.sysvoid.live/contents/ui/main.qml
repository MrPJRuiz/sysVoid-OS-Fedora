import QtQuick
import org.kde.plasma.plasmoid
import "Scene.js" as Scene

WallpaperItem {
    id: root
    property date clock: new Date()
    property var weather: null
    property var pending: null
    readonly property string locationQuery: !configuration?.WeatherEnabled ? ""
        : configuration.Location.trim() ? Scene.coordinates(configuration.Location) || "" : "auto"
    readonly property var current: Scene.scene(clock, weather)
    property string displayed: ""
    readonly property bool moving: visible && width > 0 && height > 0
    // A single clock advances the visible effects. Slow camera movement needs
    // only a few subpixel steps per second, even on a high refresh rate panel.
    property real motionMs: 0
    readonly property int motionInterval: current.rain ? 33 : current.snow ? 41
        // Clouds take 155 seconds to cross the display. Keep steps near
        // one logical pixel at 1080p without redrawing at rain cadence.
        : current.clouds > 0 ? (width > 2560 ? 66 : 100) : 200
    readonly property real zoom: 1 + 0.0175 * (1 - Math.cos(Math.floor(motionMs / 200) * Math.PI / 210))
    Timer {
        property real previous: 0
        running: root.moving
        repeat: true
        interval: root.motionInterval
        onRunningChanged: previous = Date.now()
        onTriggered: {
            const now = Date.now()
            // Avoid large jumps after a suspend or a wall clock correction.
            root.motionMs += Math.min(250, Math.max(0, now - previous))
            previous = now
        }
    }

    // Only the primary desktop drives the session. Exclude wallpaper previews,
    // the lock screen and containments on inactive displays.
    Loader {
        active: root.parent?.plasmoid?.screen === 0 && root.configuration?.AutoTheme !== false
        source: "ThemeSync.qml"
        property bool night: root.current.dark
        property bool ready: root.displayed !== "" && (!root.locationQuery || !!root.weather || grace.elapsed)
        Timer {
            id: grace
            property bool elapsed: false
            interval: 25000
            running: true
            onTriggered: elapsed = true
        }
    }

    function cancelRequest() {
        deadline.stop()
        const old = pending
        pending = null
        if (old) old.abort()
    }

    function retry() {
        poll.interval = 60000
        poll.restart()
    }

    function fetchJson(url, accept) {
        const request = new XMLHttpRequest()
        pending = request
        request.onreadystatechange = function() {
            if (request.readyState !== XMLHttpRequest.DONE || request !== root.pending) return
            deadline.stop()
            root.pending = null
            if (request.status === 200) {
                try {
                    if (accept(JSON.parse(request.responseText))) return
                } catch (error) {
                    // Treat malformed replies like a temporary outage.
                }
            }
            root.retry()
        }
        request.open("GET", url)
        deadline.restart()
        request.send()
    }

    function refresh() {
        if (!locationQuery) return
        if (locationQuery !== "auto") {
            loadForecast(locationQuery)
            return
        }
        fetchJson("https://get.geojs.io/v1/ip/geo.json", function(data) {
            const query = Scene.coordinates(data.latitude + "," + data.longitude)
            if (!query) return false
            root.loadForecast(query)
            return true
        })
    }

    function loadForecast(query) {
        fetchJson("https://api.open-meteo.com/v1/forecast?" + query
                  + "&current=weather_code&daily=sunrise,sunset&timezone=auto&timeformat=unixtime&forecast_days=1",
                  function(data) {
            const result = Scene.forecast(data, Date.now() / 1000)
            if (!result) return false
            root.clock = new Date()
            root.weather = result
            console.info("sysVoid weather", root.locationQuery === "auto" ? "automatic" : "manual",
                         "code", result.code, "scene", root.current.name, "accent", root.current.accent)
            poll.interval = 1800000
            poll.restart()
            return true
        })
    }

    onLocationQueryChanged: {
        poll.stop()
        cancelRequest()
        weather = null
        if (locationQuery) {
            // Let Plasma finish applying all settings before contacting either service.
            poll.interval = 1000
            poll.start()
        }
    }
    Component.onDestruction: cancelRequest()
    Timer {
        id: deadline
        interval: 20000
        onTriggered: {
            root.cancelRequest()
            root.retry()
        }
    }
    Timer {
        id: poll
        onTriggered: root.refresh()
    }
    Timer {
        // Wake at the next solar boundary, or check the wall clock after
        // at most 30 seconds to catch resume and time zone changes.
        interval: Scene.nextTick(root.clock, root.weather)
        running: true
        repeat: true
        onTriggered: root.clock = new Date()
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
            scale: selected || opacity > 0 ? root.zoom : 1
        }
    }
    Rectangle {
        anchors.fill: parent
        z: 2
        color: root.current.fog ? "#cedae3" : "#172438"
        opacity: root.current.fog ? 0.36 : root.current.cloudy ? 0.24 : 0
        Behavior on opacity { NumberAnimation { duration: 1800 } }
    }
    Loader {
        anchors.fill: parent
        z: 2
        active: opacity > 0
        opacity: root.current.clouds
        source: "Clouds.qml"
        property bool night: root.current.dark
        property real phase: (root.motionMs % 155000) / 155000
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
            readonly property real duration: (rain ? 700 : 8000) * (1.5 - depth * 0.75)
            readonly property real progress: root.motionMs / duration
            y: ((progress + offset) % 1) * (root.height + height) - height
        }
    }
}
