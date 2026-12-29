"""Film drawing primitives adapted from rbajaj5/assured-speech-translation."""
from functools import lru_cache
from pathlib import Path

import freetype
import numpy as np
import uharfbuzz as hb
from PIL import Image, ImageDraw, ImageFont
F=24
W,H=1920,1080
SR=48000
BOLD="segoeuib.ttf"
REG="segoeui.ttf"
SEMI="seguisb.ttf"
MONO="consolab.ttf"
FONTS=Path("C:/Windows/Fonts")
BG="#10191b"
EDGE="#304650"
WHITE="#f5f6ed"
SUB="#aec4ca"
A="#60e0bd"
B="#b8c5ff"
ALERT="#ff977d"
GOLD="#ffd17d"

@lru_cache(None)
def font(size,family):
    return ImageFont.truetype(str(FONTS/family),size)

@lru_cache(None)
def shape(s,px,path,index=0,direction=None):
    raw=path.read_bytes()
    face=hb.Face(raw,index)
    hf=hb.Font(face)
    hf.scale=(px*64,px*64)
    buf=hb.Buffer()
    buf.add_str(s)
    buf.guess_segment_properties()
    if direction:
        buf.direction=direction
    hb.shape(hf,buf)
    ft=freetype.Face(str(path),index=index)
    ft.set_pixel_sizes(0,px)
    width=sum(pos.x_advance for pos in buf.glyph_positions)//64+3*px
    m=np.zeros((px*7,width),dtype="uint8")
    pen=px
    for info,pos in zip(buf.glyph_infos,buf.glyph_positions):
        assert info.codepoint!=0
        ft.load_glyph(info.codepoint,freetype.FT_LOAD_RENDER)
        g=ft.glyph
        bm=g.bitmap
        if bm.rows:
            a=np.array(bm.buffer,dtype="uint8").reshape((bm.rows,bm.pitch))[:,:bm.width]
            xx=round(pen+pos.x_offset/64)+g.bitmap_left
            yy=round(px*4-pos.y_offset/64)-g.bitmap_top
            part=m[yy:yy+bm.rows,xx:xx+bm.width]
            np.maximum(part,a,out=part)
        pen+=pos.x_advance/64
    im=Image.fromarray(m)
    return im.crop(im.getbbox())

def txt(d,x,y,s,size,c=WHITE,f=SEMI,w=None,align="lm"):
    s=str(s)
    if w is None:
        w=(W-64-x if align=="lm" else W-140)
    while d.textlength(s,font=font(size,f))>w:
        size-=1
        assert size>=22,s
    d.text((int(x),int(y)),s,font=font(size,f),anchor=align,fill=c)

def line(d,x,y,u,v,col=EDGE,width=2):
    d.line((x,y,u,v),fill=col,width=width)

def bg(section,source="URDU    /    ENGLISH"):
    im=Image.new("RGB",(W,H),BG)
    d=ImageDraw.Draw(im)
    for i,v in enumerate((13,27,41,19,35,21,10)):
        line(d,84+i*10,64-v/2,84+i*10,64+v/2,A,6)
    txt(d,170,63,"HINDUSTANI SPEECH LAB",28,WHITE,BOLD)
    txt(d,590,64,section,27,SUB,MONO)
    txt(d,1838,64,source,26,SUB,SEMI,530,"rm")
    line(d,80,115,1840,115)
    d.rectangle((0,916,W,H),fill="#081010")
    return im


def rtl(NAST,im,x,y,s,size,color,maxw=810,direction=None):
    while True:
        m=shape(s,size,NAST,direction=direction)
        if m.width<=maxw: break
        size-=2
        assert size>=29
    im.paste(color,(x-m.width,round(y-m.height/2),x,round(y-m.height/2)+m.height),m)
