// Native R11.3 screens: all use the same SDL renderer, focus and navigation.
struct NativeRow{string key,label,value,description,kind;};
std::vector<NativeRow> nativeRows;
std::future<string> nativeTask;
string nativePage,nativeTitle,nativeText,nativeKey;
int nativeOrigin=1,nativeOriginIndex=0,nativeOffset=0;
bool nativeEditing=false,nativeSecret=false;bool nativeChoosing=false;string nativeChoiceKey;int nativeChoiceIndex=0;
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
 beginTileMotion();nativeOrigin=screen;nativeOriginIndex=dashIndex;nativePage=page;nativeTitle=title;nativeRows.clear();screen=7;dashIndex=nativeOffset=0;nativeEditing=false;nativeChoosing=false;requestNative();
}
void nativeMove(int dx,int dy){
 if(nativeEditing||nativeTask.valid()||nativeRows.empty())return;
 if(dy){dashIndex=std::clamp(dashIndex+dy,0,int(nativeRows.size())-1);if(dashIndex<nativeOffset)nativeOffset=dashIndex;if(dashIndex>=nativeOffset+8)nativeOffset=dashIndex-7;}
 (void)dx;
}
void activateNative(){
 if(nativeTask.valid()||nativeRows.empty())return;
 auto x=nativeRows[dashIndex];if(x.key.empty())return;
 if(x.kind=="choice"){nativeChoosing=true;nativeChoiceKey=x.key;nativeChoiceIndex=dashIndex;dashIndex=nativeOffset=0;requestNative("@choices:"+x.key);}
 else if(x.kind=="option"){nativeChoosing=false;dashIndex=nativeChoiceIndex;nativeOffset=std::max(0,dashIndex-7);requestNative(nativeChoiceKey,x.key.substr(7));}
 else if(x.kind=="text"||x.kind=="secret"){nativeEditing=true;nativeSecret=x.kind=="secret";nativeText.clear();nativeKey=x.key;SDL_StartTextInput();}
 else if(x.kind=="launch"){
  if(x.key=="retroarch")start({"retrolinux-emulators","--menu"});
  else if(x.key=="bench")requestNative("bench");
  else if(x.key=="art")requestNative("art");
  else if(x.key=="install")start({"retrolinux-install-menu"});
  else if(x.key=="browser-update")start({"retrolinux-maintenance","browser"});
  else if(x.key=="system-update")start({"retrolinux-maintenance","system"});
  else if(x.key=="steam-install")start({"retrolinux-maintenance","steam"});
 }else if(nativePage=="arandr"&&x.key.rfind("mode:",0)==0){requestNative(x.key);resolutionPending=millis()+15000;}
 else requestNative(x.key);
}
uint64_t resolutionPending=0;
bool usingPad=false;int keyboardIndex=0;bool keyboardShift=false;
bool keyboardActive()const{return usingPad&&(nativeEditing||(appEditing&&appStage<2)||searching);}
const string keyboardKeys="1234567890qwertyuiopasdfghjkl-zxcvbnm./:@_!?+#%&";
void keyboardAccept(){
 if(searching){searching=false;SDL_StopTextInput();}
 else if(appEditing)finishApp();
 else if(nativeEditing){nativeEditing=false;SDL_StopTextInput();requestNative(nativeKey,nativeText);nativeText.clear();}
}
bool keyboardEvent(const SDL_Event& e){
 if(!keyboardActive()||e.type!=SDL_CONTROLLERBUTTONDOWN)return false;
 auto b=e.cbutton.button;const int count=int(keyboardKeys.size())+5;
 if(b==SDL_CONTROLLER_BUTTON_DPAD_LEFT)keyboardIndex=(keyboardIndex+count-1)%count;
 else if(b==SDL_CONTROLLER_BUTTON_DPAD_RIGHT)keyboardIndex=(keyboardIndex+1)%count;
 else if(b==SDL_CONTROLLER_BUTTON_DPAD_UP)keyboardIndex=(keyboardIndex+count-10)%count;
 else if(b==SDL_CONTROLLER_BUTTON_DPAD_DOWN)keyboardIndex=(keyboardIndex+10)%count;
 else if(b==SDL_CONTROLLER_BUTTON_B){nativeEditing=appEditing=searching=false;SDL_StopTextInput();}
 else if(b==SDL_CONTROLLER_BUTTON_START)keyboardAccept();
 else if(b==SDL_CONTROLLER_BUTTON_A){string& val=searching?query:appEditing?appText:nativeText;int n=int(keyboardKeys.size());
  if(keyboardIndex<n&&val.size()<240){char c=keyboardKeys[keyboardIndex];val+=keyboardShift?char(std::toupper((unsigned char)c)):c;}
  else if(keyboardIndex==n&&val.size()<240)val+=' ';
  else if(keyboardIndex==n+1&&!val.empty()){size_t j=val.size()-1;while(j&&(static_cast<unsigned char>(val[j])&0xc0)==0x80)--j;val.resize(j);}
  else if(keyboardIndex==n+2)keyboardShift=!keyboardShift;
  else if(keyboardIndex==n+3)keyboardAccept();
  else if(keyboardIndex==n+4){nativeEditing=appEditing=searching=false;SDL_StopTextInput();}
  if(searching)filterLibrary();
 }
 dirty=true;return true;
}
void drawKeyboard(){
 if(!keyboardActive())return;
 fill(r,{195,240,890,390},rlDark);txt(r,medium.p,"Teclado virtual",220,257,rlWhite);
 string value=searching?query:appEditing?appText:nativeSecret?string(nativeText.size(),'*'):nativeText;
 txt(r,small.p,value+" |",220,300,rlWhite,838);
 int n=int(keyboardKeys.size());for(int i=0;i<n+5;i++){SDL_Rect q{220+(i%10)*84,340+(i/10)*45,79,41};fill(r,q,i==keyboardIndex?rlGreen:hzPanel);string v=i<n?string(1,keyboardShift?char(std::toupper((unsigned char)keyboardKeys[i])):keyboardKeys[i]):i==n?"Espaço":i==n+1?"Apagar":i==n+2?"ABC":i==n+3?"OK":"Sair";centerText(small.p,v,q,i==keyboardIndex?rlWhite:hzText);}
}
bool nativeInput(const SDL_Event& e){
 if(keyboardEvent(e))return true;
 if(screen==7&&resolutionPending&&millis()<resolutionPending&&e.type==SDL_KEYDOWN&&e.key.keysym.sym==SDLK_F2){requestNative("confirm");resolutionPending=0;return true;}
 if(!nativeEditing&&!appEditing)return false;
 if(appEditing&&appStage==2){if(e.type==SDL_KEYDOWN){auto k=e.key.keysym.sym;if(k==SDLK_UP||k==SDLK_DOWN)appEngine=1-appEngine;else if(k==SDLK_RETURN)finishApp();else if(k==SDLK_ESCAPE)appEditing=false;dirty=true;return true;}if(e.type==SDL_CONTROLLERBUTTONDOWN){auto k=e.cbutton.button;if(k==SDL_CONTROLLER_BUTTON_DPAD_UP||k==SDL_CONTROLLER_BUTTON_DPAD_DOWN)appEngine=1-appEngine;else if(k==SDL_CONTROLLER_BUTTON_A)finishApp();else if(k==SDL_CONTROLLER_BUTTON_B)appEditing=false;dirty=true;return true;}if(e.type==SDL_MOUSEBUTTONDOWN){int x=e.button.x,y=e.button.y,ww,hh;SDL_GetWindowSize(w,&ww,&hh);if(logicalPoint(ww,hh,x,y)&&x>=365&&x<915&&y>=315&&y<405){appEngine=y>=360;finishApp();dirty=true;}return true;}return true;}
 string& v=appEditing?appText:nativeText;
 if(e.type==SDL_TEXTINPUT){if(v.size()<240)v+=e.text.text;dirty=true;return true;}
 if(e.type==SDL_KEYDOWN){auto k=e.key.keysym.sym;
  if(appEditing&&appEditIndex>=5&&appStage==0&&(k==SDLK_F2||k==SDLK_F5||k==SDLK_F8)){int n=appEditIndex;if(k==SDLK_F2){appEntries.erase(appEntries.begin()+n);saveApps();dashIndex=std::min(n,int(appEntries.size())-1);appEditing=false;SDL_StopTextInput();}else{int to=std::clamp(n+(k==SDLK_F5?-1:1),5,int(appEntries.size())-2);std::swap(appEntries[n],appEntries[to]);appEditIndex=dashIndex=to;saveApps();}dirty=true;return true;}
  if(k==SDLK_ESCAPE){nativeEditing=appEditing=false;SDL_StopTextInput();}
  else if(k==SDLK_BACKSPACE&&!v.empty()){auto n=v.size()-1;while(n>0&&(static_cast<unsigned char>(v[n])&0xc0)==0x80)n--;v.resize(n);}
  else if(k==SDLK_RETURN){if(appEditing)finishApp();else{nativeEditing=false;SDL_StopTextInput();requestNative(nativeKey,nativeText);nativeText.clear();}}
  dirty=true;return true;
 }return e.type==SDL_CONTROLLERBUTTONDOWN;
}
void drawNative(){
 txt(r,titleFont.p,nativeChoosing?nativeTitle+" / Selecione uma opção":nativeTitle,88,105,hzText,1100);
 fill(r,{712,174,480,437},hzPanel);
 if(nativeTask.valid())txt(r,small.p,"Consultando sistema…",100,185,hzMuted);
 if(nativeRows.empty())return;
 for(int i=0;i<8&&nativeOffset+i<int(nativeRows.size());i++){auto& x=nativeRows[nativeOffset+i];auto q=nativeRow(i);bool sel=dashIndex==nativeOffset+i;fill(r,q,sel?rlGreen:rlWhite);txt(r,small.p,x.label,q.x+16,q.y+15,sel?rlWhite:hzText,345);txt(r,small.p,x.value,q.x+370,q.y+15,sel?rlWhite:hzMuted,222);}
 auto& x=nativeRows[std::clamp(dashIndex,0,int(nativeRows.size())-1)];
 txt(r,medium.p,nativeChoosing?"Escolher opção":"Configuração atual",736,196,hzText,440);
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
bool appEditing=false;int appStage=0,appEditIndex=-1;string appText,appName,appURL;int appEngine=0;
SDL_Rect appTile(int i)const{return {80+(i%5)*224,130+(i/5)*157,218,147};}
void loadApps(){
 appEntries={{"Jogos","catalog","game","webkit"},{"Navegador","home","globe","browser"},{"YouTube","https://www.youtube.com","globe","firefox"},{"Netflix","https://www.netflix.com","globe","firefox"},{"Steam","","game","steam"}};
 std::ifstream f(configBase()/"apps.tsv");string l;
 while(appEntries.size()<14&&std::getline(f,l)){auto n=l.find('\t');if(n!=string::npos){auto m=l.find('\t',n+1);appEntries.push_back({decode(l.substr(0,n)),decode(l.substr(n+1,m==string::npos?m:m-n-1)),"globe",m!=string::npos&&l.substr(m+1)=="firefox"?"firefox":"webkit"});}}
 appEntries.push_back({"Adicionar app","","plus",""});
}
void saveApps(){string data;for(size_t i=5;i+1<appEntries.size();i++)data+=encode(appEntries[i].name)+"\t"+encode(appEntries[i].url)+"\t"+appEntries[i].engine+"\n";if(!writeLocal(configBase()/"apps.tsv",data)){notify("Não foi possível salvar os aplicativos");return;}
  string path=(configBase()/"apps.tsv").string();char* args[]={const_cast<char*>("retrolinux-webapp"),const_cast<char*>("--sync"),path.data(),nullptr};pid_t p=-1;int rc=posix_spawnp(&p,args[0],nullptr,nullptr,args,environ);int st=0;if(rc||waitpid(p,&st,0)!=p||!WIFEXITED(st)||WEXITSTATUS(st))notify("Falha ao registrar aplicativos");else notify("Aplicativos atualizados");}
void finishApp(){
 if(appStage==0){appName=appText;appText=appEditIndex>=5?appEntries[appEditIndex].url:"https://";appStage=1;return;}
 if(appStage==1){if(appName.empty()||!(appText.rfind("https://",0)==0||appText.rfind("http://",0)==0)){status="Informe um nome e um endereço HTTP(S).";return;}appURL=appText;appEngine=(appEditIndex>=5&&appEntries[appEditIndex].engine=="firefox")||appURL.find("web.whatsapp.com")!=string::npos?1:0;appStage=2;SDL_StopTextInput();return;}
 if(appStage==2&&(appEditIndex>=5||appEntries.size()<15)){AppEntry a{appName,appURL,"globe",appEngine?"firefox":"webkit"};if(appEditIndex>=5)appEntries[appEditIndex]=a;else appEntries.insert(appEntries.end()-1,a);saveApps();}
 appEditing=false;SDL_StopTextInput();appText.clear();
}
void editApp(){if(dashIndex<5||dashIndex>=int(appEntries.size())-1)return;appEditing=true;appEditIndex=dashIndex;appStage=0;appText=appEntries[dashIndex].name;SDL_StartTextInput();dirty=true;}
void activateApp(){
 if(appEntries.empty())loadApps();auto a=appEntries[std::clamp(dashIndex,0,int(appEntries.size())-1)];
 if(a.engine.empty()){appEditing=true;appEditIndex=-1;appStage=0;appText.clear();SDL_StartTextInput();}
 else if(a.engine=="browser")start({"retrolinux-app","browser"});
 else if(a.engine=="steam")start({"retrolinux-steam"});
 else start({"retrolinux-webapp",a.engine,a.url,a.name});
}
void drawApps(){
 if(appEntries.empty())loadApps();
 for(int i=0;i<int(appEntries.size());i++){auto& a=appEntries[i];iconTile(appTile(i),a.name,a.icon=="plus"?"install":a.icon,dashIndex==i,false);}
 if(appEditing&&appStage==2){fill(r,{340,240,600,210},hzPanel);txt(r,medium.p,"Instalar aplicativo • escolher motor",365,265,hzText);for(int i=0;i<2;i++){fill(r,{365,315+45*i,550,42},appEngine==i?rlGreen:rlWhite);txt(r,small.p,i?"Firefox (app independente)":"WebKit (app leve)",380,326+45*i,appEngine==i?rlWhite:hzText);}txt(r,small.p,"Enter / A: confirmar  •  Esc / B: cancelar",365,415,hzMuted);}
 else if(appEditing){fill(r,{340,250,600,190},hzPanel);txt(r,medium.p,appStage?"Endereço do site":"Nome do aplicativo",365,270,hzText);fill(r,{365,335,550,54},rlWhite);txt(r,medium.p,appText+" |",380,346,hzText,521);txt(r,small.p,"Enter: continuar  •  Esc: cancelar",365,406,hzMuted);if(appEditIndex>=5&&appStage==0)txt(r,small.p,"F2: excluir   F5 / F8: mover",365,430,hzMuted);}
}
// Original 64x64 layered 16-bit avatars. Every option has a descriptive name.
avatar16::Values avEdit{};
int avatarProfileIndex=0,avatarOffset=0;string avatarEditingId;bool avatarChoosing=false;int avatarOption=0;
SDL_Rect avatarRow(int i)const{return {88,169+i*47,608,43};}
static int avatarCount(int i){return int(avatar16::fields[std::clamp(i,0,avatar16::field_count-1)].options.size());}
void openAvatar(){beginTileMotion();avatarProfileIndex=dashIndex;avatarEditingId=profiles[dashIndex].id;avEdit=avatar16::load(configBase()/"profiles"/avatarEditingId);screen=8;dashIndex=avatarOffset=0;avatarChoosing=false;}
void avatarMove(int dx,int dy){
 if(avatarChoosing){avatarOption=std::clamp(avatarOption+dx+dy*4,0,avatarCount(dashIndex)-1);}
 else{dashIndex=std::clamp(dashIndex+dy,0,avatar16::field_count-1);if(dashIndex<avatarOffset)avatarOffset=dashIndex;if(dashIndex>=avatarOffset+9)avatarOffset=dashIndex-8;if(dx>0){avatarChoosing=true;avatarOption=avEdit[dashIndex];}}
 dirty=true;
}
void activateAvatar(){if(avatarChoosing){avEdit[dashIndex]=avatarOption;avatarChoosing=false;}else{avatarChoosing=true;avatarOption=avEdit[dashIndex];}dirty=true;}
SDL_Rect avatarOptionRect(int i)const{return {720+(i%4)*119,185+(i/4)*180,115,174};}
void saveAvatar(){
 string out;for(auto v:avEdit)out+=std::to_string(v)+" ";
 if(!writeLocal(configBase()/"profiles"/avatarEditingId/"avatar-v3",out+"\n")){notify("Não foi possível salvar o avatar");return;}
 clearAvatarTextures();screen=5;dashIndex=avatarProfileIndex;notify("Avatar salvo");
}
void drawAvatarEditor(){
 auto current=std::clamp(dashIndex,0,avatar16::field_count-1);
 auto& field=avatar16::fields[current];
 txt(r,titleFont.p,field.group,88,101,hzText,605);
 txt(r,small.p,"Opção "+std::to_string(current+1)+" de "+std::to_string(avatar16::field_count)+"  •  Role para explorar",90,138,hzMuted,600);
 for(int i=0;i<9&&avatarOffset+i<avatar16::field_count;i++){
  int idx=avatarOffset+i;auto& f=avatar16::fields[idx];auto q=avatarRow(i);bool focus=idx==current;
  fill(r,q,focus?rlGreen:rlWhite);
  string label=f.label;if(label=="Tipo"||label=="Cor"||label=="Estilo"||label=="Volume")label=string(f.group)+" • "+label;
  txt(r,small.p,label,q.x+14,q.y+12,focus?rlWhite:hzText,300);
  txt(r,small.p,f.options[avEdit[idx]],q.x+316,q.y+12,focus?rlWhite:hzMuted,275);
 }
 fill(r,{698,169,4,419},hzEdge);fill(r,{698,169+int(419.*avatarOffset/avatar16::field_count),4,std::max(26,419*9/avatar16::field_count)},rlGreen);
 fill(r,{708,138,484,477},hzPanel);
 if(avatarChoosing){
  txt(r,small.p,string(field.group)+" / "+field.label,725,151,hzText,450);
  for(int i=0;i<avatarCount(current);i++){auto a=avEdit;a[current]=i;auto q=avatarOptionRect(i);fill(r,q,i==avatarOption?hzLime:rlWhite);
   pixelAvatar(a,{q.x+3,q.y+3,q.w-6,119});
   string label=field.options[i];int tw=0,th=0;TTF_SizeUTF8(small.p,label.c_str(),&tw,&th);auto split=label.rfind(' ');
   if(tw>q.w-10&&split!=string::npos){centerText(small.p,label.substr(0,split),{q.x+3,q.y+122,q.w-6,24},hzText);centerText(small.p,label.substr(split+1),{q.x+3,q.y+145,q.w-6,24},hzText);}
   else centerText(small.p,label,{q.x+3,q.y+125,q.w-6,37},hzText);}
  txt(r,small.p,"A: confirmar  •  B: cancelar",728,568,hzText,450);
 }else{
  // Checkerboard for transparency; the sprite stays crisp at six native pixels.
  SDL_Rect preview{758,149,384,384};
  for(int y=0;y<12;y++)for(int x=0;x<12;x++)fill(r,{preview.x+x*32,preview.y+y*32,32,32},(x+y)%2?SDL_Color{217,222,226,255}:SDL_Color{235,238,241,255});
  pixelAvatar(avEdit,preview);
  centerText(small.p,"Pixel art 16-bit  •  corpo inteiro",{724,536,452,28},hzText);
  fill(r,{745,570,410,38},rlGreen);centerText(small.p,"Salvar avatar (F / X)",{745,570,410,38},rlWhite);
 }
}
