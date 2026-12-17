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
for code, effect in [(45, "fog"), (48, "fog"), (3, "cloudy"), (61, "rain"),
                     (95, "rain"), (71, "snow"), (86, "snow")]:
    check(f"scene(new Date(0), {{code:{code}, expires:1}}).{effect}")

# Replace only the Plasma host interface. Use Qt's actual QML, images and animations.
source = (ui / "main.qml").read_text().replace("import org.kde.plasma.plasmoid", "")
source = source.replace("WallpaperItem {", """Item {
    property color accentColor
    property var configuration: ({Location: ""})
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
                             (12, 0, "sun"), (12, 85, "day"), (18, -1, "sunset")]:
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
    colors.add(root.property("accentColor").name())
    assert root.property("pending") is None
assert len(colors) == 5
print("Passed scene, weather, offline, image loading and accent checks.")
