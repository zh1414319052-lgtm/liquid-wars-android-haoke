// SPDX-License-Identifier: GPL-3.0-or-later
#include "modes_ext.hpp"
#include "state.hpp"
#include "expedition.hpp"
#include "combat.hpp"
#include "minimap_sight.hpp"
#include <algorithm>
#include <climits>
#include <cmath>
#include <cstring>

namespace {
inline int sqi(int v) { return v * v; }
}

ModesExt::ModesExt(int seed) : rng(uint32_t(seed) ^ 0x51a7c39bu) {
    if (!rng) rng = 1;
    stragglerSinceMs.fill(-1);
}

unsigned ModesExt::nextRng() {
    rng ^= rng << 13;
    rng ^= rng >> 17;
    rng ^= rng << 5;
    return rng;
}

int ModesExt::currentClock(const State& s) const {
    return s.expedition ? s.expedition->clock : s.items->elapsed;
}

void ModesExt::configure(State& s, int newFlags, int sandboxKind) {
    flags = newFlags;
    sandboxItem = sandboxKind;
    genes.fill(GENE_NONE);
    geneChosen = false;
    stormStage = 0;
    stormNextTickMs = 0;
    kingEventSerial = 0;
    kingEventLoser = kingEventWinner = -1;
    kingEventFlipped = 0;
    fogRaw.clear();
    fogSmooth.clear();
    fogClock = -1000;
    fogVersion = 0;
    stragglerSinceMs.fill(-1);
    stragglerLastScore.fill(0);
    routCheckMs = 0;
    routEventSerial = 0;
    routEventLoser = routEventWinner = -1;
    routEventFlipped = 0;
    for (auto& row : deltaRing) row.fill(0);
    deltaBucket = -1;
    flankBucketAtMs = -10000;
    flankAccumTeam = -1;
    flankAccumCount = flankAccumTier = 0;
    flankLastEmitMs = -10000;
    flankEventSerial = 0;
    flankEventTeam = -1;
    flankEventX = flankEventY = flankEventCount = flankEventTier = 0;

    for (auto* d : s.dots) {
        d->isKing = false;
        d->kingHp = 0;
        d->kingMaxHp = 0;
    }

    if ((flags & FLAG_NO_ITEMS) && s.items) {
        s.items->nextWave = INT_MAX;
        for (auto& p : s.items->pickups) p = Items::Pickup{};
    }
    if (flags & FLAG_SANDBOX) {
        initSandbox(s, sandboxKind);
    }
    if (flags & FLAG_KING) {
        initKings(s);
    }
    if (flags & FLAG_TERRAIN_STORM) {
        initTerrainAndStorm(s);
    }
    if (flags & FLAG_GENE) {
        initGenes(s);
    }
    if (flags & FLAG_FOG) {
        fogRaw.assign(FOG_W * FOG_H, 36);
        fogSmooth.assign(FOG_W * FOG_H, 36);
        refreshFog(s, s.me);
    }
}

void ModesExt::onRewind(State& s) {
    int savedFlags = flags;
    int savedSandbox = sandboxItem;
    auto savedGenes = genes;
    bool savedChosen = geneChosen;
    auto savedOffer = offer;

    configure(s, savedFlags, savedSandbox);
    if (savedFlags & FLAG_GENE) {
        genes = savedGenes;
        geneChosen = savedChosen;
        offer = savedOffer;
    }
}

void ModesExt::initKings(State& s) {
    const uint16_t maxHp = s.garden3D ? 360 : 300;
    for (int t = 0; t < s.teamCount; t++) {
        if (s.players[t].score <= 0) continue;
        long sx = 0, sy = 0;
        int n = 0;
        for (auto* d : s.dots) {
            if (d->team == t) { sx += d->x; sy += d->y; n++; }
        }
        if (n <= 0) continue;
        int cx = int(sx / n), cy = int(sy / n);
        Dot* best = nullptr;
        int bestDist = INT_MAX;
        for (auto* d : s.dots) {
            if (d->team != t) continue;
            int dd = sqi(int(d->x) - cx) + sqi(int(d->y) - cy);
            if (dd < bestDist) { bestDist = dd; best = d; }
        }
        if (best) {
            best->isKing = true;
            best->kingHp = maxHp;
            best->kingMaxHp = maxHp;
            best->health = MAX_HEALTH;
            best->expeditionDamage = 0;
            best->damageQuarter = 0;
        }
    }
}

void ModesExt::initTerrainAndStorm(State& s) {
    if (!s.garden3D) {
        const int W = std::max(64, s.map->width);
        const int H = std::max(64, s.map->height);
        const int margin = std::max(24, std::min(W, H) / 10);
        int spanX = std::max(1, W * 4 / 10);
        int spanY = std::max(1, H * 4 / 10);
        int cx = W * 3 / 10 + int(nextRng() % unsigned(spanX));
        int cy = H * 3 / 10 + int(nextRng() % unsigned(spanY));
        if (s.map->isWall(cx, cy)) {
            int maxR = std::max(48, std::min(W, H) / 3);
            for (int r = 6; r <= maxR; r += 6) {
                bool found = false;
                for (int k = 0; k < 16; k++) {
                    double a = k * 3.1415926535 / 8.0;
                    int tx = cx + int(std::cos(a) * r);
                    int ty = cy + int(std::sin(a) * r);
                    if (tx > margin && tx < W - margin && ty > margin && ty < H - margin && !s.map->isWall(tx, ty)) {
                        cx = tx; cy = ty; found = true; break;
                    }
                }
                if (found) break;
            }
        }
        stormX = std::clamp(cx, 8, W - 9);
        stormY = std::clamp(cy, 8, H - 9);
        stormStartRadius = int(std::hypot(double(W), double(H)) * 0.56);
        stormRadius = stormStartRadius;
        stormTarget = std::max(38, std::min(W, H) / 10);
        stormStage = 1;
        stormStartMs = 30000;
        stormDurationMs = (W > 1200) ? 170000 : 130000;
        stormNextTickMs = 0;
        return;
    }
    if (attr.empty() && acAssets) {
        int n = 0;
        auto* raw = acAssets->getFile("garden3d/terrain_attr.bin", &n);
        if (raw && n >= 8 && std::memcmp(raw, "LWTA", 4) == 0) {
            uint16_t w = 0, h = 0;
            std::memcpy(&w, raw + 4, 2);
            std::memcpy(&h, raw + 6, 2);
            if (w > 0 && h > 0 && n == 8 + int(w) * int(h)) {
                attrW = w;
                attrH = h;
                attr.assign(reinterpret_cast<const uint8_t*>(raw + 8),
                            reinterpret_cast<const uint8_t*>(raw + 8 + int(w) * int(h)));
            }
        }
        if (raw) free(raw);
    }

    // Pick a deterministic safe-zone center in the central mainland interior.
    int cx = 1420 + int(nextRng() % 420);
    int cy = 840 + int(nextRng() % 360);
    if (s.map->isWall(cx, cy)) {
        for (int r = 8; r <= 180; r += 8) {
            bool found = false;
            for (int k = 0; k < 16; k++) {
                double a = k * 3.1415926535 / 8.0;
                int tx = cx + int(std::cos(a) * r);
                int ty = cy + int(std::sin(a) * r);
                if (tx > 100 && tx < s.map->width - 100 && ty > 100 && ty < s.map->height - 100 && !s.map->isWall(tx, ty)) {
                    cx = tx; cy = ty; found = true; break;
                }
            }
            if (found) break;
        }
    }
    stormX = cx;
    stormY = cy;
    stormStartRadius = 1320;
    stormRadius = 1320;
    stormTarget = 220;
    stormStage = 1;
    stormStartMs = 45000;
    stormDurationMs = 180000;
    stormNextTickMs = 0;
}

void ModesExt::initGenes(State& s) {
    // Prepare 3 unique gene offers for the human player.
    std::array<int, 5> pool{GENE_VISCOUS, GENE_MERCURY, GENE_SIPHON, GENE_FROSTBREAK, GENE_ROUT};
    for (int i = 4; i > 0; i--) {
        int j = int(nextRng() % unsigned(i + 1));
        std::swap(pool[i], pool[j]);
    }
    offer[0] = pool[0];
    offer[1] = pool[1];
    offer[2] = pool[2];

    // Assign random genes to AI seats for replay variety. People pick their own.
    for (int t = 0; t < s.teamCount; t++) {
        if (humanSeats ? ((humanSeats >> t) & 1u) != 0 : t == s.me) {
            genes[t] = GENE_NONE;
        } else {
            genes[t] = 1 + int(nextRng() % 5);
        }
    }
    geneChosen = false;
}

void ModesExt::selectGene(State& s, int team, int geneId) {
    if (team < 0 || team >= s.teamCount) return;
    if (geneId < GENE_NONE || geneId >= GENE_COUNT) geneId = GENE_NONE;
    genes[team] = geneId;
    if (team == s.me) geneChosen = true;
}

void ModesExt::initSandbox(State& s, int kind) {
    if (s.garden3D) return;
    int enemyTeam = (s.me + 1) % s.teamCount;
    // Keep only the player's army and 1 clean sparring opponent so item behavior is unmistakable.
    size_t keep = 0;
    for (size_t i = 0; i < s.dots.size(); i++) {
        Dot* d = s.dots[i];
        if (d->team == s.me || d->team == enemyTeam) {
            s.dots[keep++] = d;
        } else {
            s.field[d->x][d->y] = nullptr;
            s.players[d->team].score = 0;
            delete d;
        }
    }
    s.dots.resize(keep);
    s.points.resize(s.dots.size() * 3, 0);
    s.colours.resize(s.dots.size() * 4, 1);

    // Disable random wave spawns so only the requested sandbox item appears on demand.
    s.items->nextWave = INT_MAX;
    for (auto& p : s.items->pickups) p = Items::Pickup{};
    if (kind >= 0 && kind < Items::COUNT + Items::ACTIVE_COUNT) {
        spawnSandboxItem(s, kind);
    }
}

bool ModesExt::spawnSandboxItem(State& s, int kind) {
    if (s.garden3D || kind < 0 || kind >= Items::COUNT + Items::ACTIVE_COUNT) return false;
    sandboxItem = kind;
    // Find player's current army centroid to spawn the test pickup right nearby.
    long sx = 0, sy = 0;
    int n = 0;
    for (auto* d : s.dots) {
        if (d->team == s.me) { sx += d->x; sy += d->y; n++; }
    }
    int cx = n > 0 ? int(sx / n) : s.map->width / 2;
    int cy = n > 0 ? int(sy / n) : s.map->height / 2;

    const int W = s.map->width, H = s.map->height;
    const int R = Items::PICKUP_RADIUS + 1;
    int px = -1, py = -1;
    for (int dist = 24; dist <= 180 && px < 0; dist += 8) {
        for (int k = 0; k < 24; k++) {
            double a = k * 3.1415926535 * 2.0 / 24.0;
            int tx = cx + int(std::cos(a) * dist);
            int ty = cy + int(std::sin(a) * dist);
            if (tx < std::max(20, R + 1) || tx >= W - std::max(20, R + 1) || ty < R + 4 || ty >= H - R - 4) continue;
            bool clear = true;
            for (int dy = -R; dy <= R && clear; dy++) {
                for (int dx = -R; dx <= R; dx++) {
                    if (s.map->isWall(tx + dx, ty + dy) || s.field[tx + dx][ty + dy] != nullptr) {
                        clear = false;
                        break;
                    }
                }
            }
            if (clear) { px = tx; py = ty; break; }
        }
    }
    if (px < 0) return false;

    // Place in slot 0 with snappy low HP (180 instead of 1200 -> ~0.35s devour for effortless testing).
    s.items->pickups[0] = Items::Pickup{};
    s.items->pickups[0].kind = kind;
    s.items->pickups[0].x = px;
    s.items->pickups[0].y = py;
    s.items->pickups[0].hp = 180;
    s.items->resetSpawned = false;
    return true;
}

int ModesExt::terrainAt(const State& s, int x, int y) const {
    if (!(flags & FLAG_TERRAIN_STORM) || !s.garden3D || attr.empty() || attrW <= 0 || attrH <= 0) return 0;
    int ix = std::clamp(x * attrW / std::max(1, s.map->width), 0, attrW - 1);
    int iy = std::clamp(y * attrH / std::max(1, s.map->height), 0, attrH - 1);
    return int(attr[iy * attrW + ix]);
}

int ModesExt::speedPercent(const State& s, const Dot& d, int baseExtraPercent) const {
    int pct = 100 + baseExtraPercent;
    if ((flags & FLAG_KING) && d.isKing) pct -= 14;
    if ((flags & FLAG_TERRAIN_STORM) && s.garden3D) {
        int t = terrainAt(s, d.x, d.y);
        if (t == 1) pct += 15;      // 古道急行军 +15%
        else if (t == 2) pct -= 20; // 林间/浅滩阻滞 -20%
    }
    if (flags & FLAG_GENE) {
        int g = genes[d.team];
        if (g == GENE_VISCOUS) pct -= 8;
        else if (g == GENE_MERCURY) pct += 18;
    }
    return std::max(45, std::min(190, pct));
}

int ModesExt::defenseMultiplierPercent(const State& s, const Dot& defender) const {
    int mult = 100;
    if ((flags & FLAG_TERRAIN_STORM) && s.garden3D) {
        if (terrainAt(s, defender.x, defender.y) == 2) mult += 20; // 林间/浅滩防御 +20%
    }
    if ((flags & FLAG_GENE) && genes[defender.team] == GENE_VISCOUS) {
        mult += 15; // 高粘稠护甲防御 +15%
    }
    return mult;
}

int ModesExt::freezeDuration(int targetTeam, int baseMs) const {
    if ((flags & FLAG_GENE) && targetTeam >= 0 && targetTeam < MAX_TEAMS && genes[targetTeam] == GENE_FROSTBREAK) {
        return std::max(1000, baseMs / 2);
    }
    return baseMs;
}

void ModesExt::onDotHealedNeighbor(State& s, Dot& target) {
    if ((flags & FLAG_KING) && target.isKing && target.kingHp < target.kingMaxHp) {
        target.kingHp++;
        target.health = static_cast<unsigned char>(
            std::max(1, int(target.kingHp * MAX_HEALTH / std::max<uint16_t>(1, target.kingMaxHp))));
    }
}

void ModesExt::captureKing(State& s, Dot& king, int attackerTeam) {
    const int loser = king.team;
    const int kx = king.x, ky = king.y;
    king.isKing = false;
    king.kingHp = 0;
    king.kingMaxHp = 0;

    int flipped = 0;
    for (auto* d : s.dots) {
        if (d->team != loser) continue;
        d->team = static_cast<unsigned char>(attackerTeam);
        d->health = MAX_HEALTH / 2;
        d->damageQuarter = 0;
        d->expeditionDamage = 0;
        d->expeditionSpeed = 0;
        d->armorCarry = 0;
        d->squad = 0;
        d->fingerSlot = -1;
        d->wallSlideSteps = 0;
        d->freezeUntil = 0;
        d->freezeImmuneUntil = 0;
        d->isKing = false;
        d->kingHp = 0;
        d->kingMaxHp = 0;
        flipped++;
    }
    s.players[loser].score = 0;
    s.players[attackerTeam].score += flipped;
    s.items->until[loser].fill(0);
    s.items->pending[loser] = 0;
    s.items->deathOwner[loser] = -1;
    stragglerSinceMs[loser] = -1;
    stragglerLastScore[loser] = 0;
    s.items->audioCaptures[attackerTeam] += std::min(20, flipped);

    kingEventSerial++;
    kingEventLoser = loser;
    kingEventWinner = attackerTeam;
    kingEventX = kx;
    kingEventY = ky;
    kingEventFlipped = flipped;
    kingEventAtMs = currentClock(s);
}

void ModesExt::applyPostConvertGenes(State& s, Dot& converted, int attackerTeam, int prevTeam) {
    if (!(flags & FLAG_GENE)) return;
    if (genes[attackerTeam] == GENE_MERCURY) {
        converted.health = static_cast<unsigned char>(std::max(1, int(converted.health) - 1));
    }
    if (genes[attackerTeam] == GENE_SIPHON) {
        int healed = 0;
        const int W = s.map->width, H = s.map->height;
        for (int dy = -2; dy <= 2 && healed < 3; dy++) {
            for (int dx = -2; dx <= 2 && healed < 3; dx++) {
                if (dx == 0 && dy == 0) continue;
                int nx = int(converted.x) + dx, ny = int(converted.y) + dy;
                if (nx < 0 || nx >= W || ny < 0 || ny >= H) continue;
                Dot* f = s.field[nx][ny];
                if (f && f->team == attackerTeam) {
                    if (f->isKing && f->kingHp < f->kingMaxHp) {
                        f->kingHp++;
                        healed++;
                    } else if (f->health < MAX_HEALTH) {
                        f->health++;
                        healed++;
                    }
                }
            }
        }
    }
    if (prevTeam >= 0 && prevTeam < MAX_TEAMS && genes[prevTeam] == GENE_FROSTBREAK) {
        if (s.items->until[prevTeam][Items::FREEZE] > s.items->elapsed) {
            s.items->freezeBrokenMs[prevTeam] = std::min(Items::FREEZE_BREAK_CAP_MS, s.items->freezeBrokenMs[prevTeam] + 220);
            s.items->until[prevTeam][Items::FREEZE] =
                std::max(s.items->elapsed, s.items->until[prevTeam][Items::FREEZE] - 350);
        }
    }
}

bool ModesExt::handleContact(State& s, Dot& defender, Dot& attacker, int attackPercent, int baseDefensePercent) {
    if ((flags & (FLAG_KING | FLAG_TERRAIN_STORM | FLAG_GENE)) == 0) return false;
    const bool kingActive = (flags & FLAG_KING) && defender.isKing;
    const int defMult = defenseMultiplierPercent(s, defender);
    const int totalDefense = std::max(50, baseDefensePercent * defMult / 100);

    const int baseImpact = s.localFlow ? s.localFlow->impactQuarters * 250 : 750;
    // 1) King Core has 2x defensive armor and takes multi-hit siege damage; falling converts the entire enemy army!
    if (kingActive) {
        const int kingDefense = totalDefense * 2;
        defender.expeditionDamage += uint16_t(std::max(1, baseImpact * attackPercent / kingDefense));
        while (defender.expeditionDamage >= 1000) {
            defender.expeditionDamage -= 1000;
            if (defender.kingHp > 0) defender.kingHp--;
            if (defender.kingHp == 0) {
                captureKing(s, defender, attacker.team);
                return true;
            }
            defender.health = static_cast<unsigned char>(
                std::max(1, int(defender.kingHp * MAX_HEALTH / std::max<uint16_t>(1, defender.kingMaxHp))));
        }
        return true;
    }

    // 2) GENE_ROUT (溃散威慑): surrounded on >=5 sides and weakened -> instant morale rout!
    if ((flags & FLAG_GENE) && genes[attacker.team] == GENE_ROUT && defender.health <= 5) {
        int surround = 0;
        const int W = s.map->width, H = s.map->height;
        for (int dy = -1; dy <= 1; dy++) {
            for (int dx = -1; dx <= 1; dx++) {
                if (dx == 0 && dy == 0) continue;
                int nx = int(defender.x) + dx, ny = int(defender.y) + dy;
                if (nx < 0 || nx >= W || ny < 0 || ny >= H) continue;
                Dot* adj = s.field[nx][ny];
                if (adj && s.allied(adj->team, attacker.team)) surround++;
            }
        }
        if (surround >= 5) {
            int prev = defender.team;
            s.players[prev].score--;
            s.players[attacker.team].score++;
            defender.team = attacker.team;
            defender.health = MAX_HEALTH / 2;
            defender.damageQuarter = 0;
            defender.expeditionDamage = 0;
            defender.expeditionSpeed = 0;
            defender.squad = attacker.squad;
            defender.fingerSlot = attacker.fingerSlot;
            defender.wallSlideSteps = 0;
            defender.armorCarry = 0;
            defender.freezeUntil = 0;
            defender.freezeImmuneUntil = 0;
            applyPostConvertGenes(s, defender, attacker.team, prev);
            return true;
        }
    }

    // 3) Unified damage with terrain/gene modifiers when any modifier is active.
    if (defMult != 100 || (flags & FLAG_GENE)) {
        int prev = defender.team;
        defender.expeditionDamage += uint16_t(std::max(1, baseImpact * attackPercent / totalDefense));
        while (defender.expeditionDamage >= 1000) {
            defender.expeditionDamage -= 1000;
            if (--defender.health == 0) {
                s.players[prev].score--;
                s.players[attacker.team].score++;
                defender.team = attacker.team;
                defender.health = MAX_HEALTH / 2;
                defender.expeditionDamage = 0;
                defender.expeditionSpeed = 0;
                defender.squad = attacker.squad;
            defender.fingerSlot = attacker.fingerSlot;
            defender.wallSlideSteps = 0;
                defender.damageQuarter = 0;
                defender.armorCarry = 0;
                defender.freezeUntil = 0;
                defender.freezeImmuneUntil = 0;
                applyPostConvertGenes(s, defender, attacker.team, prev);
                break;
            }
        }
        return true;
    }
    return false;
}

void ModesExt::onKingLostToHazard(State& s, int team) {
    if (!(flags & FLAG_KING) || team < 0 || team >= s.teamCount || s.players[team].score <= 0) return;
    if (findKing(s, team) != nullptr) return;
    long sx = 0, sy = 0;
    int n = 0;
    for (auto* d : s.dots) if (d->team == team) { sx += d->x; sy += d->y; n++; }
    if (n <= 0) return;
    int cx = int(sx / n), cy = int(sy / n);
    Dot* heir = nullptr;
    int best = INT_MAX;
    for (auto* d : s.dots) {
        if (d->team != team) continue;
        int dd = sqi(int(d->x) - cx) + sqi(int(d->y) - cy);
        if (dd < best) { best = dd; heir = d; }
    }
    if (heir) {
        const uint16_t maxHp = s.garden3D ? 180 : 150;
        heir->isKing = true;
        heir->kingMaxHp = maxHp;
        heir->kingHp = std::max<uint16_t>(20, maxHp * 2 / 5);
        heir->health = static_cast<unsigned char>(std::max(1, int(heir->kingHp * MAX_HEALTH / maxHp)));
    }
}

void ModesExt::advanceDeltaRing(int clk) {
    int b = std::max(0, clk) / 250;
    if (deltaBucket < 0) {
        deltaBucket = b;
        return;
    }
    if (b < deltaBucket) {
        for (auto& row : deltaRing) row.fill(0);
        deltaBucket = b;
        return;
    }
    int diff = b - deltaBucket;
    if (diff >= DELTA_BUCKETS) {
        for (auto& row : deltaRing) row.fill(0);
    } else {
        for (int i = 1; i <= diff; i++) {
            deltaRing[(deltaBucket + i) % DELTA_BUCKETS].fill(0);
        }
    }
    deltaBucket = b;
}

int ModesExt::rollingNetDelta(int team) const {
    if (team < 0 || team >= MAX_TEAMS || deltaBucket < 0) return 0;
    int sum = 0;
    for (int i = 0; i < DELTA_BUCKETS; i++) sum += deltaRing[i][team];
    return sum;
}

int ModesExt::stragglerRemainMs(const State& s, int team) const {
    if (team < 0 || team >= MAX_TEAMS || stragglerSinceMs[team] < 0) return 0;
    const int clk = currentClock(s);
    if (clk < stragglerSinceMs[team]) return 0;
    return std::max(0, 10000 - (clk - stragglerSinceMs[team]));
}

void ModesExt::recordConversion(const State& s, int attackerTeam, int prevTeam, int x, int y) {
    const int clk = currentClock(s);
    advanceDeltaRing(clk);
    int slot = deltaBucket % DELTA_BUCKETS;
    if (attackerTeam >= 0 && attackerTeam < MAX_TEAMS) deltaRing[slot][attackerTeam]++;
    if (prevTeam >= 0 && prevTeam < MAX_TEAMS) deltaRing[slot][prevTeam]--;
    if (attackerTeam < 0 || attackerTeam >= s.teamCount) return;

    int surround = 0;
    const int W = s.map->width, H = s.map->height;
    for (int dy = -1; dy <= 1; dy++) {
        for (int dx = -1; dx <= 1; dx++) {
            if (dx == 0 && dy == 0) continue;
            int nx = x + dx, ny = y + dy;
            if (nx < 0 || nx >= W || ny < 0 || ny >= H) continue;
            const Dot* adj = s.field[nx][ny];
            if (adj && s.allied(adj->team, attackerTeam)) surround++;
        }
    }
    if (surround < 3) return;
    int tier = (surround >= 5) ? 2 : 1;
    if (clk - flankBucketAtMs < 600 && flankAccumTeam == attackerTeam &&
        std::abs(x - flankAccumX) + std::abs(y - flankAccumY) < 96) {
        flankAccumCount++;
        if (tier > flankAccumTier) flankAccumTier = tier;
        flankAccumX = (flankAccumX * 3 + x) / 4;
        flankAccumY = (flankAccumY * 3 + y) / 4;
    } else {
        flankBucketAtMs = clk;
        flankAccumTeam = attackerTeam;
        flankAccumX = x;
        flankAccumY = y;
        flankAccumCount = 1;
        flankAccumTier = tier;
    }
    if (flankAccumCount >= 4 && (clk - flankLastEmitMs >= 900 || clk < flankLastEmitMs)) {
        flankEventSerial++;
        flankEventTeam = attackerTeam;
        flankEventX = flankAccumX;
        flankEventY = flankAccumY;
        flankEventCount = flankAccumCount;
        flankEventTier = flankAccumTier;
        flankLastEmitMs = clk;
        flankAccumCount = 0;
    }
}

void ModesExt::stepEndgameRout(State& s, int clk) {
    if (s.items && (s.items->warmup > 0 || s.items->blackHoleActive())) return;
    if (clk < 15000) return;
    const int total = int(s.dots.size());
    if (total < 120) return;
    int aliveTeams = 0;
    for (int t = 0; t < s.teamCount; t++) {
        if (s.players[t].score > 0) aliveTeams++;
    }
    if (aliveTeams <= 1) return;

    for (int t = 0; t < s.teamCount; t++) {
        const int sc = s.players[t].score;
        if (sc > 0 && sc <= 40 && sc * 200 < total * 3) {
            if (stragglerSinceMs[t] < 0 || sc > stragglerLastScore[t] || clk < stragglerSinceMs[t]) {
                stragglerSinceMs[t] = clk;
                stragglerLastScore[t] = sc;
                continue;
            }
            stragglerLastScore[t] = sc;
            if (clk - stragglerSinceMs[t] < 10000) continue;

            int winner = -1, bestScore = 0;
            for (int e = 0; e < s.teamCount; e++) {
                if (e != t && !s.allied(t, e) && s.players[e].score > bestScore) {
                    bestScore = s.players[e].score;
                    winner = e;
                }
            }
            if (winner < 0) continue;
            int flipped = 0;
            for (auto* d : s.dots) {
                if (d->team != t) continue;
                d->team = static_cast<unsigned char>(winner);
                d->health = MAX_HEALTH / 2;
                d->damageQuarter = 0;
                d->expeditionDamage = 0;
                d->expeditionSpeed = 0;
                d->armorCarry = 0;
                d->squad = 0;
                d->fingerSlot = -1;
                d->wallSlideSteps = 0;
                d->freezeUntil = 0;
                d->freezeImmuneUntil = 0;
                d->isKing = false;
                d->kingHp = 0;
                d->kingMaxHp = 0;
                flipped++;
            }
            s.players[t].score = 0;
            s.players[winner].score += flipped;
            if (s.items) {
                s.items->until[t].fill(0);
                s.items->pending[t] = 0;
                s.items->deathOwner[t] = -1;
            }
            stragglerSinceMs[t] = -1;
            stragglerLastScore[t] = 0;
            routEventSerial++;
            routEventLoser = t;
            routEventWinner = winner;
            routEventFlipped = flipped;
        } else {
            stragglerSinceMs[t] = -1;
            stragglerLastScore[t] = 0;
        }
    }
}

void ModesExt::step(State& s) {
    const int clk = currentClock(s);
    if (clk / 250 != deltaBucket) advanceDeltaRing(clk);
    if (flags == 0) return;

    // 1) Shrinking tidal storm boundary (3D island & 2D classic/large)
    if ((flags & FLAG_TERRAIN_STORM) && stormStage > 0) {
        int aliveTeams = 0;
        for (int t = 0; t < s.teamCount; t++) if (s.players[t].score > 0) aliveTeams++;
        // Accelerate endgame when only <=2 armies remain.
        if (stormStage == 1 && (clk >= stormStartMs || (aliveTeams <= 2 && clk >= 15000))) {
            stormStage = 2;
            stormStartMs = clk;
        }
        if (stormStage == 2) {
            int dt = std::max(0, clk - stormStartMs);
            int dur = aliveTeams <= 2 ? (stormDurationMs * 3 / 4) : stormDurationMs;
            float frac = std::min(1.0f, float(dt) / float(std::max(1, dur)));
            stormRadius = stormStartRadius - int((stormStartRadius - stormTarget) * frac);

            if (clk >= stormNextTickMs) {
                stormNextTickMs = clk + 450;
                const int r2 = stormRadius * stormRadius;
                size_t keep = 0;
                std::array<bool, MAX_TEAMS> lostKing{};
                for (size_t i = 0; i < s.dots.size(); i++) {
                    Dot* d = s.dots[i];
                    int dd = sqi(int(d->x) - stormX) + sqi(int(d->y) - stormY);
                    if (dd > r2) {
                        if (d->isKing) {
                            if (d->kingHp > 1) {
                                d->kingHp--;
                                d->health = static_cast<unsigned char>(
                                    std::max(1, int(d->kingHp * MAX_HEALTH / std::max<uint16_t>(1, d->kingMaxHp))));
                                s.dots[keep++] = d;
                            } else {
                                s.field[d->x][d->y] = nullptr;
                                s.players[d->team].score--;
                                lostKing[d->team] = true;
                                delete d;
                            }
                        } else if (d->health > 1) {
                            d->health--;
                            s.dots[keep++] = d;
                        } else {
                            s.field[d->x][d->y] = nullptr;
                            s.players[d->team].score--;
                            delete d;
                        }
                    } else {
                        s.dots[keep++] = d;
                    }
                }
                if (keep != s.dots.size()) {
                    s.dots.resize(keep);
                    s.points.resize(keep * 3, 0);
                    s.colours.resize(keep * 4, 1);
                    for (int t = 0; t < s.teamCount; t++) {
                        if (lostKing[t]) onKingLostToHazard(s, t);
                    }
                }
            }
        }
    }

    // 2) Refresh Fog-of-War grid at ~12 Hz (every 84ms of simulation time)
    if ((flags & FLAG_FOG) && (clk - fogClock >= 84 || clk < fogClock)) {
        refreshFog(s, s.me);
    }

    // 3) Endgame tiny straggler morale surrender (solo/local only; exempt in sandbox/expedition)
    if ((flags & FLAG_ENDGAME_FAIR) && !(flags & FLAG_SANDBOX) && !s.expeditionMode &&
        (clk - routCheckMs >= 250 || clk < routCheckMs)) {
        routCheckMs = clk;
        stepEndgameRout(s, clk);
    }
}

void ModesExt::refreshFog(const State& s, int viewer) {
    if (!(flags & FLAG_FOG)) return;
    if (fogRaw.size() != size_t(FOG_W * FOG_H)) fogRaw.assign(FOG_W * FOG_H, 36);
    if (fogSmooth.size() != size_t(FOG_W * FOG_H)) fogSmooth.assign(FOG_W * FOG_H, 36);

    // Decay live sight (255) back into explored dim haze (118); unseen remains 36.
    for (auto& v : fogRaw) {
        if (v > 118) v = 118;
    }

    // Collect deduplicated scout cells for viewer and allies (at most ~256 cells -> ultra fast).
    const int W = std::max(1, s.map->width);
    const int H = std::max(1, s.map->height);
    std::vector<uint8_t> occupied(FOG_W * FOG_H, 0);
    for (const auto* d : s.dots) {
        if (!s.allied(viewer, d->team)) continue;
        int gx = std::clamp(int(d->x) * FOG_W / W, 0, FOG_W - 1);
        int gy = std::clamp(int(d->y) * FOG_H / H, 0, FOG_H - 1);
        occupied[gy * FOG_W + gx] = 1;
    }

    // Scale sight radius cleanly for 2D classic/large vs 3D island.
    const int R = s.garden3D ? 6 : (W > 1200 ? 8 : 11);
    const int R2 = s.garden3D ? 34 : (W > 1200 ? 64 : 121);
    // A wide 3D chart keeps the sight distance of a first chart in world
    // units. Its fog cells are larger and not square, so test real lengths.
    const int yard = s.items ? s.items->yard(W) : W;
    const bool wide = yard != W;
    const int64_t cellX2 = int64_t(W * 16 / FOG_W) * (W * 16 / FOG_W), cellY2 = int64_t(H * 16 / FOG_H) * (H * 16 / FOG_H);
    const int64_t reach = int64_t(yard) * 16 * 11 / FOG_W, reach2 = reach * reach;
    const int Rx = wide ? std::max(3, 1 + yard * 11 / std::max(1, W)) : R;
    const int Ry = wide ? std::max(3, 1 + int(int64_t(yard) * 11 * FOG_H / (int64_t(FOG_W) * std::max(1, H)))) : R;
    for (int sy = 0; sy < FOG_H; sy++) {
        for (int sx = 0; sx < FOG_W; sx++) {
            if (!occupied[sy * FOG_W + sx]) continue;
            int y0 = std::max(0, sy - Ry), y1 = std::min(FOG_H - 1, sy + Ry);
            int x0 = std::max(0, sx - Rx), x1 = std::min(FOG_W - 1, sx + Rx);
            for (int ty = y0; ty <= y1; ty++) {
                int dy = ty - sy;
                int dy2 = dy * dy;
                for (int tx = x0; tx <= x1; tx++) {
                    int dx = tx - sx;
                    if (wide ? int64_t(dx) * dx * cellX2 + int64_t(dy2) * cellY2 <= reach2 : dx * dx + dy2 <= R2) {
                        fogRaw[ty * FOG_W + tx] = 255;
                    }
                }
            }
        }
    }

    // Also illuminate player's home spawn lightly so spawn never opens pitch black.
    if (viewer >= 0 && viewer < s.teamCount && s.players[viewer].score > 0) {
        int hx = std::clamp(s.birthX[viewer] * FOG_W / W, 0, FOG_W - 1);
        int hy = std::clamp(s.birthY[viewer] * FOG_H / H, 0, FOG_H - 1);
        const int hR = s.garden3D ? 3 : 5;
        const int hR2 = hR * hR + 1;
        for (int dy = -hR; dy <= hR; dy++) {
            for (int dx = -hR; dx <= hR; dx++) {
                int tx = hx + dx, ty = hy + dy;
                if (tx >= 0 && tx < FOG_W && ty >= 0 && ty < FOG_H && dx * dx + dy * dy <= hR2) {
                    fogRaw[ty * FOG_W + tx] = std::max<uint8_t>(fogRaw[ty * FOG_W + tx], 195);
                }
            }
        }
    }

    // 1-pass 3x3 tent blur for silky cloud-soft visibility fringes.
    for (int y = 0; y < FOG_H; y++) {
        int ym = std::max(0, y - 1), yp = std::min(FOG_H - 1, y + 1);
        for (int x = 0; x < FOG_W; x++) {
            int xm = std::max(0, x - 1), xp = std::min(FOG_W - 1, x + 1);
            int sum = fogRaw[y * FOG_W + x] * 4
                    + (fogRaw[y * FOG_W + xm] + fogRaw[y * FOG_W + xp] + fogRaw[ym * FOG_W + x] + fogRaw[yp * FOG_W + x]) * 2
                    + (fogRaw[ym * FOG_W + xm] + fogRaw[ym * FOG_W + xp] + fogRaw[yp * FOG_W + xm] + fogRaw[yp * FOG_W + xp]);
            fogSmooth[y * FOG_W + x] = static_cast<uint8_t>(sum >> 4);
        }
    }
    fogClock = currentClock(s);
    fogVersion++;
}

bool ModesExt::isVisibleTo(const State& s, int viewer, int x, int y) const {
    if (!(flags & FLAG_FOG) || fogRaw.size() != size_t(FOG_W * FOG_H)) return true;
    if (viewer < 0 || viewer >= s.teamCount || viewer != s.me || s.players[viewer].score <= 0) return true;
    int gx = std::clamp(x * FOG_W / std::max(1, s.map->width), 0, FOG_W - 1);
    int gy = std::clamp(y * FOG_H / std::max(1, s.map->height), 0, FOG_H - 1);
    return fogRaw[gy * FOG_W + gx] >= 180;
}

const Dot* ModesExt::findKing(const State& s, int team) const {
    for (const auto* d : s.dots) {
        if (d->team == team && d->isKing) return d;
    }
    return nullptr;
}

bool ModesExt::enemyKingVisible(const State& s, int viewer, const Dot& king) const {
    if (s.allied(viewer, king.team)) return true;
    if (s.items->concealedFrom(s, viewer, king.team)) return false;
    if (s.expedition) return s.expedition->enemyVisible(s, viewer, king.x, king.y);
    if ((flags & FLAG_FOG) && !isVisibleTo(s, viewer, king.x, king.y)) return false;
    return true;
}

std::vector<int> ModesExt::snapshot(const State& s, int viewer) const {
    std::vector<int> out;
    out.reserve(20 + s.teamCount * 6 + 12);
    out.push_back(MAGIC);
    out.push_back(flags);
    out.push_back(s.teamCount);
    out.push_back(offer[0]);
    out.push_back(offer[1]);
    out.push_back(offer[2]);
    out.push_back(stormStage);
    out.push_back(stormX);
    out.push_back(stormY);
    out.push_back(stormRadius);
    out.push_back(stormTarget);
    int countdown = stormStage == 1 ? std::max(0, stormStartMs - currentClock(s)) : 0;
    out.push_back(countdown);
    out.push_back(kingEventSerial);
    out.push_back(kingEventLoser);
    out.push_back(kingEventWinner);
    out.push_back(kingEventX);
    out.push_back(kingEventY);
    out.push_back(kingEventFlipped);
    out.push_back(kingEventAtMs);
    out.push_back(sandboxItem);

    for (int t = 0; t < s.teamCount; t++) {
        out.push_back(genes[t]);
        const Dot* k = (flags & FLAG_KING) ? findKing(s, t) : nullptr;
        if (k && enemyKingVisible(s, viewer, *k)) {
            out.push_back(1);
            out.push_back(k->x);
            out.push_back(k->y);
            out.push_back(k->kingHp);
            out.push_back(k->kingMaxHp);
        } else {
            out.push_back(0);
            out.push_back(0);
            out.push_back(0);
            out.push_back(0);
            out.push_back(0);
        }
    }
    // Optional v2.16 read-only telemetry tail (12 ints; older readers stop at 20 + teamCount * 6).
    bool flankVisible = flankEventSerial > 0 && (!(flags & FLAG_FOG) || isVisibleTo(s, viewer, flankEventX, flankEventY));
    out.push_back(TELEMETRY_MAGIC);
    out.push_back(flankVisible ? flankEventSerial : 0);
    out.push_back(flankVisible ? flankEventTeam : -1);
    out.push_back(flankVisible ? flankEventX : 0);
    out.push_back(flankVisible ? flankEventY : 0);
    out.push_back(flankVisible ? flankEventCount : 0);
    out.push_back(flankVisible ? flankEventTier : 0);
    out.push_back(rollingNetDelta(viewer));
    out.push_back(routEventSerial);
    out.push_back(routEventLoser);
    out.push_back(routEventWinner);
    out.push_back(routEventFlipped);
    return out;
}

void ModesExt::append3DKingProps(const State& s, int viewer, std::vector<float>& props) const {
    if (!(flags & FLAG_KING)) return;
    for (int t = 0; t < s.teamCount; t++) {
        const Dot* k = findKing(s, t);
        if (!k || !enemyKingVisible(s, viewer, *k)) continue;
        float hpFrac = float(k->kingHp) / float(std::max<uint16_t>(1, k->kingMaxHp));
        // Prop type 130 = live King Core (id = -5000 - team, scale = 5.5, status = isOwn, progress = hpFrac)
        float rec[8] = {
            130.0f, float(-5000 - t), float(k->x) + 0.5f, float(k->y) + 0.5f,
            5.5f, float(t), t == viewer ? 1.0f : 0.0f, hpFrac
        };
        props.insert(props.end(), rec, rec + 8);
    }
    if (kingEventSerial > 0) {
        // Prop type 131 = King Captured Victory Burst (status = event time in sec, progress = flipped count)
        float rec[8] = {
            131.0f, float(-600000 - kingEventSerial), float(kingEventX) + 0.5f, float(kingEventY) + 0.5f,
            1.0f, float(kingEventWinner), float(kingEventAtMs) / 1000.0f, float(kingEventFlipped)
        };
        props.insert(props.end(), rec, rec + 8);
    }
}
