#!/usr/bin/env python3
"""Genera F03 y F04 con alineación limpia para el reporte U4."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import math

OUT=Path('docs/evidencias_u4/figuras'); OUT.mkdir(exist_ok=True)
try:
    FB='/System/Library/Fonts/Supplemental/Arial Bold.ttf'
    FR='/System/Library/Fonts/Supplemental/Arial.ttf'
    font_t=ImageFont.truetype(FB,34)
    font_h=ImageFont.truetype(FB,24)
    font_b=ImageFont.truetype(FB,20)
    font=ImageFont.truetype(FR,18)
    font_s=ImageFont.truetype(FR,16)
except Exception:
    font_t=font_h=font_b=font=font_s=ImageFont.load_default()

AZUL=(31,56,100); AZUL_C=(217,226,243); VERDE=(226,239,218); GRIS=(242,242,242); AMAR=(255,242,204); TEXTO=(35,35,35); ROJO=(190,50,40)


def box(d, xy, text, fill=AZUL_C, outline=AZUL, f=font, radius=12, width=2):
    d.rounded_rectangle(xy, radius=radius, fill=fill, outline=outline, width=width)
    x0,y0,x1,y1=xy
    lines=text.split('\n')
    heights=[d.textbbox((0,0),l,font=f)[3] for l in lines]
    total=sum(heights)+4*(len(lines)-1)
    y=y0+(y1-y0-total)/2
    for l,h in zip(lines,heights):
        w=d.textbbox((0,0),l,font=f)[2]
        d.text((x0+(x1-x0-w)/2,y),l,font=f,fill=TEXTO)
        y+=h+4


def arrow(d, pts, color=AZUL, width=3):
    for a,b in zip(pts[:-1],pts[1:]):
        d.line((a[0],a[1],b[0],b[1]), fill=color, width=width)
    x1,y1=pts[-2]; x2,y2=pts[-1]
    ang=math.atan2(y2-y1,x2-x1)
    for a in (ang+2.7, ang-2.7):
        d.line((x2,y2,x2+13*math.cos(a),y2+13*math.sin(a)),fill=color,width=width)


def label(d, x,y,text,color=TEXTO,f=font_s):
    d.text((x,y),text,font=f,fill=color)

# ── F03 ──────────────────────────────────────────────────────────────────────
img=Image.new('RGB',(2400,1320),'white'); d=ImageDraw.Draw(img)
d.text((55,28),'F03 | Arquitectura actual (n8n) vs propuesta (LangGraph)',font=font_t,fill=AZUL)
d.text((55,78),'La propuesta coincide con el grafo del código. n8n queda como sistema actual para comparar.',font=font_s,fill=(80,80,80))

# Paneles
d.rounded_rectangle((45,120,1180,1260),radius=18,outline=(130,130,130),width=2)
d.rounded_rectangle((1220,120,2355,1260),radius=18,outline=AZUL,width=3)
d.text((70,145),'ACTUAL · n8n de la Unidad 3',font=font_h,fill=(90,90,90))
d.text((1245,145),'PROPUESTO · LangGraph de la Unidad 4',font=font_h,fill=AZUL)

# Actual: tres hileras alineadas
# fila 1
box(d,(80,220,290,310),'Formulario\nn8n',fill=GRIS,outline=(120,120,120),f=font)
box(d,(350,220,560,310),'Preparar\ndatos',fill=GRIS,outline=(120,120,120),f=font)
box(d,(620,220,830,310),'Banco de\npreguntas',fill=GRIS,outline=(120,120,120),f=font)
box(d,(890,220,1110,310),'Validar\nlista',fill=GRIS,outline=(120,120,120),f=font)
arrow(d,[(290,265),(350,265)]); arrow(d,[(560,265),(620,265)]); arrow(d,[(830,265),(890,265)])
# fila 2
box(d,(80,430,290,520),'Open-Meteo\n(clima)',fill=ROJO,outline=(160,80,60),f=font)
box(d,(350,430,560,520),'Coordinador\nGemini',fill=GRIS,outline=(120,120,120),f=font)
box(d,(620,430,830,520),'Evaluador\nGemini',fill=GRIS,outline=(120,120,120),f=font)
box(d,(890,430,1110,520),'Analítico\nGemini',fill=GRIS,outline=(120,120,120),f=font)
# validar -> open-meteo (codo limpio por arriba de fila 2)
arrow(d,[(1000,310),(1000,380),(185,380),(185,430)])
arrow(d,[(290,475),(350,475)]); arrow(d,[(560,475),(620,475)]); arrow(d,[(830,475),(890,475)])
# fila 3
box(d,(350,650,560,740),'Aprobación\nhumana',fill=GRIS,outline=(120,120,120),f=font)
box(d,(620,650,830,740),'Google\nSheets',fill=GRIS,outline=(120,120,120),f=font)
arrow(d,[(1000,520),(1000,610),(455,610),(455,650)])
arrow(d,[(560,695),(620,695)])
d.text((80,850),'Problemas del flujo actual:',font=font_b,fill=(90,90,90))
for i,t in enumerate(['• 26 nodos y tres agentes para una tarea acotada.',
                      '• Open-Meteo no cambia la calificación.',
                      '• Sin estado persistente, política testeable ni trazas por caso.']):
    d.text((95,890+i*32),t,font=font_s,fill=(90,90,90))

# Propuesto
box(d,(1260,220,1480,310),'Payload\ndel n8n',fill=AZUL_C,f=font)
box(d,(1540,220,1760,310),'Validar\nLista_Oficial',fill=AZUL_C,f=font)
box(d,(1820,220,2040,310),'Agente\nGemini',fill=VERDE,f=font)
arrow(d,[(1480,265),(1540,265)]); arrow(d,[(1760,265),(1820,265)])
box(d,(1540,440,2040,550),'Herramientas\nSheets · cálculo · patrones\nregistro · notificación',fill=AZUL_C,f=font)
arrow(d,[(1930,310),(1930,440)])
box(d,(1540,690,1780,800),'Pausa de aprobación\n(nivel 3)',fill=AMAR,outline=(180,140,40),f=font)
box(d,(1840,690,2080,800),'Sheets / Resend\nMCP',fill=AZUL_C,f=font)
arrow(d,[(1660,550),(1660,690)])
arrow(d,[(1780,745),(1840,745)])
d.text((1260,850),'Ventajas de la propuesta:',font=font_b,fill=(20,80,30))
for i,t in enumerate(['• Dos nodos: agente y herramientas.',
                      '• La pausa de aprobación (interrupt) se activa antes de una acción de nivel 3.',
                      '• Memoria en SQLite, política en código y trazas en LangSmith.']):
    d.text((1275,890+i*32),t,font=font_s,fill=(20,80,30))
img.save(OUT/'F03_arquitectura.png')

# ── F04 ──────────────────────────────────────────────────────────────────────
img=Image.new('RGB',(1800,1000),'white'); d=ImageDraw.Draw(img)
d.text((55,30),'F04 | Grafo real del agente',font=font_t,fill=AZUL)
d.text((55,80),'Dos nodos y una pausa de aprobación dentro de herramientas. No hay nodos que no existan en el código.',font=font_s,fill=(80,80,80))
box(d,(100,350,330,450),'__start__\n(payload)',fill=GRIS,outline=(120,120,120),f=font_b)
box(d,(600,350,900,450),'agente\nGemini + política',fill=VERDE,f=font_b)
box(d,(1150,350,1450,450),'herramientas\n5 herramientas + pausa',fill=AZUL_C,f=font_b)
box(d,(1150,700,1450,800),'__end__\n(respuesta)',fill=GRIS,outline=(120,120,120),f=font_b)
arrow(d,[(330,400),(600,400)])
arrow(d,[(900,375),(1150,375)])
arrow(d,[(1150,425),(900,425)])
arrow(d,[(1300,450),(1300,700)])
label(d,935,330,'pide herramienta',color=AZUL)
label(d,935,440,'devuelve resultado',color=AZUL)
d.text((100,580),'La pausa de aprobación (interrupt) detiene la acción antes de ejecutarla,\nguarda el estado y espera un “aprobar” o “rechazar”. No es un error.',font=font_s,fill=(60,60,60))
img.save(OUT/'F04_grafo.png')
print('OK:',OUT/'F03_arquitectura.png',OUT/'F04_grafo.png')
