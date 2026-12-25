// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once
// High ground. The liquid must really get onto the terraces, climbing must cost
// time, and holding the high side of a ramp must pay off for either colour.
namespace terrace {
using Cells=std::vector<S::Pt>;
S::Pt low(S& f,S::Pt from,int near,int far){
    // Roomy ground a storey below, at a given distance from a summit.
    S::Pt best{-1,-1};int score=INT_MAX;
    for(int y=12;y<f.h-12;y+=5)for(int x=12;x<f.w-12;x+=5){
        const int d=S::dist({x,y},from);
        if(d<near*near||d>far*far||f.height(from)-f.height({x,y})<60)continue;
        bool open=true;
        for(int j=-9;j<=9&&open;j+=3)for(int i=-9;i<=9&&open;i+=3)open=f.safe({x+i,y+j})&&std::abs(f.height({x+i,y+j})-f.height({x,y}))<4;
        if(open&&d<score){score=d;best={x,y};}
    }
    return best;
}
Cells summits(S& f,int want){
    Cells all,out;
    for(int y=14;y<f.h-14;y+=6)for(int x=14;x<f.w-14;x+=6){
        if(f.height({x,y})<68)continue;
        bool open=true;
        for(int j=-10;j<=10&&open;j+=5)for(int i=-10;i<=10&&open;i+=5)open=f.safe({x+i,y+j})&&f.height({x+i,y+j})>=68;
        if(open)all.push_back({x,y});
    }
    if(all.empty())return out;
    out.push_back(all[all.size()/2]);
    while(int(out.size())<want){
        int far=-1;S::Pt pick{};
        for(auto p:all){int d=INT_MAX;for(auto q:out)d=std::min(d,S::dist(p,q));if(d>far){far=d;pick=p;}}
        if(far<55*55)break;
        out.push_back(pick);
    }
    return out;
}
int near(S& f,int team,S::Pt at,int r){
    int n=0;for(auto* d:f.game->dots)n+=d->team==team&&S::dist({int(d->x),int(d->y)},at)<r*r&&std::abs(f.height({int(d->x),int(d->y)})-f.height(at))<24;return n;
}
// Time until half of a wing stands around the goal, or -1.
int walk(S& f,S::Pt to,int limit){
    const auto p=f.chart(to);f.act(S::ORDER,p.x,p.y,0);
    for(int t=0;t<limit;t+=140){f.advance(20);if(f.winner!=S::RUNNING)return -2;
        if(f.count(0)>=60&&near(f,0,to,f.size(120))*2>f.count(0))return t;}
    return -1;
}
void run(int id){
    auto raw=readBay(id);int reached=0,tall=0;double up=0,down=0;
    S first(raw.data(),2,1,5,0);
    auto goals=summits(first,5);check(!goals.empty(),"no terrace on "+std::to_string(id));
    for(auto g:goals){
        // A small wing, as the player has after a split, so that crowding on a
        // narrow deck does not hide whether the way up is open. The other
        // colour waits far from both ends.
        S f(raw.data(),2,1,5,0);details::calm(f);
        details::thin(f,0,420);details::thin(f,1,400);
        const auto foot=low(f,g,24,120);tall=std::max(tall,f.height(g)/2);
        if(foot.x<0)continue;
        S::Pt away=foot;int far=-1;
        for(int y=15;y<f.h-15;y+=9)for(int x=15;x<f.w-15;x+=9){const int d=std::min(S::dist({x,y},g),S::dist({x,y},foot));if(d>far&&f.safe({x,y})&&f.safe({x+9,y+9})&&f.safe({x-9,y-9})){far=d;away={x,y};}}
        details::gather(f,1,away,400);details::gather(f,0,foot,f.count(0));
        const int a=walk(f,g,60000);check(a>=0,"chart "+std::to_string(id)+": terrace out of reach at "+std::to_string(f.chart(g).x)+","+std::to_string(f.chart(g).y));
        const int b=walk(f,foot,60000);check(b!=-2&&a!=-2,"the other colour was in the way");check(b>=0,"chart "+std::to_string(id)+": no way down");
        reached++;up+=a;down+=b;verify(f);
    }
    check(reached>0,"no storey below a terrace on "+std::to_string(id));
    std::cout<<"Terraces on "<<id<<": "<<reached<<" of "<<goals.size()<<" climbed, top "<<tall<<", up "<<int(up/reached)<<" ms, down "<<int(down/reached)<<" ms";
    // Equal wings meet on a slope. Swap the colours to cancel their order.
    int high=0,under=0,rounds=0;
    for(auto g:goals)for(int side=0;side<2&&rounds<6;side++){
        S w(raw.data(),2,1,31+side,0);details::calm(w);
        const auto foot=low(w,g,24,120);if(foot.x<0)continue;
        details::thin(w,0,500);details::thin(w,1,500);
        details::gather(w,side,g,500);details::gather(w,1-side,foot,500);
        const auto p=w.chart(g),q=w.chart(foot);w.act(S::ORDER,p.x,p.y,0,1-side);w.act(S::ORDER,q.x,q.y,0,side);
        w.advance(1700);high+=w.count(side);under+=w.count(1-side);rounds++;
    }
    std::cout<<", holding the top "<<high<<" against "<<under<<" in "<<rounds<<"\n";
}
}
