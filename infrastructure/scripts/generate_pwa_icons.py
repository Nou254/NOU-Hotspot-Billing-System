"""Write the PWA icon set for every app (stdlib only, no Pillow).

Produces `frontend/apps/<app>/public/icons/icon-192.png`, `icon-512.png` and
`icon-maskable-512.png`. Run once; the results are committed.

    python infrastructure/scripts/generate_pwa_icons.py
"""

from __future__ import annotations

import struct
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
APPS = ["captive", "customer", "isp-admin", "superadmin", "public"]
BACKGROUND = (8, 126, 173, 255)  # #087EAD
FOREGROUND = (255, 255, 255, 255)

# 5x7 "N"
GLYPH = ["10001", "11001", "10101", "10011", "10001", "10001", "10001"]


def _chunk(tag: bytes, data: bytes) -> bytes:
    return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)


def _png(width: int, height: int, rows: list[bytearray]) -> bytes:
    raw = b"".join(b"\x00" + bytes(row) for row in rows)
    return (
        b"\x89PNG\r\n\x1a\n"
        + _chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0))
        + _chunk(b"IDAT", zlib.compress(raw, 9))
        + _chunk(b"IEND", b"")
    )


def icon(size: int, *, safe_zone: bool) -> bytes:
    rows = [bytearray(BACKGROUND * size) for _ in range(size)]
    scale = max(1, size // (16 if safe_zone else 11))
    glyph_w, glyph_h = 5 * scale, 7 * scale
    left, top = (size - glyph_w) // 2, (size - glyph_h) // 2
    for y, line in enumerate(GLYPH):
        for x, bit in enumerate(line):
            if bit != "1":
                continue
            for dy in range(scale):
                row = rows[top + y * scale + dy]
                for dx in range(scale):
                    offset = (left + x * scale + dx) * 4
                    row[offset : offset + 4] = bytes(FOREGROUND)
    return _png(size, size, rows)


def main() -> int:
    targets = [(192, False), (512, False), (512, True)]
    for app in APPS:
        directory = ROOT / "frontend" / "apps" / app / "public" / "icons"
        directory.mkdir(parents=True, exist_ok=True)
        for size, safe in targets:
            name = "icon-maskable-512.png" if safe else f"icon-{size}.png"
            (directory / name).write_bytes(icon(size, safe_zone=safe))
        print(f"  frontend/apps/{app}/public/icons: {len(targets)} icons")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
