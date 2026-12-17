import QtQuick

// Paint a seamless sky texture only when the palette changes. Move the
// cached texture with the scene graph instead of repainting every frame.
Item {
    id: sky
    clip: true
    readonly property bool night: parent?.night ?? false
    readonly property bool moving: parent?.moving ?? false
    onNightChanged: cloud.requestPaint()

    Canvas {
        id: cloud
        width: 640
        height: 112
        transform: Scale {
            xScale: sky.width / 320
            yScale: sky.height * 0.43 / 112
        }
        property real phase: 0
        x: -sky.width * phase
        NumberAnimation on phase {
            from: 0; to: 1; duration: 155000
            loops: Animation.Infinite
            running: sky.moving
        }

        function smooth(t) { return t * t * (3 - 2 * t) }
        function noise(x, y, n, grid) {
            const i = Math.floor(x), j = Math.floor(y)
            const u = smooth(x - i), v = smooth(y - j)
            const a = i % n, b = (i + 1) % n
            return (1 - v) * ((1 - u) * grid[j * n + a] + u * grid[j * n + b])
                 + v * ((1 - u) * grid[(j + 1) * n + a] + u * grid[(j + 1) * n + b])
        }
        onPaint: {
            const ctx = getContext("2d")
            const pixels = ctx.createImageData(640, 112)
            const grid = []
            for (let i = 0; i < 128 * 128; ++i) grid.push(Math.random())
            for (let y = 0; y < 112; ++y) {
                const fade = 1 - smooth(y / 112)
                for (let x = 0; x < 320; ++x) {
                    let density = 0
                    for (let n = 4; n <= 64; n *= 2)
                        density += noise(x * n / 320, y * n / 160, n, grid) * 2 / n
                    const alpha = Math.min(1, Math.max(0, (density - 0.31) * 3)) * fade
                    const light = (sky.night ? 82 : 250) - density * 68
                    for (let i = (y * 640 + x) * 4; i < (y + 1) * 640 * 4; i += 1280) {
                        pixels.data[i] = light
                        pixels.data[i + 1] = light + (sky.night ? -6 : 7)
                        pixels.data[i + 2] = light + 28
                        pixels.data[i + 3] = alpha * 255
                    }
                }
            }
            ctx.clearRect(0, 0, width, height)
            ctx.putImageData(pixels, 0, 0, 0, 0, width, height)
        }
    }
}
