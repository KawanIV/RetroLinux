"""Shared Cairo drawing for live GTK surfaces and deterministic PNG captures.
No screenshot mockups: the DrawingArea and the offscreen export call the same functions.
"""
from pathlib import Path
import math
from functools import lru_cache
import retrolinux_profiles as p
import retrolinux_emblems as emblem_art
from retrolinux_stats import duration

PALETTE={"bg":0xf5f6fa,"panel":0xe1e4eb,"white":0xffffff,"text":0x1c2023,"muted":0x525860,
         "green":0x387900,"lime":0x84cc00,"edge":0xbec3cc,"dark":0x192d23,"disabled":0x8b929a}
LOGO=Path(__file__).resolve().parents[2]/"share/retrolinux/logo.png"
AVATAR_COUNT=64
GUIDE_SIZE=(760,514)
ACTIONS=(
 ("continue","Continuar jogando","play"),("save","Salvar estado","save"),("load","Carregar estado","load"),
 ("shot","Capturar imagem","camera"),("achievements","Conquistas","star"),
 ("volumeup","Aumentar volume","sound"),("volumedown","Diminuir volume","sound"),("exit","Sair do jogo","exit"))
PROFILE_ACTIONS=(("profile","Trocar de perfil","person"),("achievements","Conquistas","star"),("continue","Continuar jogando","play"))
def rows(tab):return PROFILE_ACTIONS if tab=="profile" else ACTIONS
def rgb(v):
    if isinstance(v,str):v=PALETTE[v]
    return ((v>>16&255)/255,(v>>8&255)/255,(v&255)/255)
def shade(v,n):
    return sum(int(c*n/100)<<s for c,s in (((v>>16)&255,16),((v>>8)&255,8),(v&255,0)))
def rect(c,x,y,w,h,color):
    c.set_source_rgb(*rgb(color));c.rectangle(x,y,w,h);c.fill()
def stroke(c,x,y,w,h,color,line=1):
    c.set_source_rgb(*rgb(color));c.set_line_width(line);c.rectangle(x+.5,y+.5,w-1,h-1);c.stroke()
def text(c,value,x,y,size=18,color="text",bold=False,width=None):
    import cairo
    c.save();c.select_font_face("Liberation Sans",cairo.FONT_SLANT_NORMAL,cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL);c.set_font_size(size)
    value=str(value).replace("\n"," ").replace("\r"," ")
    if width is not None:
        # Keep the label inside the rectangle, including long profile names.
        c.rectangle(x,y-size-3,max(0,width),size+10);c.clip()
        while value and c.text_extents(value).x_advance>width:
            value=value[:-1]
    c.set_source_rgb(*rgb(color));c.move_to(x,y);c.show_text(value);c.restore()
def ellipse(c,x,y,rx,ry,color):
    c.save();c.translate(x,y);c.scale(rx,ry);c.arc(0,0,1,0,math.tau);c.restore();c.set_source_rgb(*rgb(color));c.fill()
def line(c,x1,y1,x2,y2,color,width=2):
    c.set_source_rgb(*rgb(color));c.set_line_width(width);c.move_to(x1,y1);c.line_to(x2,y2);c.stroke()
def logo(c,x,y,size):
    import cairo
    try:
        im=cairo.ImageSurface.create_from_png(str(LOGO))
        c.save();c.translate(x,y);c.scale(size/im.get_width(),size/im.get_height());c.set_source_surface(im,0,0);c.paint();c.restore()
    except (OSError,cairo.Error):
        rect(c,x,y,size,size,"green")
def brand(c,x,y,size=32):
    logo(c,x,y,size)
    text(c,"Retro",x+size+8,y+size*.70,21,"text",True)
    text(c,"Linux",x+size+63,y+size*.70,21,"green",True)
def avatar_values(pid=None):
    return emblem_art.load(pid)
@lru_cache(maxsize=1)
def emblem_atlas():
    import cairo
    return cairo.ImageSurface.create_from_png(str(emblem_art.ATLAS))
def draw_avatar(c,a,x,y,w,h):
    import cairo
    index=emblem_art.normalize(a)
    try:sprite=emblem_atlas()
    except (OSError,cairo.Error):
        ellipse(c,x+w/2,y+h/2,min(w,h)/2,min(w,h)/2,"dark");return
    size=min(w,h)
    c.save();c.translate(x+(w-size)/2,y+(h-size)/2);c.rectangle(0,0,size,size);c.clip()
    c.scale(size/32,size/32);c.set_source_surface(sprite,-(index%8)*32,-(index//8)*32)
    c.get_source().set_filter(cairo.FILTER_NEAREST);c.paint();c.restore()
def avatar_png(pid=None,size=128,values=None):
    import cairo,io
    im=cairo.ImageSurface(cairo.FORMAT_ARGB32,size,size);draw_avatar(cairo.Context(im),avatar_values(pid) if values is None else values,0,0,size,size)
    b=io.BytesIO();im.write_to_png(b);return b.getvalue()
def icon(c,key,x,y,color):
    import cairo
    c.save();c.translate(x,y);c.set_source_rgb(*rgb(color));c.set_line_width(2);c.set_line_cap(cairo.LINE_CAP_ROUND);c.set_line_join(cairo.LINE_JOIN_ROUND)
    def path(points,close=False):
        c.move_to(*points[0])
        for q in points[1:]:c.line_to(*q)
        if close:c.close_path()
        c.stroke()
    if key=="play":
        path([(5,2),(20,11),(5,20)],True)
    elif key in ("save","load"):
        c.rectangle(2,2,19,18);c.stroke();path([(7,2),(7,9),(16,9),(16,2)]);path([(7,20),(7,15),(16,15),(16,20)])
    elif key=="camera":
        c.rectangle(2,6,20,14);c.stroke();c.arc(12,13,4,0,math.tau);c.stroke();path([(6,6),(8,3),(15,3),(17,6)])
    elif key=="star":
        pts=[(12+(10 if i%2==0 else 4.5)*math.cos(-math.pi/2+i*math.pi/5),12+(10 if i%2==0 else 4.5)*math.sin(-math.pi/2+i*math.pi/5)) for i in range(10)];path(pts,True)
    elif key=="person":
        c.arc(12,6,4,0,math.tau);c.stroke();c.arc(12,20,8,math.pi,math.tau);c.stroke()
    elif key=="sound":
        path([(2,9),(7,9),(13,3),(13,20),(7,14),(2,14)],True);c.arc(13,12,8,-.8,.8);c.stroke()
    elif key=="exit":
        path([(9,2),(3,2),(3,21),(9,21)]);path([(9,12),(22,12),(17,7)]);path([(22,12),(17,17)])
    c.restore()
def guide_rects(tab):
    result=[("tab:game",(18,99,174,43)),("tab:profile",(18,148,174,43))]
    result.extend((k,(216,99+i*43,522,39)) for i,(k,_,_) in enumerate(rows(tab)))
    return result
def hit(rects,x,y):
    for name,(a,b,w,h) in rects:
        if a<=x<a+w and b<=y<b+h:return name
    return None
def draw_player_status(c,players):
    for i in range(4):
        x=540+i*52;y=31;item=players[i] if i<len(players) else None
        ellipse(c,x,y,19,19,"edge")
        ellipse(c,x,y,16,16,"panel")
        if item:
            if item.get("avatar") is not None:draw_avatar(c,item["avatar"],x-13,y-13,26,26)
            else:
                ellipse(c,x,y-5,5,5,"muted")
                ellipse(c,x,y+6,9,6,"muted")
            c.set_source_rgb(*rgb("green"));c.set_line_width(4)
            angle=-math.pi/2+i*math.pi/2
            c.arc(x,y,19,angle+.2,angle+1.36);c.stroke()
        text(c,"P"+str(i+1),x-8,65,12,"green" if item else "muted",True)
        if item and item.get("power", -1) in (0,1,2,3,4,5):
            bars={0:0,1:1,2:2,3:3,4:3,5:3}[item["power"]]
            for j in range(3):rect(c,x-7+j*5,50,4,4,"green" if j<bars else "edge")
def draw_guide(c,tab="game",selected=0,hardcore=False,name="Jogador",avatar=None,message="",stats=None,session_seconds=None,players=None,clock_text=None,player=0):
    stats=stats or {}
    W,H=GUIDE_SIZE
    rect(c,0,0,W,H,"bg");rect(c,0,0,W,77,"panel");brand(c,20,20,37)
    text(c,"Menu rápido",206,45,25,"text",True)
    if clock_text:text(c,clock_text,435,45,20,"text",True,76)
    if players:draw_player_status(c,players)
    else:text(c,"Em jogo",650,45,18,"green",True,95)
    rect(c,0,77,208,H-128,"panel")
    for i,(key,label) in enumerate((("game","Jogo"),("profile","Perfil"))):
        y=99+i*49;rect(c,18,y,174,43,"green" if tab==key else "white")
        text(c,label,33,y+28,19,"white" if tab==key else "text",True)
    draw_avatar(c,avatar if avatar is not None else 0,27,215,156,156)
    text(c,name,29,395,18,"text",True,158)
    text(c,f"Perfil • P{player+1}",29,417,15,"muted",False,158)
    if stats:text(c,duration(stats.get("seconds",0))+" jogados",29,441,15,"muted",False,158)
    for i,(key,label,glyph) in enumerate(rows(tab)):
        y=99+i*43;disabled=hardcore and key in ("save","load");focus=i==selected and not disabled
        rect(c,216,y,522,39,"green" if focus else "panel" if disabled else "white")
        if focus:rect(c,216,y,5,39,"lime")
        col="white" if focus else "disabled" if disabled else "text"
        icon(c,glyph,232,y+8,col);text(c,label,270,y+26,18,col,focus,340)
        if disabled:text(c,"Hardcore",642,y+25,14,"muted",False,90)
    if tab=="profile":
        for i,(label,value) in enumerate((("Tempo de jogo",duration(stats.get("seconds",0))),("Jogos",str(stats.get("games",0))),("Sessões",str(stats.get("sessions",0))))):
            x=216+i*175;rect(c,x,239,170,62,"white");text(c,label,x+11,259,14,"muted",False,145);text(c,value,x+11,287,21,"green",True,146)
        for y,label,value in ((323,"Jogo favorito",stats.get("favorite","—")),(348,"Console favorito",stats.get("console","—")),(373,"Último jogo",stats.get("last","—"))):
            text(c,label,222,y,14,"muted",False,145);text(c,value,370,y,15,"text",False,360)
        ra=stats.get("ra")
        text(c,"Conquistas RA",222,400,14,"muted",False,145);text(c,(str(ra["achievements"]) if ra["achievements"]>=0 else "—")+" • "+str(ra["hardcore"])+" HC / "+str(ra["softcore"])+" SC" if ra else "Não sincronizado",370,400,15,"text",False,360)
        if session_seconds is not None:text(c,"Sessão atual: "+duration(session_seconds)+" • Multiplayer: "+duration(stats.get("multiplayer_seconds",0)),222,426,14,"green",True,500)
        text(c,"P1: troca aplicada ao sair." if player==0 else "A associação deste jogador é imediata.",222,448,14,"muted",False,510)
    if message:text(c,message,218,461,14,"muted",False,520)
    rect(c,0,H-48,W,48,"panel")
    ellipse(c,32,H-24,12,12,"green");text(c,"A",27,H-19,15,"white",True)
    text(c,"Selecionar",51,H-18,16)
    ellipse(c,184,H-24,12,12,0xa23e37);text(c,"B",179,H-19,15,"white",True)
    text(c,"Voltar",203,H-18,16)
    text(c,"← →  Jogo / Perfil",330,H-18,15,"muted")
    text(c,"F10 / Start + Select",550,H-18,15,"muted",False,198)
    stroke(c,0,0,W,H,"edge")
# Top bar used by PCManFM, Firefox and the native WebKit app.
TOOLBAR_H=62
def toolbar_layout(mode,width):
    buttons=([("return","‹  Voltar ao menu",174)] if mode!="webkit" else [("return","‹  Menu",110)])
    right=( [("games","Jogos",98),("downloads","Downloads",132),("import","Importar jogos",151),("archives","Abrir compactado",183)] if mode=="files" else
           [("downloads","Downloads",132),("close","Fechar navegador",174)] if mode=="browser" else
           [("downloads","Downloads",132),("close","Fechar app",140)] if mode=="webapp" else
           [("downloads","Downloads",132)] if mode=="webapp-lite" else
           [("back","‹ Anterior",104),("forward","Próxima ›",104),("reload","Atualizar",105),("downloads","Downloads",130)])
    # Fit narrow monitors: preserve every action, shrink labels with available width.
    if width<720:
        short={"return":"Menu","games":"Jogos","downloads":"Downloads","archives":"ZIP / RAR","import":"Importar","close":"Fechar","back":"‹","forward":"›","reload":"Atualizar"}
        buttons=[(k,short[k],w) for k,_,w in buttons];right=[(k,short[k],w) for k,_,w in right]
    scale=min(1,max(.15,(width-16-8*len(right))/(sum(v for _,_,v in buttons+right))))
    out=[];x=8
    for key,label,w in buttons:
        w=int(w*scale);out.append((key,label,(x,9,w,44)));x+=w+8
    x=width-8
    for key,label,w in reversed(right):
        w=int(w*scale);x-=w;out.append((key,label,(x,9,w,44)));x-=8
    return out
def draw_toolbar(c,mode,width,status="",hover=None):
    rect(c,0,0,width,TOOLBAR_H,"panel");rect(c,0,TOOLBAR_H-3,width,3,"green")
    layout=toolbar_layout(mode,width)
    for key,label,(x,y,w,h) in layout:
        main=key=="return";active=hover==key
        rect(c,x,y,w,h,"green" if main or active else "white")
        if not main:stroke(c,x,y,w,h,"edge")
        text(c,label,x+min(12,w*.1),y+28,16 if w>=100 else 13,"white" if main or active else "text",main,max(1,w-16))
    left=layout[0][2][0]+layout[0][2][2]+15
    right=min(q[0] for k,l,q in layout if k!="return")-12
    if right-left>=145:
        brand(c,left,14,31);left+=158
    if right-left>=55:text(c,status,left,38,17,"muted",False,right-left)
def export_png(path,kind,width=1280,**kwargs):
    import cairo
    w,h=GUIDE_SIZE if kind=="guide" else (width,TOOLBAR_H)
    surface=cairo.ImageSurface(cairo.FORMAT_ARGB32,w,h);c=cairo.Context(surface)
    if kind=="guide":draw_guide(c,**kwargs)
    else:draw_toolbar(c,kind,w,**kwargs)
    surface.write_to_png(str(path))
class ToolbarStatus:
    def __init__(self,area,value):self.area=area;self.value=value
    def set_text(self,value):self.value=value;self.area.queue_draw()
def toolbar_widget(mode,actions,caption):
    from gi.repository import Gtk,Gdk
    area=Gtk.DrawingArea();area.set_size_request(1,TOOLBAR_H);area.set_hexpand(True)
    status=ToolbarStatus(area,caption);hover=[None]
    area.add_events(Gdk.EventMask.BUTTON_PRESS_MASK|Gdk.EventMask.POINTER_MOTION_MASK|Gdk.EventMask.LEAVE_NOTIFY_MASK)
    def which(x,y):return hit([(key,q) for key,_,q in toolbar_layout(mode,area.get_allocated_width())],x,y)
    def draw(w,c):draw_toolbar(c,mode,w.get_allocated_width(),status.value,hover[0]);return False
    def move(w,e):
        key=which(e.x,e.y)
        if key!=hover[0]:hover[0]=key;area.queue_draw()
        return False
    def leave(*_):hover[0]=None;area.queue_draw();return False
    def click(w,e):
        if e.button==1:
            cb=actions.get(which(e.x,e.y))
            if cb:cb()
        return True
    area.connect("draw",draw);area.connect("motion-notify-event",move);area.connect("leave-notify-event",leave);area.connect("button-press-event",click)
    return area,status

# Compact, original profile picker used by the real controller overlay.
PICKER_SIZE=(620,380)
def draw_profile_picker(c,player,profiles,index=0):
    w,h=PICKER_SIZE;rect(c,0,0,w,h,'bg');rect(c,0,0,w,62,'panel')
    brand(c,18,14,34);text(c,f'Selecionar perfil • P{player+1}',232,39,23,'text',True)
    start=max(0,min(index-2,len(profiles)-4))
    for y,(pid,name,emblem) in enumerate(profiles[start:start+4]):
        row=start+y;top=77+y*56;focus=row==index
        rect(c,18,top,584,50,'green' if focus else 'white')
        draw_avatar(c,emblem,26,top+4,42,42);text(c,name,84,top+32,20,'white' if focus else 'text',True,470)
    text(c,'Perfil P1 será aplicado ao sair do jogo.' if player==0 else 'Associação local; a sessão do jogo será mantida.',22,320,15,'muted',width=580)
    rect(c,0,335,w,45,'panel');text(c,'↑ ↓  Navegar',22,363,16,'muted')
    text(c,'A / Enter  Confirmar',265,363,16,'green',True);text(c,'B / Esc  Cancelar',465,363,16,'muted')
def export_profile_picker(path,player,profiles,index=0):
    import cairo
    im=cairo.ImageSurface(cairo.FORMAT_ARGB32,*PICKER_SIZE);draw_profile_picker(cairo.Context(im),player,profiles,index);im.write_to_png(str(path))
