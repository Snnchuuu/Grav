"""Antigravity -> Grav live sync bridge.

Writes atomic JSON state updates to ~/.cache/grav/state.json so both
Desktop Grav and the KDE Plasma 6 Panel Plasmoid react in real time.
"""

from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

STATE_DIR = Path.home() / ".cache" / "grav"
STATE_FILE = STATE_DIR / "state.json"

PRESETS: dict[str, tuple[str, str]] = {
    "wake": ("done", "Antigravity hazır!"),
    "thinking": ("thinking", "Düşünüyor..."),
    "coding": ("coding", "Kod / komut çalışıyor..."),
    "reading": ("coding", "Dosya / web inceliyor..."),
    "question": ("happy", "Sana sorum var!"),
    "done": ("done", "İşlem bitti!"),
    "idle": ("idle", "Idle • Hazır"),
}


def write_state(mode: str, label: str | None = None) -> None:
    state, default_label = PRESETS.get(mode, ("idle", "Idle"))
    payload = {
        "state": state,
        "label": label or default_label,
        "updated_at": time.time(),
    }
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    tmp = STATE_DIR / f".state.{os.getpid()}.tmp"
    tmp.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, STATE_FILE)


def install_antigravity_hooks() -> Path:
    """Safely merge grav-live-sync into ~/.gemini/config/hooks.json."""
    hooks_path = Path.home() / ".gemini" / "config" / "hooks.json"
    hooks_path.parent.mkdir(parents=True, exist_ok=True)

    data: dict = {}
    if hooks_path.exists():
        try:
            data = json.loads(hooks_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            data = {}

    bridge_script = str(Path(__file__).resolve())
    py = sys.executable or "python3"

    def cmd(mode: str) -> dict:
        return {
            "type": "command",
            "command": f"'{py}' '{bridge_script}' {mode}",
            "timeout": 5,
        }

    data["grav-live-sync"] = {
        "SessionStart": [cmd("wake")],
        "PreInvocation": [cmd("thinking")],
        "PreToolUse": [
            {"matcher": "edit_file|write_file|run_command", "hooks": [cmd("coding")]},
            {"matcher": "read_file|search_web", "hooks": [cmd("reading")]},
            {"matcher": "ask_question", "hooks": [cmd("question")]},
        ],
        "Stop": [cmd("done")],
    }

    hooks_path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return hooks_path


def main() -> int:
    args = sys.argv[1:]
    if not args:
        print("Usage: python3 -m grav.bridge <wake|thinking|coding|reading|question|done|idle|--install>")
        return 1
    if args[0] == "--install":
        p = install_antigravity_hooks()
        print(f"Installed grav-live-sync hooks into {p}")
        return 0
    mode = args[0]
    custom_label = " ".join(args[1:]) if len(args) > 1 else None
    write_state(mode, custom_label)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
