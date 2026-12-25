// SPDX-License-Identifier: GPL-3.0-or-later
// Deliberately small contact graphs on a real chart. Exercise the kernel,
// including concealment, interrupts and deletion of an active relay anchor.
void run_circuits(int id){
    auto bytes=readBay(id);
    const int tests=id==50?20:14;
    for(int test=0;test<tests;++test){
        S f(bytes.data(),3,1,402130,10,true);
        auto& s=*f.game;auto& bag=*s.items;
        s.field.clear();
        for(auto* d:s.dots)delete d;
        s.dots.clear();
        for(int i=0;i<3;i++)s.players[i].score=0;
        auto mk=[&](S::Pt spot,int team){
            check(f.safe(spot)&&!s.field[spot.x][spot.y],"cell not free");
            Dot* d=new Dot(spot.x,spot.y,team);
            s.dots.push_back(d);s.field[spot.x][spot.y]=d;
            s.players[team].score++;return d;
        };
        S::Pt p=f.featuresAt[0].pos;
        bag.elapsed=f.clock=700;
        int dir=test>=8?(test-8)%6:0;
        if(test>=14)f.army[0].special=bag.elapsed+1300;
        auto* a=mk(p,0);
        auto* first=mk(S::hex(p,dir),1);first->health=1;
        auto pos=S::hex({first->x,first->y},dir);
        for(int k=0;k<9;k++){
            if(k||test!=1)mk(pos,test==2&&k==0?2:1);
            check(S::dist(S::hex(S::hex(pos,dir),(dir+3)%6),pos)==0,"asymmetric edge");
            pos=S::hex(pos,dir);
        }
        const int total=int(s.dots.size());
        f.bite(*a,*first,dir);
        check(first->team==0&&f.active.size()==1,"seed conversion");
        check(f.cascadeHits==0,"jumped before delay");
        if(test==3)bag.until[1][Items::INVINCIBLE]=7777;
        if(test==4){bag.truceA=0;bag.truceB=1;bag.truceUntil=9001;}
        if(test==5)bag.until[0][Items::FREEZE]=8386;
        if(test==6){
            s.field[first->x][first->y]=nullptr;
            delete first;s.dots.erase(s.dots.begin()+1);s.players[0].score--;
        }
        if(test==7)first->relayTag=0;
        for(int j=0;j<72;j++){
            bag.elapsed+=7;f.clock=bag.elapsed;f.relay();
            if(j<6)check(f.cascadeHits==0,"early relay");
            if(j==6&&(test==0||test>=8))check(f.cascadeHits==1,"not on seventh tick");
        }
        int expect=test>=14?8:(test==0||test>=8?4:0);
        check(f.cascadeHits==expect,"escaped range "+std::to_string(test));
        auto frame=f.facts();
        check(frame[131]==expect&&frame[143]==expect,"personal circuit not recorded");
        check(frame[211]==0&&frame[223]==0,"wrong team credited");
        check(frame[20]==expect&&f.longest==expect,"incorrect circuit maximum");
        check(f.count(0)==2+expect-(test==6),"charge count");
        check(f.count(0)+f.count(1)+f.count(2)==total-(test==6),"mass");
        check(!f.active.size(),"unfinished charge");
        verify(f);
    }
    std::cout<<tests<<" circuits passed including six orientations, delay, gap, third party, invincibility, truce, freeze, deletion and recapture."<<std::endl;
}

void run_wells(int id){
    auto bytes=readBay(id);
    for(int seed=310;seed<368;seed++){
        S f(bytes.data(),seed%5+2,1,seed,10,false);
        f.advance(324);
        for(auto& p:f.game->items->pickups){
            check(p.kind!=Items::ACTIVE_BLACK_HOLE&&p.kind!=Items::ACTIVE_EVAPORATE&&p.kind!=Items::DEATH,"unsafe opening");
        }
        verify(f);
    }
    for(int test=0;test<4;test++){
        S f(bytes.data(),2,1,41239,10,true);
        auto& s=*f.game;auto& bag=*s.items;
        s.field.clear();
        for(auto* d:s.dots)delete d;
        s.dots.clear();
        for(int i=0;i<2;++i)s.players[i].score=0;
        auto mk=[&](S::Pt spot,int team){
            check(f.safe(spot)&&!s.field[spot.x][spot.y],"well test requires open centre lane");
            Dot* d=new Dot(spot.x,spot.y,team);
            s.dots.push_back(d);
            s.field[spot.x][spot.y]=d;
            s.players[team].score++;
        };
        // The first charts have an open centre. On a wide one look for level
        // ground beside the heart. A cell is as large there as on a first chart.
        auto mid=S::Pt{f.w/2,f.h/2};
        int side=1;
        const bool wide=f.W>S::BASE_W;
        const auto px=[&](int n){return wide?n*side:n;};
        if(wide){
            // Level ground first, then a lane with a ramp in it.
            int best=INT_MAX;
            for(int pass=0;pass<3&&best==INT_MAX;pass++)
            for(int y=20;y<f.h-20;y+=5)for(int x=20;x<f.w-20;x+=5)for(int q:{1,-1}){
                const int rank=S::dist({x,y},f.featuresAt[0].pos);if(rank>=best)continue;
                bool open=true;const int level=f.height({x,y});
                for(int v=-6;v<=6&&open;v+=2)for(int u=-86;u<=110&&open;u++){
                    const S::Pt at{x+u*q,y+v};
                    open=at.x>2&&at.x<f.w-2&&at.y>2&&at.y<f.h-2&&f.safe(at)&&std::abs(f.height(at)-level)<9+36*pass;
                }
                if(open){best=rank;mid={x,y};side=q;}
            }
            check(best<INT_MAX,"no level ground for a well");
        }
        const auto eye=f.chart(mid);
        const auto go=[&](int n){return wide?eye.x+side*std::min(236,n-600):n;};
        for(int k=-3;k<=3;k++){
            for(int j=0;j<5;++j){
                mk({mid.x+px(test==0?0:test==1?27:74)+j*side,mid.y+k},0);
                mk({mid.x-px(77)-j*side,mid.y+k},1);
            }
        }
        f.advance(10);
        f.act(S::DEMO,1);
        f.act(S::ORDER,go(test==0?600:test==1?669:test==2?1020:738),eye.y);
        f.act(S::ORDER,wide?eye.x-side*190:156,eye.y,0,1);
        check((wide?f.act(S::PLACE_HOLE,eye.x,eye.y):f.act(S::ACTIVE,2))>0,"vortex cast");
        f.advance(210);
        check(f.count(0)==35&&f.count(1)==35&&bag.holeAbsorbed==0,"warning damages mass");
        f.advance(34);
        if(test!=3)f.act(S::ORDER,go(1030),eye.y);
        if(test==1){check(f.act(S::ACTIVE,1)>0,"cleanse");check(!bag.pulling(0)&&bag.pulling(1),"other force escaped");}
        f.advance(470);verify(f);
        check(bag.blackHoleActive(),"vortex ended early");
        std::cout<<test<<" after 4998ms "<<f.count(0)<<" / "<<f.count(1)<<" absorbed "<<bag.holeAbsorbed<<" centre "<<f.chart(f.army[0].center).x<<" cell "<<f.army[0].center.x<<" of "<<f.w<<" from "<<mid.x<<" mark "<<px(74)<<std::endl;
        if(test==0)check(f.count(0)<10,"core released pinned mass");
        if(test==1||test==2)check(f.count(0)==35,"outside escape lost mass");
        if(test==2)check((f.army[0].center.x-mid.x)*side>px(74)*side,"outer band unsteerable");
        if(test==3)check((f.army[0].center.x-mid.x)*side<px(74)*side,"no inward pull");
        // Cast on step 10 of the round, 714 steps ago. It lasts 1,143 steps.
        f.advance(428);
        check(bag.blackHoleActive(),"vortex ended before 8s");
        f.advance(1);
        check(!bag.blackHoleActive(),"vortex exceeded 8s");
        f.advance(763);
        check(!bag.blackHoleActive()&&!bag.pulling(1),"well timer");
        verify(f);
    }
    std::cout<<"58 openings and 4 well scenarios checked."<<std::endl;
}
