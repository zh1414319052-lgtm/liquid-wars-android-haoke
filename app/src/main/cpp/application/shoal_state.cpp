// SPDX-License-Identifier: GPL-3.0-or-later
#include "state.hpp"
#include "modes_ext.hpp"
#include <climits>
Map::Map(int w,int h,const uint8_t* packed)
    :imageMapData(nullptr),imageMapWidth(w),imageMapHeight(h),imageMapWidthRatio(1),imageMapHeightRatio(1),
    flip(2),width(w),height(h),id(1002) {
    walls.resize(size_t(w)*h);
    for(int i=0;i<w*h;i++) walls[i]=(packed[i>>3]>>(i&7))&1;
    baseWalls=walls;
}
State::State(int seed,Map* arena,int count,LocalFlow* flow,int sides)
    :me(0),localFlow(flow),garden3D(false),teamCount(sides),expeditionMode(false),
    currentlyDrawing(false),timeSidebar(0),displayWidth(0),displayHeight(0),map(arena),
    moveRandom(new Random(seed)),aiRandom(new Random(seed)),dotsPerTeam(count) {
    field.reset(map->width,map->height);
    items=new Items(seed,map->id);
    items->enabled=false;
    items->nextWave=INT_MAX;
    operations=new Operations(*this);
    modes=new ModesExt(seed);
}
