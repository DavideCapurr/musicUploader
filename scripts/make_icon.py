"""Generate icon.icns for MusicUploader.

Creates a 1024×1024 icon (music note + upload arrow on a gradient background)
and packages it into a valid .icns file with the sizes macOS requires.
"""
import io
import math
import struct
from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).parent.parent
OUT = ROOT / "src" / "musicuploader" / "resources" / "icon.icns"


# ---------------------------------------------------------------------------
# Drawing helpers
# ---------------------------------------------------------------------------

def rounded_rect(draw, xy, radius, fill):
    x0, y0, x1, y1 = xy
    draw.rounded_rectangle([x0, y0, x1, y1], radius=radius, fill=fill)


def draw_icon(size: int) -> Image.Image:
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    s = size

    # --- background: vertical gradient from rose to deep-red ---------------
    for y in range(s):
        t = y / s
        r = int(255 * (1 - t) + 185 * t)
        g = int(60  * (1 - t) + 10  * t)
        b = int(80  * (1 - t) + 20  * t)
        d.rectangle([(0, y), (s, y + 1)], fill=(r, g, b, 255))

    # clip to rounded square
    mask = Image.new("L", (s, s), 0)
    md = ImageDraw.Draw(mask)
    radius = int(s * 0.22)
    md.rounded_rectangle([0, 0, s - 1, s - 1], radius=radius, fill=255)
    img.putalpha(mask)

    d = ImageDraw.Draw(img)

    white = (255, 255, 255, 235)

    # --- musical note (left side) ------------------------------------------
    cx = s * 0.38
    cy = s * 0.62
    nw = s * 0.175  # note head semi-axis x
    nh = s * 0.125  # note head semi-axis y
    stem_w = s * 0.052
    stem_h = s * 0.38
    flag_w  = s * 0.16

    # note head (filled ellipse, slightly tilted)
    head_tilt = s * 0.035
    d.ellipse([
        cx - nw, cy - nh + head_tilt,
        cx + nw, cy + nh + head_tilt,
    ], fill=white)

    # stem
    sx = cx + nw - stem_w * 0.6
    stem_top_y = cy - stem_h + head_tilt
    d.rectangle([sx, stem_top_y, sx + stem_w, cy + head_tilt], fill=white)

    # flag (smooth curve)
    top_y = stem_top_y
    pts = []
    steps = 28
    for i in range(steps + 1):
        t = i / steps
        fx = sx + stem_w + flag_w * math.sin(t * math.pi * 0.85)
        fy = top_y + (s * 0.20) * t
        pts.append((fx, fy))
    for i in range(steps, -1, -1):
        t = i / steps
        fx = sx + stem_w * 0.4 + flag_w * 0.5 * math.sin(t * math.pi * 0.85)
        fy = top_y + (s * 0.20) * t + stem_w * 1.3
        pts.append((fx, fy))
    if len(pts) >= 3:
        d.polygon(pts, fill=white)

    # --- upload arrow (right side, clearly separated) ----------------------
    ax = s * 0.70
    ay_tip = s * 0.30
    ay_base = s * 0.68
    aw = s * 0.115     # half-width of arrowhead
    aw_stem = s * 0.052
    # flat base line width
    base_w = s * 0.20
    base_h = s * 0.048

    arrow_color = (255, 255, 255, 215)

    # arrowhead (triangle)
    d.polygon([
        (ax, ay_tip),
        (ax - aw, ay_tip + aw * 1.1),
        (ax + aw, ay_tip + aw * 1.1),
    ], fill=arrow_color)

    # vertical stem
    d.rectangle([
        ax - aw_stem * 0.5, ay_tip + aw * 0.85,
        ax + aw_stem * 0.5, ay_base,
    ], fill=arrow_color)

    # horizontal base
    d.rounded_rectangle([
        ax - base_w * 0.5, ay_base,
        ax + base_w * 0.5, ay_base + base_h,
    ], radius=int(base_h * 0.5), fill=arrow_color)

    return img


# ---------------------------------------------------------------------------
# .icns packing
# ---------------------------------------------------------------------------

# (icns OSType, pixel size)
ICNS_TYPES = [
    (b"ic07", 128),
    (b"ic08", 256),
    (b"ic09", 512),
    (b"ic10", 1024),
    (b"ic11", 32),
    (b"ic12", 64),
    (b"ic13", 16),
]

def png_bytes(img: Image.Image) -> bytes:
    buf = io.BytesIO()
    img.save(buf, format="PNG", optimize=False)
    return buf.getvalue()


def build_icns(base: Image.Image) -> bytes:
    chunks = []
    seen_sizes = set()
    for ostype, size in ICNS_TYPES:
        if size in seen_sizes:
            continue
        seen_sizes.add(size)
        scaled = base.resize((size, size), Image.LANCZOS)
        data = png_bytes(scaled)
        # each chunk: 4-byte type + 4-byte length (including 8-byte header) + data
        chunks.append(ostype + struct.pack(">I", len(data) + 8) + data)

    body = b"".join(chunks)
    header = b"icns" + struct.pack(">I", len(body) + 8)
    return header + body


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    print("Drawing 1024×1024 icon…")
    base = draw_icon(1024)
    base.save(OUT.parent / "icon_preview.png")
    print(f"Preview saved → {OUT.parent / 'icon_preview.png'}")

    print("Packing .icns…")
    icns_data = build_icns(base)
    OUT.write_bytes(icns_data)
    print(f"Icon saved → {OUT}  ({len(icns_data):,} bytes)")
