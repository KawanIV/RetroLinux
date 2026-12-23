// Native R11.3 screens: all use the same SDL renderer, focus and navigation.
struct NativeRow{string key,label,value,description,kind;};
std::vector<NativeRow> nativeRows;
std::future<string> nativeTask;
string nativePage,nativeTitle,nativeText,nativeKey;
int nativeOrigin=1,nativeOriginIndex=0,nativeOffset=0;
bool nativeEditing=false,nativeSecret=false;
static string nativeRun(string page,string key,string value){
 int out[2],in[2];if(pipe(out)!=0)return "";if(pipe(in)!=0){close(out[0]);close(out[1]);return "";}
 posix_spawn_file_actions_t a;posix_spawn_file_actions_init(&a);
 posix_spawn_file_actions_adddup2(&a,out[1],1);posix_spawn_file_actions_adddup2(&a,in[0],0);
 for(int f:{out[0],out[1],in[0],in[1]})posix_spawn_file_actions_addclose(&a,f);
 string path="retrolinux-native",mode=key.empty()?"list":"act";
 char* args[]={path.data(),mode.data(),page.data(),key.data(),nullptr};pid_t pid;
 int err=posix_spawnp(&pid,path.c_str(),&a,nullptr,args,environ);posix_spawn_file_actions_destroy(&a);close(out[1]);close(in[0]);
 if(err){close(out[0]);close(in[1]);return "";}
 if(!value.empty())(void)write(in[1],value.data(),value.size());close(in[1]);
 char buf[4096];string result;ssize_t n;while((n=read(out[0],buf,sizeof(buf)))>0)if(result.size()<65536)result.append(buf,n);
 close(out[0]);int st;waitpid(pid,&st,0);return result;
}
void requestNative(string key="",string val=""){
 if(nativeTask.valid())return;
 auto page=nativePage;nativeTask=std::async(std::launch::async,[page,key,val]{return nativeRun(page,key,val);});dirty=true;
}
void pollNative(){
 if(!nativeTask.valid()||nativeTask.wait_for(std::chrono::milliseconds(0))!=std::future_status::ready)return;
 auto result=nativeTask.get();nativeRows.clear();std::istringstream f(result);string l;
 while(std::getline(f,l)){std::istringstream r(l);NativeRow x;std::getline(r,x.key,'\t');std::getline(r,x.label,'\t');std::getline(r,x.value,'\t');std::getline(r,x.description,'\t');std::getline(r,x.kind,'\t');if(!x.label.empty())nativeRows.push_back(x);}
 if(nativeRows.empty())nativeRows.push_back({"","Serviço indisponível","","Não foi possível consultar o sistema.",""});
 if(screen!=7)return;dashIndex=std::clamp(dashIndex,0,int(nativeRows.size())-1);nativeOffset=std::clamp(nativeOffset,0,std::max(0,int(nativeRows.size())-8));if(nativePage=="retrolinux-personalizar"){loadUI();auto t=readLine(themeFile);if(t=="classic")theme=t;}dirty=true;
}
SDL_Rect nativeRow(int i)const{return {88,174+55*i,610,51};}
void openNative(const string& page,const string& title){
 if(nativeTask.valid()){status="Aguarde a operação anterior.";return;}
 beginTileMotion();nativeOrigin=screen;nativeOriginIndex=dashIndex;nativePage=page;nativeTitle=title;nativeRows.clear();screen=7;dashIndex=nativeOffset=0;nativeEditing=false;requestNative();
}
void nativeMove(int dx,int dy){
 if(nativeEditing||nativeTask.valid()||nativeRows.empty())return;
 if(dy){dashIndex=std::clamp(dashIndex+dy,0,int(nativeRows.size())-1);if(dashIndex<nativeOffset)nativeOffset=dashIndex;if(dashIndex>=nativeOffset+8)nativeOffset=dashIndex-7;}
 if(dx&&!nativeRows[dashIndex].key.empty()&&nativeRows[dashIndex].kind.empty()&&nativePage!="arandr")requestNative(nativeRows[dashIndex].key,dx<0?"left":"right");
}
void activateNative(){
 if(nativeTask.valid()||nativeRows.empty())return;
 auto x=nativeRows[dashIndex];if(x.key.empty())return;
 if(x.kind=="text"||x.kind=="secret"){nativeEditing=true;nativeSecret=x.kind=="secret";nativeText.clear();nativeKey=x.key;SDL_StartTextInput();}
 else if(x.kind=="launch"){
  if(x.key=="retroarch")start({"retrolinux-emulators","--menu"});
  else if(x.key=="bench")requestNative("bench");
  else if(x.key=="art")requestNative("art");
  else if(x.key=="install")start({"retrolinux-install-menu"});
 }else if(nativePage=="arandr"&&x.key.rfind("mode:",0)==0){requestNative(x.key);resolutionPending=millis()+15000;}
 else requestNative(x.key);
}
uint64_t resolutionPending=0;
bool nativeInput(const SDL_Event& e){
 if(screen==7&&resolutionPending&&millis()<resolutionPending&&e.type==SDL_KEYDOWN&&e.key.keysym.sym==SDLK_F2){requestNative("confirm");resolutionPending=0;return true;}
 if(!nativeEditing&&!appEditing)return false;
 string& v=appEditing?appText:nativeText;
 if(e.type==SDL_TEXTINPUT){if(v.size()<240)v+=e.text.text;dirty=true;return true;}
 if(e.type==SDL_KEYDOWN){auto k=e.key.keysym.sym;
  if(appEditing&&appEditIndex>=4&&appStage==0&&(k==SDLK_F2||k==SDLK_F5||k==SDLK_F8)){int n=appEditIndex;if(k==SDLK_F2){appEntries.erase(appEntries.begin()+n);saveApps();dashIndex=std::min(n,int(appEntries.size())-1);appEditing=false;SDL_StopTextInput();}else{int to=std::clamp(n+(k==SDLK_F5?-1:1),4,int(appEntries.size())-2);std::swap(appEntries[n],appEntries[to]);appEditIndex=dashIndex=to;saveApps();}dirty=true;return true;}
  if(k==SDLK_ESCAPE){nativeEditing=appEditing=false;SDL_StopTextInput();}
  else if(k==SDLK_BACKSPACE&&!v.empty()){auto n=v.size()-1;while(n>0&&(static_cast<unsigned char>(v[n])&0xc0)==0x80)n--;v.resize(n);}
  else if(k==SDLK_RETURN){if(appEditing)finishApp();else{nativeEditing=false;SDL_StopTextInput();requestNative(nativeKey,nativeText);nativeText.clear();}}
  dirty=true;return true;
 }return e.type==SDL_CONTROLLERBUTTONDOWN;
}
void drawNative(){
 txt(r,titleFont.p,nativeTitle,88,105,hzText,1100);
 fill(r,{712,174,480,437},hzPanel);
 if(nativeTask.valid())txt(r,small.p,"Consultando sistema…",100,185,hzMuted);
 if(nativeRows.empty())return;
 for(int i=0;i<8&&nativeOffset+i<int(nativeRows.size());i++){auto& x=nativeRows[nativeOffset+i];auto q=nativeRow(i);bool sel=dashIndex==nativeOffset+i;fill(r,q,sel?rlGreen:rlWhite);txt(r,small.p,x.label,q.x+16,q.y+15,sel?rlWhite:hzText,345);txt(r,small.p,x.value,q.x+370,q.y+15,sel?rlWhite:hzMuted,222);}
 auto& x=nativeRows[std::clamp(dashIndex,0,int(nativeRows.size())-1)];
 txt(r,medium.p,"Configuração atual",736,196,hzText,440);
 txt(r,compactFont.p,x.label,736,262,hzText,440);
 txt(r,medium.p,x.value,736,306,rlGreen,440);
 // Word-wrap descriptions in a bounded number of lines.
 std::istringstream words(x.description);string w,line;int y=380;
 while(words>>w){int a=0,b=0;string c=line.empty()?w:line+" "+w;TTF_SizeUTF8(small.p,c.c_str(),&a,&b);if(a>420&&!line.empty()){txt(r,small.p,line,736,y,hzMuted,430);y+=29;line=w;}else line=c;}if(!line.empty())txt(r,small.p,line,736,y,hzMuted,430);
 if(nativeEditing){fill(r,{735,502,430,80},rlWhite);txt(r,small.p,nativeSecret?string(nativeText.size(),'*'):nativeText+" |",749,517,hzText,400);txt(r,small.p,"Enter: salvar  •  Esc: cancelar",749,552,hzMuted,400);}
 if(resolutionPending&&millis()<resolutionPending)txt(r,small.p,"F2: manter resolução em até 15 segundos",735,568,rlGreen,450);
}
struct AppEntry{string name,url,icon,engine;};
std::vector<AppEntry> appEntries;
bool appEditing=false;int appStage=0,appEditIndex=-1;string appText,appName;
SDL_Rect appTile(int i)const{return {80+(i%4)*282,130+(i/4)*157,272,147};}
void loadApps(){
 appEntries={{"Jogos","catalog","game","webkit"},{"Navegador","home","globe","webkit"},{"YouTube","https://www.youtube.com","globe","firefox"},{"Netflix","https://www.netflix.com","globe","firefox"}};
 std::ifstream f(configBase()/"apps.tsv");string l;
 while(appEntries.size()<11&&std::getline(f,l)){auto n=l.find('\t');if(n!=string::npos)appEntries.push_back({decode(l.substr(0,n)),decode(l.substr(n+1)),"globe","webkit"});}
 appEntries.push_back({"Adicionar app","","plus",""});
}
void saveApps(){string data;for(size_t i=4;i+1<appEntries.size();i++)data+=encode(appEntries[i].name)+"\t"+encode(appEntries[i].url)+"\n";writeLocal(configBase()/"apps.tsv",data);}
void finishApp(){
 if(appStage==0){appName=appText;appText=appEditIndex>=4?appEntries[appEditIndex].url:"https://";appStage=1;return;}
 if(!appName.empty()&&(appText.rfind("https://",0)==0||appText.rfind("http://",0)==0)&&appEntries.size()<12){if(appEditIndex>=4)appEntries[appEditIndex]={appName,appText,"globe","webkit"};else appEntries.insert(appEntries.end()-1,{appName,appText,"globe","webkit"});saveApps();}
 appEditing=false;SDL_StopTextInput();appText.clear();
}
void editApp(){if(dashIndex<4||dashIndex>=int(appEntries.size())-1)return;appEditing=true;appEditIndex=dashIndex;appStage=0;appText=appEntries[dashIndex].name;SDL_StartTextInput();dirty=true;}
void activateApp(){
 if(appEntries.empty())loadApps();auto a=appEntries[std::clamp(dashIndex,0,int(appEntries.size())-1)];
 if(a.name=="Adicionar app"){appEditing=true;appEditIndex=-1;appStage=0;appText.clear();SDL_StartTextInput();}
 else start({"retrolinux-webapp",a.engine,a.url,a.name});
}
void drawApps(){
 if(appEntries.empty())loadApps();
 for(int i=0;i<int(appEntries.size());i++){auto& a=appEntries[i];iconTile(appTile(i),a.name,a.icon=="plus"?"install":a.icon,dashIndex==i,true);}
 if(appEditing){fill(r,{340,250,600,190},hzPanel);txt(r,medium.p,appStage?"Endereço do site":"Nome do aplicativo",365,270,hzText);fill(r,{365,335,550,54},rlWhite);txt(r,medium.p,appText+" |",380,346,hzText,521);txt(r,small.p,"Enter: continuar  •  Esc: cancelar",365,406,hzMuted);if(appEditIndex>=4&&appStage==0)txt(r,small.p,"F2: excluir   F5 / F8: mover",365,430,hzMuted);}
}
// Smooth, original avatar silhouettes; independent from commercial avatar assets.
std::array<int,12> avEdit{};int avatarProfileIndex=0;string avatarEditingId;
SDL_Rect avatarRow(int i)const{return {88,138+i*40,585,37};}
static int avatarCount(int i){const int n[]={3,6,6,8,6,5,5,5,4,6,8,4};return n[i];}
void openAvatar(){beginTileMotion();avatarProfileIndex=dashIndex;avatarEditingId=profiles[dashIndex].id;std::ifstream f(configBase()/"profiles"/avatarEditingId/"avatar-v2");for(int i=0;i<12;i++){avEdit[i]=0;f>>avEdit[i];avEdit[i]=std::clamp(avEdit[i],0,avatarCount(i)-1);}screen=8;dashIndex=0;}
void avatarMove(int dx,int dy){dashIndex=std::clamp(dashIndex+dy,0,11);if(dx)avEdit[dashIndex]=(avEdit[dashIndex]+dx+avatarCount(dashIndex))%avatarCount(dashIndex);dirty=true;}
void saveAvatar(){string out;for(auto v:avEdit)out+=std::to_string(v)+" ";writeLocal(configBase()/"profiles"/avatarEditingId/"avatar-v2",out+"\n");clearAvatarTextures();screen=5;dashIndex=avatarProfileIndex;notify("Avatar salvo");}
void smoothAvatar(const std::array<int,12>& a,SDL_Rect q){
 auto col=[](uint32_t c){return SDL_Color{Uint8(c>>16),Uint8(c>>8),Uint8(c),255};};
 const uint32_t skins[]={0xf6d3b4,0xe8b18c,0xc8916d,0xad7151,0x805139,0x56372f};
 const uint32_t hair[]={0x382b27,0x231f20,0x74503b,0xc08e50,0xac4f32,0xe2d5bc,0x65666c,0x294d5c};
 const uint32_t clothes[]={0x397b62,0x376c9e,0x884d7c,0xd79548,0x484b58,0xb34e4d,0x819a38,0x80b7bc};
 auto sk=col(skins[a[2]%6]),ha=col(hair[a[3]%8]),cl=col(clothes[a[10]%8]);
 int cx=q.x+q.w/2,cy=q.y+q.h*40/100;int unit=std::min(q.w,q.h);auto ell=[&](int x,int y,int rx,int ry,SDL_Color c){rx=std::max(1,rx*unit/300);ry=std::max(1,ry*unit/300);x=cx+x*unit/300;y=cy+y*unit/300;SDL_SetRenderDrawColor(r,c.r,c.g,c.b,c.a);for(int j=-ry;j<=ry;j++){int k=int(rx*std::sqrt(std::max(0.0,1.-double(j*j)/(ry*ry))));SDL_RenderDrawLine(r,x-k,y+j,x+k,y+j);}};
 ell(0,140,98,10,col(0xc3cbc9));ell(0,104,75+a[11]*5,54,cl);ell(0,77,25,28,shade(sk,90));
 if(a[0]==1||a[3]%3==2){ell(-42,8,28,68,ha);ell(42,8,28,68,ha);}
 int fw=53+a[1]*3;ell(-fw,7,11,17,sk);ell(fw,7,11,17,sk);ell(0,0,fw,67,sk);ell(-fw/2,9,10,6,shade(sk,96));ell(fw/2,9,10,6,shade(sk,96));
 if(a[3]!=7){ell(0,-52,fw+3,26,ha);ell(-fw+12,-35,18,30,ha);if(a[3]%2==0)ell(24,-39,31,15,ha);else ell(-12,-43,35,18,ha);}
 auto eye=col(0x30343a);int ey=-10+a[4]*2;
 for(int sign:{-1,1}){ell(sign*24,ey,11,7+a[4]%3,col(0xfaf7f1));ell(sign*24,ey,5,7,eye);ell(sign*23,ey-2,2,2,rlWhite);ell(sign*24,ey-16,12,2,ha);}
 ell(0,11,5+a[5],8,shade(sk,90));ell(0,31,13+a[6]*2,3+a[6]%3,col(0xa65d55));if(a[6]%2==0)ell(0,29,10+a[6],2,col(0xf9e4d6));if(a[7])ell(0,48,24+a[7]*3,13,ha);
 if(a[8]){for(int sign:{-1,1}){int x=cx+sign*24*unit/300;int y=cy+ey*unit/300;SDL_Rect g{x-17*unit/300,y-12*unit/300,34*unit/300,24*unit/300};outline(r,g,col(0x414950));}line(r,cx-7*unit/300,cy+ey*unit/300,cx+7*unit/300,cy+ey*unit/300,eye);}
 if(a[9])ell(0,107,12+a[9]*3,8,col(0xe0ded0));
}
void drawAvatarEditor(){
 const char* labels[]={"Apresentação","Formato do rosto","Tom de pele","Cabelo","Olhos","Nariz","Boca","Barba","Óculos","Acessório","Roupa","Corpo"};
 const char* genders[]={"Masculino","Feminino","Neutro"};
 for(int i=0;i<12;i++){auto q=avatarRow(i);bool f=dashIndex==i;fill(r,q,f?rlGreen:rlWhite);txt(r,small.p,labels[i],q.x+14,q.y+8,f?rlWhite:hzText,320);txt(r,small.p,i==0?genders[avEdit[i]]:"‹  Opção "+std::to_string(avEdit[i]+1)+" / "+std::to_string(avatarCount(i))+"  ›",q.x+360,q.y+8,f?rlWhite:hzMuted,214);}
 fill(r,{708,138,484,477},hzPanel);smoothAvatar(avEdit,{755,158,390,390});centerText(medium.p,"Seu avatar",{724,555,452,42},hzText);
}
