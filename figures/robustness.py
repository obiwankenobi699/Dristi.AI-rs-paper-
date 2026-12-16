"""Four views of the synthetic comparison, at IEEE column width."""
from pathlib import Path
import json
import cairo

base = Path(__file__).resolve().parent
data = json.loads((base.parent/'benchmarks/robustness-results.json').read_text())
rows = data['results']
quiet = {(r['level'], r['duration']): r['sums'] for r in rows if r['condition']=='quiet'}
blue, amber, ink = (.07,.30,.48), (.75,.31,.04), (.07,.12,.19)
pdf = cairo.PDFSurface(str(base/'robustness.pdf'), 250, 380)
c = cairo.Context(pdf)


def text(x, y, value, bold=False, middle=False):
    c.set_source_rgb(*ink)
    c.select_font_face('sans-serif', 0, int(bold))
    c.set_font_size(7.5)
    if middle:
        x -= c.text_extents(str(value)).x_advance/2
    c.move_to(x,y)
    c.show_text(str(value))


def bar(x,y,w,h,color):
    c.set_source_rgb(*color)
    c.rectangle(x,y,w,h)
    c.fill()


text(2,10,'A    Hits by motion level (12 s, 240 starts)',True)
for i,k in enumerate(['Original','Modified']):
    bar(48+i*90,16,10,6,[blue,amber][i])
    text(62+i*90,22,k)
levels = sorted({k[0] for k in quiet})
for i,m in enumerate(levels):
    x = 26+33*i
    for j,k in enumerate(['original','bounded']):
        n = quiet[m,12][k][1]
        bar(x-10+j*10,73-n/6,9,n/6,[blue,amber][j])
    text(x,83,f'{m/10:g}%',middle=True)
    text(x,30,str(quiet[m,12]['original'][1])+'/'+str(quiet[m,12]['bounded'][1]),middle=True)

text(2,101,'B    Hits vs. mean selected frames per run (2% change)',True)
for i in range(6):
    text(23+i*40,164,9+i,middle=True)
    bar(23+i*40,113,.4,42,(.8,.84,.87))
for j,key in enumerate(['original','bounded']):
    c.set_line_width(.9)
    c.set_source_rgb(*[blue,amber][j])
    for d in [3,6,12,24,60]:
        n,h = quiet[20,d][key][:2]
        x,y = 23+40*(n/240-9),154-40*h/240
        c.line_to(x,y)
        c.stroke_preserve()
        c.new_path()
        c.arc(x,y,2,0,6.284)
        c.fill()
        c.move_to(x,y)
    c.new_path()
text(1,116,"240")
text(9,154,"0")
text(2,179,'C    Hits in 400 trials per disturbance (2%, 12 s)',True)
for i,r in enumerate(rows[35:42]):
    y=190+i*12
    text(2,y+5,r['condition'].capitalize())
    a,b=[r['sums'][k][1] for k in ['original','bounded']]
    bar(51,y-2,a*.35,4,blue)
    bar(51,y+2,b*.35,4,amber)
    text(196,y+5,f'{a} / {b}')
text(2,286,'D    Additional hits per 240 starts with modified filter',True)
for j,d in enumerate([3,6,12,24,60]):
    x=50+j*43
    text(x+12,299,f'{d} s',middle=True)
    for i,m in enumerate(levels):
        y=303+i*10.5
        if not j:
            text(5,y+8,f'{m/10:g}%')
        diff=quiet[m,d]['bounded'][1]-quiet[m,d]['original'][1]
        bar(x-6,y,40,10,(.94,.96-.27*diff/168,.97-.55*diff/168))
        text(x+14,y+8,diff,middle=True)
pdf.finish()
