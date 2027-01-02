// Native R11.3 screens: all use the same SDL renderer, focus and navigation.
struct NativeRow{string key,label,value,description,kind;};
std::vector<NativeRow> nativeRows,nativeOptions,nativeHardwareRows;
bool hardwareExpanded=false,driversExpanded=false;
bool nativeScrollDragging=false,nativeOptionDragging=false,nativeSliderDragging=false;
int nativeSliderValue=-1;
string nativeModalKey,nativeModalTitle,nativeModalBefore,nativeModalAfter;
int nativeModalSelection=0,nativeModalAxis=0,nativeCountdownLast=-1;
void rebuildHardware(){
 nativeRows.clear();
 for(const auto& x:nativeHardwareRows)
  if(x.kind=="group"||(x.kind=="item-hw"&&hardwareExpanded)||(x.kind=="item-sw"&&driversExpanded))nativeRows.push_back(x);
}
bool nativeModalActive()const{return screen==7&&!nativeModalKey.empty();}
void showNativeModal(const string& key,const string& title){
 nativeModalKey=key;nativeModalTitle=title;nativeModalSelection=key=="display-confirm"?1:0;nativeModalAxis=0;nativeCountdownLast=-1;beginMicro();dirty=true;
}
void finishNativeModal(bool accept){
 auto k=nativeModalKey;nativeModalKey.clear();dirty=true;
 if(k=="display-confirm"){resolutionPending=0;requestNative(accept?"confirm":"return-display");}
 else if(accept){if(k=="factory-reset"&&windowed){notify("Reset bloqueado no modo de desenvolvimento");return;}requestNative(k,"yes");}
}
void tickNativeModal(){
 if(!nativeModalActive()||nativeModalKey!="display-confirm")return;
 int n=int((resolutionPending>millis()?resolutionPending-millis():0)+999)/1000;
 if(n!=nativeCountdownLast){nativeCountdownLast=n;dirty=true;}
 if(n<=0)finishNativeModal(false);
}

int nativeOption=0,nativeOptionOffset=0;bool nativeTaskIsChoice=false;
std::future<string> nativeTask;
bool wifiPending=false;uint64_t wifiUntil=0;string wifiStatus,wifiDetail,nativeAction;bool wifiOK=false;
string nativePage,nativeTitle,nativeText,nativeKey;
int wizardStep=0;bool wizardEmblem=false;
int nativeOrigin=1,nativeOriginIndex=0,nativeOffset=0;
struct NativeLocation{string page,title;int index,offset;};
std::vector<NativeLocation> nativeTrail;
uint64_t microStart=0,nativeRequestAt=0;
void beginMicro(){endMotion();if(uiMode!="max"&&!windowed)microStart=millis();dirty=true;}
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
 char buf[4096];string result;ssize_t n;while((n=read(out[0],buf,sizeof(buf)))>0)if(result.size()<262144)result.append(buf,n);
 close(out[0]);int st;waitpid(pid,&st,0);return result;
}
bool pageIsDisplayChange(const string& k)const{return nativePage=="arandr"&&(k=="screen-mode"||k.rfind("display-",0)==0);}
void requestNative(string key="",string val=""){
 if(nativeTask.valid())return;
 if(pageIsDisplayChange(key)){nativeModalBefore.clear();nativeModalAfter.clear();for(const auto& x:nativeRows)if(x.key==key)nativeModalBefore=x.value;}
 nativeRequestAt=millis();nativeAction=key;if(nativePage=="nm-connection-editor"&&key.rfind("wifi:",0)==0){wifiPending=true;wifiUntil=0;}
 nativeTaskIsChoice=key.rfind("@choices:",0)==0;auto page=nativePage;nativeTask=std::async(std::launch::async,[page,key,val]{return nativeRun(page,key,val);});dirty=true;
}
void pollNative(){
 if(!nativeTask.valid()||nativeTask.wait_for(std::chrono::milliseconds(0))!=std::future_status::ready)return;
 auto result=nativeTask.get();telemetry::message("time","submenu_ready",millis()-nativeRequestAt);bool choices=nativeTaskIsChoice;nativeTaskIsChoice=false;if(choices&&!nativeChoosing){dirty=true;return;}auto& rows=choices?nativeOptions:nativeRows;rows.clear();int previousWizardStep=wizardStep;std::istringstream f(result);string l;
 while(std::getline(f,l)){std::istringstream r(l);NativeRow x;std::getline(r,x.key,'\t');std::getline(r,x.label,'\t');std::getline(r,x.value,'\t');std::getline(r,x.description,'\t');std::getline(r,x.kind,'\t');if(!choices&&x.kind=="wizard-meta"){nativeTitle=x.label;try{wizardStep=std::clamp(std::stoi(x.value),1,14);}catch(...){wizardStep=1;}}else if(!x.label.empty())rows.push_back(x);}
 if(!choices&&nativePage=="retrolinux-hardware"){nativeHardwareRows=rows;rebuildHardware();}
 if(choices){
  nativeOption=0;nativeOptionOffset=0;for(int i=0;i<int(rows.size());i++)if(rows[i].value=="Atual"){nativeOption=i;break;}
  nativeOptionOffset=std::max(0,nativeOption-5);beginMicro();dirty=true;return;
 }
 if(screen==7&&nativePage=="first-run"&&previousWizardStep!=wizardStep){
  dashIndex=nativeOffset=0;
  // The first page is prepared behind the boot animation. Animate only real navigation.
  if(previousWizardStep>0&&(nativeAction=="wizard-next"||nativeAction=="wizard-back"))
   beginWizardStage(wizardStep>previousWizardStep?1:-1);
 }
 if(screen==7&&nativePage=="first-run"&&nativeAction=="wizard-name")loadProfile();
 if(wifiPending){wifiPending=false;wifiOK=false;wifiStatus="Falha na conexão";wifiDetail="Não foi possível obter o resultado da conexão.";for(auto& x:rows)if(x.kind=="wifi-success"||x.kind=="wifi-failure"){wifiOK=x.kind=="wifi-success";wifiStatus=x.label;wifiDetail=x.description;break;}wifiUntil=millis()+2800;}
 if(nativePage=="controller-calibration"){try{controllerThreshold=std::clamp(std::stoi(readLine(configBase()/"controller-deadzone")),20,70)*32768/100;}catch(...){controllerThreshold=22000;}}
 if(nativePage=="system-general"&&(nativeAction=="timezone"||nativeAction=="ntp"||nativeAction=="refresh-time"))updateClock(true);
 if(nativePage=="arandr"&&(nativeAction=="confirm"||nativeAction=="return-display")){resolutionPending=0;nativeModalKey.clear();}
 else if(nativePage=="arandr"&&(nativeAction.rfind("display-",0)==0||nativeAction=="screen-mode")){
  bool ok=!rows.empty();for(auto& x:rows)if(x.label=="Não foi possível concluir"||x.label=="Serviço indisponível"||x.label=="Vídeo indisponível")ok=false;
  if(ok){for(const auto& x:rows)if(x.key==nativeAction)nativeModalAfter=x.value;resolutionPending=millis()+10000;showNativeModal("display-confirm","Confirmar vídeo");}
 }
 if((nativePage=="advanced-settings"&&(nativeAction=="suspend-enabled"||nativeAction=="battery-visible"))||nativeAction=="reset-defaults")notebookCheck=0;
 if(!nativeRows.empty()&&(nativeRows[0].label=="Resultado"||nativeRows[0].label=="Não foi possível concluir")){dashIndex=0;nativeOffset=0;}
 if(nativeRows.empty())nativeRows.push_back({"","Serviço indisponível","","Não foi possível consultar o sistema.",""});
 if(screen==7&&nativePage=="first-run"&&std::any_of(nativeRows.begin(),nativeRows.end(),[](const auto& row){return row.kind=="welcome-done";})){
  loadProfile();beginWizardStage(1);nativeTrail.clear();screen=nativeOrigin;dashIndex=nativeOriginIndex;dirty=true;return;
 }
 if(screen!=7)return;if(nativePage=="retrolinux-achievements"||nativePage=="ra-advanced"||nativePage.rfind("ra:",0)==0||nativePage.rfind("ra-games",0)==0||nativePage.rfind("ra-game:",0)==0)statsCache.clear();if(nativePage.rfind("player:",0)==0&&!nativeAction.empty())loadProfile();if(nextFrame&&tileMotion){SDL_DestroyTexture(nextFrame);nextFrame=nullptr;}dashIndex=std::clamp(dashIndex,0,int(nativeRows.size())-1);nativeOffset=std::clamp(nativeOffset,0,std::max(0,int(nativeRows.size())-8));if(nativePage=="retrolinux-personalizar"){loadUI();auto t=readLine(themeFile);if(t=="classic")theme=t;}dirty=true;
}
void tickNativeDownloads(){
 if(screen==7&&nativePage.rfind("ra-game",0)==0&&!nativeTask.valid()){
  static uint64_t lastRA=0;
  if(millis()-lastRA>=1500){lastRA=millis();dirty=true;}
 }
 if(screen==7&&nativePage=="downloads"&&!nativeTask.valid()&&!nativeEditing&&!nativeChoosing&&millis()-nativeRequestAt>=3500){
  // Do not reorder the file the user is about to open/delete.
  if(dashIndex>=0&&dashIndex<int(nativeRows.size())&&nativeRows[dashIndex].key.rfind("download:",0)==0)return;
  requestNative();
 }
}
bool wizardPage()const{return screen==7&&nativePage=="first-run";}
bool wizardHero()const{return wizardPage()&&(wizardStep==1||wizardStep==14)&&!nativeRows.empty()&&nativeRows[0].key=="wizard-next";}
SDL_Rect nativeRow(int i)const{if(wizardHero())return {420,458+60*i,440,54};if(wizardPage())return {646,184+65*i,544,59};return {88,174+55*i,nativeRows.size()>8?598:610,51};}
 SDL_Rect nativeDropdown()const{int n=std::clamp(int(nativeOptions.size()),1,6);int h=44*n+12;int y=nativeRow(std::clamp(nativeChoiceIndex-nativeOffset,0,7)).y+51;return {wizardPage()?778:286,std::min(y,618-h),412,h};}
 SDL_Rect nativeOptionRect(int i)const{auto q=nativeDropdown();return {q.x+6,q.y+6+44*i,q.w-(nativeOptions.size()>6?24:12),42};}
 SDL_Rect nativeScrollTrack()const{return wizardPage()?SDL_Rect{1192,184,12,432}:SDL_Rect{692,174,12,437};}
 SDL_Rect nativeOptionTrack()const{auto q=nativeDropdown();return {q.x+q.w-12,q.y+6,10,q.h-12};}
 SDL_Rect scrollThumb(SDL_Rect q,int count,int shown,int offset)const{
  int h=std::clamp(q.h*shown/std::max(1,count),24,q.h);
  return {q.x+1,q.y+(q.h-h)*offset/std::max(1,count-shown),q.w-2,h};
 }
 void scrollNativeAt(int y,bool choices){
  auto q=choices?nativeOptionTrack():nativeScrollTrack();int count=choices?int(nativeOptions.size()):int(nativeRows.size()),shown=choices?6:8;
  if(count<=shown)return;
  auto thumb=scrollThumb(q,count,shown,0);
  int index=int(std::round(double(y-q.y-thumb.h/2)*double(count-shown)/std::max(1,q.h-thumb.h)));
  index=std::clamp(index,0,count-shown);
  if(choices){nativeOptionOffset=index;nativeOption=std::clamp(nativeOption,index,index+shown-1);}
  else{nativeOffset=index;dashIndex=std::clamp(dashIndex,index,index+shown-1);}
  dirty=true;
 }
 bool nativeSliderRow()const{return dashIndex>=0&&dashIndex<int(nativeRows.size())&&nativeRows[dashIndex].kind=="slider";}
 void nativeSliderAt(int x){nativeSliderValue=std::clamp(int(std::round((x-431)*100.0/184)),0,100);dirty=true;}
 void applyNativeSlider(){
  if(nativeSliderValue<0||!nativeSliderRow())return;
  auto key=nativeRows[dashIndex].key;auto value=std::to_string(nativeSliderValue);nativeSliderValue=-1;
  requestNative(key,value);
 }

 void closeNativeChoice(){nativeOptionDragging=false;nativeChoosing=false;nativeOptions.clear();dirty=true;}
 void confirmNativeChoice(){if(nativeTask.valid()||nativeOption<0||nativeOption>=int(nativeOptions.size()))return;auto x=nativeOptions[nativeOption];if(x.key.rfind("option:",0)!=0)return;auto k=nativeChoiceKey;closeNativeChoice();requestNative(k,x.key.substr(7));}
 bool nativeClick(int x,int y){
  if(nativeChoosing){
   if(nativeOptions.size()>6&&contains(nativeOptionTrack(),x,y)){nativeOptionDragging=true;scrollNativeAt(y,true);return true;}
   if(!nativeTask.valid())for(int i=0;i<6&&nativeOptionOffset+i<int(nativeOptions.size());i++)if(contains(nativeOptionRect(i),x,y)){nativeOption=nativeOptionOffset+i;confirmNativeChoice();return true;}
   if(!contains(nativeDropdown(),x,y))closeNativeChoice();return true;
  }
  if(nativeRows.size()>8&&contains(nativeScrollTrack(),x,y)){nativeScrollDragging=true;scrollNativeAt(y,false);return true;}
  if(!nativeTask.valid())for(int i=0;i<8&&nativeOffset+i<int(nativeRows.size());i++)if(contains(nativeRow(i),x,y)&&nativeRows[nativeOffset+i].kind=="slider"){
   dashIndex=nativeOffset+i;if(x>=410){nativeSliderDragging=true;nativeSliderAt(x);}dirty=true;return true;
  }
  return false;
 }
 
void openNative(const string& page,const string& title){
 if(nativeTask.valid()){pollNative();if(nativeTask.valid()){status="Aguarde a operação anterior.";return;}}
 beginMotion(1);if(screen==7)nativeTrail.push_back({nativePage,nativeTitle,dashIndex,nativeOffset});
 else{nativeTrail.clear();nativeOrigin=screen;nativeOriginIndex=dashIndex;}nativePage=page;nativeTitle=title;nativeRows.clear();screen=7;dashIndex=nativeOffset=0;nativeEditing=false;nativeChoosing=false;nativeModalKey.clear();nativeScrollDragging=nativeOptionDragging=nativeSliderDragging=false;nativeSliderValue=-1;if(page=="retrolinux-hardware"){hardwareExpanded=driversExpanded=false;}requestNative();
}
void backNative(){
 if(nativeTask.valid()){status="Aguarde a operação em andamento.";dirty=true;return;}
 beginMotion(-1);
 if(nativeTrail.empty()){
  screen=nativeOrigin;dashIndex=nativeOriginIndex;
  if(screen==6){loadApps();dashIndex=std::clamp(dashIndex,0,int(appEntries.size())-1);}
  if(screen==3){loadProfile();filterLibrary(true);dashIndex=visible.empty()?0:std::clamp(dashIndex,0,int(visible.size())-1);libEnsure();}
  if(screen==5&&nativePage.rfind("profile-",0)==0){
   auto id=nativePage.rfind("profile-edit:",0)==0?nativePage.substr(13):readLine(configBase()/"active-profile");loadProfile();if(nativePage.rfind("profile-new:",0)==0&&playerSelection>0)id=playerSlots[playerSelection].profile;
   dashIndex=0;
   for(int i=0;i<int(profiles.size());i++)if(profiles[i].id==id){dashIndex=i;break;}
  }
  return;
 }
 auto previous=nativeTrail.back();nativeTrail.pop_back();nativePage=previous.page;nativeTitle=previous.title;
 dashIndex=previous.index;nativeOffset=previous.offset;nativeRows.clear();requestNative();
}
void nativeMove(int dx,int dy){
 if(nativeEditing||nativeTask.valid()||nativeRows.empty())return;
 if(nativeChoosing){if(!nativeOptions.empty()&&dy){nativeOption=std::clamp(nativeOption+dy,0,int(nativeOptions.size())-1);if(nativeOption<nativeOptionOffset)nativeOptionOffset=nativeOption;if(nativeOption>=nativeOptionOffset+6)nativeOptionOffset=nativeOption-5;dirty=true;}return;}
 if(dy){dashIndex=std::clamp(dashIndex+dy,0,int(nativeRows.size())-1);if(dashIndex<nativeOffset)nativeOffset=dashIndex;if(dashIndex>=nativeOffset+8)nativeOffset=dashIndex-7;}
 if(dx&&nativeSliderRow()){
  int v=0;try{v=std::stoi(nativeRows[dashIndex].value);}catch(...){}
  nativeSliderValue=std::clamp(v+5*dx,0,100);applyNativeSlider();
 }
 dirty=true;
}
void activateNative(){
 if(nativeTask.valid()||dashIndex<0||dashIndex>=int(nativeRows.size()))return;
 if(nativeChoosing){confirmNativeChoice();return;}
 auto x=nativeRows[dashIndex];if(x.key.empty()||x.kind=="info")return;
 if(x.kind=="group"){
  if(x.key=="group:hw")hardwareExpanded=!hardwareExpanded;else if(x.key=="group:sw")driversExpanded=!driversExpanded;
  rebuildHardware();for(int i=0;i<int(nativeRows.size());i++)if(nativeRows[i].key==x.key){dashIndex=i;break;}
  nativeOffset=std::clamp(nativeOffset,0,std::max(0,int(nativeRows.size())-8));if(dashIndex<nativeOffset)nativeOffset=dashIndex;if(dashIndex>=nativeOffset+8)nativeOffset=dashIndex-7;dirty=true;return;
 }
 if(x.kind=="confirm"){showNativeModal(x.key,x.label);return;}
 if(x.kind=="slider")return;
 if(x.kind=="page"){openNative(x.key,x.label);return;}
 if(x.kind=="choice"){beginMicro();nativeChoosing=true;nativeChoiceKey=x.key;nativeChoiceIndex=dashIndex;nativeOptions.clear();nativeOption=nativeOptionOffset=0;requestNative("@choices:"+x.key);playTone(1);dirty=true;}
 
 else if(x.kind=="text"||x.kind=="secret"){beginMicro();keyboardIndex=0;keyboardAxis=0;keyboardShift=false;nativeEditing=true;keyboardLatched=usingPad;if(keyboardLatched)telemetry::message("time","keyboard_open",0);nativeSecret=x.kind=="secret";nativeText=(x.key=="profile-name"||x.key=="wizard-name"||x.key=="app-name"||x.key=="app-url"||(x.key=="username"&&x.value!="Não informado"))?x.value:"";nativeKey=x.key;SDL_StartTextInput();}
 else if(x.kind=="launch"){
  if(nativePage=="first-run"&&x.key=="wizard-emblem"){
   loadProfile();for(int i=0;i<int(profiles.size());i++)if(profiles[i].id==activeProfile){dashIndex=i;wizardEmblem=true;openAvatar();break;}
  }else if(nativePage=="first-run"&&x.key=="wizard-audio-test"){playTone(1);notify("Teste de áudio");}
  else if(nativePage=="first-run"&&x.key=="wizard-register"){start({"retrolinux-webapp","firefox","https://retroachievements.org/createaccount.php","Criar conta RetroAchievements"});}
  else if((x.key=="play-game"||x.key=="resume-game")&&nativePage.rfind("game:",0)==0){
   auto key=nativePage.substr(5);auto it=std::find_if(library.begin(),library.end(),[&](const auto& g){return g.key==key;});
   if(it!=library.end()){auto mode=x.key=="resume-game"?"resume":"fresh";start({"retrolinux-emulators","--launch",systems[it->console].folder,it->file.string(),"--resume-mode",mode});}else notify("Jogo não está mais disponível.");
  }else if(x.key=="energy")openPower();
  else if(x.key=="profiles")showProfiles();
  else if((x.key=="profile-emblem"||x.key=="profile-stats")&&nativePage.rfind("profile-edit:",0)==0){
   auto id=nativePage.substr(13);for(int i=0;i<int(profiles.size());i++)if(profiles[i].id==id){screen=5;dashIndex=i;if(x.key=="profile-emblem")openAvatar();else openStats();break;}
  }
  else if(x.key=="retroarch")start({"retrolinux-emulators","--menu"});
  else if(x.key=="bench"||x.key=="full-diagnostic"||x.key=="export-full")requestNative(x.key);
  else if(x.key=="art")requestNative("art");
  else if(x.key=="install")start({"retrolinux-install-menu"});
  else if(x.key=="browser-update")start({"retrolinux-maintenance","browser"});
  else if(x.key=="system-update")start({"retrolinux-maintenance","system"});
  else if(x.key=="steam-install")start({"retrolinux-maintenance","steam"});
  else if(x.key=="ra-web"){start({"retrolinux-webapp","firefox","https://retroachievements.org/","RetroAchievements"});}
  else if(x.key=="hardware")start({"retrolinux-hardware"});
  else if(x.key=="video-panel")start({"retrolinux-r12-panel","video"});
  else if(x.key=="update")openNative("update","Atualizações RetroLinux");
  else if(x.key=="remote-diagnostic")openNative("remote-diagnostic","Envio de relatórios");
  else if(x.key=="import-games")start({"retrolinux-import","--choose"});
  else if(x.key=="recovery")openNative("recovery","Backup e recuperação");
  else if(x.key=="import-backup")start({"retrolinux-r12-panel","import-backup"});
 }else if(nativePage=="arandr"&&x.key.rfind("mode:",0)==0){requestNative(x.key);resolutionPending=millis()+10000;}
 else requestNative(x.key);
}
uint64_t resolutionPending=0;
bool usingPad=false,keyboardLatched=false;int keyboardIndex=0,keyboardAxis=0;bool keyboardShift=false;
bool keyboardActive()const{return keyboardLatched&&(nativeEditing||(appEditing&&appStage<2)||searching);}
const string keyboardKeys="1234567890qwertyuiopasdfghjkl-zxcvbnm./:@_!?+#%&=*$,;()[]{}\\\"'<>^~|`";
void keyboardAccept(){
 telemetry::message("time","keyboard_accept",0);
 if(searching){searching=false;keyboardLatched=false;SDL_StopTextInput();}
 else if(appEditing)finishApp();
 else if(nativeEditing){nativeEditing=false;keyboardLatched=false;SDL_StopTextInput();requestNative(nativeKey,nativeText);nativeText.clear();}
}
SDL_Rect keyboardRect(int i)const{return {220+(i%10)*84,326+(i/10)*35,79,32};}
void keyboardCancel(){telemetry::message("time","keyboard_cancel",0);keyboardLatched=false;nativeEditing=appEditing=searching=false;nativeText.clear();SDL_StopTextInput();dirty=true;}
void keyboardPress(){
 string& val=searching?query:appEditing?appText:nativeText;int n=int(keyboardKeys.size());
 if(keyboardIndex<n&&val.size()<240){char c=keyboardKeys[keyboardIndex];val+=keyboardShift?char(std::toupper((unsigned char)c)):c;}
 else if(keyboardIndex==n&&val.size()<240)val+=' ';
 else if(keyboardIndex==n+1&&!val.empty()){size_t j=val.size()-1;while(j&&(static_cast<unsigned char>(val[j])&0xc0)==0x80)--j;val.resize(j);}
 else if(keyboardIndex==n+2)keyboardShift=!keyboardShift;
 else if(keyboardIndex==n+3)keyboardAccept();
 else if(keyboardIndex==n+4)keyboardCancel();
 if(searching)filterLibrary();dirty=true;
}
bool keyboardEvent(const SDL_Event& e){
 if(!keyboardActive())return false;
 int b=-1;const int count=int(keyboardKeys.size())+5;
 if(e.type==SDL_CONTROLLERBUTTONDOWN)b=e.cbutton.button;
 else if(e.type==SDL_CONTROLLERAXISMOTION&&(e.caxis.axis==SDL_CONTROLLER_AXIS_LEFTX||e.caxis.axis==SDL_CONTROLLER_AXIS_LEFTY)){
  int v=e.caxis.value,k=(e.caxis.axis==SDL_CONTROLLER_AXIS_LEFTX?1:2)*(v>0?1:-1);
  if(abs(v)<std::min(10000,controllerThreshold*2/3)){keyboardAxis=0;return true;}if(abs(v)<controllerThreshold||keyboardAxis==k)return true;keyboardAxis=k;
  b=k==1?SDL_CONTROLLER_BUTTON_DPAD_RIGHT:k==-1?SDL_CONTROLLER_BUTTON_DPAD_LEFT:k==2?SDL_CONTROLLER_BUTTON_DPAD_DOWN:SDL_CONTROLLER_BUTTON_DPAD_UP;
 }else if(e.type==SDL_MOUSEBUTTONDOWN&&e.button.button==SDL_BUTTON_LEFT){
  int x=e.button.x,y=e.button.y,ww,hh;SDL_GetWindowSize(w,&ww,&hh);
  if(logicalPoint(ww,hh,x,y))for(int i=0;i<count;i++){auto q=keyboardRect(i);if(microStart)q.y+=int(100*(1-ease(double(millis()-microStart)/180.0)));if(contains(q,x,y)){keyboardIndex=i;keyboardPress();break;}}return true;
 }else return e.type==SDL_CONTROLLERBUTTONUP||e.type==SDL_CONTROLLERAXISMOTION;
 if(b==SDL_CONTROLLER_BUTTON_DPAD_LEFT)keyboardIndex=(keyboardIndex+count-1)%count;
 else if(b==SDL_CONTROLLER_BUTTON_DPAD_RIGHT)keyboardIndex=(keyboardIndex+1)%count;
 else if(b==SDL_CONTROLLER_BUTTON_DPAD_UP)keyboardIndex=keyboardIndex>=10?keyboardIndex-10:std::min(count-1,((count-1)/10)*10+keyboardIndex%10);
 else if(b==SDL_CONTROLLER_BUTTON_DPAD_DOWN)keyboardIndex=keyboardIndex+10<count?keyboardIndex+10:keyboardIndex%10;
 else if(b==SDL_CONTROLLER_BUTTON_B)keyboardCancel();
 else if(b==SDL_CONTROLLER_BUTTON_START)keyboardAccept();
 else if(b==SDL_CONTROLLER_BUTTON_A)keyboardPress();
 dirty=true;return true;
}
void drawKeyboard(){
 if(!keyboardActive())return;
 int dy=microStart?int(100*(1-ease(double(millis()-microStart)/180.0))):0;
 fill(r,{195,240+dy,890,405},rlDark);txt(r,medium.p,"Teclado virtual",220,257+dy,rlWhite);txt(r,small.p,keyboardShift?"ABC • Maiúsculas":"abc • Minúsculas",780,263+dy,rlWhite,280);
 string value=searching?query:appEditing?appText:nativeSecret?string(nativeText.size(),'*'):nativeText;
 txt(r,small.p,value+" |",220,300+dy,rlWhite,838);
 int n=int(keyboardKeys.size());for(int i=0;i<n+5;i++){auto q=keyboardRect(i);q.y+=dy;fill(r,q,i==keyboardIndex?rlGreen:hzPanel);string v=i<n?string(1,keyboardShift?char(std::toupper((unsigned char)keyboardKeys[i])):keyboardKeys[i]):i==n?"Espaço":i==n+1?"Apagar":i==n+2?"ABC":i==n+3?"OK":"Sair";centerText(small.p,v,q,i==keyboardIndex?rlWhite:hzText);}
}
bool nativeInput(const SDL_Event& e){
 if(screen==7&&(nativeScrollDragging||nativeOptionDragging||nativeSliderDragging)){
  if(e.type==SDL_MOUSEMOTION||e.type==SDL_MOUSEBUTTONUP){
   int x=e.type==SDL_MOUSEMOTION?e.motion.x:e.button.x,y=e.type==SDL_MOUSEMOTION?e.motion.y:e.button.y,ww,hh;SDL_GetWindowSize(w,&ww,&hh);
   if(logicalPoint(ww,hh,x,y)){
    if(nativeSliderDragging)nativeSliderAt(x);else scrollNativeAt(y,nativeOptionDragging);
   }
   if(e.type==SDL_MOUSEBUTTONUP){if(nativeSliderDragging)applyNativeSlider();nativeScrollDragging=nativeOptionDragging=nativeSliderDragging=false;}return true;
  }
 }
 if(nativeModalActive()){
  bool display=nativeModalKey=="display-confirm";
  auto ok=[&](){finishNativeModal(display?nativeModalSelection==0:nativeModalSelection==1);};
  if(e.type==SDL_KEYDOWN&&!e.key.repeat){auto k=e.key.keysym.sym;if(k==SDLK_ESCAPE)finishNativeModal(false);else if(k==SDLK_F2&&display)finishNativeModal(true);else if(k==SDLK_LEFT||k==SDLK_RIGHT||k==SDLK_UP||k==SDLK_DOWN)nativeModalSelection=1-nativeModalSelection;else if(k==SDLK_RETURN||k==SDLK_KP_ENTER)ok();}
  else if(e.type==SDL_CONTROLLERBUTTONDOWN){auto k=e.cbutton.button;if(k==SDL_CONTROLLER_BUTTON_A)ok();else if(k==SDL_CONTROLLER_BUTTON_B)finishNativeModal(false);else if(k==SDL_CONTROLLER_BUTTON_DPAD_LEFT||k==SDL_CONTROLLER_BUTTON_DPAD_RIGHT||k==SDL_CONTROLLER_BUTTON_DPAD_UP||k==SDL_CONTROLLER_BUTTON_DPAD_DOWN)nativeModalSelection=1-nativeModalSelection;}
  else if(e.type==SDL_CONTROLLERAXISMOTION&&e.caxis.axis==SDL_CONTROLLER_AXIS_LEFTX){int v=e.caxis.value;if(abs(v)<10000)nativeModalAxis=0;else if(abs(v)>controllerThreshold&&!nativeModalAxis){nativeModalAxis=v>0?1:-1;nativeModalSelection=v>0?1:0;}}
  else if(e.type==SDL_MOUSEBUTTONDOWN||e.type==SDL_MOUSEMOTION){int x=e.type==SDL_MOUSEMOTION?e.motion.x:e.button.x,y=e.type==SDL_MOUSEMOTION?e.motion.y:e.button.y,ww,hh;SDL_GetWindowSize(w,&ww,&hh);
   if(logicalPoint(ww,hh,x,y))for(int i=0;i<2;i++)if(contains({400+246*i,display?445:435,234,64},x,y)){nativeModalSelection=i;if(e.type==SDL_MOUSEBUTTONDOWN&&e.button.button==SDL_BUTTON_LEFT)ok();break;}}
  dirty=true;return true;
 }
 if(wifiPending)return true;
 if(keyboardEvent(e))return true;
 if(screen==7&&nativePage=="arandr"&&resolutionPending&&millis()<resolutionPending&&e.type==SDL_KEYDOWN&&e.key.keysym.sym==SDLK_F2){if(!nativeTask.valid())requestNative("confirm");return true;}
 if(!nativeEditing&&!appEditing)return false;
 if(nativeEditing&&e.type==SDL_MOUSEBUTTONDOWN&&e.button.button==SDL_BUTTON_LEFT){
  int x=e.button.x,y=e.button.y,ww,hh;SDL_GetWindowSize(w,&ww,&hh);
  if(logicalPoint(ww,hh,x,y)){
   if(contains({749,549,192,36},x,y)){nativeEditing=false;SDL_StopTextInput();requestNative(nativeKey,nativeText);nativeText.clear();}
   else if(contains({951,549,198,36},x,y)||contains({1170,655,110,65},x,y)){nativeEditing=false;SDL_StopTextInput();nativeText.clear();}
  }dirty=true;return true;
 }
 if(appEditing&&appStage==2){if(e.type==SDL_KEYDOWN){auto k=e.key.keysym.sym;if(k==SDLK_UP||k==SDLK_DOWN)appEngine=1-appEngine;else if(k==SDLK_RETURN||k==SDLK_KP_ENTER)finishApp();else if(k==SDLK_ESCAPE)appEditing=false;dirty=true;return true;}if(e.type==SDL_CONTROLLERBUTTONDOWN){auto k=e.cbutton.button;if(k==SDL_CONTROLLER_BUTTON_DPAD_UP||k==SDL_CONTROLLER_BUTTON_DPAD_DOWN)appEngine=1-appEngine;else if(k==SDL_CONTROLLER_BUTTON_A)finishApp();else if(k==SDL_CONTROLLER_BUTTON_B)appEditing=false;dirty=true;return true;}if(e.type==SDL_MOUSEBUTTONDOWN){int x=e.button.x,y=e.button.y,ww,hh;SDL_GetWindowSize(w,&ww,&hh);if(logicalPoint(ww,hh,x,y)&&x>=365&&x<915&&y>=315&&y<405){appEngine=y>=360;finishApp();dirty=true;}return true;}return true;}
 string& v=appEditing?appText:nativeText;
 if(e.type==SDL_TEXTINPUT){if(v.size()<240)v+=e.text.text;dirty=true;return true;}
 if(e.type==SDL_KEYDOWN){auto k=e.key.keysym.sym;
  if(appEditing&&appEditIndex>=6&&appStage==0&&(k==SDLK_F2||k==SDLK_F5||k==SDLK_F8)){int n=appEditIndex;if(k==SDLK_F2){appEntries.erase(appEntries.begin()+n);saveApps();dashIndex=std::min(n,int(appEntries.size())-1);appEditing=false;SDL_StopTextInput();}else{int to=std::clamp(n+(k==SDLK_F5?-1:1),6,int(appEntries.size())-2);std::swap(appEntries[n],appEntries[to]);appEditIndex=dashIndex=to;saveApps();}dirty=true;return true;}
  if(k==SDLK_ESCAPE){keyboardCancel();}
  else if(k==SDLK_a&&(e.key.keysym.mod&KMOD_CTRL)){v.clear();}
  else if(k==SDLK_BACKSPACE&&!v.empty()){auto n=v.size()-1;while(n>0&&(static_cast<unsigned char>(v[n])&0xc0)==0x80)n--;v.resize(n);}
  else if(k==SDLK_RETURN||k==SDLK_KP_ENTER){if(appEditing)finishApp();else{nativeEditing=false;SDL_StopTextInput();requestNative(nativeKey,nativeText);nativeText.clear();}}
  dirty=true;return true;
 }return e.type==SDL_CONTROLLERBUTTONDOWN;
}
// RA image metadata is encoded in keys, never a server-provided filesystem path.
fs::path raRowArt(const NativeRow& x){
 std::istringstream in(x.key);string kind,pid,id,state;
 std::getline(in,kind,':');std::getline(in,pid,':');std::getline(in,id,':');std::getline(in,state,':');
 auto digits=[](const string& v){return !v.empty()&&v.size()<=10&&std::all_of(v.begin(),v.end(),[](char c){return c>='0'&&c<='9';});};
 if(!digits(id)||!(pid=="default"||(pid.size()==32&&std::all_of(pid.begin(),pid.end(),[](char c){return (c>='0'&&c<='9')||(c>='a'&&c<='f');}))))return {};
 string file;
 if(kind=="ra-game"&&state.empty())file="game-"+id+".png";
 else if(kind=="ra-badge"&&(state=="0"||state=="1"))file="badge-"+id+"-"+state+".png";
 else return {};
 return configBase()/"profiles"/pid/"ra-art"/file;
}
bool raProgress(const NativeRow& x,int& earned,int& total){
 if(x.key.rfind("ra-game:",0)!=0||x.value.find('/')==string::npos)return false;
 try{earned=std::stoi(x.value.substr(0,x.value.find('/')));total=std::stoi(x.value.substr(x.value.find('/')+1));return total>0&&earned>=0;}catch(...){return false;}
}
void drawWizardHero(){
  const bool final=wizardStep==14;
  fill(r,{202,124,876,496},rlWhite);fill(r,{202,124,876,5},rlGreen);
  if(final)emblem(emblemValue(activeProfile),{578,157,124,124});
  else brand(578,157,124);
  centerText(big.p,nativeTitle,{224,298,832,57},hzText);
  centerText(medium.p,final?"Seu perfil está configurado.":"A experiência de um console.",{232,360,816,35},hzText);
  centerText(small.p,final?"Uma nova experiência de jogo espera por você.":"Vamos preparar seu computador para jogar.",{232,400,816,34},hzMuted);
  for(int i=0;i<int(nativeRows.size());i++){
   auto q=nativeRow(i);bool sel=dashIndex==i;fill(r,q,sel?rlGreen:rlWhite);centerText(medium.p,nativeRows[i].label,q,sel?rlWhite:hzText);
  }
  SDL_Rect line{420,591,440,7};fill(r,line,hzEdge);fill(r,{line.x,line.y,line.w*wizardStep/14,line.h},rlGreen);
  centerText(small.p,"Etapa "+std::to_string(wizardStep)+" de 14",{420,599,440,20},hzMuted);
  if(nativeTask.valid())centerText(small.p,"Aguarde…",{420,630,440,20},hzMuted);
}
void drawWizardPage(){
 const char* icons[]={"game","globe","monitor","audio","controller","wifi","people","image","trophy","gauge","resume","chip","folder","game"};
 const int step=std::clamp(wizardStep,1,14);
 // Persistent structure with a focused explanation on the left and large targets on the right.
 for(int i=0;i<14;i++)fill(r,{88+79*i,101,74,5},i<step?rlGreen:hzEdge);
 txt(r,small.p,"Etapa "+std::to_string(step)+" de 14",88,122,rlGreen,450);
 SDL_Rect art{88,179,170,170};
 fill(r,art,{231,237,226,255});fill(r,{88,179,6,170},rlGreen);
 icon(r,icons[step-1],114,205,118,rlGreen,{231,237,226,255});
 txt(r,big.p,nativeTitle,88,374,hzText,520);
 if(nativeRows.empty()){txt(r,medium.p,"Preparando…",646,205,hzMuted,530);return;}
 auto& current=nativeRows[std::clamp(dashIndex,0,int(nativeRows.size())-1)];
 std::istringstream words(current.description);string w,line;int y=436;
 while(words>>w){string next=line.empty()?w:line+" "+w;int width=0,height=0;TTF_SizeUTF8(medium.p,next.c_str(),&width,&height);if(width>510&&!line.empty()){txt(r,medium.p,line,88,y,hzMuted,518);y+=34;line=w;if(y>602)break;}else line=next;}
 if(!line.empty()&&y<=602)txt(r,medium.p,line,88,y,hzMuted,518);
 for(int i=0;i<7&&nativeOffset+i<int(nativeRows.size());i++){
  auto& x=nativeRows[nativeOffset+i];auto q=nativeRow(i);bool sel=dashIndex==nativeOffset+i;
  auto bg=sel?rlGreen:rlWhite;auto fg=sel?rlWhite:hzText;
  fill(r,q,bg);if(!sel)fill(r,{q.x,q.y,q.w,2},hzEdge);
  if(x.value.empty())txt(r,medium.p,x.label,q.x+19,q.y+15,fg,q.w-52);
  else{txt(r,compactFont.p,x.label,q.x+19,q.y+7,fg,q.w-52);txt(r,small.p,x.value,q.x+19,q.y+33,sel?rlWhite:hzMuted,q.w-52);}
  if(x.kind=="page"||x.kind=="choice"||x.kind=="launch"||x.key=="wizard-next"){
   int cx=q.x+q.w-25,cy=q.y+q.h/2;
   if(x.kind=="choice"){lineDrawWizard(cx-6,cy-3,cx,cy+3,fg);lineDrawWizard(cx,cy+3,cx+6,cy-3,fg);}
   else{lineDrawWizard(cx-3,cy-6,cx+3,cy,fg);lineDrawWizard(cx+3,cy,cx-3,cy+6,fg);}
  }
 }
 if(nativeTask.valid()&&!nativeChoosing)txt(r,small.p,"Aguarde…",646,620,hzMuted,540);
}
void lineDrawWizard(int x1,int y1,int x2,int y2,SDL_Color c){SDL_SetRenderDrawColor(r,c.r,c.g,c.b,c.a);SDL_RenderDrawLine(r,x1,y1,x2,y2);}
void drawNative(){
 if(wizardHero()){drawWizardHero();return;}
 if(wizardPage()){drawWizardPage();}
 else {
 txt(r,titleFont.p,nativeTitle,88,105,hzText,1100);
 fill(r,{712,174,480,437},hzPanel);
 if(nativePage=="controller-test"&&!nativeRows.empty()){
  txt(r,medium.p,"Entrada dos controles",736,196,hzText,440);int y=242;
  for(int i=0;i<4;i++){auto found=pads.find(playerSlots[i].id);if(found==pads.end())continue;auto* c=found->second;
   txt(r,small.p,"P"+std::to_string(i+1)+"  "+string(SDL_GameControllerName(c)?SDL_GameControllerName(c):"Controle"),736,y,hzText,440);
   for(int j=0;j<15;j++)circle(r,744+j*27,y+36,7,SDL_GameControllerGetButton(c,SDL_GameControllerButton(j))?rlGreen:hzEdge);
   for(int j=0;j<4;j++){int value=SDL_GameControllerGetAxis(c,SDL_GameControllerAxis(j));int xx=738+j*110;fill(r,{xx,y+54,100,8},hzEdge);fill(r,{xx+48+int(value*46.0/32768.0),y+52,4,12},rlGreen);}
   y+=87;}
  if(pads.empty())txt(r,small.p,"Nenhum controle conectado",736,250,hzMuted,440);
 }

 if(nativeRows.empty()){centerText(medium.p,"Consultando sistema…",{88,174,610,51},hzMuted);for(int i=0;i<5;i++)circle(r,340+i*24,252,6,i==int((millis()/150)%5)?rlGreen:hzMuted);return;}
 for(int i=0;i<8&&nativeOffset+i<int(nativeRows.size());i++){
  auto& x=nativeRows[nativeOffset+i];auto q=nativeRow(i);bool sel=dashIndex==nativeOffset+i;
  fill(r,q,sel?rlGreen:(x.kind=="group"?hzPanel:rlWhite));
  auto raArt=raRowArt(x);int left=(x.kind=="item-hw"||x.kind=="item-sw")?28:16;
  if(!raArt.empty()){
   SDL_Rect pic{q.x+7,q.y+4,43,43};std::error_code ec;if(!fs::is_regular_file(raArt,ec)||!drawPicture(raArt,pic)){fill(r,pic,sel?hzLime:hzPanel);icon(r,"trophy",pic.x+7,pic.y+7,29,sel?rlWhite:rlGreen,sel?hzLime:hzPanel);}left=60;
  }
  profileText(small.p,x.label,{q.x+left,q.y+15,325-left+16,34},sel?rlWhite:hzText,{q.x+left,q.y+4,325-left+16,43},false,sel);
  int bars=-1;
  auto pct=x.value.find('%');auto dbm=x.value.find(" dBm");
  try{
   if(nativePage=="nm-connection-editor"&&pct!=string::npos){
    int n=std::clamp(std::stoi(x.value.substr(0,pct)),0,100);bars=(n+24)/25;
   }else if(nativePage=="blueman-manager"&&dbm!=string::npos){
    int n=std::stoi(x.value.substr(0,dbm));bars=n>=-60?4:n>=-72?3:n>=-85?2:1;
   }
  }catch(const std::exception&){}
  int earned=0,total=0;bool progress=raProgress(x,earned,total);
  if(x.kind=="slider"){
   int v=0;try{v=std::stoi(x.value);}catch(...){}if(sel&&nativeSliderValue>=0)v=nativeSliderValue;v=std::clamp(v,0,100);
   auto c=sel?rlWhite:rlGreen;fill(r,{431,q.y+22,184,7},sel?SDL_Color{112,153,78,255}:hzEdge);fill(r,{431,q.y+22,184*v/100,7},c);circle(r,431+184*v/100,q.y+25,7,c);txt(r,small.p,std::to_string(v)+"%",633,q.y+15,sel?rlWhite:hzText,54);
  }else if(!(x.kind=="page"&&x.value=="Abrir")){
   profileText(small.p,x.value,{q.x+343,q.y+(progress?5:15),bars>=0?202:std::min(226,q.w-373),34},sel?rlWhite:hzMuted,{q.x+343,q.y+4,std::min(226,q.w-373),43},false,sel);
  }
  if(progress){fill(r,{q.x+343,q.y+33,213,7},sel?hzLime:hzEdge);fill(r,{q.x+343,q.y+33,int(213*std::min(1.0,double(earned)/total)),7},sel?rlWhite:rlGreen);}
  if(bars>=0){
   for(int j=0;j<4;j++){int h=6+j*5;fill(r,{q.x+566+j*8,q.y+37-h,6,h},j<bars?(sel?rlWhite:rlGreen):(sel?hzMuted:hzEdge));}
  }
  if(x.kind=="page"||(x.kind=="group"&&!((x.key=="group:hw"&&hardwareExpanded)||(x.key=="group:sw"&&driversExpanded)))){int cx=q.x+q.w-22,cy=q.y+25;auto c=sel?rlWhite:hzMuted;SDL_SetRenderDrawColor(r,c.r,c.g,c.b,255);SDL_RenderDrawLine(r,cx-3,cy-5,cx+2,cy);SDL_RenderDrawLine(r,cx+2,cy,cx-3,cy+5);}
  if(x.kind=="choice"||(x.kind=="group"&&((x.key=="group:hw"&&hardwareExpanded)||(x.key=="group:sw"&&driversExpanded)))){int cx=q.x+q.w-22,cy=q.y+25;auto c=sel?rlWhite:hzMuted;SDL_SetRenderDrawColor(r,c.r,c.g,c.b,255);SDL_RenderDrawLine(r,cx-5,cy-2,cx,cy+3);SDL_RenderDrawLine(r,cx,cy+3,cx+5,cy-2);}
 }
 if(nativeRows.size()>8){auto q=nativeScrollTrack();fill(r,q,hzEdge);fill(r,scrollThumb(q,int(nativeRows.size()),8,nativeOffset),rlGreen);}
 if(nativePage=="controller-test")return;
 auto& x=nativeRows[std::clamp(dashIndex,0,int(nativeRows.size())-1)];
 txt(r,medium.p,nativeTask.valid()&&(x.key=="refresh"||x.key=="scan")?(nativePage=="nm-connection-editor"?"Buscando redes…":"Buscando dispositivos…"):nativePage=="first-run"?"Etapa "+std::to_string(wizardStep)+" de 14":nativePage.rfind("ra-games",0)==0?"Jogo selecionado":nativePage.rfind("ra-game:",0)==0?"Detalhes da conquista":nativePage=="retrolinux-hardware"?"Detalhes":"Configuração atual",736,196,hzText,440);
 if(nativePage=="first-run"){
  fill(r,{736,239,430,7},hzEdge);fill(r,{736,239,430*wizardStep/14,7},rlGreen);
 }
 profileText(compactFont.p,x.label,{736,262,440,30},hzText,{736,256,440,38});
 profileText(medium.p,x.kind=="group"?((x.key=="group:hw"?hardwareExpanded:driversExpanded)?"Recolher":"Expandir"):x.kind=="page"&&x.value=="Abrir"?"":x.kind=="slider"&&nativeSliderValue>=0?std::to_string(nativeSliderValue)+"%":x.value,{736,306,440,32},rlGreen,{736,300,440,38});
 // Word-wrap descriptions in a bounded number of lines.
 auto raArt=raRowArt(x);std::error_code raEc;if(!raArt.empty()&&fs::is_regular_file(raArt,raEc))drawPicture(raArt,{1080,330,84,84});
 std::istringstream words(x.description);string w,line;int y=raArt.empty()?380:426;
 while(words>>w){int a=0,b=0;string c=line.empty()?w:line+" "+w;TTF_SizeUTF8(small.p,c.c_str(),&a,&b);if(a>420&&!line.empty()){txt(r,small.p,line,736,y,hzMuted,430);y+=29;line=w;if(y>580)break;}else line=c;}if(!line.empty()&&y<=580)txt(r,small.p,line,736,y,hzMuted,430);
 if(nativePage.rfind("save:States:",0)==0&&!nativeEditing&&!nativeChoosing&&std::any_of(nativeRows.begin(),nativeRows.end(),[](const auto& q){return q.label=="Captura do estado";})){
  auto dir=root.parent_path();if(activeProfile!="default")dir=dir/"Perfis"/activeProfile;auto path=dir/"States"/decode(nativePage.substr(12));path+= ".png";
  std::error_code ec;if(fs::is_regular_file(path,ec)&&!fs::is_symlink(path,ec))drawPicture(path,{810,445,302,150});
 }
 }
 if(nativeEditing){fill(r,{735,502,430,107},rlWhite);txt(r,small.p,nativeSecret?string(nativeText.size(),'*'):nativeText+" |",749,517,hzText,400);
  fill(r,{749,549,192,36},rlGreen);centerText(small.p,"Salvar • Enter",{749,549,192,36},rlWhite);
  fill(r,{951,549,198,36},hzPanel);centerText(small.p,"Cancelar • Esc",{951,549,198,36},hzText);
  if(nativeSecret)txt(r,small.p,(SDL_GetModState()&KMOD_CAPS)?"Caps Lock: ATIVADO":"Caps Lock: desativado",749,588,hzText,400);
 }
 if(nativeChoosing){
  auto q=nativeDropdown();if(microStart){SDL_Rect clip=q;clip.h=std::max(1,int(q.h*ease(double(millis()-microStart)/180.0)));SDL_RenderSetClipRect(r,&clip);}SDL_SetRenderDrawBlendMode(r,SDL_BLENDMODE_BLEND);fill(r,{q.x+5,q.y+6,q.w,q.h},{22,32,19,85});SDL_SetRenderDrawBlendMode(r,SDL_BLENDMODE_NONE);
  fill(r,q,hzEdge);fill(r,{q.x+2,q.y+2,q.w-4,q.h-4},rlWhite);
  if(nativeOptions.empty())txt(r,small.p,nativeTask.valid()?"Carregando opções…":"Nenhuma opção disponível",q.x+15,q.y+15,hzMuted,q.w-28);
  for(int i=0;i<6&&nativeOptionOffset+i<int(nativeOptions.size());i++){auto& o=nativeOptions[nativeOptionOffset+i];auto a=nativeOptionRect(i);bool sel=nativeOptionOffset+i==nativeOption;fill(r,a,sel?rlGreen:rlWhite);auto c=sel?rlWhite:hzMuted;circle(r,a.x+19,a.y+21,8,c);circle(r,a.x+19,a.y+21,6,sel?rlGreen:rlWhite);if(o.value=="Atual")circle(r,a.x+19,a.y+21,4,sel?rlWhite:rlGreen);profileText(small.p,o.label,{a.x+36,a.y+11,a.w-48,30},sel?rlWhite:hzText,a,false,sel);}
  if(nativeOptions.size()>6){auto t=nativeOptionTrack();fill(r,t,hzEdge);fill(r,scrollThumb(t,int(nativeOptions.size()),6,nativeOptionOffset),rlGreen);}SDL_RenderSetClipRect(r,nullptr);
 }

 if(nativeTask.valid()&&!nativeChoosing&&!wifiPending&&!wizardPage()){
  SDL_SetRenderDrawBlendMode(r,SDL_BLENDMODE_BLEND);fill(r,{0,0,1280,720},{20,30,24,105});SDL_SetRenderDrawBlendMode(r,SDL_BLENDMODE_NONE);
  fill(r,{315,245,650,220},hzPanel);
  centerText(titleFont.p,nativeAction=="full-diagnostic"?"Executando diagnóstico completo":nativeAction=="export-full"?"Gerando relatório":"Consultando sistema…",{335,265,610,50},hzText);
  for(int i=0;i<5;i++)circle(r,592+i*24,355,7,i==int((millis()/150)%5)?rlGreen:hzMuted);
  centerText(small.p,nativeAction=="full-diagnostic"?"Hardware, drivers e benchmark • aguarde": "Aguarde a conclusão da operação.",{335,385,610,40},hzText);
 }
 if(wifiPending||wifiUntil){
  SDL_SetRenderDrawBlendMode(r,SDL_BLENDMODE_BLEND);fill(r,{0,0,1280,720},{20,30,24,120});SDL_SetRenderDrawBlendMode(r,SDL_BLENDMODE_NONE);
  fill(r,{315,245,650,220},hzPanel);
  centerText(titleFont.p,wifiPending?"Tentando conectar…":wifiStatus,{335,265,610,50},wifiPending?hzText:wifiOK?rlGreen:SDL_Color{185,48,48,255});
  if(wifiPending){for(int i=0;i<5;i++)circle(r,592+i*24,355,7,i==int((millis()/150)%5)?rlGreen:hzMuted);centerText(small.p,"Aguarde a autenticação e obtenção do endereço IP.",{335,385,610,40},hzText);}
  else centerText(small.p,wifiDetail,{335,345,610,70},hzText);
 }
}
struct AppEntry{string name,url,icon,engine;};
std::vector<AppEntry> appEntries;
int appearingApp=-1;uint64_t appAppearStart=0;
bool appEditing=false;int appStage=0,appEditIndex=-1;string appText,appName,appURL;int appEngine=0;
SDL_Rect appTile(int i)const{return {80+(i%5)*224,130+(i/5)*157,218,147};}
void loadApps(){appsDirty=true;
 appEntries={{"Jogos","catalog","game","webkit"},{"Navegador","home","globe","browser"},{"YouTube","https://www.youtube.com","globe","firefox"},{"Netflix","https://www.netflix.com","globe","firefox"},{"Steam","","game","steam"},{"Downloads","","folder","downloads"}};
 std::ifstream f(configBase()/"apps.tsv");string l;
 while(appEntries.size()<14&&std::getline(f,l)){std::istringstream fields(l);string n,u,e,i;std::getline(fields,n,'\t');std::getline(fields,u,'\t');std::getline(fields,e,'\t');std::getline(fields,i,'\t');if(!n.empty()&&!u.empty())appEntries.push_back({decode(n),decode(u),i=="game"||i=="trophy"||i=="folder"?i:"globe",e=="firefox"?"firefox":"webkit"});}
 appEntries.push_back({"Adicionar app","","plus",""});
}
void saveApps(){appsDirty=true;string data;for(size_t i=6;i+1<appEntries.size();i++)data+=encode(appEntries[i].name)+"\t"+encode(appEntries[i].url)+"\t"+appEntries[i].engine+"\t"+appEntries[i].icon+"\n";if(!writeLocal(configBase()/"apps.tsv",data)){notify("Não foi possível salvar os aplicativos");return;}
  string path=(configBase()/"apps.tsv").string();char* args[]={const_cast<char*>("retrolinux-webapp"),const_cast<char*>("--sync"),path.data(),nullptr};pid_t p=-1;int rc=posix_spawnp(&p,args[0],nullptr,nullptr,args,environ);int st=0;if(rc||waitpid(p,&st,0)!=p||!WIFEXITED(st)||WEXITSTATUS(st))notify("Falha ao registrar aplicativos");else notify("Aplicativos atualizados");}
void finishApp(){
 if(appStage==0){appName=appText;appText=appEditIndex>=6?appEntries[appEditIndex].url:"https://";appStage=1;return;}
 if(appStage==1){if(appName.empty()||!(appText.rfind("https://",0)==0||appText.rfind("http://",0)==0)){status="Informe um nome e um endereço HTTP(S).";return;}appURL=appText;appEngine=(appEditIndex>=6&&appEntries[appEditIndex].engine=="firefox")||appURL.find("web.whatsapp.com")!=string::npos?1:0;appStage=2;keyboardLatched=false;SDL_StopTextInput();return;}
 if(appStage==2&&(appEditIndex>=6||appEntries.size()<15)){AppEntry a{appName,appURL,appEditIndex>=6?appEntries[appEditIndex].icon:"globe",appEngine?"firefox":"webkit"};if(appEditIndex>=6)appEntries[appEditIndex]=a;else {appEntries.insert(appEntries.end()-1,a);appearingApp=int(appEntries.size())-2;appAppearStart=millis();dashIndex=appearingApp;}saveApps();}
 appEditing=false;keyboardLatched=false;SDL_StopTextInput();appText.clear();
}
void editApp(){if(dashIndex<6||dashIndex>=int(appEntries.size())-1)return;openNative("app:"+std::to_string(dashIndex-6),"Gerenciar aplicativo");}
void activateApp(){
 if(appEntries.empty())loadApps();auto a=appEntries[std::clamp(dashIndex,0,int(appEntries.size())-1)];
 if(a.engine.empty()){beginMicro();keyboardIndex=0;keyboardAxis=0;keyboardShift=false;appEditing=true;keyboardLatched=usingPad;appEditIndex=-1;appStage=0;appText.clear();SDL_StartTextInput();}
 else if(a.engine=="browser")start({"retrolinux-app","browser"});
 else if(a.engine=="downloads")openNative("downloads","Central de downloads");
 else if(a.engine=="steam")start({"retrolinux-steam"});
 else start({"retrolinux-webapp",a.engine,a.url,a.name});
}
void drawApps(){
 if(appEntries.empty())loadApps();
 for(int i=0;i<int(appEntries.size());i++){auto& a=appEntries[i];auto q=appTile(i);
  if(i==appearingApp&&appAppearStart&&uiMode!="max"){
   double t=ease(double(millis()-appAppearStart)/360.0);if(t<1.0){SDL_Rect clip=interpolate({q.x+q.w/2,q.y+q.h/2,0,0},q,t);SDL_RenderSetClipRect(r,&clip);iconTile(q,a.name,a.icon=="plus"?"install":a.icon,dashIndex==i,false);SDL_RenderSetClipRect(r,nullptr);continue;}else appAppearStart=0;
  }
  iconTile(q,a.name,a.icon=="plus"?"install":a.icon,dashIndex==i,false);}
 if(appEditing&&appStage==2){fill(r,{340,240,600,210},hzPanel);txt(r,medium.p,"Instalar aplicativo • escolher motor",365,265,hzText);for(int i=0;i<2;i++){fill(r,{365,315+45*i,550,42},appEngine==i?rlGreen:rlWhite);txt(r,small.p,i?"Firefox (app independente)":"WebKit (app leve)",380,326+45*i,appEngine==i?rlWhite:hzText);}txt(r,small.p,"Enter / A: confirmar  •  Esc / B: cancelar",365,415,hzMuted);}
 else if(appEditing){fill(r,{340,250,600,190},hzPanel);txt(r,medium.p,appStage?"Endereço do site":"Nome do aplicativo",365,270,hzText);fill(r,{365,335,550,54},rlWhite);txt(r,medium.p,appText+" |",380,346,hzText,521);txt(r,small.p,"Enter: continuar  •  Esc: cancelar",365,406,hzMuted);if(appEditIndex>=6&&appStage==0)txt(r,small.p,"F2: excluir   F5 / F8: mover",365,430,hzMuted);}
}
// Single-choice gallery. The 64 icons share a single 256x256 texture.
int avatarProfileIndex=0;string avatarEditingId="default";bool avatarChoosing=false;
SDL_Rect avatarOptionRect(int i)const{return {88+(i%8)*78,133+(i/8)*62,72,58};}
void openAvatar(){
 if(dashIndex<0||dashIndex>=int(profiles.size()))return;
 beginMotion(1);avatarProfileIndex=dashIndex;avatarEditingId=profiles[dashIndex].id;screen=8;dashIndex=emblemValue(avatarEditingId);dirty=true;
}
void avatarMove(int dx,int dy){int row=dashIndex/8,col=dashIndex%8;dashIndex=std::clamp(row+dy,0,7)*8+std::clamp(col+dx,0,7);dirty=true;}
void activateAvatar(){saveAvatar();}
void returnWizardEmblem(){
 wizardEmblem=false;beginMotion(-1);screen=7;nativePage="first-run";nativeTitle="Personalize seu perfil";dashIndex=nativeOffset=0;nativeRows.clear();requestNative();dirty=true;
}
void saveAvatar(){
 if(!validProfile(avatarEditingId)||dashIndex<0||dashIndex>=64)return;
 if(!writeLocal(configBase()/"profiles"/avatarEditingId/"emblem",std::to_string(dashIndex)+"\n")){notify("Não foi possível salvar o emblema");return;}
 avatarCache[avatarEditingId]=dashIndex;if(wizardEmblem){returnWizardEmblem();notify("Emblema salvo");return;}beginMotion(-1);screen=5;dashIndex=avatarProfileIndex;notify("Emblema salvo");dirty=true;
}
void drawAvatarEditor(){
 int selected=std::clamp(dashIndex,0,63),current=emblemValue(avatarEditingId);
 txt(r,titleFont.p,"Escolha seu emblema",88,88,hzText,620);
 for(int i=0;i<64;i++){
  auto q=avatarOptionRect(i);bool focus=i==selected;
  if(focus){fill(r,{q.x-2,q.y-2,q.w+4,q.h+4},hzLime);fill(r,q,rlGreen);}
  else fill(r,q,rlWhite);
  emblem(i,{q.x+9,q.y+1,54,54});
  if(i==current){circle(r,q.x+q.w-8,q.y+q.h-8,6,focus?rlWhite:rlGreen);circle(r,q.x+q.w-8,q.y+q.h-8,3,focus?rlGreen:rlWhite);}
 }
 fill(r,{754,133,438,492},hzPanel);
 centerText(small.p,"Prévia do perfil",{778,151,390,28},hzMuted);
 emblem(selected,{829,187,288,288});
 centerText(medium.p,emblems::names[selected],{770,486,406,34},hzText);
 centerText(small.p,selected==current?"Emblema atual":"Emblema "+std::to_string(selected+1)+" de 64",{770,532,406,20},hzMuted);
 fill(r,{835,554,320,50},rlGreen);centerText(small.p,"Salvar emblema",{835,554,320,50},rlWhite);
}

void drawNativeModal(){
 if(!nativeModalActive())return;
 bool video=nativeModalKey=="display-confirm",factory=nativeModalKey=="factory-reset";
 SDL_SetRenderDrawBlendMode(r,SDL_BLENDMODE_BLEND);fill(r,{0,0,1280,720},{10,20,14,155});SDL_SetRenderDrawBlendMode(r,SDL_BLENDMODE_NONE);
 fill(r,{365,177,550,430},hzBg);fill(r,{365,177,550,82},hzPanel);
 icon(r,video?"monitor":factory?"diag":"refresh",397,195,42,factory?SDL_Color{169,50,42,255}:rlGreen,hzPanel);
 txt(r,medium.p,nativeModalTitle,456,204,hzText,430);
 string question=video?"Manter a alteração de vídeo?":factory?"Restaurar de fábrica?":nativeModalKey=="calibrate"?"Deseja recalibrar o hardware?":"Deseja restaurar os padrões?";
 centerText(titleFont.p,question,{390,video?267:272,500,46},hzText);
 if(video){
  centerText(medium.p,nativeModalBefore+"  →  "+nativeModalAfter,{390,314,500,30},hzText);
  centerText(small.p,"Retorno automático em",{390,351,500,25},hzMuted);
  int n=int((resolutionPending>millis()?resolutionPending-millis():0)+999)/1000;
  centerText(titleFont.p,std::to_string(n)+" s",{390,377,500,44},rlGreen);
  fill(r,{400,426,480,4},hzEdge);fill(r,{400,426,48*std::clamp(n,0,10),4},rlGreen);
 }else if(factory){
  centerText(small.p,"Jogos, saves, perfis, contas, apps e configurações",{390,328,500,28},hzText);
  centerText(small.p,"do RetroLinux serão apagados.",{390,353,500,28},hzText);
  centerText(small.p,"Esta ação não pode ser desfeita.",{390,387,500,28},{169,50,42,255});
 }else if(nativeModalKey=="calibrate"){
  centerText(small.p,"O perfil voltará para Automático e o",{390,347,500,28},hzMuted);
  centerText(small.p,"renderizador para Software.",{390,375,500,28},hzMuted);
 }else centerText(small.p,"Jogos, saves, perfis e contas serão preservados.",{390,355,500,40},hzMuted);
 for(int i=0;i<2;i++){SDL_Rect q{400+i*246,video?445:435,234,64};bool sel=nativeModalSelection==i;fill(r,q,sel?rlGreen:hzPanel);centerText(medium.p,video?(i==0?"Manter":"Retornar"):(i==0?"Não":"Sim"),q,sel?rlWhite:hzText);}
 txt(r,small.p,video?"A / Enter: selecionar   •   B / Esc: retornar":"A / Enter: selecionar   •   B / Esc: cancelar",400,560,hzMuted,490);
}
