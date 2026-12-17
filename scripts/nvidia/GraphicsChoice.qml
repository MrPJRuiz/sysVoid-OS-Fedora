import QtQuick
import QtQuick.Controls
import org.kde.plasma.plasma5support as Support

Column {
    id: choice
    visible: false
    property string command: "/usr/libexec/sysvoid-graphics-choice "
    property bool busy: false
    function run(action) {
        busy = true
        process.connectSource(command + action)
    }
    Component.onCompleted: run("probe")
    Support.DataSource {
        id: process
        engine: "executable"
        connectedSources: []
        onNewData: (source, data) => {
            disconnectSource(source)
            choice.busy = false
            if (source === choice.command + "probe") {
                if (data["exit code"] !== 0) return
                opt.checked = data.stdout.trim() === "requested"
                choice.visible = true
            } else if (data["exit code"] !== 0) {
                opt.checked = !opt.checked
                hint.text = "Could not save your choice. Open sysVoid NVIDIA Setup after sign-in."
            }
        }
    }
    CheckBox {
        id: opt
        enabled: !choice.busy
        text: "Install NVIDIA open kernel drivers"
        onClicked: choice.run(checked ? "install" : "skip")
    }
    Label {
        id: hint
        width: opt.width
        wrapMode: Text.Wrap
        text: "Approve at first sign-in. Secure Boot may require a one-time PIN during restart."
    }
}
