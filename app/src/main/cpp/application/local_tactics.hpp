// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once
#include "state.hpp"
#include <array>
#include <cstdint>
#include <vector>

// Worker-owned read-only controller. No State writes, simulation RNG or network.
class LocalTactics {
public:
 enum Action { ATTACK, RETREAT, REGROUP, SUPPORT, PICKUP, EXPLORE, HOLD };
 struct Decision {
  int action=HOLD,enemy=-1,pickup=-1,x=-1,y=-1,since=0,progressAt=0,px=0,py=0,stuck=0;
  int pincerUntil=0,pincerCount=0;
  int splitUntil=0;
 };
 std::array<Decision,6> decisions{};
 std::array<short,60> plan(const State&,unsigned mask,int level);
 void reset();
private:
 struct Node {short x=-1,y=-1;unsigned char edges=0;unsigned char degree=0;};
 struct Spot {
  int x=-1,y=-1,firstX=-1,firstY=-1,count=0,health=0;
  long sumX=0,sumY=0;
  std::array<std::array<short,2>,4> scout{{{{-1,-1}},{{-1,-1}},{{-1,-1}},{{-1,-1}}}};
 };
 struct TeamMetrics {
  int cx=-1,cy=-1;
  float avgHp=float(MAX_HEALTH);
  const Dot* king=nullptr;
  int kingOwnGuard=0;
  int kingHostileClose=0;
  int kingHostileNear=0;
  int kingPrimaryAttacker=-1;
  int kingAttackX=-1,kingAttackY=-1;
  float kingThreatX=0.f,kingThreatY=0.f;
  float kingLag=0.f;
  bool inCombat=false;
 };

 int gridStep=8,binStep=32;
 int width=0,height=0,cols=0,rows=0,bcols=0,brows=0,revision=-1,epoch=-1,builtAt=-10000;
 std::vector<Node> nodes;
 std::vector<Spot> spots;
 std::vector<int> cost,parent,visits,bfsQueue;
 std::vector<unsigned char> known,traversal;
 std::vector<float> friendly,hostile;
 std::vector<uint32_t> landStamp;
 uint32_t landToken=0;
 std::array<int,6> totals{},visibleTotals{};
 std::array<int,6> prevCx{},prevCy{},velStamp{};
 std::array<float,6> velX{},velY{};
 std::array<bool,6> allies{};
 std::array<TeamMetrics,6> metrics{};

 void build(const State&);
 void observe(const State&,int team,int level);
 bool clear(const State&,int,int,int,int,int ignorePickup=-1,bool phase=false)const;
 int nodeAt(const State&,int x,int y)const;
 void search(const State&,int start,bool allowPhase);
 float power(const std::vector<float>&,int,int,int radius=2)const;
 float genePowerMult(const State&,int team)const;
 float itemValue(const State&,int team,int slot,float own,float danger,int level,int leaderTeam,bool hasLeader)const;
 bool landing(const State&,int team,int x,int y,int& tx,int& ty,bool urgent=false);
};
