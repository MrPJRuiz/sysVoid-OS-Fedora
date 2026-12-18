"""Run with PySide6-Essentials on the build host. No desktop or network required."""
import os
from pathlib import Path

os.environ["QT_QPA_PLATFORM"] = "offscreen"
from PySide6.QtCore import QUrl
from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlComponent, QQmlExpression
from PySide6.QtQuick import QQuickView
from PySide6.QtTest import QTest

share = Path(__file__).resolve().parents[1] / "kiwi/root/usr/share"
ui = share / "plasma/wallpapers/org.sysvoid.live/contents/ui"
app = QGuiApplication([])
view = QQuickView()
engine = view.engine()
result = engine.evaluate((ui / "Scene.js").read_text())
assert not result.isError(), result.toString()


def check(expression):
    value = engine.evaluate(expression)
    assert not value.isError() and value.toBool(), (expression, value.toString())


check("coordinates('') === null && coordinates('91,0') === null")
check("coordinates('1,2&bad') === null && coordinates('0, -181') === null")
check("coordinates('48.856, 2.352') === 'latitude=48.86&longitude=2.35'")
check("forecast({}, 100) === null")
check("""forecast({current:{time:0,weather_code:0},
        daily:{sunrise:[1],sunset:[2]}}, 8000) === null""")
check("""scene(new Date(10000000), forecast({current:{time:10000,weather_code:0},
        daily:{sunrise:[9999],sunset:[50000]}}, 10000)).name === 'dawn'""")
check("!scene(new Date(10000000), {code:61, expires:9000}).rain")
check("scene(new Date(2026,5,1,5,59), null).dark")
check("!scene(new Date(2026,5,1,6), null).dark")
check("scene(new Date(2026,5,1,18), null).dark")
check("nextTick(new Date(2026,5,1,17,59,59,800), null) === 200")
# Offset the forecast from the machine's local clock. The scheme switches
# even when the same dawn/sunset image stays on screen.
check("var sunTimes = {rise:10000,set:50000,code:0,expires:55000}; true")
for event, name, dark_after in [(10000, "dawn", False), (50000, "sunset", True)]:
    check(f"nextTick(new Date({event * 1000 - 2500}), sunTimes) === 2500")
    for delta, dark in [(-1, not dark_after), (0, dark_after), (1, dark_after)]:
        value = f"scene(new Date({event * 1000 + delta}), sunTimes)"
        check(f"{value}.dark === {str(dark).lower()} && {value}.name === '{name}'")
check("scene(new Date(0), {code:0, expires:1}).clouds === 0")
check("scene(new Date(0), {code:2, expires:1}).clouds > scene(new Date(0), {code:1, expires:1}).clouds")
check("scene(new Date(0), {code:3, expires:1}).clouds > scene(new Date(0), {code:2, expires:1}).clouds")
for code, effect in [(45, "fog"), (48, "fog"), (3, "cloudy"), (61, "rain"),
                     (95, "rain"), (71, "snow"), (86, "snow")]:
    check(f"scene(new Date(0), {{code:{code}, expires:1}}).{effect}")

# Replace only the Plasma host interface. Use Qt's actual QML, images and animations.
source = (ui / "main.qml").read_text().replace("import org.kde.plasma.plasmoid", "")
source = source.replace("WallpaperItem {", """Item {
    property color accentColor
    property var configuration: ({Location: "", WeatherEnabled: false})
    width: 800
    height: 450""")
source = source.replace("file:///usr/share/", share.as_uri() + "/")
component = QQmlComponent(engine)
component.setData(source.encode(), QUrl.fromLocalFile(str(ui / "main.qml")))
assert component.isReady(), component.errors()
root = component.create()
view.setContent(component.url(), component, root)
view.show()
colors = set()
for hour, code, expected in [(0, -1, "night"), (6, -1, "dawn"), (12, 61, "day"),
                             (12, 0, "sun"), (12, 45, "day"), (12, 85, "day"), (18, -1, "sunset")]:
    weather = "null" if code < 0 else f"({{code:{code},rise:1,set:1e11,expires:1e11}})"
    expr = QQmlExpression(engine.rootContext(), root,
                          f"clock = new Date(2026, 5, 15, {hour}); weather = {weather}")
    expr.evaluate()
    assert not expr.hasError(), expr.error()
    for _ in range(100):
        QTest.qWait(20)
        if root.property("displayed") == expected:
            break
    assert root.property("displayed") == expected, expected
    assert root.property("motionInterval") == {61: 33, 85: 41, 45: 100}.get(code, 200)
    if code == 45:
        root.setWidth(3840)
        assert root.property("motionInterval") == 66
        root.setWidth(800)
    colors.add(root.property("accentColor").name())
    accent, _ = QQmlExpression(engine.rootContext(), root, "current.accent").evaluate()
    assert root.property("accentColor").name() == accent
    assert root.property("pending") is None
assert len(colors) == 5
start = root.property("motionMs")
QTest.qWait(450)
assert root.property("motionMs") > start
root.setVisible(False)
stopped = root.property("motionMs")
QTest.qWait(250)
assert root.property("motionMs") == stopped
root.setVisible(True)
print("Passed scene, weather, offline, image loading and accent checks.")

# Exercise the real timers and callbacks without contacting either public service.
source = source.replace("new XMLHttpRequest()", "fakeRequest()").replace(
    'property var configuration: ({Location: "", WeatherEnabled: false})',
    """property var configuration: ({Location: "", WeatherEnabled: true})
    property var requests: []
    property int delay: poll.running ? poll.interval : 0
    function fakeRequest() {
        return {
            open: function(method, url) { this.url = url },
            send: function() { requests.push(this) },
            abort: function() { this.aborted = true },
            reply: function(status, body) {
                this.status = status
                this.readyState = XMLHttpRequest.DONE
                this.responseText = JSON.stringify(body)
                this.onreadystatechange()
            }
        }
    }""")
mock = QQmlComponent(engine)
mock.setData(source.encode(), component.url())
assert mock.isReady(), mock.errors()
desktop = mock.create()


def verify(expression):
    expr = QQmlExpression(engine.rootContext(), desktop, expression)
    result, _ = expr.evaluate()
    assert not expr.hasError(), expr.error()
    assert result is True, expression


QTest.qWait(1200)
verify("requests.length === 1 && pending.url === 'https://get.geojs.io/v1/ip/geo.json'")
verify("pending.reply(503, {}); !weather && delay === 60000")
verify("refresh(); pending.reply(200, {latitude:'95', longitude:'1'}); !pending && delay === 60000")
verify("refresh(); pending.reply(200, {latitude:'48.856', longitude:'2.352'}); "
       "pending.url.startsWith('https://api.open-meteo.com/v1/forecast?latitude=48.86&longitude=2.35&')")
verify("pending.reply(200, {current:{time:Date.now()/1000,weather_code:61},"
       "daily:{sunrise:[1],sunset:[1e11]}}); current.rain && delay === 1800000")
verify("configuration = {Location:'1,2', WeatherEnabled:true}; refresh(); "
       "!weather && pending.url.includes('forecast?latitude=1.00&longitude=2.00&')")
verify("configuration = {Location:'invalid', WeatherEnabled:true}; "
       "!pending && !delay && requests[4].aborted")
verify("configuration = {Location:'', WeatherEnabled:true}; refresh(); "
       "configuration = {Location:'', WeatherEnabled:false}; "
       "requests[5].reply(200, {latitude:10,longitude:20}); "
       "requests[5].aborted && requests.length === 6 && !pending && !weather && !delay")
print("Passed automatic location, retry, manual override and opt-out checks.")
