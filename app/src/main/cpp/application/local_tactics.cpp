// SPDX-License-Identifier: GPL-3.0-or-later
#include "local_tactics.hpp"
#include "minimap_sight.hpp"
#include "modes_ext.hpp"
#include <algorithm>
#include <cmath>
#include <limits>
#include <queue>
namespace {
int sq(int n){return n*n;}
float length(int x,int y,int xx,int yy){return std::sqrt(float(sq(x-xx)+sq(y-yy)));}
constexpr int INF=100000000;
}
void LocalTactics::reset(){
 width=height=0;revision=epoch=-1;builtAt=-10000;
 nodes.clear();visits.clear();decisions={};
 prevCx.fill(-1);prevCy.fill(-1);velStamp.fill(-1);
 velX.fill(0.f);velY.fill(0.f);
}
bool LocalTactics::clear(const State& s,int x,int y,int tx,int ty,int ignore,bool phase)const {
 if(tx<16||ty<4||tx>=width-16||ty>=height-4)return false;
 if(!phase&&!minimap_sight::clear(s,x,y,tx,ty))return false;
 if(!s.items->enabled)return true;
 const float dx=float(tx-x),dy=float(ty-y),d=dx*dx+dy*dy;
 for(int k=0;k<6;k++){const auto& p=s.items->pickups[k];if(p.kind<0||k==ignore)continue;float u=d?std::max(0.f,std::min(1.f,((p.x-x)*dx+(p.y-y)*dy)/d)):0;
  if(sq(Items::radiusForHp(p.hp))>=(x+u*dx-p.x)*(x+u*dx-p.x)+(y+u*dy-p.y)*(y+u*dy-p.y))return false;
 }return true;
}
void LocalTactics::build(const State& s){
 width=s.map->width;height=s.map->height;cols=(width+GRID-1)/GRID;rows=(height+GRID-1)/GRID;bcols=(width+BIN-1)/BIN;brows=(height+BIN-1)/BIN;
 nodes.assign(cols*rows,Node{});cost.resize(nodes.size());parent.resize(nodes.size());
 if(visits.size()!=size_t(bcols*brows*6))visits.assign(bcols*brows*6,-100000);
 for(int cy=0;cy<rows;cy++)for(int cx=0;cx<cols;cx++){auto& n=nodes[cy*cols+cx];int best=INF;
  // Build and execution must use the same playable control bounds. A floor
  // pixel under the edge/sidebar must never become an unreachable graph goal.
  for(int y=std::max(4,cy*GRID);y<std::min(height-4,(cy+1)*GRID);y++)for(int x=std::max(16,cx*GRID);x<std::min(width-16,(cx+1)*GRID);x++){int d=sq(x-cx*GRID-GRID/2)+sq(y-cy*GRID-GRID/2);if(d<best&&!s.map->isWall(x,y)){best=d;n.x=short(x);n.y=short(y);}}
 }
 const int dx[]={1,-1,0,0},dy[]={0,0,1,-1};
 for(int y=0;y<rows;y++)for(int x=0;x<cols;x++){auto& n=nodes[y*cols+x];if(n.x<0)continue;for(int d=0;d<4;d++){int xx=x+dx[d],yy=y+dy[d];if(xx<0||xx>=cols||yy<0||yy>=rows)continue;const auto& z=nodes[yy*cols+xx];if(z.x>=0&&minimap_sight::clear(s,n.x,n.y,z.x,z.y))n.edges|=1u<<d;}}
 revision=s.map->revision();builtAt=s.items->elapsed;
}
int LocalTactics::nodeAt(const State& s,int x,int y)const {
 int best=-1,dist=INF;
 for(int cy=std::max(0,y/GRID-2);cy<std::min(rows,y/GRID+3);cy++)for(int cx=std::max(0,x/GRID-2);cx<std::min(cols,x/GRID+3);cx++){
  int i=cy*cols+cx;const auto& n=nodes[i];int d=sq(n.x-x)+sq(n.y-y);if(n.x>=0&&d<dist&&clear(s,x,y,n.x,n.y)){best=i;dist=d;}}
 return best;
}
void LocalTactics::observe(const State& s,int team,int level){
 const int size=bcols*brows;known.assign(size*6,0);friendly.assign(size,0);hostile.assign(size,0);visibleTotals.fill(0);
 for(int t=0;t<6;t++)allies[t]=s.allied(team,t);
 // Classic 2D has no fog-of-war for human players: Hard/Master AI gets fair full-map
 // visibility of all non-cloaked armies (still strictly honoring concealedFrom/cloak).
 const bool fullMapFair=(level>=2);
 const int scoutRangeSq=(level>=1)?(280*280):(160*160);
 const int binRange=(level>=1)?9:5;
 for(int i=0;i<size;i++)for(int t=0;t<6;t++){
  const auto& e=spots[t*size+i];
  if(!e.count||s.items->concealedFrom(s,team,t))continue;
  bool visible=allies[t]||fullMapFair;
  if(!visible){
   int cx=i%bcols,cy=i/bcols;
   for(int yy=std::max(0,cy-binRange);yy<std::min(brows,cy+binRange+1)&&!visible;yy++)
    for(int xx=std::max(0,cx-binRange);xx<std::min(bcols,cx+binRange+1)&&!visible;xx++)
     for(int a=0;a<6&&!visible;a++)if(allies[a]){
      for(auto p:spots[a*size+yy*bcols+xx].scout)
       if(p[0]>=0&&sq(p[0]-e.x)+sq(p[1]-e.y)<=scoutRangeSq&&(level>=1||minimap_sight::clear(s,p[0],p[1],e.x,e.y))){visible=true;break;}
     }
  }
  if(!visible)continue;
  known[t*size+i]=1;visibleTotals[t]+=e.count;
  float force=e.count*.55f+e.health/18.f;
  if(s.items->active(t,Items::FREEZE))force*=.15f;
  if(s.items->active(t,Items::INVINCIBLE))force*=4.5f;
  (allies[t]?friendly:hostile)[i]+=force;
 }
}
float LocalTactics::power(const std::vector<float>& field,int x,int y,int radius)const {
 float sum=0;int cx=x/BIN,cy=y/BIN;
 for(int yy=std::max(0,cy-radius);yy<std::min(brows,cy+radius+1);yy++)for(int xx=std::max(0,cx-radius);xx<std::min(bcols,cx+radius+1);xx++)sum+=field[yy*bcols+xx];return sum;
}
void LocalTactics::search(const State& s,int start,int team,bool brave){
 std::fill(cost.begin(),cost.end(),INF);std::fill(parent.begin(),parent.end(),-1);cost[start]=0;
 // Dial queue: integer edge weights 10..45, same shortest-path cost without a
 // heap allocation/comparison for every cell. Terrain edges were already checked.
 (void)s;std::array<std::vector<int>,46> open;std::array<size_t,46> read{};open[0].push_back(start);int pending=1,current=0;const int delta[]={1,-1,cols,-cols};
 float scale=std::max(80,totals[team]);std::vector<int> risk(bcols*brows,0);for(size_t b=0;b<risk.size();b++)if(!brave)risk[b]=int(std::min(35.f,std::max(0.f,hostile[b]-friendly[b]*.7f)*30.f/scale));
 while(pending){int bucket=current%46;if(read[bucket]>=open[bucket].size()){open[bucket].clear();read[bucket]=0;current++;continue;}int at=open[bucket][read[bucket]++];pending--;if(current!=cost[at])continue;
  for(int d=0;d<4;d++)if(traversal[at]&(1u<<d)){int to=at+delta[d];const auto& z=nodes[to];
   int b=(z.y/BIN)*bcols+z.x/BIN;int next=current+10+risk[b];
   if(next<cost[to]){cost[to]=next;parent[to]=at;open[next%46].push_back(to);pending++;}
  }
 }
}
float LocalTactics::itemValue(const State& s,int team,int slot,float own,float danger,int level)const {
 const auto& p=s.items->pickups[slot];auto& it=*s.items;int k=p.kind;if(k<0)return -10000;
 if(k>=Items::COUNT){
  if(!it.pickupAllowed(team,k))return -10000;
  float v=(k==Items::ACTIVE_CLEANSE)?145.f:(k==Items::ACTIVE_EVAPORATE?225.f:(k==Items::ACTIVE_FREEZE?205.f:190.f));
  if(level>=2)v+=25.f;
  return v+40.f*(1.f-p.hp/float(Items::PICKUP_HP));
 }
 const float base[]={145,95,185,90,0,75,185,195,105,45,35,50,40,25,35,45,65,35,95,40};float v=base[k];
 if(totals[team]<=20)v*=.45f; // Prevent tiny stragglers from obsessively sniping reversal items.
 const int counter[]={9,10,11,12,13,14,15,16,17,-1,-1,-1,-1,-1,-1,-1,-1,-1,19,-1};
 if(counter[k]>=0&&it.opposed(s,team,counter[k]))v=8;
 if(it.active(team,k)&&it.until[team][k]-it.elapsed>8000)v*=.15f;
 if(k==Items::RESET)v=totals[team]<s.dotsPerTeam*.55f?235.f:-500.f;
 if(k==Items::THAW&&it.active(team,Items::FREEZE))v=420;
 if(k==Items::SHATTER||k==Items::REVEAL||k==Items::PHASENAIL||k==Items::WARD||k==Items::LIBERTY){
  int effect=k==Items::SHATTER?6:k==Items::REVEAL?18:k==Items::PHASENAIL?5:k==Items::WARD?7:8;
  for(int t=0;t<6;t++)if(!allies[t]&&visibleTotals[t]&&(it.active(t,effect)||it.pending[t]==effect))v+=140;
 }
 for(const auto& q:it.pickups)if(q.kind>=0&&q.kind<Items::COUNT&&counter[q.kind]==k&&power(hostile,q.x,q.y)>0)v+=75;
 if((k==Items::TELEPORT||k==Items::DEATH||k==Items::FRIEND)&&it.pending[team])v*=.25f;
 if(danger>own*1.15f&&(k==Items::INVINCIBLE||k==Items::FREEZE||k==Items::FRIEND||k==Items::TELEPORT))v+=90;
 if(k==Items::DOUBLE&&s.dots.size()>=Items::MAX_PARTICLES)v=0;
 return v+38.f*(1.f-p.hp/float(Items::PICKUP_HP));
}
bool LocalTactics::landing(const State& s,int team,int x,int y,int& tx,int& ty)const {
 auto occupiedKnown=[&](int x2,int y2){const Dot* dot=s.field[x2][y2];if(!dot||dot->team==team)return false;int bucket=(y2/BIN)*bcols+x2/BIN;return known[dot->team*bcols*brows+bucket]!=0;};
 for(int radius=16;radius<=64;radius+=16)for(int k=0;k<8;k++){
  int xx=x+int(std::cos(k*3.14159265/4)*radius),yy=y+int(std::sin(k*3.14159265/4)*radius);
  if(xx<20||yy<8||xx>=width-20||yy>=height-8||s.map->isWall(xx,yy)||s.items->blockedByPickup(xx,yy))continue;
  if(power(hostile,xx,yy)>std::max(50,totals[team])*1.1f)continue;
  if(occupiedKnown(xx,yy))continue;
  std::vector<unsigned char> seen(width*height,0);std::vector<int> q;q.reserve(totals[team]+128);q.push_back(yy*width+xx);seen[q[0]]=1;int count=0;
  for(size_t at=0;at<q.size()&&count<totals[team];at++){int p=q[at];count++;for(int d:{-1,1,-width,width}){int v=p+d,vx=v%width,vy=v/width;if(vx<16||vx>=width-16||vy<4||vy>=height-4||seen[v]||s.map->isWall(vx,vy)||s.items->blockedByPickup(vx,vy)||occupiedKnown(vx,vy))continue;seen[v]=1;q.push_back(v);}}
  if(count>=totals[team]){tx=xx;ty=yy;return true;}
 }
 return false;
}
std::array<short,60> LocalTactics::plan(const State& s,unsigned mask,int level){
 std::array<short,60> out;out.fill(-1);if(!(mask&63))return out;
 const int now=s.items->elapsed;
 if(epoch!=s.items->epoch||width!=s.map->width||height!=s.map->height){reset();epoch=s.items->epoch;build(s);}
 else if(revision!=s.map->revision()&&now-builtAt>=420)build(s);
 traversal.resize(nodes.size());for(size_t n=0;n<nodes.size();n++)traversal[n]=nodes[n].edges;
 const int delta[]={1,-1,cols,-cols};
 for(const auto& p:s.items->pickups)if(p.kind>=0){int r=Items::PICKUP_RADIUS+GRID;
  for(int y=std::max(0,(p.y-r)/GRID);y<std::min(rows,(p.y+r)/GRID+1);y++)for(int x=std::max(0,(p.x-r)/GRID);x<std::min(cols,(p.x+r)/GRID+1);x++){int at=y*cols+x;const auto& a=nodes[at];for(int d=0;d<4;d++)if(traversal[at]&(1u<<d)){const auto& b=nodes[at+delta[d]];if(!clear(s,a.x,a.y,b.x,b.y,-1,true))traversal[at]&=~(1u<<d);}}
 }
 const int size=bcols*brows;spots.assign(size*6,Spot{});totals.fill(0);
 std::array<long,6> sumX{},sumY{};
 for(const Dot* d:s.dots){
  int t=d->team;if(t>=6)continue;
  int i=(d->y/BIN)*bcols+d->x/BIN;
  auto& b=spots[t*size+i];b.count++;b.health+=d->health;totals[t]++;sumX[t]+=d->x;sumY[t]+=d->y;
  if(b.x<0){b.x=d->x;b.y=d->y;}
  int corner=(d->x%BIN>=16?1:0)+(d->y%BIN>=16?2:0);
  if(b.scout[corner][0]<0)b.scout[corner]={{short(d->x),short(d->y)}};
 }
 // Track smooth centroid velocity (px/sec) per team for fair intercept prediction.
 for(int t=0;t<6;t++){
  if(totals[t]<=0){prevCx[t]=prevCy[t]=-1;velX[t]=velY[t]=0.f;continue;}
  int cx=int(sumX[t]/totals[t]),cy=int(sumY[t]/totals[t]);
  if(prevCx[t]>=0&&velStamp[t]>=0&&now>velStamp[t]){
   float dt=std::max(0.05f,float(now-velStamp[t])/1000.f);
   if(dt<=1.8f){
    float ivx=std::max(-180.f,std::min(180.f,float(cx-prevCx[t])/dt));
    float ivy=std::max(-180.f,std::min(180.f,float(cy-prevCy[t])/dt));
    velX[t]=velX[t]*0.45f+ivx*0.55f;
    velY[t]=velY[t]*0.45f+ivy*0.55f;
   }
  }
  prevCx[t]=cx;prevCy[t]=cy;velStamp[t]=now;
 }

 const int switchCooldownMs=(level>=3)?140:((level>=2)?260:500);
 const float distPenalty=(level>=3)?0.055f:((level>=2)?0.068f:0.08f);

 for(int team=0;team<6;team++)if(mask&(1u<<team)){
  auto& memory=decisions[team];if(!totals[team]){memory=Decision{};continue;}
  observe(s,team,level);
  int mass=-1,bestMass=-1;
  for(int b=0;b<size;b++)if(spots[team*size+b].count){
   int sum=0,cx=b%bcols,cy=b/bcols;
   for(int yy=std::max(0,cy-1);yy<std::min(brows,cy+2);yy++)
    for(int xx=std::max(0,cx-1);xx<std::min(bcols,cx+2);xx++)sum+=spots[team*size+yy*bcols+xx].count;
   if(sum>bestMass){mass=b;bestMass=sum;}
  }
  const auto& main=spots[team*size+mass];int ox=main.x,oy=main.y;
  // Choose an actual friendly cell near the local mass centroid, not a point in a wall.
  long sx=0,sy=0;int near=0;
  for(const Dot* d:s.dots)if(d->team==team&&sq(int(d->x)-ox)+sq(int(d->y)-oy)<96*96){sx+=d->x;sy+=d->y;near++;}
  if(near){
   int cx=int(sx/near),cy=int(sy/near),best=INF;
   for(const Dot* d:s.dots)if(d->team==team){int q=sq(int(d->x)-cx)+sq(int(d->y)-cy);if(q<best){best=q;ox=d->x;oy=d->y;}}
  }
  int start=nodeAt(s,ox,oy);if(start<0){out[team*10]=short(ox);out[team*10+5]=short(oy);continue;}
  if(length(ox,oy,memory.px,memory.py)>160){memory=Decision{};memory.px=ox;memory.py=oy;memory.progressAt=now;}
  if(length(ox,oy,memory.px,memory.py)>10){memory.px=ox;memory.py=oy;memory.progressAt=now;memory.stuck=0;}
  else if(now-memory.progressAt>(level>=2?1350:2000)){memory.stuck++;memory.progressAt=now;}
  for(int b=0;b<size;b++)if(spots[team*size+b].count)visits[team*size+b]=now;
  float own=std::max(1.f,power(friendly,ox,oy)),threat=power(hostile,ox,oy);
  bool brave=s.items->active(team,Items::INVINCIBLE);
  search(s,start,team,brave);

  struct Candidate{int action,enemy,slot,x,y,node;float score;};
  Candidate chosen{EXPLORE,-1,-1,ox,oy,start,-100000};
  auto offer=[&](Candidate c){
   if(c.node<0||cost[c.node]==INF)return;
   c.score-=cost[c.node]*distPenalty;
   if(c.action==memory.action&&c.enemy==memory.enemy&&c.slot==memory.pickup&&length(c.x,c.y,memory.x,memory.y)<64&&memory.stuck==0)c.score+=(level>=3?14.f:20.f);
   if(c.action!=memory.action&&now-memory.since<switchCooldownMs&&c.action!=RETREAT)c.score-=(level>=3?18.f:28.f);
   if(c.score>chosen.score)chosen=c;
  };

  // Evaluate visible enemy clusters with snowballing, third-party skirmish poaching & threat awareness.
  int nearestEnemy=INF,nearestEnemyTeam=-1;
  int maxEnemyScore=0,totalEnemyScore=0;
  for(int e=0;e<6;e++)if(!allies[e]&&totals[e]>0){
   totalEnemyScore+=totals[e];
   if(!s.items->active(e,Items::INVINCIBLE)&&!s.items->active(e,Items::WARD))maxEnemyScore=std::max(maxEnemyScore,totals[e]);
  }
  for(int t=0;t<6;t++)if(!allies[t])for(int b=0;b<size;b++)if(known[t*size+b]){
   const auto& enemy=spots[t*size+b];int n=nodeAt(s,enemy.x,enemy.y);if(n<0||cost[n]==INF)continue;
   if(cost[n]<nearestEnemy){nearestEnemy=cost[n];nearestEnemyTeam=t;}
   float foes=std::max(1.f,power(hostile,enemy.x,enemy.y));
   float localOwn=std::max(own,float(totals[team])*0.42f);
   float ratio=localOwn/foes;
   float value=112.f+std::min(level>=2?68.f:42.f,ratio*(level>=2?34.f:22.f))+std::sqrt(float(enemy.count))*2.4f;
   // Snowball: strongly prefer crushing smaller nearby armies to expand fast.
   if(level>=2&&totals[t]<totals[team]&&totals[t]>=15)value+=std::min(48.f,float(totals[team]-totals[t])*0.18f);
   // Third-party skirmish poaching ("渔翁得利"): detect two rival enemies clashing nearby.
   if(level>=2){
    bool rivalClash=false;
    int bx=b%bcols,by=b/bcols;
    for(int yy=std::max(0,by-2);yy<std::min(brows,by+3)&&!rivalClash;yy++)
     for(int xx=std::max(0,bx-2);xx<std::min(bcols,bx+3)&&!rivalClash;xx++){
      int nb=yy*bcols+xx;
      for(int ot=0;ot<6;ot++)if(ot!=t&&!allies[ot]&&!s.allied(t,ot)&&known[ot*size+nb]&&spots[ot*size+nb].count>=12){rivalClash=true;break;}
     }
    if(rivalClash&&ratio>=0.72f)value+=(level>=3?72.f:46.f);
   }
   // Wounded cluster bonus (low average health means easy conversions).
   float avgHp=enemy.count>0?(float(enemy.health)/float(enemy.count)):float(MAX_HEALTH);
   if(avgHp<MAX_HEALTH*0.72f)value+=(MAX_HEALTH-avgHp)*2.5f;
   if(ratio<.82f&&!brave)value-=90.f*(.82f-ratio);
   if(s.items->active(t,Items::INVINCIBLE)&&!brave)value-=220.f;
   if(s.items->active(t,Items::FREEZE))value+=95.f;
   offer({ATTACK,t,-1,enemy.x,enemy.y,n,value});
  }

  for(int k=0;k<6;k++)if(s.items->pickups[k].kind>=0){
   const auto& p=s.items->pickups[k];int best=-1,travel=INF,r=Items::radiusForHp(p.hp)+3;
   for(int k2=0;k2<8;k2++){int x=p.x+int(std::cos(k2*3.14159265/4)*r),y=p.y+int(std::sin(k2*3.14159265/4)*r);int n=nodeAt(s,x,y);if(n>=0&&cost[n]<travel&&clear(s,nodes[n].x,nodes[n].y,p.x,p.y,k)){best=n;travel=cost[n];}}
   float danger=power(hostile,p.x,p.y);float value=itemValue(s,team,k,own,threat,level);
   if(danger>own&&!brave)value-=std::min(175.f,(danger-own)*.28f);
   // Do not abandon an active close engagement to chase faraway pickups.
   if(nearestEnemy<65&&threat>own*.45f&&travel>90)value*=.40f;
   offer({PICKUP,-1,k,p.x,p.y,best,value});
  }

  // 2.14 King Core awareness: shield own King in front of danger & assassinate exposed enemy Kings.
  if(s.modes&&(s.modes->flags&ModesExt::FLAG_KING)){
   const Dot* ownKing=s.modes->findKing(s,team);
   if(ownKing){
    float hpFrac=float(ownKing->kingHp)/float(std::max<uint16_t>(1,ownKing->kingMaxHp));
    float kingDanger=power(hostile,ownKing->x,ownKing->y,1);
    if(kingDanger>own*.30f||hpFrac<.82f){
     int gx=ownKing->x,gy=ownKing->y;
     // Position shield wall slightly between King and closest hostile threat so army intercepts first.
     if(level>=2&&nearestEnemyTeam>=0&&prevCx[nearestEnemyTeam]>=0){
      float dx=float(prevCx[nearestEnemyTeam]-ownKing->x),dy=float(prevCy[nearestEnemyTeam]-ownKing->y);
      float dd=std::max(1.f,std::sqrt(dx*dx+dy*dy));
      int sx2=ownKing->x+int(dx/dd*10.f),sy2=ownKing->y+int(dy/dd*10.f);
      if(sx2>=18&&sx2<width-18&&sy2>=6&&sy2<height-6&&!s.map->isWall(sx2,sy2)){gx=sx2;gy=sy2;}
     }
     int kn=nodeAt(s,gx,gy);
     float protectScore=195.f+(1.f-hpFrac)*140.f+std::min(90.f,kingDanger*.42f);
     offer({SUPPORT,-1,-1,gx,gy,kn,protectScore});
    }
   }
   for(int t=0;t<6;t++)if(!allies[t]&&totals[t]>0&&!s.items->concealedFrom(s,team,t)){
    const Dot* ek=s.modes->findKing(s,t);if(!ek)continue;
    int eb=(ek->y/BIN)*bcols+ek->x/BIN;
    if(eb<0||eb>=size||!known[t*size+eb])continue;
    int kn=nodeAt(s,ek->x,ek->y);if(kn<0||cost[kn]==INF)continue;
    float foes=std::max(1.f,power(hostile,ek->x,ek->y,1));
    if(own>=foes*(level>=3?0.55f:0.65f)||brave){
     float ekFrac=float(ek->kingHp)/float(std::max<uint16_t>(1,ek->kingMaxHp));
     float huntScore=(level>=3?205.f:175.f)+(1.f-ekFrac)*135.f+std::min(55.f,(own/foes)*26.f);
     if(s.items->active(t,Items::INVINCIBLE)&&!brave)huntScore-=220.f;
     offer({ATTACK,t,-1,ek->x,ek->y,kn,huntScore});
    }
   }
  }

  // Escape outward during black-hole warning/suction when no Cleanse is available.
  bool hasCleanseReady=(s.items->stock[team][1]>0&&s.items->ready[team][1]<=now);
  if(s.items->blackHoleActive()&&s.items->pulling(team)&&!hasCleanseReady){
   int cx=width/2,cy=height/2;
   float centerDist=length(ox,oy,cx,cy);
   if(centerDist<std::min(width,height)*.40f){
    int bestEsc=-1;float bestEscScore=-1e9f;
    for(int n=0;n<int(nodes.size());n++)if(cost[n]>=25&&cost[n]<=175){
     const auto& p=nodes[n];float nd=length(p.x,p.y,cx,cy);
     if(nd<=centerDist+16.f)continue;
     float sc=nd-power(hostile,p.x,p.y,1)*.45f-cost[n]*.28f;
     if(sc>bestEscScore){bestEscScore=sc;bestEsc=n;}
    }
    if(bestEsc>=0)offer({RETREAT,-1,-1,nodes[bestEsc].x,nodes[bestEsc].y,bestEsc,275.f});
   }
  }

  if(s.operations->mode)for(size_t k=0;k<s.operations->sites.size();k++){
   const auto& site=s.operations->sites[k];
   bool friendlySite=site.owner>=0&&s.alliances[site.owner]==s.alliances[team];
   float priority=friendlySite?(site.contested||site.claim>=0?245.f:0.f):235.f;
   float danger=power(hostile,site.x,site.y);
   if(danger>own*1.25f&&!brave)priority-=115;
   offer({EXPLORE,-1,-1,site.x,site.y,nodeAt(s,site.x,site.y),priority});
  }

  // Smart kiting & retreat for Standard / Hard / Master: escape unfavorable fights toward pickups or allies.
  float retreatRatio=(level>=3)?1.18f:((level>=2)?1.26f:1.45f);
  bool retreat=level>=1&&!brave&&nearestEnemy<155&&(threat>own*retreatRatio||(memory.action==RETREAT&&now-memory.since<900&&threat>own*.88f));
  if(retreat){
   for(int n=0;n<int(nodes.size());n++)if(cost[n]>=35&&cost[n]<=165){
    const auto& p=nodes[n];float danger=power(hostile,p.x,p.y,1),support=power(friendly,p.x,p.y,1);
    float value=185.f-std::min(145.f,danger*.35f)+std::min(45.f,support*.05f);
    // Bonus for kiting toward a reachable reversal pickup while disengaging.
    if(level>=2)for(int k=0;k<6;k++)if(s.items->pickups[k].kind>=0&&length(p.x,p.y,s.items->pickups[k].x,s.items->pickups[k].y)<72.f)value+=32.f;
    if(danger<threat*.72f)offer({RETREAT,-1,-1,p.x,p.y,n,value});
   }
  }
  if(level>=1&&bestMass<totals[team]*(level>=2?.56f:.48f)&&nearestEnemy>95)offer({REGROUP,-1,-1,ox,oy,start,135.f});
  if(level>=2)for(int t=0;t<6;t++)if(t!=team&&allies[t])for(int b=0;b<size;b++)if(spots[t*size+b].count>10){
   auto a=spots[t*size+b];float danger=power(hostile,a.x,a.y);
   if(danger>20&&danger<own+power(friendly,a.x,a.y))offer({SUPPORT,-1,-1,a.x,a.y,nodeAt(s,a.x,a.y),140.f});
  }

  // Explore unseen ground using reachable, deterministic frontier choices.
  for(int by=0;by<brows;by++)for(int bx=0;bx<bcols;bx++){
   int b=by*bcols+bx,n=(by*4+2)*cols+bx*4+2;
   if(n>=int(nodes.size())||nodes[n].x<0||cost[n]<70||cost[n]>420)continue;
   float age=std::min(1.f,(now-visits[team*size+b])/15000.f);
   unsigned tie=(unsigned(b)*2654435761u+unsigned(team+1)*2246822519u+unsigned(s.map->id)*3266489917u);
   offer({EXPLORE,-1,-1,nodes[n].x,nodes[n].y,n,60+age*20+(tie%29)*.5f});
  }

  if(memory.stuck>=2&&chosen.action!=PICKUP&&chosen.action!=ATTACK){memory=Decision{};}
  if(memory.action!=chosen.action||memory.enemy!=chosen.enemy||memory.pickup!=chosen.slot)memory.since=now;
  memory.action=chosen.action;memory.enemy=chosen.enemy;memory.pickup=chosen.slot;memory.x=chosen.x;memory.y=chosen.y;

  // Priority active-item combos (fixed in AiController so -5 packets execute cleanly!).
  int use=-1;
  bool frozenNow=s.items->active(team,Items::FREEZE);
  if(hasCleanseReady&&(frozenNow||s.items->pulling(team)))use=1;
  else if(s.items->stock[team][0]>0&&s.items->ready[team][0]<=now&&!frozenNow){
   // Smart Freeze: trigger in active close clashes, when defending endangered King, or when outnumbered up close.
   bool closeClash=(nearestEnemy<(level>=2?132:115))&&(threat>=own*0.50f||chosen.action==ATTACK||chosen.action==SUPPORT);
   if(closeClash)use=0;
  }
  if(use<0&&s.items->stock[team][3]>0&&s.items->ready[team][3]<=now&&!frozenNow){
   // Smart Half-Evaporate: cut down a rival powerhouse or when enemy coalition clearly leads.
   int leadThresh=(level>=2)?std::max(110,totals[team]*95/100):std::max(140,totals[team]*11/10);
   int coalThresh=(level>=2)?(totals[team]*165/100):(totals[team]*2);
   if(maxEnemyScore>=leadThresh||totalEnemyScore>=coalThresh)use=3;
  }
  if(use<0&&s.items->stock[team][2]>0&&s.items->ready[team][2]<=now&&!frozenNow&&!s.items->blackHoleActive()){
   // Smart Black Hole: cast when safe near map rim, OR combo with ready Cleanse to stay immune while rivals get pulled!
   bool safeRim=length(ox,oy,width/2,height/2)>std::min(width,height)*.26f;
   if(totalEnemyScore>totals[team]*(level>=2?115:130)/100&&(safeRim||(level>=2&&hasCleanseReady)))use=2;
  }
  if(use>=0){
   for(int k=0;k<10;k++)out[team*10+k]=-1;
   out[team*10]=-5;out[team*10+5]=35;
   out[team*10+1]=short(now/7%30000+1);
   out[team*10+6]=short(s.operations->generation[team]);
   out[team*10+2]=short(use);
   continue;
  }

  int tx=chosen.x,ty=chosen.y;
  bool phase=s.items->active(team,Items::PHASE)&&s.items->until[team][Items::PHASE]-now>5000&&length(ox,oy,tx,ty)<180;
  if(!clear(s,ox,oy,tx,ty,chosen.slot,phase)){
   int n=chosen.node;
   while(n>=0&&(!clear(s,ox,oy,nodes[n].x,nodes[n].y)||(memory.stuck>0&&cost[n]>40)))n=parent[n];
   if(n>=0){tx=nodes[n].x;ty=nodes[n].y;}else{tx=ox;ty=oy;}
  }
  out[team*10]=short(tx);out[team*10+5]=short(ty);

  // Pro-level 2 / 3 / 4-finger dynamic encirclement with velocity lead prediction.
  // Directly leverages Move's 2.15 Power-Diagram balanced multi-finger allocator so
  // flanks wrap left/right/rear simultaneously without crossing.
  const float pincerRange=(level>=3)?165.f:((level>=2)?135.f:108.f);
  if(chosen.action==ATTACK&&level>=1&&length(ox,oy,tx,ty)<pincerRange&&clear(s,ox,oy,tx,ty)&&(own>=threat*0.78f||brave)){
   int lxBase=tx,lyBase=ty;
   // Velocity lead intercept for Hard/Master against moving enemies.
   if(level>=2&&chosen.enemy>=0&&chosen.enemy<6){
    float leadSec=(level>=3)?0.42f:0.28f;
    float pdx=std::max(-26.f,std::min(26.f,velX[chosen.enemy]*leadSec));
    float pdy=std::max(-26.f,std::min(26.f,velY[chosen.enemy]*leadSec));
    int px=tx+int(pdx),py=ty+int(pdy);
    if(clear(s,ox,oy,px,py)){lxBase=px;lyBase=py;}
   }
   float d=std::max(1.f,length(ox,oy,lxBase,lyBase));
   float ux=float(lxBase-ox)/d,uy=float(lyBase-oy)/d;
   float perpX=-uy,perpY=ux;
   float spread=std::max(18.f,std::min(level>=3?46.f:(level>=2?40.f:28.f),std::sqrt(float(totals[team]))*0.85f));

   auto validPt=[&](int px,int py,int& rx,int& ry)->bool{
    if(px>=18&&px<width-18&&py>=6&&py<height-6&&!s.map->isWall(px,py)&&clear(s,ox,oy,px,py)){rx=px;ry=py;return true;}
    // Pull halfway back toward target center if outer flank clips a wall.
    int hx=(px+lxBase)/2,hy=(py+lyBase)/2;
    if(hx>=18&&hx<width-18&&hy>=6&&hy<height-6&&!s.map->isWall(hx,hy)&&clear(s,ox,oy,hx,hy)){rx=hx;ry=hy;return true;}
    return false;
   };

   int ptsX[4],ptsY[4],ptCount=0;
   auto pushPt=[&](int px,int py){
    int rx,ry;
    if(ptCount<4&&validPt(px,py,rx,ry)){
     // Avoid overlapping fingers closer than 12px.
     for(int i=0;i<ptCount;i++)if(sq(ptsX[i]-rx)+sq(ptsY[i]-ry)<12*12)return;
     ptsX[ptCount]=rx;ptsY[ptCount]=ry;ptCount++;
    }
   };

   // 1 & 2: Wide forward-angled left & right pincer wings.
   float fwdBias=(level>=2)?(spread*0.24f):0.f;
   pushPt(lxBase+int(perpX*spread+ux*fwdBias),lyBase+int(perpY*spread+uy*fwdBias));
   pushPt(lxBase-int(perpX*spread-ux*fwdBias),lyBase-int(perpY*spread-uy*fwdBias));

   // 3: Rear cutoff point behind the enemy to seal escape route (Hard & Master).
   if(level>=2&&totals[team]>=90){
    float rearReach=std::min(spread*0.85f,36.f);
    pushPt(lxBase+int(ux*rearReach),lyBase+int(uy*rearReach));
   }

   // 4: Direct center anvil crush for full 4-way surround when army is large (Master).
   if(level>=3&&totals[team]>=200&&ptCount>=3){
    pushPt(lxBase,lyBase);
   }

   if(ptCount>=2){
    for(int i=0;i<5;i++){
     out[team*10+i]=(i<ptCount)?short(ptsX[i]):short(-1);
     out[team*10+5+i]=(i<ptCount)?short(ptsY[i]):short(-1);
    }
   }else{
    out[team*10]=short(lxBase);out[team*10+5]=short(lyBase);
   }
  }

  int kind=s.items->pending[team],target=-1;float value=-1;
  if(!frozenNow&&s.items->warmup==0){
   if(kind==Items::DEATH||kind==Items::FRIEND){
    for(int t=0;t<6;t++)if(!allies[t]&&visibleTotals[t]){
     if(kind==Items::DEATH&&(s.items->active(t,Items::INVINCIBLE)||s.items->active(t,Items::WARD)))continue;
     if(kind==Items::FRIEND&&(s.items->protectedBy(s,t,Items::LIBERTY)||s.items->truceUntil>now))continue;
     float v=visibleTotals[t]+(t==chosen.enemy?120:0);if(v>value){value=v;target=t;}
    }
    if(target>=0){out[team*10+3]=short(target);out[team*10+8]=0;out[team*10+4]=-3;out[team*10+9]=short(s.items->nonce[team]);}
   }else if(kind==Items::TELEPORT&&!s.items->opposed(s,team,Items::ANCHOR)&&(cost[chosen.node]>(level>=2?140:180)||chosen.action==RETREAT)){
    int x,y;if(landing(s,team,chosen.x,chosen.y,x,y)){out[team*10+3]=short(x);out[team*10+8]=short(y);out[team*10+4]=-3;out[team*10+9]=short(s.items->nonce[team]);}
   }
  }
 }
 return out;
}
