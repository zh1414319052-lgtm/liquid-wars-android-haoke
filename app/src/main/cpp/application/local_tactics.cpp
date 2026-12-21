// SPDX-License-Identifier: GPL-3.0-or-later
#include "local_tactics.hpp"
#include "minimap_sight.hpp"
#include "modes_ext.hpp"
#include <algorithm>
#include <cmath>
#include <limits>

namespace {
inline int sq(int n){return n*n;}
inline float length(int x,int y,int xx,int yy){return std::sqrt(float(sq(x-xx)+sq(y-yy)));}
inline float clampf(float v,float lo,float hi){return v<lo?lo:(v>hi?hi:v);}
constexpr int INF=100000000;
constexpr float PI_F=3.14159265f;
}

void LocalTactics::reset(){
 width=height=0;gridStep=8;binStep=32;revision=epoch=-1;builtAt=-10000;
 nodes.clear();visits.clear();decisions={};
 prevCx.fill(-1);prevCy.fill(-1);velStamp.fill(-1);
 velX.fill(0.f);velY.fill(0.f);
 landStamp.clear();landToken=0;
}

bool LocalTactics::clear(const State& s,int x,int y,int tx,int ty,int ignore,bool phase)const {
 if(tx<16||ty<4||tx>=width-16||ty>=height-4)return false;
 if(!phase&&!minimap_sight::clear(s,x,y,tx,ty))return false;
 if(!s.items->enabled)return true;
 const float dx=float(tx-x),dy=float(ty-y),d=dx*dx+dy*dy;
 for(int k=0;k<Items::MAX_PICKUPS;k++){
  const auto& p=s.items->pickups[k];
  if(p.kind<0||k==ignore)continue;
  float u=d>0.f?clampf(((p.x-x)*dx+(p.y-y)*dy)/d,0.f,1.f):0.f;
  float px=x+u*dx-p.x,py=y+u*dy-p.y;
  if(float(sq(Items::radiusForHp(p.hp)))>=px*px+py*py)return false;
 }
 return true;
}

void LocalTactics::build(const State& s){
 width=s.map->width;height=s.map->height;
 gridStep=(width>1200||height>720)?16:8;
 binStep=gridStep*4;
 cols=(width+gridStep-1)/gridStep;
 rows=(height+gridStep-1)/gridStep;
 bcols=(width+binStep-1)/binStep;
 brows=(height+binStep-1)/binStep;
 nodes.assign(size_t(cols)*rows,Node{});
 cost.resize(nodes.size());
 parent.resize(nodes.size());
 bfsQueue.reserve(nodes.size());
 if(visits.size()!=size_t(bcols)*brows*6)visits.assign(size_t(bcols)*brows*6,-100000);

 for(int cy=0;cy<rows;cy++)for(int cx=0;cx<cols;cx++){
  auto& n=nodes[cy*cols+cx];int best=INF;
  int y0=std::max(4,cy*gridStep),y1=std::min(height-4,(cy+1)*gridStep);
  int x0=std::max(16,cx*gridStep),x1=std::min(width-16,(cx+1)*gridStep);
  int midX=cx*gridStep+gridStep/2,midY=cy*gridStep+gridStep/2;
  int stride=(gridStep>=16)?2:1;
  for(int y=y0;y<y1;y+=stride)for(int x=x0;x<x1;x+=stride){
   if(s.map->isWall(x,y))continue;
   int d=sq(x-midX)+sq(y-midY);
   if(d<best){best=d;n.x=short(x);n.y=short(y);}
  }
  if(n.x<0&&stride>1){
   for(int y=y0;y<y1;y++)for(int x=x0;x<x1;x++){
    if(s.map->isWall(x,y))continue;
    int d=sq(x-midX)+sq(y-midY);
    if(d<best){best=d;n.x=short(x);n.y=short(y);}
   }
  }
 }

 const int dx[]={1,-1,0,0},dy[]={0,0,1,-1};
 for(int y=0;y<rows;y++)for(int x=0;x<cols;x++){
  auto& n=nodes[y*cols+x];if(n.x<0)continue;
  unsigned char deg=0;
  for(int d=0;d<4;d++){
   int xx=x+dx[d],yy=y+dy[d];
   if(xx<0||xx>=cols||yy<0||yy>=rows)continue;
   const auto& z=nodes[yy*cols+xx];
   if(z.x>=0&&minimap_sight::clear(s,n.x,n.y,z.x,z.y)){n.edges|=1u<<d;deg++;}
  }
  n.degree=deg;
 }
 revision=s.map->revision();builtAt=s.items->elapsed;
}

int LocalTactics::nodeAt(const State& s,int x,int y)const {
 if(nodes.empty()||cols<=0||rows<=0)return -1;
 int gx=std::clamp(x/gridStep,0,cols-1),gy=std::clamp(y/gridStep,0,rows-1);
 int best=-1,dist=INF;
 for(int cy=std::max(0,gy-2);cy<std::min(rows,gy+3);cy++)
  for(int cx=std::max(0,gx-2);cx<std::min(cols,gx+3);cx++){
   int i=cy*cols+cx;const auto& n=nodes[i];
   if(n.x<0)continue;
   int d=sq(n.x-x)+sq(n.y-y);
   if(d<dist&&clear(s,x,y,n.x,n.y)){best=i;dist=d;}
  }
 if(best>=0)return best;
 for(int cy=std::max(0,gy-4);cy<std::min(rows,gy+5);cy++)
  for(int cx=std::max(0,gx-4);cx<std::min(cols,gx+5);cx++){
   int i=cy*cols+cx;const auto& n=nodes[i];
   if(n.x<0)continue;
   int d=sq(n.x-x)+sq(n.y-y);
   if(d<dist){best=i;dist=d;}
  }
 return best;
}

float LocalTactics::genePowerMult(const State& s,int team)const {
 if(!s.modes||!(s.modes->flags&ModesExt::FLAG_GENE)||team<0||team>=6)return 1.0f;
 switch(s.modes->genes[team]){
  case ModesExt::GENE_VISCOUS:return 1.15f;
  case ModesExt::GENE_SIPHON:return 1.16f;
  case ModesExt::GENE_ROUT:return 1.07f;
  case ModesExt::GENE_MERCURY:return 1.05f;
  case ModesExt::GENE_FROSTBREAK:return 1.03f;
  default:return 1.0f;
 }
}

void LocalTactics::observe(const State& s,int team,int level){
 const int size=bcols*brows;
 known.assign(size_t(size)*6,0);
 friendly.assign(size_t(size),0.f);
 hostile.assign(size_t(size),0.f);
 visibleTotals.fill(0);
 for(int t=0;t<6;t++)allies[t]=s.allied(team,t);

 const bool fullMapFair=(level>=2);
 const float mapScale=std::max(1.f,float(width)/800.f);
 const int scoutRange=int(((level>=1)?280.f:160.f)*mapScale);
 const int scoutRangeSq=scoutRange*scoutRange;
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
  known[t*size+i]=1;
  visibleTotals[t]+=e.count;
  float force=(e.count*0.56f+e.health/16.5f)*genePowerMult(s,t);
  if(s.items->active(t,Items::FREEZE))force*=0.08f;
  if(s.items->active(t,Items::INVINCIBLE))force*=5.0f;
  (allies[t]?friendly:hostile)[i]+=force;
 }
}

float LocalTactics::power(const std::vector<float>& field,int x,int y,int radius)const {
 float sum=0.f;
 int cx=std::clamp(x/binStep,0,bcols-1),cy=std::clamp(y/binStep,0,brows-1);
 for(int yy=std::max(0,cy-radius);yy<std::min(brows,cy+radius+1);yy++)
  for(int xx=std::max(0,cx-radius);xx<std::min(bcols,cx+radius+1);xx++)
   sum+=field[yy*bcols+xx];
 return sum;
}

void LocalTactics::search(const State& s,int start,bool allowPhase){
 (void)s;
 std::fill(cost.begin(),cost.end(),INF);
 std::fill(parent.begin(),parent.end(),-1);
 bfsQueue.clear();
 cost[start]=0;
 bfsQueue.push_back(start);
 const int delta[]={1,-1,cols,-cols};
 for(size_t head=0;head<bfsQueue.size();head++){
  int at=bfsQueue[head];
  int nextCost=cost[at]+10;
  const int ax=at%cols,ay=at/cols;
  for(int d=0;d<4;d++){
   bool canWalk=(traversal[at]&(1u<<d))!=0;
   if(!canWalk&&allowPhase){
    int nx=ax+(d==0?1:(d==1?-1:0)),ny=ay+(d==2?1:(d==3?-1:0));
    if(nx>=0&&nx<cols&&ny>=0&&ny<rows&&nodes[at+delta[d]].x>=0)canWalk=true;
   }
   if(!canWalk)continue;
   int to=at+delta[d];
   if(cost[to]==INF){
    cost[to]=nextCost;
    parent[to]=at;
    bfsQueue.push_back(to);
   }
  }
 }
}

float LocalTactics::itemValue(const State& s,int team,int slot,float own,float danger,int level,int leaderTeam,bool hasLeader)const {
 const auto& p=s.items->pickups[slot];
 const auto& it=*s.items;
 int k=p.kind;
 if(k<0)return -10000.f;

 // Exact devour-race economics: skip pickups we mathematically cannot win!
 int myDmg=p.damage[team];
 int bestHostileDmg=0;
 for(int e=0;e<6;e++)if(!allies[e]&&p.damage[e]>bestHostileDmg)bestHostileDmg=p.damage[e];
 if(level>=2&&bestHostileDmg>myDmg+p.hp)return -10000.f;

 float investBonus=(myDmg>bestHostileDmg&&myDmg>80)?(135.f*(1.f-p.hp/float(Items::PICKUP_HP))):0.f;
 float progressBonus=40.f*(1.f-p.hp/float(Items::PICKUP_HP));

 float denyBonus=0.f;
 if(hasLeader&&leaderTeam>=0&&metrics[leaderTeam].cx>=0){
  float leaderDist=length(p.x,p.y,metrics[leaderTeam].cx,metrics[leaderTeam].cy);
  bool sTier=(k==Items::DOUBLE||k==Items::INVINCIBLE||k==Items::FREEZE||
              k==Items::TELEPORT||k==Items::DEATH||k==Items::ACTIVE_FREEZE||k==Items::ACTIVE_EVAPORATE);
  if(sTier&&leaderDist<135.f*std::max(1.f,float(width)/800.f))denyBonus=(level>=3?62.f:28.f);
 }

 if(k>=Items::COUNT){
  if(!it.pickupAllowed(team,k))return -10000.f;
  float v=(k==Items::ACTIVE_CLEANSE)?145.f:(k==Items::ACTIVE_EVAPORATE?255.f:(k==Items::ACTIVE_FREEZE?250.f:180.f));
  if(k==Items::ACTIVE_CLEANSE&&it.stock[team][1]==0)v+=32.f;
  if(k==Items::ACTIVE_EVAPORATE&&hasLeader)v+=58.f;
  return v+progressBonus+investBonus+denyBonus;
 }

 const float base[]={
  210.f, // DOUBLE (+25% army)
  115.f, // QUARRY
  240.f, // FREEZE
  155.f, // TELEPORT
  0.f,   // RESET
  82.f,  // PHASE
  255.f, // INVINCIBLE
  255.f, // DEATH -> active Evaporate stock
  118.f, // FRIEND
  26.f,  // ANTIGROW
  18.f,  // ROCKSEAL
  48.f,  // THAW
  24.f,  // ANCHOR
  14.f,  // CAUSAL
  24.f,  // PHASENAIL
  36.f,  // SHATTER
  68.f,  // WARD
  20.f,  // LIBERTY
  96.f,  // INVISIBLE
  28.f   // REVEAL
 };
 float v=base[k];
 if(totals[team]<=22)v*=0.40f;
 const int counter[]={9,10,11,12,13,14,15,16,17,-1,-1,-1,-1,-1,-1,-1,-1,-1,19,-1};
 if(counter[k]>=0&&it.opposed(s,team,counter[k]))v=4.f;
 if(it.active(team,k)&&it.until[team][k]-it.elapsed>7500)v*=0.15f;
 if(k==Items::RESET)v=(totals[team]<s.dotsPerTeam*0.50f)?275.f:-500.f;
 if(k==Items::THAW&&it.active(team,Items::FREEZE))v=490.f;
 if(k==Items::SHATTER||k==Items::REVEAL||k==Items::PHASENAIL||k==Items::WARD||k==Items::LIBERTY){
  int effect=k==Items::SHATTER?6:k==Items::REVEAL?18:k==Items::PHASENAIL?5:k==Items::WARD?7:8;
  for(int t=0;t<6;t++)if(!allies[t]&&visibleTotals[t]&&(it.active(t,effect)||it.pending[t]==effect))v+=155.f;
 }
 if((k==Items::TELEPORT||k==Items::FRIEND)&&it.pending[team])v*=0.20f;
 if(danger>own*1.12f&&(k==Items::INVINCIBLE||k==Items::FREEZE||k==Items::FRIEND||k==Items::TELEPORT||k==Items::DEATH))v+=95.f;
 if(k==Items::DOUBLE&&int(s.dots.size())>=Items::MAX_PARTICLES)v=0.f;
 if(k==Items::DEATH&&!it.pickupAllowed(team,k))return -10000.f;
 return v+progressBonus+investBonus+denyBonus;
}

bool LocalTactics::landing(const State& s,int team,int x,int y,int& tx,int& ty,bool urgent){
 const size_t areaSize=size_t(width)*size_t(height);
 if(landStamp.size()!=areaSize){landStamp.assign(areaSize,0);landToken=0;}
 auto occupiedKnown=[&](int x2,int y2){
  const Dot* dot=s.field[x2][y2];
  if(!dot||dot->team==team)return false;
  int bx=std::clamp(x2/binStep,0,bcols-1),by=std::clamp(y2/binStep,0,brows-1);
  return known[dot->team*bcols*brows+by*bcols+bx]!=0;
 };
 const int radii[]={12,20,30,44,60};
 for(int radius:radii)for(int k=0;k<8;k++){
  int xx=x+int(std::cos(k*PI_F/4.f)*radius),yy=y+int(std::sin(k*PI_F/4.f)*radius);
  if(xx<20||yy<8||xx>=width-20||yy>=height-8||s.map->isWall(xx,yy)||s.items->blockedByPickup(xx,yy))continue;
  if(!urgent&&power(hostile,xx,yy,1)>std::max(55,totals[team])*1.05f)continue;
  if(occupiedKnown(xx,yy))continue;
  if(++landToken==0){std::fill(landStamp.begin(),landStamp.end(),0);landToken=1;}
  const uint32_t tok=landToken;
  std::vector<int> q;q.reserve(totals[team]+64);
  int root=yy*width+xx;
  q.push_back(root);landStamp[root]=tok;int count=0;
  for(size_t at=0;at<q.size()&&count<totals[team];at++){
   int p=q[at];count++;
   int px=p%width,py=p/width;
   const int offs[4]={-1,1,-width,width};
   for(int d=0;d<4;d++){
    int vx=px+(d==0?-1:(d==1?1:0)),vy=py+(d==2?-1:(d==3?1:0));
    if(vx<16||vx>=width-16||vy<4||vy>=height-4)continue;
    int v=p+offs[d];
    if(landStamp[v]==tok||s.map->isWall(vx,vy)||s.items->blockedByPickup(vx,vy)||occupiedKnown(vx,vy))continue;
    landStamp[v]=tok;q.push_back(v);
   }
  }
  if(count>=totals[team]){tx=xx;ty=yy;return true;}
 }
 return false;
}

std::array<short,60> LocalTactics::plan(const State& s,unsigned mask,int level){
 std::array<short,60> out;out.fill(-1);
 if(!(mask&63))return out;
 const int now=s.items->elapsed;
 if(epoch!=s.items->epoch||width!=s.map->width||height!=s.map->height){reset();epoch=s.items->epoch;build(s);}
 else if(revision!=s.map->revision()&&now-builtAt>=420)build(s);

 const float mapScale=std::max(1.f,float(width)/800.f);
 const int size=bcols*brows;

 traversal.resize(nodes.size());
 for(size_t n=0;n<nodes.size();n++)traversal[n]=nodes[n].edges;
 const int delta[]={1,-1,cols,-cols};
 for(const auto& p:s.items->pickups)if(p.kind>=0){
  int r=Items::PICKUP_RADIUS+gridStep;
  for(int y=std::max(0,(p.y-r)/gridStep);y<std::min(rows,(p.y+r)/gridStep+1);y++)
   for(int x=std::max(0,(p.x-r)/gridStep);x<std::min(cols,(p.x+r)/gridStep+1);x++){
    int at=y*cols+x;const auto& a=nodes[at];
    for(int d=0;d<4;d++)if(traversal[at]&(1u<<d)){
     const auto& b=nodes[at+delta[d]];
     if(!clear(s,a.x,a.y,b.x,b.y,-1,true))traversal[at]&=~(1u<<d);
    }
   }
 }

 // Pass 1: Exact centroids, health, spots, and live Kings.
 spots.assign(size_t(size)*6,Spot{});
 totals.fill(0);
 metrics={};
 std::array<long,6> sumX{},sumY{},sumHp{};
 const bool kingMode=(s.modes&&(s.modes->flags&ModesExt::FLAG_KING)!=0);
 for(const Dot* d:s.dots){
  int t=d->team;if(t<0||t>=6)continue;
  int bx=std::clamp(int(d->x)/binStep,0,bcols-1),by=std::clamp(int(d->y)/binStep,0,brows-1);
  int i=by*bcols+bx;
  auto& b=spots[t*size+i];
  b.count++;b.health+=d->health;b.sumX+=d->x;b.sumY+=d->y;
  totals[t]++;sumX[t]+=d->x;sumY[t]+=d->y;sumHp[t]+=d->health;
  if(b.firstX<0){b.firstX=d->x;b.firstY=d->y;b.x=d->x;b.y=d->y;}
  int corner=((d->x%binStep)>=(binStep/2)?1:0)+((d->y%binStep)>=(binStep/2)?2:0);
  if(b.scout[corner][0]<0)b.scout[corner]={{short(d->x),short(d->y)}};
  if(kingMode&&d->isKing)metrics[t].king=d;
 }

 for(int t=0;t<6;t++){
  if(totals[t]>0){
   metrics[t].cx=int(sumX[t]/totals[t]);
   metrics[t].cy=int(sumY[t]/totals[t]);
   metrics[t].avgHp=float(sumHp[t])/float(totals[t]);
   if(metrics[t].king){
    metrics[t].kingLag=length(metrics[t].king->x,metrics[t].king->y,metrics[t].cx,metrics[t].cy);
   }
  }
  for(int i=0;i<size;i++){
   auto& b=spots[t*size+i];
   if(b.count<=0)continue;
   int cx=int(b.sumX/b.count),cy=int(b.sumY/b.count);
   if(cx>=16&&cx<width-16&&cy>=4&&cy<height-4&&!s.map->isWall(cx,cy)&&!s.items->blockedByPickup(cx,cy)){
    b.x=cx;b.y=cy;
   }
  }
 }

 // Pass 2: Exact King guards, King-biter ID, and multi-team combat flags.
 std::array<float,6> kingThX{},kingThY{},kingThW{};
 std::array<std::array<int,6>,6> kingHitBy{};
 std::array<std::array<long,6>,6> kingHitSumX{},kingHitSumY{};
 const int closeR2=sq(int(26.f*mapScale));
 const int nearR2=sq(int(64.f*mapScale));
 const int threatR2=sq(int(110.f*mapScale));
 const int combatR2=sq(int(64.f*mapScale));
 for(const Dot* d:s.dots){
  int t=d->team;if(t<0||t>=6)continue;
  if(kingMode){
   for(int kt=0;kt<6;kt++){
    const Dot* k=metrics[kt].king;
    if(!k)continue;
    int dx=int(d->x)-int(k->x),dy=int(d->y)-int(k->y);
    int d2=dx*dx+dy*dy;
    if(d2>threatR2)continue;
    if(s.allied(t,kt)){
     if(d2<=closeR2&&d!=k)metrics[kt].kingOwnGuard++;
    }else if(!s.items->concealedFrom(s,kt,t)){
     if(d2<=closeR2){
      metrics[kt].kingHostileClose++;
      kingHitBy[kt][t]++;
      kingHitSumX[kt][t]+=d->x;
      kingHitSumY[kt][t]+=d->y;
     }
     if(d2<=nearR2)metrics[kt].kingHostileNear++;
     float w=1.f/float(std::max(16,d2));
     kingThX[kt]+=float(dx)*w;kingThY[kt]+=float(dy)*w;kingThW[kt]+=w;
    }
   }
  }
 }
 for(int t=0;t<6;t++){
  if(kingThW[t]>0.f){
   float len=std::sqrt(kingThX[t]*kingThX[t]+kingThY[t]*kingThY[t]);
   if(len>1e-5f){metrics[t].kingThreatX=kingThX[t]/len;metrics[t].kingThreatY=kingThY[t]/len;}
  }
  int bestAtt=-1,bestCnt=0;
  for(int e=0;e<6;e++){
   if(kingHitBy[t][e]>bestCnt){bestCnt=kingHitBy[t][e];bestAtt=e;}
  }
  if(bestAtt>=0){
   metrics[t].kingPrimaryAttacker=bestAtt;
   metrics[t].kingAttackX=int(kingHitSumX[t][bestAtt]/bestCnt);
   metrics[t].kingAttackY=int(kingHitSumY[t][bestAtt]/bestCnt);
  }
 }
 for(int a=0;a<6;a++){
  if(totals[a]<=0)continue;
  for(int b=a+1;b<6;b++){
   if(totals[b]<=0||s.allied(a,b))continue;
   if(sq(metrics[a].cx-metrics[b].cx)+sq(metrics[a].cy-metrics[b].cy)<=combatR2*4){
    bool close=false;
    for(int bi=0;bi<size&&!close;bi++){
     if(!spots[a*size+bi].count)continue;
     int bx=bi%bcols,by=bi/bcols;
     for(int yy=std::max(0,by-1);yy<std::min(brows,by+2)&&!close;yy++)
      for(int xx=std::max(0,bx-1);xx<std::min(bcols,bx+2)&&!close;xx++)
       if(spots[b*size+yy*bcols+xx].count>=8)close=true;
    }
    if(close){metrics[a].inCombat=true;metrics[b].inCombat=true;}
   }
  }
 }

 // Smooth centroid velocity per team for tight intercept lead.
 for(int t=0;t<6;t++){
  if(totals[t]<=0){prevCx[t]=prevCy[t]=-1;velX[t]=velY[t]=0.f;continue;}
  int cx=metrics[t].cx,cy=metrics[t].cy;
  if(prevCx[t]>=0&&velStamp[t]>=0&&now>velStamp[t]){
   float dt=std::max(0.05f,float(now-velStamp[t])/1000.f);
   if(dt<=1.8f){
    float ivx=clampf(float(cx-prevCx[t])/dt,-200.f,200.f);
    float ivy=clampf(float(cy-prevCy[t])/dt,-200.f,200.f);
    velX[t]=velX[t]*0.45f+ivx*0.55f;
    velY[t]=velY[t]*0.45f+ivy*0.55f;
   }
  }
  prevCx[t]=cx;prevCy[t]=cy;velStamp[t]=now;
 }

 const int switchCooldownMs=(level>=3)?360:((level>=2)?420:520);
 const float distPenalty=((level>=3)?0.074f:((level>=2)?0.080f:0.086f))/mapScale;

 for(int team=0;team<6;team++)if(mask&(1u<<team)){
  auto& memory=decisions[team];
  if(!totals[team]){memory=Decision{};continue;}
  observe(s,team,level);

  int mass=-1,bestMass=-1;
  for(int b=0;b<size;b++)if(spots[team*size+b].count){
   int sum=0,cx=b%bcols,cy=b/bcols;
   for(int yy=std::max(0,cy-1);yy<std::min(brows,cy+2);yy++)
    for(int xx=std::max(0,cx-1);xx<std::min(bcols,cx+2);xx++)sum+=spots[team*size+yy*bcols+xx].count;
   if(sum>bestMass){mass=b;bestMass=sum;}
  }
  const auto& main=spots[team*size+mass];
  int ox=main.x,oy=main.y;
  long sx=0,sy=0;int near=0;
  const int nearRadSq=sq(int(90.f*mapScale));
  for(const Dot* d:s.dots)if(d->team==team&&sq(int(d->x)-ox)+sq(int(d->y)-oy)<nearRadSq){sx+=d->x;sy+=d->y;near++;}
  if(near){
   int cx=int(sx/near),cy=int(sy/near),best=INF;
   for(const Dot* d:s.dots)if(d->team==team){int q=sq(int(d->x)-cx)+sq(int(d->y)-cy);if(q<best){best=q;ox=d->x;oy=d->y;}}
  }
  int start=nodeAt(s,ox,oy);
  if(start<0){out[team*10]=short(ox);out[team*10+5]=short(oy);continue;}

  if(length(ox,oy,memory.px,memory.py)>170.f*mapScale){memory=Decision{};memory.px=ox;memory.py=oy;memory.progressAt=now;}
  if(length(ox,oy,memory.px,memory.py)>9.f){memory.px=ox;memory.py=oy;memory.progressAt=now;memory.stuck=0;}
  else if(now-memory.progressAt>(level>=2?1350:1900)){memory.stuck++;memory.progressAt=now;}
  for(int b=0;b<size;b++)if(spots[team*size+b].count)visits[team*size+b]=now;

  const float ownLocal=std::max(1.f,power(friendly,ox,oy,1));
  const float own=std::max(ownLocal,power(friendly,ox,oy,2));
  const float threat=power(hostile,ox,oy,2);
  const bool brave=s.items->active(team,Items::INVINCIBLE);
  const bool frozenNow=s.items->active(team,Items::FREEZE);
  const bool canPhaseNow=s.items->active(team,Items::PHASE)&&(s.items->until[team][Items::PHASE]-now>2500);
  const int myGene=(s.modes&&(s.modes->flags&ModesExt::FLAG_GENE))?s.modes->genes[team]:ModesExt::GENE_NONE;
  const bool hasCleanseReady=(s.items->stock[team][1]>0&&s.items->ready[team][1]<=now);

  // Detect Solo FFA vs Allied 2v2v2 accurately!
  int allyCount=0;
  for(int a=0;a<6;a++)if(allies[a]&&totals[a]>0)allyCount++;
  const bool isPairedTeam=(allyCount>=2);
  int totalBoardDots=0,aliveTeams=0,leaderTeam=-1,leaderDots=0;
  bool anyEnemyFrozen=false;
  for(int e=0;e<6;e++)if(totals[e]>0){
   totalBoardDots+=totals[e];aliveTeams++;
   if(!allies[e]){
    if(visibleTotals[e]>leaderDots){leaderDots=visibleTotals[e];leaderTeam=e;}
    if(s.items->active(e,Items::FREEZE))anyEnemyFrozen=true;
   }
  }
  const float leaderShare=(totalBoardDots>0)?float(leaderDots)/float(totalBoardDots):0.f;
  const float avgAlive=(aliveTeams>0)?float(totalBoardDots)/float(aliveTeams):float(totals[team]);
  // Runaway-leader coalition applies cleanly to solo FFA (not 2v2v2 where allies naturally hold 33%+).
  const bool hasRunawayLeader=(!isPairedTeam&&level>=3&&leaderTeam>=0&&aliveTeams>=3&&(leaderShare>=0.25f||float(leaderDots)>=avgAlive*1.38f));

  // Check which enemy our live ally is currently attacking (for 2v2v2 synchronized focus-fire!).
  int allyFocusEnemy=-1;
  if(isPairedTeam&&level>=3){
   for(int a=0;a<6;a++)if(a!=team&&allies[a]&&totals[a]>0&&decisions[a].action==ATTACK&&decisions[a].enemy>=0){
    allyFocusEnemy=decisions[a].enemy;break;
   }
  }

  const Dot* ownKing=kingMode?metrics[team].king:nullptr;
  const float ownKingHpFrac=ownKing?(float(ownKing->kingHp)/float(std::max<uint16_t>(1,ownKing->kingMaxHp))):1.f;
  const bool ownKingUnderSiege=ownKing&&!brave&&(metrics[team].kingHostileClose>0||(metrics[team].kingHostileNear>0&&ownKingHpFrac<0.78f));

  // Pure-terrain BFS: 3x faster and NEVER turns back in a narrow strait!
  search(s,start,canPhaseNow);

  struct Candidate{int action,enemy,slot,x,y,node;float score;int clusterCount;bool isKingTarget;};
  Candidate chosen{EXPLORE,-1,-1,ox,oy,start,-100000.f,0,false};
  auto offer=[&](Candidate c){
   if(c.node<0||cost[c.node]==INF)return;
   c.score-=cost[c.node]*distPenalty;
   if(c.action==memory.action&&c.enemy==memory.enemy&&c.slot==memory.pickup&&length(c.x,c.y,memory.x,memory.y)<84.f*mapScale&&memory.stuck==0){
    c.score+=(level>=3?34.f:24.f);
   }
   if(c.action!=memory.action&&now-memory.since<switchCooldownMs&&c.action!=RETREAT&&c.action!=SUPPORT){
    c.score-=(level>=3?26.f:24.f);
   }
   if(c.score>chosen.score)chosen=c;
  };

  // =========================================================================
  // 0) EMERGENCY KING-BITER COUNTER-CRUSH (Protect own & allied Kings from flankers!)
  // =========================================================================
  if(kingMode&&level>=2&&ownKing&&metrics[team].kingPrimaryAttacker>=0&&metrics[team].kingHostileClose>=3){
   int att=metrics[team].kingPrimaryAttacker;
   if(!s.items->active(att,Items::INVINCIBLE)||brave){
    const Dot* attKing=metrics[att].king;
    int rx=metrics[team].kingAttackX,ry=metrics[team].kingAttackY;
    bool hitKing=false;
    if(attKing&&length(ownKing->x,ownKing->y,attKing->x,attKing->y)<78.f*mapScale){
     rx=attKing->x;ry=attKing->y;hitKing=true;
    }
    int rn=nodeAt(s,rx,ry);
    if(rn>=0&&cost[rn]<INF){
     float urg=435.f+(1.f-ownKingHpFrac)*220.f+std::min(125.f,float(metrics[team].kingHostileClose)*5.f);
     offer({ATTACK,att,-1,rx,ry,rn,urg,std::max(30,metrics[team].kingHostileClose),hitKing});
    }
   }
  }
  // 2v2v2 Ally King Rescue
  if(kingMode&&isPairedTeam&&level>=2){
   for(int a=0;a<6;a++)if(a!=team&&allies[a]&&metrics[a].king&&metrics[a].kingPrimaryAttacker>=0&&metrics[a].kingHostileClose>=4){
    int att=metrics[a].kingPrimaryAttacker;
    if(s.items->active(att,Items::INVINCIBLE)&&!brave)continue;
    int rx=metrics[a].kingAttackX,ry=metrics[a].kingAttackY;
    bool hitKing=false;
    if(metrics[att].king&&length(metrics[a].king->x,metrics[a].king->y,metrics[att].king->x,metrics[att].king->y)<78.f*mapScale){
     rx=metrics[att].king->x;ry=metrics[att].king->y;hitKing=true;
    }
    int rn=nodeAt(s,rx,ry);
    if(rn>=0&&cost[rn]<int(210.f*mapScale)){
     float aHp=float(metrics[a].king->kingHp)/float(std::max<uint16_t>(1,metrics[a].king->kingMaxHp));
     offer({ATTACK,att,-1,rx,ry,rn,355.f+(1.f-aHp)*170.f,std::max(30,metrics[a].kingHostileClose),hitKing});
    }
   }
  }

  // =========================================================================
  // 1) KING-FIRST / HIGH-TEMPO ENEMY TARGETING
  // =========================================================================
  int nearestEnemy=INF;
  float nearestEnemyDist=1e9f;
  int strongestCloseEnemy=-1;
  float strongestCloseDist=1e9f;
  float strongestCloseRatio=0.f;

  for(int t=0;t<6;t++){
   if(allies[t]||totals[t]<=0||visibleTotals[t]<=0||s.items->concealedFrom(s,team,t))continue;

   const Dot* ek=(kingMode&&level>=2)?metrics[t].king:nullptr;
   int targetX=-1,targetY=-1,targetNode=-1,clusterCnt=totals[t];
   bool aimingKing=false;

   if(ek){
    int ebx=std::clamp(int(ek->x)/binStep,0,bcols-1),eby=std::clamp(int(ek->y)/binStep,0,brows-1);
    if(known[t*size+eby*bcols+ebx]){
     int kn=nodeAt(s,ek->x,ek->y);
     if(kn>=0&&cost[kn]<INF){
      targetX=ek->x;targetY=ek->y;targetNode=kn;
      clusterCnt=std::max(30,metrics[t].kingOwnGuard+16);
      aimingKing=true;
     }
    }
   }

   // Standard AI (lvl 1) or No-King Classic Mode:
   if(!aimingKing){
    for(int b=0;b<size;b++)if(known[t*size+b]){
     const auto& enemy=spots[t*size+b];
     int n=nodeAt(s,enemy.x,enemy.y);
     if(n<0||cost[n]==INF)continue;
     float geoD=length(ox,oy,enemy.x,enemy.y);
     if(cost[n]<nearestEnemy){nearestEnemy=cost[n];nearestEnemyDist=geoD;}
     float foes=std::max(1.f,power(hostile,enemy.x,enemy.y,1));
     float localOwn=std::max(ownLocal,float(totals[team])*0.58f*genePowerMult(s,team));
     if(isPairedTeam&&level>=3&&t==allyFocusEnemy)localOwn*=1.35f;
     float ratio=localOwn/foes;
     float val=134.f+std::min(level>=2?86.f:48.f,ratio*(level>=2?42.f:24.f))+std::sqrt(float(enemy.count))*2.7f;
     if(level>=2&&totals[t]<totals[team]&&totals[t]>=10)val+=std::min(72.f,float(totals[team]-totals[t])*0.24f);
     if(isPairedTeam&&level>=3&&t==allyFocusEnemy)val+=68.f;
     if(hasRunawayLeader&&t==leaderTeam&&metrics[leaderTeam].inCombat)val+=95.f;
     // Avoid marching through a huge unrelated third-party army to reach a far cluster!
     if(level>=2&&geoD>110.f*mapScale&&!brave){
      int mx=(ox+enemy.x)/2,my=(oy+enemy.y)/2;
      float midDanger=power(hostile,mx,my,1);
      if(midDanger>own*1.15f)val-=std::min(120.f,(midDanger-own)*0.40f);
     }
     float avgHp=enemy.count>0?(float(enemy.health)/float(enemy.count)):float(MAX_HEALTH);
     if(avgHp<MAX_HEALTH*0.75f)val+=(MAX_HEALTH-avgHp)*3.2f;
     if(ratio<0.85f&&!brave)val-=115.f*(0.85f-ratio);
     if(s.items->active(t,Items::INVINCIBLE)&&!brave)val-=320.f;
     if(s.items->active(t,Items::FREEZE))val+=165.f;
     if(brave)val+=140.f;
     offer({ATTACK,t,-1,enemy.x,enemy.y,n,val,enemy.count,false});
    }
    continue;
   }

   // Hard / Master King-Core Tactical Evaluation:
   float geoD=length(ox,oy,targetX,targetY);
   if(cost[targetNode]<nearestEnemy){nearestEnemy=cost[targetNode];nearestEnemyDist=geoD;}

   float myEff=float(totals[team])*genePowerMult(s,team)*(0.65f+0.35f*(metrics[team].avgHp/float(MAX_HEALTH)));
   for(int a=0;a<6;a++)if(a!=team&&allies[a]&&totals[a]>0&&metrics[a].cx>=0&&length(metrics[a].cx,metrics[a].cy,targetX,targetY)<155.f*mapScale){
    myEff+=float(totals[a])*0.78f*genePowerMult(s,a);
   }
   float enemyEff=float(totals[t])*genePowerMult(s,t)*(0.65f+0.35f*(metrics[t].avgHp/float(MAX_HEALTH)));
   for(int ot=0;ot<6;ot++)if(ot!=t&&s.allied(t,ot)&&totals[ot]>0&&metrics[ot].cx>=0&&length(metrics[ot].cx,metrics[ot].cy,targetX,targetY)<125.f*mapScale){
    enemyEff+=float(totals[ot])*0.78f*genePowerMult(s,ot);
   }
   float macroRatio=myEff/std::max(1.f,enemyEff);

   if(geoD<strongestCloseDist&&(enemyEff>myEff*1.32f||s.items->active(t,Items::INVINCIBLE))){
    strongestCloseDist=geoD;strongestCloseEnemy=t;strongestCloseRatio=enemyEff/std::max(1.f,myEff);
   }

   float ekFrac=float(ek->kingHp)/float(std::max<uint16_t>(1,ek->kingMaxHp));
   bool ekFrozen=s.items->active(t,Items::FREEZE);
   bool ekInvinc=s.items->active(t,Items::INVINCIBLE);
   bool ekExposed=(metrics[t].kingLag>18.f*mapScale)||(metrics[t].kingOwnGuard<std::max(30,totals[team]/3));
   bool ekInCombat=metrics[t].inCombat;

   float value=218.f;

   // 1) Fast decisive snowballing: crush closest beatable enemy King!
   if(macroRatio>=0.84f||brave||ekFrozen){
    value+=std::min(105.f,macroRatio*56.f);
    if(totals[t]>=totals[team]*35/100&&totals[t]<=totals[team]*122/100)value+=58.f;
   }else{
    if(ekInCombat||ekExposed||ekFrac<0.75f){
     value+=52.f+(1.f-ekFrac)*235.f+(ekInCombat?(level>=3?120.f:55.f):0.f)+(ekExposed?58.f:0.f);
    }else if(!brave&&!ekFrozen){
     value-=220.f*(1.0f-macroRatio);
    }
   }

   // 2) Chipped enemy King = finish before they heal!
   if(ekFrac<0.92f)value+=(1.f-ekFrac)*260.f;

   // 3) Synchronized 2v2v2 ally focus-fire!
   if(isPairedTeam&&level>=3&&t==allyFocusEnemy&&!ekInvinc){
    value+=88.f;
   }

   // 4) Third-Party Poaching & Anti-Leader FFA Coalition Backstab!
   if(ekInCombat&&(macroRatio>=0.52f||ekFrac<0.82f)){
    value+=(level>=3?108.f:55.f);
   }
   if(hasRunawayLeader&&t==leaderTeam){
    if(ekInCombat||ekExposed||ekFrac<0.84f||ekFrozen||brave)value+=155.f;
    else if(macroRatio<0.78f)value-=120.f;
   }

   // 5) Giant's King Protection: when big (>= 550) and ownKing lags behind, clear threats closest to ownKing first!
   if(level>=3&&ownKing&&totals[team]>=550&&metrics[team].kingLag>22.f*mapScale){
    float dToOwnKing=length(targetX,targetY,ownKing->x,ownKing->y);
    if(dToOwnKing<125.f*mapScale&&!ekInvinc)value+=95.f;
   }

   // 6) Close-range Counter-Crush: NEVER turn back when enemy is within 54px!
   if(geoD<54.f*mapScale&&!ekInvinc){
    value+=150.f;
   }

   // 7) Avoid walking blindly into a 3-way fresh meatgrinder if we aren't already close & target is full HP!
   if(level>=3&&!isPairedTeam&&!brave&&!ekFrozen&&geoD>72.f*mapScale&&ekFrac>0.85f&&!ekInCombat){
    int otherHostilesNear=0;
    for(int ot=0;ot<6;ot++)if(ot!=t&&!allies[ot]&&totals[ot]>=120&&metrics[ot].cx>=0&&length(targetX,targetY,metrics[ot].cx,metrics[ot].cy)<95.f*mapScale)otherHostilesNear++;
    if(otherHostilesNear>=2)value-=65.f;
   }

   // 8) Ambush enemies stretched thin around a pickup!
   for(int pk=0;pk<Items::MAX_PICKUPS;pk++){
    const auto& pu=s.items->pickups[pk];
    if(pu.kind>=0&&pu.eater==t&&length(targetX,targetY,pu.x,pu.y)<52.f*mapScale){
     value+=(level>=3?76.f:35.f);break;
    }
   }

   // 9) Power-Window All-In Kill Lock: when enemies are Frozen or we are Invincible, prioritize biggest King kill!
   if(ekFrozen)value+=230.f+(t==leaderTeam?95.f:0.f);
   if(brave&&!ekInvinc)value+=210.f+(t==leaderTeam?130.f:0.f);
   if(ekInvinc&&!brave)value-=440.f;

   offer({ATTACK,t,-1,targetX,targetY,targetNode,value,clusterCnt,true});
  }

  // =========================================================================
  // 2) HIGH-DISCIPLINE S-TIER PICKUPS (Skip pickups during Freeze/Invincible kill windows!)
  // =========================================================================
  const bool killWindowActive=(brave||anyEnemyFrozen);
  for(int k=0;k<Items::MAX_PICKUPS;k++)if(s.items->pickups[k].kind>=0){
   const auto& p=s.items->pickups[k];
   float value=itemValue(s,team,k,own,threat,level,leaderTeam,hasRunawayLeader);
   if(value<-5000.f)continue;
   if(killWindowActive&&p.kind!=Items::THAW&&p.kind!=Items::ACTIVE_CLEANSE&&p.kind!=Items::ACTIVE_EVAPORATE){
    value*=0.35f; // Don't waste 10s of Invincible or Freeze eating small items instead of killing Kings!
   }
   int best=-1,travel=INF,r=Items::radiusForHp(p.hp)+3;
   for(int k2=0;k2<8;k2++){
    int x=p.x+int(std::cos(k2*PI_F/4.f)*r),y=p.y+int(std::sin(k2*PI_F/4.f)*r);
    int n=nodeAt(s,x,y);
    if(n>=0&&cost[n]<travel&&clear(s,nodes[n].x,nodes[n].y,p.x,p.y,k)){best=n;travel=cost[n];}
   }
   if(best<0)continue;
   float danger=power(hostile,p.x,p.y,1);
   // Check midpoint danger too so AI doesn't walk straight through a giant enemy just to reach a pickup!
   float midDanger=power(hostile,(ox+p.x)/2,(oy+p.y)/2,1);
   float maxDanger=std::max(danger,midDanger*0.85f);
   if(maxDanger>own*0.95f&&!brave)value-=std::min(260.f,(maxDanger-own*0.95f)*0.58f);
   if(nearestEnemyDist<68.f*mapScale&&!brave&&p.kind!=Items::INVINCIBLE&&p.kind!=Items::FREEZE&&p.kind!=Items::THAW){
    value*=0.30f;
   }
   if(myGene==ModesExt::GENE_MERCURY)value+=22.f;
   offer({PICKUP,-1,k,p.x,p.y,best,value,0,false});
  }

  // =========================================================================
  // 3) BLACK HOLE OUTWARD ESCAPE
  // =========================================================================
  if(s.items->blackHoleActive()&&s.items->pulling(team)&&!hasCleanseReady){
   int cx=s.items->holeX,cy=s.items->holeY;
   float centerDist=length(ox,oy,cx,cy);
   if(centerDist<std::min(width,height)*0.44f){
    int bestEsc=-1;float bestEscScore=-1e9f;
    for(int n=0;n<int(nodes.size());n++)if(cost[n]>=25&&cost[n]<=int(210.f*mapScale)){
     const auto& p=nodes[n];float nd=length(p.x,p.y,cx,cy);
     if(nd<=centerDist+14.f)continue;
     float sc=nd*1.35f-power(hostile,p.x,p.y,1)*0.50f-cost[n]*0.24f+float(p.degree)*10.f;
     if(sc>bestEscScore){bestEscScore=sc;bestEsc=n;}
    }
    if(bestEsc>=0)offer({RETREAT,-1,-1,nodes[bestEsc].x,nodes[bestEsc].y,bestEsc,475.f,0,false});
   }
  }

  // =========================================================================
  // 4) CONQUEST SITES
  // =========================================================================
  if(s.operations->mode)for(size_t k=0;k<s.operations->sites.size();k++){
   const auto& site=s.operations->sites[k];
   bool friendlySite=site.owner>=0&&s.alliances[site.owner]==s.alliances[team];
   float priority=friendlySite?(site.contested||site.claim>=0?268.f:0.f):250.f;
   float danger=power(hostile,site.x,site.y,1);
   if(danger>own*1.20f&&!brave)priority-=145.f;
   offer({EXPLORE,-1,-1,site.x,site.y,nodeAt(s,site.x,site.y),priority,0,false});
  }

  // =========================================================================
  // 5) PRE-CONTACT EVASION ONLY (Invincibles or much larger unengaged giants at >= 68px!)
  // =========================================================================
  bool evadeInvinc=(strongestCloseEnemy>=0&&s.items->active(strongestCloseEnemy,Items::INVINCIBLE)&&strongestCloseDist<155.f*mapScale);
  bool canOutrun=(myGene==ModesExt::GENE_MERCURY);
  bool evadeGiant=(level>=2&&strongestCloseEnemy>=0&&strongestCloseRatio>=(canOutrun?1.28f:1.58f)&&
                   strongestCloseDist>=(canOutrun?48.f:70.f)*mapScale&&strongestCloseDist<160.f*mapScale&&
                   !metrics[strongestCloseEnemy].inCombat&&metrics[team].kingHostileClose==0);
  if(!brave&&(evadeInvinc||evadeGiant)){
   float repX=float(ox-metrics[strongestCloseEnemy].cx),repY=float(oy-metrics[strongestCloseEnemy].cy);
   float rLen=std::max(1.f,std::sqrt(repX*repX+repY*repY));
   repX/=rLen;repY/=rLen;
   float baseEsc=evadeInvinc?425.f:(300.f+std::min(85.f,(strongestCloseRatio-1.45f)*110.f));
   for(int n=0;n<int(nodes.size());n++)if(cost[n]>=45&&cost[n]<=int(220.f*mapScale)){
    const auto& p=nodes[n];
    float danger=power(hostile,p.x,p.y,1);
    if(danger>own*0.85f)continue;
    float dx=float(p.x-ox),dy=float(p.y-oy);
    float dd=std::max(1.f,std::sqrt(dx*dx+dy*dy));
    float align=(dx*repX+dy*repY)/dd;
    if(align<0.18f)continue;
    float sc=baseEsc+align*65.f+float(p.degree)*14.f-danger*0.45f;
    for(int k=0;k<Items::MAX_PICKUPS;k++){
     int pk=s.items->pickups[k].kind;
     if(pk>=0&&length(p.x,p.y,s.items->pickups[k].x,s.items->pickups[k].y)<75.f*mapScale){
      if(pk==Items::INVINCIBLE||pk==Items::FREEZE||pk==Items::TELEPORT||pk==Items::FRIEND||pk==Items::DOUBLE||pk==Items::DEATH||pk>=Items::COUNT)sc+=75.f;
     }
    }
    offer({RETREAT,-1,-1,p.x,p.y,n,sc,0,false});
   }
  }

  // Safe compact regrouping when far from all enemies.
  const float coreFrac=float(bestMass)/float(std::max(1,totals[team]));
  if(level>=2&&nearestEnemyDist>135.f*mapScale&&totals[team]>=100&&(coreFrac<0.62f||(ownKing&&metrics[team].kingLag>34.f*mapScale))){
   int rx=ownKing?((ox+ownKing->x)/2):ox,ry=ownKing?((oy+ownKing->y)/2):oy;
   if(s.map->isWall(rx,ry)){rx=ox;ry=oy;}
   offer({REGROUP,-1,-1,rx,ry,nodeAt(s,rx,ry),178.f,0,false});
  }

  // 2v2v2 Ally reinforcement.
  if(isPairedTeam&&level>=2)for(int t=0;t<6;t++)if(t!=team&&allies[t])for(int b=0;b<size;b++)if(spots[t*size+b].count>10){
   auto a=spots[t*size+b];float danger=power(hostile,a.x,a.y,1);
   if(danger>20&&danger<own+power(friendly,a.x,a.y,1))offer({SUPPORT,-1,-1,a.x,a.y,nodeAt(s,a.x,a.y),205.f,0,false});
  }

  // Explore unseen ground when idle.
  for(int by=0;by<brows;by++)for(int bx=0;bx<bcols;bx++){
   int b=by*bcols+bx,n=std::min(rows-1,by*4+2)*cols+std::min(cols-1,bx*4+2);
   if(n>=int(nodes.size())||nodes[n].x<0||cost[n]<70||cost[n]>int(460.f*mapScale))continue;
   float age=std::min(1.f,(now-visits[team*size+b])/14000.f);
   unsigned tie=(unsigned(b)*2654435761u+unsigned(team+1)*2246822519u+unsigned(s.map->id)*3266489917u);
   offer({EXPLORE,-1,-1,nodes[n].x,nodes[n].y,n,58.f+age*24.f+(tie%29)*0.5f,0,false});
  }

  if(memory.stuck>=2&&chosen.action!=PICKUP&&chosen.action!=ATTACK&&chosen.action!=RETREAT){memory=Decision{};}
  if(memory.action!=chosen.action||memory.enemy!=chosen.enemy||memory.pickup!=chosen.slot)memory.since=now;
  memory.action=chosen.action;memory.enemy=chosen.enemy;memory.pickup=chosen.slot;memory.x=chosen.x;memory.y=chosen.y;

  // =========================================================================
  // 6) MASTER ACTIVE-ITEM COMBOS
  // =========================================================================
  int use=-1;
  if(hasCleanseReady&&(frozenNow||s.items->pulling(team))){
   use=1;
  }
  if(use<0&&s.items->stock[team][0]>0&&s.items->ready[team][0]<=now&&!frozenNow){
   float freezableNearForce=0.f;
   bool freezableKingInRange=false;
   for(int e=0;e<6;e++){
    if(allies[e]||totals[e]<=0||s.items->active(e,Items::FREEZE)||s.items->protectedBy(s,e,Items::THAW)||s.items->immunity[e]>now)continue;
    if(metrics[e].cx<0)continue;
    float d=length(ox,oy,metrics[e].cx,metrics[e].cy);
    if(d<135.f*mapScale)freezableNearForce+=float(totals[e])*0.6f;
    if(kingMode&&metrics[e].king&&length(ox,oy,metrics[e].king->x,metrics[e].king->y)<125.f*mapScale)freezableKingInRange=true;
   }
   if((ownKingUnderSiege&&freezableNearForce>20.f)||
      (nearestEnemyDist<115.f*mapScale&&freezableNearForce>=own*0.40f)||
      (level>=2&&freezableKingInRange&&chosen.action==ATTACK&&nearestEnemyDist<125.f*mapScale)){
    use=0;
   }
  }
  if(use<0&&s.items->stock[team][3]>0&&s.items->ready[team][3]<=now&&!frozenNow){
   int evapKillTotal=0,topKillable=0,leaderKillable=0;
   for(int e=0;e<6;e++){
    if(allies[e]||totals[e]<=2)continue;
    if(s.items->active(e,Items::INVINCIBLE)||s.items->active(e,Items::WARD))continue;
    int kLoss=totals[e]/2;
    evapKillTotal+=kLoss;
    if(kLoss>topKillable)topKillable=kLoss;
    if(e==leaderTeam)leaderKillable=kLoss;
   }
   if((hasRunawayLeader&&leaderKillable>=std::max(100,totals[team]*35/100))||
      topKillable>=std::max(95,totals[team]*42/100)||
      evapKillTotal>=std::max(185,totals[team]*70/100)||
      (ownKingUnderSiege&&topKillable>=65)){
    use=3;
   }
  }
  if(use<0&&s.items->stock[team][2]>0&&s.items->ready[team][2]<=now&&!frozenNow&&!s.items->blackHoleActive()){
   float cx=width*0.5f,cy=height*0.5f,minDim=float(std::min(width,height));
   bool safeRim=(length(ox,oy,int(cx),int(cy))>minDim*0.27f);
   int innerEnemies=0;
   for(int e=0;e<6;e++){
    if(allies[e]||totals[e]<=0||metrics[e].cx<0)continue;
    if(length(metrics[e].cx,metrics[e].cy,int(cx),int(cy))<minDim*0.38f)innerEnemies+=totals[e];
   }
   if((safeRim||(level>=2&&hasCleanseReady))&&innerEnemies>=std::max(130,totals[team]*(level>=3?50:72)/100)){
    use=2;
   }
  }
  if(use>=0){
   for(int k=0;k<10;k++)out[team*10+k]=-1;
   out[team*10]=-5;out[team*10+5]=35;
   out[team*10+1]=short(now/7%30000+1);
   out[team*10+6]=short(s.operations->generation[team]);
   out[team*10+2]=short(use);
   continue;
  }

  // =========================================================================
  // 7) PURE-TERRAIN BFS WAYPOINT
  // =========================================================================
  int tx=chosen.x,ty=chosen.y;
  if(!clear(s,ox,oy,tx,ty,chosen.slot,canPhaseNow)){
   std::vector<int> path;
   for(int cur=chosen.node;cur>=0;cur=parent[cur]){
    path.push_back(cur);
    if(cur==start||path.size()>512)break;
   }
   std::reverse(path.begin(),path.end());
   int pickIdx=-1;
   for(int idx=int(path.size())-1;idx>=0;idx--){
    int nd=path[idx];
    if(clear(s,ox,oy,nodes[nd].x,nodes[nd].y,chosen.slot,canPhaseNow)){
     if(memory.stuck==0||idx<=8){pickIdx=idx;break;}
    }
   }
   if(pickIdx>=0){
    int nd=path[pickIdx];
    tx=nodes[nd].x;ty=nodes[nd].y;
    if(level>=2&&pickIdx+1<int(path.size())&&length(ox,oy,tx,ty)<30.f*mapScale){
     int nextNd=path[std::min(int(path.size())-1,pickIdx+2)];
     tx=nodes[nextNd].x;ty=nodes[nextNd].y;
    }
   }else if(path.size()>=2){
    int ahead=path[std::min(path.size()-1,size_t(3))];
    tx=nodes[ahead].x;ty=nodes[ahead].y;
   }
  }
  out[team*10]=short(tx);out[team*10+5]=short(ty);

  // =========================================================================
  // 8) PRO COMBAT MICRO: EXPOSED-SIDE KING PIERCING + OVERDRIVE PUSH-THROUGH
  // =========================================================================
  if(chosen.action==ATTACK&&level>=2&&length(ox,oy,tx,ty)<170.f*mapScale&&clear(s,ox,oy,tx,ty,-1,canPhaseNow)){
   int lxBase=tx,lyBase=ty;
   const float rawDist=std::max(1.f,length(ox,oy,tx,ty));

   // Crisp velocity lead (capped at 0.24s so it tracks turns tightly without overshooting!).
   if(chosen.enemy>=0&&chosen.enemy<6&&rawDist>18.f){
    float leadSec=clampf(rawDist/165.f,0.05f,(level>=3?0.24f:0.18f));
    float pdx=clampf(velX[chosen.enemy]*leadSec,-18.f*mapScale,18.f*mapScale);
    float pdy=clampf(velY[chosen.enemy]*leadSec,-18.f*mapScale,18.f*mapScale);
    int px=tx+int(pdx),py=ty+int(pdy);
    if(clear(s,ox,oy,px,py,-1,canPhaseNow)){lxBase=px;lyBase=py;}
   }

   // Exposed-side King Piercing: angle slightly into the thinnest shell side of enemy's King!
   if(level>=3&&chosen.isKingTarget&&chosen.enemy>=0&&chosen.enemy<6&&rawDist>16.f&&rawDist<85.f*mapScale&&metrics[chosen.enemy].cx>=0){
    float exOffX=float(lxBase-metrics[chosen.enemy].cx),exOffY=float(lyBase-metrics[chosen.enemy].cy);
    float exLen=std::sqrt(exOffX*exOffX+exOffY*exOffY);
    if(exLen>5.f){
     int ax=lxBase+int((exOffX/exLen)*5.5f),ay=lyBase+int((exOffY/exLen)*5.5f);
     if(clear(s,ox,oy,ax,ay,-1,canPhaseNow)){lxBase=ax;lyBase=ay;}
    }
   }

   float d=std::max(1.f,length(ox,oy,lxBase,lyBase));
   float ux=float(lxBase-ox)/d,uy=float(lyBase-oy)/d;
   float enemyR=clampf(std::sqrt(float(std::max(24,chosen.clusterCount))/PI_F),7.f,20.f);
   float pushDepth=chosen.isKingTarget?clampf(enemyR*0.80f+6.f,10.f,20.f):clampf(enemyR*0.65f+5.f,8.f,18.f);
   int pushX=lxBase,pushY=lyBase;
   for(float frac=1.0f;frac>=0.25f;frac-=0.25f){
    int cx=lxBase+int(ux*pushDepth*frac),cy=lyBase+int(uy*pushDepth*frac);
    if(cx>=18&&cx<width-18&&cy>=6&&cy<height-6&&!s.map->isWall(cx,cy)&&!s.items->blockedByPickup(cx,cy)){
     pushX=cx;pushY=cy;break;
    }
   }
   out[team*10]=short(pushX);out[team*10+5]=short(pushY);

   // Tight 2-claw surround ONLY when enemy is Frozen or GENE_ROUT with overwhelming force (never weakens duels!).
   bool enemyFrozen=(chosen.enemy>=0&&chosen.enemy<6&&s.items->active(chosen.enemy,Items::FREEZE));
   bool routWrap=(myGene==ModesExt::GENE_ROUT&&own>=threat*1.38f&&!kingMode);
   if(level>=3&&totals[team]>=340&&d<72.f*mapScale&&!ownKingUnderSiege&&(routWrap||enemyFrozen)){
    float perpX=-uy,perpY=ux;
    float tightSpread=clampf(enemyR*0.90f+4.f,9.f,18.f);
    float fwdAngle=enemyR*0.75f+5.f;
    int lx1=lxBase+int(perpX*tightSpread+ux*fwdAngle),ly1=lyBase+int(perpY*tightSpread+uy*fwdAngle);
    int lx2=lxBase-int(perpX*tightSpread-ux*fwdAngle),ly2=lyBase-int(perpY*tightSpread-uy*fwdAngle);
    bool ok1=(lx1>=18&&lx1<width-18&&ly1>=6&&ly1<height-6&&!s.map->isWall(lx1,ly1)&&!s.items->blockedByPickup(lx1,ly1)&&clear(s,ox,oy,lx1,ly1,-1,canPhaseNow));
    bool ok2=(lx2>=18&&lx2<width-18&&ly2>=6&&ly2<height-6&&!s.map->isWall(lx2,ly2)&&!s.items->blockedByPickup(lx2,ly2)&&clear(s,ox,oy,lx2,ly2,-1,canPhaseNow));
    if(ok1&&ok2&&sq(lx1-lx2)+sq(ly1-ly2)>=14*14){
     out[team*10]=short(lx1);out[team*10+5]=short(ly1);
     out[team*10+1]=short(lx2);out[team*10+6]=short(ly2);
    }
   }
  }

  // =========================================================================
  // 9) PENDING CARDS: BLINK ASSASSINATION / RESCUE & DEFENSIVE FRIEND TIME
  // =========================================================================
  int kind=s.items->pending[team];
  if(!frozenNow&&s.items->warmup==0&&kind>0){
   if(kind==Items::FRIEND){
    if(!s.items->truceUntil||s.items->truceUntil<=now){
     int target=-1;float bestV=-1.f;
     for(int t=0;t<6;t++)if(!allies[t]&&visibleTotals[t]>0){
      if(s.items->protectedBy(s,t,Items::LIBERTY))continue;
      float d=metrics[t].cx>=0?length(ox,oy,metrics[t].cx,metrics[t].cy):400.f;
      float v=float(visibleTotals[t])+(d<140.f*mapScale?240.f:0.f)+(t==leaderTeam?180.f:0.f);
      if(ownKingUnderSiege&&d<90.f*mapScale)v+=380.f;
      if(v>bestV){bestV=v;target=t;}
     }
     if(target>=0&&(ownKingUnderSiege||strongestCloseRatio>=1.30f||hasRunawayLeader)){
      out[team*10+3]=short(target);out[team*10+8]=0;
      out[team*10+4]=-3;out[team*10+9]=short(s.items->nonce[team]);
     }
    }
   }else if(kind==Items::TELEPORT&&!s.items->opposed(s,team,Items::ANCHOR)){
    int lx=-1,ly=-1;
    bool fired=false;
    if(ownKingUnderSiege&&ownKingHpFrac<0.58f){
     int bestN=-1;float bestSafe=-1e9f;
     for(int n=0;n<int(nodes.size());n+=3){
      const auto& p=nodes[n];if(p.x<0||p.degree<3)continue;
      float minEnemyD=1e9f;
      for(int e=0;e<6;e++)if(!allies[e]&&visibleTotals[e]>0&&metrics[e].cx>=0){
       minEnemyD=std::min(minEnemyD,length(p.x,p.y,metrics[e].cx,metrics[e].cy));
      }
      float sc=minEnemyD-power(hostile,p.x,p.y,1)*2.f;
      if(sc>bestSafe){bestSafe=sc;bestN=n;}
     }
     if(bestN>=0&&landing(s,team,nodes[bestN].x,nodes[bestN].y,lx,ly,true))fired=true;
    }
    if(!fired&&level>=2&&kingMode&&!ownKingUnderSiege){
     int bestT=-1;float bestHunt=-1.f;
     for(int e=0;e<6;e++){
      if(allies[e]||totals[e]<=0||!metrics[e].king||s.items->concealedFrom(s,team,e))continue;
      if(s.items->active(e,Items::INVINCIBLE)&&!brave)continue;
      bool frozenE=s.items->active(e,Items::FREEZE);
      float ekFrac=float(metrics[e].king->kingHp)/float(std::max<uint16_t>(1,metrics[e].king->kingMaxHp));
      bool killable=(frozenE||brave||ekFrac<0.65f||totals[team]>=totals[e]*95/100);
      if(!killable)continue;
      float d=length(ox,oy,metrics[e].king->x,metrics[e].king->y);
      if(d<85.f*mapScale)continue;
      float sc=float(totals[e])+(frozenE?420.f:0.f)+(e==leaderTeam?260.f:0.f)+(1.f-ekFrac)*300.f;
      if(sc>bestHunt){bestHunt=sc;bestT=e;}
     }
     if(bestT>=0&&landing(s,team,metrics[bestT].king->x,metrics[bestT].king->y,lx,ly,true))fired=true;
    }
    if(!fired&&(cost[chosen.node]>int(130.f*mapScale)||chosen.action==RETREAT)){
     if(landing(s,team,chosen.x,chosen.y,lx,ly,chosen.action==RETREAT))fired=true;
    }
    if(fired){
     out[team*10+3]=short(lx);out[team*10+8]=short(ly);
     out[team*10+4]=-3;out[team*10+9]=short(s.items->nonce[team]);
    }
   }
  }
 }
 return out;
}
