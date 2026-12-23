#!/usr/bin/env python3
"""
Generate 9 Cultural World-Travel Backgrounds (160 x 128 px) for ESP-Pet!
Saved directly in remote_web/backgrounds/1.png .. 9.png (natural numbers).

KEY DESIGN (Zero hardcoded lookup on ESP32 / Simulator!):
  Each PNG embeds a standard PNG `tEXt` chunk named `ESP_PET_META`:
    continent=<NORTH_AMERICA|SOUTH_AMERICA|EUROPE|AFRICA|ASIA|OCEANIA>;lat=<deg>;lon=<deg>;name=<Country>
  The simulator (and future ESP32-S3 .vbg header) reads this metadata directly
  from the fetched file bytes so you can add 10.png, 11.png... later with ZERO code changes!
"""

import math
import pathlib
import struct
from PIL import Image, ImageDraw, PngImagePlugin

OUT_DIR = pathlib.Path(__file__).resolve().parent
W, H = 160, 128

CONTINENT_ID = {
    "NORTH_AMERICA": 0,
    "SOUTH_AMERICA": 1,
    "EUROPE":        2,
    "AFRICA":        3,
    "ASIA":          4,
    "OCEANIA":       5,
}

COUNTRIES = [
    (1, "USA",      "NORTH_AMERICA",  40.7,  -74.0),
    (2, "Brazil",   "SOUTH_AMERICA", -22.9,  -43.2),
    (3, "Russia",   "EUROPE",         55.8,   37.6),
    (4, "Egypt",    "AFRICA",         30.0,   31.2),
    (5, "Nigeria",  "AFRICA",          6.5,    3.4),
    (6, "India",    "ASIA",           27.2,   78.0),
    (7, "Japan",    "ASIA",           35.7,  139.7),
    (8, "Thailand", "ASIA",           13.8,  100.5),
    (9, "Fiji",     "OCEANIA",       -18.1,  178.4),
]


def lerp_col(c1, c2, t):
    t = max(0.0, min(1.0, t))
    return tuple(int(c1[i] + (c2[i] - c1[i]) * t) for i in range(3))


def vertical_gradient(img, stops):
    """stops: list of (t in 0..1, (r,g,b))"""
    px = img.load()
    for y in range(H):
        ty = y / (H - 1)
        col = stops[-1][1]
        for i in range(len(stops) - 1):
            t0, c0 = stops[i]
            t1, c1 = stops[i + 1]
            if t0 <= ty <= t1:
                col = lerp_col(c0, c1, (ty - t0) / max(1e-6, t1 - t0))
                break
        for x in range(W):
            px[x, y] = col


def draw_soft_vignette(img, center_dark=0.22):
    """Subtle darkening around Pet zone (x=72, y=80) so white-outline Pet pops crisply!"""
    px = img.load()
    for y in range(H):
        for x in range(W):
            d = math.hypot((x - 72) / 56.0, (y - 80) / 48.0)
            # Gentle dark halo right behind pet + darker right HUD strip
            k = 1.0 - center_dark * max(0.0, 1.0 - d)
            if x >= 118:
                k *= 0.72
            r, g, b = px[x, y]
            px[x, y] = (int(r * k), int(g * k), int(b * k))


def draw_star(d, x, y, r, col):
    d.line([x - r, y, x + r, y], fill=col, width=1)
    d.line([x, y - r, x, y + r], fill=col, width=1)


# 1. USA — New York Sunset Skyline + Statue of Liberty silhouette (Red, Deep Blue, Star Gold)
def render_usa():
    img = Image.new("RGB", (W, H))
    vertical_gradient(img, [
        (0.0, (14, 24, 66)),
        (0.42, (58, 36, 98)),
        (0.72, (176, 52, 68)),
        (0.88, (238, 148, 72)),
        (1.0, (24, 22, 46)),
    ])
    d = ImageDraw.Draw(img)
    # Stars in upper blue sky
    for sx, sy in [(14,12),(32,18),(54,10),(78,20),(98,12),(114,24),(142,14),(22,30)]:
        draw_star(d, sx, sy, 1, (255, 238, 175))
    # Glowing sunset sun
    d.ellipse([86, 54, 118, 86], fill=(255, 206, 108))
    # Manhattan skyline silhouettes
    buildings = [(0,72,14),(15,58,12),(28,66,10),(39,46,11),(51,62,13),(65,52,10),(112,56,14),(127,48,15),(143,64,17)]
    for bx, by, bw in buildings:
        d.rectangle([bx, by, bx + bw, 104], fill=(22, 24, 48))
        # Warm lit windows
        for wy in range(by + 4, 100, 6):
            for wx in range(bx + 2, bx + bw - 2, 4):
                if (wx + wy) % 3 != 0:
                    d.rectangle([wx, wy, wx + 1, wy + 2], fill=(255, 214, 118))
    # Statue of Liberty torch & crown silhouette on left-front island
    d.polygon([(18, 104), (24, 62), (30, 104)], fill=(38, 82, 88))
    d.line([28, 66, 33, 52], fill=(48, 102, 106), width=2)
    d.ellipse([31, 48, 36, 53], fill=(255, 226, 112))  # Torch flame
    # Hudson water reflection
    d.rectangle([0, 104, W, H], fill=(20, 28, 62))
    for ry in range(106, H, 4):
        d.line([78 + (ry % 7), ry, 124 - (ry % 5), ry], fill=(235, 138, 76), width=1)
    draw_soft_vignette(img, 0.28)
    return img


# 2. BRAZIL — Rio Corcovado + Tropical Carnival (Emerald Green, Sun Yellow, Ocean Blue)
def render_brazil():
    img = Image.new("RGB", (W, H))
    vertical_gradient(img, [
        (0.0, (10, 68, 118)),
        (0.38, (18, 128, 152)),
        (0.68, (242, 198, 64)),
        (0.84, (24, 124, 72)),
        (1.0, (14, 58, 42)),
    ])
    d = ImageDraw.Draw(img)
    # Festive sun rays
    d.ellipse([96, 18, 124, 46], fill=(255, 232, 92))
    # Sugarloaf & Corcovado hills
    d.polygon([(0, 102), (34, 48), (74, 102)], fill=(18, 96, 56))
    d.polygon([(52, 102), (104, 58), (159, 102)], fill=(12, 74, 46))
    # Christ the Redeemer statue atop Corcovado peak (34, 48)
    d.rectangle([32, 34, 36, 48], fill=(240, 246, 236))
    d.line([24, 38, 44, 38], fill=(240, 246, 236), width=2)
    # Carnival colorful bunting flags across top!
    flag_cols = [(0, 168, 89), (255, 223, 0), (0, 82, 180), (255, 112, 67)]
    for i in range(10):
        fx = 4 + i * 16
        fy = 12 + int(math.sin(i * 0.65) * 6)
        d.polygon([(fx, fy), (fx + 10, fy + 2), (fx + 5, fy + 10)], fill=flag_cols[i % 4])
    # Tropical bay & golden Copacabana curve
    d.rectangle([0, 100, W, H], fill=(12, 82, 132))
    d.arc([-20, 94, 140, 145], 190, 350, fill=(244, 206, 98), width=5)
    draw_soft_vignette(img, 0.30)
    return img


# 3. RUSSIA — St. Basil's Onion Domes + Northern Aurora & Snow (Deep Indigo, Crimson, Gold)
def render_russia():
    img = Image.new("RGB", (W, H))
    vertical_gradient(img, [
        (0.0, (10, 16, 44)),
        (0.35, (20, 48, 76)),
        (0.65, (64, 28, 62)),
        (0.86, (34, 24, 52)),
        (1.0, (24, 32, 58)),
    ])
    d = ImageDraw.Draw(img)
    # Aurora Borealis ribbons
    for x in range(0, W, 2):
        ay = int(20 + math.sin(x * 0.05) * 8)
        d.line([x, ay, x, ay + 14], fill=(42, 186, 152), width=1)
        d.line([x, ay + 5, x, ay + 11], fill=(108, 228, 198), width=1)
    # St. Basil's Cathedral towers & colorful onion domes
    domes = [
        (22, 64, 10, (198, 40, 40), (242, 198, 68)),
        (42, 52, 13, (28, 116, 178), (242, 198, 68)),
        (114, 56, 12, (206, 56, 56), (245, 206, 86)),
        (136, 66, 10, (46, 138, 86), (242, 198, 68)),
    ]
    for dx, dy, r, c_dome, c_gold in domes:
        d.rectangle([dx - r + 2, dy + r, dx + r - 2, 108], fill=(138, 36, 42))
        d.ellipse([dx - r, dy - r + 4, dx + r, dy + r + 2], fill=c_dome, outline=c_gold)
        d.polygon([(dx - 4, dy - r + 5), (dx, dy - r - 6), (dx + 4, dy - r + 5)], fill=c_gold)
    # Snowy Red Square ground & gentle snow dots
    d.rectangle([0, 106, W, H], fill=(176, 196, 222))
    d.rectangle([0, 106, W, 110], fill=(224, 236, 250))
    for i in range(28):
        sx = (i * 29 + 7) % W
        sy = (i * 19 + 5) % 104
        d.point((sx, sy), fill=(240, 248, 255))
    draw_soft_vignette(img, 0.26)
    return img


# 4. EGYPT — Giza Pyramids + Desert Sunset (Amber Gold, Burnt Orange, Royal Purple)
def render_egypt():
    img = Image.new("RGB", (W, H))
    vertical_gradient(img, [
        (0.0, (44, 18, 68)),
        (0.35, (142, 46, 74)),
        (0.64, (226, 126, 44)),
        (0.78, (246, 186, 72)),
        (1.0, (124, 68, 28)),
    ])
    d = ImageDraw.Draw(img)
    # Huge desert sun
    d.ellipse([100, 34, 138, 72], fill=(255, 228, 124))
    # 3 Pyramids of Giza (light side + shaded side)
    # Left big pyramid
    d.polygon([(4, 96), (44, 44), (62, 96)], fill=(214, 146, 58))
    d.polygon([(44, 44), (62, 96), (82, 96)], fill=(136, 78, 32))
    # Right medium pyramid
    d.polygon([(86, 96), (118, 56), (132, 96)], fill=(198, 130, 48))
    d.polygon([(118, 56), (132, 96), (148, 96)], fill=(118, 66, 26))
    # Small foreground pyramid
    d.polygon([(126, 98), (146, 74), (159, 98)], fill=(166, 98, 38))
    # Golden dunes waves
    for x in range(W):
        dy = int(96 + math.sin(x * 0.05) * 4)
        d.line([x, dy, x, H], fill=(154, 88, 34))
        d.line([x, dy, x, dy + 2], fill=(236, 168, 68))
    draw_soft_vignette(img, 0.28)
    return img


# 5. NIGERIA — Ankara Geometric Textile Art & West African Sun (Emerald, Warm Gold, Terracotta)
def render_nigeria():
    img = Image.new("RGB", (W, H))
    vertical_gradient(img, [
        (0.0, (10, 74, 46)),
        (0.5, (16, 108, 64)),
        (1.0, (12, 58, 36)),
    ])
    d = ImageDraw.Draw(img)
    # Rich Ankara geometric diamond & chevron patterns along top, bottom & sides
    for x in range(-8, W + 16, 16):
        # Top zig-zag gold/terracotta border
        d.polygon([(x, 0), (x + 8, 14), (x + 16, 0)], fill=(216, 104, 36))
        d.polygon([(x + 3, 0), (x + 8, 9), (x + 13, 0)], fill=(246, 198, 58))
        # Bottom geometric frieze
        d.polygon([(x, H), (x + 8, H - 18), (x + 16, H)], fill=(186, 62, 34))
        d.polygon([(x + 4, H), (x + 8, H - 10), (x + 12, H)], fill=(246, 198, 58))
    # Stylized West African radial sun medallions on left & right flanks
    for cx, cy in [(22, 58), (138, 46)]:
        d.ellipse([cx - 18, cy - 18, cx + 18, cy + 18], fill=(198, 76, 32), outline=(248, 206, 72), width=2)
        d.ellipse([cx - 10, cy - 10, cx + 10, cy + 10], fill=(248, 206, 72), outline=(14, 78, 46), width=2)
        for a in range(0, 360, 45):
            rad = math.radians(a)
            d.line([cx + math.cos(rad) * 11, cy + math.sin(rad) * 11,
                    cx + math.cos(rad) * 18, cy + math.sin(rad) * 18], fill=(255, 232, 130), width=2)
    # Subtle woven dots in background
    for y in range(22, H - 22, 12):
        for x in range(8, W, 14):
            d.ellipse([x, y, x + 2, y + 2], fill=(38, 146, 88))
    draw_soft_vignette(img, 0.34)
    return img


# 6. INDIA — Taj Mahal + Holi Mandala Festival (Saffron Orange, Magenta Pink, Warm Gold)
def render_india():
    img = Image.new("RGB", (W, H))
    vertical_gradient(img, [
        (0.0, (92, 22, 78)),
        (0.38, (186, 48, 96)),
        (0.70, (238, 136, 48)),
        (0.86, (248, 196, 84)),
        (1.0, (44, 24, 58)),
    ])
    d = ImageDraw.Draw(img)
    # Decorative Mandala arc behind horizon
    cx, cy = 78, 76
    for r, col in [(52, (255, 196, 98)), (40, (255, 132, 172)), (28, (255, 226, 132))]:
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=col, width=1)
    for a in range(0, 360, 20):
        rad = math.radians(a)
        d.line([cx + math.cos(rad) * 28, cy + math.sin(rad) * 28,
                cx + math.cos(rad) * 52, cy + math.sin(rad) * 52], fill=(255, 186, 118), width=1)
    # Taj Mahal silhouette + minarets on left/right
    d.rectangle([16, 78, 136, 102], fill=(246, 234, 220))
    d.ellipse([54, 46, 98, 86], fill=(250, 240, 228))  # Main dome
    d.polygon([(74, 47), (76, 36), (78, 47)], fill=(250, 212, 92))
    for mx in (18, 34, 116, 132):
        d.rectangle([mx, 56, mx + 5, 102], fill=(236, 218, 206))
        d.ellipse([mx - 1, 51, mx + 6, 58], fill=(248, 236, 224))
    # Reflecting pool at bottom
    d.rectangle([0, 102, W, H], fill=(74, 34, 72))
    d.polygon([(62, 102), (90, 102), (104, H), (48, H)], fill=(216, 112, 94))
    draw_soft_vignette(img, 0.30)
    return img


# 7. JAPAN — Mt. Fuji + Red Torii Gate + Falling Sakura (Indigo Twilight, Crimson, Blossom Pink)
def render_japan():
    img = Image.new("RGB", (W, H))
    vertical_gradient(img, [
        (0.0, (18, 24, 58)),
        (0.40, (54, 42, 92)),
        (0.72, (168, 76, 116)),
        (0.88, (238, 156, 168)),
        (1.0, (28, 30, 56)),
    ])
    d = ImageDraw.Draw(img)
    # Soft crimson sun disc
    d.ellipse([96, 24, 126, 54], fill=(232, 68, 76))
    # Mt. Fuji silhouette with snow cap
    d.polygon([(12, 102), (66, 48), (88, 48), (144, 102)], fill=(44, 50, 88))
    d.polygon([(52, 62), (66, 48), (88, 48), (102, 62), (90, 58), (77, 64), (64, 58)], fill=(246, 244, 252))
    # Iconic Red Torii Gate on left shore
    tx = 24
    d.rectangle([tx - 12, 70, tx + 12, 74], fill=(208, 34, 38))
    d.rectangle([tx - 10, 77, tx + 10, 80], fill=(208, 34, 38))
    d.rectangle([tx - 8, 73, tx - 5, 104], fill=(192, 28, 34))
    d.rectangle([tx + 5, 73, tx + 8, 104], fill=(192, 28, 34))
    # Lake & drifting sakura petals
    d.rectangle([0, 102, W, H], fill=(32, 38, 76))
    for px, py in [(12,18),(38,26),(58,14),(84,32),(134,20),(148,42),(18,50),(112,62),(140,78)]:
        d.ellipse([px, py, px + 3, py + 2], fill=(255, 192, 212))
    draw_soft_vignette(img, 0.28)
    return img


# 8. THAILAND — Golden Wat Arun Pagoda + Yi Peng Sky Lanterns (Royal Violet Night, Gold, Amber)
def render_thailand():
    img = Image.new("RGB", (W, H))
    vertical_gradient(img, [
        (0.0, (16, 14, 52)),
        (0.45, (42, 26, 86)),
        (0.78, (112, 54, 88)),
        (1.0, (24, 18, 48)),
    ])
    d = ImageDraw.Draw(img)
    # Floating Yi Peng golden sky lanterns
    lanterns = [(18,22,4),(42,14,3),(68,26,4),(96,16,3),(128,24,4),(144,44,3),(28,46,3),(112,40,3)]
    for lx, ly, lr in lanterns:
        d.ellipse([lx - lr - 2, ly - lr - 2, lx + lr + 2, ly + lr + 2], fill=(142, 74, 48))
        d.rounded_rectangle([lx - lr, ly - lr - 1, lx + lr, ly + lr], radius=2, fill=(255, 206, 78))
    # Golden Thai Temple Prang (Wat Arun) silhouette on left & right
    for cx, base_y, sc in [(28, 104, 1.0), (132, 104, 0.85)]:
        for step in range(6):
            w = int((18 - step * 2.4) * sc)
            y0 = base_y - int((step + 1) * 8 * sc)
            y1 = base_y - int(step * 8 * sc)
            d.rectangle([cx - w, y0, cx + w, y1], fill=(228, 168, 44), outline=(146, 92, 20))
        d.polygon([(cx - 4, base_y - int(48 * sc)), (cx, base_y - int(66 * sc)), (cx + 4, base_y - int(48 * sc))],
                  fill=(255, 224, 96))
    # Chao Phraya river reflection
    d.rectangle([0, 104, W, H], fill=(26, 22, 60))
    for ry in range(107, H, 4):
        d.line([16, ry, 42, ry], fill=(232, 168, 52), width=1)
        d.line([120, ry, 144, ry], fill=(232, 168, 52), width=1)
    draw_soft_vignette(img, 0.24)
    return img


# 9. FIJI — South Pacific Coral Lagoon + Palm Trees (Turquoise, Coral Sunset, Sun Gold)
def render_fiji():
    img = Image.new("RGB", (W, H))
    vertical_gradient(img, [
        (0.0, (14, 98, 148)),
        (0.36, (32, 172, 186)),
        (0.58, (252, 168, 118)),
        (0.68, (24, 168, 162)),
        (0.88, (12, 112, 134)),
        (1.0, (218, 178, 116)),
    ])
    d = ImageDraw.Draw(img)
    # Warm tropical sun over lagoon horizon
    d.ellipse([104, 48, 132, 76], fill=(255, 232, 128))
    # Lagoon sparkles
    for wx, wy in [(22,92),(48,98),(84,90),(114,94),(138,100),(66,106)]:
        d.line([wx, wy, wx + 12, wy], fill=(168, 246, 236), width=1)
    # Sandy island arcs left & right
    d.ellipse([-24, 106, 68, 142], fill=(232, 188, 118))
    d.ellipse([108, 108, 188, 144], fill=(224, 178, 108))
    # Curved Palm Tree on left
    d.line([(16, 114), (22, 82), (32, 54)], fill=(78, 48, 28), width=4)
    for ang in (-150, -110, -50, -10, 25):
        rad = math.radians(ang)
        d.line([(32, 54), (32 + math.cos(rad) * 20, 54 + math.sin(rad) * 14)], fill=(20, 126, 68), width=3)
    # Coral reef accent flowers at bottom-right
    d.ellipse([126, 112, 136, 122], fill=(246, 108, 98))
    d.ellipse([136, 115, 144, 123], fill=(255, 162, 102))
    draw_soft_vignette(img, 0.30)
    return img


RENDERERS = {
    1: render_usa,
    2: render_brazil,
    3: render_russia,
    4: render_egypt,
    5: render_nigeria,
    6: render_india,
    7: render_japan,
    8: render_thailand,
    9: render_fiji,
}


def write_vbg_binary(img: Image.Image, out_path: pathlib.Path, continent: str, lat: float, lon: float, name: str):
    """
    Write 40,976-byte ESP32-S3 native binary background (.vbg):
      [0..3]  : Magic 'VBG1'
      [4]     : uint8 continentId (0..5)
      [5..6]  : int16 lat_x10 (little-endian)
      [7..8]  : int16 lon_x10 (little-endian)
      [9..15] : char[7] ASCII short name (null-padded)
      [16..40975]: 160x128 RGB565 uint16 little-endian pixels (zero decode needed on ESP32-S3!)
    """
    cid = CONTINENT_ID.get(continent, 4)
    lat10 = int(round(lat * 10.0))
    lon10 = int(round(lon * 10.0))
    short_name = name.encode("ascii", errors="ignore")[:10].ljust(11, b"\x00")
    header = struct.pack("<4sBhh11s", b"VBG1", cid, lat10, lon10, short_name)
    assert len(header) == 20

    rgb = img.convert("RGB")
    px = rgb.load()
    buf = bytearray(header)
    for y in range(H):
        for x in range(W):
            r, g, b = px[x, y]
            c565 = ((r & 0xF8) << 8) | ((g & 0xFC) << 3) | (b >> 3)
            buf.append(c565 & 0xFF)
            buf.append((c565 >> 8) & 0xFF)
    out_path.write_bytes(buf)


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    thumbs = []
    for num, name, continent, lat, lon in COUNTRIES:
        img = RENDERERS[num]()
        meta = PngImagePlugin.PngInfo()
        meta_str = f"continent={continent};lat={lat:.1f};lon={lon:.1f};name={name}"
        meta.add_text("ESP_PET_META", meta_str)
        out_path = OUT_DIR / f"{num}.png"
        img.save(out_path, format="PNG", pnginfo=meta, optimize=True)

        vbg_path = OUT_DIR / f"{num}.vbg"
        write_vbg_binary(img, vbg_path, continent, lat, lon, name)

        thumbs.append((num, name, continent, img))
        print(f"Saved {out_path.name} ({out_path.stat().st_size} B) + {vbg_path.name} ({vbg_path.stat().st_size} B) | {meta_str}")

    # Save 3x3 contact preview sheet in scratch/ or current folder? Put in backgrounds/preview_9_countries.png?
    # Better: put preview sheet in scratch so backgrounds/ ONLY contains pure numbered 1.png..9.png!
    sheet = Image.new("RGB", (W * 3 + 40, H * 3 + 80), "#111111")
    sd = ImageDraw.Draw(sheet)
    for idx, (num, name, continent, im) in enumerate(thumbs):
        r, c = divmod(idx, 3)
        x = 10 + c * (W + 10)
        y = 10 + r * (H + 24)
        sheet.paste(im, (x, y))
        sd.text((x + 4, y + H + 4), f"{num}. {name} ({continent})", fill="#ffffff")
    preview_path = pathlib.Path(r"C:\Users\ADMIN\.gemini\antigravity-cli\brain\a1988541-ce71-41a7-a280-eac942ecf31b\scratch\bg_preview_9.png")
    preview_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(preview_path)
    print(f"Saved visual contact sheet: {preview_path}")


if __name__ == "__main__":
    main()
