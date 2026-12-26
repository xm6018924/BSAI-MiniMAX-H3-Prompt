#!/usr/bin/env python3
"""Render the 10 official VFX preview cards for the BSAI-MiniMAX-H3-Prompt plugin.

Cards follow the existing transition-card convention: 512x512, deep-navy gradient,
faint white grid, gold inset frame, NO. number top-left, centered CN/EN title with an
accent tag, category label bottom-left, and the round BSAI logo bottom-right.

Output: web/previews/vfx_official_<id>.png
The BSAI round badge is composited into each card (embedded, no runtime asset path).
"""

import io
import json
import os
import sys

from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PREV_DIR = os.path.join(ROOT, "web", "previews")
BACKEND = os.path.join(ROOT, "templates", "prompt_templates.json")
WEB = os.path.join(ROOT, "web", "templates_data.json")

SIZE = 512

_WINDIR = os.environ.get("WINDIR", os.path.join(os.sep, "Windows"))
_FONT_CANDIDATES = {
    "bold": [os.path.join(_WINDIR, "Fonts", "msyhbd.ttc"),
             os.path.join(_WINDIR, "Fonts", "simhei.ttf")],
    "reg": [os.path.join(_WINDIR, "Fonts", "msyh.ttc"),
            os.path.join(_WINDIR, "Fonts", "simhei.ttf")],
}
_FONT_CACHE = {}


def _font_path(kind):
    for p in _FONT_CANDIDATES[kind]:
        if os.path.exists(p):
            return p
    return None


def font(kind, size):
    path = _FONT_CACHE.setdefault(kind, _font_path(kind))
    if path:
        return ImageFont.truetype(path, size)
    return ImageFont.load_default()
GOLD = (212, 168, 67)
NAVY_TOP = (10, 13, 35)
NAVY_BOT = (13, 31, 50)
WHITE = (245, 248, 255)
SUB = (201, 210, 230)

# id, NO., CN title, EN subtitle, tag, accent RGB
EFFECTS = [
    ("vfx_official_explosion",   "NO.001", "爆炸",       "Explosion",        "·官方特效·", (255, 90, 42)),
    ("vfx_official_bloom",       "NO.002", "花开绽放",   "Bloom Blossom",    "·官方特效·", (255, 127, 176)),
    ("vfx_official_bullet_time", "NO.003", "子弹时间",   "Bullet Time",      "·官方特效·", (79, 214, 255)),
    ("vfx_official_dark_magic",  "NO.004", "暗黑魔法",   "Dark Magic",       "·官方特效·", (139, 92, 255)),
    ("vfx_official_flame_breath","NO.005", "火焰吐息",   "Flame Breath",     "·官方特效·", (255, 138, 30)),
    ("vfx_official_four_seasons", "NO.006", "四季更替",   "Four Seasons",     "·官方特效·", (126, 217, 87)),
    ("vfx_official_kiss_orbit", "NO.007", "亲吻环绕",   "Kiss Orbit",       "·官方特效·", (255, 111, 174)),
    ("vfx_official_spiral_rise", "NO.008", "螺旋上升",   "Spiral Ascension", "·官方特效·", (255, 210, 74)),
    ("vfx_official_storm_magic", "NO.009", "风暴魔法",   "Storm Magic",      "·官方特效·", (91, 140, 255)),
    ("vfx_official_truman_world","NO.010", "楚门的世界", "Truman Show World","·官方特效·", (242, 193, 78)),
]


def find_logo():
    nodes = os.path.dirname(ROOT)
    candidates = [
        os.path.join(nodes, "BSAI-LLM-Strata", "web", "bsai-logo.png"),
        os.path.join(nodes, "BSAI-Qwen-Prompt-Enhancer", "web", "logo.png"),
    ]
    for c in candidates:
        if os.path.exists(c):
            return c
    return None


def vgradient(size, top, bot):
    img = Image.new("RGB", (1, size), top)
    px = img.load()
    for y in range(size):
        t = y / (size - 1)
        px[0, y] = tuple(int(top[i] + (bot[i] - top[i]) * t) for i in range(3))
    return img.resize((size, size))


def center_text(draw, cx, y, text, fnt, fill):
    bb = draw.textbbox((0, 0), text, font=fnt)
    w = bb[2] - bb[0]
    draw.text((cx - w / 2 - bb[0], y), text, font=fnt, fill=fill)
    return bb[3] - bb[1]


def render(eid, no, cn, en, tag, accent, logo):
    img = vgradient(SIZE, NAVY_TOP, NAVY_BOT)
    d = ImageDraw.Draw(img, "RGBA")

    # accent radial glow behind the title
    glow = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse((96, 120, 416, 360), fill=accent + (34,))
    glow = glow.filter(ImageFilter.GaussianBlur(48))
    img.paste(Image.alpha_composite(img.convert("RGBA"), glow).convert("RGB"), (0, 0))
    d = ImageDraw.Draw(img, "RGBA")

    # faint grid
    step = 64
    for x in range(step, SIZE, step):
        d.line([(x, 16), (x, SIZE - 16)], fill=(255, 255, 255, 14), width=1)
    for y in range(step, SIZE, step):
        d.line([(16, y), (SIZE - 16, y)], fill=(255, 255, 255, 14), width=1)

    # gold inset frame
    d.rectangle([16, 16, SIZE - 16, SIZE - 16], outline=GOLD + (255,), width=2)

    # NO. top-left
    d.text((40, 34), no, font=font("bold", 30), fill=GOLD)

    # centered title block
    f_cn = font("bold", 54)
    f_en = font("reg", 24)
    f_tag = font("reg", 22)
    center_text(d, SIZE / 2, 196, cn, f_cn, WHITE)
    center_text(d, SIZE / 2, 282, en, f_en, SUB)
    center_text(d, SIZE / 2, 330, tag, f_tag, accent)

    # bottom-left category label
    d.text((36, 466), "BSAI·官方特效", font=font("bold", 22), fill=GOLD)

    # BSAI round logo bottom-right
    if logo:
        lg = Image.open(logo).convert("RGBA")
        ls = 104
        lg = lg.resize((ls, ls), Image.LANCZOS)
        img.paste(lg, (SIZE - 20 - ls, SIZE - 20 - ls), lg)

    out = os.path.join(PREV_DIR, eid + ".png")
    img.save(out, "PNG")
    return out


def sync_preview_fields():
    """Point the JSON preview field at the rendered .png for the new category."""
    for path in (BACKEND, WEB):
        with io.open(path, encoding="utf-8") as f:
            data = json.load(f)
        changed = False
        for cat in data.get("categories", []):
            if cat.get("id") != "vfx_official":
                continue
            for sub in cat.get("subcategories", []):
                for tpl in sub.get("templates", []):
                    if tpl.get("id", "").startswith("vfx_official_"):
                        tpl["preview"] = tpl["id"] + ".png"
                        changed = True
        if changed:
            with io.open(path, "w", encoding="utf-8", newline="\n") as f:
                json.dump(data, f, ensure_ascii=False, indent=1 if path == BACKEND else 2)
                f.write("\n")


def main():
    os.makedirs(PREV_DIR, exist_ok=True)
    logo = find_logo()
    print("logo:", logo if logo else "NOT FOUND")
    for eid, no, cn, en, tag, accent in EFFECTS:
        out = render(eid, no, cn, en, tag, accent, logo)
        print("rendered:", os.path.basename(out))
    sync_preview_fields()
    print("preview fields synced to .png")


if __name__ == "__main__":
    main()
