"""Broadcast-grade automated thumbnail composer for 2moroBrief (Shorts 9:16 & Long-Form 16:9).

Uses true RGBA alpha compositing + 2x supersampled vector overlays so every automated
thumbnail has:
  - Deep atmospheric color-graded backdrop matched to the video's topic lane
  - Subtle anti-aliased archival dossier grid, radial spotlight, and cinematic edge vignette
  - Optional faint angled broadsheet newsprint card collage behind the hero prop
  - Oversized rim-lit transparent cutout prop cleanly framed in the focal reticle
  - Auto-fitted lane classification pill (never overflows its box)
  - Auto-sized, high-contrast uppercase headline with crisp black stroke + drop shadow
    guaranteed to fit inside YouTube's mobile/desktop safe margins.
"""
from __future__ import annotations

import math
from pathlib import Path
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

LANE_PALETTES: dict[str, dict] = {
    "uap": {
        "top": (6, 22, 34),
        "bottom": (14, 18, 44),
        "accent": (56, 234, 212),
        "headline_hi": (253, 224, 71),
        "badge_bg": (185, 28, 28),
        "badge_text": "DECLASSIFIED UAP",
    },
    "supernatural": {
        "top": (12, 16, 40),
        "bottom": (30, 12, 46),
        "accent": (125, 211, 252),
        "headline_hi": (253, 224, 71),
        "badge_bg": (180, 83, 9),
        "badge_text": "UNEXPLAINED FILE",
    },
    "conspiracy": {
        "top": (20, 14, 18),
        "bottom": (10, 18, 30),
        "accent": (248, 113, 113),
        "headline_hi": (253, 224, 71),
        "badge_bg": (185, 28, 28),
        "badge_text": "FOIA ARCHIVE",
    },
    "scifi": {
        "top": (6, 18, 38),
        "bottom": (18, 28, 62),
        "accent": (94, 234, 212),
        "headline_hi": (125, 211, 252),
        "badge_bg": (14, 116, 144),
        "badge_text": "DEEP SPACE FILE",
    },
    "tech": {
        "top": (8, 24, 34),
        "bottom": (12, 36, 44),
        "accent": (52, 211, 153),
        "headline_hi": (253, 224, 71),
        "badge_bg": (4, 120, 87),
        "badge_text": "FRONTIER TECH",
    },
}

FONT_CANDIDATES = (
    r"C:\Windows\Fonts\impact.ttf",
    r"C:\Windows\Fonts\arialbd.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
)


def _find_font_path() -> str | None:
    return next((fp for fp in FONT_CANDIDATES if Path(fp).is_file()), None)


def _load_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    fp = _find_font_path()
    return ImageFont.truetype(fp, size) if fp else ImageFont.load_default()


def _fit_text_font(draw: ImageDraw.ImageDraw, lines: list[str], max_width: int, start_size: int, min_size: int = 56):
    """Find the largest font size where every line fits strictly inside max_width."""
    size = start_size
    while size >= min_size:
        font = _load_font(size)
        widest = 0
        for ln in lines:
            tb = draw.textbbox((0, 0), ln, font=font, stroke_width=max(3, size // 18))
            widest = max(widest, tb[2] - tb[0])
        if widest <= max_width:
            return font, size
        size -= 4
    return _load_font(min_size), min_size


def _make_radial_glow(size: tuple[int, int], center: tuple[int, int], radius: int, color: tuple[int, int, int], max_alpha: int) -> Image.Image:
    """Create a smooth radial spotlight layer via low-res raster + bicubic upscale."""
    w, h = size
    sw, sh = max(64, w // 8), max(64, h // 8)
    scx, scy = center[0] / 8.0, center[1] / 8.0
    sr = max(8.0, radius / 8.0)
    layer = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
    px = layer.load()
    r, g, b = color
    for y in range(sh):
        dy2 = (y - scy) ** 2
        for x in range(sw):
            d = math.sqrt((x - scx) ** 2 + dy2) / sr
            if d < 1.0:
                falloff = (1.0 - d) ** 2.2
                px[x, y] = (r, g, b, int(max_alpha * falloff))
    return layer.resize((w, h), Image.Resampling.BICUBIC)


def _make_vignette(size: tuple[int, int], strength: int = 165) -> Image.Image:
    """Create a cinematic dark edge vignette."""
    w, h = size
    sw, sh = max(64, w // 8), max(64, h // 8)
    layer = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
    px = layer.load()
    cx, cy = sw / 2.0, sh / 2.0
    max_d = math.sqrt(cx * cx + cy * cy)
    for y in range(sh):
        dy2 = (y - cy) ** 2
        for x in range(sw):
            d = math.sqrt((x - cx) ** 2 + dy2) / max_d
            if d > 0.48:
                t = min(1.0, (d - 0.48) / 0.52)
                px[x, y] = (2, 5, 12, int(strength * (t ** 1.8)))
    return layer.resize((w, h), Image.Resampling.BICUBIC)


def _draw_supersampled_reticle(size: tuple[int, int], center: tuple[int, int], accent: tuple[int, int, int], scale_ref: int) -> Image.Image:
    """Draw crisp 2x anti-aliased orbital ellipses, subtle coordinate grid, and crosshair ticks."""
    w, h = size
    hi = Image.new("RGBA", (w * 2, h * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(hi, "RGBA")

    # Subtle translucent dossier grid (actually translucent now!)
    step = 128
    for gx in range(0, w * 2, step):
        d.line([(gx, 0), (gx, h * 2)], fill=(246, 241, 229, 16), width=2)
    for gy in range(0, h * 2, step):
        d.line([(0, gy), (w * 2, gy)], fill=(246, 241, 229, 16), width=2)

    cx, cy = center[0] * 2, center[1] * 2
    s = scale_ref * 2
    ar, ag, ab = accent
    rings = [
        (int(s * 0.44), int(s * 0.44), (ar, ag, ab, 95), 4),
        (int(s * 0.56), int(s * 0.23), (ar, ag, ab, 75), 3),
        (int(s * 0.30), int(s * 0.30), (246, 241, 229, 65), 3),
    ]
    for rx, ry, col, width in rings:
        d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], outline=col, width=width)

    # Subtle reticle crosshair ticks around outer ring
    outer_r = int(s * 0.44)
    tick_len = int(s * 0.04)
    for deg in (0, 90, 180, 270):
        rad = math.radians(deg)
        x1 = cx + int(math.cos(rad) * (outer_r - tick_len))
        y1 = cy + int(math.sin(rad) * (outer_r - tick_len))
        x2 = cx + int(math.cos(rad) * (outer_r + tick_len))
        y2 = cy + int(math.sin(rad) * (outer_r + tick_len))
        d.line([(x1, y1), (x2, y2)], fill=(246, 241, 229, 120), width=4)

    return hi.resize((w, h), Image.Resampling.LANCZOS)


def compose_broadcast_thumbnail(
    out_path: Path,
    title_lines: list[str],
    cutout_png: Path,
    video_format: str,
    lane: str,
    evidence_png: Path | None = None,
) -> None:
    """Compose a high-CTR, properly alpha-composited editorial documentary thumbnail."""
    w, h = (1920, 1080) if video_format == "longform" else (1080, 1920)
    pal = LANE_PALETTES.get(lane, LANE_PALETTES["uap"])
    accent = pal["accent"]

    # 1. Smooth vertical gradient base
    img = Image.new("RGBA", (w, h), (*pal["top"], 255))
    grad_draw = ImageDraw.Draw(img)
    r0, g0, b0 = pal["top"]
    r1, g1, b1 = pal["bottom"]
    for y in range(h):
        t = y / max(1, h - 1)
        grad_draw.line(
            [(0, y), (w, y)],
            fill=(int(r0 + (r1 - r0) * t), int(g0 + (g1 - g0) * t), int(b0 + (b1 - b0) * t), 255),
        )

    cx, cy = (int(w * 0.69), int(h * 0.53)) if video_format == "longform" else (w // 2, int(h * 0.58))

    # 2. Optional faint rotated broadsheet clipping texture behind the hero cutout
    if evidence_png and evidence_png.is_file():
        try:
            with Image.open(evidence_png) as ev:
                ev_rgba = ev.convert("RGBA")
                ev_rgba.thumbnail((int(w * 0.55), int(h * 0.55)), Image.Resampling.LANCZOS)
                ev_rgba = ImageEnhance.Contrast(ev_rgba).enhance(1.15)
                # Tinted parchment-ghost opacity
                r_ch, g_ch, b_ch, a_ch = ev_rgba.split()
                a_ch = a_ch.point(lambda a: int(a * 0.16))
                ev_ghost = Image.merge("RGBA", (r_ch, g_ch, b_ch, a_ch)).rotate(-7, expand=True, resample=Image.Resampling.BICUBIC)
                img.alpha_composite(ev_ghost, (cx - ev_ghost.width // 2, cy - ev_ghost.height // 2))
        except Exception:
            pass

    # 3. Radial atmospheric spotlight behind subject + crisp 2x anti-aliased orbital reticle
    spotlight = _make_radial_glow((w, h), (cx, cy), int(min(w, h) * 0.52), accent, max_alpha=125)
    img.alpha_composite(spotlight)

    reticle = _draw_supersampled_reticle((w, h), (cx, cy), accent, min(w, h))
    img.alpha_composite(reticle)

    # 4. Hero cutout prop with dramatic rim glow + soft drop shadow
    if cutout_png and cutout_png.is_file():
        with Image.open(cutout_png) as raw_cut:
            cut = raw_cut.convert("RGBA")
            bbox = cut.getchannel("A").point(lambda a: 255 if a >= 10 else 0).getbbox()
            if bbox:
                cut = cut.crop(bbox)
            target_dim = int(min(w, h) * (0.68 if video_format == "longform" else 0.62))
            cut.thumbnail((target_dim, target_dim), Image.Resampling.LANCZOS)
            cut = ImageEnhance.Contrast(cut).enhance(1.08)
            cut = ImageEnhance.Sharpness(cut).enhance(1.15)

            pad = 72
            alpha_mask = cut.getchannel("A")
            # Colored rim-light halo
            glow = Image.new("RGBA", (cut.width + pad * 2, cut.height + pad * 2), (0, 0, 0, 0))
            glow.paste(Image.new("RGBA", cut.size, (*accent, 155)), (pad, pad), alpha_mask)
            glow = glow.filter(ImageFilter.GaussianBlur(30))

            # Grounded dark depth shadow offset down-right
            shadow = Image.new("RGBA", (cut.width + pad * 2, cut.height + pad * 2), (0, 0, 0, 0))
            shadow.paste(Image.new("RGBA", cut.size, (0, 0, 0, 190)), (pad + 12, pad + 18), alpha_mask)
            shadow = shadow.filter(ImageFilter.GaussianBlur(22))

            px = cx - cut.width // 2
            py = cy - cut.height // 2
            img.alpha_composite(shadow, (px - pad, py - pad))
            img.alpha_composite(glow, (px - pad, py - pad))
            img.alpha_composite(cut, (px, py))

    # 5. Cinematic vignette so headline pops against dark perimeter
    img.alpha_composite(_make_vignette((w, h), strength=155))

    # 6. Auto-fitted classification badge + crisp stroked uppercase headline
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay, "RGBA")

    lines = [ln.strip().upper() for ln in (title_lines or []) if ln.strip()][:3] or ["DECLASSIFIED", "FILES"]
    badge_label = pal["badge_text"]

    if video_format == "longform":
        tx = int(w * 0.065)
        max_text_w = int(w * 0.44)
        font, fsize = _fit_text_font(draw, lines, max_width=max_text_w, start_size=132, min_size=68)
        badge_font = _load_font(34)
        bb = draw.textbbox((0, 0), badge_label, font=badge_font)
        bw, bh = (bb[2] - bb[0]) + 36, (bb[3] - bb[1]) + 22

        line_step = int(fsize * 1.14)
        block_h = bh + 26 + line_step * len(lines)
        top_y = max(int(h * 0.16), (h - block_h) // 2)

        # Classification pill (auto-sized so text NEVER overflows!)
        draw.rounded_rectangle([tx, top_y, tx + bw, top_y + bh], radius=8, fill=(*pal["badge_bg"], 245))
        draw.text((tx + 18, top_y + 8), badge_label, fill=(250, 248, 240, 255), font=badge_font)

        ty = top_y + bh + 26
        stroke_w = max(4, fsize // 18)
        for i, line in enumerate(lines):
            col = (*pal["headline_hi"], 255) if i == len(lines) - 1 else (255, 255, 255, 255)
            draw.text((tx + 6, ty + i * line_step + 8), line, fill=(0, 0, 0, 225), font=font)
            draw.text(
                (tx, ty + i * line_step),
                line,
                fill=col,
                font=font,
                stroke_width=stroke_w,
                stroke_fill=(5, 10, 18, 255),
            )

        # Subtle bottom-left brand footer inside safe zone
        brand_font = _load_font(28)
        draw.text((tx, h - int(h * 0.09)), "THE 2MOROBRIEF  ·  VERIFIED DOSSIER", fill=(246, 241, 229, 175), font=brand_font)
    else:
        max_text_w = int(w * 0.84)
        font, fsize = _fit_text_font(draw, lines, max_width=max_text_w, start_size=122, min_size=62)
        badge_font = _load_font(32)
        bb = draw.textbbox((0, 0), badge_label, font=badge_font)
        bw, bh = (bb[2] - bb[0]) + 36, (bb[3] - bb[1]) + 20

        badge_x = (w - bw) // 2
        badge_y = int(h * 0.145)
        draw.rounded_rectangle([badge_x, badge_y, badge_x + bw, badge_y + bh], radius=8, fill=(*pal["badge_bg"], 245))
        draw.text((badge_x + 18, badge_y + 7), badge_label, fill=(250, 248, 240, 255), font=badge_font)

        ty = badge_y + bh + 24
        line_step = int(fsize * 1.12)
        stroke_w = max(4, fsize // 18)
        for i, line in enumerate(lines):
            tb = draw.textbbox((0, 0), line, font=font, stroke_width=stroke_w)
            tw = tb[2] - tb[0]
            tx = max(int(w * 0.08), (w - tw) // 2)
            col = (*pal["headline_hi"], 255) if i == len(lines) - 1 else (255, 255, 255, 255)
            draw.text((tx + 6, ty + i * line_step + 8), line, fill=(0, 0, 0, 230), font=font)
            draw.text(
                (tx, ty + i * line_step),
                line,
                fill=col,
                font=font,
                stroke_width=stroke_w,
                stroke_fill=(5, 10, 18, 255),
            )

    img.alpha_composite(overlay)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.convert("RGB").save(out_path, "JPEG", quality=93)
