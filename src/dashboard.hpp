// Included inside Menu. All drawing stays on the existing software canvas.
struct Entry{int console;fs::path file;string key;string normalized{};};
struct Record{long long last=0,seconds=0,count=0;string shot,state;};
struct Profile{string id,name;};
struct Tile{SDL_Rect rect;string label,command;};
struct Picture{SDL_Texture* texture=nullptr;int w=0,h=0;uint64_t used=0;};
int screen=0,dashIndex=0,libOrigin=0,libFilter=-1,libMode=0,libSort=0,libOffset=0,toolbar=-1,slide=0;
int pageArrowHover=0,profileActionHover=-1;
bool libraryScrollDragging=false;
int profileReturnScreen=0,profileReturnIndex=0,profileReturnOffset=0,profileReturnNativeOrigin=1,profileReturnNativeIndex=0;
string profileReturnPage,profileReturnTitle;bool secondaryDrawing=false;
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
bool lowMemory()const{static const bool low=[](){long pages=sysconf(_SC_PHYS_PAGES),size=sysconf(_SC_PAGESIZE);return pages>0&&size>0&&uint64_t(pages)*size<=uint64_t(1536)*1024*1024;}();static uint64_t last=0;static bool pressure=false;auto now=millis();if(now-last>2500){last=now;std::ifstream f("/proc/meminfo");string l;while(std::getline(f,l))if(l.rfind("MemAvailable:",0)==0){std::istringstream ss(l.substr(13));long k=0;ss>>k;pressure=k>0&&k<256*1024;break;}}return low||pressure;}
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
SDL_AudioDeviceID audio=0;bool audioReady=false;uint64_t audioRetryAt=0;string toast;uint64_t toastUntil=0,toastStart=0;
void playTone(int kind){
 if(!uiSounds||uiVolume<=0||windowed||child>0||(!modern()&&kind!=6))return;
 if(!audio){if(millis()<audioRetryAt)return;audioRetryAt=millis()+5000;if(!audioReady){if(SDL_InitSubSystem(SDL_INIT_AUDIO)!=0)return;audioReady=true;}SDL_AudioSpec desired{};desired.freq=22050;desired.format=AUDIO_S16SYS;desired.channels=1;desired.samples=512;audio=SDL_OpenAudioDevice(nullptr,0,&desired,nullptr,0);if(!audio)return;audioRetryAt=0;SDL_PauseAudioDevice(audio,0);}
 if(!audio||SDL_GetQueuedAudioSize(audio)>8192)return;
 auto samples=rlsound::tone(kind,uiVolume);
 SDL_QueueAudio(audio,samples.data(),Uint32(samples.size()*sizeof(int16_t)));
}
void notify(const string& message){if(!uiNotify)return;toast=message;toastStart=millis();toastUntil=toastStart+4000;dirty=true;if(frameOk)playTone(5);}
void tickToast(){if(toastUntil&&millis()>=toastUntil){toastUntil=0;toast.clear();dirty=true;}else if(toastUntil&&uiMode!="max"&&(millis()-toastStart<220||toastUntil-millis()<220))dirty=true;}
void drawToast(){if(toast.empty()||!toastUntil)return;double t=uiMode=="max"?1.0:ease(std::min(double(millis()-toastStart)/220.0,double(toastUntil>millis()?toastUntil-millis():0)/220.0));SDL_Rect q{820+int((1.0-t)*460),104,412,60};fill(r,q,rlGreen);txt(r,small.p,toast,q.x+18,q.y+19,rlWhite,q.w-36);}
string uiMode="auto";bool uiBoot=true,uiSlides=true,uiSounds=true,uiNotify=true;int uiSeconds=5,uiVolume=70;bool uiMusic=true;int musicVolume=30;pid_t musicPid=-1;int musicPlayingVolume=-1;uint64_t musicRetry=0;
void stopMusic(){if(musicPid>0){kill(musicPid,SIGTERM);for(int i=0;i<8;i++){if(waitpid(musicPid,nullptr,WNOHANG)!=0){musicPid=-1;break;}std::this_thread::sleep_for(std::chrono::milliseconds(5));}if(musicPid>0){kill(musicPid,SIGKILL);waitpid(musicPid,nullptr,0);musicPid=-1;}}musicPlayingVolume=-1;}
void tickMusic(){if(windowed||pendingPower||child>0||!uiMusic||musicVolume==0||!modern()){stopMusic();return;}if(musicPid>0&&waitpid(musicPid,nullptr,WNOHANG)==musicPid)musicPid=-1;if(musicPid>0&&musicPlayingVolume==musicVolume)return;if(musicPid>0)stopMusic();if(millis()<musicRetry)return;musicRetry=millis()+5000;string gain=std::to_string(musicVolume*32768/100);string path="/usr/local/share/retrolinux/menu-music.mp3";if(!fs::is_regular_file(path))return;char* a[]={const_cast<char*>("mpg123"),const_cast<char*>("-q"),const_cast<char*>("--loop"),const_cast<char*>("-1"),const_cast<char*>("-o"),const_cast<char*>("pulse"),const_cast<char*>("-f"),gain.data(),path.data(),nullptr};pid_t p;if(posix_spawnp(&p,a[0],nullptr,nullptr,a,environ)==0){musicPid=p;musicPlayingVolume=musicVolume;}}
SDL_Texture* oldFrame=nullptr,*nextFrame=nullptr;uint64_t motionStart=0;int motionDirection=1,motionDuration=0;bool bootMotion=false,bootHolding=false,tileMotion=false,wizardStageMotion=false;SDL_Rect motionTile{};
std::vector<string> pendingLaunch;
std::vector<SDL_Rect> oldRegions,nextRegions;
uint64_t returnStart=0;
bool wizardIntroPending=false;
uint64_t wizardIntroStart=0;
int wizardIntroLength()const{return uiMode=="light"?4000:5200;}
bool wizardIntroActive()const{return wizardIntroPending||wizardIntroStart!=0;}
uint64_t focusStart=0;int focusScreen=-1,focusIndex=-1;
fs::path fadeImage;uint64_t fadeStart=0;
SDL_Rect focusFrom{},focusTo{};
string motionLabel;int frameCostMs=0;double lastComposeMs=0,lastTransferMs=0;bool launchWaiting=false;uint64_t launchAt=0;
int motionInterval()const{if(pendingPower||wizardIntroActive())return std::max(1,(uiMode=="light"?33:16)-frameCostMs);if(screen==7&&nativeTask.valid()&&!motionDuration)return 120;if(!returnStart&&!motionDuration&&!fadeStart&&!focusStart&&(wifiPending||wifiUntil||(resolutionPending&&screen==7)))return 120;return std::max(1,(uiMode=="light"?33:16)-frameCostMs);}
bool motionActive()const{return wizardIntroActive()||microStart||(screen==7&&nativeTask.valid())||(pendingPower&&powerLaunchPending)||returnStart||wifiPending||wifiUntil||(resolutionPending&&screen==7)||motionDuration>0||fadeStart>0||focusStart>0||(toastUntil&&uiMode!="max"&&(millis()-toastStart<220||(toastUntil>millis()&&toastUntil-millis()<220)))||(appAppearStart&&screen==6&&uiMode!="max"&&millis()-appAppearStart<360);}
uint64_t millis()const{return uint64_t(std::chrono::duration_cast<std::chrono::milliseconds>(std::chrono::steady_clock::now().time_since_epoch()).count());}
static double ease(double t){t=std::clamp(t,0.0,1.0);return t*t*(3-2*t);}
static SDL_Rect interpolate(SDL_Rect a,SDL_Rect b,double t){auto m=[&](int x,int y){return int(std::lround(x+(y-x)*t));};return {m(a.x,b.x),m(a.y,b.y),m(a.w,b.w),m(a.h,b.h)};}
void endMotion(){if(oldFrame)SDL_DestroyTexture(oldFrame);oldFrame=nullptr;if(nextFrame)SDL_DestroyTexture(nextFrame);nextFrame=nullptr;motionDuration=0;bootMotion=false;bootHolding=false;tileMotion=false;wizardStageMotion=false;oldRegions.clear();nextRegions.clear();fadeStart=0;fadeImage.clear();}
// Separate UI pixels from the fixed gradient. Capture only the content area,
 // alpha=0 wherever the source equals the background, instead of scrolling a screenshot.
 static constexpr SDL_Rect motionArea{64,80,1152,573};
 static uint32_t backdropPixel(int y){auto c=hzBackgroundColor(y);return 0xff000000u|(uint32_t(c.r)<<16)|(uint32_t(c.g)<<8)|c.b;}
 SDL_Texture* captureMotionLayer(){
  SDL_RenderFlush(r);
  auto a=motionArea;auto* layer=SDL_CreateRGBSurfaceWithFormat(0,a.w,a.h,32,SDL_PIXELFORMAT_ARGB8888);
  if(!layer)return nullptr;
  for(int y=0;y<a.h;y++){
   auto* src=reinterpret_cast<const uint32_t*>(static_cast<const unsigned char*>(canvas->pixels)+(y+a.y)*canvas->pitch)+a.x;
   auto* dst=reinterpret_cast<uint32_t*>(static_cast<unsigned char*>(layer->pixels)+y*layer->pitch);
   auto bg=backdropPixel(y+a.y);
   for(int x=0;x<a.w;x++)dst[x]=(src[x]&0xffffffu)==(bg&0xffffffu)?0u:(src[x]|0xff000000u);
  }
  SDL_SetSurfaceBlendMode(layer,SDL_BLENDMODE_BLEND);
  auto* result=SDL_CreateTextureFromSurface(r,layer);SDL_FreeSurface(layer);
  if(result)SDL_SetTextureBlendMode(result,SDL_BLENDMODE_BLEND);return result;
 }
 std::vector<SDL_Rect> motionRegions()const{
  // Dashboard mosaics are composed tile-by-tile, with a small stagger.
  // Lists/modal screens use a single transparent content layer instead.
  std::vector<SDL_Rect> groups;
  if(power||nativeEditing||appEditing||searching||avatarChoosing)return {motionArea};
  if(screen==0){for(int i=0;i<6;i++)groups.push_back(mainTile(i));groups.push_back(heroRect());}
  else if(screen==1){for(auto& tile:settingTiles())groups.push_back(tile.rect);}
  else if(screen==6){for(int i=0;i<int(appEntries.size());i++)groups.push_back(appTile(i));}
  else return {motionArea};
  if(!status.empty())groups.push_back({88,629,1110,24});
  return groups.empty()?std::vector<SDL_Rect>{motionArea}:groups;
 }
 void beginMotion(int dir){bool interrupted=motionDuration>0;endMotion();if(uiMode=="max"||windowed)return;oldRegions=interrupted?std::vector<SDL_Rect>{motionArea}:motionRegions();oldFrame=captureMotionLayer();if(!oldFrame)return;SDL_SetTextureBlendMode(oldFrame,SDL_BLENDMODE_BLEND);motionStart=millis();motionDirection=dir;motionDuration=uiMode=="full"?420:320;dirty=true;}
// Onboarding uses its own gentle depth/opacity transition, not the dashboard slide.
void beginWizardStage(int dir){
 endMotion();
 if(uiMode=="max"||(windowed&&!getenv("RETROLINUX_WIZARD_PREVIEW")))return;
 oldFrame=captureMotionLayer();if(!oldFrame)return;
 oldRegions={motionArea};wizardStageMotion=true;motionDirection=dir;
 motionStart=millis();motionDuration=uiMode=="light"?300:540;dirty=true;
}
// No pre-rendered movie, heavy graphics engine or extra window is involved.
void drawWizardIntro(){
 if(!wizardIntroActive())return;
 const double t=wizardIntroStart?std::clamp(double(millis()-wizardIntroStart)/wizardIntroLength(),0.,1.):0.;
 // A clean wash over the actual first page reveals the UI after the greeting.
 if(t>=.84){
  SDL_SetRenderDrawBlendMode(r,SDL_BLENDMODE_BLEND);
  fill(r,{0,0,1280,720},{244,246,242,Uint8(255*(1-ease((t-.84)/.16)))});
  SDL_SetRenderDrawBlendMode(r,SDL_BLENDMODE_NONE);return;
 }
 fill(r,{0,0,1280,720},{244,246,242,255});
 // Original RetroLinux diagonal planes; animation is analytic, independent of FPS.
 int drift=int(54*ease(t/.84));
 polygon(r,{{0,0},{470+drift,0},{0,470+drift}},{231,237,226,255});
 polygon(r,{{1280,720},{850-drift,720},{1280,290-drift}},{226,235,218,255});
 polygon(r,{{0,720},{252+drift,720},{0,468-drift}},{233,240,229,255});
 const char* titles[]={"Olá!","Vamos preparar seu RetroLinux.","Seu console, do seu jeito."};
 const char* details[]={"É bom ter você aqui.","Tela, controles, internet e perfil.","Seus jogos. Suas conquistas. Suas escolhas."};
 const double cuts[]={0.,.27,.56,.84};
 int phase=t<cuts[1]?0:t<cuts[2]?1:2;
 double local=(t-cuts[phase])/(cuts[phase+1]-cuts[phase]);
 double visibility=ease(local/.25)*(1-ease((local-.76)/.24));
 // Maintain a continuous brand and a clear, gentle greeting for each phase.
 int n=124+int(16*ease(t/.65));brand(640-n/2,214-n/2,n);
 int movement=int(22*(1-ease(local/.30))-12*ease((local-.72)/.28));
 auto tint=[&](SDL_Color c){ // RGB blending, quantized so the font cache stays small.
  double v=std::round(visibility*16)/16;
  return SDL_Color{Uint8(244+(c.r-244)*v),Uint8(246+(c.g-246)*v),Uint8(242+(c.b-242)*v),255};
 };
 centerText(big.p,titles[phase],{100,329+movement,1080,64},tint(hzText));
 centerText(medium.p,details[phase],{100,404+movement,1080,46},tint(hzMuted));
 fill(r,{484,520,312,4},{216,226,208,255});
 fill(r,{484,520,int(312*ease(t/.84)),4},rlGreen);
 centerText(small.p,"A / Enter ou clique para continuar",{180,646,920,34},hzMuted);
}
void skipWizardIntro(){
 if(wizardIntroActive()&&screen==7&&nativePage=="first-run")
  writeLocal(configBase()/"first-run-intro-seen","1\n");
 wizardIntroPending=false;wizardIntroStart=0;dirty=true;
}
SDL_Rect focusedTile()const{
 if(screen==6)return appTile(dashIndex);
 if(screen==7)return nativeRow(std::clamp(dashIndex-nativeOffset,0,7));
 if(screen==8)return avatarOptionRect(std::clamp(dashIndex,0,63));
 if(screen==0)return dashIndex>=0&&dashIndex<6?mainTile(dashIndex):heroRect();
 if(screen==1){auto t=settingTiles();if(dashIndex>=0&&dashIndex<int(t.size()))return t[dashIndex].rect;}
 if(screen==2&&dashIndex>=0&&dashIndex<consoleCount)return consoleTile(dashIndex);
 if(screen==3){if(toolbar>=0&&toolbar<4)return toolbarTile(toolbar);int i=dashIndex-libOffset;if(i>=0&&i<(libMode?10:7))return libMode?artTile(i):libraryRow(i);}
 if(screen==4&&dashIndex>=0&&dashIndex<2)return achievementAction(dashIndex);
 if(screen==5&&dashIndex>=0)return profileTile(dashIndex%4);
 return {400,260,480,200};
}
void beginTileMotion(){auto q=focusedTile();motionLabel="Abrindo";
 if(screen==0){const char* names[]={"Jogos","Emuladores","Conquistas","Perfis","Arquivos","Recentes","Último jogo"};motionLabel=names[std::clamp(dashIndex,0,6)];}
 else if(screen==1){auto t=settingTiles();if(dashIndex>=0&&dashIndex<int(t.size()))motionLabel=t[dashIndex].label;}
 else if(screen==6&&dashIndex>=0&&dashIndex<int(appEntries.size()))motionLabel=appEntries[dashIndex].name;
 else if(screen==2&&dashIndex>=0&&dashIndex<consoleCount)motionLabel=systems[dashIndex].name;
 else if(screen==3&&!visible.empty()&&dashIndex>=0&&dashIndex<int(visible.size()))motionLabel=visible[dashIndex].file.stem().string();
 beginMotion(1);if(oldFrame){tileMotion=true;motionTile=q;motionDuration=uiMode=="full"?440:320;}}
void beginBoot(bool hold=false){if(!uiBoot||uiMode=="max"||!modern())return;endMotion();bootMotion=true;bootHolding=hold;motionStart=millis();motionDuration=uiMode=="full"?4400:3200;if(!hold)playTone(4);dirty=true;}
 void releaseBoot(){if(bootHolding){bootHolding=false;motionStart=millis();playTone(4);dirty=true;}}
void drawReturn(){
 if(!returnStart)return;
 double t=ease(double(millis()-returnStart)/360.0);
 SDL_SetRenderDrawBlendMode(r,SDL_BLENDMODE_BLEND);
 fill(r,{0,0,1280,720},{22,32,30,Uint8(100*(1-t))});
 auto q=interpolate({0,0,1280,720},focusedTile(),t);
 fill(r,q,{245,247,242,Uint8(225*(1-t))});
 SDL_SetRenderDrawBlendMode(r,SDL_BLENDMODE_NONE);
}
void tickMotion(){
 if(pendingPower){if(powerLaunchPending)dirty=true;return;}
 if(wizardIntroPending&&!bootMotion&&!nativeTask.valid()){
  wizardIntroPending=false;
  if(uiMode!="max"&&uiBoot&&wizardStep==1)wizardIntroStart=millis();
  dirty=true;
 }
 if(wizardIntroStart){if(millis()-wizardIntroStart>=uint64_t(wizardIntroLength()))skipWizardIntro();dirty=true;}
 if(screen==7&&nativeTask.valid())dirty=true;
 if(microStart){if(millis()-microStart>=180)microStart=0;dirty=true;}
 if(returnStart){if(millis()-returnStart>=360)returnStart=0;dirty=true;}
 if(wifiPending||wifiUntil){if(wifiUntil&&millis()>=wifiUntil)wifiUntil=0;dirty=true;}
 if(resolutionPending&&screen==7&&nativePage=="arandr"){static uint64_t lastSecond=0;auto now=millis();if(now>=resolutionPending){resolutionPending=0;if(!nativeTask.valid())requestNative();dirty=true;}else if((resolutionPending-now)/1000!=lastSecond){lastSecond=(resolutionPending-now)/1000;dirty=true;}}
 if(appAppearStart){if(millis()-appAppearStart>=360||screen!=6||uiMode=="max")appAppearStart=0;dirty=true;}
 if(motionDuration>0){if(tileMotion&&!pendingLaunch.empty()&&millis()-motionStart>=uint64_t(motionDuration*0.55)){
  auto args=std::move(pendingLaunch);pendingLaunch.clear();launchWaiting=true;launchAt=millis();startNow(std::move(args));return;
 }if(tileMotion&&screen==7&&nativeTask.valid()&&pendingLaunch.empty()&&millis()-motionStart>=uint64_t(motionDuration/2)){motionStart=millis()-motionDuration/2;}if(millis()-motionStart>=uint64_t(motionDuration)){
  endMotion();if(!pendingLaunch.empty()){auto args=std::move(pendingLaunch);pendingLaunch.clear();startNow(std::move(args));}
 }dirty=true;}
 if(fadeStart){if(millis()-fadeStart>=400){fadeStart=0;fadeImage.clear();}dirty=true;}
 if(focusStart){if(millis()-focusStart>=200)focusStart=0;dirty=true;}
}
void drawMotion(){
 if(motionDuration<=0)return;
 double t=bootHolding?0.:launchWaiting?.55:std::min(1.0,double(millis()-motionStart)/motionDuration),e=ease(t);
 if(bootMotion){
  if(t<0.84){
   fill(r,{0,0,1280,720},{245,246,242,255});
   double reveal=ease(t/0.36);int n=128+int(57*reveal);
   // Three original orbiting light accents, no video or 3D dependencies.
   for(int i=0;i<3&&t>0.01;i++){double angle=t*6.283185+i*2.094395;int radius=int(150-45*reveal);circle(r,640+int(radius*cos(angle)),303+int(48*sin(angle)),5+i,{112,183,29,255});}
   brand(640-n/2,303-n/2,n);centerText(big.p,"RetroLinux",{350,410,580,65},hzText);
   if(t<.1)centerText(small.p,"Preparando o sistema…",{350,470,580,32},hzMuted);
   fill(r,{490,510,300,4},hzEdge);fill(r,{490,510,int(300*ease(t/0.84)),4},rlGreen);
  }else{
   SDL_SetRenderDrawBlendMode(r,SDL_BLENDMODE_BLEND);fill(r,{0,0,1280,720},{245,246,242,Uint8(255*(1-ease((t-.84)/.16)))});SDL_SetRenderDrawBlendMode(r,SDL_BLENDMODE_NONE);
  }return;
 }
 if(!oldFrame)return;
 if(!nextFrame){nextRegions=motionRegions();nextFrame=captureMotionLayer();}
 if(!nextFrame)return;
 const SDL_Rect area=motionArea;
 // Static background and chrome are painted at their original coordinates every frame.
 hzBackground(r);header();footer();
 SDL_RenderSetClipRect(r,&area);
 auto layer=[&](SDL_Texture* tex,SDL_Rect dest,double opacity){
  SDL_SetTextureAlphaMod(tex,Uint8(255*std::clamp(opacity,0.0,1.0)));
  SDL_RenderCopy(r,tex,nullptr,&dest);SDL_SetTextureAlphaMod(tex,255);
 };
 if(wizardStageMotion){
  // Outgoing page drifts just a few pixels; the next enters from below/above.
  double a=ease(t/.46),b=ease((t-.30)/.70);
  SDL_Rect from=area,to=area;from.y-=motionDirection*int(22*a);to.y+=motionDirection*int(42*(1-b));
  layer(oldFrame,from,1-a);layer(nextFrame,to,b);
 }else if(tileMotion){
  bool waiting=(screen==7&&nativeTask.valid())||!pendingLaunch.empty()||launchWaiting;
  SDL_Rect center{350,208,580,304};
  if(t<.55||waiting){
   layer(oldFrame,area,1.0);SDL_RenderSetClipRect(r,nullptr);SDL_SetRenderDrawBlendMode(r,SDL_BLENDMODE_BLEND);fill(r,{0,0,1280,720},{17,27,18,Uint8(150*ease(t/.55))});SDL_SetRenderDrawBlendMode(r,SDL_BLENDMODE_NONE);
   auto card=interpolate(motionTile,center,ease(t/.55));fill(r,{card.x+5,card.y+7,card.w,card.h},hzEdge);fill(r,card,rlWhite);
   if(t>.15&&card.w>150&&card.h>75){centerText(medium.p,motionLabel,{card.x+10,card.y+card.h/2-32,card.w-20,34},hzText);centerText(small.p,"Abrindo…",{card.x+10,card.y+card.h/2+4,card.w-20,27},hzMuted);int bw=std::min(card.w-30,220);if(bw>0){fill(r,{card.x+(card.w-bw)/2,card.y+card.h-24,bw,4},hzEdge);fill(r,{card.x+(card.w-bw)/2,card.y+card.h-24,int(bw*ease(t/.55)),4},rlGreen);}}
  }else{
   double reveal=ease((t-.55)/.45);layer(oldFrame,area,1.0);
   SDL_RenderSetClipRect(r,nullptr);SDL_SetRenderDrawBlendMode(r,SDL_BLENDMODE_BLEND);fill(r,{0,0,1280,720},{17,27,18,Uint8(150*(1-reveal))});SDL_SetRenderDrawBlendMode(r,SDL_BLENDMODE_NONE);
   auto card=interpolate(center,area,reveal);fill(r,card,rlWhite);SDL_RenderSetClipRect(r,&card);layer(nextFrame,area,reveal);
  }
 }else{
  // Each tile follows its own easing curve. The lead edge begins moving
  // slightly earlier; no global alpha blend is needed for the page slide.
  auto mosaic=[&](SDL_Texture* texture,const std::vector<SDL_Rect>& groups,bool entering){
   for(auto q:groups){
    SDL_Rect src{q.x-area.x,q.y-area.y,q.w,q.h};
    if(src.x<0||src.y<0||src.x+src.w>area.w||src.y+src.h>area.h)continue;
    const double center=double(q.x+q.w/2-area.x)/area.w;
    const double delay=groups.size()==1?0.:.12*(motionDirection>0?center:1-center);
    const double p=ease((t-delay)/(groups.size()==1?1.:.88));
    q.x+=motionDirection*int(area.w*(entering?1-p:-p));
    SDL_RenderCopy(r,texture,&src,&q);
   }
  };
  mosaic(oldFrame,oldRegions,false);mosaic(nextFrame,nextRegions,true);
 }
 SDL_RenderSetClipRect(r,nullptr);
}
void drawFocus(){
 if(!modern()||power||uiMode=="max"||motionDuration>0||nativeEditing||appEditing||searching||avatarChoosing||nativeChoosing||(appAppearStart&&screen==6&&millis()-appAppearStart<360))return;
 if(screen!=0&&screen!=1&&screen!=2&&screen!=6&&!(screen==3&&libMode==1&&toolbar<0))return;
 int key=screen==3&&toolbar>=0?100+toolbar:dashIndex;
 if(focusScreen!=screen||focusIndex!=key){focusTo=focusedTile();focusScreen=screen;focusIndex=key;focusStart=millis();}
 auto q=focusedTile();double t=focusStart?ease(double(millis()-focusStart)/140):1.;int expand=int(std::clamp(std::min(q.w,q.h)/20,5,12)*t);
 if(q.x<0||q.y<0||q.x+q.w>1280||q.y+q.h>720||q.w<=0||q.h<=0)return;SDL_RenderFlush(r);auto* surf=SDL_CreateRGBSurfaceWithFormat(0,q.w,q.h,32,SDL_PIXELFORMAT_ARGB8888);
 if(!surf)return;
 for(int y=0;y<q.h;y++)std::memcpy(static_cast<unsigned char*>(surf->pixels)+y*surf->pitch,static_cast<unsigned char*>(canvas->pixels)+(q.y+y)*canvas->pitch+4*q.x,q.w*4);
 auto* tex=SDL_CreateTextureFromSurface(r,surf);SDL_FreeSurface(surf);if(!tex)return;
 SDL_Rect dst{q.x-expand,q.y-expand,q.w+2*expand,q.h+2*expand};
 SDL_SetRenderDrawBlendMode(r,SDL_BLENDMODE_BLEND);fill(r,{dst.x+4,dst.y+5,dst.w+3,dst.h+5},{20,34,19,72});SDL_SetRenderDrawBlendMode(r,SDL_BLENDMODE_NONE);
 SDL_RenderCopy(r,tex,nullptr,&dst);SDL_DestroyTexture(tex);
 SDL_SetRenderDrawBlendMode(r,SDL_BLENDMODE_BLEND);fill(r,{dst.x+2,dst.y+2,dst.w-4,std::min(13,dst.h/5)},{255,255,255,52});SDL_SetRenderDrawBlendMode(r,SDL_BLENDMODE_NONE);
 outline(r,dst,{227,249,207,255});
}
void loadUI(){auto mode=readLine(configBase()/"ui-mode");uiMode=mode=="full"||mode=="light"||mode=="max"?mode:(lowMemory()?"light":"full");
 auto path=profileBase()/"ui.conf";std::ifstream f(path);string name,val;uiBoot=uiSlides=uiSounds=uiNotify=true;uiSeconds=6;uiVolume=70;uiMusic=true;musicVolume=30;
 while(f>>name>>val){if(name=="boot")uiBoot=val!="0";if(name=="slides")uiSlides=val!="0";if(name=="sounds")uiSounds=val!="0";if(name=="music")uiMusic=val!="0";if(name=="notifications")uiNotify=val!="0";try{if(name=="interval")uiSeconds=std::clamp(std::stoi(val),3,15);if(name=="volume")uiVolume=std::clamp(std::stoi(val),0,100);if(name=="music-volume")musicVolume=std::clamp(std::stoi(val),0,100);}catch(...){}}
}
void brand(int x,int y,int n){nucleus(r,x,y,n);}
std::map<string,int> avatarCache;
SDL_Texture* emblemAtlas=nullptr;
void clearAvatarTextures(){avatarCache.clear();if(emblemAtlas)SDL_DestroyTexture(emblemAtlas);emblemAtlas=nullptr;}
int emblemValue(const string& id){
 auto it=avatarCache.find(id);if(it!=avatarCache.end())return it->second;
 int n=0;string value=readLine(configBase()/"profiles"/id/"emblem");
 try{size_t end=0;int v=std::stoi(value,&end);if(end==value.size()&&v>=0&&v<emblems::count)n=v;}catch(...){}
 avatarCache[id]=n;return n;
}
void emblem(int n,SDL_Rect dst){
 n=std::clamp(n,0,emblems::count-1);
 if(!emblemAtlas){
  const char* path=getenv("RETROLINUX_EMBLEMS_PATH");
  auto* surf=IMG_Load(path&&*path?path:"/usr/share/retrolinux/emblems.png");
  if(!surf)surf=IMG_Load("config/includes.chroot/usr/share/retrolinux/emblems.png");
  if(surf){if(surf->w==256&&surf->h==256)emblemAtlas=SDL_CreateTextureFromSurface(r,surf);SDL_FreeSurface(surf);}
  if(emblemAtlas)SDL_SetTextureBlendMode(emblemAtlas,SDL_BLENDMODE_BLEND);
 }
 int size=std::min(dst.w,dst.h);SDL_Rect q{dst.x+(dst.w-size)/2,dst.y+(dst.h-size)/2,size,size};
 if(emblemAtlas){SDL_Rect source{(n%8)*32,(n/8)*32,32,32};SDL_RenderCopy(r,emblemAtlas,&source,&q);}
 else{circle(r,q.x+q.w/2,q.y+q.h/2,q.w/2,rlDark);icon(r,"people",q.x+q.w/4,q.y+q.h/4,q.w/2,rlWhite,rlDark);}
}
void avatar(const string& id,int x,int y,int size){emblem(emblemValue(id),{x,y,size,size});}
void loadProfile(){
 try{controllerThreshold=std::clamp(std::stoi(readLine(configBase()/"controller-deadzone")),20,70)*32768/100;}catch(...){controllerThreshold=22000;}
 telemetry::Span span("perfil_carregar",true);
 auto defaultName=readLine(configBase()/"profiles/default/name");profiles={{"default",defaultName.empty()?"Jogador":defaultName}};
 std::error_code ec;fs::directory_iterator it(configBase()/"profiles",ec),end;
 for(;!ec&&it!=end;it.increment(ec)){
  auto id=it->path().filename().string();if(id=="default"||!validProfile(id))continue;
  auto name=readLine(it->path()/"name");if(!name.empty())profiles.push_back({id,name});
 }
 std::sort(profiles.begin()+1,profiles.end(),[](auto&a,auto&b){return a.name<b.name;});
 activeProfile=readLine(configBase()/"active-profile");
 if(!validProfile(activeProfile)||std::none_of(profiles.begin(),profiles.end(),[&](auto&p){return p.id==activeProfile;}))activeProfile="default";
 playerSlots[0].profile=activeProfile;{std::ifstream associations(configBase()/"player-profiles");string value;for(int j=0;j<4;j++){if(!std::getline(associations,value))value.clear();if(j>0)playerSlots[j].profile=std::any_of(profiles.begin(),profiles.end(),[&](auto& pr){return pr.id==value;})?value:"";}}
 for(int i=1;i<4;i++)for(int j=0;j<i;j++)if(playerSlots[i].profile==playerSlots[j].profile)playerSlots[i].profile.clear();
 clearAvatarTextures();statsCache.clear();loadUI();favorites.clear();history.clear();lastGame=readLine(profileBase()/"last-game");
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
  if(it->is_directory(e)){
   complete=noteDir(it->path())&&complete;
   auto marker=it->path()/".retrolinux-entry";if(fs::is_regular_file(marker,e)&&!fs::is_symlink(marker,e)){
    auto rel=fs::path(readLine(marker)).lexically_normal();auto entry=it->path()/rel;auto ext=lower(entry.extension().string());
    if(!rel.empty()&&!rel.is_absolute()&&*rel.begin()!=".."&&fs::is_regular_file(entry,e)&&!fs::is_symlink(entry,e)&&std::find(sys.ext.begin(),sys.ext.end(),ext)!=sys.ext.end()){
     out.push_back(entry);data+="F\t"+encode(entry.string())+"\n";it.disable_recursion_pending();
    }
   }continue;}
  if(!it->is_regular_file(e))continue;
  auto ext=lower(it->path().extension().string());if(sys.folder=="PS3"&&ext==".bin"&&lower(it->path().filename().string())!="eboot.bin")continue;if(std::find(sys.ext.begin(),sys.ext.end(),ext)==sys.ext.end())continue;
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
 try{library=scanTask.get();if(screen==3)filterLibrary(true);dirty=true;}catch(const std::exception&){libraryStale=true;status="Não foi possível atualizar a biblioteca.";dirty=true;}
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
 beginTileMotion();screen=3;libOrigin=origin;libFilter=filter;libMode=0;libSort=0;favoritesOnly=false;query.clear();toolbar=-1;searching=false;if(!scanTask.valid()||libraryStale)scanLibrary();filterLibrary();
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
bool drawPicture(const fs::path& file,SDL_Rect area,bool crop=false){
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
 if(crop){double target=double(area.w)/area.h;SDL_Rect src{0,0,p.w,p.h};if(double(p.w)/p.h>target){src.w=std::max(1,int(p.h*target));src.x=(p.w-src.w)/2;}else{src.h=std::max(1,int(p.w/target));src.y=(p.h-src.h)/2;}return SDL_RenderCopy(r,p.texture,&src,&area)==0;}
 double scale=std::min(double(area.w)/p.w,double(area.h)/p.h);int ww=int(p.w*scale),hh=int(p.h*scale);
 SDL_Rect dst{area.x+(area.w-ww)/2,area.y+(area.h-hh)/2,ww,hh};return SDL_RenderCopy(r,p.texture,nullptr,&dst)==0;
}
int notebookBattery=-1;bool batteryVisible=false;uint64_t notebookCheck=0;
void tickNotebook(){
 if(millis()<notebookCheck)return;notebookCheck=millis()+30000;bool show=readLine(configBase()/"battery-visible")=="true";if(show!=batteryVisible){batteryVisible=show;dirty=true;}int level=-1;std::error_code ec;
 for(fs::directory_iterator i("/sys/class/power_supply",ec),end;!ec&&i!=end;i.increment(ec)){
  if(readLine(i->path()/"type")!="Battery")continue;
  try{level=std::clamp(std::stoi(readLine(i->path()/"capacity")),0,100);break;}catch(...){}
 }
 if(notebookBattery!=level){notebookBattery=level;dirty=true;}
}
uint64_t importCheck=0;string importRevision,importToastId,importPromptId;
void tickImport(){
 if(windowed||pendingPower||!modern()||wizardIntroActive()||(screen==7&&nativePage=="first-run")||getenv("RETROLINUX_FORCE_CLASSIC")||millis()<importCheck)return;
 importCheck=millis()+2000;
 auto revision=readLine(configBase()/"import-revision");
 if(!revision.empty()&&revision!=importRevision){importRevision=revision;libraryStale=true;if(screen==3&&!power)scanLibrary();}
 std::ifstream f(configBase()/"import-notice");string changed,message,id;
 if(std::getline(f,changed)&&std::getline(f,message)&&std::getline(f,id)&&id!=importToastId){importToastId=id;notify(message);}
 if(child>0||power||motionActive()||nativeEditing||nativeChoosing||appEditing||searching||avatarChoosing||nativeTask.valid()||!pendingLaunch.empty())return;
 auto pending=readLine(configBase()/"import-pending");
 if(!pending.empty()&&pending!=importPromptId){importPromptId=pending;start({"retrolinux-import-panel"});}
}
std::time_t clockMinute=-1;string clockLabel;
void updateClock(bool force=false){
 auto now=std::time(nullptr);if(now<0)return;
 if(!force&&now/60==clockMinute)return;
 clockMinute=now/60;
 // Re-read timezone for changes made from the current session.
 tzset();std::tm local{};if(!localtime_r(&now,&local))return;
 char b[8]{};if(!std::strftime(b,sizeof(b),"%H:%M",&local))return;
 if(clockLabel!=b){clockLabel=b;dirty=true;appsDirty=true;}
}
bool firstRunChecked=false;
bool prepareFirstRun(bool preview=false){
 if(firstRunChecked)return false;
 firstRunChecked=true;
 if((windowed&&!preview)||!modern()||screen!=0)return false;
 std::error_code ec;
 std::istringstream cmdline(readLine("/proc/cmdline"));string token;bool live=false;
 while(cmdline>>token)if(token=="boot=live")live=true;
 auto marker=configBase()/"first-run-pending";
 if(live||fs::exists("/run/live/medium",ec)||ec||!fs::is_regular_file(marker,ec)||ec)return false;
 // Prepare behind the normal boot animation, eliminating a dashboard flash.
 nativeOrigin=0;nativeOriginIndex=0;nativeTrail.clear();nativePage="first-run";nativeTitle="Bem-vindo ao RetroLinux";
 screen=7;dashIndex=nativeOffset=0;nativeRows.clear();requestNative();
 wizardIntroPending=readLine(marker)=="1"&&readLine(configBase()/"first-run-intro-seen")!="1"&&uiMode!="max"&&uiBoot;
 dirty=true;return true;
}
void tickDashboard(){
 if(pendingPower)return;
 if(!firstRunChecked)prepareFirstRun();
 updateClock();
 tickNotebook();tickImport();
 if(screen==7&&nativePage=="controller-test"&&child<=0&&!pads.empty()){static uint64_t lastTest=0;if(millis()-lastTest>=100){lastTest=millis();dirty=true;}}
 if(!modern()||screen!=0||child>0||power)return;
 requestHeroShot();
 auto now=std::chrono::steady_clock::now();
 // Detect images downloaded after returning from a game, even if none existed initially.
 if(now-heroCheck>=std::chrono::seconds(2)){
  heroCheck=now;Entry e;auto imgs=lastEntry(e)?slides(e):std::vector<fs::path>{};
  if(imgs!=heroSlides){heroSlides=std::move(imgs);slide=0;slideTime=now;dirty=true;}
 }
 if(uiSlides&&heroSlides.size()>1){
  int next=(slide+1)%int(heroSlides.size());
  // Predecode next image without drawing; only switch when decoding is complete.
  if(pictures.count(heroSlides[slide].string()))drawPicture(heroSlides[next],{0,0,0,0});
  if(now-slideTime>=std::chrono::seconds(uiSeconds)&&pictures.count(heroSlides[next].string())){
   if(uiMode=="full"&&pictures.count(heroSlides[slide].string())&&pictures[heroSlides[slide].string()].texture){fadeImage=heroSlides[slide];fadeStart=millis();}slide=next;slideTime=now;dirty=true;
  }
 }
}
SDL_Rect mainTile(int i)const{static const SDL_Rect q[]={{140,110,166,248},{140,364,166,260},{974,110,166,248},{974,364,166,260},{312,520,325,104},{643,520,325,104}};return q[i];}
SDL_Rect heroRect()const{return {312,110,656,404};}
std::vector<Tile> settingTiles()const{
 return {
 {{80,108,554,250},"Sistema","category-system"},
 {{640,108,278,250},"Vídeo e áudio","category-av"},
 {{924,108,276,122},"Conectividade","category-network"},
 {{924,236,276,122},"Controles","category-controls"},
 {{80,364,554,262},"Jogos e emuladores","category-games"},
 {{640,364,278,128},"Personalização","retrolinux-personalizar"},
 {{924,364,276,128},"Diagnóstico","retrolinux-diagnostics"},
 {{640,498,278,128},"Manutenção","category-maintenance"},
 {{924,498,276,128},"Energia","energy"}};
}
SDL_Rect consoleTile(int i)const{return {64+(i%5)*232,140+(i/5)*242,226,232};}
SDL_Rect libraryRow(int i)const{return {90,174+i*63,534,57};}
SDL_Rect libraryScrollTrack()const{return libMode?SDL_Rect{1190,174,12,447}:SDL_Rect{625,174,9,435};}
void scrollLibraryAt(int y){
 int step=libMode?5:1,shown=libMode?2:7,count=(int(visible.size())+step-1)/step;
 if(count<=shown)return;auto q=libraryScrollTrack();auto thumb=scrollThumb(q,count,shown,0);
 int page=std::clamp(int(std::round(double(y-q.y-thumb.h/2)*(count-shown)/std::max(1,q.h-thumb.h))),0,count-shown);
 libOffset=page*step;dashIndex=std::clamp(dashIndex,libOffset,std::min(int(visible.size())-1,libOffset+shown*step-1));toolbar=-1;dirty=true;
}
SDL_Rect artTile(int i)const{return {94+(i%5)*220,174+(i/5)*229,210,218};}
SDL_Rect profileTile(int i)const{return {94+(i%2)*282,159+(i/2)*228,274,218};}
SDL_Rect toolbarTile(int i)const{static const SDL_Rect t[]={{503,100,235,52},{748,100,210,52},{968,100,115,52},{1093,100,92,52}};return t[i];}
SDL_Rect listToggle(int i)const{return {322+i*84,100,78,52};}
SDL_Rect profileAction(int i)const{return {681+(i%2)*249,523+(i/2)*43,242,39};}
// Only overflowed profile labels register a hover target. Cached SDL text
// textures are clipped with a source offset; idle frames remain idle.
int marqueeX=-1,marqueeY=-1,marqueeDistance=0,marqueeLast=0;
std::uint64_t marqueeSince=0;
string marqueeKey;
bool marqueeSeen=false;
std::vector<SDL_Rect> marqueeHits;
int profileHit(int x,int y)const{
 for(int i=0;i<int(marqueeHits.size());i++)if(contains(marqueeHits[i],x,y))return i;
 return -1;
}
void profilePointer(int x,int y){
 int old=profileHit(marqueeX,marqueeY),next=profileHit(x,y);
 marqueeX=x;marqueeY=y;
 if(old!=next){marqueeKey.clear();marqueeDistance=marqueeLast=0;dirty=true;}
}
bool profileMarqueeActive()const{
 return !marqueeKey.empty()&&modern()&&!power&&child<=0&&!pendingPower&&!motionActive()&&!nativeEditing&&!appEditing&&!searching&&!avatarChoosing&&!nativeModalActive();
}
void tickProfileMarquee(){
 if(profileMarqueeActive()&&marquee::offset(marqueeDistance,millis()-marqueeSince)!=marqueeLast)dirty=true;
}
void profileText(TTF_Font* f,const string& name,SDL_Rect q,SDL_Color color,SDL_Rect hit,bool center=false,bool focus=false){
 int width=0,height=0;
 if(!f||TTF_SizeUTF8(f,name.c_str(),&width,&height)!=0)return;
 int x=q.x+(center?std::max(0,(q.w-width)/2):0);
 int y=q.y+(center?std::max(0,(q.h-height)/2):0);
 int shift=0;
 if(width>q.w&&!secondaryDrawing){
  marqueeHits.push_back(hit);
  if(!marqueeSeen&&(contains(hit,marqueeX,marqueeY)||focus)&&!power&&!nativeEditing&&!appEditing&&!searching&&!avatarChoosing&&!nativeModalActive()){
   string key=std::to_string(q.x)+":"+std::to_string(q.y)+":"+name;
   if(key!=marqueeKey){marqueeKey=key;marqueeSince=millis();}
   marqueeSeen=true;marqueeDistance=width-q.w;
   shift=marquee::offset(marqueeDistance,millis()-marqueeSince);
   marqueeLast=shift;
  }
 }
 txt(r,f,name,x,y,color,q.w,shift);
}

#include "profile_stats.hpp"
SDL_Rect achievementAction(int i)const{return {674,478+i*68,502,56};}
bool previewData=false;
void centerText(TTF_Font* f,const string& label,SDL_Rect q,SDL_Color c){int w=0,h=0;TTF_SizeUTF8(f,label.c_str(),&w,&h);txt(r,f,label,q.x+std::max(0,(q.w-w)/2),q.y+std::max(0,(q.h-h)/2),c,q.w);}
void tile(SDL_Rect q,const string& label,bool current,SDL_Color c=rlGreen){
 if(current&&uiMode=="full")fill(r,{q.x+3,q.y+4,q.w,q.h},hzEdge);
 fill(r,q,current?hzLime:c);centerText(compactFont.p,label,q,current?rlDark:rlWhite);
}
void iconTile(SDL_Rect q,const string& label,const string& symbol,bool current,bool horizontal=false){
 auto color=current?hzLime:rlGreen;fill(r,q,color);
 if(current&&uiMode=="full"){outline(r,q,{157,226,29,255});}
 int n=horizontal?54:q.h>=200?82:46;
 if(horizontal){icon(r,symbol,q.x+28,q.y+(q.h-n)/2,n,rlWhite,color);txt(r,labelFont.p,label,q.x+103,q.y+(q.h-26)/2,rlWhite,q.w-112);}
 else{icon(r,symbol,q.x+(q.w-n)/2,q.y+std::max(12,(q.h-n-42)/2),n,rlWhite,color);auto font=q.h>=200&&q.w>=220?labelFont.p:compactFont.p;int tw=0,th=0;TTF_SizeUTF8(font,label.c_str(),&tw,&th);if(tw>q.w-26)font=small.p;txt(r,font,label,q.x+13,q.y+q.h-47,rlWhite,q.w-26);}
}
void selectTile(const std::vector<SDL_Rect>& rects,int dx,int dy){
 if(rects.empty())return;
 dashIndex=std::clamp(dashIndex,0,int(rects.size())-1);auto from=rects[dashIndex];
 int best=dashIndex;long long score=1LL<<60;
 for(int i=0;i<int(rects.size());i++){
  auto q=rects[i];int x=q.x+q.w/2-from.x-from.w/2,y=q.y+q.h/2-from.y-from.h/2;
  if((dx&&x*dx<=0)||(dy&&y*dy<=0))continue;
  bool aligned=dx?(q.y<from.y+from.h&&from.y<q.y+q.h):(q.x<from.x+from.w&&from.x<q.x+q.w);
  long long a=std::abs(dx?x:y),b=std::abs(dx?y:x),cost=a*a+4*b*b+(aligned?0:2000000);
  if(cost<score){score=cost;best=i;}
 }dashIndex=best;
}
void dashMove(int dx,int dy){
 if(searching)return;
 if(screen==6){std::vector<SDL_Rect> q;for(int i=0;i<int(appEntries.size());i++)q.push_back(appTile(i));selectTile(q,dx,dy);}
 else if(screen==7){nativeMove(dx,dy);}
 else if(screen==8){avatarMove(dx,dy);}
 else if(screen==0){std::vector<SDL_Rect> q;for(int i=0;i<6;i++)q.push_back(mainTile(i));q.push_back(heroRect());selectTile(q,dx,dy);}
 else if(screen==1){std::vector<SDL_Rect> q;for(auto&t:settingTiles())q.push_back(t.rect);selectTile(q,dx,dy);}
 else if(screen==2){std::vector<SDL_Rect> q;for(int i=0;i<consoleCount;i++)q.push_back(consoleTile(i));selectTile(q,dx,dy);}
 else if(screen==3){
  if(toolbar>=0){if(dx)toolbar=(toolbar+dx+4)%4;if(dy>0)toolbar=-1;}
  else if(dy<0&&dashIndex<(libMode?5:1))toolbar=0;
  else{dashIndex+=libMode?dx+dy*5:dy+dx*7;libEnsure();}
 }else if(screen==4)dashIndex=std::clamp(dashIndex+dy+dx,0,1);
 else if(screen==5){dashIndex=std::clamp(dashIndex+dx+dy*2,0,int(profiles.size()));}
 dirty=true;
}
int pagePosition()const{return screen==0?0:screen==6?1:screen==1?2:screen==3?libMode:-1;}
bool pageArrowAvailable(int direction)const{
 int pos=pagePosition(),last=screen==3?1:2;
 return pos>=0&&pos+direction>=0&&pos+direction<=last&&!searching&&!appEditing&&!nativeEditing&&!nativeChoosing&&!power;
}
SDL_Rect pageArrowRect(int direction)const{return {direction<0?12:1220,322,48,76};}
int pageArrowAt(int x,int y)const{
 if(screen!=0&&screen!=6&&screen!=1)return 0;
 for(int d:{-1,1})if(pageArrowAvailable(d)&&contains(pageArrowRect(d),x,y))return d;
 return 0;
}
void drawPageArrows(){
 if(secondaryDrawing||(screen!=0&&screen!=6&&screen!=1))return;
 for(int d:{-1,1})if(pageArrowAvailable(d)){
  auto q=pageArrowRect(d);bool hover=pageArrowHover==d;
  fill(r,q,hover?rlGreen:hzPanel);outline(r,q,hover?rlGreen:hzEdge);
  SDL_Color c=hover?rlWhite:rlGreen;SDL_SetRenderDrawColor(r,c.r,c.g,c.b,255);
  int x=q.x+q.w/2,y=q.y+q.h/2;
  for(int n=-1;n<=1;n++){SDL_RenderDrawLine(r,x-d*7,y-12+n,x+d*6,y+n);SDL_RenderDrawLine(r,x+d*6,y+n,x-d*7,y+12+n);}
 }
}
void dashTab(int direction){
 telemetry::Span span("trocar_pagina",true);
 if(!pageArrowAvailable(direction))return;
 pageArrowHover=0;
 if(screen<=1||screen==6){int n=screen==0?0:screen==6?1:2;n=std::clamp(n+direction,0,2);int next=n==0?0:n==1?6:1;playTone(3);beginMotion(direction);screen=next;dashIndex=0;if(screen==6)loadApps();}
 else if(screen==3){int next=direction>0?1:0;if(libMode!=next){playTone(3);beginMotion(direction);}libMode=next;libOffset=0;libEnsure();}
 dirty=true;
}
void dashBack(){
 if(screen==7&&nativeTask.valid()&&!nativeChoosing&&!nativeEditing){status="Aguarde a operação em andamento.";dirty=true;return;}
 if(screen>0&&!searching&&!nativeEditing&&!nativeChoosing&&!avatarChoosing&&!(screen==7&&nativePage=="first-run"))beginMotion(-1);
 if(searching){searching=false;SDL_StopTextInput();}
 else if(screen==7){if(nativeChoosing){closeNativeChoice();}else if(nativeEditing){nativeEditing=false;SDL_StopTextInput();}else if(nativePage=="first-run"&&wizardStep>1){requestNative("wizard-back");}else{backNative();}}
 else if(screen==8){if(wizardEmblem)returnWizardEmblem();else{screen=5;dashIndex=avatarProfileIndex;}}
 else if(screen==9){screen=5;dashIndex=statsOriginIndex;}
 else if(screen==5){
  screen=profileReturnScreen;dashIndex=profileReturnIndex;playerSelection=-1;
  if(screen==7){nativePage=profileReturnPage;nativeTitle=profileReturnTitle;nativeOffset=profileReturnOffset;nativeOrigin=profileReturnNativeOrigin;nativeOriginIndex=profileReturnNativeIndex;nativeRows.clear();nativeTrail.clear();requestNative();}
  if(theme=="classic")profileOverlay=false;
 }
 else if(screen==3){screen=libOrigin;dashIndex=libOrigin==2?std::max(0,libFilter):0;toolbar=-1;}
 else if(screen){screen=0;dashIndex=0;profileOverlay=false;playerSelection=-1;}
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
// R12: player slots track controllers independently, preventing cross-pad chords.
struct PlayerSlot{SDL_JoystickID id=-1;string guid,path,profile;bool start=false,back=false,used=false;};
std::array<PlayerSlot,4> playerSlots{};
int playerSelection=-1;
void assignPad(SDL_JoystickID id,SDL_GameController* controller){
 char guid[33]{};SDL_JoystickGetGUIDString(SDL_JoystickGetGUID(SDL_GameControllerGetJoystick(controller)),guid,sizeof(guid));
 for(auto& slot:playerSlots)if(slot.id==id)return;
 const char* raw=SDL_JoystickPath(SDL_GameControllerGetJoystick(controller));string path=raw?raw:"";
 int at=-1;
 for(int i=0;i<4;i++)if(playerSlots[i].id<0&&!path.empty()&&playerSlots[i].path==path&&playerSlots[i].guid==guid){at=i;break;}
 if(at<0&&path.empty()){int matches=0,match=-1;for(int i=0;i<4;i++)if(playerSlots[i].id<0&&playerSlots[i].guid==guid){matches++;match=i;}if(matches==1)at=match;}
 bool returning=at>=0;
 if(at<0)for(int i=0;i<4;i++)if(playerSlots[i].id<0){at=i;break;}
 if(at<0)return;auto& slot=playerSlots[at];slot.id=id;slot.guid=guid;slot.path=path;slot.start=slot.back=slot.used=false;
 if(at==0)slot.profile=activeProfile;else if(!returning)slot.profile.clear();
 string associations=activeProfile+"\n";for(int i=1;i<4;i++)associations+=playerSlots[i].profile+"\n";writeLocal(configBase()/"player-profiles",associations);
}
void releasePad(SDL_JoystickID id){for(auto& slot:playerSlots)if(slot.id==id){slot.id=-1;slot.start=slot.back=slot.used=false;}dirty=true;}
bool playerChord(const SDL_Event& e){
 if(e.type!=SDL_CONTROLLERBUTTONDOWN&&e.type!=SDL_CONTROLLERBUTTONUP)return false;
 if(e.cbutton.button!=SDL_CONTROLLER_BUTTON_START&&e.cbutton.button!=SDL_CONTROLLER_BUTTON_BACK)return false;
 for(int i=0;i<4;i++)if(playerSlots[i].id==e.cbutton.which){auto& p=playerSlots[i];bool down=e.type==SDL_CONTROLLERBUTTONDOWN;
  if(e.cbutton.button==SDL_CONTROLLER_BUTTON_START){if(!down&&p.start&&!p.used&&i==0)openPower();p.start=down;}else p.back=down;
  if(down&&p.start&&p.back&&!p.used){p.used=true;if(screen==7&&nativeTask.valid())return true;showProfiles();if(screen!=5)return true;playerSelection=i;if(i>0&&p.profile.empty())dashIndex=int(profiles.size());for(int j=0;j<int(profiles.size());j++)if(profiles[j].id==p.profile){dashIndex=j;break;}dirty=true;}
  if(!p.start&&!p.back)p.used=false;return true;
 }return true;
}
void playerHeader(){
 for(int i=0;i<4;i++){auto& p=playerSlots[i];int x=1087+44*i,y=13;bool connected=p.id>=0&&pads.count(p.id);
  circle(r,x+20,y+20,20,hzEdge);circle(r,x+20,y+20,16,hzPanel);
  if(connected&&!p.profile.empty())avatar(p.profile,x+5,y+5,30);
  else if(connected)icon(r,"people",x+7,y+7,26,rlGreen,hzPanel);
  else txt(r,small.p,std::to_string(i+1),x+15,y+10,hzMuted,20);
  // Quarter-ring, clockwise from upper right; draw concentric arcs.
  double start=-1.57079632679+i*1.57079632679;
  auto col=connected?hzLime:hzMuted;SDL_SetRenderDrawColor(r,col.r,col.g,col.b,col.a);
  for(int radius=18;radius<=21;radius++)for(int k=0;k<28;k++){
   double a=start+0.15+k*1.27/28,b=start+0.15+(k+1)*1.27/28;
   SDL_RenderDrawLine(r,x+20+int(std::lround(radius*cos(a))),y+20+int(std::lround(radius*sin(a))),x+20+int(std::lround(radius*cos(b))),y+20+int(std::lround(radius*sin(b))));
  }txt(r,small.p,"P"+std::to_string(i+1),x+1,y+44,connected?rlGreen:hzMuted,22);
  if(connected){int level=int(SDL_JoystickCurrentPowerLevel(SDL_GameControllerGetJoystick(pads.at(p.id))));if(level>=0&&level<=3){for(int b=0;b<3;b++)fill(r,{x+24+b*4,y+46,3,5},b<level?rlGreen:hzEdge);}else if(level==4)fill(r,{x+25,y+50,12,4},rlGreen);}

 }
}
void showProfiles(){
 if(screen==7&&nativeTask.valid())return;
 if(screen==7&&nativePage.rfind("profile-",0)==0){backNative();dirty=true;return;}
 profileActionHover=-1;playerSelection=-1;
 if(screen!=5&&screen!=8&&screen!=9){
  profileReturnScreen=screen;profileReturnIndex=dashIndex;
  if(screen==7){profileReturnPage=nativePage;profileReturnTitle=nativeTitle;profileReturnOffset=nativeOffset;profileReturnNativeOrigin=nativeOrigin;profileReturnNativeIndex=nativeOriginIndex;}
 }
 if(screen!=5&&modern())beginMotion(1);if(theme=="classic")profileOverlay=true;if(searching){SDL_StopTextInput();searching=false;}loadProfile();screen=5;dashIndex=0;for(int i=0;i<int(profiles.size());i++)if(profiles[i].id==activeProfile){dashIndex=i;break;}dirty=true;}
void openPower(){beginMicro();if(searching){SDL_StopTextInput();searching=false;}power=true;powerConfirm=false;selected=0;dirty=true;}
string account()const{
 auto path=activeProfile=="default"?configBase().parent_path()/"retroarch/retroarch.cfg":profileBase()/"retroarch.cfg";
 std::ifstream f(path);string l;
 while(std::getline(f,l))if(l.rfind("cheevos_username",0)==0){auto a=l.find('"'),b=l.rfind('"');if(a!=string::npos&&b>a)return l.substr(a+1,b-a-1);}
 return "";
}
void editProfile(){
 if(dashIndex>=0&&dashIndex<int(profiles.size()))openNative("profile-edit:"+profiles[dashIndex].id,"Editar perfil");
 else openNative(playerSelection>0?"profile-new:"+std::to_string(playerSelection):"profile-new","Novo perfil");
}
void dashActivate(){
 status.clear();
 if(screen==6){activateApp();}
 else if(screen==7){activateNative();}
 else if(screen==8){activateAvatar();}
 else if(screen==0){
  if(dashIndex==0)openLibrary(-1,0);
  else if(dashIndex==1){beginTileMotion();screen=2;dashIndex=0;if(!scanTask.valid())scanLibrary();}
  else if(dashIndex==2){beginTileMotion();screen=4;dashIndex=0;}
  else if(dashIndex==3)showProfiles();
  else if(dashIndex==4)start({"retrolinux-app","files",root.parent_path().string()});
  else if(dashIndex==5){openLibrary(-1,0);libSort=1;filterLibrary();}
  else {Entry e;if(lastEntry(e))start({"retrolinux-emulators","--launch",systems[e.console].folder,e.file.string()});else openLibrary(-1,0);}
 }else if(screen==1){
  auto t=settingTiles();if(dashIndex>=int(t.size()))return;auto cmd=t[dashIndex].command;
  if(cmd=="energy")openPower();else openNative(cmd,t[dashIndex].label);
 }else if(screen==2)openLibrary(dashIndex,2);
 else if(screen==3){
  if(searching){SDL_StopTextInput();searching=false;}
  else if(toolbar==0){beginMicro();keyboardIndex=0;keyboardAxis=0;keyboardShift=false;searching=true;keyboardLatched=usingPad;SDL_StartTextInput();}
  else if(toolbar==1){libFilter=(libFilter+2)%(consoleCount+1)-1;filterLibrary();}
  else if(toolbar==2){libSort=(libSort+1)%3;filterLibrary(true);}
  else if(toolbar==3){favoritesOnly=!favoritesOnly;filterLibrary(true);}
  else if(!visible.empty()){auto&e=visible[dashIndex];start({"retrolinux-emulators","--launch",systems[e.console].folder,e.file.string()});}
 }else if(screen==4){
  if(dashIndex==0)openNative("retrolinux-achievements","RetroAchievements");else openNative("ra-games:"+activeProfile,"Meus jogos e conquistas");
 }else if(screen==5){
  if(dashIndex==int(profiles.size()))openNative(playerSelection>0?"profile-new:"+std::to_string(playerSelection):"profile-new","Novo perfil");
  else if(playerSelection>0){std::error_code guestError;if(fs::is_regular_file(configBase()/"profiles"/profiles[dashIndex].id/"temporary-guest",guestError)){notify("Use a opção Visitante no novo perfil");return;}for(int i=0;i<4;i++)if(i!=playerSelection&&playerSlots[i].profile==profiles[dashIndex].id){notify("Perfil já está em uso por outro jogador");return;}playerSlots[playerSelection].profile=profiles[dashIndex].id;string associations=activeProfile+"\n";for(int i=1;i<4;i++)associations+=playerSlots[i].profile+"\n";writeLocal(configBase()/"player-profiles",associations);notify("Perfil associado ao P"+std::to_string(playerSelection+1));beginMotion(-1);playerSelection=-1;screen=0;dashIndex=0;profileOverlay=false;}
  else if(writeLocal(configBase()/"active-profile",profiles[dashIndex].id+"\n")){loadProfile();for(int i=1;i<4;i++)if(playerSlots[i].profile==activeProfile)playerSlots[i].profile.clear();string associations=activeProfile+"\n";for(int i=1;i<4;i++)associations+=playerSlots[i].profile+"\n";writeLocal(configBase()/"player-profiles",associations);beginMotion(-1);playerSlots[0].profile=activeProfile;playerSelection=-1;screen=0;dashIndex=0;profileOverlay=false;}
  else status="Não foi possível trocar de perfil.";
 }
 dirty=true;
}
bool dashEvent(const SDL_Event& e){
 if(screen==3&&libraryScrollDragging&&(e.type==SDL_MOUSEMOTION||e.type==SDL_MOUSEBUTTONUP)){
  int x=e.type==SDL_MOUSEMOTION?e.motion.x:e.button.x,y=e.type==SDL_MOUSEMOTION?e.motion.y:e.button.y,ww,hh;SDL_GetWindowSize(w,&ww,&hh);
  if(logicalPoint(ww,hh,x,y))scrollLibraryAt(y);if(e.type==SDL_MOUSEBUTTONUP)libraryScrollDragging=false;return true;
 }
 if(nativeInput(e))return true;
 if(screen==7&&nativeChoosing){
  if(e.type==SDL_KEYDOWN){auto k=e.key.keysym.sym;if(k==SDLK_UP||k==SDLK_DOWN)nativeMove(0,k==SDLK_UP?-1:1);else if(k==SDLK_RETURN||k==SDLK_KP_ENTER)confirmNativeChoice();else if(k==SDLK_ESCAPE)closeNativeChoice();return true;}
  if(e.type==SDL_CONTROLLERBUTTONDOWN){auto k=e.cbutton.button;if(k==SDL_CONTROLLER_BUTTON_DPAD_UP||k==SDL_CONTROLLER_BUTTON_DPAD_DOWN)nativeMove(0,k==SDL_CONTROLLER_BUTTON_DPAD_UP?-1:1);else if(k==SDL_CONTROLLER_BUTTON_A)confirmNativeChoice();else if(k==SDL_CONTROLLER_BUTTON_B)closeNativeChoice();return true;}
 }
 if(e.type==SDL_TEXTINPUT&&searching){if(query.size()<192){query+=e.text.text;filterLibrary();}return true;}
 if(e.type==SDL_KEYDOWN){
  auto key=e.key.keysym.sym;
  if(searching){
   if(key==SDLK_RETURN||key==SDLK_KP_ENTER||key==SDLK_ESCAPE){SDL_StopTextInput();searching=false;dirty=true;}
   else if(key==SDLK_BACKSPACE&&!query.empty()){size_t pos=query.size()-1;while(pos>0&&(static_cast<unsigned char>(query[pos])&0xc0)==0x80)--pos;query.erase(pos);filterLibrary();}
   return true;
  }
  if(e.key.repeat&&(key==SDLK_q||key==SDLK_e||key==SDLK_PAGEUP||key==SDLK_PAGEDOWN||key==SDLK_TAB||key==SDLK_F7||key==SDLK_F8||key==SDLK_F10||key==SDLK_f))return true;
  switch(key){case SDLK_F5:if(screen==7){if(!nativeTask.valid())requestNative();return true;}break;case SDLK_q:case SDLK_PAGEUP:dashTab(-1);return true;case SDLK_e:case SDLK_PAGEDOWN:dashTab(1);return true;case SDLK_TAB:dashTab((e.key.keysym.mod&KMOD_SHIFT)?-1:1);return true;case SDLK_f:if(screen==8)saveAvatar();else if(screen==5)editProfile();else if(screen==6)editApp();else dashFavorite();return true;case SDLK_F7:if(screen==5)openStats();else if(screen==3&&toolbar<0&&!visible.empty())openNative("game:"+visible[dashIndex].key,"Opções do jogo");else if(screen==6)editApp();return true;case SDLK_F8:showProfiles();return true;case SDLK_F10:openPower();return true;default:break;}
 }
 if(e.type==SDL_CONTROLLERBUTTONDOWN){
  switch(e.cbutton.button){
   case SDL_CONTROLLER_BUTTON_LEFTSHOULDER:dashTab(-1);return true;
   case SDL_CONTROLLER_BUTTON_RIGHTSHOULDER:dashTab(1);return true;
   case SDL_CONTROLLER_BUTTON_Y:if(screen==6){editApp();return true;}if(screen==5){openStats();return true;}if(screen==3&&toolbar<0&&!visible.empty()){openNative("game:"+visible[dashIndex].key,"Opções do jogo");return true;}break;
   case SDL_CONTROLLER_BUTTON_X:if(screen==8)saveAvatar();else if(screen==5)editProfile();else if(screen==6)editApp();else dashFavorite();return true;
   case SDL_CONTROLLER_BUTTON_START:comboStart=true;if(comboSelect){comboUsed=true;showProfiles();}return true;
   case SDL_CONTROLLER_BUTTON_BACK:comboSelect=true;if(comboStart){comboUsed=true;showProfiles();}return true;
   default:break;
  }
 }
 if(e.type==SDL_CONTROLLERBUTTONUP){
  if(e.cbutton.button==SDL_CONTROLLER_BUTTON_START){if(comboStart&&!comboUsed)openPower();comboStart=false;if(!comboSelect)comboUsed=false;return true;}
  if(e.cbutton.button==SDL_CONTROLLER_BUTTON_BACK){comboSelect=false;if(!comboStart)comboUsed=false;return true;}
 }
 if(e.type==SDL_MOUSEMOTION&&!nativeEditing&&!appEditing&&!searching&&!avatarChoosing){
  int x=e.motion.x,y=e.motion.y,ww,hh;SDL_GetWindowSize(w,&ww,&hh);
  if(!logicalPoint(ww,hh,x,y)){if(pageArrowHover){pageArrowHover=0;dirty=true;}return true;}
  int arrow=pageArrowAt(x,y);if(pageArrowHover!=arrow){pageArrowHover=arrow;dirty=true;}if(arrow)return true;
  int before=dashIndex,oldToolbar=toolbar,oldOption=nativeOption;
  auto hit=[&](int i,SDL_Rect q){if(contains(q,x,y))dashIndex=i;};
  if(screen==0){for(int i=0;i<6;i++)hit(i,mainTile(i));hit(6,heroRect());}
  else if(screen==1){auto ts=settingTiles();for(int i=0;i<int(ts.size());i++)hit(i,ts[i].rect);}
  else if(screen==2){for(int i=0;i<consoleCount;i++)hit(i,consoleTile(i));}
  else if(screen==3){for(int i=0;i<4;i++)if(contains(toolbarTile(i),x,y))toolbar=i;for(int i=0;i<(libMode?10:7)&&libOffset+i<int(visible.size());i++)if(contains(libMode?artTile(i):libraryRow(i),x,y)){toolbar=-1;dashIndex=libOffset+i;}}
  else if(screen==4){for(int i=0;i<2;i++)hit(i,achievementAction(i));}
  else if(screen==5){
   int hover=-1;for(int i=0;i<4;i++)if((dashIndex<int(profiles.size())||i==3)&&contains(profileAction(i),x,y))hover=i;
   if(hover!=profileActionHover){profileActionHover=hover;dirty=true;}
   // Hover does not switch the selected profile; a click selects it.
  }
  else if(screen==6){for(int i=0;i<int(appEntries.size());i++)hit(i,appTile(i));}
  else if(screen==7){if(nativeChoosing){for(int i=0;i<6&&nativeOptionOffset+i<int(nativeOptions.size());i++)if(contains(nativeOptionRect(i),x,y))nativeOption=nativeOptionOffset+i;}else for(int i=0;i<8&&nativeOffset+i<int(nativeRows.size());i++)hit(nativeOffset+i,nativeRow(i));}
  else if(screen==8){for(int i=0;i<64;i++)hit(i,avatarOptionRect(i));}
  if(before!=dashIndex||oldToolbar!=toolbar||oldOption!=nativeOption)dirty=true;
  return true;
 }
 if(e.type==SDL_MOUSEBUTTONDOWN&&e.button.button==SDL_BUTTON_RIGHT&&!nativeEditing&&!appEditing&&!searching){
  int x=e.button.x,y=e.button.y,ww,hh;SDL_GetWindowSize(w,&ww,&hh);if(!logicalPoint(ww,hh,x,y))return true;
  if(screen==6){for(int i=0;i<int(appEntries.size());i++)if(contains(appTile(i),x,y)){dashIndex=i;editApp();return true;}}
  if(screen==3){for(int i=0;i<(libMode?10:7)&&libOffset+i<int(visible.size());i++)if(contains(libMode?artTile(i):libraryRow(i),x,y)){toolbar=-1;dashIndex=libOffset+i;openNative("game:"+visible[dashIndex].key,"Opções do jogo");return true;}}
 }
 if(e.type==SDL_MOUSEBUTTONDOWN&&e.button.button==SDL_BUTTON_LEFT){
  int x=e.button.x,y=e.button.y,wid,hei;SDL_GetWindowSize(w,&wid,&hei);if(!logicalPoint(wid,hei,x,y))return true;
  if(int arrow=pageArrowAt(x,y)){dashTab(arrow);return true;}
  if(screen!=8&&!(screen==7&&nativeChoosing)&&contains({1085,8,187,56},x,y)){
   int slot=pads.empty()?0:std::clamp((x-1087)/44,0,3);
   showProfiles();if(screen==5){playerSelection=slot;if(slot>0&&playerSlots[slot].profile.empty())dashIndex=int(profiles.size());for(int j=0;j<int(profiles.size());j++)if(profiles[j].id==playerSlots[slot].profile){dashIndex=j;break;}}return true;}
  if(screen<=1||screen==6){for(int i=0;i<3;i++){if(contains({409+i*154,10,154,62},x,y)){int dest=i==0?0:i==1?6:1;if(dest!=screen){beginMotion(i>(screen==0?0:screen==6?1:2)?1:-1);screen=dest;dashIndex=0;if(screen==6)loadApps();dirty=true;}return true;}}}
  if(screen==6){for(int i=0;i<int(appEntries.size());i++)if(contains(appTile(i),x,y)){dashIndex=i;dashActivate();return true;}}
  if(screen==7){if(nativeClick(x,y))return true;for(int i=0;i<8&&nativeOffset+i<int(nativeRows.size());i++)if(contains(nativeRow(i),x,y)){dashIndex=nativeOffset+i;dashActivate();return true;}}
  if(screen==8){
   for(int i=0;i<64;i++)if(contains(avatarOptionRect(i),x,y)){dashIndex=i;playTone(0);dirty=true;return true;}
   if(contains({835,554,320,50},x,y)){saveAvatar();return true;}
  }
  if(screen==0){for(int i=0;i<6;i++)if(contains(mainTile(i),x,y)){dashIndex=i;playTone(1);dashActivate();return true;}if(contains(heroRect(),x,y)){Entry e;if(lastEntry(e)){auto a=slides(e);auto q=heroRect();for(int i=0;i<int(a.size());i++){int cx=q.x+q.w-26-(int(a.size())-1-i)*20;if(contains({cx-10,q.y+q.h-36,20,24},x,y)){slide=i;slideTime=std::chrono::steady_clock::now();dirty=true;return true;}}}dashIndex=6;playTone(1);dashActivate();return true;}}
  if(screen==1){auto t=settingTiles();for(int i=0;i<int(t.size());i++)if(contains(t[i].rect,x,y)){dashIndex=i;playTone(1);dashActivate();return true;}}
  if(screen==2){for(int i=0;i<consoleCount;i++)if(contains(consoleTile(i),x,y)){dashIndex=i;playTone(1);dashActivate();return true;}}
  if(screen==3){
   if(int(visible.size())>(libMode?10:7)&&contains(libraryScrollTrack(),x,y)){libraryScrollDragging=true;scrollLibraryAt(y);return true;}
   if(contains(listToggle(0),x,y)){dashTab(-1);return true;}if(contains(listToggle(1),x,y)){dashTab(1);return true;}
   for(int i=0;i<4;i++)if(contains(toolbarTile(i),x,y)){toolbar=i;playTone(1);dashActivate();return true;}
   if(searching){searching=false;SDL_StopTextInput();}
   for(int i=0;i<(libMode?10:7)&&libOffset+i<int(visible.size());i++)if(contains(libMode?artTile(i):libraryRow(i),x,y)){int n=libOffset+i;bool same=toolbar<0&&dashIndex==n;toolbar=-1;dashIndex=n;dirty=true;playTone(same?1:0);if(same)dashActivate();return true;}
   if(!libMode&&contains({1073,561,111,48},x,y)){toolbar=-1;dashActivate();}
  }
  if(screen==4){for(int i=0;i<2;i++)if(contains(achievementAction(i),x,y)){dashIndex=i;playTone(1);dashActivate();return true;}}
  if(screen==5){
   if(dashIndex<int(profiles.size())){
    if(contains(profileAction(0),x,y)){editProfile();return true;}
    if(contains(profileAction(1),x,y)){openAvatar();return true;}
    if(contains(profileAction(2),x,y)){openStats();return true;}
   }
   if(contains(profileAction(3),x,y)){dashActivate();return true;}
   int startIndex=(dashIndex/4)*4;for(int i=startIndex;i<std::min(startIndex+4,int(profiles.size())+1);i++)if(contains(profileTile(i-startIndex),x,y)){
    dashIndex=i;playTone(0);dirty=true;
    if(i==int(profiles.size()))dashActivate();
    return true;
   }
  }
  if(contains(screen==3?SDL_Rect{830,655,107,65}:SDL_Rect{1170,655,110,65},x,y)){playTone(2);dashBack();}
  return true;
 }
 if(screen==8&&e.type==SDL_MOUSEWHEEL&&!avatarChoosing){avatarMove(0,e.wheel.y>0?-1:1);return true;}
 if(screen==7&&e.type==SDL_MOUSEWHEEL){nativeMove(0,e.wheel.y>0?-1:1);return true;}
 if(screen==3&&e.type==SDL_MOUSEWHEEL){toolbar=-1;dashIndex+=(e.wheel.y>0?-1:1)*(libMode?5:1);libEnsure();dirty=true;return true;}
 return false;
}
void header(){
 if(wizardPage()){
  brand(60,19,48);txt(r,logoFont.p,"RetroLinux",116,28,hzText);
  centerText(nav.p,"Configuração inicial",{350,15,620,53},hzText);return;
 }
 if(clockLabel.empty())updateClock();
 centerText(small.p,clockLabel,{928,16,76,45},hzText);
 if(batteryVisible){int level=std::max(0,notebookBattery);SDL_Rect b{818,30,39,20};outline(r,b,hzMuted);fill(r,{857,35,4,10},hzMuted);if(level)fill(r,{821,33,33*level/100,14},level<20?SDL_Color{194,71,48,255}:rlGreen);txt(r,small.p,std::to_string(level)+"%",867,31,hzText,54);}

 brand(60,19,48);txt(r,logoFont.p,"Retro",116,28,hzText);int wid=0,hei=0;TTF_SizeUTF8(logoFont.p,"Retro",&wid,&hei);
 txt(r,logoFont.p,"Linux",116+wid,28,rlGreen);int linuxWidth=0;TTF_SizeUTF8(logoFont.p,"Linux",&linuxWidth,&hei);txt(r,small.p,"R13.6",123+wid+linuxWidth,33,hzText);
 if(screen<=1||screen==6){const char* tabs[]={"Início","Apps","Configurações"};for(int i=0;i<3;i++)centerText(nav.p,tabs[i],{409+i*154,16,154,45},hzText);int i=screen==0?0:screen==6?1:2;fill(r,{429+i*154,65,114,6},hzLime);}
 else{const char* title[]={"","","Emuladores","Biblioteca de jogos","Conquistas","Perfis","Apps","Configurações","Escolher emblema","Estatísticas"};centerText(nav.p,screen==5&&playerSelection>=0?"Selecionar perfil • P"+std::to_string(playerSelection+1):(screen==7&&nativePage=="first-run")?"Configuração inicial":(screen==7&&(nativePage.rfind("ra-",0)==0||nativePage.rfind("ra:",0)==0||nativePage=="retrolinux-achievements"))?"Conquistas":title[screen],{350,15,620,53},hzText);}
 if(!pads.empty())playerHeader();else{fill(r,{1087,10,180,52},hzPanel);avatar(activeProfile,1093,16,40);profileText(nav.p,profileName(),{1140,27,118,32},hzText,{1087,10,180,52});}
}
void footer(){
 drawPageArrows();
 fill(r,{0,653,1280,67},{224,227,235,255});txt(r,small.p,usingPad?"← ↑ ↓ →   Navegar":"Setas • Enter • Esc",44,677,hzText);
 auto button=[&](int x,const string& k,const string& label){circle(r,x+13,688,12,hzLime);centerText(small.p,k,{x+1,676,24,24},rlDark);txt(r,small.p,label,x+31,678,hzText);};
 if(screen<=1||screen==6){txt(r,small.p,screen==6?"Q/E • PgUp/PgDn • F: Gerenciar app":"Q/E • PgUp/PgDn • Alternar página",355,679,hzMuted);button(1030,"A","Selecionar");button(1174,"B","Voltar");}
 else if(screen==3){button(740,"A","Jogar");button(840,"B","Voltar");txt(r,small.p,"Y / F7: Opções",945,678,hzText);button(1172,"X","Favorito");}
 else if(screen==8){txt(r,small.p,"F / X: Salvar emblema",420,679,hzMuted);button(1030,"A","Salvar");button(1174,"B","Voltar");}
 else if(screen==5){txt(r,small.p,"X / F: Editar • Y / F7: Estatísticas",420,679,hzMuted);button(1030,"A","Usar perfil");button(1174,"B","Voltar");}
 else if(screen==9){button(1174,"B","Voltar");}
 else{button(1030,"A","Selecionar");button(1174,"B","Voltar");}
}
void dashDraw(){
 marqueeHits.clear();marqueeSeen=false;
 hzBackground(r);header();
 if(screen==6)drawApps();
 else if(screen==7)drawNative();
 else if(screen==8)drawAvatarEditor();
 else if(screen==9)drawStatsDetails();
 else if(screen==0){
  const char* labels[]={"Jogos","Emuladores","Conquistas","Perfis","Arquivos","Recentes"};
  const char* symbols[]={"game","arcade","trophy","people","folder","resume"};
  for(int i=0;i<6;i++)iconTile(mainTile(i),labels[i],symbols[i],dashIndex==i,i>=4);
  auto q=heroRect();fill(r,q,rlDark);
  Entry e;
  if(lastEntry(e)){
   auto imgs=slides(e);if(imgs!=heroSlides){heroSlides=imgs;slide=0;slideTime=std::chrono::steady_clock::now();}
   if(!imgs.empty()){slide%=int(imgs.size());if(!drawPicture(imgs[slide],q,true))icon(r,"game",q.x+q.w/2-65,q.y+80,130,rlWhite,rlDark);}
   else icon(r,"game",q.x+q.w/2-65,q.y+80,130,rlWhite,rlDark);
   if(fadeStart&&!fadeImage.empty()){auto p=pictures.find(fadeImage.string());if(p!=pictures.end()&&p->second.texture){auto t=p->second.texture;auto alpha=Uint8(255*(1-std::min(1.0,double(millis()-fadeStart)/400.0)));SDL_SetTextureBlendMode(t,SDL_BLENDMODE_BLEND);SDL_SetTextureAlphaMod(t,alpha);drawPicture(fadeImage,q,true);SDL_SetTextureAlphaMod(t,255);}}
   SDL_SetRenderDrawBlendMode(r,SDL_BLENDMODE_BLEND);fill(r,{q.x,q.y+q.h-60,q.w,60},{12,25,27,210});SDL_SetRenderDrawBlendMode(r,SDL_BLENDMODE_NONE);
   txt(r,medium.p,"Último jogo • "+e.file.stem().string(),q.x+22,q.y+q.h-44,rlWhite,q.w-137);
   for(int i=0;i<int(imgs.size());i++){int cx=q.x+q.w-26-(int(imgs.size())-1-i)*20;if(i==slide)circle(r,cx,q.y+q.h-25,5,hzLime);else ring(r,cx,q.y+q.h-25,5,2,rlWhite,rlDark);}
  }else{
   icon(r,"game",q.x+q.w/2-60,q.y+70,120,rlWhite,rlDark);
   centerText(titleFont.p,"Sua próxima aventura",{q.x+12,q.y+210,q.w-24,60},rlWhite);
   centerText(small.p,"Selecione Jogos para explorar sua biblioteca.",{q.x+20,q.y+272,q.w-40,30},rlWhite);
  }
  if(dashIndex==6)outline(r,q,hzLime);
 }else if(screen==1){
  auto t=settingTiles();const char* symbols[]={"chip","monitor","wifi","controller","arcade","image","diag","install","power"};
  for(int i=0;i<int(t.size());i++)iconTile(t[i].rect,t[i].label,symbols[i],dashIndex==i);
 }else if(screen==2){
  for(int i=0;i<consoleCount;i++){auto q=consoleTile(i);auto col=i==dashIndex?hzLime:rlGreen;fill(r,q,col);
   const char* glyphs[]={"nes","mega","snes","ps1","sms","n64","saturn","ps1","game","game"};
   int n=q.h>=250?116:90;icon(r,glyphs[i],q.x+(q.w-n)/2,q.y+18,n,rlWhite,col);
   centerText(labelFont.p,systems[i].name,{q.x+4,q.y+q.h-84,q.w-8,35},rlWhite);
   int count=std::count_if(library.begin(),library.end(),[&](auto&e){return e.console==i;});
   centerText(small.p,std::to_string(count)+(count==1?" jogo":" jogos"),{q.x+4,q.y+q.h-42,q.w-8,25},rlWhite);}
 }else if(screen==3){
  icon(r,"game",92,105,40,rlGreen,hzBg);txt(r,compactFont.p,libFilter<0?"Todos os jogos":systems[libFilter].name,141,113,rlGreen,175);
  tile(listToggle(0),"Lista",libMode==0,rlGreen);tile(listToggle(1),"Capas",libMode==1,rlGreen);
  const char* sortNames[]={"Nome","Recentes","Mais jogados"};
  string labels[]={query.empty()?"Buscar jogo...":query+(searching?" |":""),libFilter<0?"Todos os consoles":systems[libFilter].name,sortNames[libSort],favoritesOnly?"Só fav.":"Favoritos"};
  for(int i=0;i<4;i++){auto q=toolbarTile(i);fill(r,q,toolbar==i?hzLime:hzBg);outline(r,q,hzEdge);centerText(small.p,labels[i],q,hzText);}
  if(visible.empty())txt(r,medium.p,scanTask.valid()?"Indexando jogos...":"Nenhum jogo encontrado. Confira a pasta Jogos ou os filtros.",90,230,hzText,1100);
  else if(!libMode){
   for(int i=libOffset;i<std::min(libOffset+7,int(visible.size()));i++){
    auto q=libraryRow(i-libOffset);auto&e=visible[i];bool cur=i==dashIndex&&toolbar<0;
    auto bg=cur?hzLime:rlGreen;fill(r,q,bg);icon(r,"game",q.x+14,q.y+10,36,rlWhite,bg);
    profileText(compactFont.p,(favorites.count(e.key)?"* ":"")+e.file.stem().string(),{q.x+65,q.y+17,q.w-160,34},rlWhite,q,false,cur);txt(r,small.p,e.console==4?"SMS":systems[e.console].folder,q.x+q.w-94,q.y+19,rlWhite,86);
   }
   auto&e=visible[dashIndex];auto rec=record(e);SDL_Rect artArea{636,174,555,344};
   fill(r,artArea,rlDark);
   auto p=art(e,"Artes");if(p.empty())p=art(e,"Capas");
   if(!drawPicture(p,artArea,true))icon(r,"game",848,255,130,rlWhite,rlDark);
   fill(r,{636,524,555,90},rlGreen);profileText(titleFont.p,e.file.stem().string(),{650,530,520,44},rlWhite,{650,530,520,44});
   string info=systems[e.console].name+" • "+std::to_string(rec.count)+" partidas • "+std::to_string(rec.seconds/60)+" min";
   std::error_code ec;if(!rec.state.empty()&&fs::is_regular_file(rec.state,ec))info+=" • Estado salvo";
   txt(r,small.p,info,650,576,rlWhite,410);tile({1073,561,111,48},"Jogar",true);
  }else{
   for(int i=libOffset;i<std::min(libOffset+10,int(visible.size()));i++){
    auto q=artTile(i-libOffset);auto&e=visible[i];fill(r,q,rlGreen);
    SDL_Rect im{q.x,q.y,q.w,q.h-45};auto p=art(e,"Capas");if(p.empty())p=art(e,"Artes");
    if(!drawPicture(p,im,true)){fill(r,im,rlDark);icon(r,"game",q.x+q.w/2-38,q.y+35,76,rlWhite,rlDark);}
    profileText(compactFont.p,e.file.stem().string(),{q.x+5,q.y+q.h-43,q.w-10,41},rlWhite,q,true,i==dashIndex&&toolbar<0);
    if(i==dashIndex&&toolbar<0)outline(r,q,hzLime);
   }
  }
  if(int(visible.size())>(libMode?10:7)){int step=libMode?5:1,shown=libMode?2:7,count=(int(visible.size())+step-1)/step;auto q=libraryScrollTrack();fill(r,q,hzEdge);fill(r,scrollThumb(q,count,shown,libOffset/step),rlGreen);}
 }else if(screen==4){
  icon(r,"trophy",96,91,42,rlGreen,hzBg);txt(r,titleFont.p,"Conquistas",148,94,rlGreen);
  auto user=account();fill(r,{94,154,560,470},rlGreen);fill(r,{666,154,525,470},rlGreen);
  avatar(activeProfile,134,190,128);profileText(titleFont.p,profileName(),{286,214,350,44},rlWhite,{286,208,350,48});
  txt(r,medium.p,user.empty()?"Conta não vinculada":"Conta: "+user,286,264,rlWhite,346);
  icon(r,"trophy",278,335,124,rlWhite,rlGreen);
  auto& ra=profileStats(activeProfile);if(ra.raAvailable)centerText(medium.p,std::to_string(ra.hard)+" pts HC  •  "+std::to_string(ra.soft)+" pts SC",{110,468,528,40},rlWhite);
  centerText(medium.p,"RetroAchievements",{110,515,528,60},rlWhite);
  txt(r,titleFont.p,"Minhas conquistas",690,180,rlWhite,480);
  txt(r,medium.p,user.empty()?"Vincule sua conta para começar.":"Consultar conquistas da sua conta.",690,244,rlWhite,487);
  txt(r,small.p,"As conquistas são registradas pelo RetroArch.",690,295,rlWhite,487);
  txt(r,small.p,"Progresso e emblemas sincronizados por perfil.",690,330,rlWhite,487);
  tile(achievementAction(0),"Configurar conta",dashIndex==0,{45,103,0,255});tile(achievementAction(1),"Ver conquistas",dashIndex==1,{45,103,0,255});
 }else if(screen==5){
  icon(r,"people",96,87,42,rlGreen,hzBg);txt(r,titleFont.p,"Perfis",148,91,rlGreen);
  int begin=(dashIndex/4)*4;
  for(int i=begin;i<std::min(begin+4,int(profiles.size())+1);i++){
   auto q=profileTile(i-begin);bool chosen=i==dashIndex;bool create=i==int(profiles.size());
   auto col=chosen?hzLime:rlGreen;fill(r,q,col);
   string name=create?"Novo perfil":profiles[i].name;
   if(create)icon(r,"plus",q.x+(q.w-76)/2,q.y+31,76,rlWhite,col);
   else avatar(profiles[i].id,q.x+(q.w-104)/2,q.y+18,104);
   profileText(medium.p,name,{q.x+12,q.y+132,q.w-24,39},rlWhite,q,true);
   if(!create&&profiles[i].id==activeProfile)centerText(small.p,"Perfil ativo",{q.x+12,q.y+174,q.w-24,26},rlWhite);
   if(chosen)outline(r,q,rlWhite);
  }
  const auto& id=dashIndex<int(profiles.size())?profiles[dashIndex].id:activeProfile;
  string name=dashIndex<int(profiles.size())?profiles[dashIndex].name:"Novo perfil";
  drawProfileStats(id,name);
 }
 if(!marqueeSeen){marqueeKey.clear();marqueeDistance=marqueeLast=0;}
 footer();if(!status.empty())txt(r,small.p,status,94,631,{153,54,24,255},1100);
}

#include "r113.hpp"
