// SPDX-License-Identifier: GPL-3.0-or-later
// Windows PC dual-track map catalog shim (overrides application/map_catalog.hpp via /Iwin_shims).
// - PC Widescreen mode (default): strict 16:9 grids (960x540 classic, 1920x1080 4x large) for 2K/4K PC maps.
// - Android LAN mode: original 5:3 grids (800x480 classic, 1600x960 4x large) for 100% Android 2.15 sync.
#pragma once

namespace map_catalog {
static constexpr int COUNT = 59;
static constexpr int IDS[COUNT] = {
    1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20,
    21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40,
    41, 42, 43, 44, 45, 46, 47, 48, 49, 50, 51, 52, 53, 54, 55, 56, 57, 58, 59
};
extern bool g_pcWidescreenMode;
inline void setPcWidescreenMode(bool enabled) { g_pcWidescreenMode = enabled; }
inline bool isPcWidescreenMode() { return g_pcWidescreenMode; }
inline int width(int id) { return g_pcWidescreenMode ? (id >= 50 ? 1920 : 960) : (id >= 50 ? 1600 : 800); }
inline int height(int id) { return g_pcWidescreenMode ? (id >= 50 ? 1080 : 540) : (id >= 50 ? 960 : 480); }
inline int idAt(unsigned index) { return IDS[index % COUNT]; }
inline int resolveExplicit(int id) {
    for (int active : IDS) if (id == active) return id;
    return IDS[0];
}
}
