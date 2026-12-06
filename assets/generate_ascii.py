"""Build a looping ASCII hero GIF from a supplied portrait. Requires Pillow + numpy.
Usage: python generate_ascii.py portrait.png
Optional: set INTER_FONT and MONO_FONT to local font paths.
"""
from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageFilter
import numpy as np
import math, sys, os
from pathlib import Path
from functools import lru_cache

ROOT=Path(__file__).resolve().parent
OUT=ROOT/'assets'; OUT.mkdir(exist_ok=True)
source=Image.open(sys.argv[1]).convert('RGB')
w,h=source.size
# Framing tuned for the supplied head-and-shoulders portrait.
crop=source.crop((int(w*.17),int(h*.075),int(w*.83),int(h*.80)))
W,H=1000,420
COLS,ROWS=65,37
CW,CH=6,10
X,Y=580,25
mono=os.getenv('MONO_FONT','/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf')
inter=os.getenv('INTER_FONT','/usr/share/fonts/opentype/inter/Inter-Regular.otf')
bold=os.getenv('INTER_BOLD_FONT','/usr/share/fonts/opentype/inter/Inter-Bold.otf')
def font(path,size):
    try: return ImageFont.truetype(path,size)
    except OSError: return ImageFont.truetype('DejaVuSansMono.ttf',size)
fm=font(mono,10); fmono=font(mono,13); fsmall=font(mono,11); ftitle=font(bold,53); fsub=font(inter,19); fbody=font(inter,15)
px=np.array(crop.resize((COLS,ROWS),Image.Resampling.LANCZOS),dtype=float)/255
r,g,b=px.transpose(2,0,1); lum=.2126*r+.7152*g+.0722*b
# Blue-grey backdrop suppression, with a soft falloff around the portrait.
blue=(b-r); bg=np.clip((blue-.035)/.10,0,1)*np.clip((lum-.20)/.24,0,1)
mask=1-bg
# Avoid stray low-contrast glyphs at the boundaries.
val=np.clip((lum*.83+.14)*mask,0,1)
chars=' .:-=+*#%@'
idx=np.minimum((val*(len(chars)-1)).astype(int),len(chars)-1)
lines=[''.join(chars[j] for j in row).rstrip() for row in idx]
(OUT/'portrait-ascii.txt').write_text('\n'.join(lines)+'\n')
# Static visual system: midnight slate, cyan accent, fine keylines.
base=Image.new('RGB',(W,H),'#0b1019'); d=ImageDraw.Draw(base)
d.rounded_rectangle((1,1,W-2,H-2),radius=20,outline='#26374a',width=2)
for x in range(560,981,24): d.line((x,19,x,401),fill='#111e2c')
for y in range(20,402,24): d.line((560,y,980,y),fill='#111e2c')
d.line((549,25,549,395),fill='#27384a',width=1)
d.rounded_rectangle((29,29,190,55),radius=13,fill='#142632',outline='#245064')
d.ellipse((41,38,48,45),fill='#65e6c4')
d.text((56,35),'KDWIVEDI001 / ID',font=fsmall,fill='#b3e8f0')
d.text((30,82),'KANHA',font=ftitle,fill='#f1f5f9')
d.text((30,138),'DWIVEDI',font=ftitle,fill='#f1f5f9')
d.text((33,208),'Engineering at the intersection of',font=fsub,fill='#b0bece')
d.text((33,232),'technology, data & financial markets.',font=fsub,fill='#b0bece')
d.line((33,274,516,274),fill='#26374a')
for j,(n,label) in enumerate([('01','SOFTWARE ENGINEERING'),('02','EXCEL / DATA ANALYTICS'),('03','EQUITY / F&O MARKETS')]):
    yy=291+j*25; d.text((33,yy),n,font=fmono,fill='#63d7e6');d.text((66,yy),label,font=fmono,fill='#d3dfeb')
d.text((33,389),'BUILD WITH PURPOSE. ANALYZE WITH PRECISION.',font=fsmall,fill='#8093aa')
# Tiny border brackets around the portrait.
for xx,yy,sx,sy in [(565,16,1,1),(980,16,-1,1),(565,398,1,-1),(980,398,-1,-1)]:
    d.line((xx,yy,xx+sx*14,yy),fill='#3f8796',width=1);d.line((xx,yy,xx,yy+sy*14),fill='#3f8796',width=1)
@lru_cache(maxsize=1000)
def glyph(ch,level,hot):
    tile=Image.new('RGBA',(CW,CH)); draw=ImageDraw.Draw(tile)
    if hot: color=(min(255,75+level*10),min(255,151+level*6),min(255,167+level*5),255)
    else: color=(38+level*8,79+level*12,94+level*11,255)
    draw.text((0,-2),ch,font=fm,fill=color)
    return tile
frames=[]
N=54
for k in range(N):
    im=base.copy(); dr=ImageDraw.Draw(im)
    # Smooth, continuously moving scan; character morphs within the scan band.
    scan=(k/(N-1))*(ROWS+12)-6
    for yy in range(ROWS):
        distance=abs(yy-scan)
        for xx in range(COLS):
            j=int(idx[yy,xx]);
            if j==0: continue
            hot=distance<2.3
            if hot and j>1 and (xx*17+yy*13+k*7)%11<3:
                j=max(1,min(9,j+(-1 if (xx+k)%2 else 1)))
            im.paste(glyph(chars[j],int(min(15,2+j*1.4)),hot),(X+xx*CW,Y+yy*CH),glyph(chars[j],int(min(15,2+j*1.4)),hot))
    if 0<=scan<ROWS:
        sy=Y+int(scan*CH)
        dr.line((X-5,sy,X+COLS*CW,sy),fill='#327485',width=1)
    dr.rectangle((815,391,965,409),fill='#0b1019')
    dr.text((820,393),'ASCII / LIVE SCAN',font=fsmall,fill='#89c8d5')
    frames.append(im)
# Quantize to a common palette to avoid frame-to-frame color flicker.
palette=frames[20].quantize(colors=128,method=Image.Quantize.MEDIANCUT)
converted=[f.quantize(palette=palette,dither=Image.Dither.NONE) for f in frames]
converted[0].save(OUT/'ascii-hero.gif',save_all=True,append_images=converted[1:],duration=90,loop=0,optimize=True,disposal=1)
frames[21].save(OUT/'ascii-hero-preview.png')
print('Generated',OUT/'ascii-hero.gif')
