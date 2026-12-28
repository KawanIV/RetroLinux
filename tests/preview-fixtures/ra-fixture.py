"""Synthetic accounts and badges solely for the real SDL renderer test."""
import sys,struct,zlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"config/includes.chroot/usr/local/bin"))
import retrolinux_profiles as p
import retrolinux_ra as ra
import retrolinux_r125 as r
pid="default"
r.act("ra:default","username","DemoRetro")
r.verify_account("mock",lambda *a:{"Success":True,"User":"DemoRetro","Token":"fixture_token_123","Score":340,"SoftcoreScore":80},pid)
ra.cache(pid,"ra-games.json",[
 dict(id=101,console=7,name="Aventura de demonstração",icon="",earned=2,hard=1,total=4),
 dict(id=102,console=3,name="Corrida de demonstração",icon="",earned=5,hard=5,total=9),
 dict(id=103,console=12,name="Desafio de demonstração",icon="",earned=1,hard=0,total=3)],consoles=sorted(ra.CONSOLES),partial=False)
ra.cache(pid,"ra-game-101.json",[
 dict(id=1,name="Primeiros passos",desc="Conclua a primeira fase da demonstração.",points=10,earned=True,hardcore=True,subset="Principal",icon=""),
 dict(id=2,name="Explorador",desc="Encontre uma área secreta.",points=5,earned=True,hardcore=False,subset="Principal",icon=""),
 dict(id=3,name="Desafio final",desc="Complete a aventura.",points=25,earned=False,hardcore=False,subset="Principal",icon=""),
 dict(id=4,name="Sem perder vidas",desc="Complete a fase de teste sem perder vidas.",points=20,earned=False,hardcore=False,subset="Principal",icon="")],title="Aventura de demonstração",console=7)
ra.refresh_stats(pid)
def png(path,c):
    path.parent.mkdir(parents=True,exist_ok=True)
    def chunk(k,v):return struct.pack(">I",len(v))+k+v+struct.pack(">I",zlib.crc32(k+v)&0xffffffff)
    raw=bytearray()
    for y in range(64):
        raw.append(0)
        for x in range(64):
            white=(abs(x-32)+abs(y-32)<20) if c[0]>75 else (abs(x-32)<12 and abs(y-32)<12)
            raw.extend((244,244,236) if white else c)
    path.write_bytes(b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",64,64,8,2,0,0,0))+chunk(b"IDAT",zlib.compress(raw))+chunk(b"IEND",b""))
for i,c in [(101,(50,112,76)),(102,(60,100,155)),(103,(127,94,120))]:png(p.profile()/f"ra-art/game-{i}.png",c)
for i,c in [(1,(90,149,50)),(2,(166,112,40)),(3,(65,68,72)),(4,(78,82,86))]:png(p.profile()/f"ra-art/badge-{i}-{int(i<3)}.png",c)
