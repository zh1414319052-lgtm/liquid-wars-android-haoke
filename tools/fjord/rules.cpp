// SPDX-License-Identifier: GPL-3.0-or-later
// Self-contained tests of the same native controller linked by the Android host.
// Run from the project root. Each case owns the game's single native State.
#include "fjord.hpp"
#include <cassert>
#include <cmath>
#include <iostream>
#include <fstream>
#include <set>
#include <stdexcept>
#include <tuple>
#include <vector>

HostAssets assets;
HostAssets* acAssets=&assets;
namespace {
using F=Fjord;
using P=F::Point;
std::vector<uint8_t> bytes;
int verified=0;
void expect(bool value,const char* text){
    if(!value)throw std::runtime_error(text);
}
void pass(const char* text){
    std::cout<<"PASS "<<++verified<<" · "<<text<<std::endl;
}
void check(F& s){
    auto& state=*s.game;
    int count[2]={};
    for(auto* u:state.dots){
        expect(u&&u->x<F::W&&u->y<F::H&&u->team<2,"unit bounds");
        expect(u->squad<s.armies[u->team].groups,"member slot");
        expect(!state.map->isWall(u->x,u->y)&&state.field[u->x][u->y]==u,"field or wall");
        expect(u->health>=1&&u->health<=MAX_HEALTH,"health");
        ++count[u->team];
    }
    expect(count[0]+count[1]==4800,"total population");
    auto markers=s.snapshot();
    for(int k=0;k<s.armies[0].groups;k++)if(s.armies[0].wings[k].size){
        auto d=state.field[int(markers[32+5*k])][int(markers[33+5*k])];
        expect(d&&d->team==0&&d->squad==k,"squad marker over empty water");
    }
    for(int t=0;t<2;t++){
        int total=0;
        for(int k=0;k<s.armies[t].groups;k++)total+=s.armies[t].wings[k].size;
        expect(count[t]==state.players[t].score&&count[t]==total,"formation score");
    }
    auto d=s.snapshot();
    expect(d.size()==104&&d[4]==count[0]&&d[5]==count[1],"wrong public state");
    expect(d[99]>=0&&std::floor(d[99])==d[99],"invalid conversion count");
    expect(d[6]<=4000&&d[7]<=12000&&d[11]<=2000&&d[0]<=90000,"time limits");
}
void wait(F& s,int ms){
    while(ms>0&&s.winner<0){
        int step=std::min(80,ms);
        s.advance(step);
        ms-=step;
    }
}
void order(F& s,P p,int wing=0){
    expect(s.command(0,F::ORDER,wing,p.x,p.y),"order declined");
}
void validate(){
    auto valid=[](const std::vector<uint8_t>& v){return F::valid(v.data(),int(v.size()));};
    expect(valid(bytes),"unreadable arena");
    expect(!F::valid(nullptr,0),"accepted null");
    auto changed=bytes;
    changed.pop_back();
    expect(!valid(changed),"accepted truncation");
    changed=bytes;changed[4]=2;
    expect(!valid(changed),"accepted dimensions");
    changed=bytes;changed[12]=0;
    expect(!valid(changed),"accepted hole in perimeter");
    changed=bytes;
    for(int j=250;j<362;j++)for(int i=115;i<242;i++){
        int k=j*1200+i;
        if(i!=177||j!=305)changed[12+k/8]|=1<<(k%8);
    }
    expect(!valid(changed),"accepted unusable spawn");
    pass("mask / header, dimensions, occupied perimeter, both spawn capacities");
}
void startup(){
    for(int side=0;side<2;side++)for(int level=0;level<3;level++){
        F s(bytes.data(),21701,side,level);check(s);
        auto d=s.snapshot();
        expect(s.game->players[0].score==(level?2400:2750),"difficulty balance");
        expect(s.attacker==side&&s.game->birthX[side]==177,"role");
        expect(!s.command(-1,1)&&!s.command(0,7)&&!s.command(0,1,5),"invalid order accepted");
        expect(!s.command(0,2,0)&&!s.command(0,2,6),"squad count");
        expect(!s.command(0,F::DASH)&&!s.command(0,F::LOCK),"free item");
        s.advance(-1);s.advance(0);s.advance(7);
        expect(s.snapshot()==d,"advanced a paused substep");
        s.advance(1);expect(s.clock==8,"step debt");
        s.advance(2000);expect(s.clock==104,"frame clamp");
        order(s,{-355,2905});
        auto& g=s.armies[0].wings[0];
        expect(!s.game->map->isWall(g.goal.x,g.goal.y),"ice tap should resolve to navigable water");
    }
    pass("both roles × three difficulties, fixed clock, pause and rejected commands");
}
void wings(){
    F s(bytes.data(),21705,0,1);
    order(s,F::SITE);
    expect(s.command(0,F::PARTITION,2,30)==1,"scout");
    expect(s.armies[0].wings[0].size==720&&s.armies[0].wings[1].size==1680,"30/70");
    order(s,F::SURGE,1);
    wait(s,6720);
    check(s);
    expect(s.dualRoute&&s.armies[0].anchors==1&&s.armies[0].rush==1,"two routes and pickups");
    expect(s.command(0,F::DASH)&&!s.command(0,F::DASH),"surge consumption");
    expect(s.command(0,F::LOCK)&&!s.command(0,F::LOCK),"anchor consumption");
    for(int k=3;k<=5;k++){
        expect(s.command(0,F::PARTITION,k),"split slot");
        check(s);
        order(s,{187+73*k,317+42*k},k-1);
        expect(s.armies[0].wings[0].goal.x==F::SITE.x,"previous order disrupted");
    }
    auto saved=s.armies[0].wings[3].goal;
    expect(s.command(0,F::UNITE,3),"merge selected order");
    const auto& wing=s.armies[0].wings[0];
    expect(wing.goal.x==saved.x&&wing.goal.y==saved.y&&s.armies[0].groups==1,"wrong merge target");
    wait(s,5496);expect(s.armies[0].boost==8,"short boost");
    wait(s,8);expect(s.armies[0].boost==0&&s.locked==496,"boost expiry");
    wait(s,496);expect(!s.locked&&s.dualRoute&&s.usedSurge&&s.usedAnchor,"badge state");
    check(s);
    pass("3:7 split, five goals, dual-route badge, same supply once, item clocks, selected merge");
}
void bridgeFall(){
    F s(bytes.data(),21701,0,1);
    order(s,{540,242});
    for(int i=0;i<1000&&!s.strain;i++)s.advance(8);
    expect(s.strain==8&&s.load>1380&&s.kind==F::CRACK,"first fracture warning");
    wait(s,1984);expect(s.strain==1992&&!s.broken,"early fracture");
    s.advance(8);
    expect(!s.load&&s.rescued>1380&&s.shatters==1&&s.broken==8000,"rescue at 2000ms");
    expect(!s.command(0,F::LOCK)&&s.armies[0].anchors==1,"wasted anchor on closed route");
    check(s);
    order(s,{540,242});
    expect(s.game->map->isWall(540,242),"bridge stayed open");
    expect(!s.game->map->isWall(s.armies[0].wings[0].goal.x,s.armies[0].wings[0].goal.y),"closed goal");
    order(s,F::SITE);
    for(int i=0;i<83;i++){
        s.advance(96);check(s);
        expect(s.load==0,"crossed a closed bridge");
    }
    wait(s,24);expect(s.broken==8,"premature thaw");
    wait(s,8);expect(s.broken==0&&!s.game->map->isWall(540,242),"thaw at 8s");
    check(s);
    pass("2 s overload, no lost units, 8 s closure, blocked aim, automatic thaw");
}
void anchored(){
    F s(bytes.data(),21701,0,1);
    order(s,F::SITE);
    while(!s.strain&&s.clock<8000)s.advance(8);
    expect(s.armies[0].anchors&&s.command(0,F::LOCK),"picked north supply");
    expect(s.locked==6000&&!s.strain,"immediate relief");
    wait(s,5992);expect(s.locked==8&&!s.shatters,"anchor duration");
    wait(s,8);expect(!s.locked,"anchor did not end");
    check(s);
    pass("6 s shared bridge anchor, stress cancelled, no collapse");
}

void whirl(){
    F s(bytes.data(),21701,0,1);
    order(s,F::SITE);
    Dot mark(698,546,0);
    int x=0,y=0,baseMoves=0,ebbMoves=0,rushMoves=0;
    s.clock=7104; // active from the first fixed tick beyond the warning
    s.guide(mark,x,y);
    expect(x==693&&y==556,"rotational pull");
    for(int i=0;i<100;i++)ebbMoves+=s.speed(mark);
    s.armies[0].rush=1;
    expect(s.command(0,F::DASH),"use surge");
    s.guide(mark,x,y);
    expect(x!=693||y!=556,"surge did not counter swirl");
    for(int i=0;i<100;i++)rushMoves+=s.speed(mark);
    s.armies[0].boost=0;s.clock=12000;
    for(int i=0;i<100;i++)baseMoves+=s.speed(mark);
    expect(ebbMoves<baseMoves&&rushMoves>baseMoves,"vortex or speed tier");
    pass("physical vortex pull and slowdown, surge bypass without directly changing health");
}
void setupZone(F& s,int ourInside,int theirInside,int playerTotal=2400){
    auto& g=*s.game;
    for(auto* u:g.dots)g.field[u->x][u->y]=nullptr;
    int id[2]={},i=0;
    for(auto* u:g.dots){
        int t=i++<playerTotal?0:1;
        int n=id[t]++;
        int in=t?theirInside:ourInside;
        P pos;
        if(n<in){
            pos={F::SITE.x+(t?18:-29)+n%10,F::SITE.y-6+n/10};
        }else{
            int k=n-in;
            pos={t?96+k%89:300+k%86,t?217+k/89:254+k/86};
        }
        expect(!g.map->isWall(pos.x,pos.y)&&!g.field[pos.x][pos.y],"invalid objective test fixture");
        u->team=uint8_t(t);u->x=pos.x;u->y=pos.y;u->squad=0;
        g.field[pos.x][pos.y]=u;
    }
    g.players[0].score=playerTotal;
    g.players[1].score=4800-playerTotal;
}
void objective(){
    F s(bytes.data(),21701,0,1);
    setupZone(s,47,0);s.advance(8);
    expect(!s.claim,"under-strength capture");
    setupZone(s,48,25);s.advance(8);
    expect(!s.claim,"near-majority is not control");
    setupZone(s,48,24);s.advance(8);
    expect(s.claim==8,"minimum local capture");
    s.claim=3992;s.advance(8);expect(s.owned&&s.held==0&&s.kind==F::SITE_TAKEN,"capture edge");
    s.advance(16);expect(s.held==16,"hold edge");
    setupZone(s,60,60);s.advance(80);expect(s.held==16&&s.owned,"contest");
    setupZone(s,24,48);s.ownership=2392;s.advance(8);
    expect(!s.owned&&!s.claim&&s.held==16&&s.kind==F::SITE_LOST,"recapture preserves hold");
    setupZone(s,50,0);s.claim=3992;s.advance(8);s.held=11992;s.advance(8);
    expect(s.winner==0&&s.reason==2&&s.clock<90000,"hold win");
    auto final=s.snapshot();s.advance(88);
    expect(!s.command(0,F::ORDER,0,0,0)&&final==s.snapshot(),"end must be immutable");
    pass("48 units, 2:1, 4 s claim, contest pauses, 2.4 s recapture, cumulative 12 s and immutable finish");
}
void endings(){
    for(int side=0;side<=1;side++){
        F s(bytes.data(),21701,side,1);
        s.clock=89992;s.advance(8);
        expect(s.winner==1-side&&s.reason==3&&s.clock==90000,"timeout priority");
    }
    {
        F s(bytes.data(),21701,1,2);
        setupZone(s,0,0,0);
        s.clock=89992;s.advance(8);
        expect(s.winner==1&&s.reason==1,"elimination before timeout");
    }
    {
        F s(bytes.data(),21701,1,0);
        setupZone(s,0,0,47);
        s.rout[0]=4984;s.advance(8);
        expect(s.winner<0,"premature rout");
        setupZone(s,0,0,48);s.advance(8);expect(s.rout[0]==0,"rally at 48");
        setupZone(s,0,0,47);s.rout[0]=4992;s.advance(8);
        expect(s.winner==1&&s.reason==4,"rout after grace");
    }
    pass("role-dependent timeout, elimination priority, 5 s rout and 48-unit recovery");
}
std::vector<int> runPartitioned(bool uneven){
    F s(bytes.data(),21701,0,1);
    order(s,F::SITE);
    expect(s.command(0,F::PARTITION,2,30),"tactical group");
    order(s,F::SURGE,1);
    for(int i=0;i<190&&s.winner<0;i++){
        if(i==65){s.command(0,F::DASH);order(s,F::SITE,1);}
        if(i==83)s.command(0,F::LOCK);
        if(i==151)s.command(0,F::UNITE,1);
        if(uneven){
            for(int part:{5,17,8,23,27}){s.advance(part);s.advance(0);}
            if(i%4==0){
                const auto& surface=s.fieldImage();
                expect(surface.size()==384000&&s.beads().size()==1476,"mesh payloads");
                expect(s.fieldImage().data()==surface.data(),"same-tick cache");
                for(int z=0;z<F::FXH;z++)for(int x=0;x<F::FXW;x++){
                    if(s.game->map->isWall(3*x+1,3*z+1)){
                        int j=(x+z*F::FXW)*4;
                        expect(!(surface[j]|surface[j+1]|surface[j+2]|surface[j+3]),"liquid or wake on wall");
                    }
                }
            }
        }else s.advance(80);
        check(s);
    }
    std::vector<int> vals;
    for(float v:s.snapshot())vals.push_back(int(v));
    for(auto* u:s.game->dots){
        vals.insert(vals.end(),{u->x,u->y,u->team,u->health,u->squad,u->damageQuarter,u->expeditionSpeed});
    }
    return vals;
}
void planning(){
    F s(bytes.data(),21701,0,1);
    order(s,F::SITE);
    auto north=s.previewRoute(0);
    expect(north.size()>=4 && north.back()==F::SITE.y,"north chart path");
    expect(s.previewRoute(-1).empty()&&s.previewRoute(2).empty(),"invalid squad");
    expect(!s.command(1,F::OPENING,1)&&!s.command(0,F::OPENING,7),"opening privilege");
    expect(s.command(0,F::OPENING,1)&&s.broken==F::CLOSED,"closed opening");
    auto south=s.previewRoute(0);
    bool below=false;
    for(size_t i=1;i<south.size();i+=2)if(south[i]>440)below=true;
    expect(south!=north&&below&&south.back()==F::SITE.y,"southern detour");
    expect(s.command(0,F::OPENING,2)&&s.broken==0&&s.locked==6000,"safe opening");
    expect(s.previewRoute(0)==north,"restore planning path");
    expect(s.command(0,F::OPENING,0)&&!s.locked,"ordinary bridge");
    s.command(0,F::OPENING,1);
    wait(s,8);
    expect(!s.command(0,F::OPENING,0)&&s.previewRoute(0).empty(),"no in-match advantage");
    wait(s,7984);expect(s.broken==8,"exact closure");
    wait(s,8);expect(!s.broken&&!s.shatters,"opening thaw");
    check(s);
    pass("clock-zero board, live route preview, closed detour, shared thaw, safe span, hard lock after launch");
}
void deterministic(){
    auto single=runPartitioned(false);
    auto variable=runPartitioned(true);
    expect(single==variable,"frame cadence or visual sampling changed battle");
    pass("irregular frame partitions and visual reads preserve all 104 fields plus 4800 individual cell states");
}
}
int main(){
    try{
        std::ifstream load("app/src/main/assets/fjord/arena.bin",std::ios::binary);
        bytes.assign(std::istreambuf_iterator<char>(load),{});
        validate();startup();wings();bridgeFall();anchored();whirl();objective();endings();deterministic();planning();
        expect(state==nullptr,"native State leaked");
        std::cout<<verified<<"/10 checks passed"<<std::endl;
    }catch(const std::exception& ex){
        std::cerr<<"FAIL · "<<ex.what()<<std::endl;
        return 1;
    }
    return 0;
}
