#!/usr/bin/env python3
"""Create the original RetroLinux indexed pixel sprites (build-time only).
Run with Pillow on a development machine; generated modules are committed.
"""
from pathlib import Path
from PIL import Image, ImageDraw
ROOT = Path(__file__).resolve().parents[1]
N=48
# Palette slots: 0..7 fixed backdrop, 8..11 skin, 12..15 hair, 16..19 clothes,
# 20..31 fixed details; 255 is transparent for eyewear.
fixed={0:0xe7eee1,1:0xd2e2c8,2:0xc1d3b8,3:0x9db398,4:0x29343b,5:0x40515f,6:0x4b6590,7:0x7b97af,
20:0xf8f8ed,21:0x3d3540,22:0x936450,23:0xe99481,24:0xd1e6df,25:0x698d85,26:0x152d39,27:0x93b1c1,28:0xf3c766,29:0x6d7c83,30:0xffffff,31:0x44515a}
skins=[(0xa96750,0xd8946d,0xf4bd91,0xffddba),(0x744538,0xa4684b,0xc58b61,0xe8b58d),(0x492d32,0x754936,0x9b674b,0xc28b67),(0xa86b64,0xd39588,0xf6c3b5,0xffe0d4),(0x936044,0xbd8450,0xe6ad6e,0xf6cb91),(0x64403a,0x936047,0xb67c56,0xdca37a)]
hairs=[(0x30252b,0x684330,0x9b6843,0xc49360),(0x24232a,0x48352f,0x715443,0x997a60),(0x4e2930,0x9a4533,0xcd7045,0xe9a06a),(0x795331,0xb88a49,0xe3bc67,0xfbe7a5),(0x382736,0x763c54,0xae5570,0xda86a0),(0x202a32,0x36414a,0x56646f,0x82919c)]
shirts=[(0x20493d,0x326d49,0x4c985e,0x81bd75),(0x263f5b,0x365d88,0x5287bc,0x8cbce0),(0x632f3c,0x9c4354,0xc76770,0xe89793),(0x473457,0x694a89,0x9972b6,0xc29ad4),(0x72452f,0xa96136,0xd59045,0xf4bc72),(0x38454a,0x53686d,0x799096,0xb0bcc0)]
def sprite(cut):
 im=Image.new('L',(N,N),0);d=ImageDraw.Draw(im)
 def p(c,pts):d.polygon(pts,fill=c)
 def r(c,x,y,a,b):d.rectangle((x,y,a,b),fill=c)
 def l(c,pts,w=1):d.line(pts,fill=c,width=w)
 # soft circular badge, original muted green background
 d.ellipse((3,2,44,43),fill=1);d.ellipse((5,4,42,41),fill=0)
 d.ellipse((9,42,38,46),fill=2);d.ellipse((13,43,34,45),fill=3)
 # long hair behind shoulders
 if cut in (1,5):
  p(12,[(12,10),(35,10),(39,17),(40,31),(35,36),(12,36),(8,30),(9,17)])
  p(13,[(13,11),(34,11),(37,19),(37,30),(33,34),(13,34),(11,30),(11,18)])
  l(14,[(12,21),(12,29),(15,32)])
 # legs and sneakers
 p(4,[(16,32),(31,32),(32,40),(34,43),(33,45),(25,45),(23,41),(22,45),(14,45),(13,43),(15,40)])
 p(5,[(17,34),(30,34),(30,40),(25,41),(24,37),(22,38),(21,41),(16,40)])
 p(6,[(18,35),(22,35),(21,40),(17,40)]);p(7,[(26,35),(28,35),(29,39),(26,39)])
 p(20,[(15,41),(21,41),(22,43),(21,44),(14,44),(14,43)]);p(20,[(26,41),(31,41),(33,43),(32,44),(25,44)])
 r(29,15,44,21,44);r(29,25,44,32,44)
 # jacket & hands, slightly asymmetric relaxed stance
 p(4,[(17,24),(30,24),(35,27),(38,32),(36,36),(31,36),(30,38),(17,38),(15,36),(11,37),(9,34),(10,29),(14,26)])
 p(16,[(17,26),(30,26),(34,28),(36,32),(33,34),(30,32),(30,37),(17,37),(16,33),(12,35),(11,33),(12,29)])
 p(17,[(17,26),(22,28),(21,36),(17,36),(16,31),(13,33),(12,30)])
 p(18,[(26,27),(30,26),(33,29),(34,32),(31,32),(29,30),(29,36),(25,36)])
 l(19,[(28,28),(30,28),(32,30)]);l(18,[(14,29),(16,28)])
 p(20,[(21,28),(26,28),(25,36),(22,36)]);r(24,22,30,23,35)
 p(8,[(10,33),(13,33),(14,35),(13,37),(10,36)]);r(10,11,34,12,35)
 p(8,[(34,32),(36,32),(37,34),(35,36),(33,35)]);r(10,34,33,35,34)
 # neck, ears and face: stepped edges, shaded chin and cheek.
 p(8,[(19,22),(28,22),(28,27),(25,29),(21,28),(19,26)])
 p(9,[(21,23),(27,23),(27,26),(24,28),(21,26)])
 p(4,[(13,8),(16,5),(32,5),(36,9),(37,17),(39,18),(39,22),(35,24),(33,26),(28,28),(20,28),(15,25),(13,24),(10,22),(10,18),(12,17)])
 p(8,[(13,12),(36,12),(36,18),(38,19),(37,22),(34,23),(32,25),(28,27),(20,27),(16,24),(13,22),(11,21),(11,19)])
 p(9,[(14,13),(35,13),(35,22),(31,25),(27,26),(20,26),(16,23),(14,21)])
 p(10,[(15,12),(32,12),(34,15),(34,21),(31,24),(28,25),(20,25),(17,23),(15,20)])
 p(11,[(18,14),(29,14),(31,16),(31,18),(19,18),(16,16)])
 r(10,12,19,13,20);r(10,36,19,36,20)
 # individual hair silhouettes and strands
 if cut==0:
  p(12,[(11,18),(11,11),(13,7),(17,4),(24,3),(31,4),(36,7),(38,12),(37,18),(34,17),(33,12),(29,14),(26,12),(22,14),(17,13),(15,18)])
  p(13,[(12,14),(13,9),(18,5),(24,4),(31,5),(35,8),(36,13),(33,11),(29,12),(26,10),(22,12),(17,11),(15,15)])
  l(14,[(15,9),(19,6),(25,5),(30,6)]);l(15,[(18,7),(23,6),(25,6)])
 elif cut==1:
  p(12,[(9,23),(10,12),(12,7),(17,4),(25,3),(33,5),(37,9),(38,23),(35,25),(32,14),(27,12),(22,10),(18,15),(14,22),(13,29),(10,29)])
  p(13,[(11,21),(11,12),(14,7),(19,5),(25,4),(33,6),(36,10),(36,20),(33,13),(27,10),(23,8),(18,12),(14,17)])
  l(14,[(14,12),(17,8),(23,5),(30,6)]);l(15,[(16,9),(20,7),(24,6)])
 elif cut==2:
  for x,y in [(14,9),(19,6),(25,5),(31,7),(35,11),(13,14),(34,15),(24,10),(18,12),(29,12)]:
   d.ellipse((x-4,y-4,x+4,y+4),fill=12);d.ellipse((x-3,y-3,x+3,y+2),fill=13);l(14,[(x-2,y-2),(x,y-3),(x+2,y-2)])
 elif cut==3:
  p(12,[(11,18),(12,9),(17,5),(22,3),(32,3),(38,6),(36,11),(35,18),(33,15),(29,13),(23,15),(17,12),(15,17)])
  p(13,[(13,13),(15,8),(22,4),(33,4),(36,6),(32,9),(27,10),(20,13),(17,10)])
  l(14,[(17,8),(23,5),(31,5)]);l(15,[(22,6),(29,5)])
 elif cut==4:
  p(12,[(12,17),(12,10),(16,6),(22,5),(30,5),(35,8),(37,13),(36,17),(34,14),(33,11),(16,11),(15,16)])
  p(13,[(14,11),(17,7),(23,6),(30,6),(34,9),(34,11)]);l(14,[(19,8),(26,7),(30,8)])
 elif cut==5:
  d.ellipse((18,0,31,11),fill=12);d.ellipse((20,1,29,8),fill=13);l(14,[(21,3),(26,2),(28,4)])
  p(12,[(11,18),(10,12),(13,7),(20,5),(29,5),(35,8),(38,13),(36,24),(33,21),(32,12),(25,10),(19,12),(15,19)])
  p(13,[(12,13),(14,8),(21,6),(28,6),(34,9),(36,14),(33,11),(25,8),(19,10),(15,14)]);l(14,[(16,9),(21,7),(27,7)])
 # understated brows and expressive eyes, tiny nose and smile
 l(12,[(17,16),(20,15),(22,16)]);l(12,[(27,16),(30,15),(32,16)])
 r(20,17,18,21,20);r(20,27,18,31,20)
 r(26,19,18,21,20);r(26,28,18,30,20);r(30,19,18,19,18);r(30,28,18,28,18)
 r(9,24,20,25,21);r(11,23,20,23,21)
 l(22,[(21,22),(23,23),(26,23),(28,22)]);r(20,23,22,26,22)
 return bytes(im.getdata())
def glasses(style):
 im=Image.new('L',(N,N),255);d=ImageDraw.Draw(im)
 if style:
  if style==1:
   for x in (15,26):d.rectangle((x,17,x+7,21),outline=26)
  elif style==2:
   for x in (15,26):d.ellipse((x,16,x+8,22),outline=26)
  else:
   for x in (15,26):
    d.rounded_rectangle((x,17,x+8,21),radius=1,fill=26);d.line((x+1,18,x+3,18),fill=27)
  d.line((23,18,26,18),fill=26);d.line((13,18,15,18),fill=26);d.line((34,18,36,18),fill=26)
 return bytes(im.getdata())
def pal(t):return [fixed.get(i,0) for i in range(32)]
sprites=[sprite(i) for i in range(6)]
specs=[glasses(i) for i in range(4)]
def hexrows(arr):return [a.hex() for a in arr]
py='''# Generated by scripts/generate-avatars.py; do not edit.\nSIZE=48\n'''
py+=f'FIXED={pal(0)!r}\nSKINS={skins!r}\nHAIRS={hairs!r}\nSHIRTS={shirts!r}\n'
py+=f'SPRITES=tuple(bytes.fromhex(x) for x in {hexrows(sprites)!r})\nGLASSES=tuple(bytes.fromhex(x) for x in {hexrows(specs)!r})\n'
py+='''def rgb(values):
    v=[max(0,min(5,int(x))) for x in values]
    colors=FIXED.copy()
    colors[8:12]=SKINS[v[0]]
    colors[12:16]=HAIRS[v[1]]
    colors[16:20]=SHIRTS[v[3]]
    paint=tuple(c.to_bytes(3,"big") for c in colors)
    return b"".join(paint[a if b==255 else b] for a,b in zip(SPRITES[v[2]],GLASSES[min(v[4],3)]))
'''
(ROOT/'config/includes.chroot/usr/local/bin/retrolinux_avatar.py').write_text(py)
def arr(a):return '{'+','.join(f'0x{x:06x}' for x in a)+'}'
def rows(a):return '{'+','.join(arr(x) for x in a)+'}'
hpp='''// Generated by scripts/generate-avatars.py; do not edit.
#pragma once
#include <array>
#include <algorithm>
#include <cstdint>
namespace rlavatar {
constexpr int size=48;
'''
hpp+=f'constexpr uint32_t fixed[32]={arr(pal(0))};\nconstexpr uint32_t skins[6][4]={rows(skins)}, hairs[6][4]={rows(hairs)}, shirts[6][4]={rows(shirts)};\n'
hpp+='constexpr const char* sprites[]={\n'+',\n'.join('"'+a.hex()+'"' for a in sprites)+'};\n'
hpp+='constexpr const char* glasses[]={\n'+',\n'.join('"'+a.hex()+'"' for a in specs)+'};\n'
hpp+='''inline int code(const char* s,int n){auto d=[](char c){return c<='9'?c-'0':c-'a'+10;};return d(s[n*2])*16+d(s[n*2+1]);}
inline std::array<uint32_t,size*size> pixels(std::array<int,5> v){
 for(auto& i:v)i=std::clamp(i,0,5);
 std::array<uint32_t,32> colors{};std::copy_n(fixed,32,colors.begin());
 std::copy_n(skins[v[0]],4,colors.begin()+8);std::copy_n(hairs[v[1]],4,colors.begin()+12);std::copy_n(shirts[v[3]],4,colors.begin()+16);
 std::array<uint32_t,size*size> out{};for(int i=0;i<size*size;i++){int b=code(glasses[std::min(v[4],3)],i);out[i]=0xff000000u|colors[b==255?code(sprites[v[2]],i):b];}return out;
}
}
'''
(ROOT/'src/avatars.hpp').write_text(hpp)
