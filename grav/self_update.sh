#!/usr/bin/env bash
# 1-click in-place self-updater for Grav (works for both git clones and standalone installs)
set -e

TAG="${1:-}"
REPO_DIR="$HOME/Projects/grav"
WAS_DESKTOP_RUNNING=0
pgrep -f "python3 -m grav" >/dev/null 2>&1 && WAS_DESKTOP_RUNNING=1 || true

if [ -d "$REPO_DIR/.git" ]; then
    cd "$REPO_DIR"
    git pull --ff-only origin main || git pull --ff-only https://github.com/Snnchuuu/Grav.git main
    kpackagetool6 --type Plasma/Applet --upgrade "$REPO_DIR/plasmoid/org.snnchuuu.grav" \
        || kpackagetool6 --type Plasma/Applet --install "$REPO_DIR/plasmoid/org.snnchuuu.grav"
elif [ -n "$TAG" ]; then
    TMP_DIR="$(mktemp -d)"
    trap 'rm -rf "$TMP_DIR"' EXIT
    curl -fsSL "https://github.com/Snnchuuu/Grav/archive/refs/tags/${TAG}.tar.gz" | tar -xz -C "$TMP_DIR"
    EXTRACTED="$(find "$TMP_DIR" -maxdepth 1 -mindepth 1 -type d | head -n 1)"
    kpackagetool6 --type Plasma/Applet --upgrade "$EXTRACTED/plasmoid/org.snnchuuu.grav" \
        || kpackagetool6 --type Plasma/Applet --install "$EXTRACTED/plasmoid/org.snnchuuu.grav"
fi

# Restart Desktop Grav cleanly if it was running
if [ "$WAS_DESKTOP_RUNNING" -eq 1 ]; then
    pkill -f "python3 -m grav" || true
    sleep 0.5
    cd "$REPO_DIR" && nohup env DISPLAY="${DISPLAY:-:0}" QT_QPA_PLATFORM=xcb python3 -m grav >/dev/null 2>&1 &
fi

# Reload KDE Plasma panel to activate updated widget immediately
systemctl --user restart plasma-plasmashell.service
