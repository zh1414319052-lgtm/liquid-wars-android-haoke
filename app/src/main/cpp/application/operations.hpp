// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once
#include <array>
#include <vector>
#include <cstdint>
#include "info.hpp"
class State;
class Dot;

// Simulation-owned orders. Commands travel through the existing lockstep frames.
class Operations {
public:
 static constexpr int GROUPS=3,MAX_POINTS=24,GRID=8,RADIUS=38,WIN_SCORE=180;
 enum Command { BEGIN=1,APPEND=2,COMMIT=3,STOP=4,SPLIT=5,MERGE=6,FOLLOW=7 };
 enum Status { IDLE=0,MOVING=1,ARRIVED=2,BLOCKED=3,INVALID=4 };
 struct Point {int x=0,y=0;};
 struct Route {bool enabled=false,hold=false,tracking=false;int at=0,status=IDLE,version=-1,goal=-1;uint64_t flowHash=0;std::vector<Point> points;std::vector<int> distance;};
 struct Group {int count=0,x=0,y=0;};
 struct Site {int x=0,y=0,owner=-1,claim=-1,progress=0,contested=0,spawnAt=0,scoreAt=0,born=0,pulseAt=-10000;};
 int teamCount=6;
 int mode=0,clock=0,epoch=0,revision=0;
 std::array<std::array<Route,GROUPS>,MAX_TEAMS> routes;
 std::array<std::array<Group,GROUPS>,MAX_TEAMS> groups{};
 std::array<bool,MAX_TEAMS> split{};
 std::array<int,MAX_TEAMS> lastPacket{},feedback{},points{},generation{};
 std::vector<Site> sites;
 explicit Operations(State&);
 void configure(State&,int);
 void reset(State&);
 bool command(State&,int,const short*,const short*);
 void direct(int);
 void clearTeam(State&,int);
 void step(State&);
 bool order(State&,int team,int group,int x,int y);
 std::vector<int> travelDistances(State&,int x,int y);
 int travelDistanceAt(const State&,const std::vector<int>&,int x,int y)const;
 bool target(const State&,const Dot&,int&,int&)const;
 bool directGuide(State&,int team,int slot,int dotX,int dotY,int targetX,int targetY,int& outX,int& outY);
 void invalidateDirectFlow(int team=-1);
 std::vector<int> snapshot(const State&,int viewer,bool all=false)const;
 uint64_t hash()const;
 int winningTeam(const State&)const;
 int alliancePoints(const State&,int)const;
private:
 struct Node {short x=-1,y=-1;unsigned char edges=0;int component=-1;};
 int cols=0,rows=0,terrain=-1,wave=-1,builtAt=-10000,navVersion=0;
 uint64_t navHash=0;
 std::vector<Node> nodes;
 // Lightweight coarse BFS flow cache for direct follow / multi-finger obstacle avoidance.
 struct DirectGrid {
  int step=16,cols=0,rows=0,terrain=-1;
  std::vector<Node> nodes;
 };
 struct DirectFlow {
  int goalCell=-1,terrain=-1,builtClock=-10000;
  std::vector<int> dist;
 };
 DirectGrid directGrid;
 std::array<std::array<DirectFlow,5>,MAX_TEAMS> directFlows;
 void ensureDirectGrid(State&);
 int directNodeAt(const State&,int x,int y)const;
 void refreshDirectFlow(State&,DirectFlow&,int targetX,int targetY);
 std::array<std::vector<Point>,MAX_TEAMS> staged;
 std::array<int,MAX_TEAMS> stagingGroup{{-1,-1,-1,-1,-1,-1,-1,-1,-1,-1}};
 void build(State&);
 bool clear(const State&,int,int,int,int)const;
 int nodeAt(const State&,int,int)const;
 void flow(State&,Route&);
 void stats(State&);
 void locateSites(State&);
 void economy(State&);
 int spawn(State&,Site&,int);
};
