// Included inside Menu. All drawing stays on the existing software canvas.
struct Entry{int console;fs::path file;string key;string normalized{};};
struct Record{long long last=0,seconds=0,count=0;string shot,state;};
struct Profile{string id,name;};
struct Tile{SDL_Rect rect;string label,command;};
struct Picture{SDL_Texture* texture=nullptr;int w=0,h=0;uint64_t used=0;};
int screen=0,dashIndex=0,libOrigin=0,libFilter=-1,libMode=0,libSort=0,libOffset=0,toolbar=-1,slide=0;
bool profileOverlay=false,favoritesOnly=false,searching=false,comboUsed=false,comboStart=false,comboSelect=false;
string query,activeProfile="default",lastGame;
std::vector<Entry> library,visible;
std::vector<Profile> profiles;
std::map<string,Record> history;
std::set<string> favorites;
std::map<string,Picture> pictures;
std::future<std::vector<Entry>> scanTask;
bool libraryStale=true,scanAgain=false,forceScan=false;
using SurfacePtr=std::unique_ptr<SDL_Surface,decltype(&SDL_FreeSurface)>;
std::future<SurfacePtr> pictureTask;
std::future<fs::path> heroShotTask;
fs::path heroNative;
string heroShotKey,heroWanted;uint64_t heroGeneration=0;

string picturePending;
uint64_t pictureClock=0,pictureGeneration=0,pendingGeneration=0;
size_t pictureBytes=0;
bool lowMemory()const{static const bool low=[](){long pages=sysconf(_SC_PHYS_PAGES),size=sysconf(_SC_PAGESIZE);return pages>0&&size>0&&uint64_t(pages)*size<=uint64_t(1536)*1024*1024;}();return low;}
std::vector<fs::path> heroSlides;
std::chrono::steady_clock::time_point heroCheck{};
std::chrono::steady_clock::time_point slideTime=std::chrono::steady_clock::now();
fs::path configBase()const{return themeFile.parent_path();}
fs::path profileBase()const{return configBase()/"profiles"/activeProfile;}
static string readLine(const fs::path& p){std::ifstream f(p);string s;std::getline(f,s);return s;}
static string encode(const string& s){
 static const char* hex="0123456789ABCDEF";string out;
 for(unsigned char c:s){
  if((c>='A'&&c<='Z')||(c>='a'&&c<='z')||(c>='0'&&c<='9')||c=='-'||c=='_'||c=='.'||c=='~')out+=char(c);
  else{out+='%';out+=hex[c>>4];out+=hex[c&15];}
 }return out;
}
static string decode(const string& s){
 string out;auto digit=[](char c){return c>='0'&&c<='9'?c-'0':c>='A'&&c<='F'?c-'A'+10:c>='a'&&c<='f'?c-'a'+10:-1;};
 for(size_t i=0;i<s.size();i++){if(s[i]=='%'&&i+2<s.size()&&digit(s[i+1])>=0&&digit(s[i+2])>=0){out+=char(digit(s[i+1])*16+digit(s[i+2]));i+=2;}else out+=s[i];}return out;
}
static bool validProfile(const string& s){return s=="default"||(s.size()==32&&std::all_of(s.begin(),s.end(),[](char c){return (c>='0'&&c<='9')||(c>='a'&&c<='f');}));}
bool writeLocal(const fs::path& file,const string& value){
 std::error_code ec;fs::create_directories(file.parent_path(),ec);if(ec)return false;
 auto tmp=file;tmp+=".tmp-"+std::to_string(getpid());
 {std::ofstream f(tmp,std::ios::trunc);if(!f)return false;f<<value;f.close();if(!f){fs::remove(tmp,ec);return false;}}
 chmod(tmp.c_str(),0600);fs::rename(tmp,file,ec);if(ec){fs::remove(tmp,ec);return false;}return true;
}
void loadProfile(){
 telemetry::Span span("perfil_carregar",true);
 profiles={{"default","Jogador"}};
 std::error_code ec;fs::directory_iterator it(configBase()/"profiles",ec),end;
 for(;!ec&&it!=end;it.increment(ec)){
  auto id=it->path().filename().string();if(id=="default"||!validProfile(id))continue;
  auto name=readLine(it->path()/"name");if(!name.empty())profiles.push_back({id,name});
 }
 std::sort(profiles.begin()+1,profiles.end(),[](auto&a,auto&b){return a.name<b.name;});
 activeProfile=readLine(configBase()/"active-profile");
 if(!validProfile(activeProfile)||std::none_of(profiles.begin(),profiles.end(),[&](auto&p){return p.id==activeProfile;}))activeProfile="default";
 favorites.clear();history.clear();lastGame=readLine(profileBase()/"last-game");
 std::ifstream fav(profileBase()/"favorites");string line;while(std::getline(fav,line))if(!line.empty())favorites.insert(line);
 std::ifstream hist(profileBase()/"history.tsv");
 while(std::getline(hist,line)){
  std::istringstream in(line);string k,last,secs,count,shot,state;
  if(!std::getline(in,k,'\t')||!std::getline(in,last,'\t')||!std::getline(in,secs,'\t')||!std::getline(in,count,'\t'))continue;
  std::getline(in,shot,'\t');std::getline(in,state);
  try{history[k]={std::stoll(last),std::stoll(secs),std::stoll(count),decode(shot),decode(state)};}catch(const std::exception&){}
 }
 slide=0;heroNative.clear();heroWanted=activeProfile+":"+lastGame+":"+std::to_string(++heroGeneration);heroSlides.clear();heroCheck={};slideTime=std::chrono::steady_clock::now();
}
string profileName()const{for(auto&p:profiles)if(p.id==activeProfile)return p.name;return "Jogador";}
string gameKey(int c,const fs::path& f)const{return encode(systems[c].folder+":"+fs::absolute(f).string());}
// Versioned, disposable cache per console. Directory timestamps detect
// changes (including nested directories); F5 always rebuilds from disk.
static std::vector<fs::path> indexedGames(const fs::path& root,const System& sys,const fs::path& cache,bool force){
 std::error_code ec;auto dir=fs::absolute(root/sys.folder,ec).lexically_normal();if(ec)return games(root,sys);
 auto inside=[&](const fs::path& p){auto rel=p.lexically_relative(dir);return !rel.empty()&&!rel.is_absolute()&&*rel.begin()!="..";};
 auto stamp=[](const fs::path& p,std::error_code& error){return std::to_string(fs::last_write_time(p,error).time_since_epoch().count());};
 auto size=fs::file_size(cache,ec);
 if(!force&&!ec&&size<=16u*1024u*1024u){
  std::ifstream f(cache);string line;bool valid=bool(std::getline(f,line))&&line=="RLINDEX1 "+encode(dir.string());
  bool sawRoot=false,completeIndex=false;std::vector<fs::path> out;
  while(valid&&std::getline(f,line)){
   if(line=="END"){completeIndex=true;break;}
   if(line.size()>16384){valid=false;break;}
   if(line.rfind("D\t",0)==0){
    auto sep=line.find('\t',2);if(sep==string::npos){valid=false;break;}
    fs::path p=decode(line.substr(sep+1));std::error_code e;
    if(!inside(p)||!fs::is_directory(p,e)||stamp(p,e)!=line.substr(2,sep-2)||e){valid=false;break;}
    if(p==dir)sawRoot=true;
   }else if(line.rfind("F\t",0)==0){
    fs::path p=decode(line.substr(2));auto ext=lower(p.extension().string());
    if(!inside(p)||std::find(sys.ext.begin(),sys.ext.end(),ext)==sys.ext.end()){valid=false;break;}
    out.push_back(std::move(p));
   }else valid=false;
  }
  if(valid&&sawRoot&&completeIndex){telemetry::message("time","biblioteca_cache_hit",0);return out;}
 }
 ec.clear();std::vector<fs::path> out;
 string data="RLINDEX1 "+encode(dir.string())+"\n";
 auto noteDir=[&](const fs::path& p){std::error_code e;auto t=stamp(p,e);if(!e&&data.size()<16u*1024u*1024u)data+="D\t"+t+"\t"+encode(p.string())+"\n";return !e;};
 bool complete=noteDir(dir);
 fs::recursive_directory_iterator it(dir,fs::directory_options::skip_permission_denied,ec),end;
 for(;!ec&&it!=end;it.increment(ec)){
  std::error_code e;if(it->is_symlink(e))continue;
  if(it->is_directory(e)){complete=noteDir(it->path())&&complete;continue;}
  if(!it->is_regular_file(e))continue;
  auto ext=lower(it->path().extension().string());if(std::find(sys.ext.begin(),sys.ext.end(),ext)==sys.ext.end())continue;
  out.push_back(it->path());if(data.size()<16u*1024u*1024u)data+="F\t"+encode(it->path().string())+"\n";
 }
 if(complete&&!ec&&data.size()<16u*1024u*1024u){
  fs::create_directories(cache.parent_path(),ec);
  if(!ec){auto tmp=cache;tmp+=".tmp-"+std::to_string(getpid());std::ofstream f(tmp,std::ios::trunc);f<<data<<"END\n";f.close();
   if(f){chmod(tmp.c_str(),0600);fs::rename(tmp,cache,ec);}if(ec||!f){ec.clear();fs::remove(tmp,ec);}
  }
 }
 return out;
}
void scanLibrary(){
 if(scanTask.valid()){scanAgain=true;return;}
 libraryStale=false;auto path=root;auto cache=configBase()/"library-cache";bool force=forceScan;forceScan=false;
 try{scanTask=std::async(std::launch::async,[path,cache,force]{
  (void)nice(5);telemetry::Span span("biblioteca_indexar");std::vector<Entry> result;
  for(int c=0;c<consoleCount;c++)for(auto& f:indexedGames(path,systems[c],cache/(systems[c].folder+".tsv"),force))
   result.push_back({c,f,encode(systems[c].folder+":"+fs::absolute(f).string()),lower(f.stem().string())});
  return result;
 });}catch(const std::exception&){libraryStale=true;}
}
void pollLibrary(){
 if(!scanTask.valid()||scanTask.wait_for(std::chrono::seconds(0))!=std::future_status::ready)return;
 try{library=scanTask.get();if(screen==3)filterLibrary(true);}catch(const std::exception&){libraryStale=true;status="Não foi possível atualizar a biblioteca.";dirty=true;}
 if(scanAgain){scanAgain=false;scanLibrary();}
}
const Record& record(const Entry& e)const{static const Record empty{};auto it=history.find(e.key);return it==history.end()?empty:it->second;}
void filterLibrary(bool retain=false){
 telemetry::Span span("biblioteca_filtrar",true);
 string old=retain&&!visible.empty()&&dashIndex>=0&&dashIndex<int(visible.size())?visible[dashIndex].key:"";
 auto needle=lower(query);visible.clear();for(auto& e:library)if((libFilter<0||e.console==libFilter)&&(!favoritesOnly||favorites.count(e.key))&&(e.normalized.empty()?lower(e.file.stem().string()):e.normalized).find(needle)!=string::npos)visible.push_back(e);
 std::stable_sort(visible.begin(),visible.end(),[&](auto&a,auto&b){
  if(libSort==1&&record(a).last!=record(b).last)return record(a).last>record(b).last;
  if(libSort==2&&record(a).seconds!=record(b).seconds)return record(a).seconds>record(b).seconds;
  return (a.normalized.empty()?lower(a.file.stem().string()):a.normalized)<(b.normalized.empty()?lower(b.file.stem().string()):b.normalized);
 });
 dashIndex=0;for(int i=0;i<int(visible.size());i++)if(visible[i].key==old)dashIndex=i;
 libOffset=0;libEnsure();dirty=true;
}
void libEnsure(){
 int size=int(visible.size());dashIndex=std::clamp(dashIndex,0,std::max(0,size-1));
 int capacity=libMode?10:7,step=libMode?5:1;
 if(dashIndex<libOffset)libOffset=(dashIndex/step)*step;
 if(dashIndex>=libOffset+capacity)libOffset=(dashIndex/step)*step-capacity+step;
 libOffset=std::max(0,libOffset);
}
void openLibrary(int filter,int origin){
 screen=3;libOrigin=origin;libFilter=filter;libMode=0;libSort=0;favoritesOnly=false;query.clear();toolbar=-1;searching=false;if(!scanTask.valid()||libraryStale)scanLibrary();filterLibrary();
}
bool lastEntry(Entry& out)const{
 auto key=decode(lastGame);auto sep=key.find(':');if(sep==string::npos)return false;
 for(int i=0;i<consoleCount;i++)if(key.substr(0,sep)==systems[i].folder){
  fs::path f=key.substr(sep+1);std::error_code ec;
  if(fs::is_regular_file(f,ec)){out={i,f,lastGame};return true;}
 }return false;
}
fs::path art(const Entry&e,const string& kind)const{
 auto p=root.parent_path()/kind/systems[e.console].folder/(e.file.stem().string()+".png");std::error_code ec;
 if(fs::is_regular_file(p,ec))return p;
 p.replace_extension(".bmp");if(fs::is_regular_file(p,ec))return p;return {};
}
void requestHeroShot(){
 if(heroShotTask.valid()||heroShotKey==heroWanted||lastGame.empty())return;
 Entry e;if(!lastEntry(e))return;
 heroShotKey=heroWanted;
 auto base=root.parent_path();if(activeProfile!="default")base=base/"Perfis"/activeProfile;
 auto cfg=activeProfile=="default"?configBase().parent_path()/"retroarch/retroarch.cfg":profileBase()/"retroarch.cfg";
 auto stem=e.file.stem().string();
 try{heroShotTask=std::async(std::launch::async,[base,cfg,stem]{
  std::vector<fs::path> dirs{base/"States"};
  std::ifstream input(cfg);string line;
  while(std::getline(input,line))if(line.rfind("savestate_directory",0)==0){
   auto a=line.find('"'),b=line.rfind('"');if(a!=string::npos&&b>a){auto p=fs::path(line.substr(a+1,b-a-1));if(p.is_absolute()&&p!=dirs[0])dirs.push_back(p);}
  }
  fs::path best;fs::file_time_type latest=fs::file_time_type::min();
  for(auto& dir:dirs){
   std::error_code ec;fs::recursive_directory_iterator it(dir,fs::directory_options::skip_permission_denied,ec),end;
   for(;!ec&&it!=end;it.increment(ec)){
    auto p=it->path();auto name=p.filename().string();auto prefix=stem+".state";
    if(name.rfind(prefix,0)!=0||p.extension()!=".png")continue;
    auto suffix=name.substr(prefix.size(),name.size()-prefix.size()-4);
    if(!suffix.empty()&&suffix!=".auto"&&!std::all_of(suffix.begin(),suffix.end(),[](unsigned char c){return std::isdigit(c);}))continue;
    auto state=p;state.replace_extension("");std::error_code e;
    if(!it->is_regular_file(e)||it->is_symlink(e)||!fs::is_regular_file(state,e))continue;
    auto t=fs::last_write_time(p,e);if(!e&&t>latest){latest=t;best=p;}
   }
  }return best;
 });}catch(const std::exception&){}
}
void pollHeroShot(){
 if(heroShotTask.valid()&&heroShotTask.wait_for(std::chrono::seconds(0))==std::future_status::ready){
  try{auto p=heroShotTask.get();if(heroShotKey==heroWanted){heroNative=std::move(p);heroCheck={};dirty=true;}}catch(const std::exception&){}
 }
}
std::vector<fs::path> slides(const Entry&e)const{
 std::vector<fs::path> out;auto rec=record(e);std::error_code ec;
 if(!heroNative.empty()&&fs::is_regular_file(heroNative,ec))out.push_back(heroNative);
 else if(!rec.state.empty()&&fs::is_regular_file(rec.state+".png",ec))out.emplace_back(rec.state+".png");
 else if(!rec.shot.empty()&&fs::is_regular_file(rec.shot,ec))out.emplace_back(rec.shot);
 for(auto kind:{"Capas","Artes","Titulos"}){auto p=art(e,kind);if(!p.empty())out.push_back(p);}return out;
}
void clearPictures(){for(auto& kv:pictures)if(kv.second.texture)SDL_DestroyTexture(kv.second.texture);pictures.clear();pictureBytes=0;++pictureGeneration;}
void pollPicture(){
 if(!pictureTask.valid()||pictureTask.wait_for(std::chrono::seconds(0))!=std::future_status::ready)return;
 SurfacePtr surface(nullptr,SDL_FreeSurface);
 try{surface=pictureTask.get();}catch(const std::exception&){}
 if(pendingGeneration!=pictureGeneration){dirty=true;return;}
 Picture p;p.used=++pictureClock;
 if(surface){p.w=surface->w;p.h=surface->h;p.texture=SDL_CreateTextureFromSurface(r,surface.get());}
 size_t bytes=p.texture?size_t(p.w)*p.h*4:0;
 while(!pictures.empty()&&(pictures.size()>=32||pictureBytes+bytes>(lowMemory()?12u:24u)*1024u*1024u)){
  auto old=std::min_element(pictures.begin(),pictures.end(),[](auto&a,auto&b){return a.second.used<b.second.used;});
  if(old->second.texture){pictureBytes-=size_t(old->second.w)*old->second.h*4;SDL_DestroyTexture(old->second.texture);}pictures.erase(old);
 }
 pictures[picturePending]=p;pictureBytes+=bytes;dirty=true;
}
bool drawPicture(const fs::path& file,SDL_Rect area){
 if(file.empty())return false;
 string k=file.string();
 if(!pictures.count(k)){
  if(!pictureTask.valid()){
   picturePending=k;pendingGeneration=pictureGeneration;
   try{pictureTask=std::async(std::launch::async,[file,low=lowMemory()]()->SurfacePtr{
    (void)nice(5);telemetry::Span span("imagem_decodificar");std::error_code ec;auto bytes=fs::file_size(file,ec);
  bool safe=false;
  if(!ec&&bytes<=8u*1024u*1024u){
   if(lower(file.extension().string())==".bmp")safe=boundedBmp(file);
   else if(lower(file.extension().string())==".png"){
    unsigned char h[24]{};std::ifstream in(file,std::ios::binary);
    if(in.read(reinterpret_cast<char*>(h),24)&&h[0]==137&&h[1]=='P'&&h[2]=='N'&&h[3]=='G'&&h[12]=='I'&&h[13]=='H'&&h[14]=='D'&&h[15]=='R'){
     auto u=[&](int i){return (uint32_t(h[i])<<24)|(uint32_t(h[i+1])<<16)|(uint32_t(h[i+2])<<8)|h[i+3];};
     auto w=u(16),hgt=u(20);safe=w>0&&hgt>0&&w<=2048&&hgt<=2048;
    }
   }
  }

    if(safe)if(auto* im=IMG_Load(file.c_str())){
     int width=im->w,height=im->h;double maxW=low?640:960,maxH=low?360:540;if(width>maxW||height>maxH){double ratio=std::min(maxW/width,maxH/height);width=std::max(1,int(width*ratio));height=std::max(1,int(height*ratio));}
     SurfacePtr reduced(SDL_CreateRGBSurfaceWithFormat(0,width,height,32,SDL_PIXELFORMAT_ARGB8888),SDL_FreeSurface);
     if(reduced&&SDL_BlitScaled(im,nullptr,reduced.get(),nullptr)!=0)reduced.reset();
     SDL_FreeSurface(im);return reduced;
    }
    return SurfacePtr(nullptr,SDL_FreeSurface);
   });}catch(const std::exception&){pictures[k]=Picture{};}
  }
  return false;
 }
 auto&p=pictures[k];p.used=++pictureClock;if(!p.texture)return false;
 if(area.w<=0||area.h<=0)return true;
 double scale=std::min(double(area.w)/p.w,double(area.h)/p.h);int ww=int(p.w*scale),hh=int(p.h*scale);
 SDL_Rect dst{area.x+(area.w-ww)/2,area.y+(area.h-hh)/2,ww,hh};return SDL_RenderCopy(r,p.texture,nullptr,&dst)==0;
}
void tickDashboard(){
 if(!modern()||screen!=0||child>0||power)return;
 requestHeroShot();
 auto now=std::chrono::steady_clock::now();
 // Detect images downloaded after returning from a game, even if none existed initially.
 if(now-heroCheck>=std::chrono::seconds(2)){
  heroCheck=now;Entry e;auto imgs=lastEntry(e)?slides(e):std::vector<fs::path>{};
  if(imgs!=heroSlides){heroSlides=std::move(imgs);slide=0;slideTime=now;dirty=true;}
 }
 if(heroSlides.size()>1){
  int next=(slide+1)%int(heroSlides.size());
  // Predecode next image without drawing; only switch when decoding is complete.
  if(pictures.count(heroSlides[slide].string()))drawPicture(heroSlides[next],{0,0,0,0});
  if(now-slideTime>=std::chrono::seconds(6)&&pictures.count(heroSlides[next].string())){
   slide=next;slideTime=now;dirty=true;
  }
 }
}
SDL_Rect mainTile(int i)const{return {48,140+i*84,278,76};}
SDL_Rect heroRect()const{return {340,140,892,496};}
std::vector<Tile> settingTiles()const{
 std::vector<Tile> t={
 {{48,140,395,115},"Tema da interface","retrolinux-theme"},{{453,140,385,115},"Resolução de tela","arandr"},{{848,140,384,115},"Volume e áudio","pavucontrol"},
 {{48,265,285,115},"Rede e Wi-Fi","nm-connection-editor"},{{343,265,285,115},"Bluetooth","blueman-manager"},{{638,265,594,115},"Controles e RetroArch","retrolinux-emulators --menu"},
 {{48,390,395,115},"Emuladores","retrolinux-emulators"},{{453,390,385,115},"RetroAchievements","retrolinux-achievements"},{{848,390,384,115},"Retomar jogos","retrolinux-resume"},
 {{48,515,285,115},"Hardware e drivers","retrolinux-hardware"},{{343,515,285,115},"Diagnóstico","retrolinux-diagnostics"},{{638,515,285,55},"Biblioteca e artes","retrolinux-art"},{{638,575,285,55},"Desempenho","retrolinux-performance"},{{933,515,299,55},"Energia","energy"}
 };
 std::error_code ec;if(fs::exists("/run/live/medium/live/filesystem.squashfs",ec)){
  t.back().rect.h=55;t.push_back({{933,575,299,55},"Instalar sistema","retrolinux-install-menu"});
 }else t.back().rect.h=115;
 return t;
}
SDL_Rect consoleTile(int i)const{return {48+(i%4)*298,150+(i/4)*230,284,215};}
SDL_Rect libraryRow(int i)const{return {48,215+i*56,650,50};}
SDL_Rect artTile(int i)const{return {48+(i%5)*239,215+(i/5)*213,228,202};}
SDL_Rect profileTile(int i)const{return {48+(i%4)*298,155+(i/4)*218,284,204};}
SDL_Rect toolbarTile(int i)const{static const SDL_Rect t[]={{48,153,358,48},{416,153,258,48},{684,153,284,48},{978,153,254,48}};return t[i];}
void tile(SDL_Rect q,const string& label,bool current,SDL_Color c=hzPanel){
 fill(r,q,current?hzLime:c);if(current)outline(r,q,hzText);
 txt(r,medium.p,label,q.x+16,q.y+(q.h-30)/2,current?hzBg:hzText,q.w-32);
}
void selectTile(const std::vector<SDL_Rect>& rects,int dx,int dy){
 if(rects.empty())return;
 dashIndex=std::clamp(dashIndex,0,int(rects.size())-1);auto from=rects[dashIndex];
 int best=dashIndex;long long score=1LL<<60;
 for(int i=0;i<int(rects.size());i++){
  auto q=rects[i];int x=q.x+q.w/2-from.x-from.w/2,y=q.y+q.h/2-from.y-from.h/2;
  if((dx&&x*dx<=0)||(dy&&y*dy<=0))continue;
  long long a=std::abs(dx?x:y),b=std::abs(dx?y:x),cost=a*a+4*b*b;
  if(cost<score){score=cost;best=i;}
 }dashIndex=best;
}
void dashMove(int dx,int dy){
 if(searching)return;
 if(screen==0){if(dx)dashIndex=dx>0?6:0;else if(dashIndex<6)dashIndex=(dashIndex+dy+6)%6;}
 else if(screen==1){std::vector<SDL_Rect> q;for(auto&t:settingTiles())q.push_back(t.rect);selectTile(q,dx,dy);}
 else if(screen==2){std::vector<SDL_Rect> q;for(int i=0;i<consoleCount;i++)q.push_back(consoleTile(i));selectTile(q,dx,dy);}
 else if(screen==3){
  if(toolbar>=0){if(dx)toolbar=(toolbar+dx+4)%4;if(dy>0)toolbar=-1;}
  else if(dy<0&&dashIndex<(libMode?5:1))toolbar=0;
  else{dashIndex+=libMode?dx+dy*5:dy+dx*7;libEnsure();}
 }else if(screen==4)dashIndex=std::clamp(dashIndex+dy+dx,0,1);
 else if(screen==5){dashIndex=std::clamp(dashIndex+dx+dy*4,0,int(profiles.size()));}
 dirty=true;
}
void dashTab(int direction){
 telemetry::Span span("trocar_pagina",true);
 if(searching)return;
 if(screen<=1){screen=direction>0?1:0;dashIndex=0;}
 else if(screen==3){libMode=direction>0?1:0;libOffset=0;libEnsure();}
 dirty=true;
}
void dashBack(){
 if(searching){searching=false;SDL_StopTextInput();}
 else if(screen==3){screen=libOrigin;dashIndex=libOrigin==2?std::max(0,libFilter):0;toolbar=-1;}
 else if(screen){screen=0;dashIndex=0;profileOverlay=false;}
 else if(windowed)done=true;
 status.clear();dirty=true;
}
void dashFavorite(){
 if(screen!=3||visible.empty()||toolbar>=0)return;
 auto k=visible[dashIndex].key;
 if(!favorites.erase(k))favorites.insert(k);
 string data;for(auto& f:favorites)data+=f+"\n";
 if(!writeLocal(profileBase()/"favorites",data)){status="Não foi possível salvar favoritos.";loadProfile();}
 filterLibrary(true);
}
void dashRefresh(){
 telemetry::Span span("biblioteca_atualizar",true);
 clearPictures();loadProfile();if(screen==3){if(libraryStale)scanLibrary();filterLibrary(true);}dirty=true;
}
void showProfiles(){if(theme=="classic")profileOverlay=true;if(searching){SDL_StopTextInput();searching=false;}loadProfile();screen=5;dashIndex=0;dirty=true;}
void openPower(){if(searching){SDL_StopTextInput();searching=false;}power=true;selected=0;dirty=true;}
string account()const{
 auto path=activeProfile=="default"?configBase().parent_path()/"retroarch/retroarch.cfg":profileBase()/"retroarch.cfg";
 std::ifstream f(path);string l;
 while(std::getline(f,l))if(l.rfind("cheevos_username",0)==0){auto a=l.find('"'),b=l.rfind('"');if(a!=string::npos&&b>a)return l.substr(a+1,b-a-1);}
 return "";
}
void dashActivate(){
 status.clear();
 if(screen==0){
  if(dashIndex==0)openLibrary(-1,0);
  else if(dashIndex==1){screen=2;dashIndex=0;}
  else if(dashIndex==2){screen=4;dashIndex=0;}
  else if(dashIndex==3)showProfiles();
  else if(dashIndex==4)start({"retrolinux-app","files",root.parent_path().string()});
  else if(dashIndex==5)start({"retrolinux-app","browser"});
  else {Entry e;if(lastEntry(e))start({"retrolinux-emulators","--launch",systems[e.console].folder,e.file.string()});else openLibrary(-1,0);}
 }else if(screen==1){
  auto t=settingTiles();if(dashIndex>=int(t.size()))return;auto cmd=t[dashIndex].command;
  if(cmd=="energy")openPower();else if(cmd=="retrolinux-emulators --menu")start({"retrolinux-emulators","--menu"});else start({cmd});
 }else if(screen==2)openLibrary(dashIndex,2);
 else if(screen==3){
  if(searching){SDL_StopTextInput();searching=false;}
  else if(toolbar==0){searching=true;SDL_StartTextInput();}
  else if(toolbar==1){libFilter=(libFilter+2)%(consoleCount+1)-1;filterLibrary();}
  else if(toolbar==2){libSort=(libSort+1)%3;filterLibrary(true);}
  else if(toolbar==3){favoritesOnly=!favoritesOnly;filterLibrary(true);}
  else if(!visible.empty()){auto&e=visible[dashIndex];start({"retrolinux-emulators","--launch",systems[e.console].folder,e.file.string()});}
 }else if(screen==4){
  if(dashIndex==0)start({"retrolinux-achievements"});else{auto user=account();if(user.empty())status="Configure sua conta primeiro.";else start({"retrolinux-app","browser","https://retroachievements.org/user/"+encode(user)});}
 }else if(screen==5){
  if(dashIndex==int(profiles.size()))start({"retrolinux-profiles"});
  else if(writeLocal(configBase()/"active-profile",profiles[dashIndex].id+"\n")){loadProfile();screen=0;dashIndex=0;profileOverlay=false;}
  else status="Não foi possível trocar de perfil.";
 }
 dirty=true;
}
bool dashEvent(const SDL_Event& e){
 if(e.type==SDL_TEXTINPUT&&searching){if(query.size()<192){query+=e.text.text;filterLibrary();}return true;}
 if(e.type==SDL_KEYDOWN){
  auto key=e.key.keysym.sym;
  if(searching){
   if(key==SDLK_RETURN||key==SDLK_ESCAPE){SDL_StopTextInput();searching=false;dirty=true;}
   else if(key==SDLK_BACKSPACE&&!query.empty()){size_t pos=query.size()-1;while(pos>0&&(static_cast<unsigned char>(query[pos])&0xc0)==0x80)--pos;query.erase(pos);filterLibrary();}
   return true;
  }
  switch(key){case SDLK_q:dashTab(-1);return true;case SDLK_e:dashTab(1);return true;case SDLK_f:dashFavorite();return true;case SDLK_F8:showProfiles();return true;case SDLK_F10:openPower();return true;default:break;}
 }
 if(e.type==SDL_CONTROLLERBUTTONDOWN){
  switch(e.cbutton.button){
   case SDL_CONTROLLER_BUTTON_LEFTSHOULDER:dashTab(-1);return true;
   case SDL_CONTROLLER_BUTTON_RIGHTSHOULDER:dashTab(1);return true;
   case SDL_CONTROLLER_BUTTON_X:dashFavorite();return true;
   case SDL_CONTROLLER_BUTTON_START:comboStart=true;if(comboSelect){comboUsed=true;showProfiles();}return true;
   case SDL_CONTROLLER_BUTTON_BACK:comboSelect=true;if(comboStart){comboUsed=true;showProfiles();}return true;
   default:break;
  }
 }
 if(e.type==SDL_CONTROLLERBUTTONUP){
  if(e.cbutton.button==SDL_CONTROLLER_BUTTON_START){if(comboStart&&!comboUsed)openPower();comboStart=false;if(!comboSelect)comboUsed=false;return true;}
  if(e.cbutton.button==SDL_CONTROLLER_BUTTON_BACK){comboSelect=false;if(!comboStart)comboUsed=false;return true;}
 }
 if(e.type==SDL_MOUSEBUTTONDOWN&&e.button.button==SDL_BUTTON_LEFT){
  int x=e.button.x,y=e.button.y,wid,hei;SDL_GetWindowSize(w,&wid,&hei);if(!logicalPoint(wid,hei,x,y))return true;
  if(screen<=1){if(contains({285,28,144,48},x,y)){dashTab(-1);return true;}if(contains({437,28,190,48},x,y)){dashTab(1);return true;}}
  if(screen==0){for(int i=0;i<6;i++)if(contains(mainTile(i),x,y)){dashIndex=i;dashActivate();return true;}if(contains(heroRect(),x,y)){Entry e;if(lastEntry(e)){auto a=slides(e);auto q=heroRect();for(int i=0;i<int(a.size());i++){int cx=q.x+q.w-26-(int(a.size())-1-i)*20;if(contains({cx-10,q.y+q.h-36,20,24},x,y)){slide=i;slideTime=std::chrono::steady_clock::now();dirty=true;return true;}}}dashIndex=6;dashActivate();return true;}}
  if(screen==1){auto t=settingTiles();for(int i=0;i<int(t.size());i++)if(contains(t[i].rect,x,y)){dashIndex=i;dashActivate();return true;}}
  if(screen==2){for(int i=0;i<consoleCount;i++)if(contains(consoleTile(i),x,y)){dashIndex=i;dashActivate();return true;}}
  if(screen==3){
   if(contains({920,104,145,42},x,y)){dashTab(-1);return true;}if(contains({1075,104,157,42},x,y)){dashTab(1);return true;}
   for(int i=0;i<4;i++)if(contains(toolbarTile(i),x,y)){toolbar=i;dashActivate();return true;}
   if(searching){searching=false;SDL_StopTextInput();}
   for(int i=0;i<(libMode?10:7)&&libOffset+i<int(visible.size());i++)if(contains(libMode?artTile(i):libraryRow(i),x,y)){int n=libOffset+i;bool same=toolbar<0&&dashIndex==n;toolbar=-1;dashIndex=n;dirty=true;if(same)dashActivate();return true;}
   if(!libMode&&contains({734,558,478,56},x,y)){toolbar=-1;dashActivate();}
  }
  if(screen==4){for(int i=0;i<2;i++)if(contains({48+604*i,220,580,160},x,y)){dashIndex=i;dashActivate();return true;}}
  if(screen==5){int startIndex=(dashIndex/8)*8;for(int i=startIndex;i<std::min(startIndex+8,int(profiles.size())+1);i++)if(contains(profileTile(i-startIndex),x,y)){dashIndex=i;dashActivate();return true;}}
  if(contains({48,655,115,65},x,y))dashBack();
  return true;
 }
 if(screen==3&&e.type==SDL_MOUSEWHEEL){toolbar=-1;dashIndex+=(e.wheel.y>0?-1:1)*(libMode?5:1);libEnsure();dirty=true;return true;}
 return false;
}
void dashDraw(){
 hzBackground(r);
 fill(r,{48,29,12,12},hzLime);fill(r,{62,43,12,12},hzLime);fill(r,{48,57,12,12},hzLime);
 txt(r,medium.p,"RetroLinux",83,36,hzText);
 if(screen<=1){
  tile({285,28,144,48},"Início",screen==0);
  tile({437,28,190,48},"Configurações",screen==1);
 }
 txt(r,small.p,"Perfil: "+profileName(),915,31,hzText,317);
 txt(r,small.p,pads.empty()?"Teclado / mouse":"Controle conectado",915,57,hzMuted,317);
 if(screen==0){
  const char* labels[]={"Jogos","Emuladores","Conquistas","Perfis","Arquivos","Navegador"};
  for(int i=0;i<6;i++)tile(mainTile(i),labels[i],dashIndex==i);
  auto q=heroRect();fill(r,q,hzPanel);
  Entry e;
  if(lastEntry(e)){
   auto imgs=slides(e);if(imgs!=heroSlides){heroSlides=imgs;slide=0;slideTime=std::chrono::steady_clock::now();}if(!imgs.empty()){slide%=int(imgs.size());if(!drawPicture(imgs[slide],{q.x+12,q.y+12,q.w-24,q.h-105}))mediaGlyph(r,q.x+345,q.y+90,200,e.console,systems[e.console].accent);}
   else mediaGlyph(r,q.x+345,q.y+90,200,e.console,systems[e.console].accent);
   fill(r,{q.x,q.y+q.h-93,q.w,93},{17,32,33,255});
   txt(r,small.p,"Último jogo  •  "+systems[e.console].name,q.x+22,q.y+q.h-80,hzMuted,q.w-44);
   txt(r,big.p,e.file.stem().string(),q.x+22,q.y+q.h-54,hzText,q.w-170);
   for(int i=0;i<int(imgs.size());i++)circle(r,q.x+q.w-26-(int(imgs.size())-1-i)*20,q.y+q.h-25,i==slide?6:4,i==slide?hzLime:hzMuted);
  }else{
   mediaGlyph(r,q.x+360,q.y+68,170,5,hzLime);
   txt(r,big.p,"Seu próximo jogo",q.x+45,q.y+280,hzText);
   txt(r,medium.p,"Abra a biblioteca para começar a jogar.",q.x+45,q.y+336,hzMuted,q.w-90);
  }
  if(dashIndex==6)outline(r,q,hzLime);
 }else if(screen==1){
  txt(r,small.p,"Todas as configurações",48,111,hzMuted);
  auto t=settingTiles();for(int i=0;i<int(t.size());i++)tile(t[i].rect,t[i].label,dashIndex==i);
 }else if(screen==2){
  txt(r,big.p,"Emuladores",48,108,hzText);
  for(int i=0;i<consoleCount;i++){auto q=consoleTile(i);fill(r,q,hzPanel);fill(r,{q.x,q.y,q.w,6},systems[i].accent);mediaGlyph(r,q.x+95,q.y+25,94,i,systems[i].accent);
   txt(r,medium.p,systems[i].name,q.x+15,q.y+130,hzText,q.w-30);txt(r,small.p,systems[i].sub,q.x+15,q.y+171,hzMuted,q.w-30);if(i==dashIndex)outline(r,q,hzLime);}
 }else if(screen==3){
  txt(r,big.p,libFilter<0?"Todos os jogos":systems[libFilter].name,48,104,hzText,855);
  tile({920,104,145,42},"Lista",libMode==0);tile({1075,104,157,42},"Capas",libMode==1);
  const char* sortNames[]={"Nome","Recentes","Mais jogados"};
  string labels[]={query.empty()?"Buscar":query+(searching?" |":""),libFilter<0?"Todos os consoles":systems[libFilter].name,sortNames[libSort],favoritesOnly?"Favoritos":"Todos os jogos"};
  for(int i=0;i<4;i++)tile(toolbarTile(i),labels[i],toolbar==i);
  if(visible.empty())txt(r,medium.p,scanTask.valid()?"Indexando jogos...":"Nenhum jogo encontrado. Confira a pasta Jogos ou os filtros.",48,240,hzText,1180);
  else if(!libMode){
   for(int i=libOffset;i<std::min(libOffset+7,int(visible.size()));i++){
    auto q=libraryRow(i-libOffset);auto&e=visible[i];bool cur=i==dashIndex&&toolbar<0;
    fill(r,q,cur?hzLime:hzPanel);txt(r,small.p,(favorites.count(e.key)?"★ ":"")+e.file.stem().string(),q.x+12,q.y+14,cur?hzBg:hzText,q.w-135);txt(r,small.p,systems[e.console].folder,q.x+q.w-110,q.y+14,cur?hzBg:hzMuted,100);
   }
   auto&e=visible[dashIndex];auto rec=record(e);fill(r,{714,215,518,416},hzPanel);
   if(!drawPicture(art(e,"Capas"),{734,225,478,222})&&!drawPicture(art(e,"Artes"),{734,225,478,222}))mediaGlyph(r,890,244,156,e.console,systems[e.console].accent);
   txt(r,medium.p,e.file.stem().string(),734,450,hzText,478);
   txt(r,small.p,systems[e.console].name+"  •  "+e.file.extension().string(),734,486,hzMuted,478);
   string info=std::to_string(rec.count)+" partidas  •  "+std::to_string(rec.seconds/60)+" min";
   std::error_code ec;if(!rec.state.empty()&&fs::is_regular_file(rec.state,ec))info+="  •  Estado salvo";
   txt(r,small.p,info,734,517,hzMuted,478);
   tile({734,558,478,56},"A / Enter: Jogar",true);
  }else{
   for(int i=libOffset;i<std::min(libOffset+10,int(visible.size()));i++){
    auto q=artTile(i-libOffset);auto&e=visible[i];fill(r,q,hzPanel);
    if(!drawPicture(art(e,"Capas"),{q.x+5,q.y+5,q.w-10,q.h-10})){
     mediaGlyph(r,q.x+74,q.y+18,80,e.console,systems[e.console].accent);
     txt(r,small.p,e.file.stem().string(),q.x+9,q.y+115,hzText,q.w-18);txt(r,small.p,systems[e.console].name,q.x+9,q.y+150,hzMuted,q.w-18);
    }if(i==dashIndex&&toolbar<0)outline(r,q,hzLime);
   }
  }
 }else if(screen==4){
  txt(r,big.p,"Conquistas",48,112,hzText);auto user=account();
  txt(r,medium.p,user.empty()?"Nenhuma conta configurada":"Conta: "+user,48,175,hzMuted,1180);
  tile({48,220,580,160},"Configurar RetroAchievements",dashIndex==0);
  tile({652,220,580,160},"Minhas conquistas online",dashIndex==1);
  txt(r,small.p,"As conquistas são registradas pelo RetroArch em jogos e núcleos compatíveis.",48,410,hzMuted,1180);
 }else if(screen==5){
  txt(r,big.p,"Perfis",48,108,hzText);int begin=(dashIndex/8)*8;
  for(int i=begin;i<std::min(begin+8,int(profiles.size())+1);i++){
   auto q=profileTile(i-begin);fill(r,q,hzPanel);bool create=i==int(profiles.size());
   circle(r,q.x+q.w/2,q.y+74,43,create?hzEdge:hzLime);
   string name=create?"Criar perfil":profiles[i].name;
   string initials=create?"+":"";
   if(!create){size_t n=1;unsigned char c=name[0];if(c>=0xf0)n=4;else if(c>=0xe0)n=3;else if(c>=0xc0)n=2;initials=name.substr(0,n);}
   txt(r,big.p,initials,q.x+q.w/2-13,q.y+50,hzBg,65);
   txt(r,medium.p,name,q.x+15,q.y+132,hzText,q.w-30);
   if(!create&&profiles[i].id==activeProfile)txt(r,small.p,"Perfil ativo",q.x+15,q.y+169,hzLime);
   if(i==dashIndex)outline(r,q,hzLime);
  }
 }
 line(r,48,650,1232,650,hzEdge);
 if(!status.empty())txt(r,small.p,status,48,627,{255,171,133,255},1180);
 string hint=screen<=1?"LB / Q   RB / E: trocar página   •   A / Enter: abrir   •   Start + Select / F8: perfis   •   Start / F10: energia":screen==3?"B / Esc: voltar   •   A / Enter: abrir   •   LB / RB: lista / capas   •   X / F: favoritos   •   Y / F5: atualizar":"B / Esc: voltar   •   A / Enter: abrir   •   Start + Select / F8: perfis";
 txt(r,small.p,hint,48,675,hzMuted,1180);
}
