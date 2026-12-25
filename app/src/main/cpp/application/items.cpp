// SPDX-License-Identifier: GPL-3.0-or-later
#include "items.hpp"
#include "state.hpp"
#include "combat.hpp"
#include "expedition.hpp"
#include "modes_ext.hpp"
#include <algorithm>
#include <climits>
#include <cmath>
#include <cstring>
namespace {

int square(int x){return x*x;}
bool inside(const State& s,int x,int y){return x>=0&&x<s.map->width&&y>=0&&y<s.map->height;}
std::vector<int> area(State& s,int team,int need,int x=-1,int y=-1) {const int W=s.map->width,H=s.map->height;[[maybe_unused]] const int N=W*H;
    std::vector<unsigned char> seen(N);std::vector<int> queue,result;
    queue.reserve(N);result.reserve(need);
    auto add=[&](int xx,int yy){if(!inside(s,xx,yy))return;int p=yy*W+xx;
        if(seen[p]||s.map->isWall(xx,yy)||s.items->blockedByPickup(xx,yy))return;
        Dot* d=s.field[xx][yy];if(d&&d->team!=team)return;
        seen[p]=1;queue.push_back(p);};
    if(x>=0)add(x,y);else for(auto d:s.dots)if(d->team==team)add(d->x,d->y);
    for(size_t at=0;at<queue.size()&&int(result.size())<need;at++){
        int p=queue[at],xx=p%W,yy=p/W;
        if(!s.field[xx][yy])result.push_back(p);
        for(int dy=-1;dy<=1;dy++)for(int dx=-1;dx<=1;dx++){
            // No corner squeeze into a physically sealed diagonal gap.
            if(dx&&dy&&(s.map->isWall(xx+dx,yy)||s.map->isWall(xx,yy+dy)))continue;
            add(xx+dx,yy+dy);
        }
    }return result;
}

bool clear(State& s,int x,int y,int tx,int ty){int n=std::max(std::abs(tx-x),std::abs(ty-y));for(int i=0;i<=n;i++)if(s.map->isWall(n?x+(tx-x)*i/n:x,n?y+(ty-y)*i/n:y))return false;return true;}
}
Items::Items(int seed,int map):randomState(uint32_t(seed)^((uint32_t(map)+1)*0x85ebca6bu)^0x166a91d3u){deathOwner.fill(-1);if(!randomState)randomState=1;nextWave=8000+int(bounded(4001));}
uint32_t Items::next(){randomState^=randomState<<13;randomState^=randomState>>17;randomState^=randomState<<5;return randomState;}
unsigned Items::bounded(unsigned n){if(!n)return 0;unsigned low=unsigned(-n)%n,r;do{r=next();}while(r<low);return r%n;}
void Items::emit(int k,int t,int x,int y,int n,int target,int stage){last={last.serial+1,k,t,x,y,n,elapsed,target,stage};events.push_back(last);while(events.size()>32)events.pop_front();}
void Items::capture(State& s){if(captured)return;for(auto d:s.dots)boot.push_back(*d);for(int t=0;t<s.teamCount;t++){bootPlayers[t]=s.players[t];for(int k=0;k<5;k++)bootPlayers[t].x[k]=bootPlayers[t].y[k]=-1;bootPlayers[t].x[0]=s.birthX[t];bootPlayers[t].y[0]=s.birthY[t];bootAlliances[t]=s.alliances[t];}bootMove=s.moveRandom->getSeed();bootAI=s.aiRandom->getSeed();bootItems=randomState;bootNext=nextWave;captured=true;}
void Items::rewind(State& s){

 capture(s);for(auto d:s.dots)delete d;s.dots.clear();s.field.clear();
 for(auto d:boot){auto p=new Dot(d);s.dots.push_back(p);s.field[p->x][p->y]=p;}
 for(int t=0;t<s.teamCount;t++){s.players[t]=bootPlayers[t];s.alliances[t]=bootAlliances[t];until[t].fill(0);pending[t]=nonce[t]=attempt[t]=0;}
 s.moveRandom->setSeed(bootMove);s.aiRandom->setSeed(bootAI);s.map->restore();s.timeSidebar=0;
 next();nextWave=8000+int(bounded(4001));if(s.garden3D)nextWave=INT_MAX;suppressResetWave=true;if(shore)for(auto& p:charms)p=Pickup{};elapsed=wave=0;epoch++;warmup=3003;for(auto& p:pickups)p=Pickup{};
 truceA=truceB=-1;truceUntil=0;quarryBudget.fill(0);deathOwner.fill(-1);events.clear();s.points.resize(s.dots.size()*3,0);s.colours.resize(s.dots.size()*4,1);
 s.operations->reset(s);
 stock={};ready={};immunity={};activeSerial={};activeResult={};activeSeen={};rewindPending=false;
 freezeStart.fill(-1);freezeBrokenMs={};freezeLastStruggle={};
 holeStart=holeUntil=holeX=holeY=holeAbsorbed=0;lastHoleAbsorb=-1;holeExempt.fill(false);audioCaptures.fill(0);
 if(s.expedition){auto bots=s.expedition->seats;delete s.expedition;s.expedition=new Expedition(s,int(randomState));for(int t=0;t<s.teamCount;t++)s.expedition->seats[t].bot=bots[t].bot;}
 if(s.modes)s.modes->onRewind(s);

}
void Items::spawnPair(State& s){
 if(s.modes&&(s.modes->flags&ModesExt::FLAG_NO_ITEMS)){for(auto& p:pickups)p=Pickup{};return;}
 const bool balanced=s.modes&&(s.modes->flags&ModesExt::FLAG_BALANCED_ITEMS)!=0;
 const int W=s.map->width,H=s.map->height,R=PICKUP_RADIUS;
 std::vector<int> positions;
 std::array<int,MAX_PICKUPS> vacant{};int vacancies=0;
 // Legacy tables still roll an entire wave; a 3D basin can quietly top
 // up empty seats without resetting a single bite on an existing pickup.
 for(int k=0;k<MAX_PICKUPS;k++){
  if(!shore)pickups[k]=Pickup{};
  if(pickups[k].kind<0)vacant[vacancies++]=k;
 }
 if(shore){
  if(!vacancies||s.dots.empty())return;
  // Spread the first wave across living colours. Each opening is close
  // enough for a choice between food and contact, never under a player.
  std::array<std::vector<Dot*>,MAX_TEAMS> clouds;
  std::vector<int> alive;
  for(auto d:s.dots)clouds[d->team].push_back(d);
  for(int j=0;j<s.teamCount;j++)if(!clouds[j].empty())alive.push_back(j);
  if(alive.empty())return;
  const bool opening=wave==0;
  const int Y=yard(W);
  const int wanted=std::min(vacancies,opening?std::max(3,(int)alive.size()):1+int(bounded(MAX_PICKUPS)));
  const int first=int(bounded((unsigned)alive.size()));
  for(int j=0;j<wanted;j++){
   const auto& school=clouds[alive[(first+j)%alive.size()]];
   for(int attempt=0;attempt<66;attempt++){
    auto d=school[bounded((unsigned)school.size())];
    const int spread=attempt<30?(opening?Y*71/1200:Y/11):Y/7;
    const int vx=int(bounded(2*spread+1))-spread,vy=int(bounded(2*spread+1))-spread;
    const int d2=square(vx)+square(vy);
    if(d2<square(Y*44/1200)||d2>square(spread))continue;
    const int x=int(d->x)+vx,y=int(d->y)+vy;
    if(x<16||y<R+4||x>=W-16||y>=H-4-R||s.map->isWall(x,y))continue;
    bool skip=false;
    for(int p:positions)if(square(p%W-x)+square(p/W-y)<square(Y/19)){skip=true;break;}
    for(auto& q:pickups)if(q.kind>=0&&square(q.x-x)+square(q.y-y)<square(Y/19))skip=true;
    for(auto& q:charms)if(q.kind>=0&&square(q.x-x)+square(q.y-y)<square(Y/22))skip=true;
    // A short local corridor makes the item visible AND reachable.
    if(attempt<43)for(int k=1;k<14;k++)if(s.map->isWall(x-vx*k/14,y-vy*k/14)){skip=true;break;}
    for(int dx=-R-3;dx<=R+3&&!skip;dx++)for(int dy=-R-3;dy<=R+3;dy++){
     if(s.map->isWall(x+dx,y+dy)||s.field[x+dx][y+dy]){skip=true;break;}
    }
    if(!skip){positions.push_back(y*W+x);break;}
   }
  }
  if(positions.empty())return;
 }else{
 const int STRIDE=W+1;std::vector<int> floor;floor.reserve(W*H);
 // Summed occupancy rejects complete footprints in O(1), never scanning an army per candidate.
 std::vector<int> occupied((W+1)*(H+1));
 for(int y=0;y<H;y++){int row=0;for(int x=0;x<W;x++){row+=s.map->isWall(x,y)||s.field[x][y];occupied[(y+1)*STRIDE+x+1]=occupied[y*STRIDE+x+1]+row;}}
 for(int y=R+1;y<H-R-1;y++)for(int x=std::max(16,R+1);x<W-std::max(16,R+1);x++){int l=x-R,t=y-R,r=x+R+1,b=y+R+1;if(occupied[b*STRIDE+r]-occupied[t*STRIDE+r]-occupied[b*STRIDE+l]+occupied[t*STRIDE+l]==0)floor.push_back(y*W+x);}
 if(floor.empty())return;
 int wanted=1+int(bounded(MAX_PICKUPS));
 for(int k=0;k<wanted&&!floor.empty();k++){int p=floor[bounded(unsigned(floor.size()))];positions.push_back(p);floor.erase(std::remove_if(floor.begin(),floor.end(),[&](int q){return std::abs(q%W-p%W)<=2*R+1&&std::abs(q/W-p/W)<=2*R+1;}),floor.end());}
 }
 int count=int(positions.size());std::vector<int> kinds,pairs;
 const int counter[10]={ANTIGROW,ROCKSEAL,THAW,ANCHOR,CAUSAL,PHASENAIL,SHATTER,WARD,LIBERTY,REVEAL};
 const int power[10]={DOUBLE,QUARRY,FREEZE,TELEPORT,RESET,PHASE,INVINCIBLE,DEATH,FRIEND,INVISIBLE};
 // Give the first contest time to resolve before the single possible rewind.
 const bool deferReset=shore&&(elapsed<rewindAfter||bounded(3)!=0);
 for(int k=0;k<10;k++)if(!previousKinds[power[k]]&&!previousKinds[counter[k]]&&(power[k]!=RESET||(!resetSpawned&&!deferReset&&!suppressResetWave))&&(!balanced||(power[k]!=RESET&&power[k]!=DEATH&&power[k]!=FREEZE)))pairs.push_back(k);
 if(pairs.empty())for(int k=0;k<10;k++)if((power[k]!=RESET||(!resetSpawned&&!deferReset&&!suppressResetWave))&&(!balanced||(power[k]!=RESET&&power[k]!=DEATH&&power[k]!=FREEZE)))pairs.push_back(k);
 std::array<bool,COUNT> current{};
 for(int k=0;k<count/2&&!pairs.empty();k++){unsigned at=bounded(unsigned(pairs.size()));int pair=pairs[at];pairs[at]=pairs.back();pairs.pop_back();kinds.push_back(power[pair]);kinds.push_back(counter[pair]);current[power[pair]]=current[counter[pair]]=true;}
 if(int(kinds.size())<count){std::vector<int> defensive;for(int k:counter)if(!previousKinds[k]&&!current[k]&&(k!=CAUSAL||(!resetSpawned&&!deferReset))&&(!balanced||(k!=CAUSAL&&k!=WARD)))defensive.push_back(k);if(defensive.empty())for(int k:counter)if(!balanced||(k!=CAUSAL&&k!=WARD))defensive.push_back(k);if(!defensive.empty()){int kind=defensive[bounded(unsigned(defensive.size()))];kinds.push_back(kind);current[kind]=true;}}
 count=int(kinds.size());
 // Keep the original RNG and pairing rules for the 2D modes. On a
 // larger basin delay rewind past the opener and guarantee one stored
 // skill per full table, with no preferred colour for the first seat.
 const int activePool=balanced?std::max(1,ACTIVE_COUNT-1):ACTIVE_COUNT;
 bool hasSkill=false;
 bool heavy=false;
 for(int k=0;k<count;k++){
  int p=positions[k],kind=kinds[k];
  if(!shore&&kind==RESET)resetSpawned=true;
  if(bounded(3)==0)kind=COUNT+int(bounded(unsigned(activePool)));
  if(shore){
   // A full table can fill with duplicate half-evaporations before the
   // first contact. One late heavy charge per wave leaves time to counter.
   // Opening drops must let opponents establish a front before a well
   // can catch everyone trying for the middle. Both counters remain edible.
   if(elapsed<10500&&kind==ACTIVE_BLACK_HOLE)kind=bounded(2)?ACTIVE_CLEANSE:ACTIVE_FREEZE;
   if(kind==DEATH||kind==ACTIVE_EVAPORATE){
    if(elapsed<10500||heavy)kind=COUNT+int(bounded(elapsed<10500?2:3));
    else heavy=true;
   }
   if(kind==RESET)resetSpawned=true;
   if(kind==DEATH||kind>=COUNT)hasSkill=true;
  }
  pickups[vacant[k]]={kind,p%W,p/W};
  if(shore)spawned[vacant[k]]=elapsed;
 }
 if(shore&&!hasSkill&&count>1){
  int seat=vacant[bounded(unsigned(count))];
  if(pickups[seat].kind==RESET)resetSpawned=false;
  pickups[seat].kind=COUNT+int(bounded(unsigned(elapsed<10500?std::min(2,activePool):activePool)));
 }
 previousKinds=current;suppressResetWave=false;wave++;
}
bool Items::concealedFrom(const State& s,int viewer,int team)const{return enabled&&active(team,INVISIBLE)&&!s.allied(viewer,team)&&!protectedBy(s,viewer,REVEAL);}
bool Items::opposed(const State& s,int team,int effect)const{for(int t=0;t<s.teamCount;t++)if(s.players[t].score>0&&!s.allied(team,t)&&active(t,effect))return true;return false;}
bool Items::protectedBy(const State& s,int team,int effect)const{for(int t=0;t<s.teamCount;t++)if(s.players[t].score>0&&s.allied(team,t)&&active(t,effect))return true;return false;}
bool Items::blockedByPickup(int x,int y)const{
 if(!enabled)return false;
 auto occupies=[=](const Pickup& p){
  return p.kind>=0&&std::abs(x-p.x)<=PICKUP_RADIUS&&std::abs(y-p.y)<=PICKUP_RADIUS&&square(x-p.x)+square(y-p.y)<=square(radiusForHp(p.hp));
 };
 for(const auto& p:pickups)if(occupies(p))return true;
 if(shore)for(const auto& p:charms)if(occupies(p))return true;
 return false;
}
bool Items::canEnter(State& s,int team,int x,int y)const{const int W=s.map->width,H=s.map->height;[[maybe_unused]] const int N=W*H;return inside(s,x,y)&&!blockedByPickup(x,y)&&(!s.expedition||!s.expedition->blockedByLoot(x,y))&&(!s.map->isWall(x,y)||(active(team,PHASE)&&s.map->phaseAllowed(x,y)&&x>=16&&x<W-16&&y>=4&&y<H-4));}
bool Items::canContact(State& s,int team,int x,int y)const{
 if(!inside(s,x,y))return false;Dot* other=s.field[x][y];
 // Occupants remain solid enemies even inside a wall. Phase never grants armor.
 return other&&!s.allied(team,other->team)&&(!s.map->isWall(x,y)||active(team,PHASE)||active(other->team,PHASE));
}
void Items::begin(State& s){
 if(rewindPending){rewind(s);return;}
 if(!enabled)return;capture(s);if(warmup>0){warmup=std::max(0,warmup-STEP_MS);return;}
 if(s.expedition){s.expedition->begin(s);if(s.expedition->cutoff>=0)return;}else elapsed+=STEP_MS;
 if(holeUntil&&holeUntil<=elapsed){resetPullOffsets(s);holeStart=holeUntil=holeX=holeY=holeAbsorbed=0;lastHoleAbsorb=-1;holeExempt.fill(false);}
 for(int t=0;t<s.teamCount;t++){
  if(until[t][PHASE]&&until[t][PHASE]<=elapsed){exitPhase(s,t);until[t][PHASE]=0;}
  if(until[t][DEATH]&&until[t][DEATH]<=elapsed)deathStrike(s,t);
  if(s.players[t].score<=0){until[t].fill(0);pending[t]=0;deathOwner[t]=-1;freezeStart[t]=-1;freezeBrokenMs[t]=freezeLastStruggle[t]=0;}
 }
 int before=epoch;
 for(int t=0;t<s.teamCount;t++){Player& p=s.players[t];if(p.x[4]==-3)command(s,t,p.y[4],p.x[3],p.y[3]);if(epoch!=before)return;}
 if(!s.expedition&&(shore||!hasPickups())&&nextWave>=0&&elapsed>=nextWave&&!(s.modes&&(s.modes->flags&ModesExt::FLAG_NO_ITEMS))){
  spawnPair(s);
  // Full 3D boards leave every item untouched and retry on a timer.
  nextWave=shore?elapsed+(hasPickups()?9300:1220):(hasPickups()?-1:elapsed+1000);
 }
}
int Items::freezePhase(int team)const{
 if(team<0||team>=MAX_TEAMS||until[team][FREEZE]<=elapsed)return 0;
 const int start=freezeStart[team];
 if(start<0)return 2; // Direct/untracked freeze timer locks immediately.
 const int total=until[team][FREEZE]-start;
 if(total<1500)return 2; // Preserve immediate lock for short synthetic tests.
 const int warnMs=total>=3300?FREEZE_WARNING_MS:(total*16/100);
 const int baseSolid=total>=3300?FREEZE_SOLID_MS:(total/2);
 const int solidMs=std::max(600,baseSolid-std::min(FREEZE_BREAK_CAP_MS,freezeBrokenMs[team]));
 const int age=elapsed-start;
 if(age<warnMs)return 1;
 if(age<warnMs+solidMs)return 2;
 return 3;
}
int Items::freezeSpeedPercent(int team)const{
 const int ph=freezePhase(team);
 if(ph==2)return 0;
 if(ph==1)return 75;
 if(ph==3)return 42;
 return 100;
}
int Items::freezeSolidRemain(int team)const{
 if(freezePhase(team)!=2)return 0;
 const int start=freezeStart[team];
 if(start<0)return std::max(0,until[team][FREEZE]-elapsed);
 const int total=until[team][FREEZE]-start;
 if(total<1500)return std::max(0,until[team][FREEZE]-elapsed);
 const int warnMs=total>=3300?FREEZE_WARNING_MS:(total*16/100);
 const int baseSolid=total>=3300?FREEZE_SOLID_MS:(total/2);
 const int solidMs=std::max(600,baseSolid-std::min(FREEZE_BREAK_CAP_MS,freezeBrokenMs[team]));
 return std::max(0,start+warnMs+solidMs-elapsed);
}
int Items::struggleFreeze(int team){
 if(freezePhase(team)!=2)return 0;
 if(freezeBrokenMs[team]>=FREEZE_BREAK_CAP_MS)return 0;
 if(elapsed>=freezeLastStruggle[team]&&elapsed-freezeLastStruggle[team]<FREEZE_BREAK_COOLDOWN_MS)return 0;
 freezeLastStruggle[team]=elapsed;
 freezeBrokenMs[team]=std::min(FREEZE_BREAK_CAP_MS,freezeBrokenMs[team]+FREEZE_BREAK_STEP_MS);
 return freezeBrokenMs[team];
}
int Items::moves(const State& s,Dot& d)const{
 if(enabled&&(warmup>0||isFrozenSolid(d.team)))return 0;
 if(s.expedition)return s.expedition->moves(s,d);
 if(shore)return 1; // 3D Shoal::speed applies freezeSpeedPercent & ModesExt directly.
 int pct=100;
 if(enabled){
  int fp=freezeSpeedPercent(d.team);
  if(fp!=100)pct=pct*fp/100;
 }
 if(s.modes&&(s.modes->flags&(ModesExt::FLAG_KING|ModesExt::FLAG_TERRAIN_STORM|ModesExt::FLAG_GENE))!=0){
  pct=pct*s.modes->speedPercent(s,d,0)/100;
 }
 if(pct!=100){
  d.expeditionSpeed+=uint16_t(std::max(10,pct));
  int n=0;while(d.expeditionSpeed>=100){d.expeditionSpeed-=100;n++;}
  return n;
 }
 return 1;
}

bool Items::pull(State& s,Dot& d){
 const int pullAge=elapsed-holeStart-BLACK_HOLE_WARNING_MS;
 if(pullAge<=0)return false; // Visible warning: no suction or core deaths yet.
 const int cx=holeX,cy=holeY;
 const int dx=cx-int(d.x),dy=cy-int(d.y);
 const auto open=[&](int x,int y){return !s.map->isWall(x,y)&&!blockedByPickup(x,y)&&(!s.expedition||!s.expedition->blockedByLoot(x,y));};
 const auto inCore=[&](){return square(cx-d.x)+square(cy-d.y)<=square(BLACK_HOLE_RADIUS)&&open(d.x,d.y);};
 const auto absorb=[&](){
  const bool wasKing=d.isKing;const int lostTeam=d.team;
  s.field[d.x][d.y]=nullptr;--s.players[d.team].score;
  ++holeAbsorbed;lastHoleAbsorb=elapsed;
  if(shore&&s.localFlow)s.localFlow->particleLost(d,ACTIVE_BLACK_HOLE);
  delete &d;
  if(wasKing&&s.modes)s.modes->onKingLostToHazard(s,lostTeam);
  return true;
 };
 if(inCore())return absorb();

 // Fixed point keeps attraction identical on LAN peers and across CPU architectures.
 const int major=std::max(std::abs(dx),std::abs(dy));
 if(!major)return false;
 const int distance=major+3*std::min(std::abs(dx),std::abs(dy))/8;
 const int falloff=std::max(32,shore&&yardstick?yardstick/8:std::max(s.map->width,s.map->height)/8);
 const int baseSpeed=(64+512*falloff/(falloff+distance))*2/5;
 const int fullSpeed=shore?std::max(9,baseSpeed*stride(s.map->width)/1470):baseSpeed;
 const int speed=fullSpeed*std::min(BLACK_HOLE_RAMP_MS,pullAge)/BLACK_HOLE_RAMP_MS;
 const int fx=d.pullX+dx*speed/major,fy=d.pullY+dy*speed/major;
 const int mx=std::clamp(fx/256,std::min(0,dx),std::max(0,dx));
 const int my=std::clamp(fy/256,std::min(0,dy),std::max(0,dy));
 d.pullX=fx%256;d.pullY=fy%256;
 // Check each traversed cell, even when the near-core pull moves two cells per tick.
 // Slide along a blocker when one axis is open. Never squeeze through a diagonal corner.
 const auto move=[&](int x,int y){
  if((x==d.x&&y==d.y)||!open(x,y)||s.field[x][y])return false;
  if(x!=d.x&&y!=d.y&&(!open(d.x,y)||!open(x,d.y)))return false;
  s.field[d.x][d.y]=nullptr;d.x=x;d.y=y;s.field[x][y]=&d;return true;
 };
 const int steps=std::max(std::abs(mx),std::abs(my));
 for(int sub=1;sub<=steps;sub++){
  int x=d.x+mx*sub/steps-mx*(sub-1)/steps,y=d.y+my*sub/steps-my*(sub-1)/steps;
  if(!move(x,y)&&x!=d.x&&y!=d.y){
   if(std::abs(dx)>=std::abs(dy)){if(!move(x,d.y))move(d.x,y);}
   else if(!move(d.x,y))move(x,d.y);
  }
  if(inCore())return absorb();
 }
 return false;
}

void Items::resetPullOffsets(State& s,int team){
 for(auto* dot:s.dots)if(team<0||dot->team==team)dot->pullX=dot->pullY=0;
}
void Items::contact(State& s,Dot& defender,Dot& attacker){
 if(isFrozenSolid(attacker.team))return;
 if(s.allied(defender.team,attacker.team))return;
 // Hostile contact reveals both forces, even when a shield absorbs the hit.
 // Rendering, minimap and both AI observers read this same authoritative effect.
 if(enabled){until[defender.team][INVISIBLE]=0;until[attacker.team][INVISIBLE]=0;if(active(defender.team,INVINCIBLE))return;}
 int before=defender.team;
 if(s.expedition)s.expedition->contact(s,defender,attacker);
 else if(!s.modes||!s.modes->handleContact(s,defender,attacker,100,100))combat::contact(defender,attacker.team,s.players,s.localFlow?s.localFlow->impactQuarters:3);
 if(defender.team!=before){defender.squad=attacker.squad;defender.fingerSlot=attacker.fingerSlot;defender.wallSlideSteps=0;++audioCaptures[attacker.team];++audioCaptures[before];if(s.localFlow)s.localFlow->recordCapture(attacker.team,defender.x,defender.y);if(s.modes)s.modes->recordConversion(s,attacker.team,before,defender.x,defender.y);}
}

std::vector<int> Items::audioSnapshot(const State& s,int viewer,bool all)const{
 int captures=0;
 for(int t=0;t<s.teamCount;t++)if(all||t==viewer)captures+=audioCaptures[t];
 return {epoch,elapsed,holeStart,holeUntil,all?captures/2:captures,s.expedition&&s.expedition->cutoff>=0?1:0};
}
int Items::grow(State& s,int team,int count){const int W=s.map->width;if(team<0||team>=s.teamCount||s.players[team].score==0||opposed(s,team,ANTIGROW))return 0;if(s.expedition)count=std::min({count,s.dotsPerTeam*2-s.players[team].score,s.teamCount*s.dotsPerTeam*2-int(s.dots.size())});count=std::max(0,std::min(count,MAX_PARTICLES-int(s.dots.size())));if(!count)return 0;auto cells=area(s,team,count);s.dots.reserve(s.dots.size()+cells.size());for(int p:cells){Dot* d=new Dot(p%W,p/W,team);s.field[d->x][d->y]=d;s.dots.push_back(d);s.players[team].score++;}return int(cells.size());}
int Items::relocate(State& s,int team,int x,int y){const int W=s.map->width;
 if(!inside(s,x,y)||s.map->isWall(x,y))return 0;
 std::vector<Dot*> army;for(auto d:s.dots)if(d->team==team){army.push_back(d);s.field[d->x][d->y]=nullptr;}
 auto cells=area(s,team,int(army.size()),x,y);bool fits=!army.empty()&&cells.size()==army.size();
 for(size_t i=0;i<army.size();i++){Dot* d=army[i];if(fits){d->x=cells[i]%W;d->y=cells[i]/W;}s.field[d->x][d->y]=d;}if(fits){s.operations->clearTeam(s,team);if(s.expedition)s.expedition->seats[team].teleports++;}return fits?int(army.size()):0;
}
void Items::exitPhase(State& s,int team){if(s.localFlow&&s.localFlow->recoverPhasing(team))return;const int W=s.map->width,H=s.map->height;[[maybe_unused]] const int N=W*H;
 std::vector<int> nearest(N,-1),queue;queue.reserve(N);
 for(int y=4;y<H-4;y++)for(int x=16;x<W-16;x++)if(!s.map->isWall(x,y)&&!s.field[x][y]&&!blockedByPickup(x,y)){int p=y*W+x;nearest[p]=p;queue.push_back(p);}
 size_t floorCount=queue.size(),fallback=0;
 for(size_t at=0;at<queue.size();at++){int p=queue[at],y=p/W;for(auto delta:{-1,1,-W,W}){int q=p+delta;if(q<0||q>=N||(std::abs(delta)==1&&q/W!=y)||nearest[q]>=0)continue;nearest[q]=nearest[p];queue.push_back(q);}}
 for(auto d:s.dots)if(d->team==team&&s.map->isWall(d->x,d->y)){
  int p=nearest[d->y*W+d->x];if(p<0)continue;
  if(s.field[p%W][p/W]){int found=-1;for(int radius=1;radius<=24&&found<0;radius++)for(int dy=-radius;dy<=radius&&found<0;dy++)for(int dx=-radius;dx<=radius;dx++){if(std::abs(dx)!=radius&&std::abs(dy)!=radius)continue;int x=p%W+dx,y=p/W+dy;if(inside(s,x,y)&&!s.map->isWall(x,y)&&!s.field[x][y]&&!blockedByPickup(x,y)){found=y*W+x;break;}}
   if(found<0){while(fallback<floorCount&&s.field[queue[fallback]%W][queue[fallback]/W])fallback++;if(fallback<floorCount)found=queue[fallback++];}p=found;
  }
  if(p>=0){s.field[d->x][d->y]=nullptr;d->x=p%W;d->y=p/W;s.field[d->x][d->y]=d;}
 }
}
void Items::quarry(State& s,int team){if(s.expedition)return;const int W=s.map->width;
    if(opposed(s,team,ROCKSEAL))return;
    std::vector<int> cells;cells.reserve(64);
    for(auto d:s.dots){if(d->team!=team)continue;
        for(int dy=-1;dy<=1;dy++)for(int dx=-1;dx<=1;dx++){
            if(int(cells.size())>=64)break;int x=int(d->x)+dx,y=int(d->y)+dy;
            if(s.map->excavate(x,y))cells.push_back(y*W+x);
        }
        if(cells.size()>=64)break;
    }
    for(int p:cells)if(quarryBudget[team]>0&&!opposed(s,team,ANTIGROW)&&int(s.dots.size())<MAX_PARTICLES&&!s.field[p%W][p/W]&&!blockedByPickup(p%W,p/W)){
        Dot* d=new Dot(p%W,p/W,team);s.field[d->x][d->y]=d;s.dots.push_back(d);s.players[team].score++;quarryBudget[team]--;
    }
}

void Items::grant(State& s,int team,int kind,int x,int y){
 if(team<0||team>=s.teamCount||kind<0||kind>=COUNT+ACTIVE_COUNT||s.players[team].score<=0)return;
 if(kind>=COUNT){if(stock[team][kind-COUNT]<STOCK_CAP){stock[team][kind-COUNT]++;emit(kind,team,x,y,kind==ACTIVE_EVAPORATE?0:1);}return;}
 capture(s);int amount=0;
 switch(kind){
 case DOUBLE:amount=grow(s,team,std::min(std::max(1,s.players[team].score/4),std::max(1,s.dotsPerTeam/2)));break;
 case QUARRY:if(opposed(s,team,ROCKSEAL)){amount=-1;break;}until[team][QUARRY]=elapsed+EFFECT_MS;quarryBudget[team]=std::min(500,std::max(1,s.dotsPerTeam/4));break;
 case FREEZE:freezeEnemies(s,team,EFFECT_MS);break;
 case PHASE:if(opposed(s,team,PHASENAIL)){amount=-1;break;}until[team][PHASE]=elapsed+EFFECT_MS;break;
 case INVINCIBLE:if(opposed(s,team,SHATTER)){amount=-1;break;}until[team][INVINCIBLE]=elapsed+EFFECT_MS;break;
 case DEATH:
  if(stock[team][EVAPORATE_SLOT]<STOCK_CAP){stock[team][EVAPORATE_SLOT]++;emit(ACTIVE_EVAPORATE,team,x,y,0);}
  return;
 case TELEPORT:case FRIEND:pending[team]=kind;nonce[team]=(last.serial+1)%30000+1;break;
 case INVISIBLE:if(opposed(s,team,REVEAL)){amount=-1;break;}until[team][INVISIBLE]=elapsed+EFFECT_MS;break;
 case REVEAL:until[team][REVEAL]=elapsed+EFFECT_MS;for(int t=0;t<s.teamCount;t++)if(!s.allied(team,t))until[t][INVISIBLE]=0;break;
 case RESET:resetSpawned=true;if(opposed(s,team,CAUSAL)){amount=-1;break;}if(s.expedition)rewindPending=true;else rewind(s);break;
 case ANTIGROW:case ROCKSEAL:case ANCHOR:case CAUSAL:until[team][kind]=elapsed+EFFECT_MS;break;
 case THAW:until[team][THAW]=elapsed+EFFECT_MS;for(int t=0;t<s.teamCount;t++)if(s.allied(team,t))thaw(s,t,EFFECT_MS);break;
 case PHASENAIL:until[team][PHASENAIL]=elapsed+EFFECT_MS;for(int t=0;t<s.teamCount;t++)if(!s.allied(team,t)&&active(t,PHASE)){exitPhase(s,t);until[t][PHASE]=0;}break;
 case SHATTER:until[team][SHATTER]=elapsed+EFFECT_MS;for(int t=0;t<s.teamCount;t++)if(!s.allied(team,t))until[t][INVINCIBLE]=0;break;
 case WARD:until[team][WARD]=elapsed+EFFECT_MS;break;
 case LIBERTY:{until[team][LIBERTY]=elapsed+EFFECT_MS;if(s.alliances[team]==truceA||s.alliances[team]==truceB){truceUntil=0;for(auto& buffs:until)buffs[FRIEND]=0;}break;}
 default:break;
 }
 emit(kind,team,x,y,amount,-1,(kind==TELEPORT||kind==DEATH||kind==FRIEND)?1:0);
}
bool Items::command(State& s,int team,int token,int x,int y){const int W=s.map->width,H=s.map->height;
 int kind=pending[team];if(!kind||nonce[team]!=token||s.players[team].score<=0||isFrozenSolid(team)||warmup>0)return false;
 int n=0,target=-1,fx=x,fy=y;int signature=(token*7919+x*479+y)*31+kind;
 auto reject=[&](){if(attempt[team]!=signature){attempt[team]=signature;emit(kind,team,std::max(0,std::min(W-1,x)),std::max(0,std::min(H-1,y)),-1,-1,3);}return false;};
 if(kind==TELEPORT){if(opposed(s,team,ANCHOR))return reject();n=relocate(s,team,x,y);if(!n)return reject();}
 else {target=x;if(target<0||target>=s.teamCount||s.players[target].score<=0||s.allied(team,target))return reject();
  int sx=0,sy=0;for(auto d:s.dots)if(d->team==target){sx+=d->x;sy+=d->y;}fx=sx/s.players[target].score;fy=sy/s.players[target].score;
  if(concealedFrom(s,team,target))return reject();
  if(kind==DEATH){if(active(target,INVINCIBLE))return reject();pending[team]=0;deathOwner[target]=team;deathStrike(s,target);return true;}
  else if(kind==FRIEND){if(protectedBy(s,target,LIBERTY)||truceUntil>elapsed)return reject();truceA=s.alliances[team];truceB=s.alliances[target];truceUntil=elapsed+EFFECT_MS;until[team][FRIEND]=truceUntil;n=1;}

 }
 pending[team]=0;emit(kind,team,fx,fy,n,target,kind==DEATH?4:2);return true;
}
static bool isHighSwingItem(int kind){
 return kind==Items::FREEZE||kind==Items::DEATH||kind==Items::INVINCIBLE||kind==Items::RESET||
        kind==Items::ACTIVE_FREEZE||kind==Items::ACTIVE_BLACK_HOLE||kind==Items::ACTIVE_EVAPORATE;
}
int Items::devour(State& s,Pickup& pickup){
 const bool antiSteal=s.modes&&(s.modes->flags&ModesExt::FLAG_ENDGAME_FAIR)!=0&&(s.modes->flags&ModesExt::FLAG_SANDBOX)==0&&isHighSwingItem(pickup.kind)&&int(s.dots.size())>=120;
 const int totalDots=int(s.dots.size());
 auto eligible=[&](int team){
  if(!pickupAllowed(team,pickup.kind))return false;
  if(antiSteal){int sc=s.players[team].score;if(sc<15||sc*20<totalDots)return false;}
  return true;
 };
 std::array<int,MAX_TEAMS> contact{},spent{};pickup.eater=-1;
 const int reach=radiusForHp(pickup.hp)+2;
 auto count=[&](const Dot* d){
  if(!d||!eligible(d->team)||(isFrozenSolid(d->team)&&pickup.kind!=THAW&&pickup.kind!=ACTIVE_CLEANSE))return;
  if(square(int(d->x)-pickup.x)+square(int(d->y)-pickup.y)<=square(reach)&&clear(s,d->x,d->y,pickup.x,pickup.y))contact[d->team]++;
 };
 if(shore){
  // The field owns exactly one particle per occupied cell. Only inspect the
  // small disc around each cache, even on a six-army board.
  for(int x=std::max(0,pickup.x-reach);x<=std::min(s.map->width-1,pickup.x+reach);x++)
   for(int y=std::max(0,pickup.y-reach);y<=std::min(s.map->height-1,pickup.y+reach);y++)count(s.field[x][y]);
 }else for(auto d:s.dots)count(d);
 const int rotation=(wave+elapsed/STEP_MS)%s.teamCount;
 // Shared capped damage: even a dense army must devour for >=2.1 simulation seconds.
 int cursor=rotation;
 for(int hit=0;hit<MAX_DEVOUR_PER_STEP&&pickup.hp>0;hit++){
  int team=-1;for(int n=0;n<s.teamCount;n++){int t=(cursor+n)%s.teamCount;if(spent[t]<contact[t]){team=t;break;}}
  if(team<0)break;spent[team]++;pickup.damage[team]++;pickup.hp--;pickup.eater=team;cursor=(team+1)%s.teamCount;
 }
 if(pickup.hp>0)return -1;
 int winner=-1,best=0;
 for(int n=0;n<s.teamCount;n++){int t=(rotation+n)%s.teamCount;if(s.players[t].score>0&&eligible(t)&&pickup.damage[t]>best){winner=t;best=pickup.damage[t];}}
 // If every previous contributor became ineligible, a future eligible contact
 // must be able to finish the object instead of leaving an uncollectable zero HP body.
 if(winner<0)pickup.hp=1;
 return winner;
}
void Items::collect(State& s){for(auto& pickup:pickups){if(pickup.kind<0)continue;
 int winner=devour(s,pickup);
 if(winner>=0){int kind=pickup.kind,x=pickup.x,y=pickup.y;pickup.kind=-1;int before=epoch;grant(s,winner,kind,x,y);if(before!=epoch)return;}
}}
void Items::deathStrike(State& s,int target){
 int owner=deathOwner[target];until[target][DEATH]=0;deathOwner[target]=-1;
 if(owner<0||s.players[owner].score<=0||s.players[target].score<=0||s.allied(owner,target))return;
 int x=0,y=0;for(auto d:s.dots)if(d->team==target){x+=d->x;y+=d->y;}x/=s.players[target].score;y/=s.players[target].score;
 if(active(target,WARD)){until[target][WARD]=0;emit(WARD,target,x,y,1,owner,2);emit(DEATH,owner,x,y,-1,target,5);return;}
 if(active(target,INVINCIBLE)){emit(DEATH,owner,x,y,-1,target,3);return;}
 int loss=s.players[target].score/2,removed=0,seen=0;
 if(loss<=0)return;
 std::vector<Dot*> alive;alive.reserve(s.dots.size());
 for(auto d:s.dots){
  if(d->team==target&&!d->isKing&&removed<loss&&((seen++&1)==0||s.players[target].score-seen<=loss-removed)){
   s.field[d->x][d->y]=nullptr;delete d;removed++;
  }else alive.push_back(d);
 }
 s.dots.swap(alive);s.players[target].score-=removed;s.points.resize(s.dots.size()*3,0);s.colours.resize(s.dots.size()*4,1);emit(DEATH,owner,x,y,removed,target,2);
}
void Items::end(State& s){if(!enabled||warmup>0)return;if(s.expedition)s.expedition->end(s);if(elapsed/STEP_MS%14==0)for(int t=0;t<s.teamCount;t++)if(active(t,QUARRY))quarry(s,t);if(!s.expedition)collect(s);
 bool sandbox=s.modes&&(s.modes->flags&(ModesExt::FLAG_SANDBOX|ModesExt::FLAG_NO_ITEMS))!=0;
 if(!sandbox&&warmup==0&&wave>0&&!hasPickups()){
  if(shore)nextWave=std::min(nextWave,elapsed+1330);
  else if(nextWave<0)nextWave=elapsed+STEP_MS;
 }
 if(s.points.size()!=s.dots.size()*3){s.points.resize(s.dots.size()*3,0);s.colours.resize(s.dots.size()*4,1);}}

void Items::freezeEnemies(State& s,int team,int duration){
 for(int t=0;t<s.teamCount;t++)if(!s.allied(team,t)&&s.players[t].score>0&&!protectedBy(s,t,THAW)&&immunity[t]<=elapsed&&!active(t,FREEZE)){
  int dur=s.modes?s.modes->freezeDuration(t,duration):duration;
  freezeStart[t]=elapsed;freezeBrokenMs[t]=0;freezeLastStruggle[t]=elapsed-FREEZE_BREAK_COOLDOWN_MS;
  until[t][FREEZE]=elapsed+dur;immunity[t]=elapsed+dur+THAW_GRACE;
 }
 for(auto d:s.dots){d->freezeUntil=until[d->team][FREEZE];d->freezeImmuneUntil=immunity[d->team];}
}
void Items::thaw(State& s,int team,int duration){
 bool frozen=active(team,FREEZE);until[team][FREEZE]=0;freezeStart[team]=-1;freezeBrokenMs[team]=freezeLastStruggle[team]=0;
 immunity[team]=frozen?elapsed+duration:std::max(immunity[team],elapsed+duration);
 for(auto d:s.dots)if(d->team==team){d->freezeUntil=0;d->freezeImmuneUntil=immunity[team];}
}
bool Items::canPlaceHole(const State& s,int x,int y)const{
 // Never clamp a miss into a cast. Check terrain again when executing a
 // queued touch: a wall or pickup can change since the drag preview.
 return x>=0&&y>=0&&x<s.map->width&&y<s.map->height
     &&!s.map->isWall(x,y)&&!blockedByPickup(x,y)
     &&(!s.expedition||!s.expedition->blockedByLoot(x,y));
}
int Items::activate(State& s,int team,int serial,int kind,int X,int Y){
 if(team<0||team>=s.teamCount||kind<0||kind>=ACTIVE_COUNT)return Expedition::INVALID;
 auto& seen=activeSeen[team];if(std::find(seen.begin(),seen.end(),serial)!=seen.end())return Expedition::STALE;
 seen.push_back(serial);if(seen.size()>256)seen.pop_front();
 activeSerial[team]=serial;
 auto result=[&](int r){return activeResult[team]=r;};
 if(s.players[team].score<=0||(s.expedition&&s.expedition->cutoff>=0))return result(Expedition::FINISHED);
 if(!stock[team][kind])return result(Expedition::EMPTY);
 if(ready[team][kind]>elapsed)return result(Expedition::COOLDOWN);
 int x=0,y=0,cooldown=0,evapTotal=0;
 if(kind==0){if(isFrozenSolid(team))return result(Expedition::BLOCKED);freezeEnemies(s,team,FREEZE_MS);cooldown=FREEZE_COOLDOWN;}
 else if(kind==1){
  thaw(s,team,CLEANSE_MS);
  if(pulling(team)){holeExempt[team]=true;resetPullOffsets(s,team);}
  cooldown=CLEANSE_COOLDOWN;
 }else if(kind==BLACK_HOLE_SLOT){
  if(isFrozenSolid(team)||blackHoleActive()||warmup>0)return result(Expedition::BLOCKED);
  // Existing replay, demo and computer orders have no coordinates.
  const bool fixed=X==-1&&Y==-1;
  if(!fixed&&!canPlaceHole(s,X,Y))return result(Expedition::INVALID);
  holeX=x=!fixed?X:heartX?heartX:s.map->width/2;
  holeY=y=!fixed?Y:heartY?heartY:s.map->height/2;
  holeStart=elapsed;holeUntil=elapsed+BLACK_HOLE_MS;holeAbsorbed=0;lastHoleAbsorb=-1;holeExempt.fill(false);
 }else{
  if(isFrozenSolid(team)||warmup>0)return result(Expedition::BLOCKED);
  std::array<int,MAX_TEAMS> targetLoss{},targetRemoved{},targetSeen{},sumX{},sumY{},cnt{};
  bool anyValid=false;
  for(auto d:s.dots){if(d->team<s.teamCount){sumX[d->team]+=d->x;sumY[d->team]+=d->y;cnt[d->team]++;}}
  for(int e=0;e<s.teamCount;e++){
   if(s.allied(team,e)||s.players[e].score<=1)continue;
   int ex=cnt[e]?sumX[e]/cnt[e]:s.map->width/2,ey=cnt[e]?sumY[e]/cnt[e]:s.map->height/2;
   if(active(e,INVINCIBLE)){emit(DEATH,team,ex,ey,-1,e,3);continue;}
   if(active(e,WARD)){until[e][WARD]=0;emit(WARD,e,ex,ey,1,team,2);emit(DEATH,team,ex,ey,-1,e,5);anyValid=true;continue;}
   int loss=s.players[e].score/2;
   if(loss>0){targetLoss[e]=loss;anyValid=true;}
  }
  if(!anyValid)return result(Expedition::BLOCKED);
  std::vector<Dot*> alive;alive.reserve(s.dots.size());
  for(auto d:s.dots){
   int e=d->team;
   if(e<s.teamCount&&targetLoss[e]>0&&!d->isKing&&targetRemoved[e]<targetLoss[e]){
    int remTotal=s.players[e].score-targetSeen[e];
    int need=targetLoss[e]-targetRemoved[e];
    targetSeen[e]++;
    if(((targetSeen[e]&1)==1)||remTotal<=need){
     if(shore&&s.localFlow)s.localFlow->particleLost(*d,ACTIVE_EVAPORATE);
     s.field[d->x][d->y]=nullptr;delete d;targetRemoved[e]++;continue;
    }
   }else if(e<s.teamCount&&targetLoss[e]>0){targetSeen[e]++;}
   alive.push_back(d);
  }
  s.dots.swap(alive);
  for(int e=0;e<s.teamCount;e++){
   if(targetRemoved[e]>0){
    s.players[e].score-=targetRemoved[e];
    evapTotal+=targetRemoved[e];
    int ex=cnt[e]?sumX[e]/cnt[e]:s.map->width/2,ey=cnt[e]?sumY[e]/cnt[e]:s.map->height/2;
    emit(DEATH,team,ex,ey,targetRemoved[e],e,2);
   }
  }
  s.points.resize(s.dots.size()*3,0);s.colours.resize(s.dots.size()*4,1);
  if(cnt[team]>0){x=sumX[team]/cnt[team];y=sumY[team]/cnt[team];}
  cooldown=EVAPORATE_COOLDOWN;
 }
 stock[team][kind]--;ready[team][kind]=elapsed+cooldown;
 emit(COUNT+kind,team,x,y,evapTotal,-1,2);return result(Expedition::OK);
}
void Items::appendBlackHoleFacts(std::vector<int>& out,int viewer)const{
 out.insert(out.end(),{BLACK_HOLE_FACTS,holeStart,holeUntil,viewer>=0?stock[viewer][BLACK_HOLE_SLOT]:0,
                       viewer>=0&&holeExempt[viewer]?1:0,holeAbsorbed,lastHoleAbsorb,
                       viewer>=0?stock[viewer][EVAPORATE_SLOT]:0,viewer>=0?ready[viewer][EVAPORATE_SLOT]:0});
}
std::vector<int> Items::activeSnapshot(const State& s,int viewer)const{
 std::vector<int> out{0x4c574131,elapsed,s.teamCount};
 for(int t=0;t<s.teamCount;t++){
  bool own=viewer<0||viewer==t;
  for(int v:{stock[t][0],stock[t][1],ready[t][0],ready[t][1],until[t][FREEZE],immunity[t],activeSerial[t],activeResult[t],stock[t][BLACK_HOLE_SLOT],int(holeExempt[t])})out.push_back(own?v:0);
 }appendBlackHoleFacts(out,viewer);
 out.push_back(EVAP_FACTS);
 for(int t=0;t<s.teamCount;t++){bool own=viewer<0||viewer==t;out.push_back(own?stock[t][EVAPORATE_SLOT]:0);out.push_back(own?ready[t][EVAPORATE_SLOT]:0);}
 return out;
}
std::vector<int> Items::snapshot(const State& s)const{const int W=s.map->width,H=s.map->height;[[maybe_unused]] const int N=W*H;
 std::vector<int> out={elapsed,nextWave,wave,int(s.dots.size()),MAX_PARTICLES,s.map->revision(),last.serial,last.kind,last.team,last.x,last.y,last.amount,last.at,s.players[0].score,s.players[1].score,s.players[2].score,s.players[3].score,s.players[4].score,s.players[5].score};
 for(int k=0;k<2;k++){auto p=pickups[k];for(int v:{p.kind,p.x,p.y})out.push_back(v);}
 for(int t=0;t<6;t++)for(int k=0;k<BUFF_STRIDE;k++)out.push_back(k<COUNT?std::max(0,until[t][k]-elapsed):0);
 out.push_back(0);out.push_back(epoch);
 // Read-only statistics: one pass instead of rescanning the full army six times.
 int sx[6]={},sy[6]={},n[6]={},minx[6]={W,W,W,W,W,W},miny[6]={H,H,H,H,H,H},maxx[6]={},maxy[6]={};
 for(auto d:s.dots){int t=d->team;if(t>=6)continue;sx[t]+=d->x;sy[t]+=d->y;n[t]++;minx[t]=std::min(minx[t],int(d->x));miny[t]=std::min(miny[t],int(d->y));maxx[t]=std::max(maxx[t],int(d->x));maxy[t]=std::max(maxy[t],int(d->y));}
 for(int t=0;t<6;t++)for(int v:{pending[t],nonce[t],n[t]?sx[t]/n[t]:0,n[t]?sy[t]/n[t]:0,minx[t],miny[t],maxx[t],maxy[t],s.alliances[t],n[t]})out.push_back(v);
 out.push_back(warmup);out.push_back(int(events.size()));for(auto e:events)for(int v:{e.serial,e.kind,e.team,e.x,e.y,e.amount,e.at,e.target,e.stage})out.push_back(v);
 // Bounded actual particle samples for effect hulls/ice/shield/ghost trails.
 std::vector<int> samples;int counts[6]={};for(auto d:s.dots){if(d->team>=6)continue;int stride=std::max(1,s.players[d->team].score/72);if((counts[d->team]++%stride)==0&&int(samples.size())<6*96*3)for(int v:{int(d->team),int(d->x),int(d->y)})samples.push_back(v);}
 out.push_back(int(samples.size()/3));out.insert(out.end(),samples.begin(),samples.end());
 // Bounded balancing state; preserve fixed header and final trailer.
 auto act=activeSnapshot(s);out.insert(out.end(),act.begin(),act.end());
 out.push_back(0x4c573137);for(int v:{resetSpawned?1:0,truceA,truceB,truceUntil})out.push_back(v);for(int t=0;t<6;t++)out.push_back(quarryBudget[t]);for(int t=0;t<6;t++)out.push_back(deathOwner[t]);
 // Health block precedes the existing fixed six-slot trailer. Hash includes contributions.
 out.push_back(0x4c574850);out.push_back(MAX_PICKUPS);
 for(const auto& p:pickups){int leader=-1,best=0;for(int t=0;t<6;t++)if(p.damage[t]>best){leader=t;best=p.damage[t];}for(int v:{p.kind<0?0:p.hp,PICKUP_HP,leader,p.eater})out.push_back(v);for(int t=0;t<6;t++)out.push_back(p.damage[t]);}
 out.push_back(0x4c573136);out.push_back(MAX_PICKUPS);for(auto p:pickups)for(int v:{p.kind,p.x,p.y})out.push_back(v);int history=0;for(int k=0;k<COUNT;k++)if(previousKinds[k])history|=1<<k;out.push_back(history);out.push_back((suppressResetWave?1:0)|(resetSpawned?2:0));return out;
}
