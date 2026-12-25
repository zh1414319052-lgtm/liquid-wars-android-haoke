// SPDX-License-Identifier: GPL-3.0-or-later
// Compare both follow targets in the very same running simulation. These
// are viewport statistics, not screenshots or rendered-frame timings.
void follow_test(S& f,int ms){
    struct Point {double x,y;};
    struct Metrics {
        long long visible=0,samples=0,thin=0,large=0;
        double travel=0,pct=0;
        Point focus{};
        void take(Point p,double height,int n,bool reset,bool damping=false){
            if(reset)focus=p;
            double dx=(p.x-focus.x)*.35208,dy=(p.y-focus.y)*.35208;
            if(damping){
                const double f=std::min(1.,height*2.08*.07/std::max(.00001,std::hypot(dx,dy)));
                dx*=f;dy*=f;
            }
            double stride=std::hypot(dx,dy)/height;
            focus.x+=dx;focus.y+=dy;travel+=stride;
            if(stride>.24)large++;
            samples+=n;
        }
        void report(const char* key) const{
            std::cout<<"\""<<key<<"\":["<<visible<<","<<samples<<","<<pct<<","<<thin<<","<<travel<<","<<large<<"]";
        }
    };
    int snapshots=0,frames=0,split=0,removed=0,empty=0;
    Metrics prev,next;
    const auto cv=[&](S::Pt p){auto v=f.chart(p);return Point{double(v.x),double(v.y)};};
    const double height=std::min(326.,(f.teams==2?162.:f.teams==3?184.:220.+(f.teams-4)*13.)*std::clamp(.89*std::sqrt(f.amount/1000.),1.,1.52));
    int seat=0;
    for(int n=0;n*70<ms&&f.winner==S::RUNNING&&f.count(0);n++){
        if(n==8||!n){
            auto at=cv(f.army[0].center);
            f.act(S::ORDER,int(at.x)+48,int(at.y)-11,0);
        }
        if(n==20||n==210){
            f.act(S::DIVIDE,n==20?2:3,5);
            seat=f.army[0].groups-1;
        }
        if(n==42||n==230)f.act(S::ORDER,f.W/2,f.H/2,seat);
        if(n==68||n==246||n==412){
            int target=1;
            for(int t=2;t<f.teams;t++)if(f.count(t)>f.count(target))target=t;
            f.act(S::TRACK,target,0,seat);
        }
        f.advance(10);
        if(!f.count(0)||f.winner!=S::RUNNING)break;
        auto& fleet=f.army[0];
        if(seat>=fleet.groups||!fleet.unit[seat].size)seat=0;
        for(int i=0;i<fleet.groups&&!fleet.unit[seat].size;i++)if(fleet.unit[i].size)seat=i;
        auto& g=fleet.unit[seat];
        if(!g.size)continue;
        check(g.bodies>0&&g.bodies<=g.size,"Invalid local cluster");
        auto goal=cv(g.goal);
        auto lead=[&](Point p,double frac){
            const double x=goal.x-p.x,y=goal.y-p.y;
            const double k=std::min(1.,height*frac/std::max(1.,std::hypot(x,y)));
            return Point{p.x+k*x,p.y+k*y};
        };
        Point old=cv(g.center),now=cv(g.cameraAnchor);
        prev.take(lead(old,.15),height,g.size,!frames);
        next.take(lead(now,.135),height,g.size,!frames,true);
        int a=0,b=0,actual=0;
        const auto inside=[&](const Point& p,const Point& v){
            return std::abs(p.x-v.x)<height*.95 && p.y>v.y-height*.38 && p.y<v.y+height*.329;
        };
        for(const auto* d:f.game->dots)if(!d->team&&(d->squad<fleet.groups?d->squad:0)==seat){
            Point p=cv(S::Pt{int(d->x),int(d->y)});
            a+=inside(p,prev.focus);b+=inside(p,next.focus);actual++;
        }
        // Enemy skill activations can remove particles *after* measure().
        // Keep display-to-simulation latency visible in the report. Count
        // only samples with a non-empty visible population in the denominator.
        if(actual!=g.size)removed++;
        if(!actual){empty++;continue;}
        ++frames;
        if(std::hypot(now.x-old.x,now.y-old.y)>.25*height)split++;
        prev.visible+=a;next.visible+=b;
        prev.pct+=double(a)/actual;next.pct+=double(b)/actual;
        prev.thin+=10*a<actual;next.thin+=10*b<actual;
        if(n%20==0){
            auto state=f.facts();
            int base=544+seat*3;
            check(state[base]==int(now.x)&&state[base+1]==int(now.y)&&state[base+2]==g.bodies,"Bad camera packet");
            auto trail=f.path(0,seat);
            check(trail.size()>=4&&trail[0]==int(now.x)&&trail[1]==int(now.y),"Guide detached from squad");
            for(int t=1;t<f.teams;t++)if(state[66+80*t])for(int k=0;k<9;k++)
                check(!state[544+t*9+k],"Concealed team exposed on map");
            snapshots++;
        }
    }
    std::cout<<"{\"map\":"<<f.number<<",\"sides\":"<<f.teams<<",\"start\":"<<f.seat<<",\"seed\":"<<f.seed<<",\"frames\":"<<frames<<",\"after_measure\":"<<removed<<",\"vanished\":"<<empty<<",\"split\":"<<split<<",\"packets\":"<<snapshots<<",\"state\":"<<f.digest()<<",";
    prev.report("centroid");std::cout<<",";next.report("cluster");std::cout<<"}\n";
}
