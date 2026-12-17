function coordinates(text) {
    const pair = text.split(",")
    if (pair.length !== 2 || !pair.every(v => /^[+-]?\d+(\.\d+)?$/.test(v.trim()))) return null
    const lat = Number(pair[0]), lon = Number(pair[1])
    if (Math.abs(lat) > 90 || Math.abs(lon) > 180) return null
    return "latitude=" + lat.toFixed(2) + "&longitude=" + lon.toFixed(2)
}

function forecast(data, now) {
    const c = data.current, daily = data.daily
    if (!c || !daily || !Number.isInteger(c.weather_code) ||
        !Number.isFinite(c.time) || Math.abs(now - c.time) > 3600) return null
    const rise = daily.sunrise && daily.sunrise[0]
    const set = daily.sunset && daily.sunset[0]
    if (!Number.isFinite(rise) || !Number.isFinite(set) || set <= rise) return null
    return { rise, set, code: c.weather_code, expires: c.time + 5400 }
}

function nextTick(date, weather) {
    const ms = date.getTime()
    let delay = 30000
    if (weather && ms < weather.expires * 1000) {
        for (const time of [weather.rise, weather.set, weather.expires]) {
            if (time * 1000 > ms) delay = Math.min(delay, time * 1000 - ms)
        }
    } else {
        delay -= ms % 30000
    }
    return Math.max(50, Math.ceil(delay))
}

function scene(date, weather) {
    const now = date.getTime() / 1000
    const live = weather && now < weather.expires
    const t = live ? now : date.getHours() * 3600 + date.getMinutes() * 60
    const rise = live ? weather.rise : 6 * 3600
    const set = live ? weather.set : 18 * 3600
    const code = live ? weather.code : -1
    let name = "night"
    if (Math.abs(t - rise) < 2700) name = "dawn"
    else if (Math.abs(t - set) < 2700) name = "sunset"
    else if (t > rise && t < set) name = code === 0 ? "sun" : "day"

    const snow = (code >= 71 && code <= 77) || code === 85 || code === 86
    const rain = !snow && code >= 51
    const fog = code === 45 || code === 48
    // Highlight colors sampled from the five original images.
    const colors = { dawn: "#bc75ad", day: "#037df7", sun: "#39a2fb",
                     sunset: "#e57738", night: "#6b368e" }
    // Dawn and sunset span both sides of the solar event. Keep their accent
    // through the transition, but change the desktop palette at the event.
    const dark = t < rise || t >= set
    const clouds = code === 1 ? 0.22 : code === 2 ? 0.48 : code >= 3 ? 0.88 : 0
    return { name, accent: colors[name], dark, rain, snow, fog, clouds, cloudy: code >= 3 }
}
