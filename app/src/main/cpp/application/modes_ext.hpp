// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once
#include <array>
#include <cstdint>
#include <vector>
#include "info.hpp"
class State;
class Dot;

/** Optional tactical gameplay extensions (King Core, Genes, Terrain/Storm, Fog, Sandbox). */
class ModesExt {
public:
    static constexpr int FLAG_KING          = 1 << 0;
    static constexpr int FLAG_TERRAIN_STORM = 1 << 1;
    static constexpr int FLAG_GENE          = 1 << 2;
    static constexpr int FLAG_FOG           = 1 << 3;
    static constexpr int FLAG_SANDBOX       = 1 << 4;
    static constexpr int FLAG_NO_ITEMS      = 1 << 5;
    static constexpr int FLAG_BALANCED_ITEMS = 1 << 6;
    static constexpr int FLAG_ENDGAME_FAIR  = 1 << 7; // Solo/local only: preserves LAN v33 parity with 2.15 when flags==0.

    enum Gene {
        GENE_NONE = 0,
        GENE_VISCOUS = 1,    // 受击减伤+15%, 移速-8%
        GENE_MERCURY = 2,    // 移速+18%, 新转化液滴初始血量-1
        GENE_SIPHON = 3,     // 转化敌军时给周围友军回血
        GENE_FROSTBREAK = 4, // 冻结时长减半，受击加速破冰
        GENE_ROUT = 5,       // 五面合围且敌方残血直接士气溃散转化
        GENE_COUNT = 6
    };

    static constexpr int FOG_W = 128;
    static constexpr int FOG_H = 80;
    static constexpr int MAGIC = 0x4c574d31;
    static constexpr int TELEMETRY_MAGIC = 0x4c575432;

    int flags = 0;
    int sandboxItem = -1;
    uint32_t rng = 1;

    // Genes per team + 3 offered choices for the human player.
    std::array<int, MAX_TEAMS> genes{};
    std::array<int, 3> offer{GENE_VISCOUS, GENE_MERCURY, GENE_SIPHON};
    bool geneChosen = false;
    // Seats steered by people. Every device in a room must hand out the same
    // genes, so never derive this from the local viewer. 0 = solo (s.me).
    unsigned humanSeats = 0;

    // Strategic terrain grid (204x128 from terrain_attr.bin: 0=meadow, 1=road, 2=grove/bank).
    int attrW = 0, attrH = 0;
    std::vector<uint8_t> attr;

    // Shrinking storm boundary (3D island & 2D classic/large).
    int stormStage = 0; // 0=off, 1=warning, 2=shrinking
    int stormX = 1632, stormY = 1024;
    int stormStartRadius = 1320;
    int stormRadius = 1950, stormTarget = 220;
    int stormStartMs = 45000;
    int stormDurationMs = 180000;
    int stormNextTickMs = 0;

    // Last king-capture event for HUD & 3D burst presentation.
    int kingEventSerial = 0;
    int kingEventLoser = -1;
    int kingEventWinner = -1;
    int kingEventX = 0, kingEventY = 0;
    int kingEventFlipped = 0;
    int kingEventAtMs = 0;

    // Fog of war (128x80 single-byte visibility mask: 36 unseen, 118 explored, 255 live sight).
    std::vector<uint8_t> fogRaw;
    std::vector<uint8_t> fogSmooth;
    int fogClock = -1000;
    int fogVersion = 0;

    // Endgame straggler morale surrender state (solo/local FLAG_ENDGAME_FAIR).
    std::array<int, MAX_TEAMS> stragglerSinceMs{};
    std::array<int, MAX_TEAMS> stragglerLastScore{};
    int routCheckMs = 0;
    int routEventSerial = 0;
    int routEventLoser = -1;
    int routEventWinner = -1;
    int routEventFlipped = 0;

    // Read-only combat telemetry (flank/surround bursts & rolling 3s net conversion delta).
    // Never consumed by simulation rules, RNG or LAN state hash.
    static constexpr int DELTA_BUCKETS = 12; // 12 * 250ms = 3.0s
    std::array<std::array<int, MAX_TEAMS>, DELTA_BUCKETS> deltaRing{};
    int deltaBucket = -1;
    int flankBucketAtMs = -10000;
    int flankAccumTeam = -1, flankAccumX = 0, flankAccumY = 0, flankAccumCount = 0, flankAccumTier = 0;
    int flankLastEmitMs = -10000;
    int flankEventSerial = 0, flankEventTeam = -1, flankEventX = 0, flankEventY = 0, flankEventCount = 0, flankEventTier = 0;

    explicit ModesExt(int seed);

    void configure(State& s, int newFlags, int sandboxKind = -1);
    void selectGene(State& s, int team, int geneId);
    bool spawnSandboxItem(State& s, int kind);
    void onRewind(State& s);

    int terrainAt(const State& s, int x, int y) const;
    int speedPercent(const State& s, const Dot& d, int baseExtraPercent) const;
    int defenseMultiplierPercent(const State& s, const Dot& defender) const;
    int freezeDuration(int targetTeam, int baseMs) const;

    bool handleContact(State& s, Dot& defender, Dot& attacker, int attackPercent, int baseDefensePercent);
    void onDotHealedNeighbor(State& s, Dot& target);
    void onKingLostToHazard(State& s, int team);

    void step(State& s);
    void refreshFog(const State& s, int viewer);
    bool isVisibleTo(const State& s, int viewer, int x, int y) const;
    void recordConversion(const State& s, int attackerTeam, int prevTeam, int x, int y);

    const Dot* findKing(const State& s, int team) const;
    int rollingNetDelta(int team) const;
    int stragglerRemainMs(const State& s, int team) const;
    bool enemyKingVisible(const State& s, int viewer, const Dot& king) const;
    std::vector<int> snapshot(const State& s, int viewer) const;
    void append3DKingProps(const State& s, int viewer, std::vector<float>& props) const;

private:
    unsigned nextRng();
    void initKings(State& s);
    void initTerrainAndStorm(State& s);
    void initGenes(State& s);
    void initSandbox(State& s, int kind);
    void captureKing(State& s, Dot& king, int attackerTeam);
    void applyPostConvertGenes(State& s, Dot& converted, int attackerTeam, int prevTeam);
    int currentClock(const State& s) const;
    void advanceDeltaRing(int clk);
    void stepEndgameRout(State& s, int clk);
};
