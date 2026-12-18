import QtQuick

// Палитра Fluent 2 (тёмная/светлая). Читает backend.isDark — привязки
// обновляются автоматически при смене темы, без пересборки виджетов.
QtObject {
    id: root
    readonly property bool dark: backend ? backend.isDark : true

    readonly property color bg:            dark ? "#0b0e15" : "#f4f6fa"
    readonly property color bgAlt:         dark ? "#0e121b" : "#eef1f6"
    readonly property color header:        dark ? "#0f131c" : "#ffffff"
    readonly property color panel:         dark ? "#0f131c" : "#ffffff"
    readonly property color surface:       dark ? "#141a26" : "#ffffff"
    readonly property color surfaceHover:  dark ? "#1a2130" : "#f0f4f8"
    readonly property color surfacePressed:dark ? "#202a3c" : "#e8edf4"
    readonly property color surfaceAlt:    dark ? "#111621" : "#f8fafc"
    readonly property color border:        dark ? "#222b3b" : "#e3e8f0"
    readonly property color borderStrong:  dark ? "#33405a" : "#c6cfdc"
    readonly property color fg:            dark ? "#f3f6fb" : "#0f172a"
    readonly property color fgSecondary:   dark ? "#b3bdce" : "#4a5567"
    readonly property color fgMuted:       dark ? "#7c879b" : "#64748b"
    readonly property color fgDisabled:    dark ? "#566074" : "#94a3b8"
    readonly property color accent:        dark ? "#0b7ad6" : "#0f6cbd"
    readonly property color accentHover:   dark ? "#1a8ae8" : "#0d5ea3"
    readonly property color accentPressed: dark ? "#0a6bbd" : "#0b4f8a"
    readonly property color accentFg:      "#ffffff"
    readonly property color accentSoft:    dark ? "#12283f" : "#e7f0fb"
    readonly property color accentText:    dark ? "#4fb3ff" : "#0f6cbd"
    readonly property color success:       dark ? "#3fb950" : "#1a7f37"
    readonly property color successSoft:   dark ? "#11291a" : "#e6f4ea"
    readonly property color danger:        dark ? "#f85149" : "#cf222e"
    readonly property color warning:       dark ? "#d29922" : "#9a6700"
    readonly property color chipBg:        dark ? "#1a2231" : "#eef1f6"
    readonly property color chipFg:        dark ? "#c3cddd" : "#4a5567"
    readonly property color iconTile:      dark ? "#ffffff" : "#ffffff"
    readonly property color tooltipBg:     dark ? "#e9eef7" : "#0f172a"
    readonly property color tooltipFg:     dark ? "#0b0e15" : "#ffffff"
}