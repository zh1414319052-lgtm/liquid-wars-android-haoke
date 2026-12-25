// SPDX-License-Identifier: GPL-3.0-or-later
#include "shoal.hpp"
#include "modes_ext.hpp"
#include "move.hpp"
#include "combat.hpp"
#include "expedition.hpp"
#include <algorithm>
#include <climits>
#include <cmath>
#include <cstring>
#include <numeric>
#include <queue>

namespace {
using Point=Shoal::Pt;
int clip(int x,int a,int b){return std::max(a,std::min(x,b));}
constexpr int dx[8]={1,0,-1,0,1,1,-1,-1},dy[8]={0,1,0,-1,1,-1,1,-1};
Point at(const Dot& d){return {int(d.x),int(d.y)};}
int left(int expiry,int clock){return std::max(0,expiry-clock);}
int metric(int a,int b){a=std::abs(a);b=std::abs(b);return std::max(a,b)+3*std::min(a,b)/8;}
}

bool Shoal::valid(const uint8_t* bytes,int length){
    if(!bytes||length<HEADER||std::memcmp(bytes,"SHL1",4))return false;
    int32_t v[128];std::memcpy(v,bytes,HEADER);
    const int w=v[1],h=v[2];
    // Zero keeps the first 1200 x 720 charts readable.
    const int W=v[116]?v[116]:BASE_W,H=v[117]?v[117]:BASE_H;
    if(W<BASE_W||W>4000||H<BASE_H||H>2400||W%40||H%40||W*H>2800000)return false;
    if(w<1200||w>4000||w%8||h%8||h!=int(int64_t(w)*H/W))return false;
    if(v[118]<0||v[118]>1||(v[118]&&!v[116]))return false;
    if(length!=HEADER+w*h/4+(v[118]?W/8*(H/8):0))return false;
    if(v[3]<1||v[3]>50||v[4]<0||v[4]>9||v[5]<0||v[5]>17||v[6]<0||v[6]>15)return false;
    if(v[7]<7000||v[7]>30000||v[8]<700||v[8]>5000||v[9]<800||v[9]>12500||v[8]+v[9]>=v[7])return false;
    if(v[10]!=Items::EFFECT_MS||v[11]<28||v[11]>154||v[16]<10||v[16]>500)return false;
    for(int k=12;k<16;k++)if(v[k]<-1024||v[k]>1024)return false;
    if(v[17]<1||v[17]>61||v[18]<2||v[18]>6)return false;
    const auto wall=[&](int x,int y){
        if(x<0||y<0||x>=w||y>=h)return true;
        const int i=y*w+x;
        return bool(bytes[HEADER+(i>>3)]&(1<<(i&7)));
    };
    for(int x=0;x<w;x++)if(!wall(x,0)||!wall(x,h-1))return false;
    for(int y=0;y<h;y++)if(!wall(0,y)||!wall(w-1,y))return false;
    if(!v[116]&&(v[20]!=W/2||v[21]!=H/2))return false;
    for(int k=20;k<116;k+=2){
        if(v[k]<2||v[k]>=W-2||v[k+1]<2||v[k+1]>=H-2)return false;
        const int x=(v[k]*w+W/2)/W,y=(v[k+1]*w+W/2)/W;
        if(wall(x,y)!=(k==34))return false;
        // Each formation owns a sufficiently large, completely disjoint inner disc.
        if(k>=36&&k<76){
            for(int u=-27;u<=27;u++)for(int b=-27;b<=27;b++)if(wall(x+u,y+b))return false;
        }
    }
    for(int s=2,k=36;s<=6;s++){
        for(int j=0;j<s;j++,k+=2){
            const Point a{v[k],v[k+1]};
            for(int b=0;b<j;b++)if(dist(a,{v[k-2-2*b],v[k-1-2*b]})<sq(82))return false;
        }
    }
    return true;
}

Shoal::Shoal(const uint8_t* bytes,int total,int difficulty,int setup,int start,bool lab):
    teams(clip(total,2,TEAMS)),level(clip(difficulty,0,3)),seed(setup),seat(clip(start%10,0,teams-1)),practice(lab){
    int32_t v[128];std::memcpy(v,bytes,HEADER);
    survey(v[116]?v[116]:BASE_W,v[117]?v[117]:BASE_H);
    w=v[1];h=v[2];number=v[3];weather=v[5];relic=v[6];period=v[7];
    warn=v[8];life=v[9];span=v[10];radius=v[11];power=v[16];key=v[17];
    // 1,000 liquid particles per seat for three minutes: the charts are three
    // times the area of the first ones. Options remain local to this round.
    constexpr int troop[]={1000,100,200,400,800,1500,2000,3000,4500};
    constexpr int length[]={180,30,60,120,300,600,0};
    amount=troop[clip(start/10%10,0,8)];
    int seconds=length[clip(start/100%10,0,6)];
    limit=practice||!seconds?INT_MAX:seconds*1000;
    startOpts=practice?0:(start/1000);
    features=practice||!(startOpts&1);
    gearEnabled=features;
    normalItems=practice||!(startOpts&2);
    balancedItems=!practice&&normalItems&&((startOpts&4)!=0);
    kingMode=!practice&&((startOpts&8)!=0);
    geneMode=!practice&&((startOpts&16)!=0);
    fogMode=!practice&&((startOpts&32)!=0);
    stormMode=!practice&&((startOpts&64)!=0);
    allyMode=!practice&&teams>=3&&((startOpts&128)!=0);
    spectateMode=!practice&&((startOpts&256)!=0);
    conquestMode=!practice&&((startOpts&512)!=0);
    modesFlags=0;
    if(!normalItems)modesFlags|=ModesExt::FLAG_NO_ITEMS;
    else if(balancedItems)modesFlags|=ModesExt::FLAG_BALANCED_ITEMS;
    if(kingMode)modesFlags|=ModesExt::FLAG_KING;
    if(geneMode)modesFlags|=ModesExt::FLAG_GENE;
    if(fogMode)modesFlags|=ModesExt::FLAG_FOG;
    if(stormMode)modesFlags|=ModesExt::FLAG_TERRAIN_STORM;
    if(!practice)modesFlags|=ModesExt::FLAG_ENDGAME_FAIR;
    // Keep the entire route and all islands even in two-colour matches.
    // Cell density scales deterministically with mass, avoiding both a
    // pinprick default army and saturation on a 27,000-unit board.
    fineWidth=w;
    const int fineHeight=h;
    if(!v[116]){
        int extra=amount>=4000?320:amount>=2700?200:amount>=1800?120:amount>=1300?60:0;
        w=clip(((fineWidth+50)/100)*20+extra,440,960);h=w*3/5;
    }else{
        // Three times the room: a cell keeps the size it has on a first
        // chart, and even 27,000 units still leave most of the water open.
        // Whole steps of W/40 cells keep both sides exact.
        const int step=amount>=4000?24:amount>=2700?21:amount>=1800?19:17;
        w=W/40*step;h=H/40*step;
    }
    std::vector<uint8_t> walls((w*h+7)/8),dig(walls.size());
    const uint8_t* high=bytes+HEADER;
    const uint8_t* local=high+fineWidth*fineHeight/8;
    for(int y=0;y<h;y++)for(int x=0;x<w;x++){
        const int cx=std::min(fineWidth-1,((x*2+(y&1))*fineWidth+w)/(2*w)),cy=std::min(fineHeight-1,(y*fineWidth+w/2)/w);
        const int k=cy*fineWidth+cx,p=y*w+x;
        if((high[k>>3]>>(k&7))&1)walls[p>>3]|=uint8_t(1<<(p&7));
        if((local[k>>3]>>(k&7))&1)dig[p>>3]|=uint8_t(1<<(p&7));
    }
    if(v[118]){
        // Bilinear in whole numbers, so every phone builds the same slopes.
        const uint8_t* tier=local+fineWidth*fineHeight/8;
        relief.resize(w*h);
        for(int y=0;y<h;y++)for(int x=0;x<w;x++){
            const int u=clip((x*W*32/w-128)/1,0,(COLS-1)*256-1),q=clip((y*H*32/h-128)/1,0,(ROWS-1)*256-1);
            const int i=u>>8,j=q>>8,a=u&255,b=q&255;const uint8_t* c=tier+j*COLS+i;
            relief[y*w+x]=uint8_t(((c[0]*(256-a)+c[1]*a)*(256-b)+(c[COLS]*(256-a)+c[COLS+1]*a)*b+32768)>>16);
        }
    }
    Map* map=new Map(w,h,walls.data());
    map->protectCoast(dig.data());
    impactQuarters=4;
    game.reset(new State(seed,map,amount,this,teams));
    state=game.get();
    game->items->enabled=true;game->items->shore=true;
    game->items->yardstick=(w*BASE_W+W/2)/W;
    game->aiDifficulty=level;
    auto pos=[&](int k){return physical({v[k],v[k+1]});};
    for(int i=0;i<3;i++)featuresAt[i].pos=pos(20+i*2);
    game->items->heartX=featuresAt[0].pos.x;game->items->heartY=featuresAt[0].pos.y;
    for(int i=0;i<2;i++){
        trap[i].pos=pos(26+i*2);trap[i].axis={v[12+i*2],v[13+i*2]};
        stash[i].pos=pos(30+i*2);
    }
    for(int t=0;t<teams;t++){
        const int offset=36+teams*(teams-1)-2+2*((t+seat)%teams);
        dock[t].pos=pos(offset);ports[t]=pos(offset+40);
        game->birthX[t]=dock[t].pos.x;game->birthY[t]=dock[t].pos.y;
    }
    deploy();standard();
}

void Shoal::survey(int width,int height){
    W=width;H=height;COLS=W/8;ROWS=H/8;N=COLS*ROWS;
    FW=W*2/5;FH=H*2/5;IMAGE=FW*FH*4;TX=FW/TS;TY=FH/TS;
}

// Climb between two spots, carried on a few cells past both ends so the
// gentle step between neighbours still reads as a slope.
int Shoal::rise(Pt from,Pt to,int reach)const{
    if(relief.empty())return 0;
    const int dx=to.x-from.x,dy=to.y-from.y;
    const int x0=clip(from.x-dx*reach,0,w-1),y0=clip(from.y-dy*reach,0,h-1);
    const int x1=clip(to.x+dx*reach,0,w-1),y1=clip(to.y+dy*reach,0,h-1);
    return int(relief[y1*w+x1])-int(relief[y0*w+x0]);
}

Shoal::~Shoal(){if(state==game.get())state=nullptr;}

uint32_t Shoal::opticalKey(const Dot* d)const {
    uint32_t key=static_cast<uint32_t>(d->visualId-visualOrigin)*2654435769u;
    return key^(key>>16);
}

#include "shoal_circuit.hpp"

int Shoal::random(int n){
    shuffle^=shuffle<<13;shuffle^=shuffle>>17;shuffle^=shuffle<<5;
    return static_cast<int>((uint64_t(shuffle)*uint32_t(n))>>32);
}

void Shoal::deploy(){
    // Interleave teams on the same particle clock. Rotating the starting seat
    // cannot give a side more initial bodies, shields or earlier commands.
    std::array<std::vector<Dot*>,TEAMS> birth;
    for(int t=0;t<teams;t++){
        const Pt p=dock[t].pos;
        std::vector<std::pair<int,int>> room;
        const int spread=amount>1500?86:48;
        for(int y=-spread;y<=spread;y++)for(int x=-spread;x<=spread;x++){
            const Pt spot{p.x+x,p.y+y};
            if(!safe(spot)||game->field[spot.x][spot.y])continue;
            const int u=amount<400?2:5;
            const int rank=std::min({sq(x-u)+sq(y+u/2),sq(x+u)+sq(y-u/3),sq(x)+sq(y-u)});
            room.emplace_back(rank*13+game->aiRandom->next()%(amount<400?122:537),spot.y*w+spot.x);
        }
        const int n=std::min(amount,int(room.size()));
        std::partial_sort(room.begin(),room.begin()+n,room.end());
        for(int k=0;k<n;k++){
            const int a=room[k].second;
            auto* d=new Dot(a%w,a/w,t);
            if(t==0&&k==0)visualOrigin=d->visualId-1;
            d->fjordLane=int8_t(((k*37+17*t)%55)-27);
            d->expeditionSpeed=uint16_t(19*k%100);
            game->field[d->x][d->y]=d;birth[t].push_back(d);
        }
        game->players[t].score=n;
    }
    game->dots.reserve(teams*amount+3500);
    for(int i=0;i<amount;i++)for(int k=0;k<teams;k++){
        const int t=(i+k)%teams;
        if(i<int(birth[t].size()))game->dots.push_back(birth[t][i]);
    }
    game->items->capture(*game);
}

void Shoal::setupAlliances(){
    for(int t=0;t<MAX_TEAMS;t++)game->alliances[t]=t;
    if(!allyMode||teams<3)return;
    if(teams==3){game->alliances[0]=0;game->alliances[1]=0;game->alliances[2]=1;}
    else if(teams==4){game->alliances[0]=0;game->alliances[1]=0;game->alliances[2]=1;game->alliances[3]=1;}
    else if(teams==5){game->alliances[0]=0;game->alliances[1]=0;game->alliances[2]=1;game->alliances[3]=1;game->alliances[4]=2;}
    else {game->alliances[0]=0;game->alliances[1]=0;game->alliances[2]=1;game->alliances[3]=1;game->alliances[4]=2;game->alliances[5]=2;}
}

void Shoal::standard(){
    auto& items=*game->items;
    shuffle=uint32_t(seed)*747796405u+uint32_t(1131+number*79+items.epoch*359);
    if(!shuffle)shuffle=1237;
    era=items.epoch;clock=0;
    setupAlliances();
    strongholds={};conquestPoints={};
    game->me=viewerSeat;
    if(game->modes){
        // A rewind restores the army, not the choice of gene. Items has
        // already kept it; do not deal a fresh hand on top of that.
        game->modes->humanSeats=network?unsigned(playerMask):0u;
        if(items.epoch>0&&game->modes->flags==modesFlags)game->modes->onRewind(*game);
        else game->modes->configure(*game,modesFlags);
    }
    items.nextWave=normalItems?1190+int(items.bounded(820)):INT_MAX;
    items.rewindAfter=std::min(46000,limit/3);
    items.wave=0;lastWave=0;appeared=0;
    winner=RUNNING;leader=-1;finishType=0;
    oldEvent=items.last.serial;
    if(items.epoch>0)++rewinds;
    spatter={};sprays={};events.clear();plumes.clear();lost={};drawn=-1;erosion=0;residue.clear();silt.clear();
    gridTime=0;
    for(auto& site:featuresAt){auto p=site.pos;site=Site{};site.pos=p;}
    for(auto& site:dock){auto p=site.pos;site=Site{};site.pos=p;}
    for(auto& site:stash){auto p=site.pos;site=Site{};site.pos=p;}
    for(auto& a:trap){auto p=a.pos,d=a.axis;a=Rift{};a.pos=p;a.axis=d;}
    for(int t=0;t<teams;t++){
        const bool autopilot=(spectateMode&&!network)||!(playerMask&(1<<t))||army[t].pilot;
        army[t]=Fleet{};auto& a=army[t];a.pilot=autopilot;
        a.start=a.center=dock[t].pos;a.peak=count(t);
        a.think=520+random(530)+t*15;
        a.plan=(random(4)+t)%4;
        a.ambition=1+random(3);a.tool=practice?2:0;
        a.favorite=t%2;
        actionTime[t]=0;
    }
    chartLanes();
    for(int t=0;t<teams;t++)aim(t,0,dock[t].pos);
    measure();hazards();supplies();
    if(era)announce(RESET,-1,featuresAt[0].pos,Items::RESET,-1,era);
    active.clear();arcs.clear();emitted=0;longest=0;cascadeHits=0;
    nextCharge={};sparkTag=0;
    for(auto* d:game->dots){d->relayTag=0;d->lastRelay=-2000;d->hexMove=-1000;}

}

int Shoal::cell(Pt p)const{
    return clip(p.x*COLS/w,0,COLS-1)+clip(p.y*ROWS/h,0,ROWS-1)*COLS;
}
Shoal::Pt Shoal::node(int i)const{
    return {((i%COLS)*2+1)*w/(COLS*2),((i/COLS)*2+1)*h/(ROWS*2)};
}
void Shoal::chartLanes(){
    const auto wall=[&](int u,int v){return game->map->isWall(u,v);};
    edges.assign(N,0);margin.assign(N,0);coast.assign(N,-1);
    streams.clear();
    for(int i=0;i<N;i++){
        const Pt p=node(i);
        if(wall(p.x,p.y))continue;
        for(int k=0;k<8;k++){
            const int u=i%COLS+dx[k],v=i/COLS+dy[k];
            if(u<0||v<0||u>=COLS||v>=ROWS)continue;
            const Pt q=node(u+v*COLS);
            if(wall(q.x,q.y)||wall((p.x+q.x)/2,(p.y+q.y)/2))continue;
            if(k>3&&(wall(p.x,q.y)||wall(q.x,p.y)))continue;
            edges[i]|=uint8_t(1<<k);
        }
        if(!edges[i])continue;
        for(int gap:{5,10,17})for(int k=0;k<8;k++){
            if(wall(p.x+dx[k]*size(gap),p.y+dy[k]*size(gap))){margin[i]+=3;break;}
        }
    }
    // Flood from the central goal. Isolated sub-cell shelves never become
    // destinations that the selected team cannot actually reach.
    std::vector<int> q;
    int root=cell(featuresAt[0].pos);
    if(!edges[root]){
        for(int j=0;j<N;j++)if(edges[j]){root=j;break;}
    }
    q.reserve(N);q.push_back(root);coast[root]=root;
    for(size_t k=0;k<q.size();k++){
        int i=q[k];
        for(int d=0;d<8;d++)if(edges[i]&(1<<d)){
            const int j=i+dx[d]+dy[d]*COLS;
            if(coast[j]<0){coast[j]=j;q.push_back(j);}
        }
    }
    for(size_t k=0;k<q.size();k++){
        int i=q[k];
        for(int d=0;d<8;d++){
            const int u=i%COLS+dx[d],v=i/COLS+dy[d];
            if(u<0||v<0||u>=COLS||v>=ROWS)continue;
            const int j=u+v*COLS;
            if(coast[j]<0){coast[j]=coast[i];q.push_back(j);}
        }
    }
    revision=game->map->revision();gridTime=clock;
    for(int t=0;t<teams;t++){
        for(int k=0;k<army[t].groups;k++){
            auto& g=army[t].unit[k];
            if(g.water){g.water.reset();aim(t,k,g.wish,g.watch,g.follow,true);}
        }
        for(int fi=0;fi<MAX_FINGERS;fi++){
            auto& lf=army[t].fingers[fi];
            if(lf.active){
                const int end=coast[cell(lf.wish)];
                lf.goal=safe(lf.wish)&&dist(node(end),lf.wish)<sq(size(19))?lf.wish:node(end);
                lf.water=stream(end);
            }
        }
    }
}

std::shared_ptr<Shoal::Stream> Shoal::stream(int goal){
    for(auto it=streams.begin();it!=streams.end();++it)if((*it)->target==goal){
        auto data=*it;streams.erase(it);streams.push_front(data);return data;
    }
    auto m=std::make_shared<Stream>();
    m->target=goal;
    std::vector<int>& cost=m->cost;
    auto& parent=m->prev;
    cost.assign(N,INT_MAX);parent.assign(N,-1);m->path.assign(N,-1);
    int hop[8];for(int d=0;d<8;d++)hop[d]=dx[d]+dy[d]*COLS;
    // Integer Dial queue. With edge costs in [10,23], 32 buckets suffice.
    auto& bins=buckets;
    int waiting=1;
    bins[0].push_back(goal);cost[goal]=0;parent[goal]=goal;
    for(int visit=0;waiting;visit++){
        auto& bin=bins[visit%32];
        // Edges cost at least 10, so this bucket never grows while it is read.
        for(int i:bin){
            --waiting;
            if(cost[i]!=visit)continue;
            for(unsigned way=edges[i];way;way&=way-1){
                const int d=__builtin_ctz(way),j=i+hop[d];
                const int value=visit+(d<4?10:14)+margin[j];
                if(value>=cost[j])continue;
                cost[j]=value;parent[j]=i;bins[value%32].push_back(j);++waiting;
            }
        }
        bin.clear();
    }
    streams.push_front(m);if(streams.size()>36)streams.pop_back();
    return m;
}

// The straight run ahead of one cell. Worked out on the first visit: a school
// crosses a small part of a wide chart. It reads the walls as built, never a
// dug tunnel, so every phone gets the same answer whenever it asks.
int Shoal::ahead(Stream& m,int i)const{
    const auto open=[&](int x,int y){return !game->map->builtWall(x,y);};
    int& kept=m.path[i];
    if(kept>=0)return kept;
    int j=coast[i];auto a=node(j);
    for(int step=0;step<6&&j!=m.target;step++){
        int k=m.prev[j];
        if(k<0)break;
        if(step>0){
            Pt b=node(k);
            if(!open((a.x+b.x)/2,(a.y+b.y)/2)||
               !open((a.x+2*b.x)/3,(a.y+2*b.y)/3)||
               !open((a.x*2+b.x)/3,(a.y*2+b.y)/3))break;
        }
        j=k;
    }
    return kept=j;
}

void Shoal::aim(int t,int k,Pt p,int track,int follow,bool keepPlan){
    auto& a=army[t];auto& g=a.unit[k];
    p.x=clip(p.x,1,w-2);p.y=clip(p.y,1,h-2);
    const int end=coast[cell(p)];
    g.wish=p;g.goal=safe(p)&&dist(node(end),p)<sq(size(19))?p:node(end);
    g.watch=track;g.follow=follow;g.defending=false;
    if(!keepPlan){g.fortified=false;g.waypoints.clear();}
    if(!g.water||g.water->target!=end)g.water=stream(end);
}

void Shoal::divide(int t,int k,int ratio){
    auto& a=army[t];
    const int old=a.groups;
    a.groups=clip(k,1,WINGS);
    for(int j=0;j<WINGS;j++){a.unit[j].fortified=false;a.unit[j].waypoints.clear();}
    for(int j=old;j<a.groups;j++)a.unit[j]=a.unit[0];
    int chosen=0;
    for(auto d:game->dots)if(d->team==t){
        if(a.groups==2)d->squad=uint8_t((chosen*7)%10<clip(ratio,2,8)?0:1);
        else d->squad=uint8_t(chosen%a.groups);
        ++chosen;
    }
}

bool Shoal::isFortified(const Dot& d)const{
    const auto& a=army[d.team];
    const auto& g=a.unit[d.squad<a.groups?d.squad:0];
    return g.fortified&&g.fortRadius>0&&dist(at(d),g.fortCenter)<=sq(g.fortRadius);
}

void Shoal::clearLiveFingers(int t){
    auto& a=army[t];
    if(!a.fingerMask&&!a.lastFingerMask)return;
    for(auto& lf:a.fingers)lf=LiveFinger{};
    a.fingerMask=a.fingerCount=a.lastFingerMask=a.lastFingerCount=0;
    for(auto* d:game->dots)if(d->team==t)d->fingerSlot=-1;
}

void Shoal::rebalanceLiveFingers(int t,const int (&slots)[MAX_FINGERS],int k){
    std::vector<Dot*> teamDots;
    teamDots.reserve(size_t(std::max(1,count(t))));
    for(Dot* d:game->dots)if(d->team==t)teamDots.push_back(d);
    const int n=int(teamDots.size());
    if(n==0||k<=0)return;
    if(n<=k){
        for(int i=0;i<n;i++)teamDots[size_t(i)]->fingerSlot=int8_t(slots[i%k]);
        return;
    }
    const auto& a=army[t];
    float tx[MAX_FINGERS],ty[MAX_FINGERS];
    int quota[MAX_FINGERS]={};
    for(int j=0;j<k;j++){
        tx[j]=float(a.fingers[slots[j]].goal.x);
        ty[j]=float(a.fingers[slots[j]].goal.y);
        quota[j]=n/k+(j<(n%k)?1:0);
    }
    float minX=1e9f,maxX=-1e9f,minY=1e9f,maxY=-1e9f;
    std::vector<float> dists(size_t(n)*size_t(k));
    for(int i=0;i<n;i++){
        const float dx0=float(teamDots[size_t(i)]->x),dy0=float(teamDots[size_t(i)]->y);
        if(dx0<minX)minX=dx0;if(dx0>maxX)maxX=dx0;
        if(dy0<minY)minY=dy0;if(dy0>maxY)maxY=dy0;
        for(int j=0;j<k;j++){
            const float ddx=tx[j]-dx0,ddy=ty[j]-dy0;
            dists[size_t(i)*size_t(k)+size_t(j)]=std::sqrt(ddx*ddx+ddy*ddy);
        }
    }
    const float span=std::max(28.0f,std::hypot(maxX-minX,maxY-minY));
    float bias[MAX_FINGERS]={};
    int cnt[MAX_FINGERS]={};
    std::vector<int> assign(size_t(n),0);
    // 8-pass capacity-constrained Power Diagram: spatially clean, non-crossing equal sectors for up to 10 fingers.
    float step=span*0.48f;
    for(int iter=0;iter<8;iter++){
        for(int j=0;j<k;j++)cnt[j]=0;
        for(int i=0;i<n;i++){
            const size_t base=size_t(i)*size_t(k);
            int bestJ=0;float bestVal=dists[base]+bias[0];
            for(int j=1;j<k;j++){
                const float val=dists[base+size_t(j)]+bias[j];
                if(val<bestVal){bestVal=val;bestJ=j;}
            }
            assign[size_t(i)]=bestJ;cnt[bestJ]++;
        }
        bool balanced=true;
        for(int j=0;j<k;j++){
            const int diff=cnt[j]-quota[j];
            if(std::abs(diff)>1)balanced=false;
            bias[j]+=step*(float(diff)/float(std::max(1,quota[j])));
        }
        if(balanced)break;
        step*=0.68f;
    }
    // Exact quota clamp: move lowest-penalty border drops from overfilled to underfilled fingers.
    std::vector<std::pair<float,int>> candidates;
    candidates.reserve(size_t(n));
    for(int pass=0;pass<k*2;pass++){
        int over=-1,under=-1;
        for(int j=0;j<k;j++){
            if(cnt[j]>quota[j]&&(over<0||cnt[j]-quota[j]>cnt[over]-quota[over]))over=j;
            if(cnt[j]<quota[j]&&(under<0||quota[j]-cnt[j]>quota[under]-cnt[under]))under=j;
        }
        if(over<0||under<0)break;
        candidates.clear();
        for(int i=0;i<n;i++){
            if(assign[size_t(i)]!=over)continue;
            const size_t base=size_t(i)*size_t(k);
            const float delta=(dists[base+size_t(under)]+bias[under])-(dists[base+size_t(over)]+bias[over]);
            candidates.emplace_back(delta,i);
        }
        const int need=std::min(cnt[over]-quota[over],quota[under]-cnt[under]);
        if(need<=0||candidates.empty())break;
        const int take=std::min(need,int(candidates.size()));
        if(take<int(candidates.size())){
            std::nth_element(candidates.begin(),candidates.begin()+take,candidates.end(),
                [](const std::pair<float,int>& lhs,const std::pair<float,int>& rhs){
                    return lhs.first!=rhs.first?lhs.first<rhs.first:lhs.second<rhs.second;
                });
        }
        for(int m=0;m<take;m++)assign[size_t(candidates[size_t(m)].second)]=under;
        cnt[over]-=take;cnt[under]+=take;
    }
    for(int i=0;i<n;i++)teamDots[size_t(i)]->fingerSlot=int8_t(slots[assign[size_t(i)]]);
}

void Shoal::syncLiveFingers(){
    for(int t=0;t<teams;t++){
        auto& a=army[t];
        if(count(t)<=0){
            if(a.fingerMask||a.lastFingerMask)clearLiveFingers(t);
            continue;
        }
        if(a.fingerCount<2){
            if(a.lastFingerCount>=2){
                for(Dot* d:game->dots)if(d->team==t)d->fingerSlot=-1;
            }
            a.lastFingerMask=a.fingerMask;
            a.lastFingerCount=a.fingerCount;
            continue;
        }
        int slots[MAX_FINGERS]={};int k=0;
        for(int fi=0;fi<MAX_FINGERS;fi++){
            if(a.fingerMask&(1<<fi))slots[k++]=fi;
        }
        bool need=(a.fingerMask!=a.lastFingerMask)||(k!=a.lastFingerCount);
        if(!need&&steps-a.lastFingerRebalance>=10){
            for(int j=0;j<k;j++){
                const int sl=slots[j];
                if(std::abs(a.fingers[sl].goal.x-a.lastFingerGoal[sl].x)+std::abs(a.fingers[sl].goal.y-a.lastFingerGoal[sl].y)>=size(95)){
                    need=true;break;
                }
            }
        }
        int slotCounts[MAX_FINGERS]={};
        int unassigned=0,totalTeam=0;
        if(!need){
            for(Dot* d:game->dots){
                if(d->team!=t)continue;
                totalTeam++;
                if(d->fingerSlot>=0&&d->fingerSlot<MAX_FINGERS&&(a.fingerMask&(1<<d->fingerSlot)))slotCounts[d->fingerSlot]++;
                else unassigned++;
            }
            if(unassigned*8>std::max(1,totalTeam))need=true;
        }
        if(need){
            rebalanceLiveFingers(t,slots,k);
            a.lastFingerMask=a.fingerMask;
            a.lastFingerCount=k;
            a.lastFingerRebalance=steps;
            for(int fi=0;fi<MAX_FINGERS;fi++)a.lastFingerGoal[fi]=a.fingers[fi].goal;
        }else if(unassigned>0){
            for(Dot* d:game->dots){
                if(d->team!=t)continue;
                if(d->fingerSlot>=0&&d->fingerSlot<MAX_FINGERS&&(a.fingerMask&(1<<d->fingerSlot)))continue;
                int least=slots[0];
                for(int j=1;j<k;j++)if(slotCounts[slots[j]]<slotCounts[least])least=slots[j];
                d->fingerSlot=int8_t(least);
                slotCounts[least]++;
            }
        }
    }
}

void Shoal::applyFormation(int t,int preset){
    clearLiveFingers(t);
    auto& a=army[t];
    if(preset==0){
        divide(t,1,5);
        aim(t,0,a.center);
        return;
    }
    if(preset==3){
        for(int j=0;j<a.groups;j++){
            auto& g=a.unit[j];
            if(!g.size)continue;
            g.waypoints.clear();
            g.fortified=true;
            g.fortCenter=g.center;
            g.fortRadius=size(58);
            aim(t,j,g.center,-1,-1,true);
        }
        return;
    }
    Pt foe=featuresAt[0].pos;
    int bestGap=INT_MAX;
    for(int m=0;m<teams;m++){
        if(game->allied(t,m)||!count(m)||hidden(t,m))continue;
        int d=dist(a.center,army[m].center);
        if(d<bestGap){bestGap=d;foe=army[m].center;}
    }
    int u=foe.x-a.center.x,v=foe.y-a.center.y;
    if(!u&&!v)u=1;
    const int len=std::max(1,metric(u,v));
    if(preset==1){
        divide(t,2,5);
        const int spread=size(70);
        Pt leftWing{clip(foe.x-v*spread/len,1,w-2),clip(foe.y+u*spread/len,1,h-2)};
        Pt rightWing{clip(foe.x+v*spread/len,1,w-2),clip(foe.y-u*spread/len,1,h-2)};
        aim(t,0,leftWing);aim(t,1,rightWing);
    }else if(preset==2){
        divide(t,3,5);
        const int spread=size(94);
        Pt leftWing{clip(foe.x-v*spread/len,1,w-2),clip(foe.y+u*spread/len,1,h-2)};
        Pt rightWing{clip(foe.x+v*spread/len,1,w-2),clip(foe.y-u*spread/len,1,h-2)};
        aim(t,0,foe);aim(t,1,leftWing);aim(t,2,rightWing);
    }
}

void Shoal::stepWaypoints(){
    for(int t=0;t<teams;t++){
        auto& a=army[t];if(!count(t))continue;
        for(int k=0;k<a.groups;k++){
            auto& g=a.unit[k];
            if(g.waypoints.empty())continue;
            if(near(g.center,g.goal,32)||(g.bodies>0&&near(g.cameraAnchor,g.goal,26))){
                Pt next=g.waypoints.front();
                g.waypoints.pop_front();
                aim(t,k,next,-1,-1,true);
            }
        }
    }
}

void Shoal::stepConquest(){
    const int r=size(52),r2=sq(r);
    for(int i=0;i<3;i++){
        auto& sh=strongholds[i];
        const Pt c=featuresAt[i].pos;
        std::array<int,TEAMS> here{};
        const int x0=std::max(0,c.x-r),x1=std::min(w-1,c.x+r);
        const int y0=std::max(0,c.y-r),y1=std::min(h-1,c.y+r);
        for(int x=x0;x<=x1;x++)for(int y=y0;y<=y1;y++){
            if(sq(x-c.x)+sq(y-c.y)>r2)continue;
            const Dot* d=game->field[x][y];
            if(d&&d->team<teams)here[d->team]++;
        }
        // Allies capture, hold and contest a site as one force. Without
        // alliances every side is a single colour, exactly as before.
        std::array<int,TEAMS> force{};
        for(int t=0;t<teams;t++)for(int u=0;u<teams;u++)if(game->allied(t,u))force[t]+=here[u];
        int topTeam=-1,topVal=0,secondVal=0;
        for(int t=0;t<teams;t++){
            if(!here[t])continue;
            if(topTeam<0||force[t]>force[topTeam]||(force[t]==force[topTeam]&&here[t]>here[topTeam]))topTeam=t;
        }
        if(topTeam>=0){
            topVal=force[topTeam];
            for(int t=0;t<teams;t++)if(here[t]&&!game->allied(topTeam,t))secondVal=std::max(secondVal,force[t]);
        }
        if(topTeam>=0&&topVal>=8&&topVal>secondVal){
            if(sh.owner>=0&&game->allied(sh.owner,topTeam)){
                sh.progress=std::min(100,sh.progress+5);
                sh.capturer=sh.owner;
            }else if(sh.owner<0&&(sh.capturer<0||game->allied(sh.capturer,topTeam))){
                sh.capturer=topTeam;
                sh.progress=std::min(100,sh.progress+6);
                if(sh.progress>=100){
                    sh.owner=topTeam;sh.lastTickMs=clock;sh.lastReinforceMs=clock;
                    announce(TAKE,topTeam,c,-1,i,100);
                }
            }else{
                sh.progress=std::max(0,sh.progress-7);
                if(sh.progress==0){sh.owner=-1;sh.capturer=topTeam;sh.progress=6;}
            }
        }
        if(sh.owner>=0&&count(sh.owner)>0){
            if(clock-sh.lastTickMs>=1000){
                sh.lastTickMs=clock;
                conquestPoints[sh.owner]++;
            }
            if(clock-sh.lastReinforceMs>=3500){
                sh.lastReinforceMs=clock;
                if(count(sh.owner)<amount*2)game->items->grow(*game,sh.owner,6);
            }
        }else if(sh.owner>=0&&count(sh.owner)==0){
            sh.owner=-1;sh.capturer=-1;sh.progress=0;
        }
    }
}

// Permanent alliances only. A few seconds of truce never shares a victory.
bool Shoal::sameSide(int a,int b)const{
    return a==b||(allyMode&&game->alliances[a]==game->alliances[b]);
}

bool Shoal::fogged(int viewer,Pt spot)const{
    return fogMode&&!openView()&&game->modes&&!game->modes->isVisibleTo(*game,viewer,spot.x,spot.y);
}

bool Shoal::hidden(int viewer,int t)const{
    if(viewer==t||viewer<0||viewer>=teams||t<0||t>=teams||game->allied(viewer,t))return false;
    if(game->items->protectedBy(*game,viewer,Items::REVEAL)||army[viewer].lens>clock)return false;
    if(game->items->concealedFrom(*game,viewer,t))return true;
    return army[t].conceal>clock&&army[t].damage<=clock;
}

int Shoal::within(const Dot& d)const{
    const int r=size(radius);
    for(int j=0;j<2;j++){
        const Rift& z=trap[j];
        if(z.phase!=2&&z.powered<=clock)continue;
        const int u=int(d.x)-z.pos.x,v=int(d.y)-z.pos.y;
        if(std::abs(u)<=r&&std::abs(v)<=r&&sq(u)+sq(v)<sq(r))return j;
    }
    return -1;
}

int Shoal::speed(Dot& d)const{
    const auto& a=army[d.team];
    if(!game->items->moves(*game,d))return 0;
    if(d.relayTag&&clock-d.lastRelay<56)return 0;
    // Six-way openings have a little more momentum and spread. Every side
    // uses the identical movement model, including the player on Expert.
    int rate=clock<2600?92:107;
    // Stretch the moving sheet into streamlines. Alternating fast and slow
    // batches give it a long tail round a bend; the assignment changes twice
    // a second so the same drops never become permanent stragglers.
    const bool liveMulti=a.fingerCount>=2&&d.fingerSlot>=0&&d.fingerSlot<MAX_FINGERS&&a.fingers[d.fingerSlot].active;
    const auto& school=a.unit[d.squad<a.groups?d.squad:0];
    const Pt targetGoal=liveMulti?a.fingers[d.fingerSlot].goal:school.goal;
    if(!near(at(d),targetGoal,36)){
        const int lane=d.fjordLane+27;
        const int phase=(steps/64+lane*5)%12;
        const int offset=phase<6?phase:11-phase;
        rate+=offset*7-17;
        if(steps>190&&std::abs(d.fjordLane)>19)rate-=5;
        if(!liveMulti&&dist(at(d),school.center)>sq(size(112)))rate+=11;
    }
    if(a.surge>clock)rate+=41;
    if(game->items->pulling(d.team)&&clock-game->items->holeStart>Items::BLACK_HOLE_WARNING_MS){
        const int range=metric(int(d.x)-game->items->holeX,int(d.y)-game->items->holeY)*W/w;
        rate=rate*clip(range*5/11,4,79)/100;
    }
    if(d.windedUntil>clock)rate=rate*58/100;
    const int j=within(d);
    if(j>=0){
        const Rift& z=trap[j];
        const bool own=z.powered>clock&&z.source==d.team;
        const bool diverted=z.powered>clock&&relic!=REVERSE&&relic!=PULL&&relic!=BOUNCE&&relic!=GUARD;
        if(own){
            if(relic==SPRINT||relic==LIFT||relic==QUICKEN||relic==BRIDGE||relic==DRUM)rate+=70;
            else if(relic==GUARD||relic==WARDEN)rate+=23;
        }else if(z.powered>clock&&(relic==SNARE||relic==WARDEN||relic==DRUM)){
            rate=rate*(relic==SNARE?31:56)/100;
        }else if(!diverted&&a.immunity<=clock&&z.phase==2){
            switch(weather){
            case WIND:case WAVE:rate+=12;break;
            case MUD:rate=rate*(100-clip(power/4,28,77))/100;break;
            case BURST:case SPRING:rate+=61;break;
            case GLASS:rate+=key==2?22:40;break;
            case SLIDE:rate+=40;break;
            case SINK:rate=rate*72/100;break;
            case ROOTS:rate=(z.age%1150)<430?0:rate*47/100;break;
            case CHARGE:rate=(z.age%1280)<360?0:rate*69/100;break;
            case ROCK:case RAIL:rate=rate*66/100;break;
            case SURF:rate=rate*(z.age%1710<880?48:136)/100;break;
            default:break;
            }
        }
    }
    // Apply staged Freeze speed (0.8s warning 75%, solid 0%, chill 42%), ModesExt modifiers, and Draw-Guard dampening.
    const int fp=game->items->freezeSpeedPercent(d.team);
    if(fp!=100)rate=rate*fp/100;
    if(game->modes&&(modesFlags&(ModesExt::FLAG_KING|ModesExt::FLAG_TERRAIN_STORM|ModesExt::FLAG_GENE))!=0){
        rate=rate*game->modes->speedPercent(*game,d,0)/100;
    }
    if(isFortified(d))rate=rate*70/100;
    // Going up a ramp is slow, coming down is quick. The last step taken is
    // stored back to front, half a cell at a time across the row.
    if(!relief.empty()&&(d.hexEast||d.hexSouth)){
        const Pt here=at(d);
        const int up=rise({here.x+(d.hexEast>0?1:d.hexEast<0?-1:0),here.y+d.hexSouth},here,1);
        if(up>=2)rate=rate*74/100;
        else if(up<=-2)rate=rate*118/100;
    }
    // A base cell covers more ground than a point on the contour raster.
    // Fractional movement credit stays with this unit, even on slowdown.
    d.expeditionSpeed+=uint16_t((rate*game->items->stride(w)+810)/1620);
    int moves=d.expeditionSpeed/100;d.expeditionSpeed%=100;
    return moves;
}
void Shoal::bend(const Dot& d,Pt& p,int j)const{
    const Rift& z=trap[j];
    const Fleet& a=army[d.team];
    if(a.immunity>clock)return;
    const bool changed=z.powered>clock;
    const bool own=changed&&z.source==d.team;
    int u=int(d.x)-z.pos.x,v=int(d.y)-z.pos.y;
    if(own)return;
    const int r=size(radius);
    int length=std::max(1,metric(u,v)),i=0,k=0;
    auto rad=[&](int percent){i=u*percent/length;k=v*percent/length;};
    auto across=[&](int percent){i=z.axis.x*percent/1024;k=z.axis.y*percent/1024;};
    if(changed&&relic!=GUARD){
        switch(relic){
        case PULL:rad(-power);break;
        case BOUNCE:rad(power+46);break;
        case REVERSE:
            if(weather==SWIRL){i=(v*power+u*148)/length;k=(-u*power+v*148)/length;}
            else if(weather==SINK||weather==BURST||weather==WAVE)rad(weather==SINK?power:-power);
            else across(-power);
            break;
        case SPRAY:across(power*2/3);break;
        default:return;
        }
    }else{
        switch(weather){
        case WIND:across(power+std::min(50,z.inside/23));break;
        case BURST:if(z.age%1410<735)rad(power);break;
        case SINK:rad(-power);break;
        case SWIRL:i=(-v*power-u*72)/length;k=(u*power-v*72)/length;break;
        case GLASS:
            if(key==2){
                // Surface opens lengthwise: both banks peel apart normal to
                // the marked bridge. The middle rank follows its own lane.
                const int elbow=v*z.axis.x-u*z.axis.y;
                const int dir=elbow<0?-1:elbow>0?1:(d.fjordLane>=0?1:-1);
                const int push=dir*(z.age<910?power*5/4:power);
                i=-(z.axis.y*push)/1024;k=z.axis.x*push/1024;
                break;
            }
            [[fallthrough]];
        case SLIDE:across(((d.inertiaX*z.axis.x+d.inertiaY*z.axis.y)<0?-1:1)*power);break;
        case WAVE:if(std::abs(length-r*(z.age%1710)/1710)<r/3)rad(power+60);break;
        case SPRING:across(power);break;
        case SCORCH:if(z.age%1380<620)rad(power*3/4);break;
        case SURF:across((z.age%1710<880?power:-power)*3/4);break;
        case ROCK:case RAIL:case CHARGE:{
            int front=(z.age%1650)*2*r/1650-r;
            int here=(u*z.axis.x+v*z.axis.y)/1024;
            if(std::abs(here-front)<r/3)across(power+97);
            break;
        }
        case FLARE:{
            const int cycle=z.age/1050;
            const int off=(cycle%3-1)*r/3;
            u-=off;v-=(j?off:-off);
            if(u*u+v*v<sq(r*5/8)&&z.age%1050>211)rad(power+36);
            break;
        }
        default:return;
        }
    }
    if(i==0&&k==0)return;
    int vx=p.x-int(d.x),vy=p.y-int(d.y),gain=std::max(1,metric(vx,vy));
    p={int(d.x)+vx*100/gain+i,int(d.y)+vy*100/gain+k};
}

void Shoal::guide(const Dot& d,int& x,int& y)const{
    auto& a=army[d.team];
    const Pt now=at(d);
    const int i=cell(now);
    const std::shared_ptr<Stream>* waterPtr=nullptr;
    Pt destGoal{};
    bool defending=false;
    Pt guardPt{};
    if(a.fingerCount>=2&&d.fingerSlot>=0&&d.fingerSlot<MAX_FINGERS&&a.fingers[d.fingerSlot].active&&a.fingers[d.fingerSlot].water){
        const auto& lf=a.fingers[d.fingerSlot];
        waterPtr=&lf.water;
        destGoal=lf.goal;
    }else{
        auto& g=a.unit[d.squad<a.groups?d.squad:0];
        if(!g.water){x=y=-1;return;}
        waterPtr=&g.water;
        destGoal=g.goal;
        defending=g.defending;
        guardPt=g.guard;
    }
    const auto& waterRef=*waterPtr;
    const int steer=ahead(*waterRef,i);
    Pt p=steer==waterRef->target?destGoal:node(steer);
    const auto& items=*game->items;
    const bool tunnel=items.active(d.team,Items::QUARRY)&&!items.opposed(*game,d.team,Items::ROCKSEAL);
    if(defending&&near(now,destGoal,66))p=guardPt;
    else if((items.active(d.team,Items::PHASE)||tunnel)&&!near(now,destGoal,16)){
        const int ux=destGoal.x-d.x,vy=destGoal.y-d.y;
        const int span=std::max(1,metric(ux,vy));
        // A phase path crosses thin interior spurs. Point straight at any
        // tunnel face within reach; an unbreakable rim is never a shortcut.
        bool shortcut=tunnel||span<=size(200);
        if(!shortcut){
            for(int k=1;k<6;k++){
                const int step=size(k*22);
                if(game->map->isWall(d.x+ux*step/span,d.y+vy*step/span)){shortcut=true;break;}
            }
        }
        if(shortcut&&game->map->phaseAllowed(d.x+ux*size(8)/span,d.y+vy*size(8)/span))p=destGoal;
    }else if(steer!=waterRef->target&&dist(now,destGoal)>sq(size(49))){
        int u=p.x-d.x,v=p.y-d.y,n=std::max(1,metric(u,v));
        int shift=int(d.fjordLane)*(margin[i]?12:24)/64;
        const Pt side{p.x-v*shift/n,p.y+u*shift/n};
        if(safe(side)&&safe({(int(d.x)+side.x)/2,(int(d.y)+side.y)/2}))p=side;
    }
    int j=within(d);if(j>=0)bend(d,p,j);
    x=clip(p.x,0,w-1);y=clip(p.y,0,h-1);
}

bool Shoal::recoverPhasing(int t){
    // Expiring phase: search only around the stranded units, then use
    // the closest mapped coast. Fall back to the stock exhaustive path
    // only if the entire neighbourhood is occupied.
    auto& s=*game;
    for(auto* d:s.dots)if(d->team==t&&!safe(at(*d))){
        auto place=[&](Pt p){
            if(!safe(p)||s.field[p.x][p.y]||s.items->blockedByPickup(p.x,p.y))return false;
            s.field[d->x][d->y]=nullptr;d->x=p.x;d->y=p.y;s.field[p.x][p.y]=d;return true;
        };
        const Pt p=node(coast[cell(at(*d))]);
        bool done=false;
        int stride=std::max(1,metric(p.x-int(d->x),p.y-int(d->y)));
        for(int a=1;a<=stride&&!done;a++){
            const Pt q{d->x+(p.x-d->x)*a/stride,d->y+(p.y-d->y)*a/stride};
            done=place(q);
        }
        for(int r=1;r<=76&&!done;r++){
            for(int j=-r;j<r&&!done;j++){
                done=place({p.x+j,p.y-r})||place({p.x+r,p.y+j})||
                     place({p.x-j,p.y+r})||place({p.x-r,p.y-j});
            }
        }
        if(!done)return false;
    }
    return true;
}

void Shoal::particleLost(const Dot& d,int kind){
    const int t=d.team;
    if(!openView()&&hidden(viewerSeat,t))return;
    const int when=game->items->elapsed;
    unsigned k=lost[t]++;
    if(k%(kind==Items::ACTIVE_EVAPORATE?11:7))return;
    auto p=chart(at(d));
    plumes.push_back({p.x,p.y,when,t,kind});
    if(plumes.size()>384)plumes.pop_front();
}

void Shoal::recordCapture(int t,int x,int y){
    ++army[t].conversions;
    // Contact may convert an enemy who is crossing a bank. The new owner
    // does not inherit phase. Evacuate after this complete contact step.
    if(game->map->isWall(x,y)&&!game->items->active(t,Items::PHASE))stranded|=1u<<t;
    army[t].lastCombat=clock;
    army[t].damage=clock+1200;
    // A split army can fight on three separate coasts. Never average two
    // distant conversions into a spray over an empty middle lane.
    auto& pools=sprays[t];
    for(auto& zone:pools){
        if(zone.hits&&sq(int(zone.x/zone.hits)-x)+sq(int(zone.y/zone.hits)-y)>sq(size(20)))continue;
        zone.hits++;zone.x+=x;zone.y+=y;
        break;
    }
}

void Shoal::announce(int kind,int t,Pt pos,int item,int side,int info,int phase){
    const auto p=chart(pos);
    events.push_back({++news,clock,kind,t,p.x,p.y,item,side,info,phase});
    if(events.size()>72)events.pop_front();
}

void Shoal::keepEvents(){
    auto& bag=*game->items;
    if(bag.last.serial==oldEvent)return;
    for(auto& e:bag.events){
        if(e.serial<=oldEvent)continue;
        oldEvent=e.serial;
        if(e.team<0||e.team>=teams)continue;
        const int t=e.team;
        auto& a=army[t];
        const bool picked=e.stage==0||e.stage==1;
        int kind=e.kind;
        if(e.kind==Items::ACTIVE_EVAPORATE&&picked)kind=Items::DEATH;
        if(picked){
            ++a.grabs;
            a.lastLoot=clock;
            a.loot=-1;
        }
        Pt p{e.x,e.y};
        if(!p.x&&!p.y)p=a.center;
        if(kind==Items::TELEPORT&&e.stage==2){
            divide(t,1,5);aim(t,0,p);
        }
        announce(picked?CACHE:USE,t,p,kind,e.target,e.amount,e.stage);
        if(kind==Items::FREEZE||(!picked&&kind==Items::ACTIVE_FREEZE)){
            for(int u=0;u<teams;u++)if(count(u)&&!game->allied(t,u)){
                const bool hit=bag.until[u][Items::FREEZE]==bag.elapsed+Items::FREEZE_MS;
                announce(USE,t,army[u].center,kind,u,hit?Items::FREEZE_MS:-1,hit?6:7);
            }
        }
        if(kind==Items::RESET&&e.amount>=0)oldEvent=e.serial;
    }
}

void Shoal::supplies(){
    auto& bag=*game->items;
    if(bag.warmup>0)return;
    if(lastWave!=bag.wave){lastWave=bag.wave;appeared=clock;}
    if(!gearEnabled)return;
    for(int j=0;j<2;j++){
        auto& z=stash[j];
        auto& q=bag.charms[j];
        if(z.ready>clock||q.kind>=0)continue;
        bool blocked=false;
        for(int u=-9;u<=9&&!blocked;u++)for(int v=-9;v<=9;v++){
            Pt p{z.pos.x+u,z.pos.y+v};
            if(!safe(p)||game->field[p.x][p.y]||bag.blockedByPickup(p.x,p.y)){blocked=true;break;}
        }
        if(blocked){z.ready=clock+540;continue;}
        q=Items::Pickup{};q.kind=Items::DOUBLE;q.x=z.pos.x;q.y=z.pos.y;
    }
}

bool Shoal::issue(int t,int j){
    auto& a=army[t];
    if(!features||j<0||j>1||a.tool<=0||game->items->isFrozenSolid(t))return false;
    Rift& z=trap[j];
    if(z.powered>clock)return false;
    a.tool--;a.casts++;a.relics++;z.powered=clock+span;z.source=t;
    a.special=z.powered;
    switch(relic){
    case LIFT:a.immunity=z.powered;break;
    case SPRINT:
        a.surge=z.powered;
        if(key==38)a.lens=z.powered; // Lift the fen mist while the wind lantern burns.
        break;
    case REPAIR:a.repair=z.powered;break;
    case BEAM:a.lens=z.powered;break;
    case GUARD:a.immunity=z.powered;a.repair=z.powered;break;
    case WARDEN:a.lens=z.powered;break;
    case HIDE:a.conceal=z.powered;break;
    case QUICKEN:a.surge=z.powered;game->items->thaw(*game,t,span);break;
    case SPRAY:a.repair=z.powered;break;
    default:break;
    }
    announce(THROW,t,z.pos,relic,j,span);
    return true;
}

void Shoal::hazards(){
    if(!features)return;
    for(int j=0;j<2;j++){
        Rift& z=trap[j];
        const int was=z.phase;
        const int start=10400+(j?period/2:0);
        const int cycle=clock<start?0:(clock-start)%period;
        // Stage both hazards after the initial race. In particular no one
        // starts inside an unannounced partial cycle at the eastern mouth.
        z.phase=clock<start?0:cycle<warn?1:cycle<warn+life?2:0;
        z.remain=clock<start?start-clock:z.phase==1?warn-cycle:z.phase==2?warn+life-cycle:period-cycle;
        z.age=z.phase==2?cycle-warn:0;
        if(z.powered<=clock)z.source=-1;
        if(z.phase!=was&&z.phase){
            announce(z.phase==1?PREPARE:IMPACT,-1,z.pos,weather,j,z.remain);
            if(z.phase==2)z.touched=0;
        }
    }
}

void Shoal::localEffects(){
    auto& s=*game;
    for(auto& z:trap)z.inside=0;
    int trips[2]={0,0};
    for(auto* d:s.dots){
        const int t=d->team;
        auto& a=army[t];
        const int j=within(*d);
        if(a.repair>clock&&steps%40==0&&d->health<MAX_HEALTH)d->health++;
        if(j<0){
            if(weather==GLASS||weather==SLIDE){
                const Pt dest=a.unit[d->squad<a.groups?d->squad:0].goal;
                d->inertiaX=int16_t(dest.x-d->x);
                d->inertiaY=int16_t(dest.y-d->y);
            }
            continue;
        }
        Rift& z=trap[j];++z.inside;
        const bool changed=z.powered>clock;
        const bool own=changed&&z.source==t;
        if(own&&(relic==REPAIR||relic==DRUM||relic==GUARD)&&d->health<MAX_HEALTH&&steps%30==0)d->health++;
        if(s.items->active(t,Items::INVINCIBLE)||a.immunity>clock)continue;
        bool jump=own&&relic==BRIDGE;
        if(own&&!jump)continue;
        if(changed&&relic!=GUARD){
            if(relic==SNARE||relic==WARDEN)d->windedUntil=clock+530;
            if(relic==BEAM||relic==WARDEN||relic==SPRAY){
                s.items->until[t][Items::INVISIBLE]=0;
                a.damage=clock+1600;
            }
        }else if(z.phase==2){
            ++z.touched;
            switch(weather){
            case SCORCH:case FLARE:case CHARGE:
                if(steps%60==0&&d->health>1)d->health--;
                if(weather==FLARE&&z.age%1050>700)d->windedUntil=clock+370;
                break;
            case ROOTS:case MUD:case ROCK:d->windedUntil=clock+470;break;
            case FOG:
                if(key==12||key==20||key==30){
                    s.items->until[t][Items::INVISIBLE]=0;a.damage=clock+3800;
                }else if(z.inside>=10)a.conceal=clock+430;
                break;
            case PORTAL:jump=true;break;
            case RAIL:if(z.age%1550>980)d->windedUntil=clock+820;break;
            default:break;
            }
        }
        // During a bridge cast the owner has exclusive passage. A wild
        // portal transports any unshielded school, once per crossing.
        if(jump&&d->windedUntil<=clock&&near(at(*d),z.pos,radius*2/3)){
            Pt exit=trap[1-j].pos;
            const int a0=static_cast<int>(d->x)-z.pos.x,b0=static_cast<int>(d->y)-z.pos.y;
            for(int attempt=0;attempt<6;attempt++){
                const int u=exit.x+(attempt?random(2*size(18)+1)-size(18):a0),v=exit.y+(attempt?random(2*size(18)+1)-size(18):b0);
                if(!safe({u,v})||s.field[u][v]||s.items->blockedByPickup(u,v))continue;
                s.field[d->x][d->y]=nullptr;d->x=u;d->y=v;s.field[u][v]=d;
                d->windedUntil=clock+1640;trips[j]++;break;
            }
        }
    }
    for(int j=0;j<2;j++)if(trips[j]>0&&trap[j].echo<=clock){
        trap[j].echo=clock+560;announce(CROSS,-1,trap[j].pos,weather,j,trips[j]);
    }
}

#include "shoal_camera.hpp"

void Shoal::measure(){
    for(int t=0;t<teams;t++){
        auto& a=army[t];a.center={};a.boxMin={w,h};a.boxMax={};
        for(int k=0;k<a.groups;k++){a.unit[k].size=0;a.unit[k].center={};a.unit[k].defending=false;}
    }
    for(auto* d:game->dots){
        auto& f=army[d->team];auto& g=f.unit[d->squad<f.groups?d->squad:0];
        int x=d->x,y=d->y;
        g.center.x+=x;g.center.y+=y;g.size++;
        f.center.x+=x;f.center.y+=y;
        f.boxMin={std::min(x,f.boxMin.x),std::min(y,f.boxMin.y)};
        f.boxMax={std::max(x,f.boxMax.x),std::max(y,f.boxMax.y)};
    }
    for(int t=0;t<teams;t++){
        auto& a=army[t];const int n=count(t);
        if(!n){
            if(!a.eliminated&&clock>0){a.eliminated=clock;announce(DEFEAT,t,a.start);}
            continue;
        }
        a.peak=std::max(a.peak,n);
        a.center={a.center.x/n,a.center.y/n};
        for(int k=0;k<a.groups;k++){
            auto& g=a.unit[k];
            if(g.size)g.center={g.center.x/g.size,g.center.y/g.size};
            else g.center=a.center;
        }
    }
    frameSchools();
}

void Shoal::finish(int t,int cause){
    if(winner!=RUNNING||practice)return;
    winner=t;finishType=cause;
    announce(FINISH,t,t>=0?army[t].center:featuresAt[0].pos,-1,-1,cause);
}

void Shoal::tally(){
    int alive=0;leader=-1;
    int firstAlly=-1;bool singleAlliance=true;
    for(int t=0;t<teams;t++)if(count(t)>0){
        ++alive;
        if(firstAlly<0)firstAlly=game->alliances[t];
        else if(game->alliances[t]!=firstAlly)singleAlliance=false;
        if(leader<0||count(t)>count(leader))leader=t;
    }
    if(!alive){finish(DRAW,1);return;}
    if(conquestMode){
        for(int t=0;t<teams;t++){
            if(count(t)<=0)continue;
            int totalPts=0,bestMember=t;
            for(int u=0;u<teams;u++)if(sameSide(t,u)){
                totalPts+=conquestPoints[u];
                if(conquestPoints[u]>conquestPoints[bestMember]||(conquestPoints[u]==conquestPoints[bestMember]&&count(u)>count(bestMember)))bestMember=u;
            }
            if(totalPts>=CONQUEST_TARGET){finish(bestMember,4);return;}
        }
    }
    // Only living mass can win a classic battle. A black hole can still
    // swallow the final colour. Neutral terrain never claims victory.
    if((alive==1||(allyMode&&singleAlliance))&&!game->items->blackHoleActive()){finish(leader,1);return;}
    if(clock>=limit)timeUp();
}

void Shoal::timeUp(){
    // Compare whole sides at the bell: held sites first when they are what
    // the match is about, then the living mass of every ally together.
    int best=-1;bool even=false;
    int64_t points=0,mass=0;
    for(int t=0;t<teams;t++){
        if(count(t)<=0)continue;
        if(best>=0&&sameSide(best,t))continue;
        int64_t p=0,m=0;int face=t;
        for(int u=0;u<teams;u++)if(sameSide(t,u)){
            m+=count(u);
            if(conquestMode)p+=conquestPoints[u];
            if(count(u)>count(face))face=u;
        }
        if(best<0||p>points||(p==points&&m>mass)){best=face;points=p;mass=m;even=false;}
        else if(p==points&&m==mass&&!sameSide(best,t))even=true;
    }
    finish(even?DRAW:best,3);
}

int Shoal::act(int kind,int a,int b,int c,int t){
    if(winner!=RUNNING||t<0||t>=teams||!count(t))return -1;
    // A pure observer has no army. A stray tap must not take one over.
    if(spectateMode&&!network)return -1;
    auto& fleet=army[t];auto& bag=*game->items;
    if(bag.warmup>0&&kind!=PILOT&&kind!=DEMO)return -2;
    switch(kind){
    case ORDER:
        if(c<0||c>=fleet.groups)return -1;
        clearLiveFingers(t);
        aim(t,c,physical({clip(a,0,W-1),clip(b,0,H-1)}));
        fleet.pilot=false;break;
    case DIVIDE:
        clearLiveFingers(t);
        divide(t,a,b);fleet.pilot=false;measure();break;
    case CAST:
        if(!issue(t,a))return -1;
        break;
    case PROBE_HOLE:
    case PLACE_HOLE:
    case ACTIVE:{
        const bool aimed=kind!=ACTIVE;
        Pt p{-1,-1};
        if(aimed){
            if(a<0||a>=W||b<0||b>=H)return -4;
            p=physical({a,b});
            if(!bag.canPlaceHole(*game,p.x,p.y))return -4;
            if(kind==PROBE_HOLE)return 1;
            a=Items::BLACK_HOLE_SLOT;
        }
        if(a<0||a>=Items::ACTIVE_COUNT)return -1;
        const int code=bag.activate(*game,t,++fleet.serial,a,p.x,p.y);
        keepEvents();
        if(code!=Expedition::OK)return -10-code;
        fleet.casts++;fleet.use[a]++;
        break;
    }
    case RESOLVE:{
        if(!bag.pending[t])return -1;
        auto p=physical({clip(a,0,W-1),clip(b,0,H-1)});
        if(bag.pending[t]==Items::FRIEND){
            if(a<0||a>=teams||hidden(t,a))return -3;
            p={a,0};
        }
        if(!bag.command(*game,t,bag.nonce[t],p.x,p.y)){keepEvents();return -3;}
        keepEvents();measure();break;
    }
    case TRY_ITEM:{
        if(!practice||a<0||a>22||b<0||b>=teams||!count(b))return -1;
        const int before=bag.epoch;
        auto p=army[b].center;
        bag.grant(*game,b,a,p.x,p.y);
        if(before!=bag.epoch)standard();
        keepEvents();break;
    }
    case DEMO:
        if(!practice||a<0||a>5)return -1;
        if(a==0){
            bag.rewind(*game);standard();return 1;
        }
        if(a==1){for(int i=0;i<4;i++)bag.stock[t][i]=std::max(1,bag.stock[t][i]);fleet.tool=2;}
        if(a==2){for(int i=0;i<4;i++)bag.ready[t][i]=0;}
        if(a==3){demonstrate=!demonstrate;for(int i=1;i<teams;i++)if(!demonstrate)aim(i,0,army[i].center);}
        if(a==4){int k=clip(b,0,1);trap[k].powered=0;fleet.tool=2;issue(t,k);}
        if(a==5){
            // Attract mode has no player input. Resolve both fronts through
            // the usual controller, navigation and six-way contact rules.
            for(int i=0;i<teams;i++){
                army[i].pilot=false;
                Pt goal=featuresAt[0].pos;
                auto p=dock[i].pos;
                const int u=goal.x-p.x,v=goal.y-p.y;
                const int length=std::max(1,metric(u,v));
                // The second approach is for narrow entrances. Aim close
                // enough that columns cannot pass with an empty lane between.
                const int run=b==1?27:70,lot=b==1?0:17;
                goal.x+=(u*size(run)+v*size(lot))/length;
                goal.y+=(v*size(run)-u*size(lot))/length;
                aim(i,0,safe(goal)?goal:featuresAt[0].pos);
            }
        }
        break;
    case PILOT:fleet.pilot=a!=0;fleet.think=clock;break;
    case TRACK:
        if(a<0||a>=teams||a==t||hidden(t,a)||!count(a)||c<0||c>=fleet.groups)return -1;
        aim(t,c,army[a].center,a);
        fleet.pilot=false;break;
    case SKIP_TARGET:bag.pending[t]=0;break;
    case FOLLOW:
        if(c<0||c>=fleet.groups||a<0||a>2)return -1;
        if(a==0)aim(t,c,fleet.unit[c].center);
        if(a==1)aim(t,c,dock[t].pos);
        if(a==2){
            int best=INT_MAX,which=-1;
            for(int j=0;j<Items::MAX_PICKUPS;j++){
                auto& p=bag.pickups[j];if(p.kind<0)continue;
                int d=dist(fleet.unit[c].center,{p.x,p.y});
                if(d<best){best=d;which=j;}
            }
            if(which<0)return -1;
            auto& p=bag.pickups[which];aim(t,c,{p.x,p.y});
        }
        fleet.pilot=false;break;
    case STRUGGLE_ICE:
        return bag.struggleFreeze(t)>0?1:-1;
    case CHOOSE_GENE:
        if(!geneMode||!game->modes||a<1||a>=ModesExt::GENE_COUNT)return -1;
        game->modes->selectGene(*game,t,a);
        break;
    case WAYPOINT_PATH:{
        const int wing=c&3,flag=(c>>2)&3;
        if(wing<0||wing>=fleet.groups)return -1;
        clearLiveFingers(t);
        const Pt p=physical({clip(a,0,W-1),clip(b,0,H-1)});
        auto& g=fleet.unit[wing];
        if(flag==0){
            g.waypoints.clear();g.fortified=false;
            aim(t,wing,p);
        }else if(flag==1){
            if(g.waypoints.size()<24)g.waypoints.push_back(p);
        }else if(flag==2){
            // Closed-loop Draw-Guard ("画地为牢"): fortify inside enclosed territory!
            int64_t sx=p.x,sy=p.y;int n=1;
            for(const auto& wp:g.waypoints){sx+=wp.x;sy+=wp.y;n++;}
            Pt center{clip(int(sx/n),1,w-2),clip(int(sy/n),1,h-2)};
            int maxD=0;
            for(const auto& wp:g.waypoints)maxD=std::max(maxD,metric(wp.x-center.x,wp.y-center.y));
            maxD=std::max(maxD,metric(p.x-center.x,p.y-center.y));
            int rad=clip(maxD<size(24)?size(58):maxD,size(36),size(116));
            g.waypoints.clear();
            g.fortified=true;g.fortCenter=center;g.fortRadius=rad;
            aim(t,wing,center,-1,-1,true);
        }else return -1;
        fleet.pilot=false;break;
    }
    case FORMATION:
        if(a<0||a>3)return -1;
        applyFormation(t,a);
        fleet.pilot=false;measure();break;
    case FINGER_TOUCH:{
        const int slot=c&15,down=(c>>4)&1;
        if(slot==15&&!down){clearLiveFingers(t);break;}
        if(slot<0||slot>=MAX_FINGERS)return -1;
        auto& lf=fleet.fingers[slot];
        if(down){
            Pt p=physical({clip(a,0,W-1),clip(b,0,H-1)});
            p.x=clip(p.x,1,w-2);p.y=clip(p.y,1,h-2);
            const int end=coast[cell(p)];
            lf.active=true;lf.wish=p;
            lf.goal=safe(p)&&dist(node(end),p)<sq(size(19))?p:node(end);
            if(!lf.water||lf.water->target!=end)lf.water=stream(end);
            fleet.fingerMask|=(1<<slot);
            fleet.pilot=false;
        }else{
            lf=LiveFinger{};
            fleet.fingerMask&=~(1<<slot);
        }
        int cnt=0,lastActive=-1;
        for(int fi=0;fi<MAX_FINGERS;fi++)if(fleet.fingerMask&(1<<fi)){cnt++;lastActive=fi;}
        fleet.fingerCount=cnt;
        if(cnt==1&&lastActive>=0){
            // Single remaining finger smoothly steers the army toward its position.
            aim(t,0,fleet.fingers[lastActive].wish);
        }
        syncLiveFingers();
        break;
    }
    default:return -1;
    }
    return 1;
}

#include "shoal_rivals.hpp"

int Shoal::advance(int ticks){
    if(ticks<=0||winner!=RUNNING)return clock;
    state=game.get();
    for(int i=0;i<ticks&&winner==RUNNING;i++){
        ++steps;
        syncLiveFingers();
        Move::stepDots();
        auto& bag=*game->items;
        if(bag.epoch!=era){stranded=0;standard();continue;}
        if(!bag.warmup)relay();
        if(stranded){
            for(int t=0;t<teams;t++)if(stranded&(1u<<t)){
                if(!bag.active(t,Items::PHASE))bag.repatriate(*game,t);
            }
            stranded=0;
        }
        clock=bag.elapsed;
        while(!plumes.empty()&&plumes.front().at+1870<clock)plumes.pop_front();
        if(bag.warmup>0)continue;
        if(gearEnabled)for(int j=0;j<2;j++){
            auto& pickup=bag.charms[j];if(pickup.kind<0)continue;
            int t=bag.devour(*game,pickup);
            if(t<0)continue;
            auto& a=army[t];
            pickup=Items::Pickup{};stash[j].ready=clock+period+2600;
            if(a.tool>=2)issue(t,trap[j].powered<=clock?j:1-j);
            a.tool=std::min(2,a.tool+1);a.grabs++;a.lastLoot=clock;a.loot=-1;
            announce(TAKE,t,stash[j].pos,relic,j,a.tool);
        }
        keepEvents();
        if(clock%INTERVAL)continue;
        if(game->map->revision()!=revision&&clock-gridTime>418)chartLanes();
        stepWaypoints();
        hazards();localEffects();
        if(game->modes)game->modes->step(*game);
        if(conquestMode)stepConquest();
        measure();supplies();touches();tally();
        if(winner==RUNNING)automation();
    }
    return clock;
}

void Shoal::touches(){
    for(auto& q:spatter)if(q.age>=0){q.age+=INTERVAL;if(q.age>=610)q.age=-1;}
    for(int t=0;t<teams;t++){
        for(auto& z:sprays[t]){
        if(z.hits>=1&&(openView()||!hidden(viewerSeat,t))){
            auto p=chart({int(z.x/z.hits),int(z.y/z.hits)});
            spatter[drip++%spatter.size()]={p.x,p.y,0,t,z.hits};
        }
        z={};
        }
    }
}

bool Shoal::joinRoom(int mask,int viewer){
    if(practice||steps||network||viewer<0||viewer>=teams||mask<3||mask>=(1<<teams)||
            !(mask&1)||!(mask&(1<<viewer)))return false;
    viewerSeat=viewer;playerMask=mask;network=true;
    spectateMode=false;
    modesFlags&=~ModesExt::FLAG_ENDGAME_FAIR;
    game->me=viewerSeat;
    if(game->modes){
        game->modes->humanSeats=unsigned(mask);
        game->modes->configure(*game,modesFlags);
    }
    for(int t=0;t<teams;t++)army[t].pilot=(mask&(1<<t))==0;
    return true;
}

int Shoal::roomFrame(int ticks,const int* orders,int length){
    if(!network||ticks<1||ticks>16||length<0||length>240||length%5)return -1;
    int rejected=0;
    for(int k=0;k<length;k+=5){
        int t=orders[k],kind=orders[k+1];
        if(t<0||t>=teams||!(playerMask&(1<<t)))continue;
        if(kind<ORDER||kind>FINGER_TOUCH||kind==DEMO||kind==TRY_ITEM||kind==PROBE_HOLE)continue;
        if(kind==ACTIVE&&orders[k+2]==Items::BLACK_HOLE_SLOT)continue;
        int result=act(kind,orders[k+2],orders[k+3],orders[k+4],t);
        if(result<0&&t==viewerSeat&&kind!=ORDER)rejected=kind;
    }
    advance(ticks);
    return rejected;
}

uint32_t Shoal::digest()const{
    uint32_t h=2166136261u;
    auto add=[&](uint32_t v){h=(h^v)*16777619u;};
    for(int t=0;t<teams;t++){
        const auto& a=army[t];
        add(count(t));add(a.peak);add(a.groups);add(a.grabs);add(a.casts);
        add(a.unit[0].goal.x);add(a.unit[0].goal.y);
        for(int k=0;k<4;k++)add(game->items->stock[t][k]);
    }
    for(auto d:game->dots){add(d->x+65536u*d->y);add(d->team+32*d->squad+256*d->health);}
    if(network){
        add(playerMask);add(number);add(seed);add(w);add(this->h);
        add(level);add(limit);add(features);add(normalItems);add(steps);
        add(modesFlags);add(conquestMode?1:0);add(allyMode?1:0);
        add(game->items->holeX);add(game->items->holeY);add(game->items->holeUntil);
        for(int t=0;t<teams;t++){
            add(army[t].pilot);add(army[t].tool);add(army[t].serial);add(army[t].linked);
            add(army[t].fingerMask);
            add(game->items->freezeBrokenMs[t]);add(conquestPoints[t]);
            if(game->modes)add(game->modes->genes[t]);
            for(int j=0;j<4;j++)add(game->items->ready[t][j]);
        }
        for(const auto& trapState:trap){add(trapState.phase);add(trapState.source);add(trapState.powered);}
    }
    add(clock);add(winner);add(era);return h;
}

std::vector<int> Shoal::path(int t,int k)const{
    std::vector<int> list;
    if(t<0||t>=teams||k<0||k>=army[t].groups)return list;
    const auto& g=army[t].unit[k];
    if(!g.water||!g.size)return list;
    auto append=[&](Pt p){p=chart(p);list.push_back(p.x);list.push_back(p.y);};
    // Presentation only. Start the dotted guide at the same body as
    // the squad pin, particularly when the order straddles an island.
    const Pt origin=g.bodies?g.cameraAnchor:g.center;
    append(origin);
    int i=coast[cell(origin)];
    for(int iter=0;iter<512&&i>=0&&i!=g.water->target;iter++){
        append(node(i));i=g.water->prev[i];
    }
    append(g.goal);
    return list;
}

std::vector<int> Shoal::facts(int viewer)const{
    // Banded layout mirrored in res://shoals/match.gd. Blank observer fields
    // are sent as such; no hidden route or centroid travels to the renderer.
    const auto& bag=*game->items;
    int eye=clip(viewer,0,teams-1);
    std::vector<int> out(832,0);
    auto& f=army[eye];
    auto point=[&](int k,Pt p){p=chart(p);out[k]=p.x;out[k+1]=p.y;};
    out[0]=clock;out[1]=winner;out[2]=teams;out[3]=number;
    out[4]=features;out[5]=normalItems;out[6]=level;out[7]=seat;
    out[8]=era;out[9]=steps;out[10]=bag.warmup;out[11]=practice;
    out[12]=bag.wave;out[13]=left(bag.nextWave,clock);out[14]=appeared;out[15]=leader;
    out[21]=finishType;out[22]=news;
    out[24]=bag.pending[eye];out[25]=bag.nonce[eye];out[26]=bag.truceA;out[27]=bag.truceB;
    out[28]=left(bag.truceUntil,clock);out[29]=left(bag.holeUntil,clock);out[30]=bag.holeAbsorbed;out[31]=bag.pulling(eye);
    out[32]=bag.blackHoleActive()?left(bag.holeStart+Items::BLACK_HOLE_WARNING_MS,clock):0;
    out[33]=left(bag.immunity[eye],clock);out[34]=f.pilot;out[35]=f.groups;out[36]=f.tool;
    out[37]=demonstrate;out[38]=amount;out[39]=limit;out[40]=game->map->revision();
    out[41]=f.peak;out[42]=left(f.lens,clock);out[43]=left(f.surge,clock);
    out[44]=left(f.immunity,clock);out[45]=left(f.repair,clock);
    out[46]=int(game->dots.size());out[47]=weather;
    for(int j=0;j<4;j++){out[48+j]=bag.stock[eye][j];out[52+j]=left(bag.ready[eye][j],clock);}
    out[56]=seed;out[57]=bag.hasPickups();out[58]=bag.holeStart;
    out[59]=left(f.special,clock);
    int unseen=0; // three bits per team, squads the fog keeps off the radar
    // Both the radar and all 3D passes use the exact simulated centre.
    if(bag.blackHoleActive())point(598,{bag.holeX,bag.holeY});
    for(int t=0;t<teams;t++){
        const auto& a=army[t];
        const int k=64+80*t;
        const bool seen=!hidden(eye,t)||openView();
        const bool rival=!game->allied(eye,t);
        bool spotted=!fogMode||openView()||!rival||!count(t);
        for(int j=0;j<a.groups;j++){
            const auto& g=a.unit[j];
            if(!g.size)continue;
            if(rival&&fogged(eye,g.bodies?g.cameraAnchor:g.center))unseen|=1<<(t*WINGS+j);
            else spotted=true;
        }
        out[k]=count(t);out[k+1]=a.lastLoot;out[k+2]=!seen||!spotted;out[k+3]=a.groups;
        point(k+4,a.start);out[k+6]=a.eliminated;out[k+7]=a.casts;
        out[k+8]=a.grabs;out[k+9]=a.conversions;out[k+10]=a.peak;
        out[k+11]=a.tool;out[k+12]=a.lastCombat;out[k+13]=a.plan;
        out[k+14]=bag.pulling(t);out[k+15]=left(bag.immunity[t],clock);
        out[k+16]=left(a.special,clock);out[k+17]=left(a.conceal,clock);
        if(!seen)continue;
        // The tint on the few drops in sight still needs the live effects.
        for(int j=0;j<Items::COUNT;j++)out[k+20+j]=left(bag.until[t][j],clock);
        out[k+48]=-1;out[k+57]=-1;out[k+66]=0;
        if(!spotted)continue;
        point(k+18,a.center);
        for(int j=0;j<a.groups;j++){
            const auto& g=a.unit[j];
            const int u=k+40+j*9;
            if(unseen&(1<<(t*WINGS+j)))continue;
            out[u]=g.size;point(u+1,g.center);point(u+3,g.goal);
            out[u+5]=g.watch;out[u+6]=g.follow;out[u+7]=g.defending;
            // 544..597: one presentation-only triplet per visible squad.
            const int lens=544+(t*WINGS+j)*3;
            point(lens,g.cameraAnchor);out[lens+2]=g.bodies;
        }
        point(k+68,a.boxMin);point(k+70,a.boxMax);
        out[k+72]=left(a.surge,clock);out[k+73]=left(a.repair,clock);
        out[k+74]=left(a.lens,clock);out[k+75]=left(a.immunity,clock);
        out[k+76]=a.firstContact;out[k+77]=a.eliminated;out[k+78]=a.pilot;
        // Free slots after the three squads and at the end of each
        // team. Preserve all previous packed indices and visibility.
        out[k+67]=a.recordHops;out[k+79]=a.linked;
        // Pack visible King Core coordinates & HP% into unused squad-slot tails k+48, k+57, k+66.
        if(kingMode&&game->modes){
            if(const Dot* king=game->modes->findKing(*game,t)){
                if(openView()||game->modes->enemyKingVisible(*game,eye,*king)){
                    const Pt kp=chart(at(*king));
                    out[k+48]=kp.x;out[k+57]=kp.y;
                    out[k+66]=std::max(1,int(king->kingHp)*100/std::max<int>(1,king->kingMaxHp));
                }
            }
        }
    }
    // v2.19 extended tactical & telemetry header in reserved free slots 600..633, 654..663, 692..695, 756..759, 820..831.
    out[600]=modesFlags|(conquestMode?256:0)|(allyMode?512:0)|(spectateMode?1024:0);
    out[601]=bag.freezePhase(eye);
    out[602]=bag.freezeSolidRemain(eye);
    out[603]=bag.freezeBrokenMs[eye];
    if(game->modes){
        const auto& m=*game->modes;
        out[604]=m.rollingNetDelta(eye);
        const bool fv=m.flankEventSerial>0&&!fogged(eye,{m.flankEventX,m.flankEventY});
        out[605]=fv?m.flankEventSerial:0;
        out[606]=fv?m.flankEventTeam:-1;
        if(fv)point(607,{m.flankEventX,m.flankEventY});
        out[609]=fv?m.flankEventCount:0;
        out[610]=fv?m.flankEventTier:0;
        out[611]=m.routEventSerial;
        out[612]=m.routEventLoser;
        out[613]=m.routEventWinner;
        out[614]=m.routEventFlipped;
        out[615]=m.stormStage;
        if(m.stormStage>0){
            point(616,{m.stormX,m.stormY});
            out[618]=std::max(1,m.stormRadius*W/w);
            out[619]=m.stormStage==1?std::max(0,m.stormStartMs-clock):0;
        }
        out[620]=m.geneChosen?1:0;
        out[621]=m.offer[0];out[622]=m.offer[1];out[623]=m.offer[2];
        out[624]=m.genes[eye];
        out[625]=m.kingEventSerial;out[626]=m.kingEventLoser;
        out[627]=m.kingEventWinner;out[628]=m.kingEventFlipped;
        int smask=0,minRemain=0;
        for(int t=0;t<teams;t++){
            int rem=m.stragglerRemainMs(*game,t);
            if(rem>0){
                smask|=1<<t;
                if(!minRemain||rem<minRemain)minRemain=rem;
            }
        }
        out[630]=smask;out[631]=minRemain;
    }
    int fmask=0;
    for(int j=0;j<f.groups;j++)if(f.unit[j].fortified)fmask|=1<<j;
    out[629]=fmask;
    out[632]=conquestMode?CONQUEST_TARGET:0;
    int cLead=-1,cBest=0;
    for(int t=0;t<teams;t++)if(conquestPoints[t]>cBest){cBest=conquestPoints[t];cLead=t;}
    out[633]=cLead;
    for(int i=0;i<3;i++){
        int base=654+i*3;
        out[base]=strongholds[i].owner;
        out[base+1]=strongholds[i].progress;
        out[base+2]=strongholds[i].capturer;
    }
    out[663]=spectateMode?1:0;
    point(692,featuresAt[1].pos);
    point(694,featuresAt[2].pos);
    int forts=0;
    for(int j=0;j<f.groups;j++)if(f.unit[j].fortified){
        Pt c=chart(f.unit[j].fortCenter);
        const int r=std::max(1,f.unit[j].fortRadius*W/w);
        // The first ring keeps its slots. The others use the two spare
        // words behind pickups 1..3 (see below).
        const int at[3][3]={{756,757,758},{714,715,724},{725,734,735}};
        out[at[forts][0]]=c.x;out[at[forts][1]]=c.y;out[at[forts][2]]=r;
        ++forts;
    }
    int phaseMask=0;
    for(int t=0;t<teams;t++)phaseMask|=(bag.freezePhase(t)&3)<<(t*2);
    out[759]=phaseMask;
    for(int t=0;t<TEAMS;t++){
        out[820+t]=conquestPoints[t];
        out[826+t]=game->alliances[t];
    }
    for(int j=0;j<2;j++){
        auto& z=stash[j];
        auto& q=bag.charms[j];
        int k=634+j*10;
        point(k,z.pos);out[k+2]=q.kind>=0;out[k+3]=q.hp;out[k+4]=q.eater;
        out[k+5]=q.damage[eye];out[k+9]=left(z.ready,clock);
    }
    out[640]=f.fingerMask;
    out[641]=f.fingerCount;
    for(int j=0;j<2;j++){
        const int k=664+14*j;
        const auto& z=trap[j];
        point(k,z.pos);out[k+2]=z.phase;out[k+3]=z.remain;
        out[k+4]=z.age;out[k+5]=z.inside;out[k+6]=z.powered>clock?z.source:-1;out[k+7]=left(z.powered,clock);
        out[k+8]=z.touched;out[k+9]=z.axis.x;out[k+10]=z.axis.y;
    }
    for(int j=0;j<Items::MAX_PICKUPS;j++){
        int k=696+10*j;
        auto& p=bag.pickups[j];
        out[k]=p.kind==Items::ACTIVE_EVAPORATE?Items::DEATH:p.kind;
        point(k+1,{p.x,p.y});out[k+3]=p.hp;out[k+4]=p.eater;
        out[k+5]=p.damage[eye];out[k+6]=left(bag.nextWave,clock);out[k+7]=bag.spawned[j];
    }
    out[704]=unseen;
    for(int j=0;j<12;j++){
        int k=760+5*j;
        const auto& p=spatter[j];
        const bool masked=p.age>=0&&!game->allied(eye,p.team)&&fogged(eye,physical({p.x,p.y}));
        out[k]=p.x;out[k+1]=p.y;out[k+2]=p.age<0||masked?-1:p.age+clock%INTERVAL;out[k+3]=p.team;out[k+4]=p.fury;
    }
    for(auto& e:events){
        if(e.time+4400<clock)continue;
        if(!openView()&&((e.who>=0&&hidden(eye,e.who))||(e.target>=0&&e.target<teams&&e.kind==USE&&hidden(eye,e.target))))continue;
        out.insert(out.end(),{e.id,e.time,e.kind,e.who,e.x,e.y,e.item,e.target,e.value,e.stage});
    }
    out[60]=static_cast<int>(out.size());
    // Photographic samples of real particles, including detached drops and
    // the units just removed by a gravity well or evaporation burst.
    for(const auto& q:plumes){
        if(!openView()&&(hidden(eye,q.team)||(!game->allied(eye,q.team)&&fogged(eye,physical({q.x,q.y})))))continue;
        out.insert(out.end(),{q.x,q.y,q.at,q.team,q.kind});
    }
    out[61]=static_cast<int>(out.size());
    // Fixed visual identities keep the same small group of glints attached
    // to the drops as other particles change sides. Coordinates use 1/16 px.
    std::array<int,TEAMS> samples{};
    bool visible[TEAMS]={};
    const unsigned stride=std::max(3,amount/56);
    for(int t=0;t<teams;t++)visible[t]=openView()||!hidden(viewer,t);
    const bool fogActive=fogMode&&!openView()&&game->modes!=nullptr;
    for(auto d:game->dots){
        int t=d->team;
        if(!visible[t]||samples[t]>=118)continue;
        if(fogActive&&!game->allied(eye,t)&&!game->modes->isVisibleTo(*game,eye,d->x,d->y))continue;
        const uint32_t key=opticalKey(d);
        if(key%stride)continue;
        ++samples[t];
        out.insert(out.end(),{(int(d->x)*16*W+w/2)/w,(int(d->y)*16*W+w/2)/w,t,int((key&65535)*16+d->health)});
    }
    out[62]=static_cast<int>(out.size());
    renderCells(out,visible,eye);
    return out;
}

void Shoal::paint(uint8_t* out,int viewer,bool still){
    // R thickness. G dominant team and local contact. B fading liquid trail.
    // A new rock opening or a phasing school. No extra per-unit draw call.
    const int FW=this->FW,FH=this->FH,TX=this->TX,TY=this->TY,pixels=FW*FH;
    if(residue.empty()){
        residue.assign(pixels*2,0);silt.assign(pixels,0);fog.resize(pixels*6);
        drawn=-1;erosion=0;repaint.assign(TX*TY,0);touched.assign(TX*TY,0);
    }
    static_assert(TEAMS<=8);
    std::fill(touched.begin(),touched.end(),uint8_t(0));
    std::fill_n(fog.begin(),teams*pixels,uint16_t(0));
    std::memset(out,0,pixels*4);
    std::memset(out+IMAGE,0,QUADS);
    const auto& cleared=game->map->openings();
    for(;erosion<int(cleared.size());erosion++){
        int c=cleared[erosion];
        int x=c%w*FW/w,y=c/w*FH/h;
        silt[y*FW+x]=255;
        repaint[y/TS*TX+x/TS]=1;
    }
    bool seen[TEAMS]={},phase[TEAMS]={};
    for(int t=0;t<teams;t++){
        seen[t]=openView()||!hidden(viewer,t);
        phase[t]=game->items->active(t,Items::PHASE);
    }
    struct Kernel {
        uint16_t weight[16][49];
        // Show the largest and runner-up density only. A stable, ascending
        // list per mask gives the original tie-break without scanning empty
        // planes. Keep the div-heavy part of the response in a short table.
        uint8_t members[1<<TEAMS][TEAMS]{};
        uint8_t used[1<<TEAMS]{};
        uint8_t intensity[2048]{};
        Kernel(){
            for(unsigned m=0;m<(1u<<TEAMS);++m)
                for(int side=0;side<TEAMS;++side)
                    if(m&(1u<<side))members[m][used[m]++]=uint8_t(side);
            for(int n=0;n<2048;++n)intensity[n]=uint8_t(std::min(255,n*330/(184+n)));
            for(int sy=0;sy<4;sy++)for(int sx=0;sx<4;sx++){
                for(int j=-3;j<=3;j++)for(int i=-3;i<=3;i++){
                    float x=i+.375f-sx*.25f,y=j+.375f-sy*.25f;
                    float a=std::max(0.f,1.f-.089f*(x*x+y*y));
                    weight[4*sy+sx][(j+3)*7+i+3]=uint16_t(42*a*a*a+.5f);
                }
            }
        }
    };
    static const Kernel brush;
    const bool fogActive=fogMode&&!openView()&&game->modes!=nullptr;
    for(auto d:game->dots){
        const int t=d->team;if(!seen[t])continue;
        if(fogActive&&!game->allied(viewer,t)&&!game->modes->isVisibleTo(*game,viewer,d->x,d->y))continue;
        const int u=(2*int(d->x)+(d->y&1))*FW*2/w,v=int(d->y)*FH*4/h;
        const int x=u>>2,y=v>>2;
        // Cover the complete 7 x 7 brush, not just its centre. It reaches
        // at most four neighbouring tiles, including on the outer rows.
        const int xl=std::max(0,x-3)/TS,xr=std::min(FW-1,x+3)/TS;
        const int yu=std::max(0,y-3)/TS*TX,yd=std::min(FH-1,y+3)/TS*TX;
        const uint8_t bit=uint8_t(1u<<t);
        touched[yu+xl]|=bit;
        if(xl!=xr)touched[yu+xr]|=bit;
        if(yu!=yd){touched[yd+xl]|=bit;if(xl!=xr)touched[yd+xr]|=bit;}
        const int loX=std::max(0,(x-6)*25/FW),hiX=std::min(24,(x+6)*25/FW);
        const int loY=std::max(0,(y-6)*15/FH),hiY=std::min(14,(y+6)*15/FH);
        for(int z=loY;z<=hiY;z++)for(int j=loX;j<=hiX;j++)out[IMAGE+z*25+j]=1;
        const uint16_t* k=brush.weight[(v&3)*4+(u&3)];
        uint16_t* dst=fog.data()+pixels*t;
        if(x>=3&&x<FW-3&&y>=3&&y<FH-3){
            for(int j=-3;j<=3;j++){
                auto* line=dst+x-3+(y+j)*FW;
                for(int i=0;i<7;i++)line[i]+=*k++;
            }
        }else{
            for(int j=-3;j<=3;j++)for(int i=-3;i<=3;i++){
                if(unsigned(x+i)<FW&&unsigned(y+j)<FH)dst[x+i+FW*(y+j)]+=*k;
                ++k;
            }
        }
    }
    int decay=still?255:std::min(255,std::max(0,clock-drawn)*6/5);
    for(int tile=0;tile<TX*TY;++tile){
        const auto mask=touched[tile];
        if(!mask&&!repaint[tile])continue;
        const int first=(tile/TX)*TS*FW+(tile%TX)*TS;
        const auto* members=brush.members[mask];
        const int count=brush.used[mask];
        unsigned left=0;
        for(int y=0;y<TS;++y){
            const int end=first+y*FW+TS;
            for(int i=end-TS;i<end;++i){
                int top=0,two=0,who=0;
                for(int slot=0;slot<count;slot++){
                    const int t=members[slot],value=fog[i+t*pixels];
                    if(value>top){two=top;top=value;who=t;}else two=std::max(two,value);
                }
                const int density=top+two*2/3;
                const int height=density<2048?brush.intensity[density]:std::min(255,density*330/(184+density));
                int wake=std::max(0,int(residue[i])-decay);
                if(wake&&(!seen[residue[i+pixels]]||still))wake=0;
                if(height>0||!wake)residue[pixels+i]=uint8_t(who);
                else who=residue[pixels+i];
                residue[i]=uint8_t(std::max(height,wake));
                auto* cell=out+4*i;
                cell[0]=uint8_t(height);
                cell[1]=uint8_t(who*40+(two?std::min(31,two*62/(top+two)):0));
                cell[2]=residue[i];
                cell[3]=silt[i]?255:phase[who]?uint8_t(std::min(143,height)):0;
                left|=unsigned(residue[i]|silt[i]);
            }
        }
        repaint[tile]=uint8_t(left!=0);
    }
    drawn=clock;
}
