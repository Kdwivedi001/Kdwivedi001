"""Generate a photographic ASCII header and GIF. Usage: python generate_ascii.py portrait.png.
Requires Pillow and numpy. Font paths may be overridden with MONO_FONT and SANS_FONT.
No face generation, warping, or background removal. Glyph refresh preserves local density.
"""
from PIL import Image, ImageDraw, ImageFont, ImageOps
from pathlib import Path
import numpy as np, os, sys, math
from functools import lru_cache
OUT=Path(__file__).resolve().parent/'assets'; OUT.mkdir(exist_ok=True)
source=ImageOps.exif_transpose(Image.open(sys.argv[1])).convert('RGB')
w,h=source.size
# Preserve true geometry: crop to an editorial head-and-shoulders portrait.
# Original photograph's head is centered near x=.51, y=.35.
crop=source.crop((round(w*.15),round(h*.065),round(w*.87),round(h*.79)))
CW,CH=4,7; COLS=112; ROWS=round((crop.height/crop.width)*COLS*CW/CH)
PW,PH=COLS*CW,ROWS*CH
mono=os.getenv('MONO_FONT','/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf')
sans=os.getenv('SANS_FONT','/usr/share/fonts/opentype/inter/Inter-Regular.otf')
bold=os.getenv('SANS_BOLD_FONT','/usr/share/fonts/opentype/inter/Inter-SemiBold.otf')
def f(path,size): return ImageFont.truetype(path,size)
fm=f(mono,7)
# Measure actual glyph coverage rather than assuming an arbitrary density order.
charset=' .`^,:;~-_+!iIl|/\\tfjrxnuvczXYUJCLQ0OZmwqpdbkhao*#MW&8%B@$'
shapes=[]
for c in charset:
    tile=Image.new('L',(CW,CH)); d=ImageDraw.Draw(tile); d.text((0,-1),c,font=fm,fill=255)
    a=np.asarray(tile,dtype=float)/255
    shapes.append((a.mean(),c,tile))
shapes.sort(key=lambda p:p[0]); coverage=np.array([p[0] for p in shapes]); maxcov=coverage[-1]
px=np.array(crop.resize((COLS,ROWS),Image.Resampling.LANCZOS),dtype=float)/255
lum=px@np.array([.2126,.7152,.0722]); level=np.clip(lum,0,1)**.82
idx=np.abs(level[:,:,None]*maxcov-coverage[None,None,:]).argmin(axis=2)
# Tint glyph ink with photographic chroma while retaining true luminance.
# All displayed portrait pixels are glyphs, no photographic underlay.
portrait=Image.new('RGB',(PW,PH),'#111820')
alternate=portrait.copy()
for y in range(ROWS):
    for x in range(COLS):
        rgb=px[y,x]; l=lum[y,x]; chroma=rgb-l
        ink=np.clip(.73 + .22*l + chroma*.48,0,1)
        color=tuple(np.round(ink*255).astype(int))
        box=(x*CW,y*CH,(x+1)*CW,(y+1)*CH)
        j=int(idx[y,x]); portrait.paste(color,box,shapes[j][2])
        # Swap only to a near-identical ink-coverage glyph (same local tone).
        near=np.argsort(np.abs(coverage-coverage[j]))
        choices=[int(a) for a in near if a!=j and abs(coverage[a]-coverage[j])<.018]
        j2=choices[(x*17+y*13)%len(choices)] if choices and j>0 else j
        alternate.paste(color,box,shapes[j2][2])
lines=[''.join(shapes[j][1] for j in row).rstrip() for row in idx]
(OUT/'portrait-ascii.txt').write_text('\n'.join(lines)+'\n',encoding='utf-8')
portrait.save(OUT/'portrait-ascii.png')
W,H=1200, max(PH+110,560)
base=Image.new('RGB',(W,H),'#10151c'); d=ImageDraw.Draw(base)
d.rectangle((0,0,W-1,H-1),outline='#303a46',width=2)
d.line((32,49,W-32,49),fill='#303a46',width=1)
d.text((34,18),'K D W I V E D I  /  0 0 1',font=f(mono,15),fill='#a6b4c2')
d.text((W-34,18),'ENGINEERING PORTFOLIO',anchor='ra',font=f(mono,14),fill='#a6b4c2')
X=W-34-PW; Y=64
base.paste(portrait,(X,Y)); d.rectangle((X-1,Y-1,X+PW,Y+PH),outline='#374450',width=1)
d.line((X-22,64,X-22,H-30),fill='#303a46',width=1)
d.text((34,104),'Kanha',font=f(bold,74),fill='#f3f5f7')
d.text((34,187),'Dwivedi',font=f(bold,74),fill='#f3f5f7')
d.rectangle((35,293,87,296),fill='#82d8d0')
d.text((34,320),'Software engineering',font=f(sans,31),fill='#e1e7ee')
d.text((34,362),'Data analytics & financial markets',font=f(sans,27),fill='#aebbc9')
d.text((35,424),'Full-stack applications  /  analytical systems',font=f(sans,20),fill='#aebbc9')
d.text((35,456),'Equity and derivatives market knowledge',font=f(sans,20),fill='#aebbc9')
d.line((35,H-100,X-45,H-100),fill='#303a46',width=1)
d.text((35,H-79),'PYTHON  /  JAVA  /  SQL  /  EXCEL  /  F&O',font=f(mono,15),fill='#82d8d0')
d.text((35,H-49),'INDORE, INDIA   ·   github.com/Kdwivedi001',font=f(mono,13),fill='#9daab8')
d.text((X,Y+PH+10),'ASCII / PHOTOGRAPHIC LUMINANCE MAP',font=f(mono,12),fill='#a6b4c2')
base.save(OUT/'hero-preview.png')
# Subtle scan passes over the real character raster, leaving shapes unchanged.
# GIF frame delta is small: only a softly illuminated strip moves.
frames=[]; N=48
palette=base.quantize(colors=128,method=Image.Quantize.MEDIANCUT)
for k in range(N):
    im=base.copy(); scan= -35+(PH+70)*k/(N-1)
    p=np.asarray(portrait,dtype=float).copy(); yy=np.arange(PH)[:,None,None]
    band=np.exp(-((yy-scan)/13)**2)
    p=p+(np.asarray(alternate,dtype=float)-p)*band*.85
    weight=band*.12
    p=np.clip(p+(np.array([135,230,225])-p)*weight,0,255).astype('uint8')
    im.paste(Image.fromarray(p),(X,Y))
    frames.append(im.quantize(palette=palette,dither=Image.Dither.NONE))
frames[0].save(OUT/'ascii-hero.gif',save_all=True,append_images=frames[1:],duration=100,loop=0,optimize=True,disposal=1)
print(f'Portrait: {COLS}x{ROWS} characters. Header: {W}x{H}.')
