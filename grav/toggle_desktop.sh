#!/usr/bin/env bash
set -euo pipefail

GRAV_DIR="${HOME}/Projects/grav"

# If already running, stop it cleanly
if pgrep -f "[p]ython3 -m grav" >/dev/null 2>&1; then
    pkill -f "[p]ython3 -m grav" || true
    systemctl --user stop grav-desktop.service >/dev/null 2>&1 || true
    exit 0
fi

# Otherwise launch Desktop Grav completely detached from plasmashell
if command -v systemd-run >/dev/null 2>&1; then
    systemctl --user reset-failed grav-desktop.service >/dev/null 2>&1 || true
    systemd-run --user \
        --unit=grav-desktop \
        --collect \
        --working-directory="$GRAV_DIR" \
        --setenv=DISPLAY="${DISPLAY:-:0}" \
        --setenv=QT_QPA_PLATFORM=xcb \
        /usr/bin/python3 -m grav >/dev/null 2>&1
else
    cd "$GRAV_DIR"
    setsid env DISPLAY="${DISPLAY:-:0}" QT_QPA_PLATFORM=xcb /usr/bin/python3 -m grav </dev/null >/dev/null 2>&1 &
fi
