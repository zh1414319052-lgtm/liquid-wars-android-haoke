// SPDX-License-Identifier: GPL-3.0-or-later
// Pick a visual anchor for the local camera. This is never an AI objective,
// a collision centre, a steering input, or a teleport destination.
void Shoal::frameSchools(){
    constexpr int X=30,Y=18,S=X+1,A=S*(Y+1);
    auto index=[](int team,int group){return team*WINGS+group;};
    bool split[TEAMS]={};
    int liveGroups=0;
    int slots[TEAMS*WINGS]={};
    for(int t=0;t<teams;t++){
        auto& a=army[t];
        split[t]=count(t)>0&&(a.boxMax.x-a.boxMin.x>size(168)||a.boxMax.y-a.boxMin.y>size(92));
        for(int j=0;j<a.groups;j++){
            auto& g=a.unit[j];
            if(split[t]&&g.size>1)slots[index(t,j)]=++liveGroups;
            else {g.cameraAnchor=g.center;g.bodies=g.size;}
        }
    }
    if(!liveGroups)return;
    // Only dispersed groups need the extra pass. One summed-area table
    // holds counts and first moments at 40-unit spacing for each group.
    const int cells=liveGroups*A;
    if(int(frames.size())<cells)frames.resize(cells);
    std::fill_n(frames.begin(),cells,CellMoment{});
    for(const auto* d:game->dots){
        const int t=d->team;
        if(!split[t])continue;
        const int slot=slots[index(t,d->squad<army[t].groups?d->squad:0)];
        if(!slot)continue;
        int x=d->x*X/w+1,y=d->y*Y/h+1;
        auto& a=frames[(slot-1)*A+y*S+x];
        ++a.count;a.x+=d->x;a.y+=d->y;
    }
    for(int t=0;t<teams;t++)if(split[t])for(int k=0;k<army[t].groups;k++){
        const int slot=slots[index(t,k)];
        if(!slot)continue;
        auto& g=army[t].unit[k];
        auto* bins=frames.data()+(slot-1)*A;
        for(int y=1;y<=Y;y++){
            CellMoment row{};
            for(int x=1;x<=X;x++){
                auto& a=bins[y*S+x];const auto& b=bins[(y-1)*S+x];
                row.count+=a.count;row.x+=a.x;row.y+=a.y;
                a={row.count+b.count,row.x+b.x,row.y+b.y};
            }
        }
        int record=-1;long long bestTravel=0;
        Pt chosen=g.center;int bodies=g.size;
        for(int y=3;y<=Y;y++)for(int x=5;x<=X;x++){
            auto& a=bins[y*S+x];auto& b=bins[(y-3)*S+x];
            auto& c=bins[y*S+x-5];auto& d=bins[(y-3)*S+x-5];
            int n=a.count-b.count-c.count+d.count;
            if(!n||n*141<record)continue;
            Pt p{(a.x-b.x-c.x+d.x)/n,(a.y-b.y-c.y+d.y)/n};
            // Keep an almost equally populated lobe in view instead of
            // switching on every single capture across a fork.
            const int extra=!g.bodies?0:near(p,g.cameraAnchor,62)?41:near(p,g.cameraAnchor,118)?14:0;
            const int score=n*(100+extra);
            const long long travel=dist(p,g.center)+2LL*dist(p,g.bodies?g.cameraAnchor:g.center);
            if(score>record||(score==record&&travel<bestTravel)){
                record=score;bestTravel=travel;chosen=p;bodies=n;
            }
        }
        g.cameraAnchor=chosen;g.bodies=bodies;
    }
}
