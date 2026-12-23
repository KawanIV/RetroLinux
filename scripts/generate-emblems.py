#!/usr/bin/env python3
"""Original 32 px pixel-art emblems. No borrowed game artwork."""
from PIL import Image,ImageDraw,ImageFilter
from pathlib import Path
import math,json
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'config/includes.chroot/usr/share/retrolinux'
# Symbols drawn on a tiny raster, preserving intentional hard pixel edges.
# (name, background, color, silhouette commands)
W='#f6f4dc'; GOLD='#ffce65'; R='#ef6255'; B='#65c9f8'; G='#8de091'; P='#c695ed'; S='#b9c9dc'; O='#ff994c'; D='#233044'
entries=[]
def add(name,bg,c,cmd):entries.append((name,bg,c,cmd))
# Commands: polygon p, rectangle r, ellipse e, line l; last token optional color.
add('Dragão ancestral','#522536',R,'p 7 23 8 15 12 10 12 6 17 10 23 7 22 13 26 15 23 19 17 18 14 21 18 25 12 26; p 13 13 19 11 17 15 #fbd682; r 21 14 22 15 #fff4bf; l 9 18 13 16 2 #a22c41')
add('Boné vermelho','#56313c',R,'p 6 19 7 13 10 8 21 8 25 13 25 19 28 21 28 24 11 24 5 22; r 9 12 11 17 #ff927b; p 10 20 27 20 25 23 8 23 #a82c42; e 13 11 20 18 #f7e4d7; p 15 13 18 13 18 16 15 16 #eb594f')
add('Arma espacial','#313e55',S,'p 5 12 10 9 21 9 21 7 25 7 25 11 28 11 28 15 17 15 14 23 10 23 11 16 5 17; r 7 12 19 13 #e6f4eb; r 20 12 26 13 #45d2db; r 11 17 14 20 #56687a')
add('Lâmina acorrentada','#59362e',O,'p 9 7 25 5 23 13 15 22 10 20 13 14 8 13; p 12 9 22 7 20 12 13 17 #ffe0a1; l 10 20 6 25 3 #80534c; e 5 23 9 27 #bfc8b9; r 17 12 20 13 #e66a38')
add('Espada rúnica','#233e57',B,'p 24 5 27 8 15 21 11 17; p 24 7 25 8 14 19 13 18 #d5f7ff; l 8 15 17 24 3 #e9bd5a; l 11 21 6 26 4 #9d754f; r 6 25 9 27 #f5d184')
add('Escudo solar','#454263',GOLD,'p 7 7 25 7 25 18 21 24 16 28 11 24 7 18; p 10 10 22 10 22 18 16 24 10 18 #ad6739; e 12 12 20 20 #ffe178; r 15 9 17 22 #fff0a4')
add('Nave estelar','#243551',B,'p 16 5 20 12 21 17 27 23 19 22 16 27 13 22 5 23 11 17 12 12; p 16 8 18 15 16 20 14 15 #e0fff5; r 14 23 17 26 #ffb95d')
add('Cristal místico','#493157',P,'p 16 4 24 12 21 25 16 28 10 25 7 12; p 16 4 16 27 10 24 7 12 #e2b7ff; p 16 5 24 12 16 16 #a070db; p 16 16 21 25 16 28 #8853bd; l 9 12 16 15 1 #fff1ff')
add('Cogumelo','#53434b',R,'p 5 17 6 12 11 7 21 7 26 12 27 17 22 20 10 20; r 11 19 21 25 #f6deb2; e 9 10 14 15 #fff1df; e 20 10 24 16 #fff1df; r 14 21 15 23 #55383d; r 18 21 19 23 #55383d')
add('Estrela de sorte','#5b4530',GOLD,'p 16 5 19 12 27 12 21 18 24 26 16 22 8 26 11 18 5 12 13 12; p 16 6 16 20 10 23 13 17 8 13 14 13 #fff0a0; r 13 15 14 18 #a46f39; r 18 15 19 18 #a46f39')
add('Anel dourado','#49402f',GOLD,'e 5 5 27 27; e 10 10 22 22 #493128; l 10 8 18 7 2 #fff2a5; l 22 20 17 24 2 #d18738')
add('Chama azul','#29435e',B,'p 15 4 19 10 18 15 23 12 27 21 23 26 16 28 9 25 5 21 10 13 11 18 14 13; p 15 16 19 19 20 24 16 26 12 24 12 21 #e9ffff')
add('Coração de energia','#57344b',R,'p 5 11 9 7 14 7 16 10 18 7 23 7 27 11 27 16 16 27 5 16; p 8 11 11 9 13 10 10 13 8 15 #ffacaa; p 16 23 24 15 24 12 26 13 26 16 16 26 #a93758')
add('Raio','#344460',GOLD,'p 16 4 24 4 20 13 27 13 12 28 15 18 6 18; p 17 6 21 6 16 15 23 15 15 23 18 16 10 16 #ffef9c')
add('Luar','#38405c',S,'e 6 5 26 26; e 13 3 28 20 #38405c; l 9 10 8 17 2 #e6f7ff; r 22 6 23 10 #ffeab4; r 20 8 25 8 #ffeab4')
add('Coroa do rei','#4c394b',GOLD,'p 5 8 10 14 16 6 22 14 27 8 24 24 8 24; r 9 20 23 23 #bc7936; r 14 16 17 19 #ef6281; r 6 9 9 11 #fff0a1; r 23 9 26 11 #fff0a1')
add('Lobo noturno','#343f50',S,'p 5 6 12 10 20 10 27 6 25 18 20 25 16 27 12 25 7 18; p 9 12 16 15 23 12 20 20 16 24 12 20 #e0edf3; r 10 15 13 16 #f5bf63; r 19 15 22 16 #f5bf63; r 14 22 18 23 #3d4a5a')
add('Coruja lunar','#3f3c58',P,'p 7 7 13 10 19 10 25 7 26 19 22 25 10 25 6 19; e 8 11 15 19 #fff1b5; e 17 11 24 19 #fff1b5; r 11 14 13 16 #342d4c; r 19 14 21 16 #342d4c; p 14 18 18 18 16 22 #ed9347')
add('Raposa ligeira','#573c37',O,'p 5 5 14 12 18 12 27 5 25 22 16 27 7 22; p 7 15 16 20 25 15 23 23 16 27 9 23 #ffe6bc; r 11 16 13 17 #41414a; r 19 16 21 17 #41414a; r 15 22 17 24 #41414a')
add('Gato cósmico','#3f3b63',P,'p 6 6 13 11 19 11 26 6 26 22 22 26 10 26 6 22; p 8 9 12 12 8 15 #ed9bba; p 24 9 20 12 24 15 #ed9bba; r 10 17 13 19 #defcb4; r 19 17 22 19 #defcb4; r 15 21 17 22 #fff3d5; l 7 21 12 21 1 #eeeeef; l 20 21 25 21 1 #eeeeef')
add('Águia','#344c59',W,'p 6 7 19 7 25 13 24 18 16 18 11 26 7 21; p 19 13 28 14 22 20 18 17 #e6a34a; l 13 12 20 12 2 #a2bdce; r 18 13 20 14 #263e52')
add('Serpente','#394d3d',G,'l 23 7 13 7 5; l 11 9 11 14 5; l 11 15 21 15 5; l 21 16 21 23 5; l 20 23 9 23 5; e 19 4 27 11; r 23 6 24 7 #263b31; l 26 9 28 12 1 #f06972')
add('Besouro','#4b3e34',GOLD,'e 8 10 24 26; e 12 5 20 12 #b9914c; l 16 12 16 26 2 #695131; l 7 13 4 10 2 #ffdb8a; l 25 13 28 10 2 #ffdb8a; l 7 19 4 22 2 #ffdb8a; l 25 19 28 22 2 #ffdb8a; r 10 15 12 20 #fff0b6')
add('Polvo','#263d59',P,'e 8 6 24 22; l 9 18 5 25 4; l 14 19 12 27 4; l 18 19 20 27 4; l 23 18 27 25 4; r 11 13 13 16 #f5e1fb; r 19 13 21 16 #f5e1fb; r 12 14 13 15 #4b3c61; r 20 14 21 15 #4b3c61')
add('Elmo medieval','#414755',S,'p 7 12 10 6 22 6 25 12 25 25 7 25; p 10 8 15 8 15 24 9 22 #dce7ec; r 9 14 23 17 #26343e; r 15 13 17 21 #26343e; l 10 5 21 5 2 #e7d8af')
add('Capacete orbital','#314b58',B,'e 5 5 27 27; p 8 11 24 11 25 18 20 23 12 23 7 18 #20344c; p 10 12 23 12 22 15 10 17 #85ebeb; r 8 22 11 24 #d4eaf4')
add('Máscara de sombra','#47334d',P,'p 5 10 11 6 16 9 21 6 27 10 25 21 20 26 12 26 7 21; p 9 12 14 14 13 18 8 16 #ffe5ad; p 23 12 18 14 19 18 24 16 #ffe5ad; p 16 17 19 23 13 23 #6c497e')
add('Robô vintage','#39434a',G,'r 7 9 25 25; r 9 11 23 20 #263f47; r 11 13 14 16 #c6ffd8; r 18 13 21 16 #c6ffd8; r 12 22 20 23 #e8ffe1; l 16 9 16 5 2 #d0f4d7; e 14 3 18 7 #ef926c; r 5 13 7 20 #85b4af; r 25 13 27 20 #85b4af')
add('Crânio','#3b3d51',W,'e 6 5 26 24; r 11 20 21 27; r 9 12 14 17 #34384d; r 18 12 23 17 #34384d; p 16 17 14 20 18 20 #34384d; l 13 23 13 27 1 #969ca6; l 18 23 18 27 1 #969ca6')
add('Fantasma','#2d435c',B,'p 6 13 7 9 11 5 21 5 25 9 26 13 26 26 21 22 17 26 13 22 8 26 6 24; r 10 12 13 16 #e9fdff; r 19 12 22 16 #e9fdff; r 12 13 13 15 #293c59; r 21 13 22 15 #293c59; r 10 7 19 8 #b9f6ff')
add('Olho mágico','#4b375a',P,'p 4 16 10 9 16 7 22 9 28 16 22 23 16 25 10 23; e 9 10 23 22 #f2e8f5; e 12 11 20 21 #a680e4; e 15 12 17 20 #3c305a; r 12 13 14 15 #fff7f4')
add('Controle clássico','#35485c',S,'p 6 11 25 11 28 24 24 27 18 22 13 22 7 27 4 24; r 8 16 15 17 #304257; r 11 13 12 20 #304257; e 20 14 23 17 #ed776c; e 24 17 26 20 #efc763; l 7 12 24 12 1 #edf5ff')
add('Cartucho','#4a4c53',S,'p 7 5 25 5 25 25 22 28 10 28 7 25; r 10 9 22 21 #4f708b; r 11 10 21 12 #80d3d5; p 12 20 16 13 20 20 #98dba0; r 11 24 21 26 #d7bb73')
add('Disquete','#3f4b6b',B,'p 6 5 23 5 27 9 27 27 6 27; r 10 5 21 12 #e0e8e9; r 17 5 20 11 #43566a; r 10 17 23 26 #dce7eb; l 12 20 21 20 1 #7699b1; l 12 23 20 23 1 #7699b1')
add('CD holográfico','#3c4360',S,'e 5 5 27 27; p 16 16 7 10 11 6 16 5 #95d9f3; p 16 16 26 10 27 16 25 22 #ddaaf5; p 16 16 13 26 19 27 24 23 #fbe19a; e 13 13 19 19 #30394f; r 8 15 10 16 #fff7f0')
add('Arcade','#534257',P,'p 8 5 24 5 24 27 7 27 7 19 4 15 8 14; r 10 8 22 16 #273d4d; r 12 10 20 13 #70dfc9; r 7 19 24 20 #dca2e5; r 12 22 19 25 #493854; l 11 17 11 15 2 #ffb66b; r 18 17 20 18 #f4d981')
add('Portátil','#3b5050',G,'r 7 5 25 27; r 10 8 22 16 #345467; r 12 10 20 14 #a8e4c3; r 10 21 16 22 #29423e; r 12 19 13 24 #29423e; e 20 20 23 23 #eab471; r 9 6 23 7 #d1f4ad')
add('Joystick','#4a3e45',R,'p 5 20 27 20 28 25 4 25; l 16 20 16 9 4 #b7c8d6; e 11 4 21 13; r 13 5 17 7 #ffbfac; r 7 22 12 24 #ffda76; r 21 22 25 23 #5b283e')
add('Dado de aventura','#3f4460',P,'p 16 4 27 11 25 24 16 28 7 24 5 11; p 16 4 16 13 5 11 #e0c8f8; p 16 13 27 11 25 24 16 28 #a47dd4; l 5 11 16 13 1 #553c79; l 16 13 25 24 1 #553c79; l 7 24 16 13 1 #553c79; r 15 17 17 20 #fff0fc')
add('Poção rubra','#543342',R,'r 12 5 20 9 #be9569; r 13 9 19 14 #c9e0e7; p 12 13 20 13 25 19 23 26 9 26 7 19; r 10 19 22 24 #ad3c51; r 10 16 13 20 #ffc6b4; r 15 7 18 8 #ffe0a0')
add('Poção verde','#354d44',G,'r 12 5 20 9 #ba9865; r 13 9 19 14 #c6e0da; p 12 13 20 13 25 19 23 26 9 26 7 19; r 10 19 22 24 #3c9b76; r 10 16 13 20 #d1ffd5; r 16 20 18 22 #aef3a2')
add('Chave antiga','#4b422f',GOLD,'e 5 6 19 20; e 9 10 15 16 #4b422f; l 17 17 26 26 4; l 22 22 26 18 3; l 25 25 28 22 3; r 8 8 12 9 #fff2b5')
add('Baú do tesouro','#533c31',O,'p 6 13 9 8 23 8 26 13 26 26 6 26; r 7 15 25 25 #9b6243; r 7 14 25 17 #dfac5d; r 9 19 23 20 #b87949; r 14 13 18 23 #ffe08a; r 15 17 17 20 #513c35')
add('Mapa perdido','#4a463d',W,'p 5 8 12 6 20 10 27 7 27 24 20 27 12 23 5 25; p 8 10 12 9 20 13 24 10 24 22 20 24 12 20 8 22 #f1d69a; l 10 12 15 17 1 #99a883; l 15 17 20 14 1 #99a883; l 20 14 23 18 1 #99a883; l 19 18 23 22 2 #b74f42; l 23 18 19 22 2 #b74f42')
add('Pergaminho','#493f39',GOLD,'p 8 5 24 5 25 9 22 10 22 24 25 25 24 27 7 27 6 22 9 21 9 9 6 8; r 11 9 20 23 #f4dda5; l 12 12 19 12 1 #a37b58; l 12 15 18 15 1 #a37b58; l 12 18 19 18 1 #a37b58; e 15 20 20 24 #c9675a')
add('Livro arcano','#4c3b60',P,'p 6 6 15 7 16 10 17 7 26 6 26 25 17 26 16 28 15 26 6 25; p 8 8 14 9 15 12 15 24 8 23 #efddbc; p 18 9 24 8 24 23 18 24 #f7e8ce; l 10 13 13 13 1 #ae8a9e; l 19 13 22 13 1 #ae8a9e; l 10 16 13 16 1 #ae8a9e; l 19 16 22 16 1 #ae8a9e')
add('Ampulheta','#4b4a38',GOLD,'r 8 5 24 8; r 8 24 24 27; p 10 9 22 9 21 13 17 16 21 21 22 23 10 23 11 21 15 16 11 13 #d0dfe1; p 12 11 20 11 16 15 #e1b66e; p 16 19 12 23 20 23 #f5cc76; r 15 16 16 18 #e1b66e')
add('Planeta anelado','#333f62',B,'e 7 7 25 25; p 8 12 12 9 21 9 24 13 19 15 11 14 #b1ebf5; l 4 23 27 10 3 #f5cd8d; l 6 24 28 12 1 #fff3b0')
add('Cometa','#3e405b',O,'p 4 6 25 17 21 26 9 16 11 15; p 10 8 24 16 19 21 10 12 #ffd275; e 17 15 27 26 #f5dd9e; r 22 18 24 20 #fff7e6')
add('Foguete','#383b5b',R,'p 16 4 21 9 23 19 27 25 20 24 16 27 12 24 5 25 9 19 11 9; p 16 7 19 11 20 19 16 24 12 19 13 11 #e2edf3; e 13 12 19 18 #679cc1; p 13 25 19 25 16 29 #ffbc5c')
add('Satélite','#3a455d',S,'p 12 10 20 10 22 18 16 23 10 18; p 4 10 9 7 14 14 9 18 #7bcbed; p 23 15 28 11 29 19 24 23 #7bcbed; l 19 10 24 5 2 #f3d58b; r 13 13 18 15 #eef0df')
add('Montanha','#3c505b',S,'p 4 25 14 7 20 17 24 10 28 25; p 10 14 14 7 18 14 15 12 13 16 #eff7f3; p 21 15 24 10 27 17 24 15 #f2faf6; r 6 24 26 26 #80bb9a')
add('Vulcão','#5c403b',O,'p 4 26 12 13 20 13 28 26; p 12 13 20 13 23 19 18 16 16 22 13 16 9 20 #ffcd65; p 12 8 14 4 18 5 20 9 17 12 14 11 #eb6c45; r 8 24 24 26 #b2603f')
add('Onda','#294c62',B,'p 4 22 7 18 9 12 14 8 21 7 26 11 25 15 20 15 18 18 22 23 28 24 28 26 4 26; p 10 12 15 9 22 9 24 11 21 12 17 12 14 15 #d6f6f3; l 5 23 19 23 2 #79dfec')
add('Pinheiro','#394d43',G,'p 16 4 24 14 20 14 27 23 18 23 18 28 14 28 14 23 5 23 12 14 8 14; p 16 6 16 22 8 22 14 14 12 14 #b8e7a4; r 14 24 17 27 #c29462')
add('Flor de luz','#4c3f54',P,'e 12 5 20 14; e 6 10 15 19; e 17 10 26 19; e 9 17 18 26; e 14 17 23 26; e 12 12 20 20 #ffd178; r 14 13 17 15 #fff4c0')
add('Bola de futebol','#3d4e46',W,'e 5 5 27 27; p 16 9 22 14 20 21 12 21 10 14 #35464c; p 7 9 12 7 13 11 9 14 5 13 #35464c; p 24 8 27 13 23 15 20 11 #35464c; p 13 24 19 24 21 27 11 27 #35464c; l 10 14 6 20 1 #9ba6a5; l 22 14 27 20 1 #9ba6a5')
add('Bandeira de corrida','#3c4559',W,'l 8 5 8 27 2 #b9c7da; r 10 6 26 19; r 10 6 14 10 #333e50; r 20 6 24 10 #333e50; r 15 11 19 15 #333e50; r 10 16 14 19 #333e50; r 20 16 24 19 #333e50')
add('Volante','#414752',S,'e 5 5 27 27; e 9 9 23 23 #353e4a; l 8 13 24 13 4; l 16 15 16 25 4; e 12 12 20 20 #c2d0db; e 14 14 18 18 #e5ad65')
add('Troféu','#4e4633',GOLD,'p 9 6 23 6 22 16 19 20 17 20 17 24 23 25 23 27 9 27 9 25 15 24 15 20 13 20 10 16; l 9 9 5 9 2; l 5 9 6 15 2; l 6 15 11 16 2; l 23 9 27 9 2; l 27 9 26 15 2; l 26 15 21 16 2; r 12 8 15 15 #fff0a6')
add('Nota musical','#3d3d59',P,'r 14 6 17 22; p 17 6 26 9 26 13 17 10; e 6 20 17 27; r 15 7 16 20 #efd7ff; e 20 13 25 18 #dfb3f5')
add('Fones de ouvido','#3e4e61',B,'l 7 18 7 12 4; l 7 12 12 7 4; l 12 7 20 7 4; l 20 7 25 12 4; l 25 12 25 18 4; r 5 17 11 26; r 21 17 27 26; r 6 19 8 24 #dbf7f8; r 22 19 24 24 #dbf7f8')
add('Engrenagem','#454751',S,'p 13 4 19 4 20 8 23 9 27 8 29 14 25 17 26 21 28 24 23 28 19 25 15 26 12 28 7 24 8 20 4 17 5 11 9 10 12 8; e 10 10 22 22 #657889; e 13 13 19 19 #34404b; r 15 5 17 8 #e5edf1')
add('Diamante retro','#3a4a60',B,'p 7 8 25 8 28 14 16 27 4 14; p 7 8 13 8 10 14 4 14 #b9f0f5; p 13 8 19 8 22 14 10 14 #e0fcff; p 10 14 16 27 4 14 #6aaacb; p 22 14 16 27 28 14 #5899cc; l 10 14 22 14 1 #e0fcff')
assert len(entries)==64,len(entries)

def render(bg,col,commands):
    im=Image.new('RGBA',(32,32));d=ImageDraw.Draw(im)
    base=tuple(bytes.fromhex(bg[1:]))
    # beveled circular coin with hand-dithered gradient.
    for y in range(32):
      for x in range(32):
        dist=math.hypot(x-15.5,y-15.5)
        if dist>15.4:continue
        factor=.6 if dist>14.2 else (1.30 if dist>13.0 and y<17 else (.70 if dist>13 else 1.12-(y/32)*.31+((x+y)%2)*.025))
        im.putpixel((x,y),tuple(min(255,int(v*factor)) for v in base)+(255,))
    layer=Image.new('RGBA',(32,32));q=ImageDraw.Draw(layer)
    for command in commands.split(';'):
        a=command.split();kind=a.pop(0);color=a.pop() if a[-1].startswith('#') else col;n=list(map(int,a))
        if kind=='p':q.polygon(list(zip(n[::2],n[1::2])),fill=color)
        elif kind=='r':q.rectangle(n,fill=color)
        elif kind=='e':q.ellipse(n,fill=color)
        elif kind=='l':q.line(n[:4],fill=color,width=n[4])
    mask=layer.getchannel('A').filter(ImageFilter.MaxFilter(3))
    shadow=Image.new('RGBA',(32,32),'#17202b');shadow.putalpha(mask)
    im.alpha_composite(shadow);im.alpha_composite(layer)
    # strict circular crop, transparent corners.
    for y in range(32):
      for x in range(32):
        if math.hypot(x-15.5,y-15.5)>15.4:im.putpixel((x,y),(0,0,0,0))
    return im
OUT.mkdir(parents=True,exist_ok=True)
atlas=Image.new('RGBA',(256,256))
for i,(name,bg,col,commands) in enumerate(entries):atlas.paste(render(bg,col,commands),((i%8)*32,(i//8)*32))
atlas.save(OUT/'emblems.png',optimize=True)
(OUT/'emblems.json').write_text(json.dumps([x[0] for x in entries],ensure_ascii=False,indent=2)+'\n')
header='// Generated by scripts/generate-emblems.py; original emblem names.\n#pragma once\n#include <array>\nnamespace emblems { inline constexpr int count=64; inline constexpr std::array<const char*,64> names={\n'+',\n'.join(json.dumps(x[0],ensure_ascii=False) for x in entries)+'\n}; }\n'
(ROOT/'src/emblems.hpp').write_text(header)
