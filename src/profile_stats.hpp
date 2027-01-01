// Included in Menu. Cached per profile; no renderer or background service.
struct StatsGame{string name;int console=-1;long long seconds=0,count=0,last=0;};
struct ProfileStats{
 long long seconds=0,sessions=0,created=0,coSeconds=0,coSessions=0,raAt=0,awards=0,hard=0,soft=0;
 bool raAvailable=false;std::array<long long,10> consoles{};
 std::vector<StatsGame> games,recent;std::map<string,long long> months;
};
std::map<string,ProfileStats> statsCache;
int statsOriginIndex=0;string statsProfileId="default";
static string timeLabel(long long n){n=std::max(0LL,n);return n>=3600?std::to_string(n/3600)+"h "+(n%3600/60<10?"0":"")+std::to_string(n%3600/60)+"min":std::to_string(n/60)+"min";}
static string dateLabel(long long n){if(n<=0)return "Não registrado";std::time_t t=n;std::tm tm{};if(!localtime_r(&t,&tm))return "Não registrado";char s[24];std::strftime(s,sizeof(s),"%d/%m/%Y",&tm);return s;}
ProfileStats readStats(const string& pid){
 ProfileStats st;auto base=configBase()/"profiles"/pid;
 std::ifstream h(base/"history.tsv");string l;
 while(std::getline(h,l)){
  std::istringstream in(l);string k,last,seconds,count;if(!std::getline(in,k,'\t')||!std::getline(in,last,'\t')||!std::getline(in,seconds,'\t')||!std::getline(in,count,'\t'))continue;
  try{
   StatsGame g;g.last=std::stoll(last);g.seconds=std::stoll(seconds);g.count=std::stoll(count);if(g.count<=0||g.seconds<0||g.seconds>1000000000000LL||g.count>1000000000)continue;
   auto dec=decode(k);auto sep=dec.find(':');if(sep==string::npos)continue;auto con=dec.substr(0,sep);
   for(int i=0;i<consoleCount;i++)if(systems[i].folder==con)g.console=i;g.name=fs::path(dec.substr(sep+1)).stem().string();if(g.name.empty())continue;
   st.seconds+=g.seconds;st.sessions+=g.count;if(g.console>=0)st.consoles[g.console]+=g.seconds;st.games.push_back(g);
  }catch(...){}
 }
 {std::ifstream co(base/"multiplayer.tsv");string line;while(std::getline(co,line)){std::istringstream in(line);string key,val,stamp;if(std::getline(in,key,'\t')&&std::getline(in,val,'\t')&&std::getline(in,stamp,'\t'))try{auto secs=std::stoll(val);if(secs>=0&&secs<=86400){st.coSeconds+=secs;st.coSessions++;}}catch(...){}}}
 std::sort(st.games.begin(),st.games.end(),[](auto&a,auto&b){return a.seconds==b.seconds?a.name<b.name:a.seconds>b.seconds;});
 st.recent=st.games;std::sort(st.recent.begin(),st.recent.end(),[](auto&a,auto&b){return a.last>b.last;});
 std::ifstream m(base/"play-months.tsv");string month;long long secs;while(m>>month>>secs)if(month.size()==7&&month[4]=='-'&&secs>=0&&secs<1000000000000LL)st.months[month]=secs;
 try{st.created=std::stoll(readLine(base/"created-at"));}catch(...){}
 // Cache is accepted only when it belongs to this profile's linked RA account.
 auto cfg=pid=="default"?configBase().parent_path()/"retroarch/retroarch.cfg":base/"retroarch.cfg";
 string user;std::ifstream c(cfg);while(std::getline(c,l))if(l.rfind("cheevos_username",0)==0){auto a=l.find('"'),b=l.rfind('"');if(a!=string::npos&&b>a)user=l.substr(a+1,b-a-1);}
 std::ifstream ra(base/"ra-stats.tsv");string saved;std::getline(ra,saved,'\t');
 auto lower=[](string v){for(auto& x:v)x=char(std::tolower((unsigned char)x));return v;};
 if(!user.empty()&&lower(saved)==lower(user)&&ra>>st.raAt>>st.awards>>st.hard>>st.soft&&st.raAt>0&&st.awards>=-1&&st.hard>=0&&st.soft>=0)st.raAvailable=true;
 return st;
}
ProfileStats& profileStats(const string& id){auto it=statsCache.find(id);if(it==statsCache.end())it=statsCache.emplace(id,readStats(id)).first;return it->second;}
string favoriteConsole(const ProfileStats& st){if(st.games.empty())return "—";auto it=std::max_element(st.consoles.begin(),st.consoles.end());return *it>0?systems[it-st.consoles.begin()].name:"—";}
void openStats(){if(dashIndex<0||dashIndex>=int(profiles.size()))return;beginMotion(1);statsProfileId=profiles[dashIndex].id;statsOriginIndex=dashIndex;screen=9;dirty=true;}
void statKpi(SDL_Rect q,const string& label,const string& value){fill(r,q,rlWhite);txt(r,small.p,label,q.x+12,q.y+9,hzMuted,q.w-24);txt(r,medium.p,value,q.x+12,q.y+31,rlGreen,q.w-24);}
void drawProfileStats(const string& id,const string& name){
 fill(r,{664,159,527,455},hzPanel);
 const bool existing=dashIndex>=0&&dashIndex<int(profiles.size());
 if(!existing){
  txt(r,titleFont.p,"Novo perfil",681,184,hzText,492);
  txt(r,medium.p,"Crie um perfil local ou use o visitante.",681,244,hzMuted,492);
  auto q=profileAction(3);fill(r,q,rlGreen);centerText(small.p,"Criar novo perfil",q,rlWhite);
  return;
 }
 auto& st=profileStats(id);
 emblem(emblemValue(id),{681,174,86,86});profileText(medium.p,name,{783,184,390,32},hzText,{783,174,390,48});
 txt(r,small.p,id==activeProfile?"Perfil ativo":"Perfil disponível",784,221,rlGreen,380);
 for(int i=0;i<3;i++)statKpi({681+i*166,269,160,64},i==0?"Tempo de jogo":i==1?"Jogos":"Sessões",i==0?timeLabel(st.seconds):i==1?std::to_string(st.games.size()):std::to_string(st.sessions));
 auto label=[&](int y,const string& a,const string& b){txt(r,small.p,a,685,y,hzMuted,162);txt(r,small.p,b,852,y,hzText,320);};
 label(348,"Jogo favorito",st.games.empty()?"—":st.games[0].name);
 label(375,"Console favorito",favoriteConsole(st));
 label(402,"Último jogo",st.recent.empty()?"—":st.recent[0].name);
 label(429,"Multiplayer local",timeLabel(st.coSeconds)+" • "+std::to_string(st.coSessions)+" sessões");
 label(456,"Conquistas consultadas",st.raAvailable&&st.awards>=0?std::to_string(st.awards):"Não sincronizado");
 label(483,"Pontos HC / SC",st.raAvailable?std::to_string(st.hard)+" / "+std::to_string(st.soft):"—");
 const char* labels[]={"Editar perfil","Alterar emblema","Estatísticas","Usar perfil"};
 for(int i=0;i<4;i++){auto q=profileAction(i);bool disabled=!existing&&(i==1||i==2);bool highlighted=!disabled&&(i==3||profileActionHover==i);fill(r,q,highlighted?rlGreen:rlWhite);centerText(small.p,labels[i],q,disabled?hzMuted:highlighted?rlWhite:hzText);}
}
void drawStatsDetails(){
 auto& st=profileStats(statsProfileId);string name="Jogador";for(auto&p:profiles)if(p.id==statsProfileId)name=p.name;
 profileText(titleFont.p,"Estatísticas de "+name,{88,91,1100,46},hzText,{88,86,1100,51});
 statKpi({88,143,266,66},"Tempo registrado",timeLabel(st.seconds));statKpi({363,143,266,66},"Jogos diferentes",std::to_string(st.games.size()));statKpi({638,143,266,66},"Sessões concluídas",std::to_string(st.sessions));statKpi({913,143,279,66},"Conquistas consultadas",st.raAvailable&&st.awards>=0?std::to_string(st.awards):"Não sincronizado");
 fill(r,{88,221,410,409},hzPanel);fill(r,{508,221,344,409},hzPanel);fill(r,{862,221,330,409},hzPanel);
 txt(r,medium.p,"Tempo por console",105,235,hzText,380);long long max=std::max(1LL,*std::max_element(st.consoles.begin(),st.consoles.end()));
 std::vector<int> order;for(int i=0;i<consoleCount;i++)order.push_back(i);std::stable_sort(order.begin(),order.end(),[&](int a,int b){return st.consoles[a]>st.consoles[b];});
 for(int j=0;j<consoleCount;j++){int i=order[j],y=280+j*32;txt(r,small.p,systems[i].name,105,y,hzText,170);fill(r,{276,y+5,123,12},rlWhite);int w=int(123.*st.consoles[i]/max);if(w)fill(r,{276,y+5,w,12},rlGreen);txt(r,small.p,timeLabel(st.consoles[i]),406,y,hzMuted,82);}
 txt(r,medium.p,"Mais jogados",525,235,hzText,310);
 if(st.games.empty())txt(r,small.p,"Nenhum jogo registrado",525,281,hzMuted,310);
 for(int i=0;i<std::min(5,int(st.games.size()));i++){auto& g=st.games[i];int y=278+i*40;txt(r,small.p,std::to_string(i+1)+". "+g.name,525,y,hzText,308);txt(r,small.p,timeLabel(g.seconds),525,y+19,hzMuted,300);}
 txt(r,medium.p,"Recentes",525,494,hzText,310);
 for(int i=0;i<std::min(3,int(st.recent.size()));i++){auto& g=st.recent[i];txt(r,small.p,g.name,525,532+i*27,hzText,307);}
 txt(r,medium.p,"Horas por mês",879,235,hzText,296);
 if(st.months.empty())txt(r,small.p,"Sem registros mensais",879,281,hzMuted,290);
 long long mm=1;std::vector<std::pair<string,long long>> months(st.months.begin(),st.months.end());if(months.size()>6)months.erase(months.begin(),months.end()-6);for(auto&m:months)mm=std::max(mm,m.second);
 for(int i=0;i<int(months.size());i++){auto&m=months[i];int y=281+i*39;txt(r,small.p,m.first,879,y,hzText,105);fill(r,{973,y+6,117,12},rlWhite);int w=int(117.*m.second/mm);if(w)fill(r,{973,y+6,w,12},rlGreen);txt(r,small.p,timeLabel(m.second),1095,y,hzMuted,88);}
 txt(r,small.p,"Multiplayer: "+timeLabel(st.coSeconds)+" • "+std::to_string(st.coSessions)+" sessões",879,541,hzMuted,294);
 txt(r,small.p,st.raAvailable?"RA atualizado: "+dateLabel(st.raAt):"RA: sincronize em Conquistas.",879,574,hzMuted,296);
}
