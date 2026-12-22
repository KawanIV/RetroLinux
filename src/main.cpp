#include <SDL.h>
#include <SDL_ttf.h>
#include <algorithm>
#include <array>
#include <cctype>
#include <chrono>
#include <cstdint>
#include <fstream>
#include <cstdlib>
#include <filesystem>
#include <iostream>
#include <map>
#include <memory>
#include <string>
#include <vector>
#include <sys/wait.h>
#include <unistd.h>
namespace fs=std::filesystem;
using std::string;
struct System {string name, sub, folder; SDL_Color accent; std::vector<string> ext;};
const std::array<System,7> systems{{
 {"Nintendinho","Nintendo NES","NES",{237,101,106,255},{".nes",".fds",".zip"}},
 {"Mega Drive","Sega Mega Drive","MegaDrive",{92,167,250,255},{".md",".gen",".smd",".bin",".zip"}},
 {"Super Nintendo","Nintendo SNES","SNES",{169,139,250,255},{".sfc",".smc",".zip"}},
 {"PlayStation","Sony PS1","PS1",{88,205,169,255},{".cue",".chd",".pbp",".m3u",".iso"}},
 {"Master System","Sega Master System","MasterSystem",{244,171,85,255},{".sms",".sg",".zip"}},
 {"Nintendo 64","Nintendo N64","N64",{101,192,112,255},{".n64",".z64",".v64",".zip"}},
 {"Saturn","Sega Saturn","Saturn",{130,159,236,255},{".cue",".chd",".iso",".m3u",".ccd"}}
}};
constexpr int consoleCount=static_cast<int>(systems.size()), columns=4;
SDL_Rect consoleRect(int i){return {48+(i%columns)*302,145+(i/columns)*180,278,160};}
SDL_Rect actionRect(int i){return {48+i*302,535,278,80};}
SDL_Rect powerRect(int i){return {300+i*234,410,220,54};}
bool contains(SDL_Rect q,int x,int y){return x>=q.x&&x<q.x+q.w&&y>=q.y&&y<q.y+q.h;}
// Offscreen logical canvas keeps the original 1280x720 layout at any resolution.
SDL_Rect viewport(int width,int height){
 if(width<=0||height<=0)return {0,0,0,0};
 int w=width,h=height;
 if(std::int64_t(width)*720>std::int64_t(height)*1280)w=int(std::int64_t(height)*1280/720);
 else h=int(std::int64_t(width)*720/1280);
 return {(width-w)/2,(height-h)/2,w,h};
}
bool logicalPoint(int width,int height,int& x,int& y){
 auto q=viewport(width,height);
 if(!contains(q,x,y))return false;
 x=int(std::int64_t(x-q.x)*1280/q.w);y=int(std::int64_t(y-q.y)*720/q.h);
 return true;
}
const SDL_Color ink{238,242,249,255}, dim{153,168,190,255}, dark{12,18,28,255}, panel{25,35,51,255}, focus{47,64,84,255};
string lower(string s){for(char& c:s)c=char(std::tolower(static_cast<unsigned char>(c)));return s;}
std::vector<fs::path> games(const fs::path& root,const System& sys){
 std::vector<fs::path> out; std::error_code ec;
 auto dir=root/sys.folder;
 fs::recursive_directory_iterator it(dir,fs::directory_options::skip_permission_denied,ec), end;
 for(;!ec&&it!=end;it.increment(ec)){
  std::error_code e; if(!it->is_regular_file(e)||it->is_symlink(e))continue;
  auto ext=lower(it->path().extension().string());
  if(std::find(sys.ext.begin(),sys.ext.end(),ext)!=sys.ext.end())out.push_back(it->path());
 }
 std::sort(out.begin(),out.end(),[](auto&a,auto&b){return lower(a.filename().string())<lower(b.filename().string());});
 return out;
}
void fill(SDL_Renderer* r, SDL_Rect p,SDL_Color c){SDL_SetRenderDrawColor(r,c.r,c.g,c.b,c.a);SDL_RenderFillRect(r,&p);}
void outline(SDL_Renderer* r, SDL_Rect p,SDL_Color c){SDL_SetRenderDrawColor(r,c.r,c.g,c.b,c.a);for(int i=0;i<3;i++){SDL_RenderDrawRect(r,&p);p.x++;p.y++;p.w-=2;p.h-=2;}}
struct Font{TTF_Font* p; explicit Font(int sz):p(TTF_OpenFont("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",sz)){}~Font(){if(p)TTF_CloseFont(p);}};
void txt(SDL_Renderer* r,TTF_Font* f,const string& s,int x,int y,SDL_Color c,int maxw=10000){
 if(!f||s.empty())return;
 SDL_Surface* surface=TTF_RenderUTF8_Blended(f,s.c_str(),c);if(!surface)return;
 SDL_Texture* t=SDL_CreateTextureFromSurface(r,surface);if(t){SDL_Rect dst{x,y,std::min(surface->w,maxw),surface->h};SDL_Rect src{0,0,dst.w,dst.h};SDL_RenderCopy(r,t,&src,&dst);SDL_DestroyTexture(t);}SDL_FreeSurface(surface);
}
// Horizonte: original console-inspired dashboard, no commercial dashboard assets.
const SDL_Color hzBg{11,23,25,255}, hzPanel{24,43,44,255}, hzMuted{167,190,183,255},
                hzLime{197,244,122,255}, hzText{239,249,237,255}, hzEdge{54,77,75,255};
SDL_Color shade(SDL_Color c,int n){return {Uint8(int(c.r)*n/100),Uint8(int(c.g)*n/100),Uint8(int(c.b)*n/100),255};}
void line(SDL_Renderer* r,int x1,int y1,int x2,int y2,SDL_Color c){
 SDL_SetRenderDrawColor(r,c.r,c.g,c.b,c.a);SDL_RenderDrawLine(r,x1,y1,x2,y2);
}
void circle(SDL_Renderer* r,int x,int y,int rad,SDL_Color c){
 SDL_SetRenderDrawColor(r,c.r,c.g,c.b,c.a);
 for(int cy=-rad;cy<=rad;cy++){int cx=0;while((cx+1)*(cx+1)+cy*cy<=rad*rad)++cx;SDL_RenderDrawLine(r,x-cx,y+cy,x+cx,y+cy);}
}
void hzBackground(SDL_Renderer* r){
 fill(r,{0,0,1280,720},hzBg);
 for(int i=0;i<12;i++)fill(r,{0,i*40,1280,40},{Uint8(15+i/3),Uint8(36-i),Uint8(37-i),255});
 fill(r,{0,0,1280,5},hzLime);
 line(r,48,99,1232,99,hzEdge);
}
SDL_Rect hzCard(int slot){return slot==0?SDL_Rect{48,205,278,245}:slot==1?SDL_Rect{346,172,588,311}:SDL_Rect{954,205,278,245};}
SDL_Rect hzGameRow(int i){return {48,164+i*59,716,51};}
// Deliberately stylised, original media glyphs: cartridge, disc or controller.
// Constructed at native resolution with a handful of filled rectangles/circles.
void mediaGlyph(SDL_Renderer* r,int x,int y,int size,int console,SDL_Color accent){
 const SDL_Color body{211,227,221,255}, screen{27,45,48,255};
 auto q=[&](int a,int b,int w,int h,SDL_Color c){fill(r,{x+a*size/100,y+b*size/100,w*size/100,h*size/100},c);};
 if(console==3||console==6){
  // Disc and central hub.
  circle(r,x+size/2,y+size/2,size*41/100,body);
  circle(r,x+size/2,y+size/2,size*32/100,shade(accent,83));
  circle(r,x+size/2,y+size/2,size*20/100,body);
  circle(r,x+size/2,y+size/2,size*9/100,screen);
  q(69,23,12,7,body);
 }else if(console==5){
  // Generic gamepad, not a reproduction of a commercial controller.
  q(11,33,78,36,body);q(18,22,64,10,body);
  circle(r,x+size*22/100,y+size*64/100,size*15/100,body);
  circle(r,x+size*78/100,y+size*64/100,size*15/100,body);
  q(24,39,9,25,screen);q(16,47,25,9,screen);
  circle(r,x+size*71/100,y+size*43/100,size*6/100,accent);
  circle(r,x+size*82/100,y+size*54/100,size*6/100,screen);
 }else{
  q(20,9,60,76,body);q(13,20,74,58,body);
  q(27,25,46,35,screen);q(31,30,38,23,accent);
  q(28,70,44,15,shade(accent,55));q(36,84,28,5,screen);
  q(35,38,30,6,body);
 }
}
bool boundedBmp(const fs::path& file){
 std::error_code ec;auto bytes=fs::file_size(file,ec);
 if(ec||bytes<54||bytes>8u*1024u*1024u)return false;
 std::ifstream in(file,std::ios::binary);std::array<unsigned char,54> h{};
 if(!in.read(reinterpret_cast<char*>(h.data()),h.size())||h[0]!='B'||h[1]!='M')return false;
 auto u32=[&](int i){return std::uint32_t(h[i])|(std::uint32_t(h[i+1])<<8)|(std::uint32_t(h[i+2])<<16)|(std::uint32_t(h[i+3])<<24);};
 auto w=u32(18),height=u32(22);
 // Only ordinary uncompressed 24/32-bit BMPs, positive dimensions, <=1024x1024.
 return u32(14)>=40&&w>0&&w<=1024&&height>0&&height<=1024&&h[26]==1&&h[27]==0
        &&(h[28]==24||h[28]==32)&&h[29]==0&&u32(30)==0;
}
string readTheme(const fs::path& path){
 std::error_code ec;if(!fs::exists(path,ec))return ec?"classic":"horizonte";
 std::ifstream in(path);string value;in>>value;return value=="horizonte"?"horizonte":"classic";
}
struct Menu{
 SDL_Window* w; SDL_Renderer* r; SDL_Surface* canvas; bool frameOk=false; Font big{38}, medium{24}, small{17};
 fs::path root,themeFile; string theme; int lastConsole=0; int home=0,system=-1,selected=0,offset=0; bool dirty=true,done=false,windowed=false,power=false;
 string status; fs::path coverKey; SDL_Texture* cover=nullptr; int coverW=0,coverH=0; std::vector<fs::path> list; std::map<SDL_JoystickID,SDL_GameController*> pads; pid_t child=-1; int axis=0;
 Menu(SDL_Window* win,SDL_Renderer* ren,SDL_Surface* surface,fs::path p,bool winmode,fs::path preference):w(win),r(ren),canvas(surface),root(std::move(p)),themeFile(std::move(preference)),theme(readTheme(themeFile)),windowed(winmode){for(int i=0;i<SDL_NumJoysticks();i++)connect(i);}
 ~Menu(){closePads();clearCover();}
 void clearCover(){if(cover)SDL_DestroyTexture(cover);cover=nullptr;coverKey.clear();}
 bool drawCover(const fs::path& rom,SDL_Rect area){
  auto path=root.parent_path()/"Capas"/systems[system].folder/(rom.stem().string()+".bmp");
  if(path!=coverKey){
   clearCover();coverKey=path;
   if(boundedBmp(path)){
    if(auto* image=SDL_LoadBMP(path.c_str())){
     coverW=image->w;coverH=image->h;cover=SDL_CreateTextureFromSurface(r,image);SDL_FreeSurface(image);
    }
   }
  }
  if(!cover)return false;
  int width=area.w,height=area.h;
  if(std::int64_t(width)*coverH>std::int64_t(height)*coverW)width=int(std::int64_t(height)*coverW/coverH);
  else height=int(std::int64_t(width)*coverH/coverW);
  SDL_Rect dst{area.x+(area.w-width)/2,area.y+(area.h-height)/2,width,height};
  return SDL_RenderCopy(r,cover,nullptr,&dst)==0;
 }
 bool modern() const{return theme=="horizonte";}
 int shownConsole() const{return home<consoleCount?home:lastConsole;}
 int cardConsole(int slot) const{return (shownConsole()+slot-1+consoleCount)%consoleCount;}
 int pageSize() const{return modern()?7:8;}
 void reloadTheme(){theme=readTheme(themeFile);if(home<consoleCount)lastConsole=home;dirty=true;}
 void ensureVisible(){
  int rows=pageSize();selected=std::clamp(selected,0,std::max(0,int(list.size())-1));
  offset=std::clamp(offset,0,std::max(0,int(list.size())-rows));
  if(selected<offset)offset=selected;
  if(selected>=offset+rows)offset=selected-rows+1;
 }

 void connect(int i){if(SDL_IsGameController(i)){auto* c=SDL_GameControllerOpen(i);if(c){auto id=SDL_JoystickInstanceID(SDL_GameControllerGetJoystick(c));if(pads.count(id))SDL_GameControllerClose(c);else pads[id]=c;}}dirty=true;}
 void closePads(){for(auto& p:pads)SDL_GameControllerClose(p.second);pads.clear();axis=0;}
 void refresh(){if(system>=0){clearCover();list=games(root,systems[system]);ensureVisible();}dirty=true;}
 void start(std::vector<string> args){
  if(child>0)return;
  std::vector<char*> argv;for(auto& a:args)argv.push_back(a.data());argv.push_back(nullptr);
  closePads();SDL_MinimizeWindow(w);pid_t p=fork();
  if(p==0){execvp(argv[0],argv.data());_exit(127);}
  if(p<0){status="Não foi possível abrir o aplicativo.";restore();return;}child=p;status.clear();
 }
 void restore(){SDL_RestoreWindow(w);SDL_ShowWindow(w);SDL_RaiseWindow(w);SDL_SetWindowInputFocus(w);for(int i=0;i<SDL_NumJoysticks();i++)connect(i);SDL_FlushEvents(SDL_KEYDOWN,SDL_KEYUP);SDL_FlushEvents(SDL_CONTROLLERAXISMOTION,SDL_CONTROLLERBUTTONUP);dirty=true;}
 void poll(){if(child<=0)return;int st=0;pid_t p=waitpid(child,&st,WNOHANG);if(p==child){child=-1;if(!WIFEXITED(st)||WEXITSTATUS(st)!=0)status="Aplicativo encerrado com erro. Confira os arquivos e a configuração.";reloadTheme();ensureVisible();restore();}}
 void move(int dx,int dy){
  if(power){if(dx||dy){selected=(selected+(dx?dx:dy)+3)%3;dirty=true;}return;}
  if(system<0&&modern()){
   if(home<consoleCount){
    if(dx)home=(home+dx+consoleCount)%consoleCount;
    lastConsole=home;
    if(dy)home=consoleCount;
   }else{
    if(dx)home=consoleCount+(home-consoleCount+dx+4)%4;
    if(dy)home=lastConsole;
   }
  }else if(system<0){
   int row=home<consoleCount?home/columns:2;
   int col=home<consoleCount?home%columns:home-consoleCount;
   if(dy)row=(row+dy+3)%3;
   int count=row==1?consoleCount-columns:columns;
   col=std::min(col,count-1);
   if(dx)col=(col+dx+count)%count;
   home=row==2?consoleCount+col:row*columns+col;
  }
  else if(!list.empty()){selected=std::clamp(selected+dy+dx*pageSize(),0,int(list.size())-1);ensureVisible();}
  dirty=true;
 }
 void back(){if(power){power=false;selected=0;}else if(system>=0){system=-1;list.clear();clearCover();}else if(windowed)done=true;status.clear();dirty=true;}
 void activate(){
  status.clear();
  if(power){int action=selected;power=false;selected=0;
   if(action!=0){if(windowed)status="Operação de energia bloqueada no modo de desenvolvimento.";else start({"systemctl",action==1?"reboot":"poweroff"});}dirty=true;return;}
  if(system<0){
   if(home<consoleCount){lastConsole=home;system=home;selected=offset=0;refresh();}
   else if(home==consoleCount)start({"retrolinux-app","files",root.parent_path().string()});
   else if(home==consoleCount+1)start({"retrolinux-app","browser"});
   else if(home==consoleCount+2)start({"retrolinux-settings"});
   else{power=true;selected=0;dirty=true;}
  }else if(!list.empty()){
   start({"retrolinux-emulators","--launch",systems[system].folder,list[selected].string()});
  }
 }
 void event(const SDL_Event& e){
  if(child>0)return;
  if(e.type==SDL_QUIT){if(windowed)done=true;return;}
  if(e.type==SDL_WINDOWEVENT){if(e.window.event==SDL_WINDOWEVENT_EXPOSED||e.window.event==SDL_WINDOWEVENT_SIZE_CHANGED||e.window.event==SDL_WINDOWEVENT_RESTORED)dirty=true;return;}
  if(e.type==SDL_CONTROLLERDEVICEADDED){connect(e.cdevice.which);return;}
  if(e.type==SDL_CONTROLLERDEVICEREMOVED){auto it=pads.find(e.cdevice.which);if(it!=pads.end()){SDL_GameControllerClose(it->second);pads.erase(it);}axis=0;dirty=true;return;}
  if(e.type==SDL_KEYDOWN){switch(e.key.keysym.sym){case SDLK_UP:move(0,-1);break;case SDLK_DOWN:move(0,1);break;case SDLK_LEFT:move(-1,0);break;case SDLK_RIGHT:move(1,0);break;case SDLK_RETURN:activate();break;case SDLK_ESCAPE:back();break;case SDLK_F5:refresh();break;default:break;}return;}
  if(e.type==SDL_CONTROLLERBUTTONDOWN){switch(e.cbutton.button){case SDL_CONTROLLER_BUTTON_DPAD_UP:move(0,-1);break;case SDL_CONTROLLER_BUTTON_DPAD_DOWN:move(0,1);break;case SDL_CONTROLLER_BUTTON_DPAD_LEFT:move(-1,0);break;case SDL_CONTROLLER_BUTTON_DPAD_RIGHT:move(1,0);break;case SDL_CONTROLLER_BUTTON_A:activate();break;case SDL_CONTROLLER_BUTTON_B:back();break;case SDL_CONTROLLER_BUTTON_Y:refresh();break;default:break;}}
  if(e.type==SDL_CONTROLLERAXISMOTION&&(e.caxis.axis==SDL_CONTROLLER_AXIS_LEFTX||e.caxis.axis==SDL_CONTROLLER_AXIS_LEFTY)){int v=e.caxis.value;int k=(e.caxis.axis==SDL_CONTROLLER_AXIS_LEFTX?1:2)*(v>0?1:-1);if(abs(v)<10000){axis=0;}else if(abs(v)>22000&&axis!=k){axis=k;move(abs(k)==1?(k>0?1:-1):0,abs(k)==2?(k>0?1:-1):0);}}
  if(e.type==SDL_MOUSEBUTTONDOWN&&e.button.button==SDL_BUTTON_LEFT){int x=e.button.x,y=e.button.y; int width,height;SDL_GetWindowSize(w,&width,&height);if(!logicalPoint(width,height,x,y))return;
   if(power){for(int i=0;i<3;i++)if(contains(powerRect(i),x,y)){selected=i;activate();return;}return;}
   if(system<0){
    if(modern()){
     for(int i=0;i<3;i++)if(contains(hzCard(i),x,y)){
      home=cardConsole(i);lastConsole=home;dirty=true;if(i==1)activate();return;
     }
    }else for(int i=0;i<consoleCount;i++)if(contains(consoleRect(i),x,y)){home=i;activate();return;}
    for(int i=0;i<4;i++)if(contains(actionRect(i),x,y)){home=consoleCount+i;activate();return;}}
   else if(modern()){
    if(!list.empty()&&contains({812,479,398,54},x,y)){activate();return;}
    for(int i=0;i<pageSize();i++)if(contains(hzGameRow(i),x,y)&&offset+i<int(list.size())){int n=offset+i;if(n==selected)activate();else{selected=n;dirty=true;}return;}
   }
   else if(x>=48&&x<1232&&y>=150&&y<150+8*57){int n=offset+(y-150)/57;if(n<int(list.size())){selected=n;activate();}}
  }
 }
 void modernDraw(){
  hzBackground(r);
  // Original Pixel/R mark.
  fill(r,{48,30,10,10},hzLime);fill(r,{60,30,10,10},hzLime);fill(r,{48,42,10,10},hzLime);fill(r,{60,54,10,10},hzLime);
  txt(r,medium.p,"RetroLinux",82,29,hzText);
  txt(r,small.p,pads.empty()?"Teclado / mouse":"Controle conectado",985,41,hzMuted,246);
  if(system<0){
   txt(r,big.p,"Biblioteca de jogos",48,116,hzText);
   for(int slot=0;slot<3;slot++){
    int i=cardConsole(slot);const auto& item=systems[i];auto q=hzCard(slot);bool center=slot==1;
    fill(r,{q.x+5,q.y+7,q.w,q.h},{6,15,17,255});fill(r,q,center?hzPanel:SDL_Color{20,36,37,255});
    fill(r,{q.x,q.y,q.w,5},center?item.accent:shade(item.accent,54));
    if(center){
     txt(r,small.p,item.sub,q.x+26,q.y+30,hzMuted);
     txt(r,big.p,item.name,q.x+26,q.y+76,hzText,345);
     mediaGlyph(r,q.x+384,q.y+54,164,i,item.accent);
     fill(r,{q.x+26,q.y+234,228,47},home<consoleCount?hzLime:hzEdge);
     txt(r,medium.p,"Abrir jogos  ›",q.x+42,q.y+241,home<consoleCount?hzBg:hzText);
     if(home<consoleCount)outline(r,q,hzLime);
    }else{
     mediaGlyph(r,q.x+91,q.y+29,96,i,item.accent);
     txt(r,medium.p,item.name,q.x+17,q.y+146,hzText,q.w-34);
     txt(r,small.p,item.sub,q.x+17,q.y+183,hzMuted,q.w-34);
    }
   }
   for(int i=0;i<consoleCount;i++){
    int x=48+i*20;fill(r,{x,494,i==shownConsole()?15:11,5},i==shownConsole()?hzLime:hzEdge);
   }
   txt(r,small.p,"‹ / ›  Escolher console",990,487,hzMuted);
   const char* labels[]={"Arquivos","Navegador","Configurações","Energia"};
    for(int i=0;i<4;i++){auto q=actionRect(i);bool active=home==consoleCount+i;fill(r,q,active?hzLime:hzPanel);
    fill(r,{q.x+16,q.y+18,4,42},active?hzBg:hzEdge);
    txt(r,medium.p,labels[i],q.x+33,q.y+24,active?hzBg:hzText,q.w-45);
   }
  }else{
   const auto& item=systems[system];
   txt(r,big.p,item.name,48,111,hzText);
   txt(r,small.p,std::to_string(list.size())+" jogos  •  Y / F5: atualizar",790,132,hzMuted);
   fill(r,{790,164,442,405},hzPanel);fill(r,{790,164,442,5},item.accent);
   if(list.empty()||!drawCover(list[selected],{847,185,328,170}))mediaGlyph(r,935,188,150,system,item.accent);
   if(list.empty()){
    txt(r,medium.p,"Nenhum jogo encontrado",48,180,hzText);
    txt(r,small.p,"Copie os jogos para:",48,230,hzMuted);
    txt(r,small.p,(root/item.folder).string(),48,268,hzText,700);
    txt(r,medium.p,item.name,812,388,hzText,400);
   }else{
    for(int i=offset;i<std::min(int(list.size()),offset+pageSize());i++){
     auto q=hzGameRow(i-offset);bool active=i==selected;fill(r,q,active?hzLime:hzPanel);
     txt(r,small.p,list[i].stem().string(),q.x+16,q.y+15,active?hzBg:hzText,q.w-42);
     if(active)txt(r,small.p,"›",q.x+q.w-22,q.y+15,hzBg);
    }
    txt(r,medium.p,list[selected].stem().string(),812,370,hzText,400);
    txt(r,small.p,"Formato: "+list[selected].extension().string(),812,418,hzMuted,400);
    fill(r,{812,479,398,54},hzLime);txt(r,medium.p,"A / Enter: Jogar",832,491,hzBg);
   }
  }
  line(r,48,654,1232,654,hzEdge);
  txt(r,small.p,"Direcional / setas: navegar    •    A / Enter: abrir    •    B / Esc: voltar",48,676,hzMuted,1180);
  if(!status.empty())txt(r,small.p,status,48,625,{255,171,133,255},1180);
 }
 void draw(){if(child>0||!dirty)return;dirty=false;if(modern())modernDraw();else{
  fill(r,{0,0,1280,720},dark);
  txt(r,big.p,system<0?"RetroLinux":systems[system].name,48,35,ink);
  txt(r,small.p,pads.empty()?"Teclado / mouse":"Controle conectado",985,54,dim,250);
  if(system<0){
   txt(r,small.p,"Escolha um console",48,103,dim);
   for(int i=0;i<consoleCount;i++){auto& s=systems[i];SDL_Rect q=consoleRect(i);fill(r,q,home==i?focus:panel);fill(r,{q.x,q.y,7,q.h},s.accent);if(home==i)outline(r,q,s.accent);txt(r,medium.p,s.name,q.x+20,q.y+34,ink,q.w-34);txt(r,small.p,s.sub,q.x+20,q.y+81,dim,q.w-34);}
   const char* labels[]={"Arquivos","Navegador","Configurações","Energia"};for(int i=0;i<4;i++){SDL_Rect q=actionRect(i);fill(r,q,home==consoleCount+i?focus:panel);if(home==consoleCount+i)outline(r,q,ink);txt(r,medium.p,labels[i],q.x+20,q.y+24,ink);}
  }else{
   txt(r,small.p,std::to_string(list.size())+" jogos encontrados  |  Y / F5: atualizar",48,103,dim);
   if(list.empty()){txt(r,medium.p,"Nenhum jogo encontrado",48,179,ink);txt(r,small.p,"Copie seus jogos para: "+(root/systems[system].folder).string(),48,226,dim,1180);}
   for(int i=offset;i<std::min(int(list.size()),offset+8);i++){int y=150+(i-offset)*57;SDL_Rect q{48,y,1184,50};fill(r,q,selected==i?focus:panel);if(selected==i)outline(r,q,systems[system].accent);txt(r,small.p,list[i].filename().string(),70,y+14,ink,1138);}
  }
  if(!status.empty())txt(r,small.p,status,48,641,{255,171,133,255},1180);
  txt(r,small.p,"Direcional / setas: navegar   •   A / Enter: abrir   •   B / Esc: voltar",48,676,dim,1180);
  }
  if(power){fill(r,{265,253,750,250},modern()?hzPanel:panel);outline(r,{265,253,750,250},modern()?hzLime:dim);
   txt(r,medium.p,"Energia — RetroLinux",300,290,ink);txt(r,small.p,"Feche os aplicativos antes de reiniciar ou desligar.",300,338,dim);
   const char* labels[]={"Cancelar","Reiniciar","Desligar"};
   for(int i=0;i<3;i++){auto q=powerRect(i);fill(r,q,selected==i?(modern()?hzLime:focus):dark);if(selected==i)outline(r,q,modern()?hzLime:ink);txt(r,medium.p,labels[i],q.x+20,q.y+11,modern()&&selected==i?hzBg:ink);}
  }
  SDL_RenderPresent(r);
  // The renderer belongs to the canvas, not the window. Present through the
  // native window surface, with no OpenGL/accelerated framebuffer creation.
  frameOk=false;
  SDL_Surface* target=SDL_GetWindowSurface(w);
  if(target){
   auto dst=viewport(target->w,target->h);
   if(dst.w>0&&dst.h>0&&SDL_FillRect(target,nullptr,SDL_MapRGB(target->format,0,0,0))==0
      &&SDL_BlitScaled(canvas,nullptr,target,&dst)==0&&SDL_UpdateWindowSurface(w)==0)frameOk=true;
  }
  if(!frameOk)std::cerr<<"Falha ao apresentar quadro: "<<SDL_GetError()<<std::endl;
 }
};
int main(int argc,char** argv){
 auto started=std::chrono::steady_clock::now();
 bool smoke=false,windowed=false;fs::path previews;
 for(int i=1;i<argc;i++){string a=argv[i];if(a=="--smoke-test"){smoke=windowed=true;}if(a=="--windowed")windowed=true;
  if(a=="--preview"&&i+1<argc){previews=argv[++i];smoke=windowed=true;}}

 const char* h=getenv("HOME");fs::path root=fs::path(h?h:".")/"RetroLinux"/"Jogos";if(const char* p=getenv("RETROLINUX_GAMES"))root=p;
 if(argc==3&&string(argv[1])=="--scan"){for(auto& s:systems)for(auto& f:games(argv[2],s))std::cout<<s.folder<<"\t"<<f.filename().string()<<"\n";return 0;}
 auto phase=[&](const char* label){if(!smoke)std::cerr<<"Fase menu: "<<label<<" | "<<std::chrono::duration_cast<std::chrono::milliseconds>(std::chrono::steady_clock::now()-started).count()<<" ms"<<std::endl;};
 // Even SDL's software window renderer can request a 3D framebuffer.
 // Disable it before SDL video is initialised; this hint stays in this process.
 SDL_SetHintWithPriority(SDL_HINT_FRAMEBUFFER_ACCELERATION,"0",SDL_HINT_OVERRIDE);
 phase("início SDL");
 if(SDL_Init(SDL_INIT_VIDEO|SDL_INIT_GAMECONTROLLER)<0){std::cerr<<SDL_GetError()<<"\n";return 1;}
 phase("SDL pronto");
 if(TTF_Init()<0){std::cerr<<TTF_GetError()<<"\n";SDL_Quit();return 1;}
 phase("TTF pronto");
 SDL_Window* w=SDL_CreateWindow("RetroLinux",SDL_WINDOWPOS_CENTERED,SDL_WINDOWPOS_CENTERED,1280,720,windowed?SDL_WINDOW_RESIZABLE:SDL_WINDOW_FULLSCREEN_DESKTOP);
 if(!w){std::cerr<<SDL_GetError()<<"\n";TTF_Quit();SDL_Quit();return 1;}
 phase("janela criada");
 if(!SDL_GetWindowSurface(w)){std::cerr<<SDL_GetError()<<"\n";SDL_DestroyWindow(w);TTF_Quit();SDL_Quit();return 1;}
 phase("superfície nativa criada");
 SDL_Surface* canvas=SDL_CreateRGBSurfaceWithFormat(0,1280,720,32,SDL_PIXELFORMAT_ARGB8888);
 SDL_Renderer* r=canvas?SDL_CreateSoftwareRenderer(canvas):nullptr;
 if(!r){std::cerr<<SDL_GetError()<<"\n";if(canvas)SDL_FreeSurface(canvas);SDL_DestroyWindow(w);TTF_Quit();SDL_Quit();return 1;}
 SDL_SetSurfaceBlendMode(canvas,SDL_BLENDMODE_NONE);
 phase("renderer criado");
 {Menu menu(w,r,canvas,root,windowed,fs::path(h?h:".")/".config"/"retrolinux"/"theme");if(!menu.big.p||!menu.medium.p||!menu.small.p){std::cerr<<TTF_GetError()<<"\n";return 1;}phase("fontes e controles prontos");menu.draw();if(!menu.frameOk)return 1;phase("primeiro quadro desenhado");
 if(smoke){
  // Verify scaling, letterboxing, hit-testing and redraw on a resized window.
  int x=640,y=360;if(!logicalPoint(1280,720,x,y)||x!=640||y!=360)return 1;
  x=400;y=300;if(!logicalPoint(800,600,x,y)||x!=640||y!=360)return 1;
  x=400;y=10;if(logicalPoint(800,600,x,y))return 1;
  SDL_SetWindowSize(w,800,600);menu.dirty=true;menu.draw();if(!menu.frameOk)return 1;
  if(!previews.empty()){
   std::error_code err;fs::create_directories(previews,err);if(err)return 1;
   for(const char* style:{"horizonte","classic"}){
    menu.theme=style;menu.home=0;menu.system=-1;menu.dirty=true;menu.draw();if(!menu.frameOk)return 1;
    auto file=previews/(string(style)+".bmp");if(SDL_SaveBMP(canvas,file.c_str())!=0)return 1;
   }
   // Fictional filenames used solely for the screen preview, not included as ROMs.
   menu.theme="horizonte";menu.system=0;menu.list={"Jogo de exemplo 01.nes","Jogo de exemplo 02.nes","Jogo de exemplo 03.nes"};menu.selected=menu.offset=0;
   menu.dirty=true;menu.draw();if(!menu.frameOk||SDL_SaveBMP(canvas,(previews/"biblioteca.bmp").c_str())!=0)return 1;
   menu.back();
  }
  // Exercise both themes, all consoles and energy commands without executing systemctl.
  menu.theme="horizonte";menu.home=0;menu.move(-1,0);if(menu.home!=consoleCount-1)return 1;
  menu.move(0,1);if(menu.home!=consoleCount)return 1;menu.move(0,-1);if(menu.home!=consoleCount-1)return 1;
  menu.dirty=true;menu.draw();if(!menu.frameOk)return 1;
  for(const char* style:{"horizonte","classic"}){
  menu.theme=style;menu.dirty=true;menu.draw();if(!menu.frameOk)return 1;
  for(int i=0;i<consoleCount;i++){menu.home=i;menu.activate();if(menu.system!=i)return 1;menu.draw();if(!menu.frameOk)return 1;menu.back();}
  menu.system=0;menu.list.clear();for(int i=0;i<20;i++)menu.list.emplace_back("exemplo-"+std::to_string(i)+".nes");
  menu.offset=menu.selected=0;menu.move(1,0);if(menu.selected!=menu.pageSize()||menu.offset!=1)return 1;
  menu.draw();if(!menu.frameOk)return 1;menu.back();
  menu.home=consoleCount+3;menu.activate();if(!menu.power||menu.selected!=0)return 1;
  menu.move(1,0);if(menu.selected!=1)return 1;menu.draw();menu.activate();
  if(menu.power||menu.child!=-1||menu.status.empty())return 1;
  menu.activate();menu.move(-1,0);if(menu.selected!=2)return 1;menu.activate();
  if(menu.power||menu.child!=-1||menu.status.empty())return 1;
  menu.activate();menu.back();if(menu.power)return 1;
  }
 }
 if(!smoke){std::ifstream uptime("/proc/uptime");double seconds=0;uptime>>seconds;
 std::string line;std::ifstream proc("/proc/self/status");while(std::getline(proc,line))if(line.rfind("VmRSS:",0)==0)break;
 std::cerr<<"Menu desenhado: "<<std::chrono::duration_cast<std::chrono::milliseconds>(std::chrono::steady_clock::now()-started).count()<<" ms; uptime "<<seconds<<" s; "<<line<<std::endl;}
 if(!smoke)while(!menu.done){SDL_Event e;if(SDL_WaitEventTimeout(&e,menu.child>0?50:500)){menu.event(e);while(SDL_PollEvent(&e))menu.event(e);}menu.poll();menu.draw();}}
 SDL_DestroyRenderer(r);SDL_FreeSurface(canvas);SDL_DestroyWindow(w);TTF_Quit();SDL_Quit();return 0;
}
