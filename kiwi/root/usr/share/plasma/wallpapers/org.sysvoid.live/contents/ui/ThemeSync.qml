import QtQuick
import org.kde.plasma.plasma5support as PlasmaSupport

// Plasma propagates the scheme to Qt, GTK and the appearance portal.
// Keep accentColorFromWallpaper enabled and let WallpaperItem own the accent.
Item {
    id: sync
    // Fedora pins the panel to breeze-dark. The default Breeze panel
    // follows the current palette, including its wallpaper tint.
    property bool adaptivePanel: false
    readonly property string target: !parent?.ready ? ""
        : !adaptivePanel ? "/usr/bin/plasma-apply-desktoptheme default"
        : parent.night ? "/usr/bin/plasma-apply-colorscheme sysVoidDark"
                       : "/usr/bin/plasma-apply-colorscheme sysVoidLight"
    property string applied: ""
    property bool busy: false

    onTargetChanged: change.restart()
    Component.onCompleted: change.restart()
    Timer {
        id: change
        interval: 400
        onTriggered: {
            if (sync.busy || !sync.target || sync.target === sync.applied) return
            sync.busy = true
            command.connectSource(sync.target)
        }
    }
    PlasmaSupport.DataSource {
        id: command
        engine: "executable"
        connectedSources: []
        onNewData: (source, data) => {
            disconnectSource(source)
            sync.busy = false
            if (data["exit code"] === 0) {
                sync.applied = source
                sync.adaptivePanel = true
                if (sync.target !== source) change.restart()
            } else {
                console.warn("sysVoid theme switch failed", data.stderr)
                retry.restart()
            }
        }
    }
    Timer { id: retry; interval: 60000; onTriggered: change.restart() }
}
