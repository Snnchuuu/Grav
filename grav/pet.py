"""Grav transparent taskbar pet widget with 60 FPS anti-gravity physics & animations."""

from __future__ import annotations

import datetime
import json
import math
import random
import subprocess
import time
import webbrowser
from dataclasses import dataclass
from enum import Enum, auto
from pathlib import Path

from PySide6.QtCore import QPoint, QPointF, QRectF, Qt, QTimer
from PySide6.QtGui import (
    QAction,
    QColor,
    QCursor,
    QFont,
    QIcon,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
    QRadialGradient,
)
from PySide6.QtWidgets import QApplication, QMenu, QSystemTrayIcon, QWidget

from grav.sprites import BODY_GRID, GLASSES_GRID, PALETTE
from grav.updater import check_for_updates_async


class GravState(Enum):
    IDLE = auto()
    HAPPY = auto()
    CODING = auto()
    SLEEP = auto()
    DRAGGED = auto()
    DIZZY = auto()


@dataclass
class Sparkle:
    x: float
    y: float
    vx: float
    vy: float
    life: float
    max_life: float
    color: QColor
    size: float


class GravPet(QWidget):
    """Frameless, transparent, always-on-top anti-gravity taskbar companion."""

    def __init__(self, scale: int = 5) -> None:
        super().__init__()
        self.scale = scale
        self.canvas_w = 210
        self.canvas_h = 200

        self.setWindowTitle("Grav")
        self.setFixedSize(self.canvas_w, self.canvas_h)
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground, True)
        self.setMouseTracking(True)

        # State machine
        self.state = GravState.IDLE
        self.base_state = GravState.IDLE  # state to return to after temporary reactions
        self.t = 0.0
        self.last_time = time.monotonic()
        self.temp_state_until = 0.0

        # Blink, barrel roll & spontaneous night nap
        self.next_blink_t = random.uniform(2.0, 5.0)
        self.blink_end_t = 0.0
        self.roll_angle = 0.0
        self.rolling = False
        self.upside_down = False
        self.next_night_nap_t = random.uniform(18.0, 40.0)
        self.next_idle_roll_t = random.uniform(35.0, 75.0)
        self.next_chatter_t = random.uniform(25.0, 55.0)

        # Anti-gravity physics (screen coordinates)
        self.roam_mode = False  # False = Taskbar Mode, True = Desktop Free Roam
        self.patrol_enabled = True
        self.home_x = 0.0
        self.home_y = 0.0
        self.pos_x = 0.0
        self.pos_y = 0.0
        self.vx = 0.0
        self.vy = 0.0
        self.target_x = 0.0
        self.target_y = 0.0
        self.next_patrol_t = random.uniform(4.0, 9.0)
        self.floating_back = False
        self.hang_until = 0.0

        # Dragging & shake-to-dizzy detection
        self._dragging = False
        self._drag_offset = QPoint()
        self._last_drag_x = 0.0
        self._shake_score = 0.0
        self._last_drag_dir = 0

        # Particles (sparkles / zZz)
        self.sparkles: list[Sparkle] = []
        self._zzz_timer = 0.0

        # Antigravity live hook sync (~/.cache/grav/state.json)
        self._state_file = Path.home() / ".cache" / "grav" / "state.json"
        self._last_hook_ts = 0.0
        self._last_hook_wall = 0.0
        self._agy_busy = False
        self._status_pill: str = ""
        self._status_pill_until: float = 0.0
        self._available_update: tuple[str, str] | None = None

        # Non-blocking GitHub Release update check (runs 3s after startup)
        QTimer.singleShot(3000, lambda: check_for_updates_async(self._on_update_found))

        # Build crisp pixel-art Grav icon for Window & System Tray (no python3 taskbar entry!)
        self.grav_icon = self._build_grav_icon()
        self.setWindowIcon(self.grav_icon)
        self._setup_tray()

        # Place right above the bottom taskbar (bottom-right area)
        self._place_on_taskbar()

        # 60 FPS animation loop
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._tick)
        self.timer.start(16)

        # Hook file watcher (200ms tight sync with Taskbar Plasmoid)
        self.hook_timer = QTimer(self)
        self.hook_timer.timeout.connect(self._poll_hook_state)
        self.hook_timer.start(200)

    def _build_grav_icon(self) -> QIcon:
        pm = QPixmap(64, 64)
        pm.fill(Qt.GlobalColor.transparent)
        p = QPainter(pm)
        px = 3.5
        ox = (64 - 16 * px) / 2.0
        oy = (64 - 11 * px) / 2.0 - 2.0
        p.setPen(Qt.PenStyle.NoPen)
        for r_idx, row in enumerate(BODY_GRID):
            for c_idx, ch in enumerate(row):
                rgb = PALETTE.get(ch)
                if rgb is not None:
                    p.setBrush(QColor(*rgb))
                    p.drawRect(QRectF(ox + c_idx * px, oy + r_idx * px, px + 0.3, px + 0.3))
        # Glowing cyan eyes on icon
        p.setBrush(QColor(56, 189, 248))
        p.drawRect(QRectF(23, 21, 6, 8))
        p.drawRect(QRectF(35, 21, 6, 8))
        p.setBrush(QColor(224, 249, 255))
        p.drawRect(QRectF(24.5, 22.5, 3, 5))
        p.drawRect(QRectF(36.5, 22.5, 3, 5))
        p.end()
        return QIcon(pm)

    def _setup_tray(self) -> None:
        if not QSystemTrayIcon.isSystemTrayAvailable():
            return
        self.tray = QSystemTrayIcon(self.grav_icon, self)
        self.tray.setToolTip("Grav • Anti-Gravity Pet")
        tray_menu = QMenu()
        act_toggle = QAction("Göster / Gizle", self)
        act_toggle.triggered.connect(lambda: self.setVisible(not self.isVisible()))
        tray_menu.addAction(act_toggle)
        act_quit = QAction("Masaüstü Grav'ı Kapat", self)
        act_quit.triggered.connect(QApplication.quit)
        tray_menu.addAction(act_quit)
        self.tray.setContextMenu(tray_menu)
        self.tray.show()

    def showEvent(self, event) -> None:  # type: ignore[override]
        super().showEvent(event)
        # Hide from main taskbar (only visible in small System Tray like Updates!)
        try:
            wid = str(int(self.winId()))
            subprocess.Popen(
                [
                    "xprop", "-id", wid,
                    "-f", "_NET_WM_STATE", "32a",
                    "-set", "_NET_WM_STATE",
                    "_NET_WM_STATE_SKIP_TASKBAR,_NET_WM_STATE_SKIP_PAGER,_NET_WM_STATE_ABOVE",
                ],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        except OSError:
            pass

    def _place_on_taskbar(self) -> None:
        screen = QApplication.primaryScreen()
        if screen is None:
            return
        avail = screen.availableGeometry()
        # Sit snugly right on top of the bottom taskbar edge
        self.home_x = float(avail.right() - self.canvas_w - 40)
        self.home_y = float(avail.bottom() - self.canvas_h + 26)
        self.pos_x = self.home_x
        self.pos_y = self.home_y
        self.target_x = self.home_x
        self.target_y = self.home_y
        self.move(int(self.pos_x), int(self.pos_y))

    def _spawn_sparkles(self, count: int = 10, burst: bool = False) -> None:
        cx, cy = self.canvas_w / 2.0, self.canvas_h / 2.0 - 8.0
        colors = [
            QColor(250, 204, 21),   # gold
            QColor(56, 189, 248),   # cyan
            QColor(244, 114, 182),  # pink
            QColor(240, 249, 255),  # white
        ]
        for _ in range(count):
            ang = random.uniform(0, math.tau)
            spd = random.uniform(45, 110) if burst else random.uniform(20, 65)
            self.sparkles.append(
                Sparkle(
                    x=cx + random.uniform(-22, 22),
                    y=cy + random.uniform(-22, 12),
                    vx=math.cos(ang) * spd,
                    vy=math.sin(ang) * spd - 20.0,
                    life=0.0,
                    max_life=random.uniform(0.55, 1.0),
                    color=random.choice(colors),
                    size=random.uniform(3.0, 6.0),
                )
            )

    def set_mode(self, mode: GravState) -> None:
        self.base_state = mode
        self.state = mode
        self.temp_state_until = 0.0
        if mode == GravState.HAPPY:
            self._spawn_sparkles(12, burst=True)

    def _on_update_found(self, tag: str, url: str) -> None:
        self._available_update = (tag, url)
        self._status_pill = f"Yeni sürüm: {tag} ✨"
        self._status_pill_until = time.monotonic() + 8.0

    def trigger_barrel_roll(self) -> None:
        self.rolling = True
        self.roll_angle = 0.0
        self._spawn_sparkles(16, burst=True)

    def _poll_hook_state(self) -> None:
        now = time.monotonic()
        # Interrupt / stale-state safeguard: if coding/thinking had no update for 14s, return to Idle
        if (
            self._last_hook_wall > 0.0
            and self.base_state == GravState.CODING
            and (now - self._last_hook_wall) > 14.0
        ):
            self._agy_busy = False
            self.base_state = GravState.IDLE
            if not self._dragging:
                self.state = GravState.IDLE
            self._status_pill = ""
            self._status_pill_until = 0.0
            self._last_hook_wall = 0.0

        if not self._state_file.exists():
            return
        try:
            data = json.loads(self._state_file.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return
        ts = float(data.get("updated_at", 0.0))
        if ts <= self._last_hook_ts:
            return
        self._last_hook_ts = ts
        self._last_hook_wall = now
        mode = str(data.get("state", "idle"))
        label = str(data.get("label", ""))

        if mode in ("coding", "thinking"):
            self._agy_busy = True
            self.base_state = GravState.CODING
            if not self._dragging:
                self.state = GravState.CODING
            self.temp_state_until = 0.0
            self.next_night_nap_t = self.t + random.uniform(35.0, 65.0)
            self.next_chatter_t = self.t + random.uniform(35.0, 65.0)
            self._status_pill = label or "Çalışıyor..."
            self._status_pill_until = now + 20.0
        elif mode == "done":
            self._agy_busy = False
            self.base_state = GravState.IDLE
            if not self._dragging:
                self.state = GravState.HAPPY
                self.temp_state_until = now + 3.2
                self.trigger_barrel_roll()
            self.next_night_nap_t = self.t + random.uniform(30.0, 60.0)
            self.next_chatter_t = self.t + random.uniform(25.0, 50.0)
            self._status_pill = label or "İşlem bitti!"
            self._status_pill_until = now + 4.0
        elif mode == "happy":
            self._agy_busy = False
            if not self._dragging:
                self.state = GravState.HAPPY
                self.temp_state_until = now + 4.0
                self._spawn_sparkles(10, burst=True)
            self.next_chatter_t = self.t + random.uniform(25.0, 50.0)
            self._status_pill = label or "Sana sorum var!"
            self._status_pill_until = now + 5.0
        else:
            self._agy_busy = False
            self.base_state = GravState.IDLE
            if not self._dragging:
                self.state = GravState.IDLE
            self._status_pill = ""
            self._status_pill_until = 0.0

    def _tick(self) -> None:
        now = time.monotonic()
        dt = min(now - self.last_time, 0.05)
        self.last_time = now
        self.t += dt

        # Recover from temporary states (Happy / Dizzy)
        if self.temp_state_until > 0.0 and now >= self.temp_state_until and not self._dragging:
            self.state = self.base_state
            self.temp_state_until = 0.0

        # Blinking timer
        if self.t >= self.next_blink_t:
            self.blink_end_t = self.t + 0.14
            self.next_blink_t = self.t + random.uniform(2.5, 5.5)

        # Late-night (00:00-06:00) occasional cozy nap, rare idle barrel roll & random whispers
        # STRICTLY paused while Antigravity is busy / coding / recently active!
        hour = datetime.datetime.now().hour
        is_night = 0 <= hour < 6
        can_idle_act = (
            not self._dragging
            and not self._agy_busy
            and self.base_state != GravState.CODING
            and self.state != GravState.CODING
        )
        if can_idle_act and self.state == GravState.IDLE and self.temp_state_until == 0.0:
            if is_night and self.t >= self.next_night_nap_t:
                self.state = GravState.SLEEP
                self.temp_state_until = now + random.uniform(10.0, 18.0)
                self.next_night_nap_t = self.t + random.uniform(35.0, 75.0)
                self._status_pill = "zZz..."
                self._status_pill_until = now + 4.0
            elif not is_night and not self.rolling and self.t >= self.next_idle_roll_t:
                self.trigger_barrel_roll()
                self.next_idle_roll_t = self.t + random.uniform(40.0, 85.0)

        if can_idle_act and self.state in (GravState.IDLE, GravState.SLEEP) and self.t >= self.next_chatter_t:
            self.next_chatter_t = self.t + random.uniform(45.0, 90.0)
            if now >= self._status_pill_until:
                pool = (
                    ["zZz...", "Geç oldu, dinlen 🌙", "Su içmeyi unutma 💧", "İyi geceler ✨"]
                    if (is_night or self.state == GravState.SLEEP)
                    else ["Su içmeyi unutma 💧", "Sırtını dik tut!", "Yerçekimi yok ✨", "What a legend 👑", "Kısa bir mola? ☕"]
                )
                self._status_pill = random.choice(pool)
                self._status_pill_until = now + 4.2

        # 360° barrel roll animation
        if self.rolling:
            self.roll_angle += 720.0 * dt
            if self.roll_angle >= 360.0:
                self.roll_angle = 0.0
                self.rolling = False

        # Anti-gravity float back to taskbar (Taskbar Mode) or gentle patrol/roam
        screen = QApplication.primaryScreen()
        if self.floating_back and not self._dragging:
            if now < self.hang_until:
                # Zero-G mid-air pause!
                self.vx *= 0.90
                self.vy *= 0.90
            elif self.roam_mode:
                # In Desktop Roam mode, stay hovering wherever released!
                self.floating_back = False
                self.target_x = self.pos_x
                self.target_y = self.pos_y
            else:
                # True anti-gravity feather-float back down with gentle horizontal sway!
                dy = self.home_y - self.pos_y
                desired_vy = max(-95.0, min(95.0, dy * 1.15))
                self.vy += (desired_vy - self.vy) * min(1.0, 3.5 * dt)
                sway_vx = math.sin(self.t * 3.2) * 32.0 if abs(dy) > 18.0 else 0.0
                self.vx = sway_vx
                self.pos_x += self.vx * dt
                self.pos_y += self.vy * dt

                if screen is not None:
                    avail = screen.availableGeometry()
                    min_x = float(avail.left())
                    max_x = float(avail.right() - self.canvas_w)
                    self.pos_x = max(min_x, min(max_x, self.pos_x))

                self.move(int(self.pos_x), int(self.pos_y))
                if abs(dy) < 2.0 and abs(self.vy) < 6.0:
                    self.pos_y = self.home_y
                    self.home_x = self.pos_x
                    self.target_x = self.pos_x
                    self.target_y = self.home_y
                    self.vy = 0.0
                    self.vx = 0.0
                    self.floating_back = False
                    self.move(int(self.pos_x), int(self.pos_y))
        elif (
            self.patrol_enabled
            and not self._dragging
            and self.state in (GravState.IDLE, GravState.CODING)
            and screen is not None
        ):
            avail = screen.availableGeometry()
            if self.t >= self.next_patrol_t:
                self.next_patrol_t = self.t + random.uniform(5.0, 11.0)
                if self.roam_mode:
                    self.target_x = random.uniform(avail.left() + 40, avail.right() - self.canvas_w - 40)
                    self.target_y = random.uniform(avail.top() + 40, avail.bottom() - self.canvas_h + 10)
                else:
                    # Patrol along the bottom taskbar!
                    self.target_x = random.uniform(avail.left() + 80, avail.right() - self.canvas_w - 40)
                    self.target_y = self.home_y

            dx = self.target_x - self.pos_x
            dy = self.target_y - self.pos_y
            dist = math.hypot(dx, dy)
            if dist > 2.0:
                speed = 70.0 if self.roam_mode else 55.0
                step = min(dist, speed * dt)
                self.vx = (dx / dist) * speed
                self.pos_x += (dx / dist) * step
                self.pos_y += (dy / dist) * step
                self.move(int(self.pos_x), int(self.pos_y))
            else:
                self.vx *= 0.85

        # Update sparkles
        alive: list[Sparkle] = []
        for sp in self.sparkles:
            sp.life += dt
            if sp.life < sp.max_life:
                sp.x += sp.vx * dt
                sp.y += sp.vy * dt
                sp.vx *= 0.95
                sp.vy *= 0.95
                alive.append(sp)
        self.sparkles = alive

        # Shake decay
        self._shake_score = max(0.0, self._shake_score - 2.5 * dt)

        self.update()

    # --- Mouse Interactions ---
    def mousePressEvent(self, event) -> None:  # type: ignore[override]
        if event.button() == Qt.MouseButton.LeftButton:
            self._dragging = True
            self.floating_back = False
            self._drag_offset = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            self._last_drag_x = event.globalPosition().x()
            self._press_pos = event.globalPosition().toPoint()
            self.state = GravState.DRAGGED
            event.accept()
        elif event.button() == Qt.MouseButton.RightButton:
            self._show_context_menu(event.globalPosition().toPoint())
            event.accept()

    def mouseMoveEvent(self, event) -> None:  # type: ignore[override]
        if self._dragging:
            gpos = event.globalPosition()
            new_pos = gpos.toPoint() - self._drag_offset
            self.pos_x = float(new_pos.x())
            self.pos_y = float(new_pos.y())
            self.move(new_pos)

            # Detect rapid horizontal shaking -> Dizzy!
            dx = gpos.x() - self._last_drag_x
            if abs(dx) > 12:
                direction = 1 if dx > 0 else -1
                if self._last_drag_dir != 0 and direction != self._last_drag_dir:
                    self._shake_score += 1.0
                self._last_drag_dir = direction
                self._last_drag_x = gpos.x()
                if self._shake_score >= 4.0:
                    self.state = GravState.DIZZY
            event.accept()

    def mouseReleaseEvent(self, event) -> None:  # type: ignore[override]
        if event.button() == Qt.MouseButton.LeftButton and self._dragging:
            self._dragging = False
            moved = (event.globalPosition().toPoint() - self._press_pos).manhattanLength()
            if moved < 6:
                # Click = Happy pet!
                self.state = GravState.HAPPY
                self.temp_state_until = time.monotonic() + 1.8
                self._spawn_sparkles(12, burst=True)
            elif self.state == GravState.DIZZY:
                self.temp_state_until = time.monotonic() + 2.2
                self.floating_back = True
                self.hang_until = time.monotonic() + 0.35
            else:
                self.state = self.base_state
                self.floating_back = True
                self.hang_until = time.monotonic() + 0.55  # brief zero-G pause!
            event.accept()

    def mouseDoubleClickEvent(self, event) -> None:  # type: ignore[override]
        if event.button() == Qt.MouseButton.LeftButton:
            self.trigger_barrel_roll()
            self.state = GravState.HAPPY
            self.temp_state_until = time.monotonic() + 1.6
            event.accept()

    def _show_context_menu(self, global_pos: QPoint) -> None:
        menu = QMenu(self)
        menu.setStyleSheet(
            "QMenu { background-color: #0f172a; color: #f1f5f9; border: 1px solid #38bdf8; border-radius: 6px; padding: 4px; }"
            "QMenu::item:selected { background-color: #1e3a5f; }"
        )

        act_idle = QAction("Idle (Hover)", self)
        act_idle.triggered.connect(lambda: self.set_mode(GravState.IDLE))
        menu.addAction(act_idle)

        act_happy = QAction("Happy (^ ^)", self)
        act_happy.triggered.connect(lambda: self.set_mode(GravState.HAPPY))
        menu.addAction(act_happy)

        act_coding = QAction("Coding (Glasses)", self)
        act_coding.triggered.connect(lambda: self.set_mode(GravState.CODING))
        menu.addAction(act_coding)

        act_sleep = QAction("Sleep (zZz)", self)
        act_sleep.triggered.connect(lambda: self.set_mode(GravState.SLEEP))
        menu.addAction(act_sleep)

        menu.addSeparator()

        act_roll = QAction("360° Barrel Roll", self)
        act_roll.triggered.connect(self.trigger_barrel_roll)
        menu.addAction(act_roll)

        act_flip = QAction("Zero-G Flip (Ters Dön)", self)
        act_flip.triggered.connect(self._toggle_flip)
        menu.addAction(act_flip)

        mode_label = "Mod: Taskbar'a Sabitle" if self.roam_mode else "Mod: Masaüstünde Serbest Gez"
        act_roam = QAction(mode_label, self)
        act_roam.triggered.connect(self._toggle_roam_mode)
        menu.addAction(act_roam)

        patrol_label = "Devriyeyi Durdur" if self.patrol_enabled else "Devriyeyi Aç"
        act_patrol = QAction(patrol_label, self)
        act_patrol.triggered.connect(self._toggle_patrol)
        menu.addAction(act_patrol)

        if self._available_update is not None:
            upd_tag, upd_url = self._available_update
            menu.addSeparator()
            act_upd = QAction(f"Güncelleme Mevcut ({upd_tag}) ✨", self)
            act_upd.triggered.connect(lambda: webbrowser.open(upd_url))
            menu.addAction(act_upd)

        menu.addSeparator()

        act_quit = QAction("Quit Grav", self)
        act_quit.triggered.connect(QApplication.quit)
        menu.addAction(act_quit)

        menu.exec(global_pos)

    def _toggle_flip(self) -> None:
        self.upside_down = not self.upside_down
        self._spawn_sparkles(8)

    def _toggle_roam_mode(self) -> None:
        self.roam_mode = not self.roam_mode
        if not self.roam_mode:
            self.floating_back = True
            self.hang_until = time.monotonic() + 0.1
        self._spawn_sparkles(8)

    def _toggle_patrol(self) -> None:
        self.patrol_enabled = not self.patrol_enabled
        if not self.patrol_enabled:
            self.target_x = self.pos_x
            self.target_y = self.pos_y

    # --- 60 FPS Rendering ---
    def paintEvent(self, event) -> None:  # type: ignore[override]
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        cx = self.canvas_w / 2.0
        base_cy = self.canvas_h / 2.0 + 4.0

        # Bobbing offset
        if self.state == GravState.SLEEP:
            bob = math.sin(self.t * 1.4) * 3.0
        elif self.state == GravState.HAPPY:
            bob = -abs(math.sin(self.t * 9.0)) * 12.0
        elif self.state == GravState.DRAGGED:
            bob = math.sin(self.t * 10.0) * 2.0
        else:
            bob = math.sin(self.t * 2.6) * 6.5

        body_cy = base_cy - 10.0 + bob

        # 1. Anti-gravity glowing cyan hover ring(s) underneath
        self._draw_hover_rings(p, cx, base_cy + 42.0, bob)

        # 2. Orbiting golden star (or gentle crescent moon between 00:00 and 06:00!)
        is_night = 0 <= datetime.datetime.now().hour < 6
        star_angle = self.t * (2.2 if self.state == GravState.CODING else 0.85)
        star_x = cx + math.cos(star_angle) * 52.0
        star_y = body_cy - 18.0 + math.sin(star_angle) * 14.0
        star_in_front = math.sin(star_angle) >= 0

        if not star_in_front:
            if is_night:
                self._draw_crescent_moon(p, star_x, star_y, 7.5)
            elif self.state != GravState.SLEEP:
                self._draw_star(p, star_x, star_y, 7.5)

        # 3. Grav Body + Dynamic Eyes + Pixel Glasses
        p.save()
        p.translate(cx, body_cy)
        if self.rolling:
            p.rotate(self.roll_angle)
        elif self.upside_down:
            p.rotate(180.0)
        elif self.state == GravState.DIZZY:
            p.rotate(math.sin(self.t * 20.0) * 12.0)
        elif abs(self.vx) > 5.0:
            # Subtle banking tilt in direction of patrol/flight!
            tilt = max(-10.0, min(10.0, self.vx * 0.14))
            p.rotate(tilt)

        self._draw_body_pixels(p)
        self._draw_eyes(p, cx, body_cy)
        if self.state == GravState.CODING:
            self._draw_glasses(p)
        p.restore()

        # 4. Orbiting golden star / night crescent moon in front
        if star_in_front:
            if is_night:
                self._draw_crescent_moon(p, star_x, star_y, 8.5)
            elif self.state != GravState.SLEEP:
                self._draw_star(p, star_x, star_y, 8.5)

        # 4b. Iron Man / JARVIS Hologram Coding HUD in front of Grav!
        if self.state == GravState.CODING:
            self._draw_hologram_hud(p, cx, body_cy)

        # 5. Sleep zZz floating text
        if self.state == GravState.SLEEP:
            self._draw_zzz(p, cx + 26.0, body_cy - 28.0)

        # 6. Sparkle particles
        for sp in self.sparkles:
            alpha = int(255 * (1.0 - sp.life / sp.max_life))
            c = QColor(sp.color)
            c.setAlpha(max(0, min(255, alpha)))
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(c)
            p.drawRect(QRectF(sp.x - sp.size / 2, sp.y - sp.size / 2, sp.size, sp.size))

        # 7. Live Antigravity speech bubble above Grav
        if self._status_pill and time.monotonic() < self._status_pill_until:
            self._draw_status_pill(p, cx, body_cy - 54.0, self._status_pill)

        p.end()

    def _draw_status_pill(self, p: QPainter, cx: float, y: float, text: str) -> None:
        # Clean, minimal, cozy speech bubble (no heavy futuristic chrome)
        font = QFont("Sans", 8.5, QFont.Weight.Normal)
        p.setFont(font)
        fm = p.fontMetrics()
        short = text if len(text) <= 22 else text[:20] + "…"
        tw = min(self.canvas_w - 20, fm.horizontalAdvance(short) + 18)
        th = 22.0
        top_y = max(4.0, y - th / 2.0)
        rect = QRectF(cx - tw / 2.0, top_y, tw, th)

        # Clean matte dark-slate bubble + subtle border
        p.setBrush(QColor(30, 41, 59, 232))
        p.setPen(QPen(QColor(100, 116, 139, 140), 1.0))
        p.drawRoundedRect(rect, 10.0, 10.0)

        # Tiny clean pointer triangle
        tri = QPainterPath()
        tri.moveTo(cx - 3.5, top_y + th)
        tri.lineTo(cx + 3.5, top_y + th)
        tri.lineTo(cx, top_y + th + 4.0)
        tri.closeSubpath()
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(30, 41, 59, 232))
        p.drawPath(tri)

        p.setPen(QColor(241, 245, 249))
        p.drawText(rect, Qt.AlignmentFlag.AlignCenter, short)

    def _draw_hover_rings(self, p: QPainter, cx: float, cy: float, bob: float) -> None:
        pulse = 1.0 + 0.06 * math.sin(self.t * 3.8) - bob * 0.006
        rx = 30.0 * pulse
        ry = 7.5 * pulse

        alpha_scale = 0.45 if self.state == GravState.SLEEP else (1.0 if self.state == GravState.CODING else 0.82)

        # 1. Soft radial anti-gravity light pool (no harsh blocky stroke!)
        p.save()
        p.translate(cx, cy)
        p.scale(1.0, ry / rx)
        grad = QRadialGradient(0.0, 0.0, rx * 1.35)
        grad.setColorAt(0.0, QColor(56, 189, 248, int(95 * alpha_scale)))
        grad.setColorAt(0.55, QColor(56, 189, 248, int(45 * alpha_scale)))
        grad.setColorAt(1.0, QColor(56, 189, 248, 0))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(grad)
        p.drawEllipse(QPointF(0.0, 0.0), rx * 1.35, rx * 1.35)
        p.restore()

        # 2. Sleek glowing core halo ring
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(QColor(125, 211, 252, int(200 * alpha_scale)), 1.6))
        p.drawEllipse(QPointF(cx, cy), rx * 0.82, ry * 0.82)

        # 3. Rotating sci-fi energy arcs around the outer perimeter
        arc_rect = QRectF(cx - rx, cy - ry, rx * 2.0, ry * 2.0)
        spin = int((self.t * (140.0 if self.state == GravState.CODING else 65.0)) % 360)
        p.setPen(QPen(QColor(186, 230, 253, int(230 * alpha_scale)), 1.8, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.drawArc(arc_rect, spin * 16, 70 * 16)
        p.drawArc(arc_rect, ((spin + 180) % 360) * 16, 70 * 16)

        # 4. Extra upper energy ring in Coding mode
        if self.state == GravState.CODING:
            p.setPen(QPen(QColor(56, 189, 248, 175), 1.4))
            p.drawEllipse(QPointF(cx, cy - 6.0), rx * 0.56, ry * 0.56)

    def _draw_body_pixels(self, p: QPainter) -> None:
        px = self.scale
        grid_w = len(BODY_GRID[0]) * px
        grid_h = len(BODY_GRID) * px
        ox = -grid_w / 2.0
        oy = -grid_h / 2.0

        p.setPen(Qt.PenStyle.NoPen)
        for r_idx, row in enumerate(BODY_GRID):
            for c_idx, ch in enumerate(row):
                rgb = PALETTE.get(ch)
                if rgb is None:
                    continue
                p.setBrush(QColor(*rgb))
                p.drawRect(QRectF(ox + c_idx * px, oy + r_idx * px, px + 0.4, px + 0.4))

    def _draw_glasses(self, p: QPainter) -> None:
        # Crisp, stylish pixel-art geek glasses aligned cleanly over the glowing eyes
        frame = QColor(15, 23, 42)
        rim_hi = QColor(148, 163, 184)
        lens_tint = QColor(56, 189, 248, 55)
        glint = QColor(240, 249, 255, 210)

        left_lens = QRectF(-20.0, -14.0, 17.0, 13.0)
        right_lens = QRectF(3.0, -14.0, 17.0, 13.0)

        # Translucent cyan lens fill
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(lens_tint)
        p.drawRect(left_lens)
        p.drawRect(right_lens)

        # Crisp dark pixel frames
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(frame, 3.0))
        p.drawRect(left_lens)
        p.drawRect(right_lens)

        # Metallic top highlight & nose bridge + temple arms
        p.setPen(QPen(rim_hi, 1.5))
        p.drawLine(QPointF(-20.0, -14.5), QPointF(-3.0, -14.5))
        p.drawLine(QPointF(3.0, -14.5), QPointF(20.0, -14.5))
        p.setPen(QPen(frame, 3.0))
        p.drawLine(QPointF(-3.0, -9.0), QPointF(3.0, -9.0))     # bridge
        p.drawLine(QPointF(-25.0, -11.0), QPointF(-20.0, -11.0))  # left arm
        p.drawLine(QPointF(20.0, -11.0), QPointF(25.0, -11.0))    # right arm

        # Diagonal pixel lens glint
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(glint)
        p.drawRect(QRectF(-17.0, -12.0, 3.0, 3.0))
        p.drawRect(QRectF(-14.0, -9.0, 2.0, 2.0))
        p.drawRect(QRectF(6.0, -12.0, 3.0, 3.0))
        p.drawRect(QRectF(9.0, -9.0, 2.0, 2.0))

    def _draw_eyes(self, p: QPainter, world_cx: float, world_cy: float) -> None:
        # Expressive cursor tracking
        cursor_local = self.mapFromGlobal(QCursor.pos())
        dx = cursor_local.x() - world_cx
        dy = cursor_local.y() - world_cy
        dist = math.hypot(dx, dy) + 1e-6
        look_x = (dx / dist) * min(4.2, dist / 22.0)
        look_y = (dy / dist) * min(2.8, dist / 22.0)

        left_x, right_x = -8.5, 8.5
        eye_y = -10.5
        blinking = self.t < self.blink_end_t

        cyan = QColor(125, 211, 252)
        glint = QColor(240, 249, 255)

        if self.state == GravState.SLEEP:
            # Closed peaceful lines
            p.setPen(QPen(cyan, 2.5, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            p.drawLine(QPointF(left_x - 4, eye_y), QPointF(left_x + 4, eye_y))
            p.drawLine(QPointF(right_x - 4, eye_y), QPointF(right_x + 4, eye_y))
        elif self.state == GravState.HAPPY:
            # ^ ^ happy eyes + pink blush
            p.setPen(QPen(cyan, 2.8, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            for ex in (left_x, right_x):
                p.drawLine(QPointF(ex - 4, eye_y + 2), QPointF(ex, eye_y - 3))
                p.drawLine(QPointF(ex, eye_y - 3), QPointF(ex + 4, eye_y + 2))
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(244, 114, 182, 200))
            p.drawRect(QRectF(left_x - 8, eye_y + 4, 6, 4))
            p.drawRect(QRectF(right_x + 2, eye_y + 4, 6, 4))
        elif self.state == GravState.DIZZY:
            # @ @ spinning spiral eyes
            p.setPen(QPen(QColor(250, 204, 21), 2.2))
            p.setBrush(Qt.BrushStyle.NoBrush)
            for ex in (left_x, right_x):
                p.drawEllipse(QPointF(ex, eye_y), 4.5, 4.5)
                ang = self.t * 14.0
                p.drawLine(QPointF(ex, eye_y), QPointF(ex + math.cos(ang) * 4, eye_y + math.sin(ang) * 4))
        elif self.state == GravState.DRAGGED:
            # Cute "> <" squeezed 'hey put me down!' eyes + pink blush!
            p.setPen(QPen(cyan, 2.8, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            # Left eye: ">"
            p.drawLine(QPointF(left_x - 4, eye_y - 3.5), QPointF(left_x + 3, eye_y))
            p.drawLine(QPointF(left_x + 3, eye_y), QPointF(left_x - 4, eye_y + 3.5))
            # Right eye: "<"
            p.drawLine(QPointF(right_x + 4, eye_y - 3.5), QPointF(right_x - 3, eye_y))
            p.drawLine(QPointF(right_x - 3, eye_y), QPointF(right_x + 4, eye_y + 3.5))
            # Cute pink cheeks
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(244, 114, 182, 190))
            p.drawRect(QRectF(left_x - 8, eye_y + 4, 6, 3.5))
            p.drawRect(QRectF(right_x + 2, eye_y + 4, 6, 3.5))
        elif blinking:
            p.setPen(QPen(cyan, 2.5))
            p.drawLine(QPointF(left_x - 4, eye_y), QPointF(left_x + 4, eye_y))
            p.drawLine(QPointF(right_x - 4, eye_y), QPointF(right_x + 4, eye_y))
        else:
            # Exact concept-art pixel eyes (slightly larger & expressive!): cyan rim + bright white-cyan core
            p.setPen(Qt.PenStyle.NoPen)
            for ex in (left_x, right_x):
                ecx = round((ex + look_x) / 1.0)
                ecy = round((eye_y + look_y) / 1.0)
                # Outer crisp cyan pixel halo
                p.setBrush(QColor(56, 189, 248, 230))
                p.drawRect(QRectF(ecx - 4.2, ecy - 5.2, 8.4, 10.4))
                # Bright glowing white-cyan inner pixel core
                p.setBrush(QColor(224, 249, 255))
                p.drawRect(QRectF(ecx - 2.5, ecy - 3.5, 5.0, 7.0))

    def _draw_star(self, p: QPainter, x: float, y: float, r: float) -> None:
        # 4-point golden sparkle star
        path = QPainterPath()
        inner = r * 0.35
        pts = [
            QPointF(x, y - r),
            QPointF(x + inner, y - inner),
            QPointF(x + r, y),
            QPointF(x + inner, y + inner),
            QPointF(x, y + r),
            QPointF(x - inner, y + inner),
            QPointF(x - r, y),
            QPointF(x - inner, y - inner),
        ]
        path.moveTo(pts[0])
        for pt in pts[1:]:
            path.lineTo(pt)
        path.closeSubpath()

        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(250, 204, 21))
        p.drawPath(path)

    def _draw_hologram_hud(self, p: QPainter, cx: float, cy: float) -> None:
        # Holographic translucent JARVIS-style code panel floating in front-right of Grav
        hud_w, hud_h = 64.0, 40.0
        hud_x = cx + 16.0
        hud_y = cy - 28.0 + math.sin(self.t * 3.8) * 2.5
        flicker = 0.88 + 0.12 * math.sin(self.t * 17.0)

        # Faint cyan projection beam from Grav's visor to the hologram
        beam = QPainterPath()
        beam.moveTo(cx + 12.0, cy - 6.0)
        beam.lineTo(hud_x, hud_y)
        beam.lineTo(hud_x, hud_y + hud_h)
        beam.closeSubpath()
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(56, 189, 248, int(30 * flicker)))
        p.drawPath(beam)

        # Translucent glowing panel backdrop
        panel = QRectF(hud_x, hud_y, hud_w, hud_h)
        p.setBrush(QColor(14, 116, 144, int(95 * flicker)))
        p.setPen(QPen(QColor(56, 189, 248, int(220 * flicker)), 1.4))
        p.drawRoundedRect(panel, 4.0, 4.0)

        # Corner tech brackets
        p.setPen(QPen(QColor(186, 230, 253, int(240 * flicker)), 1.8))
        b = 6.0
        p.drawLine(QPointF(hud_x, hud_y + b), QPointF(hud_x, hud_y))
        p.drawLine(QPointF(hud_x, hud_y), QPointF(hud_x + b, hud_y))
        p.drawLine(QPointF(hud_x + hud_w - b, hud_y + hud_h), QPointF(hud_x + hud_w, hud_y + hud_h))
        p.drawLine(QPointF(hud_x + hud_w, hud_y + hud_h - b), QPointF(hud_x + hud_w, hud_y + hud_h))

        # Mini header "</>"
        font = QFont("Monospace", 7, QFont.Weight.Bold)
        p.setFont(font)
        p.setPen(QColor(250, 204, 21, int(235 * flicker)))
        p.drawText(QPointF(hud_x + 5.0, hud_y + 10.0), "</> AGY")

        # Animated live-scrolling neon code bars
        bar_colors = [
            QColor(125, 211, 252, int(230 * flicker)),
            QColor(52, 211, 153, int(220 * flicker)),
            QColor(250, 204, 21, int(215 * flicker)),
            QColor(192, 132, 252, int(215 * flicker)),
        ]
        scroll = (self.t * 2.2) % 4.0
        p.setPen(Qt.PenStyle.NoPen)
        for idx in range(4):
            row_y = hud_y + 15.0 + idx * 6.0
            indent = 5.0 if idx % 2 == 0 else 11.0
            phase = (scroll + idx * 0.7) % 1.0
            bar_w = 14.0 + 30.0 * (0.35 + 0.65 * abs(math.sin(self.t * 3.0 + idx * 1.4)))
            bar_w = min(bar_w, hud_w - indent - 6.0)
            p.setBrush(bar_colors[idx % len(bar_colors)])
            p.drawRect(QRectF(hud_x + indent, row_y, bar_w, 3.0))

        # Blinking terminal cursor
        if int(self.t * 4) % 2 == 0:
            p.setBrush(QColor(240, 249, 255, 240))
            p.drawRect(QRectF(hud_x + hud_w - 9.0, hud_y + hud_h - 8.0, 4.0, 4.0))

    def _draw_crescent_moon(self, p: QPainter, x: float, y: float, r: float) -> None:
        # Cute glowing pale-gold crescent moon (00:00 - 06:00)
        outer = QPainterPath()
        outer.addEllipse(QPointF(x, y), r, r)
        cutout = QPainterPath()
        cutout.addEllipse(QPointF(x + r * 0.42, y - r * 0.18), r * 0.82, r * 0.82)
        crescent = outer.subtracted(cutout)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(254, 240, 138, 240))
        p.drawPath(crescent)

    def _draw_zzz(self, p: QPainter, x: float, y: float) -> None:
        font = QFont("Monospace", 10, QFont.Weight.Bold)
        p.setFont(font)
        for i, ch in enumerate(("z", "Z", "z")):
            phase = (self.t * 0.9 + i * 0.33) % 1.0
            alpha = int(255 * math.sin(phase * math.pi))
            p.setPen(QColor(125, 211, 252, max(0, alpha)))
            p.drawText(QPointF(x + i * 8.0 + math.sin(phase * 6.0) * 3.0, y - phase * 26.0), ch)
