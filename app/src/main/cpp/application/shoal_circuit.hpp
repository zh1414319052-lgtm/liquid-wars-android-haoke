// SPDX-License-Identifier: GPL-3.0-or-later
// Included in shoal.cpp. Six adjacent spots only, with alternate rows offset.
// Seats, maps, power timers and alliance checks are still the classic engine's.
Shoal::Pt Shoal::hex(Pt p,int side){
    if(side==0)return {p.x+1,p.y};
    if(side==3)return {p.x-1,p.y};
    return {p.x+(p.y&1)-(side==2||side==4),p.y+(side<3?1:-1)};
}

bool Shoal::advanceHex(Dot& d,bool attack){
    auto& s=*game;auto& bag=*s.items;
    const int t=d.team;
    Pt p=at(d);int x=0,y=0;
    guide(d,x,y);
    if(x<0||y<0)return true;
    int u=(x-p.x)*2+(y&1)-(p.y&1),v=(y-p.y)*2;
    const int mag=std::max(1,metric(u,v));
    const unsigned rnd=unsigned(s.moveRandom->next())*0x9e3779b1u;
    // The wobble only changes the angle of a move. It does not affect how
    // often we bite, nor does it allow diagonal jumps on an offset row.
    if(mag<=2&&((rnd>>20)&7)<4)return true;
    int slip=((int((rnd>>4)&255)-126)*41)/128;
    if(mag<9)slip=slip*4;
    const int rx=u*100-v*slip,ry=v*100+u*slip;
    const int dot[6]={2*rx,rx+2*ry,-rx+2*ry,-2*rx,-rx-2*ry,rx-2*ry};
    int face=0;
    const int x2=rx*2;
    if(ry>=0)face=(rx>=0?(x2>3*ry?0:1):(-x2>3*ry?3:2));
    else face=(rx>=0?(x2> -3*ry?0:5):(-x2> -3*ry?3:4));
    if(rx==0&&ry==0)face=(rnd>>9)%6;
    int spin=dot[(face+1)%6]>dot[(face+5)%6]?1:-1;
    if((rnd&7)==0)spin=-spin;
    if(d.wallSlideSteps){spin=d.wallSlideDir;d.wallSlideSteps--;}
    const int check[5]={0,spin,-spin,spin*2,-spin*2};
    bool bank=false;
    Dot* friendly=nullptr;
    for(int j=0;j<5;j++){
        if(j>=3&&!bank&&((rnd>>19)&7))break;
        int edge=(face+check[j]+6)%6;
        Pt to=hex(p,edge);
        if(to.x<0||to.x>=w||to.y<0||to.y>=h){bank=true;continue;}
        auto* other=s.field[to.x][to.y];
        if(other){
            if(other->team==t){if(!friendly)friendly=other;}
            else if(attack&&j<3&&bag.canContact(s,t,to.x,to.y)){
                bite(d,*other,edge);
                return true;
            }
            continue;
        }
        if(!bag.canEnter(s,t,to.x,to.y)){bank=true;continue;}
        // Keep a tight wake around a stopped hand without entirely freezing
        // the current. Wide detours only make sense at an actual rock face.
        if(!bank&&j&&mag<14&&dot[edge]<0&&((rnd>>12)&7))continue;
        if(!bank&&mag<32&&j>=2&&((rnd>>14)&7)<6)continue;
        s.field[p.x][p.y]=nullptr;
        s.field[to.x][to.y]=&d;
        d.hexEast=int8_t(2*(p.x-to.x)+(p.y&1)-(to.y&1));d.hexSouth=int8_t(p.y-to.y);
        d.hexMove=bag.elapsed;
        d.x=uint16_t(to.x);d.y=uint16_t(to.y);
        if(bank&&j>=1){d.wallSlideDir=check[j]>0?1:-1;d.wallSlideSteps=4;}
        else if(!j)d.wallSlideSteps=0;
        return true;
    }
    if(attack&&friendly){
        const int healRate=isFortified(*friendly)?8:4;
        if(((rnd>>13)%100)<healRate){
            if(friendly->health<MAX_HEALTH)++friendly->health;
            if(s.modes)s.modes->onDotHealedNeighbor(s,*friendly);
        }
    }
    return true;
}

void Shoal::bite(Dot& a,Dot& b,int face,int rank,int cap){
    auto& s=*game;auto& items=*s.items;
    const int t=a.team,enemy=b.team,now=items.elapsed;
    if(s.allied(t,enemy)||items.isFrozenSolid(t)||items.active(enemy,Items::INVINCIBLE))return;
    if(!items.canContact(s,t,b.x,b.y))return;
    // Closed-loop Draw-Guard ("画地为牢") grants +20% deterministic defensive resilience.
    if(!rank&&!b.isKing&&isFortified(b)&&((int(b.x)*31+int(b.y)*17+steps)%5==0))return;
    const Pt from=at(a),to=at(b);
    // High ground: one bite in four from the lower side of a ramp misses.
    if(!rank&&!b.isKing&&(int(b.x)*17+int(b.y)*29+steps)%4==0&&rise(from,to,2)>=3)return;
    // A charged jump is a single full capture on regular drops; never one-shot a King Core.
    if(rank&&!b.isKing)b.health=1;
    items.contact(s,b,a);
    if(b.team!=t)return;
    b.lastRelay=now;b.hexMove=-1000;b.relayTag=0;
    if(rank){
        cascadeHits++;longest=std::max(longest,rank);
        auto& fleet=army[t];
        ++fleet.linked;
        fleet.recordHops=std::max(fleet.recordHops,rank);
    }
    const bool energized=rank||nextCharge[t]<=now;
    if(energized||arcs.empty()||arcs.back().time+7<=now){
        arcs.push_back({from,to,t,enemy,now,energized?rank:-1,++emitted});
        if(arcs.size()>164)arcs.pop_front();
    }
    if(!energized)return;
    if(!rank){
        cap=4;
        if(key==61&&army[t].special>now)cap=8;
        nextCharge[t]=now+189;
        // A supply trace can only run through our actual back ranks. It
        // follows existing solid hex edges and has no hit or RNG side effect.
        Pt back=from;
        const int bearing=(face+3)%6;
        for(int i=0;i<10&&safe(back);i++){
            const unsigned noise=(unsigned(now)+unsigned(t+7)*313u+113u*i)*2654435769u;
            const int turn=(noise>>31)?1:-1;
            const int prefer=((noise>>22)&3)==3?turn:0;
            int choice[3]={prefer,prefer?0:turn,-turn};
            bool linked=false;
            for(int j:choice){
                Pt a0=hex(back,(bearing+j+6)%6);
                if(!safe(a0))continue;
                auto* d=s.field[a0.x][a0.y];
                if(!d||d->team!=t)continue;
                arcs.push_back({a0,back,t,enemy,now,-2-i,++emitted});
                if(arcs.size()>164)arcs.pop_front();
                back=a0;linked=true;
                break;
            }
            if(!linked)break;
        }
    }
    if(rank>=cap)return;
    const uint32_t tag=++sparkTag;
    b.relayTag=tag;
    active.push_back({to,t,enemy,face,now+49,rank,cap,tag});
}

void Shoal::relay(){
    auto& s=*game;auto& b=*s.items;
    const int now=b.elapsed;
    while(!arcs.empty()&&arcs.front().time+350<now)arcs.pop_front();
    // Dequeue first. A bite can append a fresh link while the event runs.
    while(!active.empty()&&active.front().due<=now){
        auto z=active.front();active.pop_front();
        if(z.at.x<0||z.at.y<0||z.at.x>=w||z.at.y>=h)continue;
        Dot* source=s.field[z.at.x][z.at.y];
        if(!source||source->relayTag!=z.tag||source->team!=z.team)continue;
        source->relayTag=0;
        if(!safe(z.at))continue;
        if(s.allied(z.team,z.target)||b.isFrozenSolid(z.team)||b.active(z.target,Items::INVINCIBLE)||b.pulling(z.team))continue;
        // Prefer an uninterrupted branch of the struck colour. A gap,
        // teammate, any third army, incapacitation or lost anchor ends it.
        int best=-200000,face=-1;
        Dot* selected=nullptr;
        for(int j=0;j<6;j++){
            int side=(z.dir+j)%6;
            Pt q=hex(z.at,side);
            if(!safe(q)||!b.canContact(s,z.team,q.x,q.y))continue;
            Dot* next=s.field[q.x][q.y];
            if(next->team!=z.target||now-next->lastRelay<266)continue;
            int crowd=0;
            for(int dir=0;dir<6;dir++){
                Pt nearq=hex(q,dir);
                if(!safe(nearq))continue;
                auto* owner=s.field[nearq.x][nearq.y];
                crowd+=int(owner&&owner->team==z.target);
            }
            const int priority=12*crowd-21*std::min(j,6-j)-int(next->health);
            if(priority>best){best=priority;selected=next;face=side;}
        }
        if(selected)bite(*source,*selected,face,z.rank+1,z.cap);
    }
}

void Shoal::renderCells(std::vector<int>& out,const bool* visible,int eye)const{
    out[16]=w;out[17]=h;
    out[19]=cascadeHits;out[20]=longest;
    const bool fogActive=fogMode&&!openView()&&game->modes!=nullptr;
    out.reserve(out.size()+arcs.size()*8+game->dots.size()*2);
    for(auto& v:arcs){
        if(!visible[v.team]||!visible[v.target]||clock<v.time||clock-v.time>330)continue;
        if(fogActive&&!game->allied(eye,v.team)&&!game->modes->isVisibleTo(*game,eye,v.b.x,v.b.y))continue;
        out.insert(out.end(),{screenX(v.a),screenY(v.a),screenX(v.b),screenY(v.b),v.team,clock-v.time,v.rank,v.serial});
    }
    out[23]=(int(out.size())-out[62])/8;
    out[63]=int(out.size());
    for(const Dot* d:game->dots){
        int t=d->team;
        if(!visible[t])continue;
        if(fogActive&&!game->allied(eye,t)&&!game->modes->isVisibleTo(*game,eye,d->x,d->y))continue;
        // Two RGBA8 texels per independently drawn cell. Keep coordinates
        // integer all the way to the GPU. The second texel interpolates
        // only one legal edge; teleport/stun never crosses the screen.
        int age=clip((clock-d->lastRelay)/8,0,31);
        int ease=clip(24-(clock-d->hexMove),0,24);
        const uint32_t key=opticalKey(d);
        // A wide chart needs up to twelve bits east and eleven south. The
        // high bits ride beside the relay flag, so first charts are unchanged.
        const uint32_t pos=uint32_t(d->x&1023)|(uint32_t(d->y&1023)<<10)|(uint32_t(t)<<20)|
                           (uint32_t(d->health)<<23)|(uint32_t(31-age)<<27);
        const uint32_t meta=uint32_t(128+d->hexEast*ease*2)|(uint32_t(128+d->hexSouth*ease*4)<<8)|
                            ((key&255u)<<16)|(uint32_t(d->relayTag!=0&&clock-d->lastRelay<56)<<24)|
                            (uint32_t(d->x>>10&3)<<25)|(uint32_t(d->y>>10&1)<<27);
        out.push_back(int(pos));out.push_back(int(meta));
    }
    out[18]=(int(out.size())-out[63])/2;
}
