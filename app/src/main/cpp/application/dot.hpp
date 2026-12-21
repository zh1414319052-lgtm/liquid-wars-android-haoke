//    This file is part of Liquid Wars.
//
//    Copyright (C) 2013 Henry Shepperd (hshepperd@gmail.com)
//
//    Liquid Wars is free software: you can redistribute it and/or modify
//    it under the terms of the GNU General Public License as published by
//    the Free Software Foundation, either version 3 of the License, or
//    (at your option) any later version.
//
//    Liquid Wars is distributed in the hope that it will be useful,
//    but WITHOUT ANY WARRANTY; without even the implied warranty of
//    MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
//    GNU General Public License for more details.
//
//    You should have received a copy of the GNU General Public License
//    along with Liquid Wars.  If not, see <http://www.gnu.org/licenses/>.

#ifndef DOT_HPP
#define DOT_HPP
#include <cstdint>

#define MAX_HEALTH 10

class Dot {
    public:
        // Cosmetic identity only; never serialized, hashed or used by simulation.
        uint64_t visualId;
        // Local 3D only. The relay is attached to the captured unit, never
        // a raw pointer kept across a black-hole or evaporation step.
        uint32_t relayTag=0;
        int lastRelay=-2000,hexMove=-1000;
        int8_t hexEast=0,hexSouth=0;

        unsigned short x;
        unsigned short y;
        unsigned char team;
        unsigned char health;
        unsigned char damageQuarter; // Pending fractional contact damage, always 0..3.
        unsigned char armorCarry=0; // Exact half-quarter while a shield is active.
        unsigned char squad=0; // Stable tactical membership; captured units join main force.
        bool inTransit=false;
        uint16_t atlasX=0,atlasY=0;
        int16_t inertiaX=0,inertiaY=0;
        int windedUntil=0;
        int8_t fjordLane=0; // Lateral streamline bias, only evaluated by the Fjord flow.
        uint16_t expeditionDamage=0; // Fractional thousandths, new mode only.
        uint16_t expeditionSpeed=0; // Movement cadence, never simulation clock.
        int16_t pullX=0,pullY=0; // Fractions of a cell, at 1/256 resolution.
        int freezeUntil=0,freezeImmuneUntil=0; // Local area effect, per real unit.
        bool isKing=false;
        uint16_t kingHp=0,kingMaxHp=0;
        int8_t fingerSlot=-1; // Multi-finger balanced partition slot (0..4), -1 when single-point.
        uint8_t wallSlideSteps=0; // Edge/crevice escape wall-slide persistence.
        int8_t wallSlideDir=0; // -1 anticlockwise, +1 clockwise.
        Dot(unsigned short x, unsigned short y, unsigned char team);
        float getRed();
        float getGreen();
        float getBlue();
};

#endif
