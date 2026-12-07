"""CLI entry point for launching Grav desktop taskbar pet."""

import os
import signal
import sys

# On Wayland desktops (e.g., KDE Plasma), XWayland (xcb) enables global screen
# positioning so Grav can hover right above the taskbar and float freely.
if (
    os.environ.get("XDG_SESSION_TYPE") == "wayland"
    and "QT_QPA_PLATFORM" not in os.environ
    and os.environ.get("DISPLAY")
):
    os.environ["QT_QPA_PLATFORM"] = "xcb"

from PySide6.QtWidgets import QApplication

from grav.pet import GravPet


def main() -> int:
    signal.signal(signal.SIGINT, signal.SIG_DFL)
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(True)

    pet = GravPet(scale=5)
    pet.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
