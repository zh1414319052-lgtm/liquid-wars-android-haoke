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

#include "move.hpp"
#include "combat.hpp"
#include "expedition.hpp"
#include "modes_ext.hpp"
#include <algorithm>
#include <array>
#include <cmath>
#include <vector>

namespace {

struct MultiFingerTeamCache {
    int activeMask = 0;
    int activeCount = 0;
    int lastRebalanceStep = -1000;
    short lastX[5] = {-1, -1, -1, -1, -1};
    short lastY[5] = {-1, -1, -1, -1, -1};
};

struct MultiFingerTracker {
    const State* owner = nullptr;
    int epoch = -1;
    int stepCounter = 0;
    std::array<MultiFingerTeamCache, MAX_TEAMS> teams;
    std::vector<Dot*> scratchDots;
    std::vector<float> scratchDist;
    std::vector<int> scratchAssign;
    std::vector<std::pair<float, int>> scratchSwitch;

    void resetIfChanged(const State& s) {
        const int curEpoch = s.items ? s.items->epoch : 0;
        if (owner != &s || epoch != curEpoch) {
            owner = &s;
            epoch = curEpoch;
            stepCounter = 0;
            teams = {};
        }
    }
};

MultiFingerTracker gFingerTracker;

inline bool isTeamDirectMulti(const State& s, int team, int& outMask, int (&outSlots)[5], int& outCount) {
    outMask = 0;
    outCount = 0;
    if (s.operations) {
        for (int g = 0; g < Operations::GROUPS; g++) {
            if (s.operations->routes[team][g].enabled) return false;
        }
    }
    const Player& p = s.players[team];
    if (p.x[0] == -2 && p.y[0] == -2) return false;
    if (p.x[0] == -5) return false;
    const int limit = (p.x[4] == -3) ? 3 : 5;
    for (int i = 0; i < limit; i++) {
        if (p.x[i] >= 0 && p.y[i] >= 0) {
            outMask |= (1 << i);
            outSlots[outCount++] = i;
        }
    }
    return outCount >= 2;
}

void rebalanceTeamFingers(const State& s, int team, const int (&slots)[5], int k) {
    auto& teamDots = gFingerTracker.scratchDots;
    teamDots.clear();
    for (Dot* d : s.dots) {
        if (d->team == team) teamDots.push_back(d);
    }
    const int n = int(teamDots.size());
    if (n == 0 || k <= 0) return;

    if (n <= k) {
        for (int i = 0; i < n; i++) teamDots[i]->fingerSlot = int8_t(slots[i % k]);
        return;
    }

    const Player& p = s.players[team];
    float tx[5], ty[5];
    for (int j = 0; j < k; j++) {
        tx[j] = float(p.x[slots[j]]);
        ty[j] = float(p.y[slots[j]]);
    }

    int quota[5] = {};
    for (int j = 0; j < k; j++) {
        quota[j] = n / k + (j < (n % k) ? 1 : 0);
    }

    float minX = 1e9f, maxX = -1e9f, minY = 1e9f, maxY = -1e9f;
    auto& dist = gFingerTracker.scratchDist;
    dist.resize(size_t(n) * size_t(k));
    for (int i = 0; i < n; i++) {
        const float dx0 = float(teamDots[i]->x);
        const float dy0 = float(teamDots[i]->y);
        if (dx0 < minX) minX = dx0;
        if (dx0 > maxX) maxX = dx0;
        if (dy0 < minY) minY = dy0;
        if (dy0 > maxY) maxY = dy0;
        for (int j = 0; j < k; j++) {
            const float ddx = tx[j] - dx0;
            const float ddy = ty[j] - dy0;
            dist[size_t(i) * size_t(k) + size_t(j)] = std::sqrt(ddx * ddx + ddy * ddy);
        }
    }

    const float span = std::max(28.0f, std::hypot(maxX - minX, maxY - minY));
    float bias[5] = {};
    int cnt[5] = {};
    auto& assign = gFingerTracker.scratchAssign;
    assign.assign(size_t(n), 0);

    // 8-pass capacity-constrained Power Diagram: spatially clean, non-crossing equal sectors.
    float step = span * 0.48f;
    for (int iter = 0; iter < 8; iter++) {
        for (int j = 0; j < k; j++) cnt[j] = 0;
        for (int i = 0; i < n; i++) {
            const size_t base = size_t(i) * size_t(k);
            int bestJ = 0;
            float bestVal = dist[base] + bias[0];
            for (int j = 1; j < k; j++) {
                const float val = dist[base + size_t(j)] + bias[j];
                if (val < bestVal) {
                    bestVal = val;
                    bestJ = j;
                }
            }
            assign[size_t(i)] = bestJ;
            cnt[bestJ]++;
        }
        bool balanced = true;
        for (int j = 0; j < k; j++) {
            const int diff = cnt[j] - quota[j];
            if (std::abs(diff) > 1) balanced = false;
            bias[j] += step * (float(diff) / float(std::max(1, quota[j])));
        }
        if (balanced) break;
        step *= 0.68f;
    }

    // Exact quota clamp: move lowest-penalty border particles from overfilled to underfilled fingers.
    auto& candidates = gFingerTracker.scratchSwitch;
    for (int pass = 0; pass < k * 2; pass++) {
        int over = -1, under = -1;
        for (int j = 0; j < k; j++) {
            if (cnt[j] > quota[j] && (over < 0 || cnt[j] - quota[j] > cnt[over] - quota[over])) over = j;
            if (cnt[j] < quota[j] && (under < 0 || quota[j] - cnt[j] > quota[under] - cnt[under])) under = j;
        }
        if (over < 0 || under < 0) break;

        candidates.clear();
        for (int i = 0; i < n; i++) {
            if (assign[size_t(i)] != over) continue;
            const size_t base = size_t(i) * size_t(k);
            const float delta = (dist[base + size_t(under)] + bias[under]) - (dist[base + size_t(over)] + bias[over]);
            candidates.emplace_back(delta, i);
        }
        const int need = std::min(cnt[over] - quota[over], quota[under] - cnt[under]);
        if (need <= 0 || candidates.empty()) break;
        const int take = std::min(need, int(candidates.size()));
        if (take < int(candidates.size())) {
            std::nth_element(candidates.begin(), candidates.begin() + take, candidates.end(),
                [](const std::pair<float, int>& a, const std::pair<float, int>& b) {
                    return a.first != b.first ? a.first < b.first : a.second < b.second;
                });
        }
        for (int m = 0; m < take; m++) {
            assign[size_t(candidates[size_t(m)].second)] = under;
        }
        cnt[over] -= take;
        cnt[under] += take;
    }

    for (int i = 0; i < n; i++) {
        teamDots[size_t(i)]->fingerSlot = int8_t(slots[assign[size_t(i)]]);
    }
}

void syncMultiFingerAllocation(State& s) {
    gFingerTracker.resetIfChanged(s);
    const int step = ++gFingerTracker.stepCounter;

    for (int t = 0; t < s.teamCount; t++) {
        auto& cache = gFingerTracker.teams[t];
        if (s.players[t].score <= 0) {
            cache.activeMask = 0;
            cache.activeCount = 0;
            continue;
        }
        int mask = 0, count = 0;
        int slots[5] = {};
        const bool multi = isTeamDirectMulti(s, t, mask, slots, count);
        if (!multi) {
            if (cache.activeCount >= 2) {
                for (Dot* d : s.dots) {
                    if (d->team == t) d->fingerSlot = -1;
                }
            }
            cache.activeMask = mask;
            cache.activeCount = count;
            continue;
        }

        const Player& p = s.players[t];
        bool needRebalance = (mask != cache.activeMask) || (count != cache.activeCount);
        if (!needRebalance && step - cache.lastRebalanceStep >= 10) {
            // Re-split if a finger jumped sharply to a brand-new location.
            for (int j = 0; j < count; j++) {
                const int sl = slots[j];
                if (std::abs(int(p.x[sl]) - int(cache.lastX[sl])) + std::abs(int(p.y[sl]) - int(cache.lastY[sl])) >= 95) {
                    needRebalance = true;
                    break;
                }
            }
        }

        int slotCounts[5] = {};
        int unassigned = 0;
        int totalTeam = 0;
        if (!needRebalance) {
            for (Dot* d : s.dots) {
                if (d->team != t) continue;
                totalTeam++;
                if (d->fingerSlot >= 0 && d->fingerSlot < 5 && (mask & (1 << d->fingerSlot))) {
                    slotCounts[d->fingerSlot]++;
                } else {
                    unassigned++;
                }
            }
            if (unassigned * 8 > std::max(1, totalTeam)) {
                needRebalance = true;
            }
        }

        if (needRebalance) {
            rebalanceTeamFingers(s, t, slots, count);
            cache.activeMask = mask;
            cache.activeCount = count;
            cache.lastRebalanceStep = step;
            for (int i = 0; i < 5; i++) {
                cache.lastX[i] = p.x[i];
                cache.lastY[i] = p.y[i];
            }
        } else if (unassigned > 0) {
            // Assign newly spawned/captured units without disturbing existing squads.
            for (Dot* d : s.dots) {
                if (d->team != t) continue;
                if (d->fingerSlot >= 0 && d->fingerSlot < 5 && (mask & (1 << d->fingerSlot))) continue;
                int leastSlot = slots[0];
                for (int j = 1; j < count; j++) {
                    if (slotCounts[slots[j]] < slotCounts[leastSlot]) leastSlot = slots[j];
                }
                d->fingerSlot = int8_t(leastSlot);
                slotCounts[leastSlot]++;
            }
        }
    }
}

inline bool tryStepCell(State& s, Dot* dot, int dx, int dy) {
    const short nx = short(dot->x + dx);
    const short ny = short(dot->y + dy);
    if (s.items->canEnter(s, dot->team, nx, ny) && (s.field[nx][ny] == NULL)) {
        s.field[nx][ny] = dot;
        s.field[dot->x][dot->y] = NULL;
        dot->x = nx;
        dot->y = ny;
        return true;
    }
    return false;
}

} // namespace

void Move::stepDots() {
    state->items->begin(*state);
    if(state->expedition&&state->expedition->cutoff>=0)return;
    state->operations->step(*state);
    if (!state->localFlow) syncMultiFingerAllocation(*state);
    const size_t count=state->dots.size();
    size_t survivors=0;
    const bool gravity=state->items->blackHoleActive();
    for(size_t i = 0; i < count; i++) {
        Dot* dot = state->dots[i];
        if(gravity&&state->items->pulling(dot->team)&&state->items->elapsed-state->items->holeStart>Items::BLACK_HOLE_WARNING_MS){
            if(state->items->pull(*state,*dot))continue;
            if(!state->items->shore){
                state->dots[survivors++]=dot;
                continue;
            }
            // In the open 3D arena the outer current still responds to a
            // hand. Near the core the pull wins, even at full throttle.

        }
        state->dots[survivors++]=dot;
        const Player* player = &state->players[dot->team];
        const int moves=state->localFlow ? state->localFlow->speed(*dot) : state->items->moves(*state,*dot);
        for(int n=0;n<moves;n++)moveDotToward(dot, player,n==0);
    }
    if(survivors!=count)state->dots.resize(survivors);
    if(state->modes)state->modes->step(*state);
    state->items->end(*state);
}

void Move::moveDotToward(Dot* dot, const Player* player,bool allowContact) {
    if(state->localFlow&&state->localFlow->advanceHex(*dot,allowContact))return;
    // Protocol 15: explicit idle for model teams without a live command.
    // No movement, auto-attack or RNG on this unit; enemies can still capture it.
    int commandX=-1,commandY=-1;
    bool ordered = state->localFlow != nullptr;
    if (ordered) state->localFlow->guide(*dot,commandX,commandY);
    else ordered=state->operations->target(*state,*dot,commandX,commandY);
    if(ordered && (commandX<0||commandY<0))return;
    if(!ordered && player->x[0]==-2 && player->y[0]==-2)return;
    const short currentX = dot->x;
    const short currentY = dot->y;
    short playerX = ordered?short(commandX):player->x[0];
    short playerY = ordered?short(commandY):player->y[0];
    int activeSlot = 0;

    if (!ordered) {
        const int limit = (player->x[4] == -3) ? 3 : 5;
        if (dot->fingerSlot >= 0 && dot->fingerSlot < limit &&
            player->x[dot->fingerSlot] >= 0 && player->y[dot->fingerSlot] >= 0) {
            activeSlot = dot->fingerSlot;
            playerX = player->x[activeSlot];
            playerY = player->y[activeSlot];
        } else {
            int diffX0 = playerX - currentX;
            int diffY0 = playerY - currentY;
            float dist = sqrt(float(diffX0 * diffX0 + diffY0 * diffY0));
            for (int i = 1; i < limit; i++) {
                if (player->x[i] < 0 || player->y[i] < 0) continue;
                const short nextPlayerX = player->x[i];
                const short nextPlayerY = player->y[i];
                const int nextDiffX = nextPlayerX - currentX;
                const int nextDiffY = nextPlayerY - currentY;
                const float nextDist = sqrt(float(nextDiffX * nextDiffX + nextDiffY * nextDiffY));
                if (nextDist < dist || playerX < 0) {
                    playerX = nextPlayerX;
                    playerY = nextPlayerY;
                    dist = nextDist;
                    activeSlot = i;
                }
            }
        }
        if (playerX < 0 || playerY < 0) return;

        // Coarse BFS flow guidance around large terrain obstacles / peninsula edges.
        int guideX = playerX, guideY = playerY;
        if (state->operations->directGuide(*state, dot->team, activeSlot, currentX, currentY, playerX, playerY, guideX, guideY)) {
            playerX = short(guideX);
            playerY = short(guideY);
        }
    }

    int diffX = playerX - currentX;
    int diffY = playerY - currentY;

    if(diffY == 0)
        diffY = 1;
    if(diffX == 0)
        diffX = 1;
    const float absDiffX = abs(diffX);
    const float absDiffY = abs(diffY);
    const float xy = 10*absDiffX/absDiffY;
    const float yx = 10*absDiffY/absDiffX;

    const float sum = absDiffX + absDiffY + 1 + 1;

    const int randomInt = state->moveRandom->next() % 10;

    const float r = sum * randomInt / 10.0;

    int dx = 0;
    int dy = 0;

    if(r < absDiffX) {
        if(diffX > 0)
            dx = 1;
        else
            dx = -1;
        if(r < (absDiffX/xy)) {
            if(diffY > 0)
            dy = 1;
        else
            dy = -1;
        }
    } else if(r < (absDiffX + absDiffY)) {
        if(diffY > 0)
            dy = 1;
        else
            dy = -1;
        if(r < (absDiffX + absDiffY/yx)) {
            if(diffX > 0)
            dx = 1;
        else
            dx = -1;
        }
    } else if(r < (absDiffX + absDiffY + 1)) {
        if(diffX > 0)
            dx = -1;
        else
            dx = 1;
        if(r < (absDiffX + absDiffY + 1/xy)) {
            if(diffY > 0)
            dy = -1;
        else
            dy = 1;
        }
    } else {
        if(diffY > 0)
            dy = -1;
        else
            dy = 1;
        if(r < (absDiffX + absDiffY + 1 + 1/yx)) {
            if(diffX > 0)
            dx = -1;
        else
            dx = 1;
        }
    }

    // Primary forward step: if clear, cancel any wall-slide escape and advance directly.
    if (tryStepCell(*state, dot, dx, dy)) {
        dot->wallSlideSteps = 0;
        return;
    }

    // If currently escaping a wall corner / map edge crevice, keep sliding smoothly along the wall.
    if (dot->wallSlideSteps > 0 && dot->wallSlideDir != 0) {
        int s1x, s1y, s2x, s2y, s3x, s3y;
        if (dot->wallSlideDir > 0) {
            turnClockwise(dx, dy, &s1x, &s1y);
            turnClockwise(s1x, s1y, &s2x, &s2y);
            turnClockwise(s2x, s2y, &s3x, &s3y);
        } else {
            turnAnticlockwise(dx, dy, &s1x, &s1y);
            turnAnticlockwise(s1x, s1y, &s2x, &s2y);
            turnAnticlockwise(s2x, s2y, &s3x, &s3y);
        }
        if (tryStepCell(*state, dot, s1x, s1y) || tryStepCell(*state, dot, s2x, s2y) || tryStepCell(*state, dot, s3x, s3y)) {
            dot->wallSlideSteps--;
            return;
        }
        dot->wallSlideSteps = 0;
    }

    int d2x;
    int d2y;

    if((randomInt % 2) == 1)
        turnClockwise(dx, dy, &d2x, &d2y);
    else
        turnAnticlockwise(dx, dy, &d2x, &d2y);

    if (tryStepCell(*state, dot, d2x, d2y)) {
        return;
    }

    int d3x;
    int d3y;

    if((randomInt % 2) == 0)
        turnClockwise(dx, dy, &d3x, &d3y);
    else
        turnAnticlockwise(dx, dy, &d3x, &d3y);

    if (tryStepCell(*state, dot, d3x, d3y)) {
        return;
    }

    // Combat contact takes priority before wall-slide escape so front-line fighting stays responsive.
    short nx = dot->x + dx;
    short ny = dot->y + dy;
    if (allowContact) {
        if(state->items->canContact(*state,dot->team,nx,ny)) {
            state->items->contact(*state,*state->field[nx][ny],*dot);
            return;
        }
        short c2x = dot->x + d2x;
        short c2y = dot->y + d2y;
        if(state->items->canContact(*state,dot->team,c2x,c2y)) {
            state->items->contact(*state,*state->field[c2x][c2y],*dot);
            return;
        }
    }

    // Edge/crevice anti-trap escape: when blocked by wall/map edge (not friendly crowd),
    // try 90-degree and 135-degree wall-slide steps to glide smoothly out of corners.
    if (!state->items->canEnter(*state, dot->team, nx, ny)) {
        int dir = dot->wallSlideDir != 0 ? dot->wallSlideDir : (((dot->x + dot->y + dot->team) & 1) ? 1 : -1);
        for (int attempt = 0; attempt < 2; attempt++) {
            const int sign = attempt == 0 ? dir : -dir;
            int t1x, t1y, t2x, t2y, t3x, t3y;
            if (sign > 0) {
                turnClockwise(dx, dy, &t1x, &t1y);
                turnClockwise(t1x, t1y, &t2x, &t2y);
                turnClockwise(t2x, t2y, &t3x, &t3y);
            } else {
                turnAnticlockwise(dx, dy, &t1x, &t1y);
                turnAnticlockwise(t1x, t1y, &t2x, &t2y);
                turnAnticlockwise(t2x, t2y, &t3x, &t3y);
            }
            if (tryStepCell(*state, dot, t2x, t2y) || tryStepCell(*state, dot, t3x, t3y)) {
                dot->wallSlideDir = int8_t(sign);
                dot->wallSlideSteps = 7;
                return;
            }
        }
    }

    if (!allowContact) return; // Shoes never increase contact/attack or healing rate.

    if(state->items->canEnter(*state,dot->team,nx,ny) && state->field[nx][ny] != NULL && (state->field[nx][ny]->team == dot->team)) {
        Dot* ally = state->field[nx][ny];
        if(ally->isKing && ally->kingHp < ally->kingMaxHp) {
            if((state->moveRandom->next() % 100) > 95 && state->modes)
                state->modes->onDotHealedNeighbor(*state, *ally);
        } else if(ally->health < MAX_HEALTH) {
            if((state->moveRandom->next() % 100) > 95)
                ally->health++;
        }
        return;
    }
}

void Move::turnClockwise(int dx, int dy, int* x, int* y) {
    *x = 0;
    *y = 0;
    if(dx == 0) {
        if(dy == 1)
            *x = 1;
        else
            *x = -1;
        return;
    }
    if(dy == 0) {
        if(dx == 1)
            *y = -1;
        else
            *y = 1;
        return;
    }
    if(dx == 1) {
        if(dy == 1)
            *y = 0;
        else
            *x = 0;
        return;
    }
    if(dx == -1) {
        if(dy == 1)
            *x = 0;
        else
            *y = 0;
        return;
    }
}

void Move::turnAnticlockwise(int dx, int dy, int* x, int* y) {
    *x = 0;
    *y = 0;
    if(dx == 0) {
        if(dy == 1)
            *x = -1;
        else
            *x = 1;
        return;
    }
    if(dy == 0) {
        if(dx == 1)
            *y = 1;
        else
            *y = -1;
        return;
    }
    if(dx == 1) {
        if(dy == 1)
            *x = 0;
        else
            *y = 0;
        return;
    }
    if(dx == -1) {
        if(dy == 1)
            *y = 0;
        else
            *x = 0;
        return;
    }
}
