// SPDX-License-Identifier: GPL-3.0-or-later
#include "shoal.hpp"
#include <fstream>
#include <chrono>
#include <ctime>
#include <algorithm>
#include <iostream>
#include <cstring>
#include <stdexcept>
#include <cstdio>
HostAssets assets;HostAssets* acAssets=&assets;
using S=Shoal;
void check(bool ok,const std::string& what){if(!ok)throw std::logic_error(what);}
std::vector<uint8_t> readBay(int n){
    char name[90];std::snprintf(name,sizeof(name),"app/src/main/assets/shoals/bay%02d.bin",n);
    std::ifstream file(name,std::ios::binary);
    std::vector<uint8_t> raw(std::istreambuf_iterator<char>(file),{});
    check(S::valid(raw.data(),int(raw.size())),"Bad map "+std::to_string(n));
    check(!S::valid(raw.data(),int(raw.size()-1)),"short input");
    return raw;
}
void verify(S& f){
    int c[6]={};
    const auto& s=*f.game;
    for(auto* d:s.dots){
        check(d->team<f.teams&&d->x<f.w&&d->y<f.h&&d->health&&d->health<=MAX_HEALTH,"bad unit");
        check(d->squad<f.army[d->team].groups,"unassigned");
        check(s.field[d->x][d->y]==d,"overlap");
        if(s.map->isWall(d->x,d->y)&&!s.items->active(d->team,Items::PHASE)){
            std::cerr<<"stranded at "<<f.clock<<"ms t"<<int(d->team)<<" ("<<d->x<<","<<d->y<<") ";
            for(int j=0;j<f.teams;j++)std::cerr<<s.items->until[j][Items::PHASE]<<" ";
            std::cerr<<" activity "<<s.items->last.kind<<" at "<<s.items->last.at<<"\n";
            check(false,"wall");
        }
        c[d->team]++;
    }
    for(int t=0;t<f.teams;t++)check(f.count(t)==c[t],"score mismatch");
    int sum=0,best=0;
    for(int t=0;t<f.teams;t++){
        const auto& a=f.army[t];
        check(a.recordHops>=0&&a.recordHops<=8&&a.linked>=a.recordHops,"bad relay history");
        sum+=a.linked;best=std::max(best,a.recordHops);
    }
    check(sum==f.cascadeHits&&best==f.longest,"misattributed relay");
    if(f.clock==0)for(int t=0;t<f.teams;t++)check(c[t]==f.amount,"missing at start");

}
#include "circuit_checks.hpp"
#include "camera_checks.hpp"
#include "arsenal_checks.hpp"
#include "five_checks.hpp"
#include "detail_checks.hpp"
#include "terrace_checks.hpp"
// CPU time per render opportunity, not a phone FPS estimate. Exercise the
// native bridge in the same order as the display. Include empty, concealed,
// still and replay reads in the fingerprint without charging them to the
// time counters. This lets a renderer optimisation be checked bit for bit.
static void profile(S& game,int frames,bool audit){
    std::vector<uint8_t> rgba(game.plate());
    std::vector<int> visible;
    std::vector<double> physics,ipc,view;
    auto usec=[](std::clock_t start,std::clock_t stop){return 1000000.0*(stop-start)/CLOCKS_PER_SEC;};
    auto frameTime=[](std::vector<double>& times,int percentile){
        std::sort(times.begin(),times.end());
        return times[(times.size()-1)*percentile/100];
    };
    unsigned long long stamp=0;
    auto mix=[&](const uint8_t* bytes,size_t len){
        for(size_t j=0;j<len;++j)stamp=stamp*257ull+bytes[j];
    };
    game.act(S::PILOT,1);
    // Compare unoccupied regions and repeated reads at time zero too.
    if(audit){
        for(int i=0;i<2;++i){
            game.paint(rgba.data(),0,i==0);
            mix(rgba.data(),rgba.size());
        }
    }
    int ticks=0;
    for(int j=0;j<frames&&game.winner==S::RUNNING;j++){
        int n=(j+1)*1000/420-ticks;
        ticks+=n;
        auto a=std::clock();
        game.advance(n);
        auto b=std::clock();
        visible=game.facts();
        auto c=std::clock();
        game.paint(rgba.data());
        auto d=std::clock();
        physics.push_back(usec(a,b));
        ipc.push_back(usec(b,c));
        view.push_back(usec(c,d));
        if(audit||!(j%13)||j==frames-1){
            mix((const uint8_t*)visible.data(),visible.size()*sizeof(int));
            mix(rgba.data(),rgba.size());
        }
        if(!(j%157)){
            game.paint(rgba.data(),j%game.teams,true);
            mix(rgba.data(),rgba.size());
            game.paint(rgba.data());
        }
    }
    check(!physics.empty(),"no presentation");
    std::cout<<"field "<<game.number<<" parties "<<game.teams<<" units "<<game.amount
             <<" frames "<<physics.size()<<" elapsed_ms "<<game.clock<<" rules "<<game.digest()
             <<" frame_check "<<stamp<<" step_us "<<frameTime(physics,50)<<" "<<frameTime(physics,95)
             <<" facts_us "<<frameTime(ipc,50)<<" "<<frameTime(ipc,95)
             <<" pixels_us "<<frameTime(view,50)<<" "<<frameTime(view,95)<<"\n";
}
int main(int argc,char** argv){
    try{
        if(argc<3)return 2;
        int id=std::atoi(argv[1]),amount=std::atoi(argv[2]),seed=argc>3?std::atoi(argv[3]):21849;
        int seat=argc>4?std::atoi(argv[4]):0,level=argc>5?std::atoi(argv[5]):1;
        int length=argc>6?std::atoi(argv[6]):187000;
        std::string test=argc>7?argv[7]:"pilot";
        auto raw=readBay(id);
        auto start=std::chrono::steady_clock::now();
        S f(raw.data(),amount,level,seed,seat,test=="lab"||test=="spell"||test=="race"||test=="frame"||test=="sweep"||test=="frost");
        // Drive a second independent simulation over a test pipe. The CLI and
        // the pipe are desktop tools only and never shipped in the game.
        if(test=="peer"){
            if(argc<10||!f.joinRoom(std::atoi(argv[8]),std::atoi(argv[9])))return 3;
            std::cout<<int32_t(f.digest())<<std::endl;
            int ticks,n;
            while(std::cin>>ticks>>n){
                if(ticks<1||ticks>16||n<0||n>240||n%5)return 4;
                int ops[240];
                for(int i=0;i<n;i++)if(!(std::cin>>ops[i]))return 5;
                int code=f.roomFrame(ticks,ops,n);
                std::cout<<int32_t(f.digest())<<" "<<f.army[0].groups<<" "<<f.army[1].groups
                         <<" "<<f.clock<<" "<<code<<" "<<f.army[1].pilot<<std::endl;
            }
            return 0;
        }
        if(test=="circuit"){run_circuits(id);return 0;}
        if(test=="follow"){follow_test(f,length);return 0;}
        if(test=="arsenal"){run_powers(id);return 0;}
        if(test=="profile"||test=="audit"){profile(f,length,test=="audit");return 0;}
        if(test=="switches"){run_switches(id);return 0;}
        if(test=="wells"){run_wells(id);return 0;}
        if(test=="terrace"){terrace::run(id);return 0;}
        if(test=="timing"){run_five(id);return 0;}
        if(test=="details"){details::run(id,argc>8?argv[8]:"");return 0;}
        if(test=="legacy"){check_legacy_modes();return 0;}
        if(test=="spell"){
            int slot=argc>8?std::atoi(argv[8]):0;
            check(slot>=0&&slot<=3,"unknown power");
            f.act(S::DEMO,1);f.act(S::DEMO,2);
            // Same cold and cleanse sequence as the practice room.
            if(slot==1)f.act(S::TRY_ITEM,2,1,0);
            check(f.act(S::ACTIVE,slot)>0,"cast refused");
            f.advance(length);
            verify(f);
            auto data=f.facts();
            std::cout<<"[";
            for(size_t i=0;i<data.size();++i)std::cout<<(i?",":"")<<data[i];
            std::cout<<"]\n";
            return 0;
        }
        if(test=="sweep"){
            f.act(S::DEMO,5,argc>8?std::atoi(argv[8]):0);
            auto dump=[&](){
                auto scene=f.facts();
                std::cout<<"["<<f.steps;
                for(int word:scene)std::cout<<","<<word;
                std::cout<<"]\n";
            };
            // Search only normal, consecutive playing frames. Capturing a
            // frame must never change the result of the native match.
            f.advance(276);dump();
            for(int time=308;time<=length && f.winner==S::RUNNING;time+=32){
                f.advance(32);
                if(time>=404)dump();
            }
            verify(f);return 0;
        }
        if(test=="frame"||test=="frost"){
            f.act(S::DEMO,5,(test=="frame"&&argc>8)?std::atoi(argv[8]):0);
            for(int i=0;i<length;i+=197)f.advance(std::min(197,length-i));
            if(test=="frost"){
                check(f.act(S::DEMO,1)==1,"Cannot fill the practice stock");
                check(f.act(S::ACTIVE,0)==1,"Cannot cast in practice");
                f.advance(argc>8?std::atoi(argv[8]):62);
            }
            verify(f);
            auto scene=f.facts();
            std::cout<<"[";
            for(size_t i=0;i<scene.size();i++)std::cout<<(i?",":"")<<scene[i];
            std::cout<<"]\n";return 0;
        }
        if(test=="race"){
            for(int t=0;t<f.teams;t++)f.act(S::ORDER,f.W/2,f.H/2,0,t);
        }else if(test!="lab"&&test!="manual")f.act(S::PILOT,1);
        verify(f);
        int contacts[6]={},last=0;
        for(int step=0;step*S::TICK<length&&f.winner==S::RUNNING;step+=10){
            f.advance(10);
            if(step%150==0||f.winner!=S::RUNNING)verify(f);
            if(step%490==100){
                auto output=f.facts();
                check(output[62]+8*output[23]==output[63],"bad arc stride");
                check(output.size()==size_t(output[63]+2*output[18]),"bad cell stride");
                int visible=0;
                for(int j=0;j<f.teams;j++)if(!output[66+j*80])visible+=f.count(j);
                check(output[18]==visible,"invisible cells");
            }
            if(test=="trace"&&step%300==0){
                std::cerr<<f.clock<<" ";
                for(int t=0;t<f.teams;t++){
                    const auto& a=f.army[t];auto p=f.chart(a.center);auto q=f.chart(a.unit[0].goal);
                    std::cerr<<" #"<<t+1<<" "<<p.x<<","<<p.y<<">"<<q.x<<","<<q.y<<"+"<<a.lastLoot<<" ("<<f.count(t)<<")";
                }
                std::cerr<<std::endl;
            }
            for(int t=0;t<f.teams;t++){
                if(!contacts[t]&&f.army[t].conversions>0)contacts[t]=f.clock;
            }
            if(test=="race"&&std::all_of(contacts,contacts+f.teams,[](int x){return x>0;}))break;
            last=step;
        }
        verify(f);
        int elapsed=int(std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-start).count());
        std::cout<<"{\"id\":"<<id<<",\"teams\":"<<amount<<",\"seed\":"<<seed<<",\"seat\":"<<seat<<",\"level\":"<<level<<",\"time\":"<<f.clock<<",\"steps\":"<<f.steps<<",\"finish\":"<<f.finishType<<",\"winner\":"<<f.winner<<",\"epoch\":"<<f.era<<",\"digest\":"<<f.digest()<<",\"cost\":"<<elapsed<<",\"mode\":"<<f.weather<<",\"target\":"<<f.limit<<",\"edges\":"<<f.emitted<<",\"links\":"<<f.cascadeHits<<",\"farthest\":"<<f.longest<<",\"forces\":[";
        for(int t=0;t<f.teams;t++){
            const auto& a=f.army[t];
            if(t)std::cout<<",";
            std::cout<<"["<<f.count(t)<<","<<a.lastLoot<<","<<a.grabs<<","<<a.casts<<","<<a.conversions<<","<<contacts[t]<<","<<a.relics;
            for(int n:a.use)std::cout<<","<<n;
            std::cout<<"]";
        }
        std::cout<<"]}"<<std::endl;
        (void)last;
    }catch(std::exception& e){std::cerr<<e.what()<<std::endl;return 1;}
}
