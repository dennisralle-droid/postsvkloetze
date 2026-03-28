"""
Bild-Compositor für Instagram-Posts
Post SV Klötze - Tischtennis
10 Design-Templates für maximale Social-Media-Wirkung
"""

import os
import math
import random
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageFile, ImageEnhance
from config import OUTPUT_DIR, LOGO_PATH, TEAMS_PHOTOS_DIR

ImageFile.LOAD_TRUNCATED_IMAGES = True

W, H = 1080, 1080

FONT_BOLD = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    "C:/Windows/Fonts/arialbd.ttf",
]
FONT_REG = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    "C:/Windows/Fonts/arial.ttf",
]


def font(size, bold=True):
    for p in (FONT_BOLD if bold else FONT_REG):
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except:
                pass
    return ImageFont.load_default()


def load_logo(size=(160, 160)):
    p = os.path.join(os.path.dirname(__file__), LOGO_PATH)
    if os.path.exists(p):
        try:
            img = Image.open(p).convert("RGBA")
            img.thumbnail(size, Image.LANCZOS)
            return img
        except:
            pass
    return None


def load_team_photo(team_name):
    d = os.path.join(os.path.dirname(__file__), TEAMS_PHOTOS_DIR)
    if not os.path.exists(d):
        return None

    files = [f for f in os.listdir(d)
             if f.lower().endswith((".jpg", ".jpeg", ".png", ".webp"))]
    if not files:
        return None

    # Suchbegriffe aus Teamnamen ableiten
    name_lower = team_name.lower()
    # Zahlen/Buchstaben für Mannschaftsnummer extrahieren
    suffixes = []
    for part in ["iv", "iii", "ii", "i", "4", "3", "2", "1"]:
        if name_lower.endswith(" " + part):
            suffixes.append(part)

    def score(fname):
        fn = os.path.splitext(fname)[0].lower().replace(" ", "_").replace("-", "_")
        s = 0
        if "post" in fn: s += 1
        if "kl" in fn or "klötze" in fn or "kloetze" in fn: s += 2
        for suf in suffixes:
            if fn.endswith("_" + suf) or fn.endswith(suf): s += 3
        if not suffixes and not any(x in fn for x in ["_ii", "_iii", "_iv", "_2", "_3", "_4"]): s += 2
        return s

    best = max(files, key=score)
    try:
        img = Image.open(os.path.join(d, best))
        img.load()
        return img.convert("RGBA")
    except:
        return None


def apply_format(img: Image.Image, fmt: str = "square") -> Image.Image:
    """
    fmt='square'  → 1080×1080 (unverändert)
    fmt='portrait' → 1080×1350 (4:5) mit verschwommenem Hintergrund oben/unten
    """
    if fmt != "portrait":
        return img

    W_out, H_out = 1080, 1350
    pad = (H_out - H) // 2  # 135px oben und unten

    # Hintergrund: Bild stark vergrößert + verblurt + abgedunkelt
    bg = img.copy().convert("RGB")
    bg = bg.resize((W_out, H_out), Image.LANCZOS)
    bg = bg.filter(ImageFilter.GaussianBlur(radius=40))
    # Abdunkeln
    overlay = Image.new("RGBA", (W_out, H_out), (0, 0, 0, 140))
    bg = bg.convert("RGBA")
    bg = Image.alpha_composite(bg, overlay)

    # Original mittig einfügen
    bg.paste(img.convert("RGBA"), (0, pad), img.convert("RGBA"))
    return bg.convert("RGB")


def team_suffix(team_name):
    """Gibt den Mannschaftszusatz zurück (z.B. 'II', 'III', 'IV') ohne Vereinsnamen."""
    s = team_name.upper()
    for rem in ["POST SV KLÖTZE", "POST KLÖTZE", "POST SV"]:
        s = s.replace(rem, "")
    return s.strip()


def wrap(text, fnt, max_w, draw):
    words = text.split()
    lines, cur = [], []
    for w in words:
        test = " ".join(cur + [w])
        bb = draw.textbbox((0, 0), test, font=fnt)
        if bb[2] - bb[0] <= max_w:
            cur.append(w)
        else:
            if cur:
                lines.append(" ".join(cur))
            cur = [w]
    if cur:
        lines.append(" ".join(cur))
    return lines


def paste_logo(img, logo, x, y):
    import image_composer as _self
    if not getattr(_self, "_SHOW_LOGO", True):
        return
    if logo:
        if logo.mode == "RGBA":
            img.paste(logo, (x, y), logo)
        else:
            img.paste(logo, (x, y))


def load_opponent_logo(size=(80, 80)):
    """Lädt das Gegner-Logo falls vorhanden."""
    import image_composer as _self
    p = getattr(_self, "_OPPONENT_LOGO", None)
    if p and os.path.exists(p):
        try:
            img = Image.open(p).convert("RGBA")
            img.thumbnail(size, Image.LANCZOS)
            return img
        except:
            pass
    return None


def gradient(img, c1, c2, direction="vertical"):
    draw = ImageDraw.Draw(img)
    for i in range(H if direction == "vertical" else W):
        t = i / (H if direction == "vertical" else W)
        r = int(c1[0] + (c2[0] - c1[0]) * t)
        g = int(c1[1] + (c2[1] - c1[1]) * t)
        b = int(c1[2] + (c2[2] - c1[2]) * t)
        if direction == "vertical":
            draw.line([(0, i), (W, i)], fill=(r, g, b))
        else:
            draw.line([(i, 0), (i, H)], fill=(r, g, b))


def draw_home_away_badge(draw, is_home, x, y, style="pill"):
    """Zeichnet Heimspiel/Auswärtsspiel als elegantes Badge."""
    label = "HEIMSPIEL" if is_home else "AUSWÄRTSSPIEL"
    color = (0, 180, 80) if is_home else (200, 80, 20)
    f = font(18, bold=True)
    bb = draw.textbbox((0, 0), label, font=f)
    tw = bb[2] - bb[0]
    pad = 14
    rw, rh = tw + pad * 2, 32
    draw.rounded_rectangle([x, y, x + rw, y + rh], radius=8, fill=color)
    draw.text((x + pad, y + rh // 2), label, fill=(255, 255, 255), font=f, anchor="lm")
    return rw


def draw_watermark_badge(draw, is_home, img_alpha=40):
    """Großes diagonales Wasserzeichen."""
    label = "HEIMSPIEL" if is_home else "AUSWÄRTSSPIEL"
    f = font(90, bold=True)
    # Semi-transparentes Overlay
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    color = (0, 200, 80, img_alpha) if is_home else (220, 100, 20, img_alpha)
    od.text((W // 2, H - 120), label, fill=color, font=f, anchor="mm")
    return overlay


def result_badge_text(is_win, result, is_upcoming):
    no_result = not result or result in ("vs.", "vs", "")
    if is_upcoming or no_result:
        return "⚡ SPIELVORSCHAU", "upcoming"
    if is_win is True:
        return "🏆 SIEG!", "win"
    if is_win is False:
        return "💪 GUT GEKÄMPFT!", "loss"
    return "🤝 UNENTSCHIEDEN", "draw"


def accent_for_result(is_win, is_upcoming, result):
    _, kind = result_badge_text(is_win, result, is_upcoming)
    return {
        "win":       (20, 160, 60),
        "loss":      (190, 20, 50),
        "draw":      (160, 130, 0),
        "upcoming":  (0, 70, 180),
    }[kind]


def save(img, filename):
    out = os.path.join(os.path.dirname(__file__), OUTPUT_DIR)
    os.makedirs(out, exist_ok=True)
    path = os.path.join(out, filename)
    img.convert("RGB").save(path, "PNG", quality=95)
    return path


def add_photo_bg(img, team_name, opacity=0.35):
    """Teamfoto als Hintergrund einfügen."""
    import image_composer as _self
    if not getattr(_self, "_SHOW_TEAM_PHOTO", True):
        return
    photo = load_team_photo(team_name)
    if not photo:
        return
    ph = photo.convert("RGB")
    ph_big = ph.copy()
    # Auf Bildgröße skalieren (crop-fill)
    ratio = max(W / ph_big.width, H / ph_big.height)
    nw = int(ph_big.width * ratio)
    nh = int(ph_big.height * ratio)
    ph_big = ph_big.resize((nw, nh), Image.LANCZOS)
    px = (nw - W) // 2
    py = (nh - H) // 2
    ph_big = ph_big.crop((px, py, px + W, py + H))
    # Abdunkeln
    enhancer = ImageEnhance.Brightness(ph_big)
    ph_big = enhancer.enhance(opacity)
    img.paste(ph_big, (0, 0))


# ═══════════════════════════════════════════════════════════
# 10 DESIGNS
# ═══════════════════════════════════════════════════════════

def _common_post_text(draw, post_text, y_start, max_w=980, color=(220, 220, 220), size=26):
    """Textteil für alle Designs."""
    clean = post_text.split("#")[0].strip()
    f = font(size, bold=False)
    lines = wrap(clean, f, max_w, draw)
    for i, line in enumerate(lines[:4]):
        draw.text((W // 2, y_start + i * (size + 10)), line,
                  fill=color, font=f, anchor="mm")
    return y_start + len(lines[:4]) * (size + 10)


def _hashtags(draw, post_text, y, color=(150, 180, 255), size=20):
    tags = [t.strip().lstrip("#") for t in post_text.split("#")[1:6]]
    tag_str = "  ".join(f"#{t}" for t in tags if t)
    if not tag_str:
        tag_str = "#PostSVKlötze  #Tischtennis  #TTVSA"
    draw.text((W // 2, y), tag_str[:90], fill=color, font=font(size, bold=False), anchor="mm")


# ─── DESIGN 1: DARK NEON ───────────────────────────────────
def design_dark_neon(team_name, home_team, away_team, result,
                      post_text, match_date="", is_win=None,
                      is_upcoming=False, is_home=None, output_filename="post.png"):
    img = Image.new("RGB", (W, H), (8, 8, 22))
    draw = ImageDraw.Draw(img)
    add_photo_bg(img, team_name, opacity=0.33)
    draw = ImageDraw.Draw(img)

    accent = accent_for_result(is_win, is_upcoming, result)
    neon = tuple(min(255, c + 120) for c in accent)

    # Glüh-Linie oben
    for i in range(6):
        alpha = 255 - i * 35
        c = tuple(int(x * alpha / 255) for x in neon)
        draw.line([(0, i), (W, i)], fill=c)

    # Logo + Name
    logo = load_logo((110, 110))
    paste_logo(img, logo, 35, 30)
    draw.text((165, 55), "POST SV KLÖTZE", fill=(255, 255, 255), font=font(34))
    suffix = team_suffix(team_name)
    if suffix:
        draw.text((165, 98), suffix, fill=neon, font=font(26))

    # Datum + Heimspiel-Badge
    if match_date:
        draw.text((W - 20, 50), match_date, fill=(160, 160, 160),
                  font=font(24, bold=False), anchor="rm")
    if is_home is not None:
        draw_home_away_badge(draw, is_home, W - 200, 85)

    # Mittelteil
    cy = 500
    badge_txt, _ = result_badge_text(is_win, result, is_upcoming)

    if is_upcoming or not result or result in ("vs.", "vs"):
        draw.text((W // 2, cy - 90), badge_txt, fill=neon, font=font(44), anchor="mm")
        draw.text((W // 2, cy - 10), "VS", fill=(255, 255, 255), font=font(100), anchor="mm")
        hs = (home_team[:24] + "…") if len(home_team) > 24 else home_team
        as_ = (away_team[:24] + "…") if len(away_team) > 24 else away_team
        draw.text((W // 2 - 30, cy + 80), hs, fill=(200, 200, 200),
                  font=font(26, bold=False), anchor="rm")
        draw.text((W // 2 + 30, cy + 80), as_, fill=(200, 200, 200),
                  font=font(26, bold=False), anchor="lm")
    else:
        draw.text((W // 2, cy - 90), badge_txt, fill=neon, font=font(44), anchor="mm")
        draw.text((W // 2, cy + 10), result, fill=(255, 255, 255),
                  font=font(130), anchor="mm")
        hs = (home_team[:20] + "…") if len(home_team) > 20 else home_team
        as_ = (away_team[:20] + "…") if len(away_team) > 20 else away_team
        draw.text((W // 2 - 20, cy + 110), hs,
                  fill=(160, 160, 160), font=font(24, bold=False), anchor="rm")
        draw.text((W // 2 + 20, cy + 110), as_,
                  fill=(160, 160, 160), font=font(24, bold=False), anchor="lm")

    # Trennlinie
    draw.line([(50, 640), (W - 50, 640)], fill=neon, width=2)
    _common_post_text(draw, post_text, 660, color=(200, 200, 200))
    _hashtags(draw, post_text, H - 30, color=neon)
    return save(img, output_filename)


# ─── DESIGN 2: VIBRANT GRADIENT ────────────────────────────
def design_vibrant(team_name, home_team, away_team, result,
                   post_text, match_date="", is_win=None,
                   is_upcoming=False, is_home=None, output_filename="post.png"):
    img = Image.new("RGB", (W, H))
    accent = accent_for_result(is_win, is_upcoming, result)
    dark = tuple(max(0, c - 80) for c in accent)
    gradient(img, dark, accent)
    draw = ImageDraw.Draw(img)
    add_photo_bg(img, team_name, opacity=0.26)
    draw = ImageDraw.Draw(img)

    # Weißes Panel unten
    panel_y = 310
    panel = Image.new("RGBA", (W - 60, H - panel_y - 30), (255, 255, 255, 235))
    img.paste(panel, (30, panel_y), panel)
    draw = ImageDraw.Draw(img)

    logo = load_logo((130, 130))
    paste_logo(img, logo, (W - 130) // 2, 20)
    draw.text((W // 2, 180), "POST SV KLÖTZE", fill=(255, 255, 255),
              font=font(38), anchor="mm")
    suffix = team_suffix(team_name)
    if suffix:
        draw.text((W // 2, 225), suffix, fill=(255, 240, 180), font=font(26), anchor="mm")
    if match_date:
        draw.text((W // 2, 268), f"📅  {match_date}", fill=(220, 240, 255),
                  font=font(24, bold=False), anchor="mm")

    badge_txt, _ = result_badge_text(is_win, result, is_upcoming)
    draw.text((W // 2, panel_y + 50), badge_txt, fill=accent, font=font(44), anchor="mm")

    if is_upcoming or not result or result in ("vs.", "vs"):
        draw.text((W // 2, panel_y + 140), "VS", fill=(30, 30, 30), font=font(90), anchor="mm")
        hs = (home_team[:26] + "…") if len(home_team) > 26 else home_team
        as_ = (away_team[:26] + "…") if len(away_team) > 26 else away_team
        draw.text((W // 2, panel_y + 215), hs, fill=(60, 60, 60),
                  font=font(28, bold=False), anchor="mm")
        draw.text((W // 2, panel_y + 255), as_, fill=(60, 60, 60),
                  font=font(28, bold=False), anchor="mm")
    else:
        draw.text((W // 2, panel_y + 155), result, fill=(20, 20, 20),
                  font=font(110), anchor="mm")
        hs = (home_team[:22] + "…") if len(home_team) > 22 else home_team
        as_ = (away_team[:22] + "…") if len(away_team) > 22 else away_team
        draw.text((W // 2 - 20, panel_y + 245), hs, fill=(80, 80, 80),
                  font=font(26, bold=False), anchor="rm")
        draw.text((W // 2 + 20, panel_y + 245), as_, fill=(80, 80, 80),
                  font=font(26, bold=False), anchor="lm")

    if is_home is not None:
        draw_home_away_badge(draw, is_home, 50, panel_y + 10)

    draw.line([(80, panel_y + 290), (W - 80, panel_y + 290)], fill=(220, 220, 220), width=1)
    _common_post_text(draw, post_text, panel_y + 310, color=(60, 60, 60), size=25)
    _hashtags(draw, post_text, H - 25, color=(255, 255, 255))
    return save(img, output_filename)


# ─── DESIGN 3: BOLD GRAPHIC ────────────────────────────────
def design_bold(team_name, home_team, away_team, result,
                post_text, match_date="", is_win=None,
                is_upcoming=False, is_home=None, output_filename="post.png"):
    img = Image.new("RGB", (W, H), (240, 240, 240))
    draw = ImageDraw.Draw(img)
    accent = accent_for_result(is_win, is_upcoming, result)

    block_h = int(H * 0.40)
    for y in range(block_h):
        t = y / block_h
        r = max(0, int(accent[0] * (1 - t * 0.25)))
        g = max(0, int(accent[1] * (1 - t * 0.25)))
        b = max(0, int(accent[2] * (1 - t * 0.25)))
        draw.line([(0, y), (W, y)], fill=(r, g, b))

    add_photo_bg(img, team_name, opacity=0.35)
    draw = ImageDraw.Draw(img)
    for y in range(block_h):
        for x in range(W):
            pass

    # Gelber Keil
    draw.polygon([(0, block_h - 50), (W, block_h - 100), (W, block_h), (0, block_h)],
                 fill=(255, 210, 0))

    logo = load_logo((105, 105))
    paste_logo(img, logo, 35, 25)
    draw.text((160, 50), "POST SV KLÖTZE", fill=(255, 255, 255), font=font(34))
    suffix = team_suffix(team_name)
    if suffix:
        draw.text((160, 93), suffix, fill=(255, 230, 100), font=font(26))
    if match_date:
        draw.text((W - 25, 55), match_date, fill=(210, 230, 255),
                  font=font(24, bold=False), anchor="rm")
    if is_home is not None:
        draw_home_away_badge(draw, is_home, W - 210, 92)

    mid = block_h + 55
    badge_txt, _ = result_badge_text(is_win, result, is_upcoming)
    draw.text((W // 2, mid), badge_txt, fill=accent, font=font(42), anchor="mm")

    if is_upcoming or not result or result in ("vs.", "vs"):
        draw.text((W // 2, mid + 90), "VS", fill=(255, 210, 0), font=font(80), anchor="mm")
        hs = (home_team[:22] + "…") if len(home_team) > 22 else home_team
        as_ = (away_team[:22] + "…") if len(away_team) > 22 else away_team
        draw.text((80, mid + 90), hs, fill=(30, 30, 30), font=font(28))
        draw.text((W - 80, mid + 90), as_, fill=(30, 30, 30), font=font(28), anchor="ra")
    else:
        draw.text((W // 2, mid + 100), result, fill=accent, font=font(130), anchor="mm")
        hs = (home_team[:22] + "…") if len(home_team) > 22 else home_team
        as_ = (away_team[:22] + "…") if len(away_team) > 22 else away_team
        draw.text((55, mid + 195), hs, fill=(50, 50, 50), font=font(24, bold=False))
        draw.text((W - 55, mid + 195), as_, fill=(50, 50, 50),
                  font=font(24, bold=False), anchor="ra")

    draw.line([(50, mid + 240), (W - 50, mid + 240)], fill=(190, 190, 190), width=2)
    _common_post_text(draw, post_text, mid + 260, color=(50, 50, 50), size=25)

    for y in range(H - 55, H):
        draw.line([(0, y), (W, y)], fill=accent)
    _hashtags(draw, post_text, H - 28, color=(255, 255, 255), size=21)
    return save(img, output_filename)


# ─── DESIGN 4: SUNSET ──────────────────────────────────────
def design_sunset(team_name, home_team, away_team, result,
                  post_text, match_date="", is_win=None,
                  is_upcoming=False, is_home=None, output_filename="post.png"):
    img = Image.new("RGB", (W, H))
    gradient(img, (255, 100, 50), (180, 30, 100))
    draw = ImageDraw.Draw(img)
    add_photo_bg(img, team_name, opacity=0.29)
    draw = ImageDraw.Draw(img)

    # Glasmorphism-Panel
    panel = Image.new("RGBA", (W - 80, H - 100), (255, 255, 255, 40))
    img.paste(panel, (40, 50), panel)
    draw = ImageDraw.Draw(img)

    badge_txt, _ = result_badge_text(is_win, result, is_upcoming)
    logo = load_logo((120, 120))
    paste_logo(img, logo, 40, 65)
    draw.text((180, 90), "POST SV KLÖTZE", fill=(255, 255, 255), font=font(36))
    suffix = team_suffix(team_name)
    if suffix:
        draw.text((180, 135), suffix, fill=(255, 230, 200), font=font(26))
    if match_date:
        draw.text((W - 50, 95), match_date, fill=(255, 240, 220),
                  font=font(24, bold=False), anchor="rm")
    if is_home is not None:
        draw_home_away_badge(draw, is_home, W - 215, 135)

    cy = 490
    draw.text((W // 2, cy - 100), badge_txt, fill=(255, 255, 200), font=font(46), anchor="mm")
    if is_upcoming or not result or result in ("vs.", "vs"):
        draw.text((W // 2, cy), "VS", fill=(255, 255, 255), font=font(110), anchor="mm")
        hs = (home_team[:24] + "…") if len(home_team) > 24 else home_team
        as_ = (away_team[:24] + "…") if len(away_team) > 24 else away_team
        draw.text((W // 2, cy + 90), hs, fill=(255, 240, 220), font=font(26, bold=False), anchor="mm")
        draw.text((W // 2, cy + 130), as_, fill=(255, 240, 220), font=font(26, bold=False), anchor="mm")
    else:
        draw.text((W // 2, cy + 20), result, fill=(255, 255, 255), font=font(130), anchor="mm")
        hs = (home_team[:22] + "…") if len(home_team) > 22 else home_team
        as_ = (away_team[:22] + "…") if len(away_team) > 22 else away_team
        draw.text((W // 2 - 20, cy + 125), hs, fill=(255, 220, 200),
                  font=font(25, bold=False), anchor="rm")
        draw.text((W // 2 + 20, cy + 125), as_, fill=(255, 220, 200),
                  font=font(25, bold=False), anchor="lm")

    draw.line([(60, 650), (W - 60, 650)], fill=(255, 200, 180, 150), width=2)
    _common_post_text(draw, post_text, 668, color=(255, 240, 230))
    _hashtags(draw, post_text, H - 28, color=(255, 200, 180))
    return save(img, output_filename)


# ─── DESIGN 5: ICE BLUE (Minimalist) ───────────────────────
def design_ice(team_name, home_team, away_team, result,
               post_text, match_date="", is_win=None,
               is_upcoming=False, is_home=None, output_filename="post.png"):
    img = Image.new("RGB", (W, H), (240, 248, 255))
    gradient(img, (210, 235, 255), (240, 248, 255))
    draw = ImageDraw.Draw(img)
    accent = accent_for_result(is_win, is_upcoming, result)

    # Farbiger oberer Balken
    for y in range(180):
        t = y / 180
        r = int(accent[0] * (1 - t * 0.7))
        g = int(accent[1] * (1 - t * 0.7))
        b = int(accent[2] * (1 - t * 0.7))
        draw.line([(0, y), (W, y)], fill=(r, g, b))

    logo = load_logo((100, 100))
    paste_logo(img, logo, 35, 35)
    draw.text((155, 55), "POST SV KLÖTZE", fill=(255, 255, 255), font=font(32))
    suffix = team_suffix(team_name)
    if suffix:
        draw.text((155, 97), suffix, fill=(200, 230, 255), font=font(24))
    if match_date:
        draw.text((W - 30, 60), match_date, fill=(200, 230, 255),
                  font=font(23, bold=False), anchor="rm")
    if is_home is not None:
        draw_home_away_badge(draw, is_home, W - 210, 97)

    badge_txt, _ = result_badge_text(is_win, result, is_upcoming)
    draw.text((W // 2, 240), badge_txt, fill=accent, font=font(44), anchor="mm")

    if is_upcoming or not result or result in ("vs.", "vs"):
        draw.text((W // 2, 360), "VS", fill=(20, 20, 80), font=font(110), anchor="mm")
        hs = (home_team[:26] + "…") if len(home_team) > 26 else home_team
        as_ = (away_team[:26] + "…") if len(away_team) > 26 else away_team
        draw.text((W // 2, 465), hs, fill=(50, 80, 120), font=font(28, bold=False), anchor="mm")
        draw.text((W // 2, 507), as_, fill=(50, 80, 120), font=font(28, bold=False), anchor="mm")
    else:
        draw.text((W // 2, 380), result, fill=(15, 15, 60), font=font(140), anchor="mm")
        hs = (home_team[:22] + "…") if len(home_team) > 22 else home_team
        as_ = (away_team[:22] + "…") if len(away_team) > 22 else away_team
        draw.text((W // 2 - 20, 490), hs, fill=(80, 100, 140),
                  font=font(26, bold=False), anchor="rm")
        draw.text((W // 2 + 20, 490), as_, fill=(80, 100, 140),
                  font=font(26, bold=False), anchor="lm")

    draw.line([(60, 550), (W - 60, 550)], fill=accent, width=3)
    _common_post_text(draw, post_text, 572, color=(40, 60, 100), size=26)
    _hashtags(draw, post_text, H - 28, color=accent)
    return save(img, output_filename)


# ─── DESIGN 6: FIRE 🔥 ─────────────────────────────────────
def design_fire(team_name, home_team, away_team, result,
                post_text, match_date="", is_win=None,
                is_upcoming=False, is_home=None, output_filename="post.png"):
    img = Image.new("RGB", (W, H))
    gradient(img, (20, 5, 0), (60, 10, 0))
    draw = ImageDraw.Draw(img)
    add_photo_bg(img, team_name, opacity=0.22)
    draw = ImageDraw.Draw(img)

    # Feuer-Akzent: orange → gelb
    for y in range(H):
        t = 1 - y / H
        if t > 0.3:
            alpha = int((t - 0.3) / 0.7 * 35)
            r = min(255, 255)
            g = min(255, int(120 * t))
            b = 0
            draw.line([(0, y), (W, y)],
                      fill=(min(255, 30 + int(alpha * 2)), min(255, int(alpha * 0.5)), 0))

    # Glühende Linie
    for i in range(8):
        draw.line([(0, H - i), (W, H - i)],
                  fill=(255, min(255, 80 + i * 20), 0))

    logo = load_logo((110, 110))
    paste_logo(img, logo, 35, 28)
    draw.text((163, 50), "POST SV KLÖTZE", fill=(255, 180, 50), font=font(34))
    suffix = team_suffix(team_name)
    if suffix:
        draw.text((163, 93), suffix, fill=(255, 120, 30), font=font(26))
    if match_date:
        draw.text((W - 25, 55), match_date, fill=(200, 130, 60),
                  font=font(24, bold=False), anchor="rm")
    if is_home is not None:
        draw_home_away_badge(draw, is_home, W - 210, 92)

    badge_txt, _ = result_badge_text(is_win, result, is_upcoming)
    cy = 490
    draw.text((W // 2, cy - 100), badge_txt, fill=(255, 180, 30), font=font(46), anchor="mm")

    if is_upcoming or not result or result in ("vs.", "vs"):
        draw.text((W // 2, cy), "VS", fill=(255, 80, 0), font=font(110), anchor="mm")
        hs = (home_team[:24] + "…") if len(home_team) > 24 else home_team
        as_ = (away_team[:24] + "…") if len(away_team) > 24 else away_team
        draw.text((W // 2, cy + 90), hs, fill=(220, 160, 80), font=font(26, bold=False), anchor="mm")
        draw.text((W // 2, cy + 130), as_, fill=(220, 160, 80), font=font(26, bold=False), anchor="mm")
    else:
        draw.text((W // 2, cy + 15), result, fill=(255, 80, 0), font=font(130), anchor="mm")
        hs = (home_team[:20] + "…") if len(home_team) > 20 else home_team
        as_ = (away_team[:20] + "…") if len(away_team) > 20 else away_team
        draw.text((W // 2 - 20, cy + 120), hs, fill=(200, 130, 60),
                  font=font(25, bold=False), anchor="rm")
        draw.text((W // 2 + 20, cy + 120), as_, fill=(200, 130, 60),
                  font=font(25, bold=False), anchor="lm")

    draw.line([(50, 645), (W - 50, 645)], fill=(255, 100, 0), width=2)
    _common_post_text(draw, post_text, 662, color=(220, 180, 120))
    _hashtags(draw, post_text, H - 28, color=(255, 150, 30))
    return save(img, output_filename)


# ─── DESIGN 7: TROPHY GOLD ─────────────────────────────────
def design_gold(team_name, home_team, away_team, result,
                post_text, match_date="", is_win=None,
                is_upcoming=False, is_home=None, output_filename="post.png"):
    img = Image.new("RGB", (W, H))
    gradient(img, (20, 15, 0), (50, 40, 5))
    draw = ImageDraw.Draw(img)
    add_photo_bg(img, team_name, opacity=0.22)
    draw = ImageDraw.Draw(img)

    # Gold-Rahmen
    for i in range(6):
        gv = 200 - i * 15
        draw.rectangle([i, i, W - i - 1, H - i - 1], outline=(gv, gv // 2, 0))

    gold = (255, 210, 50)
    gold2 = (200, 160, 20)

    logo = load_logo((110, 110))
    paste_logo(img, logo, 35, 35)
    draw.text((162, 57), "POST SV KLÖTZE", fill=gold, font=font(34))
    suffix = team_suffix(team_name)
    if suffix:
        draw.text((162, 100), suffix, fill=gold2, font=font(26))
    if match_date:
        draw.text((W - 30, 62), match_date, fill=gold2,
                  font=font(24, bold=False), anchor="rm")
    if is_home is not None:
        draw_home_away_badge(draw, is_home, W - 215, 100)

    badge_txt, _ = result_badge_text(is_win, result, is_upcoming)
    cy = 490
    draw.text((W // 2, cy - 100), badge_txt, fill=gold, font=font(46), anchor="mm")
    draw.line([(100, cy - 65), (W - 100, cy - 65)], fill=gold2, width=1)

    if is_upcoming or not result or result in ("vs.", "vs"):
        draw.text((W // 2, cy), "VS", fill=(255, 255, 255), font=font(110), anchor="mm")
        hs = (home_team[:24] + "…") if len(home_team) > 24 else home_team
        as_ = (away_team[:24] + "…") if len(away_team) > 24 else away_team
        draw.text((W // 2, cy + 90), hs, fill=gold2, font=font(26, bold=False), anchor="mm")
        draw.text((W // 2, cy + 130), as_, fill=gold2, font=font(26, bold=False), anchor="mm")
    else:
        draw.text((W // 2, cy + 15), result, fill=gold, font=font(130), anchor="mm")
        hs = (home_team[:20] + "…") if len(home_team) > 20 else home_team
        as_ = (away_team[:20] + "…") if len(away_team) > 20 else away_team
        draw.text((W // 2 - 20, cy + 125), hs, fill=gold2,
                  font=font(25, bold=False), anchor="rm")
        draw.text((W // 2 + 20, cy + 125), as_, fill=gold2,
                  font=font(25, bold=False), anchor="lm")

    draw.line([(100, 650), (W - 100, 650)], fill=gold2, width=1)
    _common_post_text(draw, post_text, 668, color=(200, 175, 100))
    _hashtags(draw, post_text, H - 28, color=gold2)
    return save(img, output_filename)


# ─── DESIGN 8: RETRO POP ───────────────────────────────────
def design_retro(team_name, home_team, away_team, result,
                 post_text, match_date="", is_win=None,
                 is_upcoming=False, is_home=None, output_filename="post.png"):
    img = Image.new("RGB", (W, H), (255, 250, 230))
    draw = ImageDraw.Draw(img)
    accent = accent_for_result(is_win, is_upcoming, result)

    # Gepunktetes Muster
    for x in range(0, W, 30):
        for y in range(0, H, 30):
            draw.ellipse([x - 3, y - 3, x + 3, y + 3], fill=(230, 225, 210))

    # Farbige Balken
    draw.rectangle([0, 0, W, 160], fill=accent)
    draw.rectangle([0, 155, W, 175], fill=(255, 210, 0))

    logo = load_logo((100, 100))
    paste_logo(img, logo, 30, 28)
    draw.text((148, 45), "POST SV KLÖTZE", fill=(255, 255, 255), font=font(34))
    suffix = team_suffix(team_name)
    if suffix:
        draw.text((148, 88), suffix, fill=(255, 230, 180), font=font(26))
    if match_date:
        draw.text((W - 25, 52), match_date, fill=(200, 230, 255),
                  font=font(23, bold=False), anchor="rm")
    if is_home is not None:
        draw_home_away_badge(draw, is_home, W - 215, 90)

    badge_txt, _ = result_badge_text(is_win, result, is_upcoming)
    draw.text((W // 2, 215), badge_txt, fill=accent, font=font(44), anchor="mm")

    if is_upcoming or not result or result in ("vs.", "vs"):
        draw.text((W // 2, 350), "VS", fill=(20, 20, 20), font=font(120), anchor="mm")
        hs = (home_team[:26] + "…") if len(home_team) > 26 else home_team
        as_ = (away_team[:26] + "…") if len(away_team) > 26 else away_team
        draw.text((W // 2, 462), hs, fill=(50, 50, 50), font=font(28, bold=False), anchor="mm")
        draw.text((W // 2, 502), as_, fill=(50, 50, 50), font=font(28, bold=False), anchor="mm")
    else:
        draw.text((W // 2, 375), result, fill=accent, font=font(140), anchor="mm")
        hs = (home_team[:22] + "…") if len(home_team) > 22 else home_team
        as_ = (away_team[:22] + "…") if len(away_team) > 22 else away_team
        draw.text((W // 2 - 20, 495), hs, fill=(60, 60, 60),
                  font=font(26, bold=False), anchor="rm")
        draw.text((W // 2 + 20, 495), as_, fill=(60, 60, 60),
                  font=font(26, bold=False), anchor="lm")

    draw.rectangle([0, 560, W, 565], fill=(255, 210, 0))
    _common_post_text(draw, post_text, 585, color=(40, 40, 40), size=26)
    _hashtags(draw, post_text, H - 28, color=accent)
    return save(img, output_filename)


# ─── DESIGN 9: SPLIT SCREEN ────────────────────────────────
def design_split(team_name, home_team, away_team, result,
                 post_text, match_date="", is_win=None,
                 is_upcoming=False, is_home=None, output_filename="post.png"):
    img = Image.new("RGB", (W, H), (15, 15, 30))
    draw = ImageDraw.Draw(img)
    accent = accent_for_result(is_win, is_upcoming, result)

    # Linke Hälfte dunkel, rechte Hälfte farbig
    right = Image.new("RGB", (W // 2, H))
    rg = ImageDraw.Draw(right)
    for y in range(H):
        t = y / H
        r = max(0, int(accent[0] * (1 - t * 0.4)))
        g = max(0, int(accent[1] * (1 - t * 0.4)))
        b = max(0, int(accent[2] * (1 - t * 0.4)))
        rg.line([(0, y), (W // 2, y)], fill=(r, g, b))
    img.paste(right, (W // 2, 0))

    # Diagonale Trennlinie
    draw.polygon([(W // 2 - 40, 0), (W // 2 + 40, 0),
                   (W // 2 + 20, H), (W // 2 - 20, H)],
                 fill=(255, 210, 0))

    add_photo_bg(img, team_name, opacity=0.18)
    draw = ImageDraw.Draw(img)

    logo = load_logo((110, 110))
    paste_logo(img, logo, 35, 30)
    draw.text((160, 55), "POST SV KLÖTZE", fill=(255, 255, 255), font=font(32))
    suffix = team_suffix(team_name)
    if suffix:
        draw.text((160, 97), suffix, fill=(255, 210, 0), font=font(24))
    if match_date:
        draw.text((W - 25, 58), match_date, fill=(200, 200, 200),
                  font=font(23, bold=False), anchor="rm")
    if is_home is not None:
        draw_home_away_badge(draw, is_home, W - 215, 97)

    badge_txt, _ = result_badge_text(is_win, result, is_upcoming)
    draw.text((W // 2, 220), badge_txt, fill=(255, 210, 0), font=font(42), anchor="mm")

    if is_upcoming or not result or result in ("vs.", "vs"):
        draw.text((220, 370), (home_team[:16] + "…") if len(home_team) > 16 else home_team,
                  fill=(220, 220, 220), font=font(30), anchor="mm")
        draw.text((W // 2, 370), "VS", fill=(255, 210, 0), font=font(56), anchor="mm")
        draw.text((W - 220, 370), (away_team[:16] + "…") if len(away_team) > 16 else away_team,
                  fill=(220, 220, 220), font=font(30), anchor="mm")
    else:
        # Heim links, Ergebnis mitte, Gast rechts
        draw.text((230, 370), (home_team[:15] + "…") if len(home_team) > 15 else home_team,
                  fill=(200, 220, 255), font=font(26, bold=False), anchor="mm")
        draw.text((W // 2, 370), result, fill=(255, 255, 255), font=font(80), anchor="mm")
        draw.text((W - 230, 370), (away_team[:15] + "…") if len(away_team) > 15 else away_team,
                  fill=(255, 220, 200), font=font(26, bold=False), anchor="mm")

    draw.line([(50, 450), (W - 50, 450)], fill=(80, 80, 100), width=1)
    _common_post_text(draw, post_text, 472, color=(200, 200, 200))
    _hashtags(draw, post_text, H - 28, color=(255, 210, 0))
    return save(img, output_filename)


# ─── DESIGN 10: MINIMALIST ─────────────────────────────────
def design_minimal(team_name, home_team, away_team, result,
                   post_text, match_date="", is_win=None,
                   is_upcoming=False, is_home=None, output_filename="post.png"):
    img = Image.new("RGB", (W, H), (255, 255, 255))
    draw = ImageDraw.Draw(img)
    accent = accent_for_result(is_win, is_upcoming, result)

    # Schmaler Farbstreifen links
    draw.rectangle([0, 0, 12, H], fill=accent)
    # Dünne Linie oben
    draw.rectangle([0, 0, W, 4], fill=accent)

    logo = load_logo((90, 90))
    paste_logo(img, logo, 35, 30)
    draw.text((145, 42), "POST SV KLÖTZE", fill=(20, 20, 20), font=font(32))
    suffix = team_suffix(team_name)
    if suffix:
        draw.text((145, 84), suffix, fill=accent, font=font(24))
    if match_date:
        draw.text((W - 30, 52), match_date, fill=(140, 140, 140),
                  font=font(23, bold=False), anchor="rm")
    if is_home is not None:
        draw_home_away_badge(draw, is_home, W - 215, 88)

    draw.line([(30, 138), (W - 30, 138)], fill=(220, 220, 220), width=1)

    badge_txt, _ = result_badge_text(is_win, result, is_upcoming)
    draw.text((W // 2, 195), badge_txt, fill=accent, font=font(44), anchor="mm")

    if is_upcoming or not result or result in ("vs.", "vs"):
        draw.text((W // 2, 320), "VS", fill=(20, 20, 20), font=font(110), anchor="mm")
        hs = (home_team[:26] + "…") if len(home_team) > 26 else home_team
        as_ = (away_team[:26] + "…") if len(away_team) > 26 else away_team
        draw.text((W // 2, 430), hs, fill=(60, 60, 60), font=font(28, bold=False), anchor="mm")
        draw.text((W // 2, 470), as_, fill=(60, 60, 60), font=font(28, bold=False), anchor="mm")
    else:
        draw.text((W // 2, 350), result, fill=(15, 15, 15), font=font(150), anchor="mm")
        hs = (home_team[:22] + "…") if len(home_team) > 22 else home_team
        as_ = (away_team[:22] + "…") if len(away_team) > 22 else away_team
        draw.text((W // 2 - 20, 470), hs, fill=(80, 80, 80),
                  font=font(26, bold=False), anchor="rm")
        draw.text((W // 2 + 20, 470), as_, fill=(80, 80, 80),
                  font=font(26, bold=False), anchor="lm")

    draw.line([(30, 530), (W - 30, 530)], fill=(220, 220, 220), width=1)
    _common_post_text(draw, post_text, 552, color=(50, 50, 50), size=26)
    draw.line([(30, H - 60), (W - 30, H - 60)], fill=(220, 220, 220), width=1)
    _hashtags(draw, post_text, H - 30, color=accent)
    return save(img, output_filename)


# ═══════════════════════════════════════════════════════════
# SAMMELANKÜNDIGUNG
# ═══════════════════════════════════════════════════════════
def compose_announcement_image(matches_info, post_text,
                                output_filename="ankuendigung.png", design="dark",
                                fmt="square"):
    img = Image.new("RGB", (W, H))
    draw = ImageDraw.Draw(img)

    THEMES = {
        "dark":    ((5,5,28),    (18,18,55),    (0,240,180)),
        "vibrant": ((25,25,112), (138,43,226),  (255,220,80)),
        "bold":    ((0,50,120),  (0,90,190),    (255,210,0)),
        "sunset":  ((180,60,20), (100,10,60),   (255,200,150)),
        "ice":     ((0,60,120),  (20,100,180),  (180,230,255)),
        "fire":    ((30,5,0),    (80,20,0),     (255,140,0)),
        "gold":    ((25,18,0),   (55,42,5),     (255,200,40)),
        "retro":   ((60,0,80),   (120,20,120),  (255,210,0)),
        "split":   ((10,10,30),  (30,30,80),    (255,210,0)),
        "minimal": ((20,20,40),  (40,40,80),    (100,200,255)),
    }
    c1, c2, neon = THEMES.get(design, THEMES["dark"])

    gradient(img, c1, c2)
    draw = ImageDraw.Draw(img)

    logo = load_logo((120, 120))
    paste_logo(img, logo, (W - 120) // 2, 22)
    draw.text((W // 2, 172), "POST SV KLÖTZE", fill=(255, 255, 255), font=font(38), anchor="mm")
    draw.text((W // 2, 220), "SPIELTAG-VORSCHAU", fill=neon, font=font(32), anchor="mm")
    draw.line([(40, 255), (W - 40, 255)], fill=neon, width=3)

    y_pos = 275
    for m in (matches_info or [])[:5]:
        team_s = m.get("team", "").replace("Post SV Klötze", "Post SV").replace("Post Klötze", "Post SV")
        d = m.get("date", "")
        opp = (m.get("opponent", "")[:28] + "…") if len(m.get("opponent", "")) > 28 else m.get("opponent", "")
        badge = "HEIM" if m.get("is_home") else "AUSWÄRTS"
        badge_col = (0, 200, 100) if m.get("is_home") else (220, 100, 20)

        draw.text((55, y_pos + 8), team_s, fill=neon, font=font(26))
        # Kleines Badge
        bb = draw.textbbox((0, 0), badge, font=font(16))
        bw = bb[2] - bb[0] + 16
        bx = W - bw - 45
        draw.rounded_rectangle([bx, y_pos + 4, bx + bw, y_pos + 30], radius=6, fill=badge_col)
        draw.text((bx + 8, y_pos + 17), badge, fill=(255, 255, 255), font=font(16), anchor="lm")

        draw.text((55, y_pos + 40), f"📅 {d}   vs.   {opp}",
                  fill=(190, 190, 210), font=font(23, bold=False))
        draw.line([(45, y_pos + 74), (W - 45, y_pos + 74)], fill=(50, 50, 80), width=1)
        y_pos += 84

    clean = post_text.split("#")[0].strip() if post_text else ""
    f_t = font(25, bold=False)
    lines = wrap(clean, f_t, W - 100, draw)
    for i, line in enumerate(lines[:3]):
        draw.text((W // 2, y_pos + 20 + i * 36), line, fill=(200, 210, 230),
                  font=f_t, anchor="mm")

    draw.line([(40, H - 55), (W - 40, H - 55)], fill=neon, width=1)
    _hashtags(draw, post_text, H - 28, color=neon)
    path = save(img, output_filename)
    if fmt != "square":
        img2 = Image.open(path).convert("RGBA")
        apply_format(img2, fmt).convert("RGB").save(path)
    return path


# ═══════════════════════════════════════════════════════════
# DESIGN-REGISTRY
# ═══════════════════════════════════════════════════════════
DESIGN_FUNCS = {
    "🌑 Dark/Neon":     design_dark_neon,
    "🌈 Vibrant":       design_vibrant,
    "⚡ Bold":          design_bold,
    "🌅 Sunset":        design_sunset,
    "🧊 Ice Blue":      design_ice,
    "🔥 Fire":          design_fire,
    "🏆 Trophy Gold":   design_gold,
    "🎯 Retro Pop":     design_retro,
    "⬛ Split Screen":  design_split,
    "⬜ Minimalist":    design_minimal,
}


def compose_result_image(team_name, home_team, away_team, result,
                          post_text, match_date="", is_win=None,
                          output_filename="post.png", design="🌑 Dark/Neon",
                          is_upcoming=False, is_home=None,
                          opponent_logo_path=None, show_team_photo=True,
                          show_logo=True, fmt="square"):
    """
    Erstellt ein Post-Bild.
    fmt: 'square' (1080×1080) oder 'portrait' (1080×1350)
    """
    import image_composer as _self
    _self._OPPONENT_LOGO = opponent_logo_path
    _self._SHOW_TEAM_PHOTO = show_team_photo
    _self._SHOW_LOGO = show_logo

    fn = DESIGN_FUNCS.get(design, design_dark_neon)
    path = fn(
        team_name=team_name,
        home_team=home_team,
        away_team=away_team,
        result=result,
        post_text=post_text,
        match_date=match_date,
        is_win=is_win,
        is_upcoming=is_upcoming,
        is_home=is_home,
        output_filename=output_filename,
    )
    if fmt != "square":
        img = Image.open(path).convert("RGBA")
        portrait = apply_format(img, fmt)
        portrait.convert("RGB").save(path)
    return path


# Globale Steuer-Variablen (werden vor jedem Render gesetzt)
_OPPONENT_LOGO = None
_SHOW_TEAM_PHOTO = True
_SHOW_LOGO = True


if __name__ == "__main__":
    test_text = "Heute lief der Schläger wie von Geisterhand. Danke an alle Fans! 🏓\n\n#PostSVKlötze #Tischtennis #TTVSA #Sieg"
    for name, fn in DESIGN_FUNCS.items():
        fname = "test_" + "".join(c for c in name if c.isalnum() or c in "_- ").strip().replace(" ", "_") + ".png"
        try:
            p = fn("Post Klötze II", "Post Klötze II", "S-W Bismark VI", "7:2",
                   test_text, "18.03.2026", is_win=True, is_home=True, output_filename=fname)
            print(f"OK  {name}")
        except Exception as e:
            print(f"ERR {name}: {e}")
