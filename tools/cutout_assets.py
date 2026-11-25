"""Measure original art and prepare the renderer's scissor-cut newsprint layer, never source evidence."""
import hashlib
import json
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter, ImageOps

STYLE = 'newsprint-cutout-v7'
PAPER_RGB = (246, 241, 229)   # Warm aged broadsheet newsprint (#f6f1e5)
EDGE_RGB = (198, 187, 166)    # Layered cut-paper bevel (#c6bba6)
INK_RGB = (43, 38, 32)        # Subtle scissor-cut charcoal rim


def validate_asset_file(path):
    """The same native-pixel gate for the first generated image and a full run."""
    if Path(path).suffix.lower() != '.png':
        raise ValueError('Cutout must use a .png filename and contain native PNG data')
    with Image.open(path) as image:
        if image.format != 'PNG' or min(image.size) < 1024 or 'A' not in image.getbands():
            raise ValueError('Cutout must be PNG with alpha and at least 1024px per side')
        histogram = image.getchannel('A').histogram()
        pixels = image.width * image.height
        if histogram[0] / pixels < .1 or sum(histogram[128:]) / pixels < .05:
            raise ValueError('Cutout needs real transparency and a substantial visible subject')
        return inspect_asset(image)


def inspect_asset(image):
    alpha = image.getchannel('A')
    raw = alpha.getbbox()
    # Ignore nearly invisible matte noise when fitting; retain real soft edges in
    # the padded source crop. Originals are never rewritten.
    bounds = alpha.point(lambda a: 255 if a >= 8 else 0).getbbox()
    core = alpha.point(lambda a: 255 if a >= 128 else 0).getbbox()
    if not bounds or not core:
        raise ValueError('Cutout has no substantial visible silhouette')
    width, height = bounds[2] - bounds[0], bounds[3] - bounds[1]
    histogram = alpha.histogram()
    warnings = []
    if bounds[0] == 0 or bounds[1] == 0 or bounds[2] == image.width or bounds[3] == image.height:
        warnings.append('Subject touches the source edge. Regenerate with complete contours and transparent margin; padding cannot restore missing art.')
    if min(core[2] - core[0], core[3] - core[1]) < 600:
        warnings.append('Visible subject has fewer than 600 native pixels on its shorter side. Inspect detail at phone size; a large transparent canvas adds no detail.')
    if max(width / height, height / width) > 2.4:
        warnings.append('Very long or narrow silhouette. Prefer a closer, simpler composition for phone readability.')
    if max(abs(a - b) for a, b in zip(raw, bounds)) > max(16, .02 * max(image.size)):
        warnings.append('Nearly transparent pixels extend beyond the subject. Fitting uses alpha >= 8 with a soft-edge margin; inspect the staged contour.')
    opaque_area = sum(histogram[128:])
    if opaque_area / (width * height) < .28:
        warnings.append('Sparse silhouette or many separated details. Check that one subject reads clearly at phone size.')
    return {'native_size': list(image.size), 'alpha_bbox': list(raw), 'fit_bbox': list(bounds),
            'core_bbox': list(core), 'opaque_fraction': round(opaque_area / (image.width * image.height), 4),
            'warnings': warnings}


def _scissor_facet_field(size, seed_bytes):
    """Deterministic coarse planar field producing straight-edged scissor-snip facets."""
    w, h = size
    cell = 34
    gw, gh = max(3, w // cell + 2), max(3, h // cell + 2)
    digest = hashlib.sha256(seed_bytes).digest()
    vals = bytearray(gw * gh)
    for idx in range(gw * gh):
        b = digest[idx % len(digest)]
        vals[idx] = (b * 73 + idx * 41) & 255
    coarse = Image.frombytes('L', (gw, gh), bytes(vals))
    # Bilinear interpolation across coarse cells creates crisp straight angular facets when thresholded.
    field = coarse.resize((w, h), Image.Resampling.BILINEAR)
    return field.point(lambda v: 255 if v >= 118 else 0)


def _newsprint_texture(size, seed_bytes):
    """Warm aged broadsheet paper stock with subtle fiber grain."""
    w, h = size
    base = Image.new('RGBA', (w, h), (*PAPER_RGB, 255))
    gw, gh = max(4, w // 6), max(4, h // 2)
    digest = hashlib.sha256(b'grain:' + seed_bytes).digest()
    buf = bytearray(gw * gh)
    for i in range(gw * gh):
        buf[i] = 128 + ((digest[i % len(digest)] + i * 17) % 9 - 4)
    grain_l = Image.frombytes('L', (gw, gh), bytes(buf)).resize((w, h), Image.Resampling.BILINEAR)
    r = ImageChops.add(Image.new('L', (w, h), PAPER_RGB[0]), grain_l, scale=1.0, offset=-128)
    g = ImageChops.add(Image.new('L', (w, h), PAPER_RGB[1]), grain_l, scale=1.0, offset=-128)
    b = ImageChops.add(Image.new('L', (w, h), PAPER_RGB[2]), grain_l, scale=1.0, offset=-128)
    return Image.merge('RGBA', (r, g, b, Image.new('L', (w, h), 255)))


def prepare_art(image, quality, width, height=400):
    """Native art plus a 2x antialiased scissor-cut newsprint silhouette."""
    left, top, right, bottom = quality['fit_bbox']
    pad = max(2, round(.012 * max(right - left, bottom - top)))
    # Out-of-canvas padding intentionally stays transparent, even for edge-touching art.
    art = image.convert('RGBA').crop((left - pad, top - pad, right + pad, bottom + pad))
    scale = min((width - 64) / art.width, (height - 72) / art.height)
    art_w, art_h = art.width * scale, art.height * scale
    rect = [(width - art_w) / 2, (height - art_h) / 2 - 4, art_w, art_h]
    factor = 2
    canvas_size = (width * factor, height * factor)
    mask = Image.new('L', canvas_size)
    fitted = art.getchannel('A').resize((round(art_w * factor), round(art_h * factor)), Image.Resampling.LANCZOS)
    mask.paste(fitted, (round(rect[0] * factor), round(rect[1] * factor)))
    mask = mask.point(lambda a: 255 if a >= 64 else 0)
    # Solid paper fills enclosed holes, while exterior gaps remain open.
    holes = ImageOps.invert(mask)
    ImageDraw.floodfill(holes, (0, 0), 0)
    mask = ImageChops.lighter(mask, holes)

    # Scissor-cut polygonal paper margin: protect inner 7px guard, facet between 7px and 12px.
    seed_bytes = f"{quality['fit_bbox']}:{width}:{height}".encode()
    inner_guard = mask.filter(ImageFilter.MaxFilter(7 * factor * 2 + 1))
    outer_hull = mask.filter(ImageFilter.MaxFilter(12 * factor * 2 + 1))
    facets = _scissor_facet_field(canvas_size, seed_bytes)
    scissor = ImageChops.lighter(inner_guard, ImageChops.darker(outer_hull, facets))
    # Fill any tiny notches created by facet intersection and crisp-antialias the cut edge.
    scissor = scissor.filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.MinFilter(3))
    scissor = scissor.filter(ImageFilter.GaussianBlur(.45 * factor))

    paper = Image.new('RGBA', canvas_size)
    # 1. Subtle charcoal cut-rim + warm paper bevel thickness
    rim_mask = scissor.filter(ImageFilter.MaxFilter(3))
    rim = Image.new('RGBA', canvas_size, (*INK_RGB, 255))
    rim.putalpha(rim_mask.point(lambda a: min(72, a // 3)))

    edge_mask = Image.new('L', canvas_size)
    edge_mask.paste(scissor, (2 * factor, 3 * factor))
    edge = Image.new('RGBA', canvas_size, (*EDGE_RGB, 255))
    edge.putalpha(edge_mask)

    face = _newsprint_texture(canvas_size, seed_bytes)
    face.putalpha(scissor)

    paper.alpha_composite(edge)
    paper.alpha_composite(rim)
    paper.alpha_composite(face)
    return art, paper, [round(v, 4) for v in rect]


def _apply_editorial_print_pass(art):
    """Subtle editorial ink contrast + fine halftone screen on opaque art pixels only."""
    alpha = art.getchannel('A')
    rgb = art.convert('RGB')
    rgb = ImageEnhance.Contrast(rgb).enhance(1.07)
    rgb = ImageEnhance.Color(rgb).enhance(0.94)
    # Subtle 4px halftone dot texture at 6% strength so cutouts match physical print stock
    w, h = rgb.size
    dot_tile = Image.new('L', (4, 4), 255)
    dot_tile.putpixel((1, 1), 236)
    dot_tile.putpixel((3, 3), 240)
    dots = Image.new('L', (w, h), 255)
    # Fast power-of-two doubling tile fill
    dots.paste(dot_tile, (0, 0))
    tw, th = 4, 4
    while tw < w or th < h:
        crop = dots.crop((0, 0, tw, th))
        if tw < w:
            dots.paste(crop, (tw, 0))
            tw = min(w, tw * 2)
        crop = dots.crop((0, 0, tw, th))
        if th < h:
            dots.paste(crop, (0, th))
            th = min(h, th * 2)
    r, g, b = rgb.split()
    r = ImageChops.multiply(r, dots)
    g = ImageChops.multiply(g, dots)
    b = ImageChops.multiply(b, dots)
    return Image.merge('RGBA', (r, g, b, alpha))


def stage_art(plan, run_dir, public_dir):
    width, height = plan['placement']['width'], plan['placement']['height']
    with Image.open(Path(run_dir) / 'cutouts' / plan['file']) as image:
        raw_art, paper, rect = prepare_art(image, plan['quality'], width, height)
    art = _apply_editorial_print_pass(raw_art)
    digest = hashlib.sha256(f"{STYLE}:{plan['sha256']}:{width}:{height}:{rect}".encode())
    digest.update(art.tobytes()); digest.update(paper.tobytes())
    key = digest.hexdigest()
    plan['src'] = f'cutouts/{key}-art.png'
    plan['paperSrc'] = f'cutouts/{key}-paper.png'
    for src, image in ((plan['src'], art), (plan['paperSrc'], paper)):
        dest = Path(public_dir) / src
        dest.parent.mkdir(parents=True, exist_ok=True)
        image.save(dest, 'PNG')
    plan['artRect'] = rect
    plan['quality']['phone_subject_size'] = [round(rect[2] / 3, 1), round(rect[3] / 3, 1)]
    if min(plan['quality']['phone_subject_size']) < 45:
        plan['quality']['warnings'].append('Subject is under 45px on its shorter side at phone scale. Simplify the composition or choose a closer view.')
    return art, paper


def write_cutout_review(run_dir, plans, staged):
    """Native/phone views on dark and light backgrounds expose matte defects."""
    root = Path(run_dir)
    sheet = Image.new('RGB', (1000, len(plans) * 290), '#0b1220')
    draw = ImageDraw.Draw(sheet)
    for index, (plan, (art, paper)) in enumerate(zip(plans, staged)):
        y = index * 290
        draw.text((16, y + 12), f"{index + 1}. {plan['subject']} / shot {plan['shot'] + 1} / {plan['narrationPhrase']}", fill='white')
        for x, background in ((16, '#183044'), (236, '#f4f2eb')):
            tile = Image.new('RGBA', (204, 204), background)
            thumb = art.copy(); thumb.thumbnail((190, 190), Image.Resampling.LANCZOS)
            tile.alpha_composite(thumb, ((204 - thumb.width) // 2, (204 - thumb.height) // 2))
            sheet.paste(tile.convert('RGB'), (x, y + 44))
        width, height = plan['placement']['width'], plan['placement']['height']
        card = paper.resize((width, height), Image.Resampling.LANCZOS)
        x, top, w, h = plan['artRect']
        card.alpha_composite(art.resize((round(w), round(h)), Image.Resampling.LANCZOS), (round(x), round(top)))
        card = card.resize((round(width / 3), round(height / 3)), Image.Resampling.LANCZOS)
        sheet.paste(card, (472, y + 70), card)
        draw.text((472, y + 44), 'Actual 360px phone scale (newsprint-cutout-v7)', fill='#72e0cf')
        draw.text((640, y + 60), f"Native: {plan['quality']['native_size']}\nSubject: {plan['quality']['phone_subject_size']}px\nSlot: {plan['placement']['slot']}\nTiming: {plan['timing']}", fill='white', spacing=8)
        draw.text((16, y + 259), f"{len(plan['quality']['warnings'])} asset flag(s). Compare phrase, likeness and clean edges; details in cutout_quality.json.", fill='#f4cb7e')
    sheet.save(root / 'cutout_contact_sheet.jpg', quality=94)
    report = {'status': 'needs_editorial_review', 'style': STYLE, 'contact_sheet': 'cutout_contact_sheet.jpg',
              'warnings': [f"{p['file']}: {warning}" for p in plans for warning in p['quality']['warnings']],
              'cutouts': [{'file': p['file'], 'subject': p['subject'], 'purpose': p['purpose'],
                           'provenance': p['provenance'], 'shot': p['shot'] + 1, 'phrase': p['narrationPhrase'],
                           'at_seconds': round(p['narrationStartFrame'] / 30, 3),
                           'timing': p['timing'], 'steady_hold_seconds': p['steadyHoldSeconds'],
                           **p['quality']} for p in plans]}
    (root / 'cutout_quality.json').write_text(json.dumps(report, indent=2), encoding='utf-8')


def check_single_asset(path, output_dir=None):
    """Review one generated asset before spending time on the remaining images."""
    path = Path(path).resolve()
    output = Path(output_dir).resolve() if output_dir else path.parent / 'checks' / path.stem
    output.mkdir(parents=True, exist_ok=True)
    report = {'ok': False, 'file': str(path), 'status': 'invalid_asset',
              'style': STYLE, 'report': str(output / 'cutout_check.json'),
              'note': 'Pixel checks only. Inspect likeness, edges, source/reference provenance and narration relevance. This does not waive the 3-6-cutout production gate.'}
    try:
        quality = validate_asset_file(path)
        report.update(ok=True, status='needs_visual_review', sha256=hashlib.sha256(path.read_bytes()).hexdigest(), **quality)
        sheet = Image.new('RGB', (1000, 520), '#0b1220')
        draw = ImageDraw.Draw(sheet)
        draw.text((18, 16), path.name + ' / scissor-cut newsprint & phone-size review', fill='white')
        with Image.open(path) as original:
            raw_art, paper, rect = prepare_art(original, quality, 448)
            art = _apply_editorial_print_pass(raw_art)
            for x, color in ((18, '#183044'), (330, '#f4f2eb')):
                tile = Image.new('RGBA', (292, 380), color)
                thumb = art.copy(); thumb.thumbnail((276, 360), Image.Resampling.LANCZOS)
                tile.alpha_composite(thumb, ((292 - thumb.width) // 2, (380 - thumb.height) // 2))
                sheet.paste(tile.convert('RGB'), (x, 60))
            for width, y, label in ((448, 75, 'Solo at 360px phone width'), (368, 295, 'Paired lane at phone width')):
                if width != 448:
                    raw_art, paper, rect = prepare_art(original, quality, width)
                    art = _apply_editorial_print_pass(raw_art)
                card = paper.resize((width, 400), Image.Resampling.LANCZOS)
                x, top, w, h = rect
                card.alpha_composite(art.resize((round(w), round(h)), Image.Resampling.LANCZOS), (round(x), round(top)))
                card = card.resize((round(width / 3), round(400 / 3)), Image.Resampling.LANCZOS)
                sheet.paste(card, (678, y), card)
                draw.text((650, y - 22), label, fill='#72e0cf')
        draw.text((18, 462), f"Native size: {quality['native_size']} / {len(quality['warnings'])} advisory flag(s). Read cutout_check.json.", fill='#f4cb7e')
        draw.text((18, 488), 'Human/editorial review required. No approval or identity verification is implied.', fill='white')
        sheet.save(output / 'cutout_check.jpg', quality=94)
        report['preview'] = str(output / 'cutout_check.jpg')
    except (OSError, ValueError) as exc:
        report.update(status='check_failed' if report['ok'] else 'invalid_asset', ok=False, error=str(exc))
    (output / 'cutout_check.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    return report
