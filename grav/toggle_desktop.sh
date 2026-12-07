#!/usr/bin/env bash
# Toggle Desktop Grav on/off from the KDE Plasma Panel Widget
if pgrep -f "python3 -m grav" >/dev/null 2>&1; then
    pkill -f "python3 -m grav"
else
    cd /home/adagio/Projects/grav || exit 1
    nohup env DISPLAY="${DISPLAY:-:0}" QT_QPA_PLATFORM=xcb python3 -m grav >/dev/null 2>&1 &
fi
