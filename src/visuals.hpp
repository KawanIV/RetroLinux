// R11.1 native artwork. Original geometric icons, drawn at the logical resolution.
#include <initializer_list>
struct Pt {int x,y;};
void polygon(SDL_Renderer* r,std::initializer_list<Pt> pts,SDL_Color c){
 std::vector<Pt> p(pts);if(p.size()<3)return;int lo=p[0].y,hi=lo;
 for(auto v:p){lo=std::min(lo,v.y);hi=std::max(hi,v.y);}
 for(int y=lo;y<=hi;y++){std::vector<int> xs;for(size_t i=0;i<p.size();i++){auto a=p[i],b=p[(i+1)%p.size()];if((a.y<=y&&b.y>y)||(b.y<=y&&a.y>y))xs.push_back(a.x+(y-a.y)*(b.x-a.x)/(b.y-a.y));}
 std::sort(xs.begin(),xs.end());for(size_t j=1;j<xs.size();j+=2)line(r,xs[j-1],y,xs[j],y,c);}
}
void thick(SDL_Renderer* r,int x,int y,int x2,int y2,int n,SDL_Color c){
 for(int i=-n/2;i<=n/2;i++){line(r,x+i,y,x2+i,y2,c);line(r,x,y+i,x2,y2+i,c);}
}
void ring(SDL_Renderer* r,int x,int y,int radius,int width,SDL_Color c,SDL_Color bg){circle(r,x,y,radius,c);circle(r,x,y,std::max(0,radius-width),bg);}
void icon(SDL_Renderer* r,const string& name,int x,int y,int s,SDL_Color c,SDL_Color bg){
 auto X=[&](int a){return x+a*s/100;};auto Y=[&](int a){return y+a*s/100;};
 auto box=[&](int a,int b,int w,int h){fill(r,{X(a),Y(b),std::max(1,w*s/100),std::max(1,h*s/100)},c);};
 auto dot=[&](int a,int b,int n){circle(r,X(a),Y(b),std::max(1,n*s/100),c);};
 auto cut=[&](int a,int b,int w,int h){fill(r,{X(a),Y(b),std::max(1,w*s/100),std::max(1,h*s/100)},bg);};
 auto now=[&](int a,int b,int d,int e,int width=6){thick(r,X(a),Y(b),X(d),Y(e),std::max(1,width*s/100),c);};
 auto circ=[&](int a,int b,int n,int w=6){ring(r,X(a),Y(b),n*s/100,std::max(1,w*s/100),c,bg);};
 auto poly=[&](std::initializer_list<Pt> a){std::vector<Pt> v(a); // fixed strokes for arbitrary size
  int lo=100,hi=0;for(auto p:v){lo=std::min(lo,p.y);hi=std::max(hi,p.y);}
  for(int yy=Y(lo);yy<Y(hi);yy++){std::vector<int> xx;for(size_t i=0;i<v.size();i++){auto p=v[i],q=v[(i+1)%v.size()];int py=Y(p.y),qy=Y(q.y);if((py<=yy&&qy>yy)||(qy<=yy&&py>yy))xx.push_back(X(p.x)+(yy-py)*(X(q.x)-X(p.x))/(qy-py));}std::sort(xx.begin(),xx.end());for(size_t i=1;i<xx.size();i+=2)line(r,xx[i-1],yy,xx[i],yy,c);}
 };
 if(name=="game"||name=="controller"){
  poly({{20,25},{77,25},{92,43},{97,74},{85,84},{70,66},{30,66},{15,84},{3,74},{8,43}});
  cut(22,37,10,29);cut(13,46,28,10);for(auto p:{Pt{68,38},Pt{81,49},Pt{68,60},Pt{55,49}})circle(r,X(p.x),Y(p.y),std::max(1,s*4/100),bg);
 }else if(name=="trophy"){box(29,14,42,8);poly({{27,22},{73,22},{68,51},{57,66},{43,66},{32,51}});now(28,25,12,25);now(12,25,12,44);now(12,44,30,58);now(72,25,88,25);now(88,25,88,44);now(88,44,70,58);box(46,64,8,16);box(29,81,42,8);}
 else if(name=="people"){dot(36,29,15);dot(72,32,12);poly({{10,83},{10,64},{19,51},{49,51},{60,64},{60,83}});poly({{64,58},{82,52},{94,65},{94,83},{65,83}});}
 else if(name=="folder"){poly({{8,24},{41,24},{48,36},{92,36},{92,82},{8,82}});cut(8,40,84,5);}
 else if(name=="globe"){circ(50,50,43,6);now(9,50,91,50,4);now(50,8,50,92,4);now(17,29,83,29,3);now(17,71,83,71,3);now(50,9,33,29,4);now(33,29,30,50,4);now(30,50,33,71,4);now(33,71,50,91,4);now(50,9,67,29,4);now(67,29,70,50,4);now(70,50,67,71,4);now(67,71,50,91,4);}
 else if(name=="nes"){box(5,28,90,45);cut(13,36,74,19);box(12,64,76,7);cut(62,60,8,5);cut(76,60,8,5);}
 else if(name=="mega"){poly({{14,30},{30,20},{70,20},{86,30},{96,75},{4,75}});circ(50,45,25,5);cut(17,67,16,4);cut(69,67,13,4);}
 else if(name=="snes"){poly({{13,25},{87,25},{96,69},{84,79},{16,79},{4,69}});cut(27,32,46,25);box(32,38,36,12);cut(17,65,24,5);cut(59,65,24,5);}
 else if(name=="ps1"){box(7,22,86,63);circ(50,45,23,4);cut(13,72,16,6);cut(71,72,16,6);}
 else if(name=="sms"){poly({{12,18},{88,18},{96,73},{4,73}});cut(24,23,52,18);box(29,27,42,9);cut(18,60,64,6);}
 else if(name=="n64"){poly({{20,20},{80,20},{93,56},{82,73},{67,60},{60,91},{40,91},{33,60},{18,73},{7,56}});cut(21,37,20,6);cut(28,30,6,20);dot(70,37,5);dot(78,45,5);circle(r,X(50),Y(58),std::max(1,s*7/100),bg);}
 else if(name=="saturn"){poly({{10,23},{89,23},{97,72},{3,72}});circ(50,42,19,4);cut(17,61,16,5);cut(39,61,22,5);cut(67,61,16,5);}
 else if(name=="monitor"||name=="resolution"){box(9,13,82,60);cut(15,19,70,48);box(46,70,8,14);box(29,84,42,7);if(name=="resolution"){now(23,28,38,39);now(77,28,62,39);now(23,58,38,47);now(77,58,62,47);}}
 else if(name=="gauge"){for(int a=180;a<=360;a+=5){double t=a*3.14159/180;dot(50+int(39*cos(t)),65+int(39*sin(t)),4);}for(int a=180;a<=360;a+=45){double t=a*3.14159/180;now(50+int(28*cos(t)),65+int(28*sin(t)),50+int(39*cos(t)),65+int(39*sin(t)),4);}dot(50,65,8);now(50,65,76,34,6);}
 else if(name=="audio"){box(10,38,20,25);poly({{30,38},{51,20},{51,80},{30,63}});for(int a=-55;a<=55;a+=5){double t=a*3.14159/180;dot(51+int(27*cos(t)),50+int(27*sin(t)),3);dot(51+int(41*cos(t)),50+int(41*sin(t)),3);}}
 else if(name=="wifi"){for(int n:{22,38,53})for(int a=225;a<=315;a+=5){double t=a*3.14159/180;dot(50+int(n*cos(t)),76+int(n*sin(t)),3);}dot(50,76,7);}
 else if(name=="bluetooth"){now(50,7,50,93);now(50,7,75,31);now(75,31,27,70);now(27,30,75,69);now(75,69,50,93);}
 else if(name=="arcade"){box(21,10,58,8);box(24,18,7,50);box(69,18,7,50);box(19,68,62,22);cut(29,75,42,9);}
 else if(name=="resume"){circ(50,50,40,7);poly({{39,29},{39,71},{72,50}});}
 else if(name=="chip"){box(24,24,52,52);cut(32,32,36,36);for(int i=31;i<=69;i+=13){box(i,10,5,14);box(i,76,5,14);box(10,i,14,5);box(76,i,14,5);}}
 else if(name=="diag"){box(8,18,84,64);cut(14,24,72,52);now(18,50,35,50,4);now(35,50,43,33,4);now(43,33,53,65,4);now(53,65,63,41,4);now(63,41,71,50,4);now(71,50,82,50,4);}
 else if(name=="image"){box(8,15,84,70);cut(14,21,72,58);dot(68,36,8);poly({{16,75},{37,44},{54,63},{65,52},{84,75}});}
 else if(name=="sleep"){dot(48,52,36);circle(r,X(66),Y(34),32*s/100,bg);}
 else if(name=="power"){for(int a=20;a<=340;a+=5){double t=(a-90)*3.14159/180;dot(50+int(35*cos(t)),52+int(35*sin(t)),4);}now(50,7,50,48,8);}
 else if(name=="install"){now(50,10,50,65,8);now(32,48,50,65);now(50,65,68,48);now(14,64,14,85);now(14,85,86,85);now(86,85,86,64);}
 else if(name=="plus"){circ(50,50,39,5);now(31,50,69,50);now(50,31,50,69);}
 else if(name=="refresh"){circ(50,50,35,6);poly({{70,12},{90,29},{65,29}});}
 else if(name=="back"){now(80,50,18,50);now(18,50,43,25);now(18,50,43,75);}
 else {box(12,20,76,64);cut(22,30,56,31);box(28,70,45,5);}
}
void nucleus(SDL_Renderer* r,int x,int y,int n){
 auto p=[&](int a,int b){return Pt{x+a*n/100,y+b*n/100};};
 polygon(r,{p(50,0),p(97,25),p(50,50),p(3,25)},{200,204,199,255});
 polygon(r,{p(3,25),p(50,50),p(50,98),p(3,72)},{116,125,119,255});
 polygon(r,{p(50,50),p(97,25),p(97,72),p(50,98)},{62,75,63,255});
 polygon(r,{p(18,23),p(75,49),p(18,82),p(18,69),p(54,48),p(18,34)},{232,240,224,255});
 polygon(r,{p(25,38),p(65,53),p(25,76)},{133,213,8,255});
}
