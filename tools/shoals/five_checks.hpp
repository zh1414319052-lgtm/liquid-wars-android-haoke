// SPDX-License-Identifier: GPL-3.0-or-later
// Exercise real simulation deadlines on their neighbouring 7 ms ticks.
// Intentional constants ensure changing the rule cannot change its oracle.
#include "operations.hpp"
#include "expedition.hpp"
#include "modes_ext.hpp"
static void classic_target(int id){
    assets.root="app/src/main/assets";
    auto game=std::make_unique<State>(0,id,2026,100);
    auto& s=*game;auto& b=*s.items;
    b.nextWave=INT_MAX;
    const int x=s.dots[8]->x,y=s.dots[8]->y;
    check(b.canPlaceHole(s,x,y),"2D: intended target unavailable");
    check(std::abs(x-s.map->width/2)+std::abs(y-s.map->height/2)>10,"2D: test requires remote target");
    auto& o=*s.operations;
    int serial=0;
    auto place=[&](int a,int d,int stale){
        short xx[]={-5,short(++serial),2,short(a),-1};
        short yy[]={35,short(o.generation[0]+stale),1,short(d),-1};
        check(o.command(s,0,xx,yy),"2D: order lost");
    };
    b.stock[0][2]=2;
    place(x,y,1);place(-1,-1,0);place(s.map->width,y,0);
    check(!b.blackHoleActive()&&b.stock[0][2]==2,"2D: miss used a charge");
    place(x,y,0);place(x,y,0);
    check(b.blackHoleActive()&&b.stock[0][2]==1&&b.holeX==x&&b.holeY==y&&b.last.x==x&&b.last.y==y,"2D: placed at wrong point");
    check(b.holeUntil-b.holeStart==8000,"2D: vortex duration");
    for(int i=0;i<1142;i++)b.begin(s);
    check(b.blackHoleActive()&&b.elapsed==7994,"2D: vortex ended early");
    b.begin(s);
    check(!b.blackHoleActive()&&!b.holeX&&!b.holeY,"2D: vortex left behind");
    std::cout<<"Classic scene "<<id<<" placement + time OK\n";
}
static void check_legacy_modes(){
    assets.root="app/src/main/assets";
    int wells=0;
    for(int id=1;id<=59;id++){
        auto game=std::make_unique<State>(0,id,2181,400);
        auto& s=*game;
        auto& o=*s.operations;
        o.configure(s,1);
        const auto map=" on map "+std::to_string(id);
        check(o.mode==1&&!o.sites.empty(),"No conquest sites"+map);
        for(auto site:o.sites)check(!s.map->isWall(site.x,site.y),"Site on obstacle"+map);
        o.points[0]=179;
        check(o.winningTeam(s)==-1,"Conquest finished at 179"+map);
        o.points[0]++;
        check(o.winningTeam(s)==0,"Conquest did not finish at 180"+map);
        if(id==40||id==48||id>=50){classic_target(id);wells++;}
    }
    std::cout<<"Conquest: 59 maps, sites and victory thresholds OK, "<<wells<<" placement tests OK\n";
    for(int teams=2;teams<=10;teams++){
        auto game=std::make_unique<State>(0,1001,2181,1000,true,teams);
        auto& s=*game;
        check(s.expedition!=nullptr&&s.teamCount==teams&&int(s.dots.size())==teams*1000,"Expedition seats");
        auto& b=*s.items;auto& e=*s.expedition;
        int x=-1,y=-1;
        for(auto d:s.dots)if(b.canPlaceHole(s,d->x,d->y)&&std::abs(int(d->x)-s.map->width/2)>20){
            x=d->x;y=d->y;break;
        }
        check(x>=0,"Expedition open ground");
        b.stock[0][2]=2;
        check(e.command(s,0,1,102,3,-1,-1)==Expedition::INVALID,"Miss at -1");
        check(e.command(s,0,2,102,3,s.map->width,y)==Expedition::INVALID,"Outside width");
        check(e.command(s,0,3,102,3,x,s.map->height)==Expedition::INVALID,"Outside height");
        check(!b.blackHoleActive()&&b.stock[0][2]==2,"Invalid charge consumed");
        check(e.command(s,0,4,102,3,x,y)==Expedition::OK,"Targeted command");
        check(e.command(s,0,4,102,3,x,y)==Expedition::STALE,"Duplicate charge");
        check(b.blackHoleActive()&&b.stock[0][2]==1&&b.holeX==x&&b.holeY==y&&b.holeUntil-b.holeStart==8000,"Wrong point or duration");
        for(int i=0;i<1142;i++)b.begin(s);
        check(b.blackHoleActive()&&b.elapsed==7994,"Early expiry");
        b.begin(s);
        check(!b.blackHoleActive()&&!b.holeX&&!b.holeY,"Late expiry");
        check(e.command(s,0,5,Expedition::BLACK_HOLE,3,0,0)==Expedition::OK&&b.holeX==s.map->width/2&&b.holeY==s.map->height/2,"Old computer orders");
        std::cout<<"Expedition "<<teams<<" seats placement + time OK\n";
    }
}
static void run_five(int id){
    using I=Items;
    const auto bytes=readBay(id);
    const std::string why=" on "+std::to_string(id);
    if(id==48||id==40)classic_target(id);
    for(int n:{1,2,5,6,8,9,10,11,12,13,14,15,16,17,18,19,20,21}){
        S f(bytes.data(),3,1,7919+n,10,true);
        auto& s=*f.game;auto& b=*s.items;
        b.nextWave=INT_MAX;
        b.begin(s);
        const int now=b.elapsed;
        b.grant(s,0,n,100,100);
        if(n==I::FRIEND)check(f.act(S::RESOLVE,2)>0,"truce"+why);
        if(n>=20)check(f.act(S::ACTIVE,n-20)>0,"power"+why);
        const auto end=[&](){
            if(n==I::ACTIVE_CLEANSE)return b.immunity[0];
            if(n==I::ACTIVE_FREEZE||n==I::FREEZE)return b.until[1][I::FREEZE];
            return b.until[0][n];
        };
        const auto live=[&](){
            if(n==I::ACTIVE_CLEANSE)return b.immunity[0]>b.elapsed;
            if(n==I::FRIEND)return s.allied(0,2);
            if(n==I::ACTIVE_FREEZE||n==I::FREEZE)return b.active(1,I::FREEZE);
            return b.active(0,n);
        };
        const auto item=" item "+std::to_string(n)+why;
        check(end()==now+5000,"expiry"+item);
        for(int i=0;i<714;i++)b.begin(s);
        check(b.elapsed==now+4998&&live(),"short"+item);
        b.begin(s);
        check(b.elapsed==now+5005&&!live(),"long"+item);
        if(n==20||n==21)check(b.ready[0][n-20]==now+(n==20?30000:8000),"cooldown"+item);
        if(n==20||n==2)check(b.immunity[1]==now+13000,"thaw grace"+item);
    }
    // v2.19 verification: 3-stage freeze + break-ice + 8s resistance, balanced pool, endgame fair,
    // Draw-Guard, formations, tactical modes (King/Gene/Fog/Storm/Ally/Conquest), and Master AI.
    {
        // 1) Staged Freeze Rework (0.8s warning -> 2.5s solid w/ struggle break -> chill -> 8s resist)
        S f(bytes.data(),2,1,9219,10,false);
        auto& s=*f.game;auto& b=*s.items;b.nextWave=INT_MAX;
        for(auto& a:f.army)a.pilot=false;
        f.advance(2);
        b.freezeEnemies(s,0,I::FREEZE_MS);
        check(b.freezePhase(1)==1&&b.freezeSpeedPercent(1)==75,"v219 freeze warning phase"+why);
        check(f.facts(1)[601]==1,"v219 facts freeze warning"+why);
        f.advance(120); // +840ms -> inside solid phase
        check(b.freezePhase(1)==2&&b.freezeSpeedPercent(1)==0,"v219 freeze solid phase"+why);
        int remBefore=b.freezeSolidRemain(1);
        check(f.act(S::STRUGGLE_ICE,0,0,0,1)>0&&b.freezeBrokenMs[1]==I::FREEZE_BREAK_STEP_MS,"v219 struggle break ice"+why);
        check(b.freezeSolidRemain(1)==remBefore-I::FREEZE_BREAK_STEP_MS,"v219 struggle shaved solid time"+why);
        // Repeat struggles with cooldown gaps up to cap 1000ms
        for(int k=0;k<4;k++){f.advance(34);f.act(S::STRUGGLE_ICE,0,0,0,1);}
        check(b.freezeBrokenMs[1]==I::FREEZE_BREAK_CAP_MS,"v219 struggle cap 1000ms"+why);
        f.advance(140); // solid should now have transitioned to chill (phase 3, 42% speed)
        check(b.freezePhase(1)==3&&b.freezeSpeedPercent(1)==42,"v219 freeze chill phase"+why);
        verify(f);
    }
    {
        // 2) Balanced Item Pool (opts=4 -> start=4010)
        S f(bytes.data(),3,1,9220,4010,false);
        auto& s=*f.game;auto& b=*s.items;
        check(f.balancedItems&&(f.modesFlags&ModesExt::FLAG_BALANCED_ITEMS),"v219 balanced flag"+why);
        for(int w=0;w<12;w++){
            for(auto& p:b.pickups)p=I::Pickup{};
            b.elapsed=15000+w*12000;
            b.nextWave=b.elapsed;
            b.begin(s);
            for(const auto& p:b.pickups){
                if(p.kind<0)continue;
                check(p.kind!=I::RESET&&p.kind!=I::DEATH&&p.kind!=I::FREEZE&&p.kind!=I::ACTIVE_EVAPORATE,
                      "v219 banned item in balanced pool"+why);
            }
        }
        verify(f);
    }
    {
        // 3) Draw-Guard ("画地为牢") + Quick Formations + Tactical Modes (King+Gene+Storm+Ally+Conquest) + Master AI
        // opts = 8(king)+16(gene)+64(storm)+128(ally)+512(conquest) = 728 -> start = 728010
        S f(bytes.data(),4,3,9221,728010,false);
        auto& s=*f.game;
        check(f.level==3&&f.kingMode&&f.geneMode&&f.stormMode&&f.allyMode&&f.conquestMode,"v219 mode flags"+why);
        check(s.allied(0,1)&&s.allied(2,3)&&!s.allied(0,2),"v219 2v2 alliances"+why);
        check(s.modes&&s.modes->findKing(s,0)!=nullptr,"v219 king spawned"+why);
        check(f.act(S::CHOOSE_GENE,ModesExt::GENE_SIPHON,0,0,0)>0&&s.modes->genes[0]==ModesExt::GENE_SIPHON,"v219 gene choice"+why);
        check(f.act(S::FORMATION,2,0,0,0)>0&&f.army[0].groups==3,"v219 concave 3-wing formation"+why);
        check(f.act(S::WAYPOINT_PATH,f.W/2-80,f.H/2-60,0,0)>0&&f.act(S::WAYPOINT_PATH,f.W/2+20,f.H/2-60,4,0)>0&&f.act(S::WAYPOINT_PATH,f.W/2-40,f.H/2,8,0)>0,"v219 draw-guard loop"+why);
        check(f.army[0].unit[0].fortified&&f.facts()[629]!=0&&f.facts()[758]>0,"v219 fortified state in facts"+why);
        f.advance(200);
        auto v=f.facts();
        check(v.size()==size_t(v[63]+2*v[18])&&v[615]>0&&v[632]==S::CONQUEST_TARGET&&v[826]==v[827],"v219 facts layout intact"+why);
        verify(f);
    }
    {
        // 4) Fog of War hides distant enemy drops cleanly
        S f(bytes.data(),2,3,9222,32010,false);
        check(f.fogMode,"v219 fog flag"+why);
        f.advance(20);
        auto v=f.facts(0);
        check(v.size()==size_t(v[63]+2*v[18])&&v[18]<f.count(0)+f.count(1),"v219 fog conceals distant rival"+why);
        verify(f);
    }
    {
        S f(bytes.data(),3,1,448,10,true);
        auto& s=*f.game;auto& b=*s.items;b.nextWave=INT_MAX;
        f.gearEnabled=false;
        for(auto& a:f.army)a.pilot=false;
        f.advance(2);
        check(f.act(S::CAST,0)>0&&f.span==5000,"gear"+why);
        f.advance(714);
        auto view=f.facts();
        check(view[59]==2&&view[671]==2,"gear ended early"+why);
        f.advance(1);view=f.facts();
        check(!view[59]&&!view[671]&&view[670]<0,"gear left behind"+why);
    }
    {
        S f(bytes.data(),3,1,857,10,true);
        auto& s=*f.game;auto& b=*s.items;b.nextWave=INT_MAX;
        for(auto& a:f.army)a.pilot=false;
        f.advance(2);
        const auto dest=f.chart(f.dock[1].pos);
        const auto point=f.physical(dest);
        check(S::dist(dest,{f.W/2,f.H/2})>10000,"remote target required"+why);
        auto aim=[&](int k){return f.act(k,dest.x,dest.y);};
        b.stock[0][2]=2;
        check(f.act(S::PLACE_HOLE,-1,-1)<0&&f.act(S::PLACE_HOLE,f.W,f.H/2)<0
            &&f.act(S::PLACE_HOLE,0,0)<0&&f.act(S::PLACE_HOLE,f.W/2,f.H)<0,"accepted miss"+why);
        check(aim(S::PROBE_HOLE)==1&&!b.blackHoleActive()&&b.stock[0][2]==2,"probe consumed charge"+why);
        auto& q=b.pickups[0];q.kind=I::QUARRY;q.x=point.x;q.y=point.y;
        check(aim(S::PROBE_HOLE)<0&&aim(S::PLACE_HOLE)<0&&!b.blackHoleActive()&&b.stock[0][2]==2,"occupied while aiming"+why);
        q.kind=-1;
        b.freezeEnemies(s,1,100);
        check(aim(S::PLACE_HOLE)<0&&b.stock[0][2]==2,"frozen cast"+why);
        b.thaw(s,0,5000);
        check(aim(S::PLACE_HOLE)>0&&aim(S::PLACE_HOLE)<0&&b.stock[0][2]==1&&f.army[0].use[2]==1,"charge accounting"+why);
        check(b.holeX==point.x&&b.holeY==point.y&&b.last.x==point.x&&b.last.y==point.y,"displaced centre"+why);
        auto view=f.facts(2);
        check(view[29]==8000&&view[32]==1500&&view[598]==dest.x&&view[599]==dest.y,"radar point"+why);
        check(b.pulling(0)&&b.pulling(1)&&b.pulling(2),"sides"+why);
        b.stock[0][1]=1;
        check(f.act(S::ACTIVE,1)>0&&!b.pulling(0)&&b.pulling(2),"escape"+why);
        for(int j=0;j<214;++j)b.begin(s);
        auto it=std::find_if(s.dots.begin(),s.dots.end(),[&](Dot* d){return d->team==1&&S::dist({d->x,d->y},point)<=36;});
        check(it!=s.dots.end(),"no units at remote core"+why);
        check(!b.pull(s,**it)&&!b.holeAbsorbed,"suction during warning"+why);
        b.begin(s);
        check(b.pull(s,**it)&&b.holeAbsorbed==1,"no suction at remote core"+why);
        s.dots.erase(it);
        for(int i=215;i<1142;i++)b.begin(s);
        check(b.blackHoleActive()&&b.holeUntil-b.elapsed==6,"vortex ended early"+why);
        b.begin(s);view=f.facts();
        check(!b.blackHoleActive()&&!view[598]&&!view[599]&&!b.holeExempt[0],"stale well"+why);
        verify(f);
    }
    {
        // 5) Classic-style 10-finger simultaneous balanced splitting!
        S f(bytes.data(),2,1,9223,0,false);
        for(auto& a:f.army)a.pilot=false;
        for(int fi=0;fi<10;fi++){
            int fx=160+fi*95,fy=180+(fi%2)*320;
            check(f.act(S::FINGER_TOUCH,fx,fy,16|fi,0)>0,"v219 10-finger touch down"+why);
        }
        auto v=f.facts(0);
        check(v[640]==1023&&v[641]==10,"v219 10-finger mask & count"+why);
        int perSlot[10]={};
        for(const Dot* d:f.game->dots)if(d->team==0&&d->fingerSlot>=0&&d->fingerSlot<10)perSlot[d->fingerSlot]++;
        for(int fi=0;fi<10;fi++)check(perSlot[fi]==f.count(0)/10,"v219 10-finger exact equal partition"+why);
        f.advance(40);
        // Lift fingers 9..1, leaving only finger 0 -> cleans up multi-finger back to unified army
        for(int fi=9;fi>=1;fi--)check(f.act(S::FINGER_TOUCH,0,0,fi,0)>0,"v219 10-finger lift"+why);
        check(f.facts(0)[641]==1,"v219 single finger remaining"+why);
        check(f.act(S::FINGER_TOUCH,0,0,0,0)>0&&f.facts(0)[641]==0,"v219 all fingers lifted"+why);
        verify(f);
    }
    std::cout<<"16 timed pickups, three powers, gear, 10-finger split and targeted vortex OK on "<<id<<"\n";
}
