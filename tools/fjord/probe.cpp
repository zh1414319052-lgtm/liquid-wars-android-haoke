// SPDX-License-Identifier: GPL-3.0-or-later
#include "fjord.hpp"
#include <cstdio>
#include <cassert>
#include <fstream>
#include <iostream>
#include <vector>
HostAssets assets;HostAssets* acAssets=&assets;
void valid(Fjord& s){
    int cnt[2]={};
    auto& g=*s.game;
    for(auto* d:g.dots){
        assert(d&&d->team<2&&d->x<1200&&d->y<720&&d->squad<s.armies[d->team].groups);
        assert(g.field[d->x][d->y]==d&&!g.map->isWall(d->x,d->y));cnt[d->team]++;
    }
    assert(cnt[0]==g.players[0].score&&cnt[1]==g.players[1].score&&cnt[0]+cnt[1]==4800);
}
int main(int argc,char** argv){
    std::ifstream stream("app/src/main/assets/fjord/arena.bin",std::ios::binary);
    std::vector<uint8_t> data(std::istreambuf_iterator<char>(stream),{});
    assert(Fjord::valid(data.data(),int(data.size())));
    int side=argc>1?std::atoi(argv[1]):0;
    int mode=argc>2?std::atoi(argv[2]):0;
    int level=argc>3?std::atoi(argv[3]):1;
    int seed=argc>4?std::atoi(argv[4]):21701;
    Fjord s(data.data(),seed,side,level);
    int opening=argc>5?std::atoi(argv[5]):0;
    if(opening)assert(s.command(0,Fjord::OPENING,opening));
    auto aim=[&](int x,int y,int k=0){s.command(0,Fjord::ORDER,k,x,y);};
    if(mode==0)aim(968,337);
    if(mode==1||mode==2)aim(540,242);
    if(mode==3){s.command(0,Fjord::PARTITION,2);aim(968,337);aim(478,481,1);}
    if(mode==4)aim(478,481);
    if(mode==6||mode==7){
        s.command(0,Fjord::PARTITION,2,mode==6?30:50);aim(968,337);aim(478,481,1);
    }
    if(mode==8)aim(968,337);
    if(mode==9)aim(side?865:968,side?367:337);
    for(int i=0;i<1125&&s.winner==-1;i++){
        if(mode==2&&s.strain>300&&s.armies[0].anchors)s.command(0,Fjord::LOCK);
        if(mode==2&&s.clock==6880)aim(968,337);
        if(mode==3&&s.clock==6800)aim(968,337,1);
        if(mode==4&&s.clock==6880){s.command(0,Fjord::DASH);aim(968,337);}
        if(mode==6||mode==7){
            if(s.clock==(side?8800:6800))aim(968,337,1);
            if(s.clock==14400)s.command(0,Fjord::UNITE,0);
        }
        if(mode==9&&!(i%8)&&s.clock>4000){
            const auto& foe=s.armies[1].wings[0].center;
            if(foe.x>585||!side)aim(foe.x,foe.y);
        }
        if(mode>=6){
            if(s.strain>=320&&s.armies[0].anchors)s.command(0,Fjord::LOCK);
            if(s.armies[0].rush&&s.clock>=5040)s.command(0,Fjord::DASH);
        }
        s.advance(80);
        if(i%12==0||s.winner>=0){
            valid(s);
            auto& a=s.armies[0].wings[0];auto& b=s.armies[1].wings[0];
            std::printf("%5d  (%4d,%3d) (%4d,%3d) pop %4d/%4d | gate %4d %4d %4d %4d item %d %d hold %4d %5d | e %d\n",
            s.clock,a.center.x,a.center.y,b.center.x,b.center.y,s.game->players[0].score,s.game->players[1].score,s.load,s.strain,s.broken,s.locked,s.armies[0].anchors,s.armies[0].rush,s.claim,s.held,s.kind);
        }
    }
    std::printf("dual %d anchor %d rush %d peak %d conversions %d ",int(s.dualRoute),int(s.usedAnchor),int(s.usedSurge),s.peakClaim,int(s.snapshot()[99]));
    std::printf("winner %d reason %d time %d first %d shatters %d rescued %d picks %d used %d\n",s.winner,s.reason,s.clock,s.firstContact,s.shatters,s.rescued,s.armies[0].takes,s.armies[0].used);
}
