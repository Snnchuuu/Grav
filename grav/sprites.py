"""Pixel-art sprite layers and color palette for Grav (Antigravity-A mascot)."""

PALETTE: dict[str, tuple[int, int, int] | None] = {
    ".": None,
    "O": (15, 23, 42),     # crisp dark outline
    "V": (24, 34, 52),     # visor inner slate
    "B": (66, 133, 244),   # Antigravity Blue (#4285F4)
    "G": (52, 168, 83),    # Antigravity Green (#34A853)
    "Y": (251, 188, 5),    # Antigravity Yellow (#FBBC05)
    "R": (234, 67, 53),    # Antigravity Red (#EA4335)
    "K": (244, 114, 182),  # happy blush pink
    "W": (240, 249, 255),  # bright highlight / glass glint
    "F": (148, 163, 184),  # pixel glasses frame
}

# 16x11 curved Antigravity-A body (eyes & accessories rendered dynamically for 60fps life!)
BODY_GRID: list[str] = [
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
    ".OOOO......OOOO.",
]

# Pixel glasses overlay (16x11, drawn in Coding state)
GLASSES_GRID: list[str] = [
    "................",
    "................",
    "..OOOOOOOOOOOO..",
    "..O..O..O..O.O..",
    "..O.WO..O.WO.O..",
    "..OOOOOOOOOOOO..",
    "................",
    "................",
    "................",
    "................",
    "................",
]
