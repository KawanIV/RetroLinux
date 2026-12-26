#!/usr/bin/python3
"""Offscreen Cairo review of actual native backend rows and SDL layout constants.
Not an SDL screenshot; tests/preview.sh generates the real launcher captures."""
import contextlib, io, os, re, runpy, sys, tempfile
from pathlib import Path
from unittest.mock import patch
import cairo
ROOT=Path(__file__).resolve().parents[1]
BIN=ROOT/"config/includes.chroot/usr/local/bin"
sys.path.insert(0,str(BIN))
import retrolinux_surfaces as s
import retrolinux_categories as cats
import retrolinux_diagnostic_full as full
import retrolinux_profiles as p
from datetime import datetime
W,H=1280,720
def bg(c,tabs=False):
    for y in range(0,720,12):
        t=y/720;color=(int(227+21*t)<<16)|(int(229+20*t)<<8)|int(235+17*t)
        s.rect(c,0,y,1280,12,color)
    s.brand(c,60,19,48);s.text(c,"R12.2",228,49,18,"text")
    if tabs:
        for x,t in ((500,"Início"),(650,"Apps"),(770,"Configurações")):s.text(c,t,x,47,22,"text")
        s.rect(c,788,65,114,6,"lime")
    else:s.text(c,"Configurações",570,49,22,"text")
    s.rect(c,1087,10,180,52,"panel");s.text(c,"Jogador",1140,44,21,"text")
    s.rect(c,1093,16,40,40,"green")
    s.rect(c,0,653,1280,67,0xe0e3eb)
    s.text(c,"← ↑ ↓ →   Navegar",44,696,18,"text")
    for x,k,l in ((1030,"A","Selecionar"),(1174,"B","Voltar")):
        s.ellipse(c,x+13,688,12,12,"lime");s.text(c,k,x+7,694,18,"dark",True);s.text(c,l,x+31,694,18)
def wrap(c,text,x,y,width,size=19,color="muted"):
    c.select_font_face("Liberation Sans");c.set_font_size(size)
    line=""
    for word in text.split():
        new=(line+" "+word).strip()
        if line and c.text_extents(new).x_advance>width:s.text(c,line,x,y,size,color,width=width);y+=29;line=word
        else:line=new
    if line:s.text(c,line,x,y,size,color,width=width)
def native(c,title,rows,selected=0,options=None):
    bg(c);s.text(c,title,88,138,31,"text",True)
    s.rect(c,712,174,480,437,"panel")
    if not rows:return
    offset=max(0,selected-7)
    for i,(key,label,value,desc,kind) in enumerate(rows[offset:offset+8]):
        y=174+55*i;active=i+offset==selected;fg="white" if active else "text"
        s.rect(c,88,y,610,51,"green" if active else "white")
        s.text(c,label,104,y+32,18,fg,width=325)
        s.text(c,value,431,y+32,18,"white" if active else "muted",width=226)
        if kind in ("choice","page"):
            if kind=="choice":s.line(c,671,y+24,676,y+29,fg,2);s.line(c,676,y+29,681,y+24,fg,2)
            else:s.line(c,673,y+21,679,y+26,fg,2);s.line(c,679,y+26,673,y+31,fg,2)
    _,label,value,desc,_=rows[selected]
    s.text(c,"Configuração atual",736,220,24,"text")
    s.text(c,label,736,286,21,"text",width=440)
    s.text(c,value,736,330,24,"green",width=440)
    wrap(c,desc,736,400,420)
    if options:
        n=min(6,len(options));y=min(174+55*(selected-offset)+51,618-(44*n+12))
        s.rect(c,291,y+6,412,44*n+12,"edge");s.rect(c,286,y,412,44*n+12,"edge");s.rect(c,288,y+2,408,44*n+8,"white")
        for j,(_,l,v,_,_) in enumerate(options[:6]):
            yy=y+6+44*j;active=j==0;s.rect(c,292,yy,400,42,"green" if active else "white")
            s.ellipse(c,311,yy+21,8,8,"white" if active else "muted")
            s.ellipse(c,311,yy+21,6,6,"green" if active else "white")
            if v=="Atual":s.ellipse(c,311,yy+21,3,3,"white" if active else "green")
            s.text(c,l,328,yy+28,18,"white" if active else "text",width=350)
def capture(m,page):
    out=io.StringIO()
    with contextlib.redirect_stdout(out):m["rows"](page)
    return [tuple((l.split("\t")+[""]*5)[:5]) for l in out.getvalue().splitlines()]
def choices(m,page,key):
    out=io.StringIO()
    with contextlib.redirect_stdout(out):m["select_rows"](page,key)
    return [tuple((l.split("\t")+[""]*5)[:5]) for l in out.getvalue().splitlines()]
def surface(pairs,path):
    im=cairo.ImageSurface(cairo.FORMAT_ARGB32,W*2,H*((len(pairs)+1)//2));c=cairo.Context(im)
    for i,fn in enumerate(pairs):
        c.save();c.translate((i%2)*W,(i//2)*H);fn(c);c.restore()
    im.write_to_png(str(path))
def main(dest):
    # Show all available category paths with synthetic hardware-presence flags,
    # not data collected from the user's computer or a real boot.
    with tempfile.TemporaryDirectory() as h,patch.dict(os.environ,{"HOME":h}):
        m=runpy.run_path(str(BIN/"retrolinux-native"))
        fixture={"schema":1,"release":"R12.2","id":"a"*32,"date":"2026-12-26T13:00:00-03:00","sections":{"hardware":{"cpu_model":"Hardware de demonstração","logical_cpus":4},"drivers":{"pci":[],"usb":[]},"memory":{"MemTotal":5948444,"MemAvailable":5200000},"pressure":{},"benchmark":{"ui_animation_p95_ms":3.7,"ui_mean_ms":2.8},"storage":{"free_mib":20480},"video":{},"stability":None}}
        fixture["health"]=full.health(fixture["sections"])
        p.atomic(full.store()/(fixture["id"]+".json"),__import__("json").dumps(fixture))
        src=(ROOT/"src/dashboard.hpp").read_text();block=src.split("std::vector<Tile> settingTiles()const{",1)[1].split("SDL_Rect consoleTile",1)[0]
        layout=[(tuple(map(int,x[:4])),x[4],x[5]) for x in re.findall(r'\{\{(\d+),(\d+),(\d+),(\d+)\},"([^"]+)","([^"]+)"\}',block)]
        layout=[entry for entry in layout if entry[2]!="energy"]
        assert len(layout)==8
        # Exact category geometry, labels, theme and selected state from code.
        def dashboard(c):
            bg(c,True)
            glyphs=["chip","monitor","wifi","controller","game","image","diag","install"]
            for i,(q,l,k) in enumerate(layout):
                x,y,w,h=q;color="lime" if i==0 else "green"
                s.rect(c,x,y,w,h,color)
                # Original line glyphs; same semantic symbol as the SDL renderer.
                c.save();c.translate(x+w/2-30,y+(h-90)/2);c.set_source_rgb(1,1,1);c.set_line_width(4)
                if i==2:
                    for radius in (12,23,34):c.arc(30,43,radius,3.88,5.55);c.stroke()
                    c.arc(30,43,3,0,6.29);c.fill()
                elif i in (0,1,5,6,7):
                    c.rectangle(7,6,46,35);c.stroke()
                    if i==0:
                        for a in range(4):
                            c.move_to(3,12+a*8);c.line_to(7,12+a*8);c.move_to(53,12+a*8);c.line_to(57,12+a*8)
                        c.stroke()
                    elif i==6:
                        c.move_to(12,26);c.line_to(22,26);c.line_to(27,14);c.line_to(34,32);c.line_to(39,24);c.line_to(48,24);c.stroke()
                    else:c.move_to(30,42);c.line_to(30,48);c.move_to(18,48);c.line_to(42,48);c.stroke()
                else:
                    c.rectangle(7,10,46,30);c.stroke();c.move_to(14,24);c.line_to(28,24);c.move_to(21,17);c.line_to(21,31);c.stroke()
                    for a,b in ((41,21),(46,27)):c.arc(a,b,3,0,6.29);c.fill()
                c.restore();s.text(c,l,x+13,y+h-24,26 if h>=200 else 21,"white",width=w-26)
        im=cairo.ImageSurface(cairo.FORMAT_ARGB32,W,H);dashboard(cairo.Context(im));im.write_to_png(str(dest/"RetroLinux-R12.2-Tela-B.png"))
        original=cats.category_rows
        def category_fixture(page,row,**kwargs):return original(page,row,live=False,has_wifi=True,has_bt=True)
        with patch.object(cats,"category_rows",category_fixture):
            pages=[(l,capture(m,k)) for q,l,k in layout]
        def f(title,rows):return lambda c:native(c,title,rows)
        surface([f(*x) for x in pages[:4]],dest/"RetroLinux-R12.2-Submenus-1.png")
        surface([f(*x) for x in pages[4:]],dest/"RetroLinux-R12.2-Submenus-2.png")
        report=capture(m,"report-last")
        history=capture(m,"report-history")
        opts=choices(m,"game-video","game-display")
        surface([f("Último diagnóstico",report),f("Histórico de diagnósticos",history),lambda c:native(c,"Escala dos jogos",capture(m,"game-video"),0,opts),f("Exportar relatório",capture(m,"report-export"))],dest/"RetroLinux-R12.2-Diagnostico-e-seletores.png")
if __name__=="__main__":main(Path(sys.argv[1]))
