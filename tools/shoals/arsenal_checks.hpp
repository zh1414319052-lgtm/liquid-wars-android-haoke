// SPDX-License-Identifier: GPL-3.0-or-later
// Isolate each pickup from random waves without replacing the core contact,
// event, timing, targeting, stock or cancellation rules.
static void run_powers(int id) {
    using I=Items;
    auto raw=readBay(id);
    for(int n=0;n<23;n++){
        S f(raw.data(),3,1,8218+n,10,false);
        auto& s=*f.game;auto& b=*s.items;
        check(f.act(S::TRY_ITEM,n)==-1&&f.act(S::DEMO,1)==-1,"free item outside practice");
        check(f.act(S::ACTIVE,0)<0,"no starting power");
        b.nextWave=INT_MAX;
        auto p=f.dock[0].pos;
        auto& q=b.pickups[0];q.kind=n;q.x=p.x;q.y=p.y;
        // Keep the formation in contact without moving, through shrinkage.
        // Even 100 healthy units may spend at most four bites per tick.
        const std::string why="pickup "+std::to_string(n);
        for(int i=1;i<=300;++i){
            b.begin(s);b.end(s);
            if(i<300)check(q.kind==n&&q.hp==1200-i*4&&q.damage[0]==i*4,why+" bite budget");
        }
        check(q.kind<0,why+" unfinished after 2100ms");
        f.advance(1);
        if(n==I::RESET){
            check(f.era==1&&b.warmup>2990&&f.clock==0&&f.army[0].grabs==0,"reset state");
            check(f.act(S::ORDER,10,10)<0,"command during regroup");
            check(!f.events.empty()&&f.events.back().kind==S::RESET,"rewind effect");
            verify(f);continue;
        }
        const auto& actor=f.army[0];
        check(actor.grabs==1&&actor.lastLoot>=2100,why+" statistics");
        check(!f.events.empty()&&f.events.front().kind==S::CACHE&&f.events.front().item==n,why+" feedback");
        const auto center=f.chart(f.featuresAt[0].pos);
        const int stock=n==I::DEATH?3:n-I::COUNT;
        if(stock>=0){
            auto view=f.facts();
            check(view[48+stock]==1&&view[52+stock]==0,why+" was not stored");
            check(f.count(1)==100&&!b.blackHoleActive()&&!b.active(1,I::FREEZE),"power fired on pickup");
            if(n==I::ACTIVE_CLEANSE)b.freezeEnemies(s,1,I::FREEZE_MS);
            check(f.act(S::ACTIVE,stock)==1&&b.stock[0][stock]==0&&actor.use[stock]==1,why+" use");
            if(stock==0)check(b.active(1,I::FREEZE)&&b.active(2,I::FREEZE)&&!b.active(0,I::FREEZE),"freeze targets");
            if(stock==1)check(!b.active(0,I::FREEZE)&&b.immunity[0]==f.clock+5000,"cleanse immunisation");
            if(stock==2)check(b.pulling(0)&&b.pulling(1)&&b.pulling(2),"well failed to affect all armies");
            if(stock==3)check(f.count(1)==50&&f.count(2)==50&&f.count(0)==100,"evaporation targets");
            const int hold[]={30000,8000,0,45000};
            check(b.ready[0][stock]==f.clock+hold[stock],"cooldown");
            for(int i=0;i<14;i++)b.grant(s,0,n,p.x,p.y);
            check(!b.pickupAllowed(0,n)&&b.stock[0][stock]==I::STOCK_CAP,"cap");
            check(f.act(S::ACTIVE,stock)<0&&b.stock[0][stock]==I::STOCK_CAP,"invalid cast spent stock");
        }else if(n==I::DOUBLE){
            check(f.count(0)==125,"growth");
        }else if(n==I::TELEPORT){
            check(b.pending[0]==n&&f.act(S::RESOLVE,0,0)<0&&b.pending[0]==n,"failed teleport loses card");
            check(f.act(S::RESOLVE,center.x,center.y)>0&&!b.pending[0],"teleport rejected");
            check(S::dist(actor.center,f.featuresAt[0].pos)<225&&f.count(0)==100,"landing point");
        }else if(n==I::FRIEND){
            check(b.pending[0]==n&&f.act(S::RESOLVE,0)<0&&b.pending[0]==n,"truce with self");
            check(f.act(S::RESOLVE,2)>0&&b.truceUntil==f.clock+5000&&s.allied(0,2)&&!s.allied(0,1),"truce targeting");
        }else if(n==I::FREEZE){
            check(b.active(1,n)&&b.active(2,n)&&!b.active(0,n),"instant freeze");
        }else{
            check(b.active(0,n)&&b.until[0][n]==2100+I::EFFECT_MS,why+" duration");
            if(n==I::INVISIBLE){
                auto view=f.facts(1);
                check(f.hidden(1,0)&&view[66]&&!view[82]&&!view[83]&&view[18]==200,"cloak leaked position");
                check(f.act(S::TRACK,0,0,0,1)<0,"tracked invisible force");
            }
        }
        verify(f);
    }
    // Exercise each counter against its paired effect with the actual
    // local controller. Additional troops verify the scope of each effect.
    const int powers[]={I::DOUBLE,I::QUARRY,I::FREEZE,I::TELEPORT,I::RESET,I::PHASE,I::INVINCIBLE,I::DEATH,I::FRIEND,I::INVISIBLE};
    const int counters[]={I::ANTIGROW,I::ROCKSEAL,I::THAW,I::ANCHOR,I::CAUSAL,I::PHASENAIL,I::SHATTER,I::WARD,I::LIBERTY,I::REVEAL};
    for(int i=0;i<10;++i){
        S f(raw.data(),3,1,382+i,10,true);
        auto& b=*f.game->items;
        f.advance(2);
        int a=powers[i],c=counters[i];
        const std::string why="counter "+std::to_string(c);
        auto grant=[&](int n,int t){check(f.act(S::TRY_ITEM,n,t)>0,why+" grant");};
        if(c==I::THAW||c==I::PHASENAIL||c==I::SHATTER||c==I::REVEAL||c==I::LIBERTY){
            grant(a,0);
            if(c==I::LIBERTY)check(f.act(S::RESOLVE,1)>0,"truce initial");
        }
        grant(c,1);
        grant(a,0);
        if(c==I::ANTIGROW)check(f.count(0)==100,why);
        if(c==I::ROCKSEAL||c==I::PHASENAIL||c==I::SHATTER||c==I::REVEAL)check(!b.active(0,a),why);
        if(c==I::THAW)check(!b.active(1,a)&&b.active(2,a),why);
        if(c==I::ANCHOR){
            auto p=f.chart(f.featuresAt[0].pos);
            check(f.act(S::RESOLVE,p.x,p.y)<0&&b.pending[0]==I::TELEPORT,why);
        }
        if(c==I::CAUSAL)check(!b.epoch&&!b.warmup,why);
        if(c==I::WARD)check(f.act(S::ACTIVE,3)>0&&f.count(1)==100&&f.count(2)==50&&!b.active(1,c),why);
        if(c==I::LIBERTY)check(!f.game->allied(0,1)&&f.act(S::RESOLVE,1)<0&&b.pending[0]==I::FRIEND,why);
        verify(f);
    }
    std::cout<<"23 pickups, four stored abilities and ten counter pairs OK on "<<id<<"\n";
}

// Both rifts in each arena must actually warn, activate and expire. Check
// the controller-boundary timers and real physical effects in a second run.
static void run_switches(int id){
    auto raw=readBay(id);
    std::string tag="chart "+std::to_string(id)+" ";
    int weather=-1,relic=-1;
    {
        S f(raw.data(),2,1,188,3010,false);
        check(f.act(S::DEMO,1)<0&&f.act(S::CAST,0)<0,tag+"outside lab");
        f.advance(1920);
        auto z=f.facts();
        check(!z[4]&&!z[5]&&!z[57]&&!z[636]&&!z[646]&&!z[666]&&!z[680],tag+"disabled");
        verify(f);
    }
    {
        S f(raw.data(),3,1,719,10,true);
        auto& s=*f.game;
        auto& b=*s.items;
        b.nextWave=INT_MAX;
        weather=f.weather;relic=f.relic;
        // Observe the two schedules without disturbing either timer.
        int counts[2][3]={},prior[2]={};
        const int until=10400+f.period/2+f.warn+f.life+150;
        while(f.clock<until){
            f.advance(10);
            check(f.winner==S::RUNNING,tag+"unexpected finish");
            for(int j=0;j<2;++j){
                const auto& z=f.trap[j];int start=10400+j*f.period/2;
                int lapse=(f.clock-start)%f.period;
                int phase=f.clock<start?0:lapse<f.warn?1:lapse<f.warn+f.life?2:0;
                check(z.phase==phase&&z.remain>0,tag+"anticipation");
                if(z.phase!=prior[j]){
                    check(phase==(prior[j]+1)%3,tag+"warning skipped");
                    counts[j][phase]++;prior[j]=phase;
                }
            }
        }
        for(const auto& pair:counts)for(int times:pair)check(times>0,tag+"incomplete cycle");
        verify(f);
    }
    {
        S f(raw.data(),3,1,18733,10,true);
        auto& s=*f.game;auto& b=*s.items;
        auto& a=f.army[0];a.tool=0;
        b.nextWave=INT_MAX;
        check(f.act(S::CAST,0)<0,tag+"empty stock");
        // Narrow the final bite to a physical contact in the home school.
        for(int j=0;j<2;j++){
            auto& q=b.charms[j];
            q.kind=Items::DOUBLE;q.hp=1;q.x=a.center.x;q.y=a.center.y;
            f.advance(1);
            check(a.tool==j+1&&q.kind<0&&f.stash[j].ready>f.clock,tag+"gear capture");
            check(f.count(0)==100&&a.grabs==j+1&&b.stock[0][0]==0,tag+"foreign item effect");
        }
        check(f.act(S::CAST,-1)<0&&f.act(S::CAST,2)<0&&a.tool==2,tag+"out of bounds");
        b.freezeEnemies(s,1,500);
        check(f.act(S::CAST,0)<0&&a.tool==2,tag+"frozen");
        b.thaw(s,0,501);
        check(f.span==5000&&f.act(S::CAST,0)==1&&a.tool==1&&a.special==f.clock+f.span,tag+"use");
        check(f.act(S::CAST,0)<0&&a.tool==1,tag+"same target");
        check(f.act(S::CAST,1)==1&&!a.tool,tag+"other target");
        check(f.act(S::CAST,0)<0&&a.relics==2&&a.casts==2,tag+"depletion");
        auto z=f.facts();
        for(int k:{664,678})check(z[k+6]==0&&z[k+7]==f.span,tag+"ownership");
        switch(relic){
        case S::LIFT:check(z[44]==f.span,tag+"lift");break;
        case S::GUARD:check(z[44]==f.span&&z[45]==f.span,tag+"guard");break;
        case S::REPAIR:check(z[45]==f.span,tag+"repair");break;
        case S::SPRINT:case S::QUICKEN:check(z[43]==f.span,tag+"dash");break;
        case S::BEAM:case S::WARDEN:check(z[42]==f.span,tag+"vision");break;
        case S::SPRAY:check(z[45]==5000,tag+"spray");break;
        case S::HIDE:check(f.hidden(1,0)&&!f.hidden(0,0),tag+"vanish");break;
        }
        f.advance((f.span+140)/7);
        auto v=f.facts();
        check(!v[59]&&v[670]<0&&v[684]<0&&!v[671]&&!v[685],tag+"expired");
        verify(f);
    }
    std::cout<<id<<" hazards "<<weather<<" and relic "<<relic<<" two warnings, two activations, two pickups, casts, expiry and opt-out OK\n";
}
