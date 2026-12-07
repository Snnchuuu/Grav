import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.plasma5support as Plasma5Support
import org.kde.kirigami as Kirigami

PlasmoidItem {
    id: root

    // Current Grav state: "idle", "happy", "coding", "sleep"
    property string gravState: "idle"
    property string baseState: "idle"
    property real tempUntil: 0.0
    property bool upsideDown: false
    property real animTime: 0.0
    property real rollAngle: 0.0
    property bool rolling: false
    property string statusText: "Idle • Taskbar'da süzülüyor"
    property string bubbleText: ""
    property bool bubbleVisible: false
    property real bubbleUntil: 0.0
    property real lastHookTs: 0.0
    property real lastHookAnimTime: 0.0
    property bool agyBusy: false
    property string latestVersion: ""
    property string latestReleaseUrl: "https://github.com/Snnchuuu/Grav/releases/latest"
    property real nextIdleRollT: 38.0
    property real nextNightNapT: 22.0
    property real nextChatterT: 28.0
    property bool isNightTime: {
        var h = new Date().getHours()
        return h >= 0 && h < 6
    }

    Plasma5Support.DataSource {
        id: cmdRunner
        engine: "executable"
        onNewData: (sourceName, data) => disconnectSource(sourceName)
    }

    // One-shot GitHub Releases update check on startup
    Plasma5Support.DataSource {
        id: updateChecker
        engine: "executable"
        connectedSources: ["curl -fsSL --max-time 4 https://api.github.com/repos/Snnchuuu/Grav/releases/latest 2>/dev/null"]
        onNewData: (sourceName, data) => {
            disconnectSource(sourceName)
            var out = (data["stdout"] || "").trim()
            if (!out) return
            try {
                var rel = JSON.parse(out)
                var tag = (rel.tag_name || "").trim()
                if (tag && tag.replace(/^v/i, "") !== "0.1.0") {
                    root.latestVersion = tag
                    if (rel.html_url) root.latestReleaseUrl = rel.html_url
                }
            } catch (e) {}
        }
    }

    Plasma5Support.DataSource {
        id: hookSource
        engine: "executable"
        connectedSources: ["cat ~/.cache/grav/state.json 2>/dev/null"]
        interval: 200
        onNewData: (sourceName, data) => {
            var out = (data["stdout"] || "").trim()
            if (!out) return
            try {
                var parsed = JSON.parse(out)
                var ts = parsed.updated_at || 0
                if (ts <= root.lastHookTs) return
                root.lastHookTs = ts
                root.lastHookAnimTime = root.animTime
                var mode = parsed.state || "idle"
                var label = parsed.label || ""
                if (mode === "coding" || mode === "thinking") {
                    root.agyBusy = true
                    root.baseState = "coding"
                    root.gravState = "coding"
                    root.tempUntil = 0
                    root.nextNightNapT = root.animTime + 35.0 + Math.random() * 30.0
                    root.nextChatterT = root.animTime + 35.0 + Math.random() * 30.0
                    root.statusText = "AGY • " + (label || "Çalışıyor...")
                    root.bubbleText = label || "Çalışıyor..."
                    root.bubbleVisible = true
                    root.bubbleUntil = root.animTime + 20.0
                } else if (mode === "done") {
                    root.agyBusy = false
                    root.baseState = "idle"
                    root.gravState = "happy"
                    root.tempUntil = root.animTime + 3.0
                    root.rolling = true
                    root.rollAngle = 0
                    root.nextNightNapT = root.animTime + 30.0 + Math.random() * 30.0
                    root.nextChatterT = root.animTime + 25.0 + Math.random() * 25.0
                    root.statusText = "AGY • " + (label || "İşlem bitti!")
                    root.bubbleText = label || "Bitti! ✨"
                    root.bubbleVisible = true
                    root.bubbleUntil = root.animTime + 4.5
                } else if (mode === "happy") {
                    root.agyBusy = false
                    root.gravState = "happy"
                    root.tempUntil = root.animTime + 4.0
                    root.nextChatterT = root.animTime + 25.0 + Math.random() * 25.0
                    root.statusText = "AGY • " + (label || "Sana sorum var!")
                    root.bubbleText = label || "Sorum var!"
                    root.bubbleVisible = true
                    root.bubbleUntil = root.animTime + 5.0
                } else {
                    root.agyBusy = false
                    root.baseState = "idle"
                    root.gravState = "idle"
                    root.tempUntil = 0
                    root.statusText = "Idle • Taskbar'da süzülüyor"
                    root.bubbleVisible = false
                    root.bubbleUntil = 0
                }
            } catch (e) {}
        }
    }

    Timer {
        id: clickTimer
        interval: 220
        repeat: false
        onTriggered: root.expanded = !root.expanded
    }

    preferredRepresentation: compactRepresentation

    // --- Compact Representation (Lives DIRECTLY inside the bottom KDE Panel!) ---
    compactRepresentation: RowLayout {
        id: compactItem
        spacing: 0
        Layout.minimumWidth: gravSlot.Layout.preferredWidth + bubbleWrap.width
        Layout.preferredWidth: gravSlot.Layout.preferredWidth + bubbleWrap.width
        Layout.minimumHeight: 28
        Layout.fillHeight: true

        // Minimal, cozy speech bubble on the LEFT of Grav (silky fade + smooth width, text stays intact while closing!)
        Item {
            id: bubbleWrap
            property bool shown: root.bubbleVisible
            property real targetW: shown ? (bubbleLabel.implicitWidth + 22) : 0
            width: targetW
            Layout.preferredWidth: width
            Layout.fillHeight: true
            clip: true

            Behavior on width { NumberAnimation { duration: 420; easing.type: Easing.InOutCubic } }

            Rectangle {
                anchors.verticalCenter: parent.verticalCenter
                anchors.right: parent.right
                anchors.rightMargin: 4
                width: bubbleLabel.implicitWidth + 16
                height: Math.min(compactItem.height - 8, 24)
                radius: 10
                color: "#e61e293b"
                border.color: "#8864748b"
                border.width: 1
                opacity: bubbleWrap.shown ? 1.0 : 0.0

                Behavior on opacity { NumberAnimation { duration: 360; easing.type: Easing.InOutCubic } }

                QQC2.Label {
                    id: bubbleLabel
                    anchors.centerIn: parent
                    text: root.bubbleText
                    color: "#f1f5f9"
                    font.pointSize: 8.5
                }
            }
        }

        Item {
            id: gravSlot
            Layout.preferredWidth: Math.max(62, compactItem.height * 1.9)
            Layout.fillHeight: true

            Loader {
                id: compactLoader
                anchors.fill: parent
                sourceComponent: gravCanvasComponent
            }

            MouseArea {
                anchors.fill: parent
                acceptedButtons: Qt.LeftButton | Qt.MiddleButton
                hoverEnabled: true
                onClicked: (mouse) => {
                    if (mouse.button === Qt.MiddleButton) {
                        root.rolling = true
                        root.rollAngle = 0
                    } else {
                        clickTimer.restart()
                    }
                }
                onDoubleClicked: {
                    clickTimer.stop()
                    root.rolling = true
                    root.rollAngle = 0
                    root.gravState = "happy"
                    root.tempUntil = root.animTime + 2.0
                    root.statusText = "Happy • 360° Barrel Roll!"
                }
            }
        }
    }

    // --- Sleek Popup Menu when clicked in the panel ---
    fullRepresentation: Item {
        Layout.minimumWidth: 260
        Layout.preferredWidth: 268
        Layout.minimumHeight: 265
        Layout.preferredHeight: 272

        ColumnLayout {
            anchors.fill: parent
            anchors.margins: 12
            spacing: 10

            // Header Card
            Rectangle {
                Layout.fillWidth: true
                implicitHeight: 54
                radius: 10
                color: "#2238bdf8"
                border.color: "#4438bdf8"
                border.width: 1

                RowLayout {
                    anchors.fill: parent
                    anchors.margins: 10
                    spacing: 10

                    // Live status dot
                    Rectangle {
                        width: 10
                        height: 10
                        radius: 5
                        color: root.gravState === "coding" ? "#38bdf8"
                             : root.gravState === "happy" ? "#facc15"
                             : root.gravState === "sleep" ? "#94a3b8"
                             : "#34d399"
                    }

                    ColumnLayout {
                        Layout.fillWidth: true
                        spacing: 1
                        RowLayout {
                            spacing: 6
                            QQC2.Label {
                                text: "Grav"
                                font.bold: true
                                font.pointSize: 12
                            }
                            Rectangle {
                                implicitWidth: verLbl.implicitWidth + 10
                                implicitHeight: 16
                                radius: 8
                                color: "#3338bdf8"
                                QQC2.Label {
                                    id: verLbl
                                    anchors.centerIn: parent
                                    text: "v0.1"
                                    font.pointSize: 7.5
                                    font.bold: true
                                    color: "#7dd3fc"
                                }
                            }
                        }
                        QQC2.Label {
                            Layout.fillWidth: true
                            text: root.statusText
                            elide: Text.ElideRight
                            font.pointSize: 8.5
                            opacity: 0.8
                        }
                    }
                }
            }

            // Section label
            QQC2.Label {
                text: "DURUM MODU"
                font.pointSize: 7.5
                font.bold: true
                opacity: 0.55
            }

            // 2x2 Mode Cards with Active Highlight
            GridLayout {
                Layout.fillWidth: true
                columns: 2
                rowSpacing: 6
                columnSpacing: 6

                Repeater {
                    model: [
                        { id: "idle",   label: "Idle • Hover", status: "Idle • Taskbar'da süzülüyor" },
                        { id: "happy",  label: "Happy • ^ ^",  status: "Happy • Mutlu zıplama!" },
                        { id: "coding", label: "Coding • HUD", status: "Coding • Hologram HUD aktif" },
                        { id: "sleep",  label: "Sleep • zZz",  status: "Sleep • Gece uykusu" }
                    ]
                    delegate: Rectangle {
                        required property var modelData
                        property bool active: root.gravState === modelData.id
                        Layout.fillWidth: true
                        implicitHeight: 34
                        radius: 8
                        color: active ? "#3338bdf8" : (ma.containsMouse ? "#22ffffff" : "#12ffffff")
                        border.color: active ? "#38bdf8" : "#22ffffff"
                        border.width: active ? 1.5 : 1

                        QQC2.Label {
                            anchors.centerIn: parent
                            text: modelData.label
                            font.pointSize: 8.8
                            font.bold: active
                        }

                        MouseArea {
                            id: ma
                            anchors.fill: parent
                            hoverEnabled: true
                            cursorShape: Qt.PointingHandCursor
                            onClicked: {
                                root.baseState = modelData.id
                                root.gravState = modelData.id
                                root.tempUntil = 0
                                root.statusText = modelData.status
                            }
                        }
                    }
                }
            }

            // Quick Actions Row
            RowLayout {
                Layout.fillWidth: true
                spacing: 6

                QQC2.Button {
                    Layout.fillWidth: true
                    text: "360° Takla"
                    onClicked: { root.rolling = true; root.rollAngle = 0; }
                }
                QQC2.Button {
                    Layout.fillWidth: true
                    text: root.upsideDown ? "Düz Dön" : "Ters Dön"
                    onClicked: { root.upsideDown = !root.upsideDown; }
                }
            }

            // Prominent Desktop Grav Toggle Button
            Rectangle {
                Layout.fillWidth: true
                implicitHeight: 36
                radius: 8
                color: deskMa.containsMouse ? "#38bdf8" : "#2638bdf8"
                border.color: "#38bdf8"
                border.width: 1

                QQC2.Label {
                    anchors.centerIn: parent
                    text: "Masaüstü Grav'ı Aç / Kapat"
                    font.pointSize: 9
                    font.bold: true
                    color: deskMa.containsMouse ? "#0f172a" : "#e0f2fe"
                }

                MouseArea {
                    id: deskMa
                    anchors.fill: parent
                    hoverEnabled: true
                    cursorShape: Qt.PointingHandCursor
                    onClicked: {
                        cmdRunner.connectSource("bash -c 'if pgrep -f \"python3 -m grav\" >/dev/null 2>&1; then pkill -f \"python3 -m grav\"; else cd \"$HOME/Projects/grav\" && nohup env DISPLAY=\"${DISPLAY:-:0}\" QT_QPA_PLATFORM=xcb python3 -m grav >/dev/null 2>&1 & fi'")
                        root.expanded = false
                    }
                }
            }

            // Auto-appearing Update Button (only visible when a newer GitHub Release exists!)
            Rectangle {
                visible: root.latestVersion !== ""
                Layout.fillWidth: true
                implicitHeight: 34
                radius: 8
                color: updMa.containsMouse ? "#facc15" : "#26facc15"
                border.color: "#facc15"
                border.width: 1

                QQC2.Label {
                    anchors.centerIn: parent
                    text: "Yeni Sürüme Güncelle (" + root.latestVersion + ") ✨"
                    font.pointSize: 8.8
                    font.bold: true
                    color: updMa.containsMouse ? "#0f172a" : "#fef08a"
                }

                MouseArea {
                    id: updMa
                    anchors.fill: parent
                    hoverEnabled: true
                    cursorShape: Qt.PointingHandCursor
                    onClicked: {
                        root.statusText = "Güncelleniyor (" + root.latestVersion + ")..."
                        root.bubbleText = "Güncelleniyor..."
                        root.bubbleVisible = true
                        root.bubbleUntil = root.animTime + 10.0
                        cmdRunner.connectSource("bash -c 'if [ -x \"$HOME/Projects/grav/grav/self_update.sh\" ]; then \"$HOME/Projects/grav/grav/self_update.sh\" \"" + root.latestVersion + "\"; else curl -fsSL https://raw.githubusercontent.com/Snnchuuu/Grav/main/grav/self_update.sh | bash -s -- \"" + root.latestVersion + "\"; fi'")
                        root.expanded = false
                    }
                }
            }
        }
    }

    // --- Pixel-Art 60 FPS Canvas Renderer (AGY-A + Hover Ring + Star + JARVIS Hologram) ---
    Component {
        id: gravCanvasComponent
        Canvas {
            id: canvas
            anchors.fill: parent

            // Smooth interpolation state (eliminates all position/alpha teleporting between states!)
            property real curX: -1
            property real curY: -1
            property real curHudAlpha: 0.0
            property real curFlipRad: 0.0

            Timer {
                interval: 25 // ~40 FPS butter-smooth panel animation
                running: true
                repeat: true
                onTriggered: {
                    root.animTime += 0.025
                    // Refresh night check occasionally (00:00 - 06:00 -> crescent moon + occasional nap)
                    if (Math.floor(root.animTime * 40) % 120 === 0) {
                        var h = new Date().getHours()
                        root.isNightTime = (h >= 0 && h < 6)
                    }
                    // Spontaneous rare idle barrel roll & late-night cozy nap
                    // STRICTLY disabled while Antigravity is busy / coding!
                    var canIdleAct = !root.agyBusy && root.baseState !== "coding" && root.gravState !== "coding"
                    if (canIdleAct && root.gravState === "idle" && root.tempUntil === 0 && !root.rolling) {
                        if (root.isNightTime && root.animTime >= root.nextNightNapT) {
                            root.gravState = "sleep"
                            root.tempUntil = root.animTime + 12.0 + Math.random() * 8.0
                            root.nextNightNapT = root.animTime + 40.0 + Math.random() * 40.0
                            root.statusText = "Sleep • Gece şekerlemesi"
                            root.bubbleText = "zZz..."
                            root.bubbleVisible = true
                            root.bubbleUntil = root.animTime + 4.5
                        } else if (root.animTime >= root.nextIdleRollT) {
                            root.rolling = true
                            root.rollAngle = 0
                            root.nextIdleRollT = root.animTime + 40.0 + Math.random() * 45.0
                        }
                    }
                    // Occasional cozy random messages (never interrupts active coding/thinking!)
                    if (canIdleAct && (root.gravState === "idle" || root.gravState === "sleep") && root.animTime >= root.nextChatterT) {
                        root.nextChatterT = root.animTime + 45.0 + Math.random() * 45.0
                        if (!root.bubbleVisible) {
                            var msgs = (root.isNightTime || root.gravState === "sleep")
                                ? ["zZz...", "Su içmeyi unutma 💧", "Geç oldu, dinlen 🌙", "İyi geceler ✨"]
                                : ["Su içmeyi unutma 💧", "Sırtını dik tut!", "Yerçekimi yok ✨", "What a legend 👑", "Mola vakti? ☕"]
                            root.bubbleText = msgs[Math.floor(Math.random() * msgs.length)]
                            root.bubbleVisible = true
                            root.bubbleUntil = root.animTime + 4.8
                        }
                    }
                    // Interrupt / stale-state safeguard (14s without update -> return to Idle)
                    if (root.lastHookAnimTime > 0 && root.baseState === "coding" && (root.animTime - root.lastHookAnimTime) > 14.0) {
                        root.agyBusy = false
                        root.baseState = "idle"
                        root.gravState = "idle"
                        root.bubbleVisible = false
                        root.bubbleUntil = 0
                        root.lastHookAnimTime = 0
                        root.statusText = "Idle • Taskbar'da süzülüyor"
                    }
                    if (root.bubbleUntil > 0 && root.animTime >= root.bubbleUntil) {
                        root.bubbleVisible = false
                        root.bubbleUntil = 0
                    }
                    if (root.tempUntil > 0 && root.animTime >= root.tempUntil) {
                        root.gravState = root.baseState
                        root.tempUntil = 0
                        root.statusText = root.baseState === "coding" ? "Coding • Hologram HUD aktif"
                                        : root.baseState === "sleep" ? "Sleep • Gece uykusu"
                                        : "Idle • Taskbar'da süzülüyor"
                    }
                    if (root.rolling) {
                        root.rollAngle += 24
                        if (root.rollAngle >= 360) {
                            root.rollAngle = 0
                            root.rolling = false
                        }
                    }
                    canvas.requestPaint()
                }
            }

            readonly property var bodyGrid: [
                ".....OOOOOO.....",
                "...OOBGGYYROO...",
                "..OBGGVVVVYYRO..",
                "..BGGVVVVVVVYR..",
                ".OBGVVVVVVVVYRO.",
                ".OBGGVVVVVVYYRO.",
                ".OBBGGYYYYYYRRO.",
                ".OBBGGOOOOYYRRO.",
                ".OBBGO....OYYRO.",
                ".OBBBO....ORRYO.",
                ".OOOO......OOOO."
            ]

            readonly property var palette: ({
                "O": "#0f172a",
                "V": "#182234",
                "B": "#4285f4",
                "G": "#34a853",
                "Y": "#fbbc05",
                "R": "#ea4335"
            })

            onPaint: {
                var ctx = getContext("2d")
                ctx.clearRect(0, 0, width, height)

                var t = root.animTime
                var st = root.gravState
                // Smoothly interpolated target X, Y, HUD alpha, and flip angle -> ZERO teleporting!
                var patrolOffset = (st === "idle") ? Math.sin(t * 0.7) * (width * 0.16) : 0.0
                var targetX = (st === "coding" ? width * 0.34 : width * 0.5) + patrolOffset
                var px = Math.max(1.4, Math.min(height / 18.0, width / 26.0))

                var bob = st === "sleep" ? Math.sin(t * 1.4) * 1.2
                        : st === "happy" ? -Math.abs(Math.sin(t * 9.0)) * 4.0
                        : Math.sin(t * 2.8) * 2.2
                var targetY = height * 0.44 + bob

                if (canvas.curX < 0) { canvas.curX = targetX; canvas.curY = targetY; }
                canvas.curX += (targetX - canvas.curX) * 0.14
                canvas.curY += (targetY - canvas.curY) * 0.18

                var targetHud = (st === "coding") ? 1.0 : 0.0
                canvas.curHudAlpha += (targetHud - canvas.curHudAlpha) * 0.16

                var targetFlip = root.upsideDown ? Math.PI : 0.0
                canvas.curFlipRad += (targetFlip - canvas.curFlipRad) * 0.16

                var cx = canvas.curX
                var cy = canvas.curY

                // 1. Glowing cyan hover ring under Grav
                var ringY = height * 0.84
                var ringR = px * 6.5 * (1.0 + 0.06 * Math.sin(t * 4.0))
                ctx.save()
                ctx.beginPath()
                ctx.ellipse(cx - ringR, ringY - px * 1.4, ringR * 2, px * 2.8)
                ctx.strokeStyle = st === "sleep" ? "rgba(56,189,248,0.35)" : "rgba(56,189,248,0.85)"
                ctx.lineWidth = Math.max(1.2, px * 0.65)
                ctx.stroke()
                ctx.restore()

                // 2. Grav body + eyes + glasses
                ctx.save()
                ctx.translate(cx, cy)
                if (root.rolling) {
                    ctx.rotate(root.rollAngle * Math.PI / 180.0 + canvas.curFlipRad)
                } else if (Math.abs(canvas.curFlipRad) > 0.01) {
                    ctx.rotate(canvas.curFlipRad)
                }

                var gw = 16 * px
                var gh = 11 * px
                var ox = -gw / 2
                var oy = -gh / 2

                for (var r = 0; r < bodyGrid.length; r++) {
                    var row = bodyGrid[r]
                    for (var c = 0; c < row.length; c++) {
                        var ch = row.charAt(c)
                        if (ch !== "." && palette[ch]) {
                            ctx.fillStyle = palette[ch]
                            ctx.fillRect(ox + c * px, oy + r * px, px + 0.25, px + 0.25)
                        }
                    }
                }

                // Eyes (snug concept-art pixel style!)
                var lx = -px * 1.7
                var rx = px * 1.7
                var ey = -px * 2.0
                var blinking = (t % 4.0) > 3.86

                if (st === "sleep" || blinking) {
                    ctx.strokeStyle = "#7dd3fc"
                    ctx.lineWidth = Math.max(1.2, px * 0.6)
                    ctx.beginPath()
                    ctx.moveTo(lx - px, ey); ctx.lineTo(lx + px, ey)
                    ctx.moveTo(rx - px, ey); ctx.lineTo(rx + px, ey)
                    ctx.stroke()
                } else if (st === "happy") {
                    ctx.strokeStyle = "#7dd3fc"
                    ctx.lineWidth = Math.max(1.3, px * 0.65)
                    ctx.beginPath()
                    ctx.moveTo(lx - px, ey + px * 0.5); ctx.lineTo(lx, ey - px * 0.7); ctx.lineTo(lx + px, ey + px * 0.5)
                    ctx.moveTo(rx - px, ey + px * 0.5); ctx.lineTo(rx, ey - px * 0.7); ctx.lineTo(rx + px, ey + px * 0.5)
                    ctx.stroke()
                    ctx.fillStyle = "#f472b6"
                    ctx.fillRect(lx - px * 1.8, ey + px * 0.9, px * 1.3, px * 0.9)
                    ctx.fillRect(rx + px * 0.5, ey + px * 0.9, px * 1.3, px * 0.9)
                } else {
                    // Exact concept-art 2-tone pixel eyes (slightly larger & expressive)
                    ctx.fillStyle = "#38bdf8"
                    ctx.fillRect(lx - px * 0.95, ey - px * 1.15, px * 1.9, px * 2.3)
                    ctx.fillRect(rx - px * 0.95, ey - px * 1.15, px * 1.9, px * 2.3)
                    ctx.fillStyle = "#e0f9ff"
                    ctx.fillRect(lx - px * 0.55, ey - px * 0.75, px * 1.1, px * 1.5)
                    ctx.fillRect(rx - px * 0.55, ey - px * 0.75, px * 1.1, px * 1.5)
                }

                // Pixel glasses in Coding mode
                if (st === "coding") {
                    ctx.fillStyle = "rgba(56,189,248,0.28)"
                    ctx.strokeStyle = "#0f172a"
                    ctx.lineWidth = Math.max(1.2, px * 0.55)
                    ctx.fillRect(-px * 4.2, -px * 2.8, px * 3.6, px * 2.7)
                    ctx.strokeRect(-px * 4.2, -px * 2.8, px * 3.6, px * 2.7)
                    ctx.fillRect(px * 0.6, -px * 2.8, px * 3.6, px * 2.7)
                    ctx.strokeRect(px * 0.6, -px * 2.8, px * 3.6, px * 2.7)
                    ctx.beginPath()
                    ctx.moveTo(-px * 0.6, -px * 1.8); ctx.lineTo(px * 0.6, -px * 1.8)
                    ctx.stroke()
                }
                ctx.restore()

                // 3. Orbiting golden star (or gentle crescent moon between 00:00 and 06:00!)
                var sa = t * (st === "coding" ? 2.3 : 0.9)
                var sx = cx + Math.cos(sa) * px * 9.5
                var sy = cy - px * 3.2 + Math.sin(sa) * px * 2.5
                var sr = px * 1.8

                if (root.isNightTime) {
                    // Cute glowing crescent moon (hilal)
                    ctx.save()
                    ctx.translate(sx, sy)
                    ctx.rotate(-0.35)
                    ctx.fillStyle = "#fef08a"
                    ctx.beginPath()
                    ctx.arc(0, 0, sr, 0.35 * Math.PI, 1.65 * Math.PI, false)
                    ctx.arc(sr * 0.45, 0, sr * 0.78, 1.55 * Math.PI, 0.45 * Math.PI, true)
                    ctx.closePath()
                    ctx.fill()
                    ctx.restore()
                } else if (st !== "sleep") {
                    ctx.fillStyle = "#facc15"
                    ctx.beginPath()
                    ctx.moveTo(sx, sy - sr)
                    ctx.lineTo(sx + sr * 0.35, sy - sr * 0.35)
                    ctx.lineTo(sx + sr, sy)
                    ctx.lineTo(sx + sr * 0.35, sy + sr * 0.35)
                    ctx.lineTo(sx, sy + sr)
                    ctx.lineTo(sx - sr * 0.35, sy + sr * 0.35)
                    ctx.lineTo(sx - sr, sy)
                    ctx.lineTo(sx - sr * 0.35, sy - sr * 0.35)
                    ctx.closePath()
                    ctx.fill()
                }

                // Floating mini zZz when sleeping in taskbar!
                if (st === "sleep") {
                    ctx.save()
                    ctx.font = "bold " + Math.max(7, Math.round(px * 3.2)) + "px Monospace"
                    var zChars = ["z", "Z"]
                    for (var zi = 0; zi < 2; zi++) {
                        var zp = (t * 0.8 + zi * 0.5) % 1.0
                        ctx.fillStyle = "rgba(125,211,252," + (Math.sin(zp * Math.PI) * 0.95).toFixed(2) + ")"
                        ctx.fillText(zChars[zi], cx + px * 5.0 + zi * px * 2.5, cy - px * 2.0 - zp * px * 5.5)
                    }
                    ctx.restore()
                }

                // 4. Iron Man Hologram Coding HUD with smooth fade-in / fade-out!
                if (canvas.curHudAlpha > 0.03) {
                    ctx.save()
                    ctx.globalAlpha = canvas.curHudAlpha
                    var hx = cx + px * 8.0
                    var hy = height * 0.16 + Math.sin(t * 3.5) * 1.2
                    var hw = Math.max(18, width - hx - 3)
                    var hh = height * 0.66
                    ctx.fillStyle = "rgba(14,116,144,0.42)"
                    ctx.strokeStyle = "rgba(56,189,248,0.9)"
                    ctx.lineWidth = 1.1
                    ctx.fillRect(hx, hy, hw, hh)
                    ctx.strokeRect(hx, hy, hw, hh)

                    var cols = ["#7dd3fc", "#34d399", "#facc15", "#c084fc"]
                    for (var i = 0; i < 4; i++) {
                        var bw = (hw - 6) * (0.35 + 0.6 * Math.abs(Math.sin(t * 3.0 + i * 1.5)))
                        ctx.fillStyle = cols[i]
                        ctx.fillRect(hx + 3, hy + 4 + i * (hh / 4.8), bw, Math.max(1.5, hh * 0.1))
                    }
                    ctx.restore()
                }
            }
        }
    }
}
