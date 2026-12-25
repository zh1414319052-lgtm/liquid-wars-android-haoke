// SPDX-License-Identifier: GPL-3.0-or-later
// The CPU can only direct liquid, divide, eat and spend stored charges.
// It never receives a scripted capture, bonus mass or hidden enemy positions.
void Shoal::direct(int t){
    auto& s=*game;auto& bag=*s.items;auto& a=army[t];
    const int skill=(t==0&&!spectateMode&&level<2)?1:level;
    const bool master=skill>=3;
    int closest=-1,strong=-1,prey=-1,nearby=INT_MAX,large=0,quality=INT_MIN;
    Pt foe{};int chosenWing=0;
    auto range=[&](Pt p,Pt q){return (metric(p.x-q.x,p.y-q.y)*W)/w;};
    // How far something is worth walking grows with the chart. Fighting
    // distances do not: they stay in plain world units.
    const int stride=W>BASE_W||H>BASE_H?170:100;
    auto trek=[&](int gap){return gap*100/stride;};
    const int late=limit==INT_MAX?127000:limit/120*85;

    // Master AI picks an aggressive optimal gene when Gene mode is active.
    if(geneMode&&s.modes&&s.modes->genes[t]==ModesExt::GENE_NONE){
        int pickGene=master?(t%2?ModesExt::GENE_SIPHON:ModesExt::GENE_ROUT):ModesExt::GENE_MERCURY;
        s.modes->selectGene(s,t,pickGene);
    }

    for(int m=0;m<teams;m++){
        if(s.allied(t,m)||!count(m)||hidden(t,m))continue;
        if(count(m)>large){large=count(m);strong=m;}
        auto& b=army[m];
        for(int g=0;g<b.groups;g++){
            auto& target=b.unit[g];if(!target.size)continue;
            const int gap=range(a.unit[0].center,target.center);
            if(gap<nearby){closest=m;nearby=gap;}
            const int weakness=clip((count(t)-target.size)*100/std::max(1,amount),-130,115);
            int score=172-gap+weakness*(a.plan==1||master?2:1);
            if(gap<86)score+=124;
            if(a.unit[0].watch==m)score+=75;
            if(bag.active(m,Items::FREEZE))score+=182;
            if(bag.active(m,Items::INVINCIBLE))score-=320;
            if(a.plan==0&&gap<260)score+=67;
            // Biting downhill is easier. A careful rival looks for that.
            if(skill>=2&&gap<300)score+=clip(rise(target.center,a.unit[0].center,0),-72,72);
            if(kingMode&&master&&s.modes){
                if(const Dot* ek=s.modes->findKing(s,m)){
                    int kGap=range(a.center,{ek->x,ek->y});
                    if(kGap<240&&ek->kingHp<ek->kingMaxHp*7/10)score+=195;
                }
            }
            if(skill==0)score+=random(263);
            if(score>quality){quality=score;prey=m;foe=target.center;chosenWing=g;}
        }
    }
    const bool nearFight=nearby<117;
    auto use=[&](int j,int bx=-1,int by=-1){
        if(bag.stock[t][j]>0&&bag.ready[t][j]<=clock){
            const bool cast=bag.activate(s,t,++a.serial,j,bx,by)==Expedition::OK;
            if(cast){++a.casts;++a.use[j];}
            keepEvents();
            return cast;
        }
        return false;
    };
    if(bag.active(t,Items::FREEZE)||(bag.pulling(t)&&clock-bag.holeStart>750&&near(a.center,{bag.holeX,bag.holeY},485))){
        if(skill>0||random(3)==0)use(1);
    }
    // Active break-ice struggle when solid-frozen without Cleanse!
    if(bag.isFrozenSolid(t)){
        if(skill>=2)bag.struggleFreeze(t);
        return;
    }
    if(bag.pulling(t)){
        // An AI with no cleanse can try to steer away like a human. The
        // inward drift still overwhelms it inside the acceleration zone.
        if(skill!=0||random(3)==0)for(int j=0;j<a.groups;j++){
            auto p=a.unit[j].center;
            int dx=p.x-bag.holeX,dy=p.y-bag.holeY;
            if(!dx&&!dy)dx=t%2?-1:1;
            const int len=std::max(1,metric(dx,dy));
            aim(t,j,{clip(p.x+dx*size(208)/len,1,w-2),clip(p.y+dy*size(208)/len,1,h-2)});
        }
        return;
    }
    if(clock>1000&&actionTime[t]<=clock){
        bool used=false;
        if(strong>=0&&large>amount/3)used=use(3);
        if(!used&&nearby<(master?185:155))used=use(0);
        if(!used&&bag.stock[t][Items::BLACK_HOLE_SLOT]>0&&!bag.blackHoleActive()){
            if(master){
                // Master AI aims manual Black Hole directly onto the densest non-allied enemy cluster!
                int bestMass=0;Pt holeTarget{-1,-1};
                for(int m=0;m<teams;m++){
                    if(s.allied(t,m)||!count(m)||hidden(t,m))continue;
                    for(int g=0;g<army[m].groups;g++){
                        const auto& u=army[m].unit[g];
                        if(u.size<bestMass||u.size<std::max(80,amount/4))continue;
                        if(!bag.canPlaceHole(s,u.center.x,u.center.y))continue;
                        if(near(a.center,u.center,165)&&bag.stock[t][1]<=0)continue;
                        bestMass=u.size;holeTarget=u.center;
                    }
                }
                if(holeTarget.x>=0)used=use(Items::BLACK_HOLE_SLOT,holeTarget.x,holeTarget.y);
            }else if(strong>=0&&near(army[strong].center,featuresAt[0].pos,277)&&
               (!near(a.center,featuresAt[0].pos,210)||bag.stock[t][1])){
                used=use(Items::BLACK_HOLE_SLOT);
            }
        }
        if(used)actionTime[t]=clock+(master?950:1300);
    }
    if(a.tool&&clock>1600){
        int zone=-1,best=INT_MIN;
        for(int j=0;j<2;j++){
            auto& z=trap[j];if(z.powered>clock)continue;
            int d=range(a.center,z.pos);
            int value=(d<radius+56?290:0)+(z.phase*78)+z.inside/6-d/3;
            if(closest>=0&&near(army[closest].center,z.pos,radius+46))value+=275;
            if(best<value){zone=j;best=value;}
        }
        if(zone>=0&&(best>=80||a.tool==2||(nearFight&&random(3)==0)))issue(t,zone);
    }
    if(bag.pending[t]==Items::FRIEND&&teams>2&&strong>=0&&strong!=prey)bag.command(s,t,bag.nonce[t],strong,0);

    // Storm safety override: keep army inside shrinking safe circle!
    if(stormMode&&s.modes&&s.modes->stormStage==2){
        const Pt safePt{s.modes->stormX,s.modes->stormY};
        const int maxR=std::max(24,s.modes->stormRadius*82/100);
        if(dist(a.center,safePt)>sq(maxR)){
            if(a.groups>1)divide(t,1,5);
            aim(t,0,safePt);
            return;
        }
    }

    Pt goal=prey>=0?foe:ports[(t+1+clock/4700)%teams];
    if(kingMode&&master&&prey>=0&&s.modes){
        if(const Dot* ek=s.modes->findKing(s,prey)){
            if(range(a.center,{ek->x,ek->y})<230)goal={ek->x,ek->y};
        }
    }

    // Conquest stronghold priority for Hard/Master AI.
    int holdGoal=-1;
    if(conquestMode&&skill>=1){
        int bestSite=-1,bestVal=-5000;
        for(int i=0;i<3;i++){
            if(strongholds[i].owner==t||(strongholds[i].owner>=0&&s.allied(t,strongholds[i].owner)))continue;
            int gap=trek(range(a.center,featuresAt[i].pos));
            int val=(strongholds[i].owner<0?195:240)-gap+(master?45:0);
            if(val>bestVal){bestVal=val;bestSite=i;}
        }
        if(bestSite>=0&&bestVal>20)holdGoal=bestSite;
    }

    int pick=-1,merit=-5000;
    Pt food{};
    auto consider=[&](Items::Pickup& p,int id,bool charm){
        if(p.kind<0||(!charm&&!bag.pickupAllowed(t,p.kind))||(charm&&a.tool>=2))return;
        const Pt at{p.x,p.y};
        int gap=range(a.center,at);
        int benefit=charm?58:110;
        if(!charm){
            switch(p.kind){
            case Items::DOUBLE:case Items::ACTIVE_FREEZE:case Items::FREEZE:case Items::INVINCIBLE:benefit+=80;break;
            case Items::ACTIVE_EVAPORATE:case Items::DEATH:benefit+=144;break;
            case Items::ACTIVE_BLACK_HOLE:benefit+=master?112:76;break;
            case Items::RESET:if(count(t)>amount*2/3)return;benefit+=108;break;
            case Items::WARD:case Items::THAW:case Items::ACTIVE_CLEANSE:benefit+=master?68:39;break;
            default:break;
            }
        }
        if(a.plan==2||master)benefit+=77;
        if(a.plan==3&&charm)benefit+=82;
        if(p.damage[t]>6)benefit+=200;
        if(a.loot==id)benefit+=83;
        if(gap<70)benefit+=82;
        if(nearFight&&p.damage[t]==0&&gap>100)benefit-=127;
        if(clock>late&&count(t)>amount&&!nearFight)benefit-=54;
        int score=benefit-trek(gap);
        if(score>merit){merit=score;food=at;pick=id;}
    };
    for(int j=0;j<Items::MAX_PICKUPS;j++)consider(bag.pickups[j],j,false);
    for(int j=0;j<2;j++)consider(bag.charms[j],6+j,true);
    int follow=prey;
    bool seek=pick>=0&&(merit>0||prey<0||(nearby>345*stride/100&&merit>-82));
    if(holdGoal>=0&&(!seek||merit<135)&&(prey<0||nearby>125)){
        goal=featuresAt[holdGoal].pos;follow=-1;a.loot=-1;seek=false;
    }else if(seek){
        a.loot=pick;goal=food;follow=-1;
    }else{
        a.loot=-1;
        if(prey>=0){
            const auto& victim=army[prey].unit[chosenWing];
            // Cut across the tail rather than shoving the entire front inward.
            if(skill>0&&range(goal,a.center)<158&&a.plan!=1){
                int u=goal.x-a.center.x,v=goal.y-a.center.y,d=std::max(1,metric(u,v));
                int flank=size(a.plan==3||master?24:14)*(a.favorite?-1:1);
                goal={goal.x-v*flank/d,goal.y+u*flank/d};follow=-1;
            }
            bool vulnerable=bag.active(prey,Items::INVINCIBLE)||
                (!bag.active(t,Items::INVINCIBLE)&&victim.size>count(t)*(master?15:19)/10&&nearby<115&&clock<late);
            if(vulnerable&&skill&&clock%5200<(master?2100:2700)){
                goal={a.center.x+(a.center.x-foe.x)*2,a.center.y+(a.center.y-foe.y)*2};follow=-1;
            }
        }
        if(skill==0&&random(6)==0){goal=ports[random(teams)];follow=-1;}
    }
    if(bag.pending[t]==Items::TELEPORT&&range(goal,a.center)>181){
        Pt landing=goal;
        if(prey>=0&&!seek)landing.x+=size(27);
        else landing.y+=size(17);
        if(bag.command(s,t,bag.nonce[t],landing.x,landing.y))keepEvents();
    }
    // Master AI uses 3-wing concave encirclement when engaging with sufficient mass!
    const bool triSplit=master&&count(t)>=620&&clock>4200&&prey>=0&&nearby<245&&!bag.active(prey,Items::INVINCIBLE);
    const bool biSplit=!triSplit&&skill>0&&count(t)>790&&clock>6300&&prey>=0&&nearby<167&&
        (skill>=2||a.plan==3)&&(seek||!bag.active(prey,Items::INVINCIBLE));
    const int wantGroups=triSplit?3:(biSplit?2:1);
    if(a.groups!=wantGroups)divide(t,wantGroups,wantGroups==2?7:5);
    if(wantGroups==3){
        int u=foe.x-a.center.x,v=foe.y-a.center.y,len=std::max(1,metric(u,v));
        const int spread=size(46);
        Pt leftWing{clip(foe.x-v*spread/len,1,w-2),clip(foe.y+u*spread/len,1,h-2)};
        Pt rightWing{clip(foe.x+v*spread/len,1,w-2),clip(foe.y-u*spread/len,1,h-2)};
        aim(t,0,seek?food:foe,seek?-1:prey);
        aim(t,1,leftWing);
        if(holdGoal>=0&&range(a.center,featuresAt[holdGoal].pos)<260)aim(t,2,featuresAt[holdGoal].pos);
        else if(!seek&&pick>=0&&range(a.center,food)<185)aim(t,2,food);
        else aim(t,2,rightWing);
        return;
    }
    if(wantGroups==2){
        Pt offset=foe;
        if(seek)offset=foe;
        else if(pick>=0&&range(a.center,food)<155)offset=food;
        else{
            int u=goal.x-a.center.x,v=goal.y-a.center.y,len=std::max(1,metric(u,v));
            const int bend=size(23)*(a.favorite?-1:1);
            offset.x+=v*bend/len;
            offset.y-=u*bend/len;
        }
        aim(t,1,offset);
    }
    if(!near(a.unit[0].goal,goal,8)||a.unit[0].watch!=follow)aim(t,0,goal,follow);
}

void Shoal::automation(){
    for(int t=0;t<teams;t++){
        auto& a=army[t];if(!count(t))continue;
        if(a.pilot&&clock>=a.think&&(!practice||demonstrate||t==0)){
            const int skill=(t==0&&!spectateMode&&level<2)?1:level;
            const int base=skill==0?1500:skill==1?875:skill==2?460:250;
            const int jitter=skill==3?110:skill==2?160:210;
            a.think=clock+base+random(jitter);
            direct(t);
            keepEvents();
        }
        for(int k=0;k<a.groups;k++){
            auto& g=a.unit[k];
            if(g.watch<0)continue;
            int m=g.watch;
            if(!count(m)||hidden(t,m)||game->allied(t,m)){g.watch=-1;continue;}
            int best=INT_MAX;
            Pt next=army[m].center;
            for(int i=0;i<army[m].groups;i++){
                const auto& prey=army[m].unit[i];
                int d=dist(g.center,prey.center);
                if(prey.size&&d<best){best=d;next=prey.center;}
            }
            if(!near(g.goal,next,17))aim(t,k,next,m);
        }
    }
}
