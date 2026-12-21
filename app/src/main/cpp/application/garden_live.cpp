// SPDX-License-Identifier: GPL-3.0-or-later
// Garden 3D presentation bridge for Godot 4.7.2 (legacy GLES2 renderer removed in 2.15).
#include "garden3d.hpp"
#include "state.hpp"
#include "expedition.hpp"
#include "minimap_sight.hpp"
#include "visual_palette.hpp"
#include "modes_ext.hpp"
#include <chrono>
#include <unordered_map>
#include <cstring>
#include <cmath>
#include <algorithm>
#include <mutex>
#include <memory>
#include <atomic>
namespace garden3d { namespace {
double now(){return std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now().time_since_epoch()).count();}
struct Point {float x=0,y=0;int at=0;};
struct Track {std::array<Point,12> p{};int size=0,seen=0,team=-1;};
struct PresentedDot {Point a,b;std::array<Point,11> path{};float r=0,jx=0,jy=0,color[3]{},code=0;bool concealed=false;};
struct PresentedHud {int clock=0;std::array<std::vector<int>,6> facts;};
struct PresentedState {std::vector<PresentedDot> dots;std::vector<float> sites,props;std::shared_ptr<const PresentedHud> hud;std::vector<uint8_t> fogGrid;int fogVersion=0,stormStage=0,stormX=1632,stormY=1024,stormRadius=1950,stormTarget=220;int clock=0,epoch=0,own=0,viewer=0,seats=0,birthX=0,birthY=0,total=0,gravityMask=0,holeX=1632,holeY=1024;double sampled=0;bool warmup=false,remote=false;};
struct ArmyVfx {double x=0,y=0;int count=0,mask=0;float minx=1e9f,miny=1e9f,maxx=-1e9f,maxy=-1e9f;
 void add(float px,float py,int effects){x+=px;y+=py;count++;mask|=effects;minx=std::min(minx,px);miny=std::min(miny,py);maxx=std::max(maxx,px);maxy=std::max(maxy,py);}};
void appendArmyVfx(PresentedState& frame,const std::array<ArmyVfx,MAX_TEAMS>& armies,const std::vector<int>& exp){
 auto prop=[&](int kind,int id,float x,float y,float scale,int team,float status,float progress){float values[]={float(kind),float(id),x,y,scale,float(team),status,progress};frame.props.insert(frame.props.end(),values,values+8);};
 for(int t=0;t<MAX_TEAMS;t++){const auto& a=armies[t];if(!a.count)continue;float x=a.x/a.count,y=a.y/a.count,r=std::max(8.f,std::min(65.f,std::max(a.maxx-a.minx,a.maxy-a.miny)*.5f+3));
  prop(50,-2000-t,x,y,r,t,0,1);
  for(int k=0;k<22;k++)if(a.mask&(1<<k))prop(60+k,-3000-t*32-k,x,y,r,t,0,1);
 }
 if(exp.size()<11)return;for(int t=0;t<exp[4];t++){int base=11+t*63;if(exp[base+42]!=0x4c485031||exp[base+17]<=0)continue;
  int packed=exp[base+26],kind=packed&31,xy=exp[base+25];if(kind>21)continue;
  prop(100+kind,-1000000-exp[base+17],float(xy&4095)+.5f,float((xy>>12)&4095)+.5f,1,t,exp[base+18]/1000.f,float((packed>>9)-32768));
 }
}
std::mutex presentationMutex;
std::shared_ptr<const PresentedState> presentation;
std::atomic<bool> presentationPaused{false};
std::atomic<bool> presentationActive{false};
std::vector<float> heights;
std::unordered_map<uint64_t,Track> history;
int ready=0,epoch=-1,sequence=0,draws=0,visibleCount=0,lastClock=0,resets=0;
double sampledAt=0,previousFrame=0,frameCpu=0,frameGap=0,envTime=0,totalCpu=0,maxCpu=0;
float clamp(float x,float a,float b){return std::max(a,std::min(b,x));}
float elevation(float x,float y){
 x=clamp(x-.5f,0,ARENA_WIDTH-1.001f);y=clamp(y-.5f,0,ARENA_HEIGHT-1.001f);int ix=int(x),iy=int(y);float fx=x-ix,fy=y-iy;
 float a=heights[iy*ARENA_WIDTH+ix],b=heights[iy*ARENA_WIDTH+ix+1],c=heights[(iy+1)*ARENA_WIDTH+ix],d=heights[(iy+1)*ARENA_WIDTH+ix+1];
 if(std::max({a,b,c,d})-std::min({a,b,c,d})>2)return heights[int(clamp(y+.5f,0,ARENA_HEIGHT-1))*ARENA_WIDTH+int(clamp(x+.5f,0,ARENA_WIDTH-1))];
 return (a*(1-fx)+b*fx)*(1-fy)+(c*(1-fx)+d*fx)*fy;
}
Point position(const Dot& d,float at){
 auto it=history.find(d.visualId);Point current{float(d.x)+.5f,float(d.y)+.5f,0};if(it==history.end()||it->second.team!=d.team)return current;
 const auto& t=it->second;if(!t.size)return current;
 if(std::abs(t.p[t.size-1].x-current.x)>2||std::abs(t.p[t.size-1].y-current.y)>2)return current;
 auto out=t.p[0];for(int k=1;k<t.size;k++){const auto a=t.p[k-1],b=t.p[k];if(at>=b.at){out=b;continue;}float f=clamp((at-a.at)/std::max(1,b.at-a.at),0,1);out={a.x+(b.x-a.x)*f,a.y+(b.y-a.y)*f,0};break;}
 return state->map->isWall(int(out.x),int(out.y))?current:out;
}
}
void resetVisual(){presentationActive=false;history.clear();epoch=-1;sequence=0;sampledAt=now();lastClock=0;envTime=0;presentationPaused=false;previousFrame=0;draws=0;totalCpu=maxCpu=0;resets++;std::lock_guard<std::mutex> lock(presentationMutex);presentation.reset();}
void beginMatch(){resetVisual();ready=0;presentationActive=true;}
bool hudSnapshot(int kind,std::vector<int>& out){
 if(!presentationActive)return false;
 std::shared_ptr<const PresentedState> p;{std::lock_guard<std::mutex> lock(presentationMutex);p=presentation;}
 if(p){if(kind==4)out={p->clock};else if(p->hud&&kind==5)out=p->hud->facts[4];else if(p->hud&&kind==6)out=p->hud->facts[5];else if(p->hud&&kind>=0&&kind<4)out=p->hud->facts[kind];}
 return true;
}
bool fogData(int& outVersion,std::vector<uint8_t>& outBytes){
 std::shared_ptr<const PresentedState> p;{std::lock_guard<std::mutex> lock(presentationMutex);p=presentation;}
 if(!p||p->fogGrid.empty())return false;
 outVersion=p->fogVersion;outBytes=p->fogGrid;return true;
}
void stormState(std::vector<float>& out){
 std::shared_ptr<const PresentedState> p;{std::lock_guard<std::mutex> lock(presentationMutex);p=presentation;}
 if(!p)out={0.f,1632.f,1024.f,1950.f,220.f};
 else out={float(p->stormStage),float(p->stormX),float(p->stormY),float(p->stormRadius),float(p->stormTarget)};
}
void sampleStep(){
 if(!state||!state->garden3D)return;int time=state->items->elapsed;
 if(epoch!=state->items->epoch||time<lastClock){history.clear();epoch=state->items->epoch;resets++;}lastClock=time;sampledAt=now();sequence++;
 for(auto d:state->dots){auto& t=history[d->visualId];Point p{float(d->x)+.5f,float(d->y)+.5f,time};
  const bool pulled=state->items->pulling(d->team);
  const float maxStep=pulled?2.01f:1.01f;
  if(t.team!=d->team||(t.size&&(std::abs(p.x-t.p[t.size-1].x)>maxStep||std::abs(p.y-t.p[t.size-1].y)>maxStep)))t.size=0;
  if(t.size){auto a=t.p[t.size-1];if(int(a.x)!=int(p.x)&&int(a.y)!=int(p.y)&&(state->map->isWall(int(a.x),int(p.y))||state->map->isWall(int(p.x),int(a.y))))t.size=0;}
  if(t.size&&t.p[t.size-1].at==time)t.p[t.size-1]=p;else{if(t.size==12){for(int k=1;k<12;k++)t.p[k-1]=t.p[k];t.size=11;}t.p[t.size++]=p;}t.seen=sequence;t.team=d->team;
 }
 for(auto it=history.begin();it!=history.end();)if(it->second.seen!=sequence)it=history.erase(it);else ++it;
 // Publish only a completed simulation tick. The render thread never waits on
 // the simulation mutex, navigation rebuild or AI.
 auto frame=std::make_shared<PresentedState>();frame->clock=time;frame->epoch=epoch;frame->sampled=sampledAt;frame->warmup=state->items->warmup>0;frame->own=state->players[state->me].score;
 for(int team=0;team<state->teamCount;team++)if(state->items->pulling(team))frame->gravityMask|=1<<team;
 if(frame->gravityMask){frame->holeX=state->items->holeX;frame->holeY=state->items->holeY;}
 {std::lock_guard<std::mutex> lock(presentationMutex);if(presentation)frame->hud=presentation->hud;}
 if(!frame->hud||time-frame->hud->clock>=70||time<frame->hud->clock){
  auto hud=std::make_shared<PresentedHud>();hud->clock=time;
  if(!state->expedition)hud->facts[0]=state->items->snapshot(*state);
  hud->facts[1]=state->operations->snapshot(*state,state->me,false);
  hud->facts[2]=minimap_sight::snapshot(*state,false);
  if(state->expedition)hud->facts[3]=state->expedition->snapshot(*state,state->me);
  hud->facts[4]=state->items->audioSnapshot(*state,state->me);
  if(state->modes)hud->facts[5]=state->modes->snapshot(*state,state->me);
  frame->hud=std::move(hud);
 }
 if(state->modes){
  frame->stormStage=state->modes->stormStage;frame->stormX=state->modes->stormX;frame->stormY=state->modes->stormY;
  frame->stormRadius=state->modes->stormRadius;frame->stormTarget=state->modes->stormTarget;
  if((state->modes->flags&ModesExt::FLAG_FOG)&&!state->modes->fogSmooth.empty()){
   frame->fogVersion=state->modes->fogVersion;frame->fogGrid=state->modes->fogSmooth;
  }
 }
 if(state->expedition)state->expedition->refreshSight(*state);
 std::array<ArmyVfx,MAX_TEAMS> armies{};frame->dots.reserve(state->dots.size());
 for(auto d:state->dots){PresentedDot p;p.a=position(*d,float(time-21));p.b=position(*d,float(time-14));uint64_t hash=d->visualId*0x9e3779b97f4a7c15ull;
  p.r=.44f+float((hash>>48)&255)*(.01f/255);p.jx=(int((hash>>32)&255)-127)*(.035f/128);p.jy=(int((hash>>40)&255)-127)*(.035f/128);
  for(auto& c:p.color)c=visual::healthLevel(d->health/float(MAX_HEALTH));
  if(state->items->active(d->team,Items::FREEZE)){p.color[0]=105/255.f;p.color[1]=205/255.f;p.color[2]=1;}
  if(state->items->active(d->team,Items::PHASE)){p.color[0]=210/255.f;p.color[1]=170/255.f;p.color[2]=1;}
  if(state->items->active(d->team,Items::INVINCIBLE)){p.color[0]=1;p.color[1]=245/255.f;p.color[2]=155/255.f;}
  p.code=(d->team+(state->items->active(d->team,Items::INVISIBLE)?.144f:.32f))/16.f;p.concealed=state->items->concealedFrom(*state,state->me,d->team)||(state->expedition&&d->team!=state->me&&!state->expedition->enemyVisible(*state,state->me,d->x,d->y));frame->dots.push_back(p);
  if(!p.concealed){int effects=0;for(int k=0;k<Items::COUNT;k++)if(state->items->active(d->team,k))effects|=1<<k;if(state->items->immunity[d->team]>time)effects|=1<<21;armies[d->team].add(d->x+.5f,d->y+.5f,effects);}
 }
 for(const auto& site:state->operations->sites){float record[]={float(site.x)+.5f,float(site.y)+.5f,float(site.owner),float(site.progress),float(site.contested),float(site.born),float(state->operations->clock-site.pulseAt)};frame->sites.insert(frame->sites.end(),record,record+7);}
 if(state->expedition){auto& e=*state->expedition;
  auto prop=[&](int type,int id,int x,int y,float scale,int owner,float status,float progress){float record[]={float(type),float(id),float(x)+.5f,float(y)+.5f,scale,float(owner),status,progress};frame->props.insert(frame->props.end(),record,record+8);};
  for(const auto& p:e.loot){if(p.kind==Expedition::BLACK_HOLE_LOOT)continue;int eater=p.eater;if(eater!=state->me&&(eater<0||!e.enemyVisible(*state,state->me,p.x,p.y)))eater=-1;int propType=p.kind==2?8:p.kind==Expedition::EVAPORATE_LOOT?6:p.kind<2?p.kind:20+p.kind-3;prop(propType,p.id,p.x,p.y,p.kind==2?3.f:3.6f,eater,p.eater>=0?1:0,p.hp/float(Items::PICKUP_HP));}
  for(auto o:e.obstacles)if(!o.removed){bool visible=e.obstacleVisible(*state,state->me,o);prop(o.id%2?13:14,o.id,o.x,o.y,4.f,-1,visible&&o.wardUntil>e.clock?1:0,visible?o.hp/120.f:1.f);}
  for(size_t i=0;i<state->operations->sites.size();i++){auto p=state->operations->sites[i];prop(11+i,-1-int(i),p.x,p.y,7.f,p.owner,float(p.contested),p.progress/4000.f);}
 }
 if(state->expedition)appendArmyVfx(*frame,armies,frame->hud->facts[3]);
 if(state->modes)state->modes->append3DKingProps(*state,state->me,frame->props);
 {std::lock_guard<std::mutex> lock(presentationMutex);presentation=std::move(frame);}
}
// Packed header(16), MultiMesh transforms/color(16 per live visible dot), sites(8).
// All data is sampled under nativeStateMutex. No Godot callback mutates rules.
std::vector<float> godotFrame(float x,float y,float w,float h,bool spectator){
 const double requested=now();std::shared_ptr<const PresentedState> frame;
 {std::lock_guard<std::mutex> lock(presentationMutex);frame=presentation;}
 const double locked=now();if(!frame)return {};
 if(heights.empty()){
  int n=0;auto raw=acAssets->getFile("garden3d/height.bin",&n);
  if(!raw||n!=12+ARENA_WIDTH*ARENA_HEIGHT*4){free(raw);return {};}
  heights.resize(ARENA_WIDTH*ARENA_HEIGHT);std::memcpy(heights.data(),raw+12,heights.size()*4);free(raw);
 }
 const double start=now();frameGap=previousFrame?start-previousFrame:0;previousFrame=start;
 float phase=(!frame->remote&&presentationPaused)||frame->warmup?0.f:float(std::min(frame->remote?70.:7.,std::max(0.,start-frame->sampled)));
 envTime=std::max(0.0,(frame->clock+phase-(frame->remote?70:0))/1000.);
 std::vector<float> out(16,0);out.reserve(16+frame->dots.size()*16+frame->sites.size()/7*8);
 out[1]=float(envTime);out[2]=float(frame->epoch);out[3]=frame->sites.size()/7;out[11]=float(locked-requested);out[13]=float(frame->own);out[15]=float(frame->remote?frame->total:frame->dots.size());out[14]=float(frame->props.size()/8);
 out[4]=x;out[5]=y;out[6]=w;out[7]=h;out[8]=float(frame->gravityMask); // Presentation-only mask; no hidden positions.
 visibleCount=0;
 for(const auto& d:frame->dots){
  Point p{d.a.x+(d.b.x-d.a.x)*phase/7,d.a.y+(d.b.y-d.a.y)*phase/7,0};
  if(frame->remote){int i=std::min(9,int(phase/7));float f=(phase-i*7)/7;p={d.path[i].x+(d.path[i+1].x-d.path[i].x)*f,d.path[i].y+(d.path[i+1].y-d.path[i].y)*f,0};}
  if(p.x<x-3||p.y<y-3||p.x>x+w+3||p.y>y+h+3||(!spectator&&d.concealed))continue;
  const float r=d.r,jx=d.jx,jy=d.jy;
  const float record[]={r,0,0,p.x+jx, 0,r*.88f,0,elevation(p.x+jx,p.y+jy)+.13f, 0,0,r,-p.y-jy, d.color[0],d.color[1],d.color[2],d.code};
  out.insert(out.end(),record,record+16);visibleCount++;
 }
 out[0]=visibleCount;
 for(size_t i=0;i<frame->sites.size();i+=7){const auto* site=frame->sites.data()+i;
  const float record[]={site[0],elevation(site[0],site[1]),-site[1],site[2],site[3],site[4],site[5],site[6]};
  out.insert(out.end(),record,record+8);
 }
 for(size_t i=0;i<frame->props.size();i+=8){const float* p=frame->props.data()+i;const float record[]={p[0],p[1],p[2],elevation(p[2],p[3]),-p[3],p[4],p[5],p[6],p[7],0};out.insert(out.end(),record,record+10);}
 // Local gravity effects share the simulation point. The optional tail
 // leaves all existing particle, site and prop offsets unchanged.
 if(frame->gravityMask){
  out.push_back(float(frame->holeX));out.push_back(elevation(frame->holeX,frame->holeY));out.push_back(-float(frame->holeY));
 }
 ready=1;frameCpu=now()-start;draws++;totalCpu+=frameCpu;maxCpu=std::max(maxCpu,frameCpu);out[12]=float(frameCpu);
 return out;
}
std::vector<int> networkFrame(int viewer){
 if(!state||!state->expedition||viewer<0||viewer>=state->teamCount)return {};
 auto& s=*state;auto& e=*s.expedition;
 auto ops=s.operations->snapshot(s,viewer,false),exp=e.snapshot(s,viewer);
 int original=s.me;s.me=viewer;auto mini=minimap_sight::snapshot(s,false);s.me=original;
 // Header + three bounded integer schemas + only normally visible real units.
 std::vector<int> out{0x193a193b,193,e.clock,viewer,s.teamCount,int(s.dots.size()),s.items->epoch,s.birthX[viewer],s.birthY[viewer],int(ops.size()),int(exp.size()),int(mini.size()),0};
 for(const auto* data:{&ops,&exp,&mini})out.insert(out.end(),data->begin(),data->end());
 int count=0;
 for(auto d:s.dots){if(s.items->concealedFrom(s,viewer,d->team)||(d->team!=viewer&&!e.enemyVisible(s,viewer,d->x,d->y)))continue;count++;
  out.push_back(int(d->visualId));out.push_back(int(d->visualId>>32));out.push_back(d->team);int effects=0;for(int k=0;k<Items::COUNT;k++)if(s.items->active(d->team,k))effects|=1<<k;if(s.items->immunity[d->team]>e.clock)effects|=1<<21;if(s.items->pulling(d->team))effects|=1<<22;out.push_back(d->health|(effects<<8));
  for(int i=0;i<=10;i++){auto p=position(*d,float(e.clock-70+i*7));int x=int(p.x*64),y=int(p.y*64);out.push_back(x);out.push_back(y);}
 }
 out[12]=count;return out;
}
void beginRemote(int viewer,int seats){
 resetVisual();presentationActive=true;auto frame=std::make_shared<PresentedState>();frame->remote=true;frame->viewer=viewer;frame->seats=seats;frame->birthX=ARENA_WIDTH/2;frame->birthY=ARENA_HEIGHT/2;frame->clock=-1;
 std::lock_guard<std::mutex> lock(presentationMutex);presentation=frame;
}
bool remoteScene(std::vector<int>& out){
 std::lock_guard<std::mutex> lock(presentationMutex);if(!presentation||!presentation->remote)return false;
 out={ARENA_WIDTH,ARENA_HEIGHT,MAP_ID,0,presentation->birthX,presentation->birthY,0,0,0,0,0};return true;
}
bool acceptNetworkFrame(const std::vector<int>& in){
 if(in.size()<13||in[0]!=0x193a193b||in[1]!=193||in[2]<0||in[3]<0||in[4]<2||in[4]>10||in[3]>=in[4]||in[5]<0||in[5]>20000||in[12]<0||in[12]>20000)return false;
 for(int k:{9,10,11})if(in[k]<0||in[k]>100000)return false;
 size_t tail=13u+in[9]+in[10]+in[11];if(tail+size_t(in[12])*26!=in.size())return false;
 auto frame=std::make_shared<PresentedState>();frame->remote=true;frame->clock=in[2];frame->viewer=in[3];frame->seats=in[4];frame->epoch=in[6];frame->birthX=in[7];frame->birthY=in[8];frame->sampled=now();
 auto hud=std::make_shared<PresentedHud>();hud->clock=in[2];size_t cursor=13;
 for(int index:{1,3,2}){int length=in[index==1?9:index==3?10:11];hud->facts[index].assign(in.begin()+cursor,in.begin()+cursor+length);cursor+=length;}
 auto& ops=hud->facts[1];auto& exp=hud->facts[3];auto& mini=hud->facts[2];
 if(ops.size()<size_t(7+in[4])||ops[0]!=0x4c574f32||ops[4]!=in[4]||ops[5]!=2||exp.size()<size_t(11+in[4]*63)||exp[0]!=193||exp[4]!=in[4]||mini.size()<5||mini[0]!=0x4c575349||mini[4]<0||mini.size()!=size_t(5+mini[4]*4))return false;
 for(int k:{7,8,9,10})if(exp[k]<0||exp[k]>(k==7||k==8?40:10))return false;
 const size_t expeditionTail=11+in[4]*63+exp[7]*5+exp[8]*8+(exp[9]+exp[10])*4;
 if(exp.size()!=expeditionTail+9||exp[expeditionTail]!=Items::BLACK_HOLE_FACTS)return false;
 size_t opAt=7+in[4]+16;
 for(int t=0;t<in[4];t++){opAt+=4;for(int g=0;g<3;g++){if(opAt+8>ops.size()||ops[opAt+7]<0||ops[opAt+7]>24)return false;opAt+=8+ops[opAt+7]*2;}}
 if(opAt!=ops.size())return false;
 frame->own=exp[11+in[3]*63];frame->total=in[5];frame->hud=hud;
 auto prop=[&](int kind,int id,int x,int y,float scale,int owner,float status,float progress){const float p[]={float(kind),float(id),float(x)+.5f,float(y)+.5f,scale,float(owner),status,progress};frame->props.insert(frame->props.end(),p,p+8);};
 for(int i=0;i<2;i++){int at=7+in[4]+i*8;const float p[]={float(ops[at])+.5f,float(ops[at+1])+.5f,float(ops[at+2]),float(ops[at+4]),float(ops[at+5]),float(ops[at+6]),float(in[2]-ops[at+7])};frame->sites.insert(frame->sites.end(),p,p+7);prop(11+i,-1-i,ops[at],ops[at+1],7,ops[at+2],ops[at+5],ops[at+4]/4000.f);}
 int lootAt=11+in[4]*63;
 for(int i=0;i<exp[7];i++){int b=lootAt+i*5;if(exp[b+1]<0||exp[b+1]>Expedition::EVAPORATE_LOOT)return false;
  int hp=Items::PICKUP_HP,eater=-1,active=0,base=11+(i/4)*63,index=i%4;
  if(exp[base+42]==0x4c485031){int packed=exp[base+13+index];hp=packed&2047;eater=((packed>>11)&15)-1;active=(packed>>15)&1;if(exp[base+21+index]!=exp[b]||packed<0||packed>65535||hp>Items::PICKUP_HP||eater>=in[4])return false;}
  if(exp[b+1]!=Expedition::BLACK_HOLE_LOOT)prop(exp[b+1]==2?8:exp[b+1]==Expedition::EVAPORATE_LOOT?6:exp[b+1]<2?exp[b+1]:20+exp[b+1]-3,exp[b],exp[b+2],exp[b+3],exp[b+1]==2?3.f:3.6f,eater,active,hp/float(Items::PICKUP_HP));}
 for(int i=0;i<exp[8];i++){int b=lootAt+exp[7]*5+i*8;if(!exp[b+7])prop(exp[b]%2?13:14,exp[b],exp[b+1],exp[b+2],4,-1,exp[b+5]>in[2]?1:0,exp[b+4]/120.f);}
 std::array<ArmyVfx,MAX_TEAMS> armies{};frame->dots.reserve(in[12]);
 for(int n=0;n<in[12];n++){int at=int(tail)+n*26,team=in[at+2],health=in[at+3]&255,effects=in[at+3]>>8;if(team<0||team>=in[4]||health<1||health>10)return false;uint64_t id=uint32_t(in[at])|(uint64_t(uint32_t(in[at+1]))<<32),hash=id*0x9e3779b97f4a7c15ull;PresentedDot dot;
  dot.r=.44f+float((hash>>48)&255)*(.01f/255);dot.jx=(int((hash>>32)&255)-127)*(.035f/128);dot.jy=(int((hash>>40)&255)-127)*(.035f/128);for(auto& c:dot.color)c=visual::healthLevel(health/float(MAX_HEALTH));
  if(effects&(1<<Items::FREEZE)){dot.color[0]=105/255.f;dot.color[1]=205/255.f;dot.color[2]=1;}
  if(effects&(1<<Items::PHASE)){dot.color[0]=210/255.f;dot.color[1]=170/255.f;dot.color[2]=1;}
  if(effects&(1<<Items::INVINCIBLE)){dot.color[0]=1;dot.color[1]=245/255.f;dot.color[2]=155/255.f;}
  dot.code=(team+(effects&(1<<Items::INVISIBLE)?.144f:.32f))/16.f;
  if(effects&(1<<22))frame->gravityMask|=1<<team;
  for(int i=0;i<=10;i++){int x=in[at+4+i*2],y=in[at+5+i*2];if(x<0||y<0||x>=ARENA_WIDTH*64||y>=ARENA_HEIGHT*64)return false;dot.path[i]={x/64.f,y/64.f,0};}
  frame->dots.push_back(dot);armies[team].add(dot.path[10].x,dot.path[10].y,effects);
 }
 appendArmyVfx(*frame,armies,exp);
 std::lock_guard<std::mutex> lock(presentationMutex);
 if(!presentation||!presentation->remote||presentation->viewer!=in[3]||presentation->seats!=in[4]||(presentation->epoch==in[6]&&presentation->clock>=in[2]))return false;
 presentation=std::move(frame);return true;
}
void pauseVisual(bool p){presentationPaused=p;history.clear();sampledAt=now();previousFrame=0;if(state&&state->garden3D)sampleStep();}
int status(){return ready;}
void diagnostics(double* out){out[0]=ready;out[1]=draws;out[2]=frameCpu;out[3]=frameGap;out[4]=envTime;out[5]=visibleCount;out[6]=0;out[7]=history.size();out[8]=draws?totalCpu/draws:0;out[9]=maxCpu;out[10]=resets;out[11]=3;}
void surface(){heights.clear();ready=1;}
void draw(float,float,float,float,bool){}
void rebuildSurface(){surface();}
}
