// SPDX-License-Identifier: GPL-3.0-or-later
#include "expedition.hpp"
#include "state.hpp"
#include "expedition_balance.hpp"
#include "modes_ext.hpp"
#include <algorithm>
#include <cmath>
#include <queue>
#include <unordered_set>
namespace {
using namespace expedition_balance;
int sq(int n){return n*n;}
int dist(int x,int y,int xx,int yy){return sq(x-xx)+sq(y-yy);}
constexpr int CYCLE=expedition_balance::ReconWindowMs,COIN=Expedition::COIN_KIND,POPULATION_MULTIPLIER=expedition_balance::MaxPopulationMultiplier;

constexpr auto prices=expedition_balance::UpgradePrice;
}
unsigned Expedition::random(unsigned n){rng^=rng<<13;rng^=rng>>17;rng^=rng<<5;return n?rng%n:0;}
bool Expedition::reachable(const State& s,int x,int y,int xx,int yy)const{
 int n=std::max(std::abs(xx-x),std::abs(yy-y));for(int i=0;i<=n;i++)if(s.map->isWall(n?x+(xx-x)*i/n:x,n?y+(yy-y)*i/n:y))return false;return true;
}
bool Expedition::spot(State& s,int& x,int& y,int r,int away,int sector){
 for(int attempt=0;attempt<8192;attempt++){
  x=int(random(s.map->width-2*r))+r;y=int(random(s.map->height-2*r))+r;
  if(sector>=0){int nearest=-1,best=INT32_MAX;for(int t=0;t<s.teamCount;t++){int d=s.operations->travelDistanceAt(s,birthDistances[t],x,y);if(d>=0&&d<best){best=d;nearest=t;}}if(nearest!=sector||best<80||best>800)continue;}
  bool valid=true;for(int dy=-r;dy<=r&&valid;dy++)for(int dx=-r;dx<=r;dx++)if(s.map->isWall(x+dx,y+dy)||s.field[x+dx][y+dy]){valid=false;break;}
  if(!valid)continue;
  for(int t=0;t<s.teamCount;t++)if(dist(x,y,s.birthX[t],s.birthY[t])<sq(away)){valid=false;break;}
  for(const auto& o:obstacles)if(!o.removed&&dist(x,y,o.x,o.y)<sq(r+o.radius+8))valid=false;
  for(const auto& p:s.operations->sites)if(dist(x,y,p.x,p.y)<sq(r+50))valid=false;
  if(valid){for(int t=0;t<s.teamCount;t++)if(!birthDistances[t].empty()&&s.operations->travelDistanceAt(s,birthDistances[t],x,y)<0){valid=false;break;}}
  if(valid)return true;
 }return false;
}
Expedition::Expedition(State& s,int seed):duration(s.teamCount*CYCLE*2),rng(uint32_t(seed)^0x192de37bu){
 if(!rng)rng=1;for(int t=0;t<s.teamCount;t++)seats[t].bot=t!=s.me;
 s.operations->configure(s,2);
 for(int t=0;t<s.teamCount;t++)birthDistances[t]=s.operations->travelDistances(s,s.birthX[t],s.birthY[t]);
 // One production and one attack site; solid-clear footprints reject narrow bridges.
 for(int type=0;type<2;type++){int bestX=-1,bestY=-1;float best=1e9f;
  for(int candidate=0;candidate<24;candidate++){int x=0,y=0;if(!spot(s,x,y,38,170))break;int nearest=INT32_MAX,farthest=0,total=0;for(int t=0;t<s.teamCount;t++){int d=s.operations->travelDistanceAt(s,birthDistances[t],x,y);nearest=std::min(nearest,d);farthest=std::max(farthest,d);total+=d;}float value=(farthest-nearest)/float(std::max(1,total/s.teamCount))+.0001f*farthest;if(value<best){best=value;bestX=x;bestY=y;}}
  if(bestX>=0){Operations::Site site;site.x=bestX;site.y=bestY;s.operations->sites.push_back(site);}}
 for(int i=0;i<s.teamCount*4;i++){int x=0,y=0;if(spot(s,x,y,10,75)&&s.map->temporaryObstacle(x,y,5,true))obstacles.push_back({++sequence,x,y,5,120,0,-1,false});}
 spawnLoot(s);nextLoot=expedition_balance::LootEveryMs;
}
bool Expedition::frozen(const Dot& d)const{return d.freezeUntil>clock;}
bool Expedition::inHome(const State& s,const Dot& d)const{return dist(d.x,d.y,s.birthX[d.team],s.birthY[d.team])<=sq(HOME_RADIUS);}
int Expedition::reconSeat(const State& s)const{
 // The fixed schedule does not reshuffle on elimination/disconnection: equal
 // scheduled opportunities and the cutoff remain stable. Dead seats are skipped
 // for display only; their window is not given to another player.
 int t=(clock/CYCLE)%s.teamCount;return s.players[t].score>0?t:-1;
}
bool Expedition::enemyVisible(const State& s,int viewer,int x,int y,bool mini)const{
 if(viewer<0||viewer>=s.teamCount)return false;
 if(mini)return reconSeat(s)==viewer;
 if(sightClock!=clock)refreshSight(s);
 const auto& bounds=sightBounds[viewer];
 if(x<bounds[0]-SIGHT||y<bounds[1]-SIGHT||x>bounds[2]+SIGHT||y>bounds[3]+SIGHT)return false;
 // Closest cells first: identical radius/occlusion result, but avoid tracing
 // 144-cell rays to distant scouts before finding an adjacent friendly particle.
 int bx=x/32,by=y/32,range=(SIGHT+31)/32;
 for(int ring=0;ring<=range;ring++)for(int dy=-ring;dy<=ring;dy++)for(int dx=-ring;dx<=ring;dx++){
  if(std::max(std::abs(dx),std::abs(dy))!=ring)continue;
  int cx=bx+dx,cy=by+dy;if(cx<0||cy<0||cx>=sightCols||cy>=sightRows)continue;
  for(int i=sightHeads[(viewer*sightRows+cy)*sightCols+cx];i>=0;i=scouts[i].next){const auto& p=scouts[i];if(dist(p.x,p.y,x,y)<=sq(SIGHT)&&reachable(s,p.x,p.y,x,y))return true;}
 }
 return false;
}
void Expedition::refreshSight(const State& s)const{
 sightCols=(s.map->width+31)/32;sightRows=(s.map->height+31)/32;sightHeads.assign(s.teamCount*sightCols*sightRows,-1);scouts.clear();scouts.reserve(s.dots.size());
 for(auto& b:sightBounds)b={{INT32_MAX/2,INT32_MAX/2,INT32_MIN/2,INT32_MIN/2}};
 for(auto d:s.dots){auto& bound=sightBounds[d->team];bound[0]=std::min(bound[0],int(d->x));bound[1]=std::min(bound[1],int(d->y));bound[2]=std::max(bound[2],int(d->x));bound[3]=std::max(bound[3],int(d->y));int b=(d->team*sightRows+d->y/32)*sightCols+d->x/32;scouts.push_back({d->x,d->y,sightHeads[b]});sightHeads[b]=int(scouts.size())-1;}sightClock=clock;
}
bool Expedition::obstacleVisible(const State& s,int viewer,const Obstacle& o)const{
 // The solid center occludes itself. Test the actual walkable perimeter, so a
 // nearby player sees protection/progress without revealing distant blockers.
 int r=o.radius+1;
 for(auto p:std::array<std::array<int,2>,8>{{{{r,0}},{{-r,0}},{{0,r}},{{0,-r}},{{r,r}},{{r,-r}},{{-r,r}},{{-r,-r}}}})
  if(!s.map->isWall(o.x+p[0],o.y+p[1])&&enemyVisible(s,viewer,o.x+p[0],o.y+p[1]))return true;
 return false;
}
void Expedition::spawnLoot(State& s,bool refreshCoins){
 // Live items never expire or get topped up. Coins have their own limited refresh.
 if(refreshCoins)loot.erase(std::remove_if(loot.begin(),loot.end(),[&](const Loot& p){return p.kind==COIN&&p.hp==Items::PICKUP_HP&&clock-p.born>=LootLifetimeMs;}),loot.end());
 bool newWave=std::none_of(loot.begin(),loot.end(),[](const Loot& p){return p.kind!=COIN;});
 std::array<int,MAX_TEAMS> coins{},powers{};
 for(const auto& p:loot){int sector=-1,best=INT32_MAX;for(int t=0;t<s.teamCount;t++){int d=s.operations->travelDistanceAt(s,birthDistances[t],p.x,p.y);if(d>=0&&d<best){best=d;sector=t;}}if(sector>=0)(p.kind==COIN?coins:powers)[sector]++;}
 for(int sector=0;sector<s.teamCount;sector++)for(int category=0;category<2;category++){
  if(category==0&&!refreshCoins)continue;if(category==1&&!newWave)continue;
  int& count=category==0?coins[sector]:powers[sector];int target=category==0?2:1;
  for(int attempt=0;count<target&&attempt<4&&int(loot.size())<s.teamCount*LootPerSeat;attempt++){
   int x=0,y=0;if(!spot(s,x,y,Items::PICKUP_RADIUS+2,48,sector))break;
   bool separate=true;for(const auto& p:loot)if(dist(x,y,p.x,p.y)<sq(30)){separate=false;break;}if(!separate)continue;
   int kind=COIN;if(category==1){int slot=int(random(ITEMS));kind=slot==BLACK_HOLE?BLACK_HOLE_LOOT:slot==EVAPORATE?EVAPORATE_LOOT:slot;if(random(3)==0){int autoK=int(random(Items::COUNT));kind=autoK==Items::DEATH?EVAPORATE_LOOT:AUTO_BASE+autoK;}if(kind==AUTO_BASE+Items::RESET&&s.items->resetSpawned)kind=AUTO_BASE+Items::CAUSAL;if(kind==AUTO_BASE+Items::RESET)s.items->resetSpawned=true;}
   loot.push_back({++sequence,kind,x,y,clock});count++;
  }
 }
}
bool Expedition::blockedByLoot(int x,int y)const{
 for(const auto& p:loot)if(p.hp>0&&std::abs(x-p.x)<=Items::PICKUP_RADIUS&&std::abs(y-p.y)<=Items::PICKUP_RADIUS&&dist(x,y,p.x,p.y)<=sq(Items::radiusForHp(p.hp)))return true;
 return false;
}
int Expedition::moves(const State& s,Dot& d)const{
 if(cutoff>=0||s.items->warmup>0||frozen(d))return 0;
 int extra=ShoesPercent[seats[d.team].shoes];
 if(s.modes&&s.modes->flags!=0){
  int pct=s.modes->speedPercent(s,d,extra);
  d.expeditionSpeed+=uint16_t(pct);
  int n=0;while(d.expeditionSpeed>=100){d.expeditionSpeed-=100;n++;}return n;
 }
 d.expeditionSpeed+=extra;
 int n=1;if(d.expeditionSpeed>=100){d.expeditionSpeed-=100;n++;}return n;
}
void Expedition::contact(State& s,Dot& defender,Dot& attacker){
 if(attacker.team==defender.team||frozen(attacker)||cutoff>=0)return;
 int attack=100;if(s.operations->sites.size()>1&&s.operations->sites[1].owner==attacker.team&&!s.operations->sites[1].contested)attack=AttackPercent;
 int defense=ArmorPercent[seats[defender.team].armor]*(inHome(s,defender)?2:1);
 if(s.modes&&s.modes->handleContact(s,defender,attacker,attack,defense))return;
 // Thousandth-health accumulator: even maximum 2.6x defense takes damage.
 defender.expeditionDamage+=uint16_t(750*attack/defense);
 while(defender.expeditionDamage>=1000){defender.expeditionDamage-=1000;if(--defender.health==0){
  s.players[defender.team].score--;s.players[attacker.team].score++;defender.team=attacker.team;defender.health=MAX_HEALTH/2;
  defender.expeditionDamage=defender.expeditionSpeed=0;defender.squad=attacker.squad;defender.fingerSlot=attacker.fingerSlot;defender.wallSlideSteps=0;defender.damageQuarter=defender.armorCarry=0;defender.freezeUntil=defender.freezeImmuneUntil=0;break;
 }}
}
int Expedition::command(State& s,int t,int serial,int kind,int g,int x,int y){
 if(t<0||t>=s.teamCount)return INVALID;auto& seat=seats[t];
 if(serial<=seat.lastCommand)return STALE;seat.lastCommand=serial;
 if(kind==101){bool ok=s.items->command(s,t,g,x,y);return seat.lastResult=ok?OK:INVALID;}
 // 102 is the local aimed cast. Replays and computer orders keep the
 // original no-coordinate command. The aimed command accepts zero axes.
 if(kind==102){
  if(x<0||y<0)return seat.lastResult=INVALID;
  return seat.lastResult=s.items->activate(s,t,serial,BLACK_HOLE,x,y);
 }
 return seat.lastResult=s.items->activate(s,t,serial,kind);
}
int Expedition::purchase(State& s,int t,int serial,int equipment){
 if(t<0||t>=s.teamCount)return INVALID;auto& seat=seats[t];if(serial<=seat.lastCommand)return STALE;seat.lastCommand=serial;
 if(cutoff>=0||s.players[t].score<=0)return seat.lastResult=FINISHED;if(equipment<0||equipment>1)return seat.lastResult=INVALID;
 int& level=equipment?seat.armor:seat.shoes;if(level>=MAX_LEVELS)return seat.lastResult=MAX_LEVEL;
 if(seat.coins<prices[level+1])return seat.lastResult=NO_COINS;seat.coins-=prices[++level];return seat.lastResult=OK;
}
int Expedition::spawn(State& s,int t,int count,int x,int y){
 count=std::min({count,std::max(0,s.dotsPerTeam*POPULATION_MULTIPLIER-s.players[t].score),s.teamCount*s.dotsPerTeam*POPULATION_MULTIPLIER-int(s.dots.size())});
 if(count<=0||s.players[t].score<=0||s.items->opposed(s,t,Items::ANTIGROW))return 0;int born=0;
 for(int r=0;r<=28&&born<count;r++)for(int dy=-r;dy<=r&&born<count;dy++)for(int dx=-r;dx<=r&&born<count;dx++){
  if(std::max(std::abs(dx),std::abs(dy))!=r||s.map->isWall(x+dx,y+dy)||s.field[x+dx][y+dy]||!reachable(s,x,y,x+dx,y+dy))continue;
  auto d=new Dot(x+dx,y+dy,t);s.dots.push_back(d);s.field[d->x][d->y]=d;s.players[t].score++;born++;
 }
 return born;
}
void Expedition::economy(State& s){
 // Fixed capture time and garrison; extra hundreds cannot speed it up.
 for(size_t i=0;i<s.operations->sites.size();i++){
  auto& p=s.operations->sites[i];std::array<int,MAX_TEAMS> inside{};
  for(auto d:s.dots)if(!frozen(*d)&&dist(d->x,d->y,p.x,p.y)<=sq(SiteRadius)&&reachable(s,d->x,d->y,p.x,p.y))inside[d->team]++;
  if(p.owner>=0&&s.players[p.owner].score<=0){p.owner=p.claim=-1;p.progress=0;}
  int candidate=-1,opponents=0;for(int t=0;t<s.teamCount;t++){if(inside[t]>=Garrison)candidate=t;if(inside[t]>=ContestMinimum)opponents++;}p.contested=opponents>1;
  if(candidate>=0&&!p.contested&&p.owner!=candidate){if(p.claim!=candidate){p.claim=candidate;p.progress=0;}p.progress+=EconomyTickMs;if(p.progress>=CaptureMs){if(p.owner>=0)p.owner=-1;else p.owner=candidate;p.progress=0;p.claim=-1;p.spawnAt=clock;}}
  else if(!p.contested){p.progress=std::max(0,p.progress-EconomyTickMs);if(!p.progress)p.claim=-1;}
  if(i==0&&p.owner>=0&&!p.contested&&p.claim<0&&inside[p.owner]>=Garrison){
   if(clock-p.spawnAt>=SpawnEveryMs){int born=spawn(s,p.owner,SpawnUnits,p.x,p.y);p.born+=born;if(born)p.pulseAt=clock;p.spawnAt=clock;}
  }else p.spawnAt=clock;
 }
 for(auto& o:obstacles){
  if(o.removed||o.wardUntil>clock)continue;int owner=-1;
  for(auto d:s.dots){if(!frozen(*d)&&s.items->active(d->team,Items::QUARRY)&&s.items->quarryBudget[d->team]>0&&!s.items->opposed(s,d->team,Items::ROCKSEAL)&&dist(d->x,d->y,o.x,o.y)<=sq(o.radius+3)){owner=d->team;break;}}
  if(owner<0)continue;o.hp-=DevourDamage;o.owner=owner;
  if(o.hp<=0){o.removed=true;s.map->temporaryObstacle(o.x,o.y,o.radius,false);int award=std::min(ObstacleYield,s.items->quarryBudget[owner]);int born=spawn(s,owner,award,o.x,o.y);s.items->quarryBudget[owner]-=born;}
 }
}
void Expedition::begin(State& s){
 if(cutoff>=0)return;if(s.items->warmup>0){s.items->warmup=std::max(0,s.items->warmup-7);return;}
 clock+=7;s.items->elapsed=clock;
 if(clock>=duration){finish(s);return;}
 for(auto d:s.dots){d->freezeUntil=s.items->until[d->team][Items::FREEZE];d->freezeImmuneUntil=s.items->immunity[d->team];}
 if(clock>=nextLoot){spawnLoot(s);nextLoot=clock+LootEveryMs;}
 if(clock%EconomyTickMs==0)economy(s);
 const int botLvl=std::max(0,std::min(3,s.aiDifficulty));
 static constexpr int kBotIntervalMs[4]={750,420,260,160};
 if(clock>=nextAI){bots(s);nextAI=clock+kBotIntervalMs[botLvl];}
}
void Expedition::end(State& s){
 if(cutoff>=0)return;
 bool collectedItem=false;
 for(auto it=loot.begin();it!=loot.end();){
  int slot=activeSlotForLoot(it->kind);
  Items::Pickup pickup;pickup.kind=it->kind==COIN?Items::DOUBLE:slot>=0?Items::COUNT+slot:it->kind-AUTO_BASE;
  pickup.x=it->x;pickup.y=it->y;pickup.hp=it->hp;pickup.damage=it->damage;
  int winner=s.items->devour(s,pickup);it->hp=pickup.hp;it->eater=pickup.eater;it->damage=pickup.damage;
  if(winner<0){++it;continue;}
  auto finished=*it;it=loot.erase(it);
  if(finished.kind==COIN)seats[winner].coins=std::min(999,seats[winner].coins+CoinValue);
  else{collectedItem=true;s.items->grant(s,winner,pickup.kind,pickup.x,pickup.y);if(s.items->rewindPending)return;}
 }
 if(collectedItem&&std::none_of(loot.begin(),loot.end(),[](const Loot& p){return p.kind!=COIN;}))spawnLoot(s,false);
 int alive=0;for(int t=0;t<s.teamCount;t++)alive+=s.players[t].score>0;if(alive==0||(alive==1&&!s.items->blackHoleActive()))finish(s);
}
void Expedition::finish(State& s){if(cutoff>=0)return;cutoff=clock;for(int t=0;t<s.teamCount;t++)finalCounts[t]=s.players[t].score;}
void Expedition::bots(State& s){
 const int mapCx=s.map->width/2,mapCy=s.map->height/2;
 const bool stormActive=s.modes&&(s.modes->flags&ModesExt::FLAG_TERRAIN_STORM)&&s.modes->stormStage>=2;
 const bool kingActive=s.modes&&(s.modes->flags&ModesExt::FLAG_KING);
 const int lvl=std::max(0,std::min(3,s.aiDifficulty));
 static constexpr float kBotDtSec[4]={0.75f,0.42f,0.26f,0.16f};
 const float dt=kBotDtSec[lvl];

 // Track smooth centroid velocities for all live teams (fair observation of movement).
 for(int t=0;t<s.teamCount;t++){
  auto g=s.operations->groups[t][0];
  auto& st=seats[t];
  if(!g.count||s.players[t].score<=0){st.prevX=st.prevY=-1;st.velX=st.velY=0.f;continue;}
  if(st.prevX>=0){
   float ivx=std::max(-220.f,std::min(220.f,float(g.x-st.prevX)/dt));
   float ivy=std::max(-220.f,std::min(220.f,float(g.y-st.prevY)/dt));
   st.velX=st.velX*0.45f+ivx*0.55f;
   st.velY=st.velY*0.45f+ivy*0.55f;
  }
  st.prevX=g.x;st.prevY=g.y;
 }

 for(int t=0;t<s.teamCount;t++){
  auto& seat=seats[t];if(!seat.bot||s.players[t].score<=0)continue;
  const int ownScore=s.players[t].score;
  auto own=s.operations->groups[t][0];if(!own.count)continue;
  const bool frozenNow=s.items->active(t,Items::FREEZE);
  const bool cleanseReady=(s.items->stock[t][CLEANSE]>0&&s.items->ready[t][CLEANSE]<=clock);

  // 1) Active items: instant Cleanse, aggressive Evaporate, Black Hole (+ Cleanse combo), smart equipment.
  if(cleanseReady&&(frozenNow||s.items->pulling(t))){
   command(s,t,seat.lastCommand+1,CLEANSE,3,0,0);
  }
  if(s.items->stock[t][EVAPORATE]>0&&s.items->ready[t][EVAPORATE]<=clock&&!frozenNow){
   bool worthy=false;
   int totalEnemies=0;
   for(int e=0;e<s.teamCount;e++)if(!s.allied(t,e)&&s.players[e].score>0&&!s.items->active(e,Items::INVINCIBLE)&&!s.items->active(e,Items::WARD)){
    totalEnemies+=s.players[e].score;
    int leadThresh=(lvl>=2)?std::max(140,ownScore*95/100):std::max(180,ownScore*11/10);
    if(s.players[e].score>=leadThresh){worthy=true;break;}
   }
   if(worthy||(lvl>=2&&totalEnemies>=ownScore*18/10))command(s,t,seat.lastCommand+1,EVAPORATE,3,0,0);
  }
  if(s.items->stock[t][BLACK_HOLE]>0&&s.items->ready[t][BLACK_HOLE]<=clock&&!frozenNow&&!s.items->blackHoleActive()){
   int totalEnemies=0;for(int e=0;e<s.teamCount;e++)if(!s.allied(t,e))totalEnemies+=s.players[e].score;
   bool safeOuter=dist(own.x,own.y,mapCx,mapCy)>sq(380);
   if(totalEnemies>ownScore*(lvl>=2?115:130)/100&&(safeOuter||(lvl>=2&&cleanseReady))){
    command(s,t,seat.lastCommand+1,BLACK_HOLE,3,0,0);
   }
  }
  // Smart equipment upgrade: Master prioritizes 1st shoe for map control, then balances armor/shoes.
  if(seat.coins>=40){
   int eq=(lvl>=3&&seat.shoes==0)?0:(seat.shoes<=seat.armor?0:1);
   if(eq==0&&seat.shoes>=MAX_LEVELS)eq=1;
   if(eq==1&&seat.armor>=MAX_LEVELS)eq=0;
   purchase(s,t,seat.lastCommand+1,eq);
  }

  // Helper to snap a desired destination to nearby walkable floor.
  auto snapFloor=[&](int gx,int gy,int& fx,int& fy){
   gx=std::max(32,std::min(s.map->width-33,gx));
   gy=std::max(32,std::min(s.map->height-33,gy));
   if(!s.map->isWall(gx,gy)){fx=gx;fy=gy;return true;}
   for(int r=12;r<=160;r+=16){
    for(int k=0;k<12;k++){
     double a=k*3.1415926535*2.0/12.0;
     int cx=gx+int(std::cos(a)*r),cy=gy+int(std::sin(a)*r);
     if(cx>=24&&cx<s.map->width-24&&cy>=24&&cy<s.map->height-24&&!s.map->isWall(cx,cy)){fx=cx;fy=cy;return true;}
    }
   }
   return false;
  };

  int tx=own.x,ty=own.y;
  float bestScore=-1e9f;
  bool directFlank=false;
  int targetEnemy=-1;
  auto consider=[&](int gx,int gy,float score,bool allowFlank=false,int enemySeat=-1){
   if(stormActive){
    int sr=std::max(80,s.modes->stormRadius-45);
    if(dist(gx,gy,s.modes->stormX,s.modes->stormY)>sq(sr))score-=520.f;
   }
   if(score>bestScore){bestScore=score;tx=gx;ty=gy;directFlank=allowFlank;targetEnemy=enemySeat;}
  };

  // 2) Storm survival: retreat inside safe tidal boundary before taking storm attrition.
  bool outsideStorm=false;
  if(stormActive){
   int safeR=std::max(90,int(s.modes->stormRadius*(lvl>=2?0.88f:0.84f)));
   int d2=dist(own.x,own.y,s.modes->stormX,s.modes->stormY);
   if(d2>sq(safeR)){
    outsideStorm=true;
    float d=std::max(1.f,std::sqrt(float(d2)));
    float pullIn=std::max(0.f,d-s.modes->stormRadius*0.56f);
    int gx=own.x+int((s.modes->stormX-own.x)*pullIn/d);
    int gy=own.y+int((s.modes->stormY-own.y)*pullIn/d);
    int fx=s.modes->stormX,fy=s.modes->stormY;
    snapFloor(gx,gy,fx,fy);
    consider(fx,fy,660.f);
   }
  }

  // 3) Black-hole evasion when pulled without Cleanse.
  if(s.items->blackHoleActive()&&s.items->pulling(t)&&!cleanseReady&&dist(own.x,own.y,s.items->holeX,s.items->holeY)<sq(540)){
   float d=std::max(1.f,std::sqrt(float(dist(own.x,own.y,s.items->holeX,s.items->holeY))));
   int gx=own.x+int((own.x-s.items->holeX)*250.f/d),gy=own.y+int((own.y-s.items->holeY)*250.f/d);
   int fx=own.x,fy=own.y;
   if(snapFloor(gx,gy,fx,fy))consider(fx,fy,540.f);
  }

  // 4) King Core defense & assassination.
  if(kingActive&&!outsideStorm){
   const Dot* myKing=s.modes->findKing(s,t);
   if(myKing){
    float hpFrac=float(myKing->kingHp)/float(std::max<uint16_t>(1,myKing->kingMaxHp));
    bool threatened=hpFrac<0.80f;
    int threatX=-1,threatY=-1,bestTd=sq(160);
    for(int e=0;e<s.teamCount;e++)if(!s.allied(t,e)&&s.players[e].score>0){
     auto eg=s.operations->groups[e][0];
     int td=eg.count?dist(myKing->x,myKing->y,eg.x,eg.y):INT32_MAX;
     if(td<bestTd){bestTd=td;threatX=eg.x;threatY=eg.y;threatened=true;}
    }
    if(threatened){
     int gx=myKing->x,gy=myKing->y;
     if(lvl>=2&&threatX>=0){
      float td=std::max(1.f,std::sqrt(float(bestTd)));
      int sx2=myKing->x+int((threatX-myKing->x)*14.f/td),sy2=myKing->y+int((threatY-myKing->y)*14.f/td);
      if(sx2>=24&&sx2<s.map->width-24&&sy2>=24&&sy2<s.map->height-24&&!s.map->isWall(sx2,sy2)){gx=sx2;gy=sy2;}
     }
     consider(gx,gy,360.f+(1.f-hpFrac)*200.f);
    }
   }
   for(int e=0;e<s.teamCount;e++)if(!s.allied(t,e)&&s.players[e].score>0&&!s.items->concealedFrom(s,t,e)){
    const Dot* ek=s.modes->findKing(s,e);
    if(!ek||(!enemyVisible(s,t,ek->x,ek->y)&&!enemyVisible(s,t,ek->x,ek->y,true)))continue;
    float d=std::sqrt(float(dist(own.x,own.y,ek->x,ek->y)));
    float maxRange=(lvl>=3)?560.f:480.f;
    if(d<maxRange&&ownScore>=s.players[e].score*(lvl>=3?65:75)/100){
     float ekFrac=float(ek->kingHp)/float(std::max<uint16_t>(1,ek->kingMaxHp));
     float sc=(lvl>=3?365.f:325.f)+(1.f-ekFrac)*160.f-d*0.22f;
     if(s.items->active(e,Items::INVINCIBLE))sc-=240.f;
     consider(ek->x,ek->y,sc,true,e);
    }
   }
  }

  // 5) Strategic sites & loot: prioritize central spawning core site (i == 0) heavily!
  if(!outsideStorm){
   for(size_t si=0;si<s.operations->sites.size();si++){
    const auto& p=s.operations->sites[si];
    float d=std::sqrt(float(dist(own.x,own.y,p.x,p.y)));
    bool mine=(p.owner==t);
    bool spawner=(si==0);
    float baseSc;
    if(spawner){
     // Core spawning site fuels relentless snowball growth.
     baseSc=mine?(p.contested||p.claim>=0?375.f:(lvl>=2?135.f:55.f)):(lvl>=3?385.f:(lvl>=2?345.f:260.f));
    }else{
     baseSc=mine?(p.contested||p.claim>=0?265.f:40.f):245.f;
    }
    consider(p.x,p.y,baseSc-d*(spawner?0.16f:0.22f));
   }
   for(const auto& p:loot){
    int slot=activeSlotForLoot(p.kind);
    if(slot>=0&&s.items->stock[t][slot]>=Items::STOCK_CAP)continue;
    float d=std::sqrt(float(dist(own.x,own.y,p.x,p.y)));
    float base=(p.kind==COIN)?(seat.shoes<MAX_LEVELS||seat.armor<MAX_LEVELS?170.f:60.f)
              :(p.kind==EVAPORATE_LOOT?275.f:(p.kind==BLACK_HOLE_LOOT?245.f:225.f));
    consider(p.x,p.y,base-d*0.28f);
   }
  }

  // 6) Visible enemy engagements: freeze threats, poach skirmishes, snowball weaker rivals, kite giants.
  const float freezeRange=(lvl>=2)?128.f:96.f;
  for(int enemy=0;enemy<s.teamCount;enemy++)if(!s.allied(t,enemy)&&s.players[enemy].score>0&&!s.items->concealedFrom(s,t,enemy)){
   Operations::Group p;int closest=INT32_MAX;
   for(auto d:s.dots)if(d->team==enemy){
    int distance=dist(own.x,own.y,d->x,d->y);
    if(distance<closest&&(enemyVisible(s,t,d->x,d->y,true)||enemyVisible(s,t,d->x,d->y))){closest=distance;p={1,d->x,d->y};}
   }
   if(!p.count)continue;
   float d=std::sqrt(float(closest));
   if(d<freezeRange&&s.items->stock[t][FREEZE]>0&&s.items->ready[t][FREEZE]<=clock&&!frozenNow){
    command(s,t,seat.lastCommand+1,FREEZE,3,p.x,p.y);
   }
   float ratio=float(ownScore)/float(std::max(1,s.players[enemy].score));
   // Detect if this enemy is actively fighting a third party nearby ("渔翁收割").
   bool thirdPartyClash=false;
   if(lvl>=2){
    for(int ot=0;ot<s.teamCount;ot++)if(ot!=t&&ot!=enemy&&!s.allied(enemy,ot)&&s.players[ot].score>0){
     auto og=s.operations->groups[ot][0];
     if(og.count&&dist(p.x,p.y,og.x,og.y)<sq(130)){thirdPartyClash=true;break;}
    }
   }
   float engageMinRatio=(lvl>=3)?0.86f:((lvl>=2)?0.90f:0.95f);
   if(!outsideStorm&&d<(lvl>=3?420.f:360.f)&&(ratio>=engageMinRatio||thirdPartyClash||s.items->active(enemy,Items::FREEZE))&&!s.items->active(enemy,Items::INVINCIBLE)){
    float sc=245.f+std::min(120.f,(ratio-0.82f)*135.f)-d*0.24f;
    if(thirdPartyClash)sc+=(lvl>=3?85.f:55.f);
    if(s.items->active(enemy,Items::FREEZE))sc+=115.f;
    consider(p.x,p.y,sc,true,enemy);
   }else if(!outsideStorm&&d<(lvl>=2?175.f:140.f)&&ratio<(lvl>=2?0.78f:0.70f)&&!s.items->active(t,Items::INVINCIBLE)){
    // Tactical kiting away from a much larger approaching enemy.
    int rx=own.x+int((own.x-p.x)*200.f/std::max(1.f,d)),ry=own.y+int((own.y-p.y)*200.f/std::max(1.f,d));
    int fx=own.x,fy=own.y;
    if(snapFloor(rx,ry,fx,fy))consider(fx,fy,310.f);
   }
  }

  int pending=s.items->pending[t];
  if(pending==Items::TELEPORT)s.items->command(s,t,s.items->nonce[t],tx,ty);
  else if(pending)for(int e=0;e<s.teamCount;e++)if(!s.allied(t,e)&&s.players[e].score>0&&!s.items->concealedFrom(s,t,e)){
   auto p=s.operations->groups[e][0];
   if(enemyVisible(s,t,p.x,p.y)||enemyVisible(s,t,p.x,p.y,true)){s.items->command(s,t,s.items->nonce[t],e,0);break;}
  }

  // Close/mid-range 2 or 3-way dynamic pincer encirclement with velocity lead prediction.
  bool usedPincer=false;
  const float maxPincerDist=(lvl>=3)?195.f:((lvl>=2)?165.f:145.f);
  if(directFlank&&lvl>=1){
   int lxBase=tx,lyBase=ty;
   if(lvl>=2&&targetEnemy>=0&&targetEnemy<s.teamCount){
    float leadSec=(lvl>=3)?0.42f:0.26f;
    int px=tx+int(std::max(-38.f,std::min(38.f,seats[targetEnemy].velX*leadSec)));
    int py=ty+int(std::max(-38.f,std::min(38.f,seats[targetEnemy].velY*leadSec)));
    if(px>=24&&px<s.map->width-24&&py>=24&&py<s.map->height-24&&!s.map->isWall(px,py)&&reachable(s,own.x,own.y,px,py)){lxBase=px;lyBase=py;}
   }
   float d=std::sqrt(float(dist(own.x,own.y,lxBase,lyBase)));
   if(d>14.f&&d<maxPincerDist&&reachable(s,own.x,own.y,lxBase,lyBase)){
    float ux=float(lxBase-own.x)/d,uy=float(lyBase-own.y)/d;
    float perpX=-uy,perpY=ux;
    float spread=std::max(24.f,std::min(lvl>=3?58.f:48.f,d*0.36f));
    int ptsX[4],ptsY[4],ptCount=0;
    auto push3d=[&](int px,int py){
     if(ptCount>=4)return;
     int fx,fy;
     if(px>=20&&px<s.map->width-20&&py>=20&&py<s.map->height-20&&!s.map->isWall(px,py)&&reachable(s,own.x,own.y,px,py)){fx=px;fy=py;}
     else{
      int hx=(px+lxBase)/2,hy=(py+lyBase)/2;
      if(hx>=20&&hx<s.map->width-20&&hy>=20&&hy<s.map->height-20&&!s.map->isWall(hx,hy)&&reachable(s,own.x,own.y,hx,hy)){fx=hx;fy=hy;}
      else return;
     }
     for(int i=0;i<ptCount;i++)if(dist(ptsX[i],ptsY[i],fx,fy)<sq(16))return;
     ptsX[ptCount]=fx;ptsY[ptCount]=fy;ptCount++;
    };
    float fwdBias=(lvl>=2)?(spread*0.22f):0.f;
    push3d(lxBase+int(perpX*spread+ux*fwdBias),lyBase+int(perpY*spread+uy*fwdBias));
    push3d(lxBase-int(perpX*spread-ux*fwdBias),lyBase-int(perpY*spread-uy*fwdBias));
    if(lvl>=2&&ownScore>=180){
     push3d(lxBase+int(ux*std::min(spread*0.82f,44.f)),lyBase+int(uy*std::min(spread*0.82f,44.f)));
    }
    if(lvl>=3&&ownScore>=380&&ptCount>=3){
     push3d(lxBase,lyBase);
    }
    if(ptCount>=2){
     s.operations->direct(t);
     for(int k=0;k<5;k++){
      s.players[t].x[k]=(k<ptCount)?short(ptsX[k]):short(-1);
      s.players[t].y[k]=(k<ptCount)?short(ptsY[k]):short(-1);
     }
     usedPincer=true;
    }
   }
  }
  if(!usedPincer){
   auto& route=s.operations->routes[t][0];
   if(!route.enabled||route.points.empty()||dist(tx,ty,route.points.back().x,route.points.back().y)>sq(24)){
    s.operations->order(s,t,3,tx,ty);
   }
  }
 }
}
std::vector<int> Expedition::snapshot(const State& s,int viewer,bool authority)const{
 auto visible=[&](int owner,int x,int y){return authority||viewer==owner||enemyVisible(s,viewer,x,y);};
 int na=0,nc=0;for(auto z:anchors)na+=visible(z.owner,z.x,z.y);for(auto c:chills)nc+=visible(c.owner,c.x,c.y);
 std::vector<int> out{PROTOCOL,clock,duration,cutoff,s.teamCount,reconSeat(s),CYCLE-clock%CYCLE,int(loot.size()),int(obstacles.size()),na,nc};
 for(int t=0;t<s.teamCount;t++){
  const auto& p=seats[t];bool own=authority||viewer==t;
  for(int v:{s.players[t].score,finalCounts[t],own?s.birthX[t]:-1,own?s.birthY[t]:-1,own?p.coins:0,own?p.shoes:0,own?p.armor:0,own?p.lastCommand:0,own?p.lastResult:0,own?p.teleports:0,int(p.bot)})out.push_back(v);
  for(auto array:{s.items->stock[t],s.items->ready[t]})for(int k=0;k<8;k++)out.push_back(own&&k<2?array[k]:0);
  for(int value:{s.items->until[t][Items::FREEZE],s.items->immunity[t],s.items->until[t][Items::QUARRY],s.items->quarryBudget[t]})for(int k=0;k<3;k++)out.push_back(own?value:0);
  for(int v:{s.items->pending[t],s.items->nonce[t],s.items->epoch})out.push_back(own?v:0);
  out.push_back(0x4c485031); // Public presentation capability, independent of private seat data.
  for(int k=0;k<Items::COUNT;k++)out.push_back(own?std::max(0,s.items->until[t][k]-clock):0);
 }
 // LHP1: four public pickup records per seat in unused active-slot padding.
 // +13..16 packed HP/eater/activity, +21..24 matching stable IDs; +42 marker.
 for(size_t k=0;k<loot.size();k++){const auto& p=loot[k];int base=11+int(k/4)*63,index=int(k%4);
  int eater=p.eater;bool seen=authority||eater==viewer||(eater>=0&&enemyVisible(s,viewer,p.x,p.y));
  if(!seen)eater=-1;out[base+13+index]=p.hp|((eater+1)<<11)|(p.eater>=0?1<<15:0);out[base+21+index]=p.id;
 }
 // Last visible event per team uses the remaining reserved padding (17,18,25,26).
 for(const auto& event:s.items->events){if(event.team<0||event.team>=s.teamCount||event.kind<0||event.kind>=Items::COUNT+Items::ACTIVE_COUNT||clock-event.at>2200)continue;
  int x=event.x,y=event.y;if(x==0&&y==0){auto own=s.operations->groups[event.team][0];x=own.x;y=own.y;}
  if(!authority&&(s.items->concealedFrom(s,viewer,event.team)||(event.team!=viewer&&!enemyVisible(s,viewer,x,y))))continue;
  if(event.target>=0&&event.target!=viewer&&!authority&&!enemyVisible(s,viewer,x,y))continue;
  int base=11+event.team*63;out[base+17]=event.serial;out[base+18]=event.at;out[base+25]=x|(y<<12);
  out[base+26]=event.kind|(event.stage<<5)|((std::max(-32768,std::min(32767,event.amount))+32768)<<9);
 }
 for(auto p:loot)for(int v:{p.id,p.kind,p.x,p.y,p.born})out.push_back(v);
 for(auto o:obstacles){bool seen=authority||obstacleVisible(s,viewer,o);for(int v:{o.id,o.x,o.y,o.radius,seen?o.hp:120,seen?o.wardUntil:0,seen?o.owner:-1,int(o.removed)})out.push_back(v);}
 for(auto z:anchors)if(visible(z.owner,z.x,z.y))for(int v:{z.owner,z.x,z.y,z.until})out.push_back(v);
 for(auto c:chills)if(visible(c.owner,c.x,c.y))for(int v:{c.owner,c.x,c.y,c.at})out.push_back(v);
 s.items->appendBlackHoleFacts(out,viewer);
 return out;
}
uint64_t Expedition::hash(const State& s)const{
 uint64_t h=1469598103934665603ull;auto mix=[&](int v){h^=uint32_t(v);h*=1099511628211ull;};
 mix(rng);mix(sequence);mix(nextLoot);mix(nextAI);for(const auto& p:loot){mix(p.hp);mix(p.eater);for(int v:p.damage)mix(v);}for(int v:snapshot(s,-1,true))mix(v);
 for(int t=0;t<s.teamCount;t++){mix(s.items->stock[t][Items::EVAPORATE_SLOT]);mix(s.items->ready[t][Items::EVAPORATE_SLOT]);}
 for(auto d:s.dots){mix(d->expeditionDamage);mix(d->expeditionSpeed);mix(d->freezeUntil);mix(d->freezeImmuneUntil);}return h;
}
