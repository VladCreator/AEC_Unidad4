#!/usr/bin/env python3
"""Genera F07 desde la transcripción, sin iconos ni marcas de AI."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import textwrap

src=Path('docs/evidencias_u4/raw/3_conversacion.txt')
out=Path('docs/evidencias_u4/figuras/F07_conversacion.png')
lineas=[]
for raw in src.read_text(encoding='utf-8').splitlines():
    linea=raw.strip()
    if not linea:
        continue
    for icono in ('👤','🔧','⏸','✅','🤖'):
        linea=linea.replace(icono,'').strip()
    if not linea:
        continue
    for i,parte in enumerate(textwrap.wrap(linea, width=145, subsequent_indent='  ', break_long_words=False, break_on_hyphens=False)):
        lineas.append(parte)

W=1736; pad=38; lh=28
H=pad*2+lh*max(1,len(lineas))
img=Image.new('RGB',(W,H),'#2b2b2b'); d=ImageDraw.Draw(img)
try:
    f=ImageFont.truetype('/System/Library/Fonts/Menlo.ttc',19)
except Exception:
    f=ImageFont.truetype('/System/Library/Fonts/Supplemental/Courier New.ttf',19)
y=pad
for l in lineas:
    d.text((pad,y),l,font=f,fill='#d8d8d8')
    y+=lh
img.save(out)
print(out, img.size, len(lineas), 'líneas')
