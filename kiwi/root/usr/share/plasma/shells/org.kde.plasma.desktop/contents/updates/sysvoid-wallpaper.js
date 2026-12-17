// Plasma records this script as performed once per user.
const colors = ConfigFile("kdeglobals", "General");
const scheme = colors.readEntry("ColorScheme") || "BreezeLight";
if (scheme === "BreezeLight" || scheme === "BreezeDark") {
    colors.writeEntry("ColorScheme", scheme.replace("Breeze", "sysVoid"));
}

desktops().forEach(function (desktop) {
    if (desktop.wallpaperPlugin === "org.kde.image") {
        desktop.wallpaperPlugin = "org.sysvoid.live";
    }
});

panels().forEach(function (panel) {
    panel.widgets("org.kde.plasma.kickoff").forEach(function (launcher) {
        launcher.currentConfigGroup = ["General"];
        launcher.writeConfig("icon", "sysvoid-mascot");
    });
});
