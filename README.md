<div align="center">

# Grav

**A lightweight, open-source anti-gravity pixel-art taskbar pet.**

![Status](https://img.shields.io/badge/Status-In_Development-38BDF8?style=flat-square)
![Platform](https://img.shields.io/badge/Platform-Linux_%7C_Windows_%7C_macOS-6366F1?style=flat-square)
![License](https://img.shields.io/badge/License-MIT-34A853?style=flat-square)

<br/>

<img src="./assets/grav_concepts.jpg" alt="Grav Concept Art — Idle, Happy, Coding, and Sleep states" width="100%" />

</div>

---

## What is Grav?

**Grav** is a tiny, zero-bloat desktop companion that hovers right above your taskbar. Inspired by the curved multi-color **Antigravity** emblem and the charm of retro developer mascots, Grav floats over your bottom bar, reacts to your mouse and system activity, and stays completely out of your way until you interact with it.

No heavy Electron runtime. No 500 MB RAM footprint. Just a crisp pixel sprite with real anti-gravity physics.

---

## Planned Features

- **True Anti-Gravity Physics:** Drag Grav anywhere on screen and let go — instead of dropping like a rock, it pauses in mid-air and gently floats back down to the taskbar (or occasionally flips upside down).
- **4 Core States (and more):**
  - **Idle (Hover):** Gentle bobbing above a glowing cyan hover ring with its orbiting golden star.
  - **Happy (Click):** Bounces with `^ ^` eyes and pixel sparkles when clicked or petted.
  - **Coding (Active):** Puts on pixel glasses and spins up dual hover rings when CPU/dev tools are active.
  - **Sleep (Late Night):** Dims its hover ring and naps with `zZz` after midnight.
- **Click-Through & Lightweight:** Always-on-top frameless transparent overlay that ignores clicks outside the sprite.
- **Developer-Friendly Hooks (Planned):** Optional status reactions for Git commits, build runs, Pomodoro timers, and low-battery warnings.

---

## Roadmap

- [x] Final pixel-art concept & 4-state sprite design (`Idle`, `Happy`, `Coding`, `Sleep`)
- [ ] Sprite sheet & animation state machine
- [ ] Transparent click-through taskbar overlay (Linux KDE/Wayland & X11, Windows, macOS)
- [ ] Anti-gravity drag-and-float physics + mouse tracking
- [ ] System load & late-night automatic state triggers
- [ ] Packaged single-file releases

---

## License

MIT License — built by [Sinan Gün (@Snnchuuu)](https://github.com/Snnchuuu).
