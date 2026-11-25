"""Advisory phone-size checks using the existing renderer's actual crop geometry."""
import json
import subprocess
from pathlib import Path
from PIL import Image, ImageDraw


def assess_readability(brief, assets, run_dir, make_sheet=False):
    root = Path(__file__).resolve().parent.parent
    run_dir = Path(run_dir)
    captures = {c['id']: c for c in brief.get('captures', [])}
    measured = {a['id']: a for a in assets if a.get('bbox')}
    inputs, manual = [], []
    longform = brief.get('format') == 'longform'
    canvas_w, canvas_h = (1920, 1080) if longform else (1080, 1920)
    for i, shot in enumerate(brief.get('shots', [])):
        kind = shot.get('type', 'full_bleed')
        if kind in {'stat', 'quote', 'outro'}:
            continue
        if kind == 'split':
            manual.append({'shot': i + 1, 'warnings': ['Split panels need manual phone-size review of both sources.']})
            continue
        asset = measured.get(shot.get('capture_id'))
        if not asset:
            continue
        target = captures.get(shot['capture_id'], {}).get('target_text', '')
        inputs.append({'id': shot['capture_id'], 'shot': i + 1, 'bbox': asset['bbox'],
                       'highlights': asset.get('highlights'), 'headline': shot.get('headline'),
                       'tightCrop': shot.get('tightCrop', False), 'duration': shot.get('duration'),
                       'hasCutout': any(c.get('shot') == i for c in brief.get('cutouts', [])),
                       'words': len(target.split()), 'canvasWidth': canvas_w, 'canvasHeight': canvas_h})
    script = root / 'remotion/2morobrief-render/inspect_capture_layouts.cjs'
    result = subprocess.run(['node', str(script)], input=json.dumps(inputs), capture_output=True,
                            text=True, encoding='utf-8', timeout=30, check=True)
    rows = json.loads(result.stdout)
    report = {'status': 'needs_editorial_review', 'phone_width': 360, 'shots': rows, 'manual': manual,
              'warnings': [f"Shot {row['shot']}: {warning}" for row in rows + manual for warning in row['warnings']],
              'note': 'Line-box size and reading-time warnings are advisory, not a semantic or visual approval.'}
    (run_dir / 'capture_readability.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    if make_sheet and rows:
        # Crop unchanged source pixels into the renderer's window at phone scale.
        # This is an inspection aid, not a substitute for the actual Remotion preview.
        sheet = Image.new('RGB', (1080, 680 * ((len(rows) + 2) // 3)), '#0b1220')
        draw = ImageDraw.Draw(sheet)
        for index, row in enumerate(rows):
            source = run_dir / 'captures' / f"{row['id']}.png"
            if not source.is_file():
                continue
            g = row['geometry']
            x, y = index % 3 * 360, index // 3 * 680
            draw.text((x + 8, y + 8), f"Shot {row['shot']} / passage scale only", fill='white')
            with Image.open(source) as image:
                crop = image.crop((round(g['fx']), round(g['fy']), round(g['fx'] + g['fw']), round(g['fy'] + g['fh']))).convert('RGB')
            size = (max(1, round(g['cardWidth'] / 3)), max(1, round(g['contentHeight'] / 3)))
            crop = crop.resize(size, Image.Resampling.LANCZOS)
            top = (g['safeTop'] + (g['safeHeight'] - g['contentHeight'] - g['headerHeight']) / 2 + g['headerHeight']) / 3
            sheet.paste(crop, (x + 8 + (331 - size[0]) // 2, y + 30 + round(top)))
            minimum = row['minimum_line_box_phone_px']
            label = f"Smallest line box: {minimum:.1f}px" if minimum is not None else 'Chart labels need visual review'
            draw.text((x + 8, y + 643), label, fill='#f4cb7e' if row['warnings'] else '#72e0cf')
        sheet.save(run_dir / 'capture_phone_sheet.jpg', quality=92)
    return report
