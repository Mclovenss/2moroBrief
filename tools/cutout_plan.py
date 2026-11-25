"""Asset-specific generation handoff inside the existing offline story planner."""
import json
from pathlib import Path


def write_cutout_plan(brief, output_dir):
    assets = []
    for entry in brief.get('cutouts', []):
        subject, phrase = entry.get('subject', ''), entry.get('narrationPhrase', '')
        prompt = (
            f'Create one premium editorial illustration of {subject}. It appears while the narrator says '
            f'"{phrase}". Editorial purpose: {entry.get("purpose", "Specify the spoken idea this subject explains")}. '
            'One dominant recognizable silhouette, clean chunky forms, restrained teal and violet accents, '
            'soft studio light, readable at roughly one hundred pixels tall. For people, use the supplied real '
            'photograph as an identity reference and draw a stylized head and upper shoulders, with the face '
            'occupying forty to fifty percent of the image height. Preserve recognizable hair, glasses and '
            'usual clothing. For objects or living things, show the complete defining form in three quarter '
            'view; avoid collections of tiny props. Native square 1024 to 1536 pixel PNG with actual alpha '
            'transparency, substantial subject covering seventy five to eighty five percent of the canvas '
            'and clear transparent margins on all sides. No text, logos, floating symbols, decorative arrows, '
            'scenery, checkerboard, baked shadow, glow, paper border or rectangle. The renderer adds paper '
            'and shadow. This is a conceptual editorial illustration, never documentary evidence of an event.'
        )
        assets.append({'file': entry.get('file', ''), 'subject': subject, 'shot': entry.get('shot'),
                       'phrase': phrase, 'purpose': entry.get('purpose', ''), 'prompt': prompt,
                       'reference_requirement': 'If this is a real person, retrieve a real photograph before generation, pass it to the generator and record its URL/local path and provenance. Do not infer identity from this prompt.',
                       'review': 'Inspect the first native PNG for real alpha and complete contours. Review the staged phone-size subject, likeness and phrase match before generating the remaining assets.'})
    root = Path(output_dir)
    report = {'status': 'planning_only', 'assets': assets,
              'note': 'Prompts do not establish identity references, usage rights, provenance or successful image generation.'}
    (root / 'cutout_plan.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    lines = ['# Cutout generation and review plan', '', report['note'], '']
    for asset in assets:
        lines += [f"## {asset['subject']} / {asset['file']}", '', f"Spoken phrase: {asset['phrase']}", '',
                  asset['prompt'], '', asset['reference_requirement'], '', asset['review'], '']
    (root / 'cutout_plan.md').write_text('\n'.join(lines), encoding='utf-8')
    return report
