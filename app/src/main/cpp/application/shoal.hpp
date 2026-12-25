// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once
#include "state.hpp"
#include <cstddef>
#include <memory>
#include <map>
#include <deque>
#include <array>
#include <vector>

// A chart states its own size in world units. The first charts were all
// 1200 x 720; a wide chart is three times that area in any proportion.
// Every side is a multiple of 40. The fine collision mask is
// sampled at the exact cell centres of the six-neighbour motion lattice.
class Shoal final : public LocalFlow {
public:
    static constexpr int BASE_W=1200,BASE_H=720,TEAMS=6,WINGS=3,MAX_FINGERS=10,TICK=Items::STEP_MS;
    static constexpr int HEADER=512,LIMIT=120000,INTERVAL=70;
    static constexpr int QUADS=25*15;
    // World units, eight-unit route cells, and the 0.4 texel/unit field.
    int W=BASE_W,H=BASE_H,COLS=BASE_W/8,ROWS=BASE_H/8,N=COLS*ROWS;
    int FW=BASE_W*2/5,FH=BASE_H*2/5,IMAGE=FW*FH*4;
    int plate()const{return IMAGE+QUADS;}
    enum Command {ORDER=1,DIVIDE,CAST,ACTIVE,RESOLVE,TRY_ITEM,PILOT,TRACK,SKIP_TARGET,DEMO,FOLLOW,PROBE_HOLE,PLACE_HOLE,
                  STRUGGLE_ICE=14,CHOOSE_GENE=15,WAYPOINT_PATH=16,FORMATION=17,FINGER_TOUCH=18};
    enum Hazard {WIND,BURST,SINK,SWIRL,MUD,GLASS,FOG,WAVE,SPRING,PORTAL,SCORCH,ROOTS,SLIDE,SURF,CHARGE,ROCK,FLARE,RAIL};
    enum Relic {QUIET,LIFT,SPRINT,SNARE,REPAIR,REVERSE,BEAM,PULL,GUARD,DRUM,BRIDGE,BOUNCE,WARDEN,HIDE,QUICKEN,SPRAY};
    enum Notice {CACHE=1,USE,TAKE,THROW,IMPACT,RING,FLIP,EARN,RESET,REVEAL,DEFEAT,ANNOUNCE,CROSS,FINISH,PREPARE};
    enum End {RUNNING=-1,DRAW=-2};
    struct Pt {int x=0,y=0;};
    struct Stream {
        int target=-1;
        std::vector<int32_t> path;
        std::vector<int32_t> prev;
        std::vector<int> cost;
    };
    struct School {
        int size=0;
        Pt center{},goal{},wish{},guard{};
        Pt cameraAnchor{};int bodies=0; // display-only focus and local population
        std::shared_ptr<Stream> water;
        int watch=-1,follow=-1;
        bool defending=false;
        std::deque<Pt> waypoints;
        bool fortified=false;
        Pt fortCenter{};
        int fortRadius=0;
    };
    struct LiveFinger {
        bool active=false;
        Pt goal{},wish{};
        std::shared_ptr<Stream> water;
    };
    struct Stronghold {
        int owner=-1,capturer=-1,progress=0,lastTickMs=0,lastReinforceMs=0;
    };
    struct Fleet {
        School unit[WINGS];
        Pt start{},center{},boxMin{},boxMax{};
        int groups=1,tool=0,casts=0,grabs=0,conversions=0;
        // Only completed electrical transfers count. Exclude the seed
        // contact, supply animation and any link interrupted by a gap.
        int linked=0,recordHops=0;
        int use[4]{},relics=0;
        int damage=0,peak=0,immunity=0,lastCombat=0;
        int plan=0,think=0,serial=0,loot=-1,until=0,ambition=0;
        int special=0,surge=0,lens=0,conceal=0,repair=0,lastLoot=-1;
        int favorite=-1,eliminated=0,firstContact=0;
        bool pilot=false;
        std::array<LiveFinger,MAX_FINGERS> fingers{};
        int fingerMask=0,fingerCount=0,lastFingerMask=0,lastFingerCount=0,lastFingerRebalance=-1000;
        std::array<Pt,MAX_FINGERS> lastFingerGoal{};
    };
    struct Site {
        Pt pos{};
        int ready=0,occupants=0,tries=0;
    };
    struct Rift {
        Pt pos{},axis{};
        int powered=0,source=-1,phase=0,remain=0,age=0,inside=0,touched=0;
        int pulse=0,hit=-1,echo=0;
    };
    struct NoticeData {int id=0,time=0,kind=0,who=-1,x=0,y=0,item=-1,target=-1,value=0,stage=0;};
    struct Spray {int hits=0;int64_t x=0,y=0;};
    std::unique_ptr<State> game;
    int w=0,h=0,number=0,key=0,teams=0,level=1,seed=0,seat=0,clock=0,winner=RUNNING;
    int weather=0,relic=0,period=0,warn=0,life=0,span=0,radius=0,power=0;
    int amount=0,limit=LIMIT,leader=-1,era=0,finishType=0;
    int steps=0,news=0,rewinds=0;
    bool features=true,gearEnabled=true,normalItems=true;
    bool practice=false,demonstrate=false;
    int startOpts=0,modesFlags=0;
    bool balancedItems=false,kingMode=false,geneMode=false,fogMode=false,stormMode=false;
    bool allyMode=false,spectateMode=false,conquestMode=false;
    static constexpr int CONQUEST_TARGET=180;
    std::array<Stronghold,3> strongholds{};
    std::array<int,TEAMS> conquestPoints{};
    bool isFortified(const Dot& d)const;
    std::array<Pt,TEAMS> ports{};
    Fleet army[TEAMS];
    Site featuresAt[3],dock[TEAMS],stash[2];
    Rift trap[2];
    std::deque<NoticeData> events;
    int nextRollover=0,lastWave=0,appeared=0;
    static bool valid(const uint8_t* bytes,int length);
    Shoal(const uint8_t* bytes,int total,int difficulty,int setup,int start,bool lab=false);
    ~Shoal();
    int act(int kind,int a=0,int b=0,int c=0,int team=0);
    int advance(int ticks);
    std::vector<int> facts(int viewer=0) const;
    std::vector<int> path(int team,int group) const;
    void paint(uint8_t* image,int viewer=0,bool still=false);
    bool hidden(int viewer,int who) const;
    // A finished round or a pure observer sees the whole board.
    bool openView()const{return winner!=RUNNING||(spectateMode&&!network);}
    bool fogged(int viewer,Pt spot)const;
    int speed(Dot&)const override;
    bool advanceHex(Dot&,bool)override;
    int cascadeHits=0,longest=0,emitted=0;
    // Derive the sheen and frost sample from the local order of birth.
    // Never reset the process-wide ID used by 2D, or feed it into combat.
    uint64_t visualOrigin=0;
    uint32_t opticalKey(const Dot* d)const;
    static Pt hex(Pt p,int side);
    struct Contact { Pt a,b; int team,target,time,rank,serial; };
    struct Relay { Pt at;int team,target,dir,due,rank,cap;uint32_t tag; };
    std::deque<Contact> arcs;
    std::deque<Relay> active;
    void relay();
    void bite(Dot& a,Dot& b,int face,int rank=0,int cap=0);

    void guide(const Dot&,int& x,int& y)const override;
    void recordCapture(int team,int x,int y)override;
    void particleLost(const Dot& d,int kind)override;
    bool recoverPhasing(int team)override;
    Pt chart(Pt a)const{return {(a.x*W+w/2)/w,(a.y*W+w/2)/w};}
    Pt physical(Pt a)const{return {(a.x*w+W/2)/W,(a.y*w+W/2)/W};}
    int size(int r)const{return (r*w+W/2)/W;}
    int count(int t)const{return game->players[t].score;}
    bool safe(Pt p)const{return !game->map->isWall(p.x,p.y);}
    static int sq(int s){return s*s;}
    static int dist(Pt p,Pt q){return sq(p.x-q.x)+sq(p.y-q.y);}
    uint32_t digest()const;
    // Shared world, per-device presentation. Neither UI nor render code drives other seats.
    int viewerSeat=0,playerMask=1;
    bool network=false;
    bool joinRoom(int mask,int viewer);
    int roomFrame(int ticks,const int* orders,int length);
private:
    uint32_t shuffle=1;
    int oldEvent=0,revision=0,gridTime=0;
    unsigned stranded=0;
    std::array<int,TEAMS> actionTime{};
    std::vector<uint8_t> edges,margin;
    std::vector<int> coast;
    std::deque<std::shared_ptr<Stream>> streams;
    std::array<std::array<Spray,3>,TEAMS> sprays{};
    struct Splash {int x=0,y=0,age=-1,team=0,fury=0;};
    std::array<Splash,12> spatter{};
    struct Wake {int x=0,y=0,at=-1,team=-1,kind=0;};
    std::deque<Wake> plumes;
    std::array<unsigned,TEAMS> lost{};
    std::array<Pt,TEAMS> nascent{};
    int drip=0;
    int fineWidth=0;
    uint32_t sparkTag=0;
    std::array<int,TEAMS> nextCharge{};
    int screenX(Pt p)const{return ((2*p.x+(p.y&1))*8*W+w/2)/w;}
    int screenY(Pt p)const{return (p.y*16*H+h/2)/h;}
    void renderCells(std::vector<int>& out,const bool* visible,int eye)const;

    std::vector<uint8_t> residue,silt;
    std::vector<uint16_t> fog;
    // A tile may keep a wake or an excavated wall after its last dot exits.
    // Those tiles must still be revisited, even in spectator and rewind views.
    static constexpr int TS=16;
    int TX=FW/TS,TY=FH/TS;
    std::vector<uint8_t> repaint,touched;
    void survey(int width,int height);
public:
    // Floor height of one cell in half world units. A flat chart is all zero.
    int height(Pt p)const{return relief.empty()?0:relief[p.y*w+p.x];}
private:
    // Half world units above the lowest floor, one byte per particle cell.
    // Empty on a flat chart. Cliffs are already walls in the collision mask;
    // this only decides what a ramp costs and who holds the high side of it.
    std::vector<uint8_t> relief;
    int rise(Pt from,Pt to,int reach)const;
    int drawn=-1,erosion=0;
    int random(int n);
    void deploy();
    void standard();
    void chartLanes();
    int cell(Pt p)const;
    Pt node(int cell)const;
    std::shared_ptr<Stream> stream(int id);
    int ahead(Stream&,int cell)const;
    std::array<std::vector<int>,32> buckets;
    void aim(int t,int k,Pt p,int track=-1,int follow=-1,bool keepPlan=false);
    void applyFormation(int t,int preset);
    void clearLiveFingers(int t);
    void syncLiveFingers();
    void rebalanceLiveFingers(int t,const int (&slots)[MAX_FINGERS],int k);
    void stepConquest();
    void timeUp();
    bool sameSide(int a,int b)const;
    void stepWaypoints();
    void setupAlliances();
    void divide(int t,int k,int ratio);
    void measure();
    struct CellMoment {int count,x,y;};
    std::vector<CellMoment> frames;
    void frameSchools();
    void tally();
    void finish(int t,int cause);
    void announce(int tag,int t,Pt pos,int item=-1,int side=-1,int info=0,int phase=0);
    void keepEvents();
    void supplies();
    bool issue(int t,int j);
    void hazards();
    void localEffects();
    int within(const Dot& d)const;
    void bend(const Dot& d,Pt& at,int j)const;
    bool near(Pt a,Pt b,int radiusChart)const{return dist(a,b)<=sq(size(radiusChart));}
    void direct(int t);
    void automation();
    void touches();
};
