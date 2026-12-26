#!/usr/bin/python3
"""Cairo visual review, not SDL captures. Real backend with isolated demo data.
The in-game quick guide uses the same Cairo renderer as the live app."""
from pathlib import Path
import contextlib, importlib.util, io, json, os, re, runpy, sys, tempfile
from unittest.mock import patch
import cairo
spec=importlib.util.spec_from_file_location("previous",Path(__file__).with_name("preview-r12_2-backend.py"))
prev=importlib.util.module_from_spec(spec);spec.loader.exec_module(prev)
s,p,cats,full=prev.s,prev.p,prev.cats,prev.full
import retrolinux_stats as stats
import retrolinux_emblems as emblems
import retrolinux_r12 as r12
from datetime import datetime
W,H=1280,720
clock="17:42"
def ct(c,t,q,size=20,col="text",bold=False):
    x,y,w,h=q;c.save();c.select_font_face("Liberation Sans",0,1 if bold else 0);c.set_font_size(size)
    t=str(t)
    while t and c.text_extents(t).x_advance>w-8:t=t[:-1]
    e=c.text_extents(t);s.text(c,t,x+(w-e.x_advance)/2,y+(h-e.height)/2-e.y_bearing,size,col,bold);c.restore()
def badge(c,i,x,y,size):s.draw_avatar(c,i,x,y,size,size)
def header(c,title="Configurações",page=None,player=False):
    for y in range(0,720,4):
        t=y/720;s.rect(c,0,y,1280,4,(int(227+21*t)<<16)|(int(229+20*t)<<8)|int(235+17*t))
    s.brand(c,60,19,48);s.text(c,"R12.3",239,49,16)
    ct(c,clock,(928,16,76,45),18)
    s.stroke(c,1006,31,48,20,"muted");s.rect(c,1055,36,4,10,"muted");s.rect(c,1009,34,32,14,"green");ct(c,"76%",(1002,52,57,19),14,"muted")
    if page is not None:
        for j,l in enumerate(("Início","Apps","Configurações")):ct(c,l,(460+j*154,16,154,45),22)
        s.rect(c,480+page*154,65,114,6,"lime")
        for d in (-1,1):
            if not 0<=page+d<=2:continue
            x=12 if d<0 else 1220;q=(x,322,48,76);s.rect(c,*q,"panel");s.stroke(c,*q,"edge")
            a=x+24;s.line(c,a-d*7,348,a+d*6,360,"green",3);s.line(c,a+d*6,360,a-d*7,372,"green",3)
    else:ct(c,title,(350,15,620,53),22)
    if player:
        for i in range(4):
            x=1087+44*i;y=13
            s.ellipse(c,x+20,y+20,20,20,"edge");s.ellipse(c,x+20,y+20,16,16,"panel")
            if i<2:badge(c,[0,13][i],x+5,y+5,30)
            else:ct(c,str(i+1),(x+5,y+5,30,30),15,"muted")
            tx,ty=[(4,0),(23,0),(4,39),(23,39)][i];s.rect(c,x+tx,y+ty,13,3,"lime" if i<2 else "muted")
            s.text(c,"P"+str(i+1),x+1,y+58,13,"green" if i<2 else "muted")
    else:
        s.rect(c,1087,10,180,52,"panel");badge(c,0,1093,16,40);s.text(c,"Jogador",1140,44,21,width=118)
    s.rect(c,0,653,1280,67,0xe0e3eb);s.text(c,"Setas • Enter • Esc",44,696,18)
    if page is not None:s.text(c,"Q/E • PgUp/PgDn • Alternar página",355,696,16,"muted")
    if title=="Perfis":s.text(c,"F: Editar • F7: Estatísticas",420,696,16,"muted")
    for x,k,l in ((1030,"A","Usar perfil" if title=="Perfis" else "Selecionar"),(1174,"B","Voltar")):
        s.ellipse(c,x+13,688,12,12,"lime");ct(c,k,(x+1,676,24,24),16,"dark",True);s.text(c,l,x+31,694,16)
def glyph(c,key,x,y,col):
    if key=="power":
        c.save();c.set_source_rgb(*s.rgb(col));c.set_line_width(2.2);c.set_line_cap(cairo.LINE_CAP_ROUND);c.arc(x+12,y+12,8,-1.05,4.19);c.stroke();s.line(c,x+12,y+2,x+12,y+11,col,2.2);c.restore()
    elif key=="install":
        s.line(c,x+12,y+2,x+12,y+14,col,2);s.line(c,x+6,y+8,x+12,y+14,col,2);s.line(c,x+12,y+14,x+18,y+8,col,2)
        for x1,y1,x2,y2 in ((3,15,3,21),(3,21,21,21),(21,21,21,15)):s.line(c,x+x1,y+y1,x+x2,y+y2,col,2)
    elif key=="refresh":
        c.save();c.set_source_rgb(*s.rgb(col));c.set_line_width(2);c.arc(x+12,y+12,8,-1.2,4.8);c.stroke();c.restore()
        s.line(c,x+11,y+3,x+17,y+3,col,2);s.line(c,x+17,y+3,x+17,y+9,col,2)
    elif key=="back":
        s.line(c,x+5,y+12,x+21,y+12,col,2);s.line(c,x+5,y+12,x+12,y+5,col,2);s.line(c,x+5,y+12,x+12,y+19,col,2)
    else:s.icon(c,key,x,y,col)
def tile(c,q,label,icon,selected=False,horizontal=False):
    x,y,w,h=q;col="lime" if selected else "green";s.rect(c,*q,col)
    n=54 if horizontal else 82 if h>=200 else 46
    c.save();c.translate(x+28 if horizontal else x+(w-n)/2,y+(h-n)/2 if horizontal else y+max(12,(h-n-42)/2));c.scale(n/24,n/24);glyph(c,icon,0,0,"white");c.restore()
    if horizontal:s.text(c,label,x+103,y+h/2+8,23,"white",width=w-112)
    else:s.text(c,label,x+13,y+h-22,24 if w>220 else 20,"white",width=w-26)
def home(c,page,focus=0):
    header(c,page=page,player=True)
    if page==0:
        src=(prev.ROOT/"src/dashboard.hpp").read_text().split("SDL_Rect mainTile(int i)const{",1)[1].split("return q[i];",1)[0]
        rects=[tuple(map(int,q)) for q in re.findall(r"\{(\d+),(\d+),(\d+),(\d+)\}",src)]
        for i,l,k in ((0,"Jogos","play"),(1,"Emuladores","save"),(2,"Conquistas","star"),(3,"Perfis","person"),(4,"Arquivos","save"),(5,"Recentes","play")):tile(c,rects[i],l,k,i==focus,i>=4)
        q=(312,110,656,404);s.rect(c,*q,"dark")
        c.save();c.translate(592,180);c.scale(5,5);s.icon(c,"play",0,0,"white");c.restore()
        ct(c,"Sua próxima aventura",(324,320,632,60),34,"white");ct(c,"Selecione Jogos para explorar sua biblioteca.",(332,382,616,30),18,"white")
    elif page==1:
        for i,(l,k) in enumerate(zip(("Jogos","Navegador","YouTube","Netflix","Steam","Adicionar app"),("play","camera","play","play","play","save"))):tile(c,(80+i%5*224,130+i//5*157,218,147),l,k,i==1)
    else:
        src=(prev.ROOT/"src/dashboard.hpp").read_text();block=src.split("std::vector<Tile> settingTiles()const{",1)[1].split("SDL_Rect consoleTile",1)[0]
        layout=[(tuple(map(int,x[:4])),x[4],x[5]) for x in re.findall(r'\{\{(\d+),(\d+),(\d+),(\d+)\},"([^"]+)","([^"]+)"\}',block)]
        for i,(q,l,_) in enumerate(layout):tile(c,q,l,["save","camera","sound","person","play","camera","star","save","power"][i],i==focus)
def energy(c,live=True,confirm=False,action=2):
    home(c,2,8)
    c.set_source_rgba(10/255,20/255,14/255,155/255);c.rectangle(0,0,W,H);c.fill()
    s.rect(c,365,177,550,430,"bg");s.rect(c,365,177,550,82,"panel")
    c.save();c.translate(397,195);c.scale(42/24,42/24);glyph(c,"power",0,0,"green");c.restore()
    s.text(c,"Confirmar operação" if confirm else "Energia",456,229,26)
    if confirm:
        label="Reiniciar" if action==1 else "Desligar"
        ct(c,label+" o RetroLinux?",(390,294,500,46),30)
        ct(c,"Confirme para encerrar a sessão atual.",(390,355,500,40),18,"muted")
        for i,l in enumerate(("Cancelar",label)):
            q=(400+i*246,435,234,64);s.rect(c,*q,"green" if i==0 else "panel");ct(c,l,q,24,"white" if i==0 else "text")
    else:
        for i,(label,k) in enumerate((("Voltar","back"),("Reiniciar","refresh"),("Desligar","power"),("Instalar no computador","install"))[:4 if live else 3]):
            x,y,w,h=400,266+i*67,480,58;focus=i==0;col="white" if focus else "text"
            s.rect(c,x,y,w,h,"green" if focus else "panel")
            c.save();c.translate(x+18,y+9);c.scale(40/24,40/24);glyph(c,k,0,0,col);c.restore()
            s.text(c,label,x+78,y+39,24,col,width=w-90)
    s.text(c,"A / Enter: selecionar   •   B / Esc: "+("cancelar" if confirm else "voltar"),400,580,18,"muted",width=490)
def native(c,title,rows,selected=0,opts=None,editing=False):
    if not rows:raise RuntimeError("Empty page: "+title)
    header(c)
    s.text(c,title,88,138,31,"text",True);s.rect(c,712,174,480,437,"panel")
    offset=max(0,selected-7)
    for i,(key,label,value,desc,kind) in enumerate(rows[offset:offset+8]):
        y=174+55*i;active=i+offset==selected;fg="white" if active else "text"
        s.rect(c,88,y,610,51,"green" if active else "white")
        s.text(c,label,104,y+32,18,fg,width=325)
        signal=None
        if title=="Wi-Fi" and (m:=re.match(r"(\d+)%",value)):signal=(int(m[1])+24)//25
        if title=="Bluetooth" and (m:=re.match(r"(-?\d+) dBm",value)):signal=4 if int(m[1])>=-60 else 3 if int(m[1])>=-72 else 2 if int(m[1])>=-85 else 1
        s.text(c,value,431,y+32,18,"white" if active else "muted",width=202 if signal is not None else 226)
        if signal is not None:
            for j in range(4):h=6+j*5;s.rect(c,654+j*8,y+37-h,6,h,("white" if active else "green") if j<signal else "edge")
        if kind in ("choice","page"):
            if kind=="choice":s.line(c,671,y+23,676,y+28,fg);s.line(c,676,y+28,681,y+23,fg)
            else:s.line(c,673,y+20,679,y+25,fg);s.line(c,679,y+25,673,y+30,fg)
    _,label,value,desc,_=rows[selected]
    s.text(c,"Configuração atual",736,220,24);s.text(c,label,736,286,21,width=440);s.text(c,value,736,330,24,"green",width=440);prev.wrap(c,desc,736,400,420)
    if opts:
        n=min(6,len(opts));y=min(174+55*(selected-offset)+51,618-(44*n+12));s.rect(c,291,y+6,412,44*n+12,"edge");s.rect(c,286,y,412,44*n+12,"edge");s.rect(c,288,y+2,408,44*n+8,"white")
        focused=next((j for j,o in enumerate(opts) if o[2]=="Atual"),0)
        start=max(0,focused-5)
        for j,(_,l,v,_,_) in enumerate(opts[start:start+6]):
            yy=y+6+44*j;active=start+j==focused;s.rect(c,292,yy,400,42,"green" if active else "white")
            s.ellipse(c,311,yy+21,8,8,"white" if active else "muted");s.ellipse(c,311,yy+21,6,6,"green" if active else "white")
            if v=="Atual":s.ellipse(c,311,yy+21,3,3,"white" if active else "green")
            s.text(c,l,328,yy+28,18,"white" if active else "text",width=350)
    if editing:
        s.rect(c,735,502,430,107,"white");s.text(c,"Jogador |",749,539,21)
        for q,l,col in [((749,549,192,36),"Salvar • Enter","green"),((951,549,198,36),"Cancelar • Esc","panel")]:
            s.rect(c,*q,col);ct(c,l,q,17,"white" if col=="green" else "text")
def kpi(c,q,label,value):
    x,y,w,h=q;s.rect(c,*q,"white");s.text(c,label,x+12,y+24,16,"muted",width=w-24);s.text(c,value,x+12,y+51,24,"green",width=w-24)
def profiles(c,d):
    header(c,"Perfis");s.text(c,"Perfis",148,124,32,"green")
    for i,(name,e) in enumerate((("Jogador",0),("Visitante",13),("Novo perfil",None))):
        q=(94+i%2*282,159+i//2*228,274,218);x,y,w,h=q;s.rect(c,*q,"lime" if i==0 else "green")
        if e is not None:badge(c,e,x+(w-104)/2,y+18,104)
        else:ct(c,"+",(x,y+31,w,76),66,"white")
        ct(c,name,(x+12,y+132,w-24,39),24,"white")
        if i==0:ct(c,"Perfil ativo",(x+12,y+174,w-24,26),18,"white");s.stroke(c,*q,"white")
    s.rect(c,664,159,527,455,"panel");badge(c,0,681,174,86);s.text(c,"Jogador",783,211,25);s.text(c,"Perfil ativo",784,246,18,"green")
    for i,(l,v) in enumerate((("Tempo de jogo",stats.duration(d["seconds"])),("Jogos",d["games"]),("Sessões",d["sessions"]))):kpi(c,(681+i*166,269,160,64),l,v)
    for i,(l,v) in enumerate((("Jogo favorito",d["favorite"]),("Console favorito",d["console"]),("Último jogo",d["last"]),("Jogador desde","26/12/2026"),("Conquistas RA","Não sincronizado"),("Pontos HC / SC","—"))):
        y=366+i*27;s.text(c,l,685,y,17,"muted",width=162);s.text(c,v,852,y,17,width=320)
    for i,l in enumerate(("Editar perfil","Alterar emblema","Estatísticas","Usar perfil")):
        q=(681+i%2*249,523+i//2*43,242,39);s.rect(c,*q,"green" if i==3 else "white");ct(c,l,q,18,"white" if i==3 else "text")
def gallery(c):
    header(c,"Escolher emblema");s.text(c,"Escolha seu emblema",88,120,31)
    for i in range(64):
        q=(88+i%8*78,133+i//8*62,72,58);x,y,w,h=q
        if i==13:s.rect(c,x-2,y-2,w+4,h+4,"lime")
        s.rect(c,*q,"green" if i==13 else "white");badge(c,i,x+9,y+1,54)
        if i==0:s.ellipse(c,x+w-8,y+h-8,6,6,"green");s.ellipse(c,x+w-8,y+h-8,3,3,"white")
    s.rect(c,754,133,438,492,"panel");ct(c,"Prévia do perfil",(778,151,390,28),18,"muted");badge(c,13,829,187,288)
    ct(c,emblems.names()[13],(770,486,406,34),24);ct(c,"Emblema 14 de 64",(770,532,406,20),17,"muted");q=(835,554,320,50);s.rect(c,*q,"green");ct(c,"Salvar emblema",q,18,"white")
def details(c,d):
    header(c,"Estatísticas");s.text(c,"Estatísticas de Jogador",88,124,31)
    for x,w,l,v in [(88,266,"Tempo registrado",stats.duration(d["seconds"])),(363,266,"Jogos diferentes",d["games"]),(638,266,"Sessões concluídas",d["sessions"]),(913,279,"Conquistas RA","Não sincronizado")]:kpi(c,(x,143,w,66),l,v)
    for q in ((88,221,410,409),(508,221,344,409),(862,221,330,409)):s.rect(c,*q,"panel")
    s.text(c,"Tempo por console",105,260,24)
    order=sorted(stats.CONSOLES.values(),key=lambda k:-d["consoles"].get(k,0));mx=max([1]+list(d["consoles"].values()))
    for i,l in enumerate(order):
        y=280+i*32;t=d["consoles"].get(l,0);s.text(c,l,105,y+16,17,width=170);s.rect(c,276,y+5,123,12,"white");s.rect(c,276,y+5,123*t/mx,12,"green");s.text(c,stats.duration(t),406,y+16,16,"muted",width=82)
    s.text(c,"Mais jogados",525,260,24)
    for i,g in enumerate(d["top"]):s.text(c,str(i+1)+". "+g["name"],525,294+i*40,17,width=308);s.text(c,stats.duration(g["seconds"]),525,313+i*40,16,"muted")
    s.text(c,"Recentes",525,519,23)
    for i,g in enumerate(d["recent"][:3]):s.text(c,g["name"],525,548+i*27,17,width=307)
    s.text(c,"Horas por mês",879,260,24)
    for i,(k,v) in enumerate(sorted(d["months"].items())):
        y=281+i*39;s.text(c,k,879,y+16,17);s.rect(c,973,y+6,117,12,"white");s.rect(c,973,y+6,117*v/max(d["months"].values()),12,"green");s.text(c,stats.duration(v),1095,y+16,16,"muted",width=88)
    s.text(c,"Meses registrados a partir da R11.5.",879,558,16,"muted",width=294);s.text(c,"RA: sincronize em Conquistas.",879,590,16,"muted",width=294)
def quick(c,d,tab):
    s.rect(c,0,0,W,H,"dark")
    c.save();c.translate(260,103)
    s.draw_guide(c,tab=tab,name="Jogador",avatar=0,stats=d,session_seconds=430,players=[{"avatar":0,"power":3},{"avatar":13,"power":2},None,None],clock_text=clock)
    c.restore()
def main(dest):
    dest.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as h,patch.dict(os.environ,{"HOME":h}):
        m=runpy.run_path(str(prev.BIN/"retrolinux-native"))
        p.atomic(p.profile("default")/"name","Jogador\n");p.atomic(p.profile("default")/"created-at","1798286400\n")
        lines=[]
        for i,(con,game,t,n) in enumerate((("SNES","Aventura de demonstração",5400,4),("NES","Desafio de demonstração",1800,2),("N64","Corrida de demonstração",900,1))):lines.append(f"{p.key(con,Path(h)/game)}\t{1798290000+i}\t{t}\t{n}\t\t\n")
        p.atomic(p.profile("default")/"history.tsv","".join(lines));p.atomic(p.profile("default")/"play-months.tsv","2026-11\t1800\n2026-12\t6300\n")
        d=stats.summary("default")
        fixture={"schema":1,"release":"R12.3","id":"a"*32,"date":"2026-12-26T13:00:00-03:00","sections":{"hardware":{"cpu_model":"Hardware de demonstração","logical_cpus":4},"drivers":{"pci":[],"usb":[]},"memory":{"MemTotal":5948444,"MemAvailable":5200000},"pressure":{},"benchmark":{"ui_animation_p95_ms":3.7,"ui_mean_ms":2.8},"storage":{"free_mib":20480},"video":{},"stability":None}}
        fixture["health"]=full.health(fixture["sections"]);p.atomic(full.store()/(fixture["id"]+".json"),json.dumps(fixture))
        g=m["rows"].__globals__;original=cats.category_rows
        def cat(page,row,**kwargs):return original(page,row,live=False,has_wifi=True,has_bt=True)
        screens="eDP-1 connected primary 1366x768+0+0 normal\n   1366x768 60.00*+\n   1280x720 60.00\nHDMI-1 connected 1920x1080+1366+0 normal\n   1920x1080 60.00*+\n   1280x720 60.00"
        original_is_file=Path.is_file
        def fixture_file(path):
            if path.parent==Path("/usr/lib/retrolinux/cores") and path.name.endswith("_libretro.so"):return True
            return original_is_file(path)
        def command(*args,**kwargs):
            if args[0]=="xrandr":return screens
            if args[0]=="xinput":return "Touchpad de demonstração"
            if args[:3]==("nmcli","radio","wifi"):return "enabled"
            if args[0]=="nmcli" and "list" in args:return "*:Rede Demo:92:WPA2\n:Rede Visitantes:68:WPA2\n:Rede 2.4 GHz:39:WPA2"
            raise RuntimeError("Hardware não disponível na prévia")
        with patch.object(cats,"category_rows",cat),patch.object(r12,"command",command),patch.object(Path,"is_file",fixture_file),patch.dict(g,{"command":command,"time_status":lambda:{"Timezone":"America/Sao_Paulo","CanNTP":"yes","NTP":"yes","NTPSynchronized":"yes"},"bluetooth_snapshot":lambda refresh=False:([("00:11:22:33:44:55","Controle sem fio",-52,True,True),("00:11:22:33:44:56","Fone Bluetooth",-73,False,True)],True,True)}):
            def n(title,page,index=0,choice=None,editing=False):
                rows=prev.capture(m,page);options=prev.choices(m,page,choice) if choice else None
                if choice:index=next(i for i,r in enumerate(rows) if r[0]==choice)
                return lambda c:native(c,title,rows,index,options,editing)
            groups={
                "01-Telas-principais":[lambda c:home(c,0),lambda c:home(c,1),lambda c:home(c,2)],
                "02-Perfis-e-emblemas":[lambda c:profiles(c,d),n("Editar perfil","profile-edit:default",editing=True),gallery,lambda c:details(c,d)],
                "03-Submenus":[n("Sistema","category-system"),n("Vídeo e áudio","category-av"),n("Conectividade","category-network"),n("Controles","category-controls")],
                "04-Submenus":[n("Jogos e emuladores","category-games"),n("Personalização","retrolinux-personalizar"),n("Diagnóstico","retrolinux-diagnostics"),n("Manutenção","category-maintenance")],
                "05-Diagnostico-e-relatorios":[n("Envio remoto","remote-diagnostic",choice="enabled"),n("Histórico de envios","remote-history"),n("Último relatório","report-last"),n("Exportar relatório","report-export")],
                "06-Configuracoes":[n("Data e hora","system-general",choice="ntp"),n("Wi-Fi","nm-connection-editor",2),n("Bluetooth","blueman-manager",2),n("Escala dos jogos","game-video",choice="game-display")],
                "07-Manutencao":[n("Atualizações","update"),n("Backup e recuperação","recovery",choice="safe-mode"),n("Novo perfil","profile-new"),n("Histórico de diagnósticos","report-history")],
                "08-Menu-rapido":[lambda c:quick(c,d,"game"),lambda c:quick(c,d,"profile")],
                "09-Seletores":[n("Vídeo e monitores","arandr",choice="display-layout"),n("Emuladores","retrolinux-emulators",choice="N64"),n("Controles e mapeamento","retrolinux-emulators --menu",choice="controller-mode"),n("Biblioteca e artes","retrolinux-art",choice="auto-import")],
                "10-Energia":[lambda c:home(c,2,8),lambda c:energy(c,True),lambda c:energy(c,False),lambda c:energy(c,True,True)],
            }
            for name,draws in groups.items():
                for i,draw in enumerate(draws): # preserve separate full-resolution PNGs
                    im=cairo.ImageSurface(cairo.FORMAT_ARGB32,W,H);draw(cairo.Context(im));im.write_to_png(str(dest/f"{name}-{i+1}.png"))
    print("Capturas Cairo:",len(list(dest.glob("*.png"))))
if __name__=="__main__":main(Path(sys.argv[1]))
