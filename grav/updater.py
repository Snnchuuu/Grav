"""Lightweight non-blocking GitHub Releases update checker for Grav."""

from __future__ import annotations

import json
import threading
import urllib.request
from typing import Callable

from grav import __version__

RELEASES_API = "https://api.github.com/repos/Snnchuuu/Grav/releases/latest"
RELEASES_PAGE = "https://github.com/Snnchuuu/Grav/releases/latest"


def _parse_version(v: str) -> tuple[int, ...]:
    cleaned = v.strip().lstrip("vV")
    parts: list[int] = []
    for seg in cleaned.split("."):
        try:
            parts.append(int(seg))
        except ValueError:
            break
    return tuple(parts) or (0,)


def check_for_updates_async(on_update: Callable[[str, str], None]) -> None:
    """Check GitHub Releases in a background thread; calls on_update(tag, url) if newer."""

    def _worker() -> None:
        try:
            req = urllib.request.Request(
                RELEASES_API,
                headers={"User-Agent": f"Grav/{__version__}", "Accept": "application/vnd.github+json"},
            )
            with urllib.request.urlopen(req, timeout=4) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            latest_tag = str(data.get("tag_name", "")).strip()
            html_url = str(data.get("html_url", RELEASES_PAGE)).strip() or RELEASES_PAGE
            if latest_tag and _parse_version(latest_tag) > _parse_version(__version__):
                on_update(latest_tag, html_url)
        except Exception:
            # Offline, no releases published yet (404), or rate-limited -> fail silently
            pass

    threading.Thread(target=_worker, daemon=True).start()
