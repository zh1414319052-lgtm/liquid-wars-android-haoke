// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once
#include "modes_ext.hpp"
#include <sstream>
#include <functional>
// 2.19.1: shared rules must not depend on the viewing device, allies win and
// hold ground together, and an observer or the fog never leaks or takes over.
namespace details {
std::vector<std::string> faults;
int tried=0;
void expect(bool ok,const std::string& what){++tried;if(!ok)faults.push_back(what);}
constexpr int start(int opts,int length=0){return opts*1000+length*100;}

// Teleport living drops, never create or delete them.
void gather(S& f,int team,S::Pt at,int n){
    for(auto* d:f.game->dots){
        if(d->team!=team||n<=0)continue;
        bool placed=false;
        for(int r=0;r<46&&!placed;r++)for(int y=-r;y<=r&&!placed;y++)for(int x=-r;x<=r&&!placed;x++){
            S::Pt p{at.x+x,at.y+y};
            if(!f.safe(p)||f.game->field[p.x][p.y])continue;
            f.game->field[d->x][d->y]=nullptr;d->x=p.x;d->y=p.y;
            f.game->field[p.x][p.y]=d;placed=true;
        }
        n-=placed;
    }
}
// Take drops off the board. Recoloured ones would be eaten straight back.
void thin(S& f,int team,int left){
    auto& dots=f.game->dots;
    int extra=f.count(team)-left;
    dots.erase(std::remove_if(dots.begin(),dots.end(),[&](Dot* d){
        if(extra<=0||d->team!=team)return false;
        extra--;f.game->field[d->x][d->y]=nullptr;f.game->players[team].score--;delete d;
        return true;
    }),dots.end());
}
void calm(S& f){
    for(auto& a:f.army)a.pilot=false;
    f.game->items->nextWave=INT_MAX;
}

void rooms(const std::vector<uint8_t>& raw,int which){
    // Every tactical switch a host can stack, with the players' own orders.
    struct Room{int teams,mask,opts;};
    const Room all[]={{2,3,16},{4,3,16},{4,15,16|8|32|64|128|512},{6,5,16|4|512},{5,7,16|64|128}};
    {
        const Room room=all[which];
        std::vector<std::unique_ptr<S>> seats;
        std::vector<int> who;
        for(int t=0;t<room.teams;t++)if(room.mask&(1<<t)){
            seats.push_back(std::make_unique<S>(raw.data(),room.teams,1,781344,start(room.opts)));
            who.push_back(t);
            check(seats.back()->joinRoom(room.mask,t),"join");
        }
        const std::string name="room of "+std::to_string(room.teams)+" opts "+std::to_string(room.opts);
        int broken=-1;
        for(int frame=0;frame<520&&broken<0;frame++){
            std::vector<int> orders;
            auto add=[&](int t,int kind,int a,int b,int c){orders.insert(orders.end(),{t,kind,a,b,c});};
            for(int t:who){
                if(frame==6)add(t,S::CHOOSE_GENE,1+t%5,0,0);
                if(frame==14)add(t,S::FORMATION,1+t%3,0,0);
                if(frame==60)for(int k=0;k<2;k++)add(t,S::FINGER_TOUCH,300+k*500,200+t*50,16|k);
                if(frame==110)for(int k=0;k<2;k++)add(t,S::FINGER_TOUCH,0,0,k);
                if(frame==140)for(int k=0;k<4;k++)add(t,S::WAYPOINT_PATH,480+(k%3?90:0),300+(k>1?80:0),(k==0?0:k==3?2:1)*4);
                if(frame==220)add(t,S::ORDER,seats[0]->W/2,seats[0]->H/2,0);
            }
            for(auto& f:seats)f->roomFrame(8,orders.data(),int(orders.size()));
            // A reset card replays the opening with the same genes in hand.
            if(frame==300)for(auto& f:seats)f->game->items->rewind(*f->game);
            for(auto& f:seats)if(f->digest()!=seats[0]->digest())broken=frame;
        }
        expect(broken<0,name+" desynced at frame "+std::to_string(broken));
        expect(seats[0]->era==1||seats[0]->winner!=S::RUNNING,name+" never replayed");
    }
}

void genes(const std::vector<uint8_t>& raw){
    S f(raw.data(),3,1,5,start(16));
    f.advance(5);
    expect(f.game->modes->genes[0]==0&&f.game->modes->genes[1]>0&&f.game->modes->genes[2]>0,"solo gene deal");
    f.act(S::CHOOSE_GENE,2);
    const auto had=f.game->modes->genes;
    f.game->items->rewind(*f.game);f.advance(1);
    expect(f.era==1&&f.game->modes->genes==had&&f.game->modes->geneChosen,"rewind lost the chosen gene");
}

void strongholds(const std::vector<uint8_t>& raw){
    {
        S f(raw.data(),4,1,5,start(512|128));calm(f);
        f.strongholds[0].owner=1;f.strongholds[0].progress=60;f.strongholds[0].capturer=1;
        gather(f,0,f.featuresAt[0].pos,60);
        const auto c=f.chart(f.featuresAt[0].pos);
        f.act(S::ORDER,c.x,c.y,0,0);
        f.advance(300);
        expect(f.strongholds[0].owner==1&&f.strongholds[0].progress==100,"an ally drained the stronghold");
    }
    {   // 40 + 40 allies outweigh 60 rivals. Read the first counted step only.
        S f(raw.data(),4,1,5,start(512|128));calm(f);
        const auto c=f.featuresAt[1].pos;
        gather(f,2,c,60);gather(f,0,c,40);gather(f,1,c,40);
        for(int i=0;i<12&&f.strongholds[1].capturer<0;i++)f.advance(1);
        const int cap=f.strongholds[1].capturer;
        expect(cap==0||cap==1,"allies do not capture together, capturer "+std::to_string(cap));
    }
    {   // Without alliances the ordinary contest is untouched.
        S f(raw.data(),3,1,5,start(512));calm(f);
        const auto c=f.featuresAt[1].pos;
        gather(f,2,c,60);gather(f,0,c,40);gather(f,1,c,40);
        for(int i=0;i<12&&f.strongholds[1].capturer<0;i++)f.advance(1);
        expect(f.strongholds[1].capturer==2,"free-for-all capture changed");
    }
}

int ring(S& f){for(int i=0;i<9000&&f.winner==S::RUNNING;i++)f.advance(7);return f.winner;}
void bell(const std::vector<uint8_t>& raw){
    // 400 drops a side, everyone at home, half a minute on the clock.
    struct Round{const char* name;int teams,opts;std::vector<int> force;int first,second;};
    for(auto& r:{Round{"level alliances",4,128,{300,400,350,350},S::DRAW,S::DRAW},
                 Round{"larger alliance against the largest colour",5,128,{280,270,110,100,400},0,0},
                 Round{"stronghold points",2,512,{400,320},1,1},
                 Round{"classic force",3,0,{360,380,400},2,2},
                 Round{"classic draw",3,0,{360,400,400},S::DRAW,S::DRAW}}){
        S f(raw.data(),r.teams,1,5,40+start(r.opts,1));calm(f);
        for(int t=0;t<r.teams;t++){f.act(S::FOLLOW,0,0,0,t);thin(f,t,r.force[t]);}
        if(r.opts==512)f.conquestPoints={3,150};
        const int w=ring(f);
        bool still=true;for(int t=0;t<r.teams;t++)still=still&&f.count(t)==r.force[t];
        expect(still,std::string("armies met before the bell: ")+r.name);
        expect((w==r.first||w==r.second)&&f.finishType==3,std::string(r.name)+", winner "+std::to_string(w));
    }
}

void observer(const std::vector<uint8_t>& raw){
    S f(raw.data(),3,1,5,start(256|32|16));f.advance(210);
    const auto before=f.digest();
    int taken=0;
    for(int kind:{S::ORDER,S::DIVIDE,S::PILOT,S::FORMATION,S::FINGER_TOUCH,S::WAYPOINT_PATH,S::CHOOSE_GENE,S::FOLLOW})
        taken+=f.act(kind,kind==S::DIVIDE||kind==S::CHOOSE_GENE?2:kind==S::PILOT?0:1,kind==S::DIVIDE?5:1,kind==S::FINGER_TOUCH?16:0)>0;
    expect(!taken&&f.army[0].pilot&&f.digest()==before,"observer took over an army, orders accepted "+std::to_string(taken));
    auto v=f.facts();
    int teams=0;for(size_t z=v[63];z<v.size();z+=2)teams|=1<<((v[z]>>20)&7);
    expect(teams==7&&!v[66]&&!v[146]&&!v[226],"observer sees only one side of the fog");
}

void mist(const std::vector<uint8_t>& raw){
    S f(raw.data(),2,3,9222,start(32));calm(f);f.advance(70);
    auto tally=[&](const std::vector<int>& v){int n=0;for(size_t z=v[63];z<v.size();z+=2)n+=((v[z]>>20)&7)==1;return n;};
    auto v=f.facts();
    expect(!tally(v)&&v[146]==1&&!v[544+9]&&!v[545+9]&&!v[546+9]&&!v[144+18]&&!v[144+41],"radar data betrays a rival in the fog");
    expect(v[144]==f.count(1)&&v[64+18]>0&&v[546]>0,"score or own army missing in the fog");
    // Two rival squads: one in sight next to us and one far away.
    f.act(S::DIVIDE,2,5,0,1);
    const auto me=f.army[0].center;
    int n=0;
    for(auto* d:f.game->dots)n+=d->team==1&&d->squad==1;
    for(auto* d:f.game->dots)if(d->team==1)d->squad^=1; // keep the rest home
    std::vector<Dot*> scouts;for(auto* d:f.game->dots)if(d->team==1&&d->squad==0)scouts.push_back(d);
    for(auto* d:scouts){
        bool ok=false;
        for(int r=0;r<70&&!ok;r++)for(int y=-r;y<=r&&!ok;y++)for(int x=-r;x<=r&&!ok;x++){
            S::Pt p{me.x+x,me.y+y};if(!f.safe(p)||f.game->field[p.x][p.y])continue;
            f.game->field[d->x][d->y]=nullptr;d->x=p.x;d->y=p.y;f.game->field[p.x][p.y]=d;ok=true;
        }
    }
    f.advance(10);v=f.facts();
    expect(n>0&&tally(v)>0&&!v[146]&&v[546+9]>0&&!v[546+12]&&v[704]==(1<<4),
           "split rival in the fog: hidden "+std::to_string(v[146])+" squads "+std::to_string(v[546+9])+"/"+std::to_string(v[546+12])+" mask "+std::to_string(v[704]));
}

void fences(const std::vector<uint8_t>& raw){
    S f(raw.data(),2,1,5,start(0));calm(f);
    f.act(S::DIVIDE,3,5);f.act(S::FORMATION,3);
    auto v=f.facts();
    expect(v[629]==7&&v[758]>0&&v[724]>0&&v[735]>0,"only one of three fortified rings is reported");
    f.act(S::DIVIDE,1,5);v=f.facts();
    expect(!v[629]&&!v[758]&&!v[724]&&!v[735],"stale fortified ring");
}

// With a name only that part runs, so the parts can share the machine.
void run(int id,const std::string& only=""){
    auto raw=readBay(id);
    faults.clear();tried=0;
    const std::pair<const char*,std::function<void()>> all[]={
        {"room0",[&]{rooms(raw,0);}},{"room1",[&]{rooms(raw,1);}},{"room2",[&]{rooms(raw,2);}},{"room3",[&]{rooms(raw,3);}},{"room4",[&]{rooms(raw,4);}},
        {"genes",[&]{genes(raw);}},{"strongholds",[&]{strongholds(raw);}},
        {"bell",[&]{bell(raw);}},{"observer",[&]{observer(raw);}},{"mist",[&]{mist(raw);}},{"fences",[&]{fences(raw);}}};
    for(auto& item:all){
        if(!only.empty()&&only!=item.first)continue;
        try{item.second();}catch(const std::exception& e){faults.push_back(std::string(item.first)+": "+e.what());}
    }
    for(auto& f:faults)std::cout<<"FAULT "<<f<<"\n";
    std::cout<<"Details on "<<id<<": "<<tried<<" checks, "<<faults.size()<<" faults\n";
    check(tried>0&&faults.empty(),"details");
}
}
