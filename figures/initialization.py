"""Render the clock experiment at IEEE column width using Pycairo."""
import json
from pathlib import Path

import cairo

HERE = Path(__file__).resolve().parent
data = json.loads((HERE.parent / 'benchmarks/clock-results.json').read_text())
assert data['opportunitiesPerTrial'] == 12
trials = {(r['name'], r['intervalMs'], r['previousTicks']): (r['original'], r['corrected'])
          for r in data['trials']}
assert len(trials) == len(data['trials']) == 18
offsets = (0, 5, 11)
for offset in offsets:
    for interval in (3000, 10000):
        assert trials['static', interval, offset] == (0, 0)
        assert trials['fall_fixture', interval, offset] == trials['fall_fixture', 3000, offset]

pdf = cairo.PDFSurface(str(HERE / 'initialization.pdf'), 250, 147)
pdf.set_metadata(cairo.PDF_METADATA_TITLE, 'DRISHTI AI synthetic clock trials')
ctx = cairo.Context(pdf)
ink = (.09, .16, .23)
blue = (.05, .32, .53)
orange = (.76, .32, .06)


def label(x, y, text, size=8, bold=False, center=True):
    ctx.select_font_face('DejaVu Sans', cairo.FONT_SLANT_NORMAL,
                         cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
    ctx.set_font_size(size)
    ctx.set_source_rgb(*ink)
    width = ctx.text_extents(str(text)).x_advance
    ctx.move_to(x - width / 2 if center else x, y)
    ctx.show_text(str(text))


def bar(x, bottom, height, filled):
    ctx.set_source_rgb(*(blue if filled else orange))
    ctx.set_line_width(1)
    ctx.rectangle(x - 4, bottom - height + .5, 8, height - 1)
    if filled:
        ctx.fill()
    else:
        ctx.stroke()


bar(15, 10, 8, True)
label(23, 9, 'Reset after construction', center=False)
bar(136, 10, 8, False)
label(144, 9, 'Reset before construction', center=False)
label(125, 25, 'Accepted observations out of 12', bold=True)
panels = [('motion_only', 3000, 'Motion only', '3 s'),
          ('motion_only', 10000, 'Motion only', '10 s'),
          ('fall_fixture', 3000, 'Low-body pose', '3 s and 10 s')]
for i, (name, interval, title, schedule) in enumerate(panels):
    mid = 43 + 82 * i
    label(mid, 40, title, bold=True)
    label(mid, 50, schedule)
    for tick in (0, 6, 12):
        ctx.set_source_rgb(.72, .76, .8)
        ctx.set_line_width(.5)
        ctx.move_to(mid - 38, 117 - 4.5 * tick)
        ctx.rel_line_to(76, 0)
        ctx.stroke()
    for j, offset in enumerate(offsets):
        x = mid + (j - 1) * 26
        label(x, 128, offset)
        for k, count in enumerate(trials[name, interval, offset]):
            bx = x + (k - .5) * 10
            if count:
                bar(bx, 117, count * 4.5, k == 0)
            ctx.set_source_rgb(1, 1, 1)
            ctx.rectangle(bx - 5, 107 - count * 4.5, 10, 8)
            ctx.fill()
            label(bx, 114 - count * 4.5, count, 7)
label(125, 144, 'Simulated clock offset (sampling intervals)')
pdf.finish()
