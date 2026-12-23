#pragma once
#include "avatar16_schema.hpp"
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <initializer_list>
#include <vector>
#include <fstream>
#include <filesystem>
namespace avatar16 {
constexpr int size=64;
using Image=std::array<uint32_t,size*size>;
using C=uint32_t;
constexpr C ink=0xff282839, white=0xfff9f5e9;
inline C rgb(C c){return c|0xff000000u;}
inline C shade(C c,int amount){auto f=[&](int n){return std::clamp(n+amount,0,255);};return rgb((f((c>>16)&255)<<16)|(f((c>>8)&255)<<8)|f(c&255));}
inline Values clamp(Values v){for(int i=0;i<field_count;i++)v[i]=std::clamp(v[i],0,int(fields[i].options.size())-1);return v;}
inline Values migrate(std::array<int,12> a){
 for(auto& n:a)n=std::max(0,n);
 Values v{};v[0]=a[0];v[1]=a[11]==0?0:a[11]==1?2:1;v[3]=a[2];v[4]=a[1]%4;v[5]=a[4]%4;v[9]=a[5]%4;v[10]=a[6]%4;v[12]=a[3]==7?6:a[0]==1?2:a[3]%6;v[13]=a[3];v[16]=a[10];v[23]=a[8];v[22]=a[9]?1:0;return clamp(v);
}
inline Values load(const std::filesystem::path& dir){
 Values v{};std::ifstream f(dir/"avatar-v3");if(f){for(auto& n:v){if(!(f>>n))break;}return clamp(v);}
 std::ifstream old(dir/"avatar-v2");if(old){std::array<int,12>a{};for(auto& n:a){if(!(old>>n))break;}return migrate(a);}return v;
}
struct Canvas {
 Image p{};
 void px(int x,int y,C c){if(x>=0&&x<size&&y>=0&&y<size)p[y*size+x]=c;}
 void rect(int x,int y,int w,int h,C c){for(int j=0;j<h;j++)for(int i=0;i<w;i++)px(x+i,y+j,c);}
 void line(int x,int y,int X,int Y,C c){int dx=std::abs(X-x),sx=x<X?1:-1,dy=-std::abs(Y-y),sy=y<Y?1:-1,e=dx+dy;for(;;){px(x,y,c);if(x==X&&y==Y)break;int n=2*e;if(n>=dy){e+=dy;x+=sx;}if(n<=dx){e+=dx;y+=sy;}}}
 struct Pt{int x,y;};
 // Pixel polygons drawn without antialiasing, with a hand-selected shade on the right.
 void poly(std::initializer_list<Pt> points,C base,C dark,C outline=ink){
  std::vector<Pt> v(points);if(v.size()<3)return;int minx=64,maxx=0,miny=64,maxy=0;for(auto t:v){minx=std::min(minx,t.x);maxx=std::max(maxx,t.x);miny=std::min(miny,t.y);maxy=std::max(maxy,t.y);}
  std::array<bool,size*size> mask{};
  for(int y=std::max(0,miny);y<=std::min(63,maxy);y++)for(int x=std::max(0,minx);x<=std::min(63,maxx);x++){
   bool in=false;for(size_t i=0,j=v.size()-1;i<v.size();j=i++){auto a=v[i],b=v[j];if((a.y>y+.5)!=(b.y>y+.5)&&x+.5<(double(b.x-a.x)*(y+.5-a.y)/(b.y-a.y)+a.x))in=!in;}if(in)mask[y*size+x]=true;}
  auto has=[&](int x,int y){return x>=0&&x<64&&y>=0&&y<64&&mask[y*size+x];};
  for(int y=std::max(0,miny);y<=std::min(63,maxy);y++)for(int x=std::max(0,minx);x<=std::min(63,maxx);x++)if(has(x,y))px(x,y,!has(x-1,y)||!has(x+1,y)||!has(x,y-1)||!has(x,y+1)?outline:(x>minx+(maxx-minx)*2/3?dark:base));
 }
 void box(int x,int y,int w,int h,C base,C dark){rect(x,y,w,h,ink);rect(x+1,y+1,w-2,h-2,base);rect(x+w-3,y+1,2,h-2,dark);}
};
inline Image pixels(Values raw){
 auto a=clamp(raw);Canvas c;
 const C skins[]={0xf3bc87,0xf3b4ae,0xd99958,0xb4774d,0x8b523b,0x68453b};
 const C hairs[]={0x795039,0x35313c,0xb95138,0xd4a449,0xa4a5a8,0x3a729e,0xc56e9d,0x437c62};
 const C cloth[]={0x438c65,0x426d9e,0xb94b51,0x8466a1,0xd28743,0x697482,0xdbd7c8,0x343b4b};
 const C pants[]={0x4b6590,0x393a4b,0x506d4a,0x974853,0x83614c,0x78818d,0xcac2b3,0x76618a};
 const C shoes[]={0xded6c6,0x3a3844,0x886548,0x3f6e9d,0xb45150,0x498464};
 const C eyes[]={0x704335,0x438fb9,0x57975b,0x858a94,0xb88745,0x393443};
 const C bgs[]={0xdcead3,0xd2e8f3,0xe0d8ef,0xf3e2c0,0xd9dce1,0x242c3d};
 C sk=rgb(skins[a[3]]),sd=shade(sk,-36),sl=shade(sk,25),ha=rgb(hairs[a[13]]),hd=shade(ha,-30),hl=shade(ha,32),top=rgb(cloth[a[16]]),td=shade(top,-35),tl=shade(top,32),bot=rgb(pants[a[19]]),bd=shade(bot,-30),shoe=rgb(shoes[a[21]]);
 if(a[28]){c.rect(0,0,64,64,rgb(bgs[a[29]]));
  if(a[28]==2){c.rect(0,43,64,21,0xff93af78);for(int x=0;x<64;x+=12){c.rect(x+4,18,3,30,0xff75553f);c.poly({{x,28},{x+6,11},{x+13,28},{x+11,36},{x+1,36}},0xff4c8965,0xff367256,0xff4c8965);}}
  if(a[28]==3){c.poly({{0,47},{15,16},{30,47},{46,10},{64,45},{64,64},{0,64}},0xff8ca2ac,0xff688798,0xff8ca2ac);c.rect(0,50,64,14,0xff92a98d);}
  if(a[28]==4){for(int x=0;x<64;x+=9){int h=15+(x*7)%23;c.rect(x,52-h,8,h,0xff84939f);for(int y=54-h;y<50;y+=5)c.rect(x+2,y,2,2,0xffe6dba4);}c.rect(0,52,64,12,0xffadb2b5);}
  if(a[28]==5){c.rect(0,0,64,64,0xff243451);for(int n=0;n<22;n++)c.px((n*13+3)%64,(n*17+1)%60,n%3?0xffb7c6de:0xffffe4a4);}
 }
 int offset=a[2]==1?3:a[2]==2?-2:0, H=offset;
 int w=a[1]==1?12:a[1]==2?8:10;
 int faceW=a[4]==1?11:a[4]==2?11:a[4]==3?9:10;
 int left=32-faceW,right=32+faceW, hairTop=8+H-(a[14]==2?2:0)+(a[14]==1?1:0);
 // shadow and optional vehicle under the character, not animated in this revision.
 if(a[27]){c.poly({{11,55},{49,55},{56,59},{52,62},{10,62},{6,59}},0xff527b9b,0xff2d496a);c.rect(14,59,6,3,ink);c.rect(44,59,6,3,ink);if(a[27]==2){c.box(11,49,12,10,0xffcf7651,0xff86453f);c.box(44,49,8,10,0xffcf7651,0xff86453f);}}
 else if(a[28])c.rect(19,59,26,2,0xff77897b);
 // Back hair and ponytails behind the torso.
 if(a[12]==2||a[12]==7)c.poly({{left-2,14+H},{right+2,14+H},{right+4,36+H},{right,39+H},{left,39+H},{left-4,36+H}},ha,hd);
 if(a[12]==4)c.poly({{right-2,14+H},{right+6,15+H},{right+9,26+H},{right+5,37+H},{right+1,34+H}},ha,hd);
 // Limbs with dark pixel contours and two-tone shading.
 int waist=42+H, legEnd=54, knee=47+H;
 c.poly({{32-w,waist-2},{32+w,waist-2},{32+w,waist+5},{38,legEnd},{33,legEnd},{31,waist+7},{29,legEnd},{24,legEnd},{32-w,waist+5}},bot,bd);
 if(a[18]==1||a[18]==2){c.box(24,knee,6,legEnd-knee,sk,sd);c.box(34,knee,6,legEnd-knee,sk,sd);}
 if(a[18]==2)c.poly({{32-w,waist-1},{32+w,waist-1},{32+w+3,knee+1},{32-w-3,knee+1}},bot,bd);
 if(a[18]==3){c.rect(23,waist+3,4,4,bd);c.rect(37,waist+3,4,4,bd);}
 for(int side:{-1,1}){
  int x=side<0?22:34;
  if(a[20]==2)c.box(x+1,53,8,5,sk,sd);
  else{int sy=a[20]==1?50:a[20]==3?55:54;c.box(x,sy,10,59-sy,shoe,shade(shoe,-34));c.rect(x+1,57,8,1,a[20]==3?shade(shoe,-35):white);if(a[20]==0)c.rect(x+3,55,4,1,white);}
 }
 // Torso and sleeves.
 c.box(28,28+H,8,7,sk,sd);
 c.poly({{32-w-1,31+H},{27,30+H},{37,30+H},{32+w+1,31+H},{32+w+1,42+H},{32+w-2,45+H},{32-w+2,45+H},{32-w-1,42+H}},top,td);
 for(int side:{-1,1}){
  int x=side<0?32-w-5:32+w-1;
  c.poly({{x,33+H},{x+6,31+H},{x+6,40+H},{x+4,46+H},{x,45+H}},sk,sd);
  c.box(x,32+H,6,a[15]==1||a[15]==2?11:6,top,td);c.rect(x+1,33+H,2,2,tl);
 }
 c.rect(32-w+2,33+H,2,7,tl);
 if(a[15]==1||a[15]==5){c.rect(31,32+H,2,12,td);c.rect(32,33+H,1,9,white);}
 if(a[15]==2){c.rect(27,32+H,10,2,td);c.rect(29,35+H,1,4,white);c.rect(34,35+H,1,4,white);c.rect(28,40+H,8,3,td);}
 if(a[15]==3){c.rect(32-w+1,40+H,2*w-1,2,0xffc1a466);c.rect(30,40+H,4,3,ink);}
 if(a[15]==4){c.box(23,32+H,6,5,0xffbfc4c9,0xff7d8a96);c.box(35,32+H,6,5,0xffbfc4c9,0xff7d8a96);c.rect(28,35+H,8,7,shade(top,30));c.rect(32,35+H,1,7,td);}
 if(a[17]){C m=a[17]==5?0xffcfdaee:0xfff9d881;int y=35+H;switch(a[17]){case 1:c.rect(31,y,2,6,m);c.rect(29,y+2,6,2,m);break;case 2:c.rect(29,y,2,2,m);c.rect(33,y,2,2,m);c.rect(31,y+2,2,2,m);c.rect(29,y+4,6,1,m);break;case 3:c.line(34,y,30,y+3,m);c.line(30,y+3,34,y+3,m);c.line(34,y+3,30,y+6,m);break;case 4:c.line(29,y+5,34,y,m);c.line(28,y+3,31,y+6,m);break;case 5:c.rect(30,y+1,4,4,m);c.line(28,y+4,36,y+1,white);break;}}
 // Face is drawn as a faceted 16-bit portrait, with visible ears and jaw.
 c.box(left-2,20+H,4,6,sk,sd);c.box(right-1,20+H,4,6,sk,sd);
 int jaw=a[4]==2?2:a[4]==3?5:3;
 c.poly({{left+3,13+H},{right-3,13+H},{right,17+H},{right,25+H},{right-jaw,29+H},{left+jaw,29+H},{left,25+H},{left,17+H}},sk,sd);
 c.rect(left+3,16+H,2,4,sl);c.rect(left+2,24+H,3,1,sd);c.rect(right-5,24+H,3,1,sd);
 // Top/front hair with stepped highlights; cap, fringe, curls and braids.
 if(a[12]!=6){
  c.poly({{left-1,16+H},{left-1,12+H},{left+3,hairTop},{right-3,hairTop},{right+1,12+H},{right+2,22+H},{right-1,21+H},{right-2,16+H},{left+3,17+H},{left+2,22+H},{left-1,22+H}},ha,hd);
  c.line(left+4,hairTop+2,32,hairTop+1,hl);c.line(left+4,hairTop+3,left+2,14+H,hl);
  if(a[12]==1||a[12]==2){c.poly({{left+2,13+H},{right,12+H},{right-2,22+H},{right-5,20+H},{right-7,17+H},{left+4,18+H}},ha,hd,hd);c.line(27,13+H,35,15+H,hl);}
  if(a[12]==3||a[12]==7){for(int i=0;i<5;i++){int x=left-1+4*i,y=hairTop+(i%2);c.box(x,y,6,6,ha,hd);c.rect(x+1,y+1,2,1,hl);}if(a[12]==7)for(int y=24+H;y<36+H;y+=4){c.box(left-3,y,5,5,ha,hd);c.box(right-1,y,5,5,ha,hd);}}
  if(a[12]==5){c.poly({{27,13+H},{28,hairTop-3},{32,hairTop-4},{36,hairTop-3},{38,13+H}},ha,hd);c.rect(30,hairTop-2,2,5,hl);}
 }
 // Detailed eye styles and eyebrow shape/thickness.
 int ey=20+H;for(int side:{-1,1}){
  int ex=side<0?25:35;int ew=a[5]==3?3:4,eh=a[5]==1?4:a[5]==2?2:3;
  c.rect(ex,ey,ew,eh,white);c.rect(ex+1,ey,2,eh,rgb(eyes[a[6]]));c.px(ex+1,ey,ink);c.px(ex+2,ey,white);c.line(ex,ey-1,ex+ew-1,ey-1,ink);
  int by=ey-3;if(a[7]==1)c.line(ex,by,ex+ew-1,by-1,hd);else if(a[7]==2||a[11]==2)c.line(ex,by+(side>0?1:0),ex+ew-1,by+(side<0?1:0),hd);else c.line(ex,by,ex+ew-1,by,hd);
  if(a[8]==2)c.rect(ex,by-1,ew,1,hd);if(a[8]==1)c.px(ex+ew-1,by,sk);
 }
 c.px(32,24+H,sd);if(a[9]==1)c.rect(32,22+H,1,3,sd);if(a[9]==2)c.rect(30,24+H,4,1,sd);if(a[9]==3)c.px(31,23+H,sl);
 int mw=a[10]==2?6:a[10]==3?2:4;C mouth=0xff8c4a4b;int my=26+H;
 if(a[11]==1){c.line(32-mw/2,my,31,my+1,mouth);c.line(31,my+1,33,my+1,mouth);c.line(33,my+1,32+mw/2,my,mouth);c.rect(31,my,2,1,white);}
 else if(a[11]==3){c.rect(31,my-1,3,3,mouth);c.px(32,my,ink);}
 else{c.rect(32-mw/2,my,mw,a[10]==1?2:1,mouth);}
 if(a[0]==1){c.px(24,ey-1,ink);c.px(39,ey-1,ink);c.px(left-1,25+H,0xfff9d881);c.px(right,25+H,0xfff9d881);}
 if(a[23]){for(int x:{23,33}){if(a[23]==3)c.box(x,ey-2,9,6,0xff3c4658,0xff303747);else{c.line(x+1,ey-2,x+7,ey-2,ink);c.line(x,ey-1,x,ey+3,ink);c.line(x+8,ey-1,x+8,ey+3,ink);c.line(x+1,ey+4,x+7,ey+4,ink);if(a[23]==1){c.px(x,ey-2,ink);c.px(x+8,ey+4,ink);}}}c.line(31,ey,33,ey,ink);}
 if(a[24]==1)c.rect(left,ey-1,right-left,2,0xffa44952);else if(a[24]>=2)c.poly({{left+1,24+H},{right-1,24+H},{right-4,29+H},{left+4,29+H}},a[24]==2?0xff444c59:0xffe2e5de,0xff89969d);
 if(a[22]){C hc=top;if(a[22]==1){c.poly({{left-1,12+H},{left+4,6+H},{right-3,6+H},{right+1,10+H},{right+6,13+H},{left-1,13+H}},hc,td);c.rect(left,13+H,right-left+5,2,ink);}
 else if(a[22]==2){c.poly({{left-2,13+H},{left,7+H},{right-1,7+H},{right+2,13+H},{right+2,15+H},{left-2,15+H}},hc,td);c.rect(left,12+H,right-left,2,tl);}
 else if(a[22]==3){c.box(left+2,5+H,right-left-4,9,0xff9c7852,0xff674d42);c.box(left-4,12+H,right-left+8,4,0xffb98d54,0xff76533b);}
 else{c.poly({{left-2,15+H},{left-1,8+H},{right+1,8+H},{right+3,15+H},{right+1,19+H},{left-2,19+H}},0xff92a7b5,0xff5f7186);c.rect(left+2,12+H,right-left-4,3,0xffd4edf1);}}
 // Original accessory sprites, not licensed character assets.
 if(a[25]==1){c.line(46,45+H,55,26+H,ink);c.line(47,43+H,56,25+H,0xff64caba);c.line(48,41+H,56,25+H,0xffe1ffdf);c.line(45,42+H,50,44+H,ink);}
 if(a[25]==2){c.poly({{46,39+H},{50,37+H},{58,48+H},{56,52+H},{53,53+H},{46,43+H}},0xffcc8055,0xff805044);c.rect(47,43+H,3,3,ink);c.rect(54,49+H,3,3,ink);}
 if(a[25]==3){c.box(44,41+H,13,7,0xffd3d9d4,0xff6b7c82);c.rect(46,43+H,4,1,ink);c.px(48,42+H,ink);c.px(48,44+H,ink);c.px(53,43+H,0xffb94b51);}
 if(a[25]==4){c.line(47,53,50,22+H,ink);c.line(48,51,51,24+H,0xffb88745);c.box(47,20+H,8,8,0xffa3c7ec,0xff647ca5);}
 if(a[26]){int x=46,y=49;C pet=a[26]==1?0xffb98155:a[26]==2?0xffb8a087:0xffa4bac6;
  c.poly({{x,y},{x+2,y-4},{x+5,y},{x+9,y-4},{x+11,y},{x+13,y+7},{x+11,y+10},{x+1,y+10},{x-1,y+7}},pet,shade(pet,-36));c.px(x+3,y+3,ink);c.px(x+8,y+3,ink);c.px(x+6,y+5,ink);if(a[26]==3)c.rect(x+3,y-1,6,2,0xff5faea3);else c.line(x+12,y+8,x+15,y+3,pet);}
 if(a[30]){C s=0xffe9be62;c.rect(56,3,2,8,s);c.rect(53,6,8,2,s);c.px(54,4,s);c.px(59,4,s);}
 return c.p;
}
}
