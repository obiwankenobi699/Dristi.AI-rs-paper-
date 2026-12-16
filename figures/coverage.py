"""Render the exact onset sweep from the recorded synthetic results (Pycairo)."""
import json
from pathlib import Path

import cairo

here = Path(__file__).resolve().parent
data = json.loads((here.parent / 'benchmarks/comparison-results.json').read_text())
assert data['synthetic'] and data['onsets'] == 289
rows = [r for r in data['results'] if not r['after'] and not r['low']]
assert len(rows) == 6
pdf = cairo.PDFSurface(str(here / 'coverage.pdf'), 250, 151)
pdf.set_metadata(cairo.PDF_METADATA_TITLE, 'DRISHTI AI synthetic onset coverage')
ctx = cairo.Context(pdf)


def label(x, y, text, bold=False, center=False):
    ctx.select_font_face('sans-serif', cairo.FONT_SLANT_NORMAL,
                         cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
    ctx.set_font_size(8)
    ctx.set_source_rgb(.07, .16, .22)
    if center:
        x -= ctx.text_extents(text).x_advance / 2
    ctx.move_to(x, y)
    ctx.show_text(text)


def rect(x, y, width, height, color):
    ctx.set_source_rgb(*color)
    ctx.rectangle(x, y, width, height)
    ctx.fill()


hit, miss = (.08, .32, .48), (.99, .83, .57)
rect(43, 3, 10, 8, hit)
label(57, 10, 'Covered')
rect(104, 3, 10, 8, miss)
label(118, 10, 'Missed')
label(232, 10, 'Hits', True, True)
left, step = 42, .59
for i, row in enumerate(rows):
    y = 29 + i * 13 + (i // 3) * 14
    if i % 3 == 0:
        label(2, y - 3, f"{row['interval']}-second sampling", True)
    label(14, y + 8, f"{row['percent']}%")
    misses = set(row['misses'])
    hits = row['totals']['live']['hits']
    assert hits + len(misses) == 289
    rect(left, y, 289 * step, 10, hit)
    for t in sorted(misses):
        if t - 1 in misses:
            continue
        end = t + 1
        while end in misses:
            end += 1
        rect(left + t * step, y, (end - t) * step, 10, miss)
    label(232, y + 8, str(hits), center=True)
for t in [0, 60, 120, 180, 240, 288]:
    x = left + (t + .5) * step
    rect(x, 120, .5, 3, hit)
    label(x, 132, str(t), center=True)
label(126, 146, 'Start of synthetic change (seconds)', center=True)
pdf.finish()
