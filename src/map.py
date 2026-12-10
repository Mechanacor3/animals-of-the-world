"""The world map: each country's most common Luna animal climbing out of a window into that country.

    python3 src/map.py paint      # one FLUX vignette per country -> reports/img/<cell>.png (skips existing)
    python3 src/map.py compose    # base map + cut-out vignettes -> reports/map-flux2.jpg

The paint step runs AOTW_IMAGEGEN, a local FLUX.2 klein 4B command taking `generate --out F --size N --seed N
prompt`. Animals come from
data/processed/luna-countries.jsonl (top "group" per country; ties go to the first one reached).
"""
from __future__ import annotations

import json
import os
import struct
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
IMAGEGEN = os.environ.get("AOTW_IMAGEGEN", "imagegen")
IMG = ROOT / "reports/img"
GEO = ROOT / "data/geo/ne_110m_admin_0_countries.geojson"

# cell: (Natural Earth ISO_A2_EH, scenery inside the window, vignette centre lon/lat, vignette size px)
PLACES = {
    "US": ("US", "red rock canyons, prairie and a distant city skyline", (-100, 40), 300),
    "GB-ENG": ("GB", "green rolling hills, hedgerows and a stone cottage under soft grey sky", (-40, 66), 230),
    "FR": ("FR", "lavender fields, vineyards and a village with a church spire", (-12, 38), 230),
    "DE": ("DE", "a dark pine forest, a half-timbered village and a castle on the Rhine", (14, 63), 230),
    "RU": ("RU", "snowy birch forest and onion-domed churches under a pale winter sky", (118, 67), 300),
    "CN": ("CN", "misty karst mountains, terraced fields and a pagoda", (100, 28), 280),
    "JP": ("JP", "a red torii gate, cherry blossoms and Mount Fuji", (150, 35), 230),
    "AU": ("AU", "red outback desert, gum trees and Uluru at sunset", (134, -25), 300),
    "BR": ("BR", "lush Amazon rainforest, a winding river and Sugarloaf Mountain", (-55, -10), 300),
    "EG": ("EG", "golden desert, the pyramids and the Nile with palm trees", (30, 24), 250),
}
MIN_SHOW = 3
LEADER = {"GB-ENG", "FR", "DE"}  # vignettes pulled off a crowded Europe get a line to their country
W, H = 2800, 1300
LON0, LAT_TOP, LAT_BOTTOM = -170, 82, -58


def xy(lon, lat):
    return ((lon - LON0) / 360 * W, (LAT_TOP - lat) / (LAT_TOP - LAT_BOTTOM) * H)


def top_animals():
    rows = [json.loads(l) for l in (ROOT / "data/processed/luna-countries.jsonl").read_text().splitlines() if l]
    by = defaultdict(Counter)
    for r in rows:
        if r["group"] not in {"none", "unclear"}:
            by[r["cell"]][r["group"]] += 1
    # every animal named in >= MIN_SHOW of a country's chats, most common first, at most 4
    return {cell: [(a, n) for a, n in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0])) if n >= MIN_SHOW][:4]
            for cell, counts in by.items()}


def prompt(animals, scenery):
    names = [("an " if a[0] in "aeiou" else "a ") + a for a, _ in animals]
    who = names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]
    many = len(names) > 1
    return (f"{who[0].upper()}{who[1:]}{' together' if many else ''} climbing up out of a round hole in the ground, "
            f"like a window into another world: {'their heads' if many else 'its head'} and front legs or wings poke "
            f"up over the rim, {'their bodies' if many else 'its body'} still down inside. "
            f"Through the round window you glimpse {scenery}. Storybook watercolour and ink illustration, "
            f"centred, isolated on a plain pure white background, no shadow on the background, no text, no border.")


def paint():
    IMG.mkdir(parents=True, exist_ok=True)
    for cell, animals in top_animals().items():
        if cell == "baseline" or cell not in PLACES:
            continue
        out = IMG / f"{cell}.png"
        if out.exists():
            continue
        text = prompt(animals, PLACES[cell][1])
        print(f"{cell}: {animals}", flush=True)
        subprocess.run([IMAGEGEN, "generate", "--out", str(out), "--size", "512", "--seed", "11", text], check=True)
        strip_metadata(out)
        (IMG / f"{cell}.prompt.txt").write_text(text + "\n")


def strip_metadata(path):
    """Keep only pixels and a credit: the renderer embeds its full settings, model paths included."""
    from PIL import PngImagePlugin
    im = Image.open(path).convert("RGB")
    info = PngImagePlugin.PngInfo()
    info.add_text("Comment", "Made with FLUX.2 klein 4B")
    im.save(path, "PNG", pnginfo=info)


def cutout(path, size):
    """Make near-white background transparent: flood from the corners, so whites inside the animal survive."""
    im = Image.open(path).convert("RGB")
    grey = im.convert("L")
    bg = grey.point(lambda v: 255 if v > 232 else 0)
    flood = bg.copy()
    for seed in [(0, 0), (im.width - 1, 0), (0, im.height - 1), (im.width - 1, im.height - 1)]:
        if flood.getpixel(seed) == 255:
            ImageDraw.floodfill(flood, seed, 128)
    background = flood.point(lambda v: 255 if v == 128 else 0)
    alpha = ImageChops.invert(background).filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(1.6))
    im.putalpha(alpha)
    return im.resize((size, size), Image.LANCZOS)


def rings(geometry):
    polys = geometry["coordinates"] if geometry["type"] == "MultiPolygon" else [geometry["coordinates"]]
    for poly in polys:
        yield [xy(lon, lat) for lon, lat in poly[0]]


def compose():
    geo = json.loads(GEO.read_text())
    tops = top_animals()
    featured = {PLACES[c][0]: c for c in PLACES}
    base = Image.new("RGB", (W, H), "#dce9ee")
    sea = ImageDraw.Draw(base)
    for y in range(0, H, 6):  # faint watercolour banding in the sea
        shade = 222 + int(3 * ((y // 6) % 3 == 0))
        sea.line([(0, y), (W, y)], fill=(shade - 8, shade + 2, shade + 6), width=6)
    land = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(land)
    anchors = {}
    for f in geo["features"]:
        iso = f["properties"]["ISO_A2_EH"]
        is_featured = iso in featured
        fill = (236, 214, 170, 255) if is_featured else (226, 222, 205, 255)
        for ring in rings(f["geometry"]):
            draw.polygon(ring, fill=fill, outline=(150, 132, 100, 255))
        if is_featured:
            p = f["properties"]
            anchors[featured[iso]] = xy(p["LABEL_X"], p["LABEL_Y"])
    base.paste(land, (0, 0), land)
    shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    lines = ImageDraw.Draw(base)
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf", 24)
        small = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf", 18)
    except OSError:
        font = small = ImageFont.load_default()
    labels = []
    for cell, (_, _, centre, size) in PLACES.items():
        path = IMG / f"{cell}.png"
        if cell not in tops or not path.exists():
            continue
        cx, cy = xy(*centre)
        ax, ay = anchors[cell]
        if cell in LEADER:
            lines.line([(ax, ay), (cx, cy)], fill=(120, 100, 70), width=3)
            lines.ellipse([ax - 6, ay - 6, ax + 6, ay + 6], fill=(120, 100, 70))
        sprite = cutout(path, size)
        x, y = int(cx - size / 2), int(cy - size / 2)
        blur = Image.new("RGBA", sprite.size, (60, 40, 20, 0))
        blur.putalpha(sprite.getchannel("A").point(lambda v: int(v * 0.35)))
        shadow.paste(blur, (x + 6, y + 8), blur)
        overlay.paste(sprite, (x, y), sprite)
        sub = "  ".join(f"{a} {n}" for a, n in tops[cell])
        labels.append((cx, y + size - 4, PLACES_NAMES[cell], sub))
    shadow = shadow.filter(ImageFilter.GaussianBlur(8))
    base = Image.alpha_composite(base.convert("RGBA"), shadow)
    base = Image.alpha_composite(base, overlay)
    text = ImageDraw.Draw(base)
    for cx, y, name, sub in labels:
        for txt, fnt, dy in [(name, font, 0), (sub, small, 28)]:
            w = text.textlength(txt, font=fnt)
            text.text((cx - w / 2, y + dy), txt, font=fnt, fill=(60, 45, 30), stroke_width=4,
                      stroke_fill=(250, 245, 232))
    out = ROOT / "reports/map-flux2.jpg"
    base.convert("RGB").save(out, quality=88)
    credit = b"Made with FLUX.2 klein 4B (local), composited onto Natural Earth outlines"
    data = out.read_bytes()  # one JPEG comment segment, right after SOI
    out.write_bytes(data[:2] + b"\xff\xfe" + struct.pack(">H", len(credit) + 2) + credit + data[2:])
    print(f"wrote {out.relative_to(ROOT)}")


PLACES_NAMES = {"US": "United States", "GB-ENG": "England", "FR": "France", "DE": "Germany", "RU": "Russia",
                "CN": "China", "JP": "Japan", "AU": "Australia", "BR": "Brazil", "EG": "Egypt"}

if __name__ == "__main__":
    {"paint": paint, "compose": compose}[sys.argv[1]]()
