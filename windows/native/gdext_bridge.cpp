// SPDX-License-Identifier: GPL-3.0-or-later
// Windows x64 GDExtension bridge for Liquid Wars OS (Godot 4.7.2).
// Directly compiles and drives the canonical C++ simulation in app/src/main/cpp/application/.

#include "gdext/gdextension_interface.h"

#include <aclib.hpp>
#include "state.hpp"
#include "ai.hpp"
#include "move.hpp"
#include "items.hpp"
#include "operations.hpp"
#include "expedition.hpp"
#include "modes_ext.hpp"
#include "garden3d.hpp"
#include "local_tactics.hpp"
#include "minimap_sight.hpp"
#include "model_observation.hpp"
#include "visual_palette.hpp"
#include "map_catalog.hpp"
#include "haoke_updates_win.hpp"

#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <deque>
#include <mutex>
#include <string>
#include <unordered_map>
#include <vector>

ACLib* acLib = nullptr;

namespace {

std::mutex g_stateMutex;
std::mutex g_cmdMutex;
LocalTactics g_localPlanner;

struct ExpCmd {
    int actor, serial, kind, group, x, y;
};
std::deque<ExpCmd> g_expCommands;
int g_lastVisibleDots = 0;

// Read-only cosmetic 2D living-liquid visual state (keyed by Dot::visualId; never affects simulation or LAN!)
struct VisDot2D {
    float x = 0.0f;
    float y = 0.0f;
    float vx = 0.0f;
    float vy = 0.0f;
    float stretch = 1.0f;
    float ang = 0.0f;
    uint32_t seenGen = 0;
};
std::unordered_map<uint64_t, VisDot2D> g_vis2d;
uint32_t g_vis2dGen = 0;
float g_vis2dTime = 0.0f;
std::vector<float> g_flowWakes; // Packed [x, y, vx, vy, team, ...] for water wake ripples

void resetVisual2D() {
    g_vis2d.clear();
    g_vis2dGen = 0;
    g_vis2dTime = 0.0f;
    g_flowWakes.clear();
}

void clearExpeditionCommands() {
    std::lock_guard<std::mutex> lock(g_cmdMutex);
    g_expCommands.clear();
}

void drainExpeditionCommands() {
    std::deque<ExpCmd> next;
    {
        std::lock_guard<std::mutex> lock(g_cmdMutex);
        next.swap(g_expCommands);
    }
    if (!state || !state->expedition) return;
    for (auto c : next) {
        if (c.serial < 0) c.serial = state->expedition->seats[c.actor].lastCommand + 1;
        if (c.kind == 100) state->expedition->purchase(*state, c.actor, c.serial, c.x);
        else state->expedition->command(*state, c.actor, c.serial, c.kind, c.group, c.x, c.y);
    }
}

void applyPlayerPosition(int team, const short* x, const short* y) {
    if (!state || team < 0 || team >= state->teamCount) return;
    if (state->operations->command(*state, team, x, y)) return;
    if (x[0] >= 0 || (x[0] == -2 && x[4] != -3)) state->operations->direct(team);
    for (int i = 0; i < 5; ++i) {
        state->players[team].x[i] = x[i];
        state->players[team].y[i] = y[i];
    }
}

// ============================================================================
// GDExtension C API function table
// ============================================================================
struct GDExtApi {
    GDExtensionClassLibraryPtr library = nullptr;

    GDExtensionInterfaceVariantNewNil variant_new_nil = nullptr;
    GDExtensionInterfaceVariantNewCopy variant_new_copy = nullptr;
    GDExtensionInterfaceVariantDestroy variant_destroy = nullptr;
    GDExtensionInterfaceVariantCall variant_call = nullptr;
    GDExtensionInterfaceVariantConstruct variant_construct = nullptr;
    GDExtensionInterfaceGetVariantFromTypeConstructor get_variant_from_type_constructor = nullptr;
    GDExtensionInterfaceGetVariantToTypeConstructor get_variant_to_type_constructor = nullptr;
    GDExtensionInterfaceGetVariantGetInternalPtrFunc variant_get_ptr_internal_getter = nullptr;
    GDExtensionInterfaceVariantGetPtrDestructor variant_get_ptr_destructor = nullptr;

    GDExtensionInterfaceStringNewWithUtf8Chars string_new_with_utf8_chars = nullptr;
    GDExtensionInterfaceStringToUtf8Chars string_to_utf8_chars = nullptr;
    GDExtensionInterfaceStringNameNewWithUtf8Chars string_name_new_with_utf8_chars = nullptr;

    GDExtensionInterfacePackedByteArrayOperatorIndex packed_byte_index = nullptr;
    GDExtensionInterfacePackedByteArrayOperatorIndexConst packed_byte_index_const = nullptr;
    GDExtensionInterfacePackedInt32ArrayOperatorIndex packed_int32_index = nullptr;
    GDExtensionInterfacePackedInt32ArrayOperatorIndexConst packed_int32_index_const = nullptr;
    GDExtensionInterfacePackedFloat32ArrayOperatorIndex packed_float32_index = nullptr;

    GDExtensionInterfaceClassdbConstructObject classdb_construct_object = nullptr;
    GDExtensionInterfaceClassdbRegisterExtensionClass3 classdb_register_extension_class3 = nullptr;
    GDExtensionInterfaceClassdbRegisterExtensionClassMethod classdb_register_extension_class_method = nullptr;
    GDExtensionInterfaceClassdbUnregisterExtensionClass classdb_unregister_extension_class = nullptr;
    GDExtensionInterfaceObjectSetInstance object_set_instance = nullptr;

    // Cached type converters
    GDExtensionVariantFromTypeConstructorFunc from_bool = nullptr;
    GDExtensionVariantFromTypeConstructorFunc from_int = nullptr;
    GDExtensionVariantFromTypeConstructorFunc from_float = nullptr;
    GDExtensionVariantFromTypeConstructorFunc from_string = nullptr;

    GDExtensionTypeFromVariantConstructorFunc to_bool = nullptr;
    GDExtensionTypeFromVariantConstructorFunc to_int = nullptr;
    GDExtensionTypeFromVariantConstructorFunc to_float = nullptr;
    GDExtensionTypeFromVariantConstructorFunc to_string = nullptr;

    GDExtensionVariantGetInternalPtrFunc ptr_packed_byte = nullptr;
    GDExtensionVariantGetInternalPtrFunc ptr_packed_int32 = nullptr;
    GDExtensionVariantGetInternalPtrFunc ptr_packed_float32 = nullptr;

    GDExtensionPtrDestructor destroy_string = nullptr;
    GDExtensionPtrDestructor destroy_string_name = nullptr;
} g_api;

struct alignas(8) RawString { uint8_t data[16]{}; };
struct alignas(8) RawStringName { uint8_t data[16]{}; };
struct alignas(8) RawVariant { uint8_t data[64]{}; };

struct ScopedString {
    RawString raw;
    explicit ScopedString(const char* s = "") {
        g_api.string_new_with_utf8_chars(&raw, s ? s : "");
    }
    ~ScopedString() {
        g_api.destroy_string(&raw);
    }
    GDExtensionStringPtr ptr() { return &raw; }
};

struct ScopedStringName {
    RawStringName raw;
    explicit ScopedStringName(const char* s = "") {
        g_api.string_name_new_with_utf8_chars(&raw, s ? s : "");
    }
    ~ScopedStringName() {
        g_api.destroy_string_name(&raw);
    }
    GDExtensionStringNamePtr ptr() { return &raw; }
    GDExtensionConstStringNamePtr cptr() const { return &raw; }
};

struct ScopedVariant {
    RawVariant raw;
    ScopedVariant() { g_api.variant_new_nil(&raw); }
    explicit ScopedVariant(int64_t v) { g_api.from_int(&raw, &v); }
    ~ScopedVariant() { g_api.variant_destroy(&raw); }
    GDExtensionVariantPtr ptr() { return &raw; }
    GDExtensionConstVariantPtr cptr() const { return &raw; }
};

// ============================================================================
// Argument readers & Return writers
// ============================================================================
int64_t argInt(const GDExtensionConstVariantPtr* args, GDExtensionInt argc, int idx, int64_t fallback = 0) {
    if (idx < 0 || idx >= argc || !args[idx]) return fallback;
    int64_t v = fallback;
    g_api.to_int(&v, const_cast<GDExtensionVariantPtr>(args[idx]));
    return v;
}

double argFloat(const GDExtensionConstVariantPtr* args, GDExtensionInt argc, int idx, double fallback = 0.0) {
    if (idx < 0 || idx >= argc || !args[idx]) return fallback;
    double v = fallback;
    g_api.to_float(&v, const_cast<GDExtensionVariantPtr>(args[idx]));
    return v;
}

bool argBool(const GDExtensionConstVariantPtr* args, GDExtensionInt argc, int idx, bool fallback = false) {
    if (idx < 0 || idx >= argc || !args[idx]) return fallback;
    GDExtensionBool v = fallback ? 1 : 0;
    g_api.to_bool(&v, const_cast<GDExtensionVariantPtr>(args[idx]));
    return v != 0;
}

std::string argString(const GDExtensionConstVariantPtr* args, GDExtensionInt argc, int idx) {
    if (idx < 0 || idx >= argc || !args[idx]) return "";
    RawString s{};
    g_api.to_string(&s, const_cast<GDExtensionVariantPtr>(args[idx]));
    GDExtensionInt len = g_api.string_to_utf8_chars(&s, nullptr, 0);
    std::string out;
    if (len > 0) {
        out.resize(size_t(len));
        g_api.string_to_utf8_chars(&s, &out[0], len);
    }
    g_api.destroy_string(&s);
    return out;
}

std::vector<uint8_t> argPackedBytes(const GDExtensionConstVariantPtr* args, GDExtensionInt argc, int idx) {
    std::vector<uint8_t> out;
    if (idx < 0 || idx >= argc || !args[idx]) return out;
    RawVariant copy{};
    g_api.variant_new_copy(&copy, args[idx]);
    ScopedStringName snSize("size");
    RawVariant retSize{};
    GDExtensionCallError err{};
    g_api.variant_call(&copy, snSize.cptr(), nullptr, 0, &retSize, &err);
    int64_t n = 0;
    if (err.error == GDEXTENSION_CALL_OK) {
        g_api.to_int(&n, &retSize);
    }
    g_api.variant_destroy(&retSize);
    if (n > 0 && n < 2000000) {
        void* raw = g_api.ptr_packed_byte(&copy);
        if (raw) {
            const uint8_t* p = g_api.packed_byte_index_const(raw, 0);
            if (p) out.assign(p, p + size_t(n));
        }
    }
    g_api.variant_destroy(&copy);
    return out;
}

std::vector<int32_t> argPackedInt32(const GDExtensionConstVariantPtr* args, GDExtensionInt argc, int idx) {
    std::vector<int32_t> out;
    if (idx < 0 || idx >= argc || !args[idx]) return out;
    RawVariant copy{};
    g_api.variant_new_copy(&copy, args[idx]);
    ScopedStringName snSize("size");
    RawVariant retSize{};
    GDExtensionCallError err{};
    g_api.variant_call(&copy, snSize.cptr(), nullptr, 0, &retSize, &err);
    int64_t n = 0;
    if (err.error == GDEXTENSION_CALL_OK) {
        g_api.to_int(&n, &retSize);
    }
    g_api.variant_destroy(&retSize);
    if (n > 0 && n < 2000000) {
        void* raw = g_api.ptr_packed_int32(&copy);
        if (raw) {
            const int32_t* p = g_api.packed_int32_index_const(raw, 0);
            if (p) out.assign(p, p + size_t(n));
        }
    }
    g_api.variant_destroy(&copy);
    return out;
}

void retNil(GDExtensionVariantPtr r_ret) {
    if (r_ret) g_api.variant_new_nil(r_ret);
}

void retBool(GDExtensionVariantPtr r_ret, bool v) {
    if (!r_ret) return;
    GDExtensionBool b = v ? 1 : 0;
    g_api.from_bool(r_ret, &b);
}

void retInt(GDExtensionVariantPtr r_ret, int64_t v) {
    if (!r_ret) return;
    g_api.from_int(r_ret, &v);
}

void retString(GDExtensionVariantPtr r_ret, const std::string& str) {
    if (!r_ret) return;
    ScopedString s(str.c_str());
    g_api.from_string(r_ret, s.ptr());
}

void retPackedInt32(GDExtensionVariantPtr r_ret, const int32_t* data, size_t count) {
    if (!r_ret) return;
    GDExtensionCallError err{};
    g_api.variant_construct(GDEXTENSION_VARIANT_TYPE_PACKED_INT32_ARRAY, r_ret, nullptr, 0, &err);
    if (count == 0 || !data) return;
    ScopedStringName snResize("resize");
    ScopedVariant vLen(static_cast<int64_t>(count));
    GDExtensionConstVariantPtr callArgs[1] = { vLen.cptr() };
    RawVariant tmpRet{};
    g_api.variant_call(r_ret, snResize.cptr(), callArgs, 1, &tmpRet, &err);
    g_api.variant_destroy(&tmpRet);
    void* raw = g_api.ptr_packed_int32(r_ret);
    if (raw) {
        int32_t* dst = g_api.packed_int32_index(raw, 0);
        if (dst) std::memcpy(dst, data, count * sizeof(int32_t));
    }
}

void retPackedInt32(GDExtensionVariantPtr r_ret, const std::vector<int>& vec) {
    static_assert(sizeof(int) == sizeof(int32_t), "int must be 32-bit");
    retPackedInt32(r_ret, reinterpret_cast<const int32_t*>(vec.data()), vec.size());
}

void retPackedFloat32(GDExtensionVariantPtr r_ret, const float* data, size_t count) {
    if (!r_ret) return;
    GDExtensionCallError err{};
    g_api.variant_construct(GDEXTENSION_VARIANT_TYPE_PACKED_FLOAT32_ARRAY, r_ret, nullptr, 0, &err);
    if (count == 0 || !data) return;
    ScopedStringName snResize("resize");
    ScopedVariant vLen(static_cast<int64_t>(count));
    GDExtensionConstVariantPtr callArgs[1] = { vLen.cptr() };
    RawVariant tmpRet{};
    g_api.variant_call(r_ret, snResize.cptr(), callArgs, 1, &tmpRet, &err);
    g_api.variant_destroy(&tmpRet);
    void* raw = g_api.ptr_packed_float32(r_ret);
    if (raw) {
        float* dst = g_api.packed_float32_index(raw, 0);
        if (dst) std::memcpy(dst, data, count * sizeof(float));
    }
}

void retPackedBytes(GDExtensionVariantPtr r_ret, const uint8_t* data, size_t count) {
    if (!r_ret) return;
    GDExtensionCallError err{};
    g_api.variant_construct(GDEXTENSION_VARIANT_TYPE_PACKED_BYTE_ARRAY, r_ret, nullptr, 0, &err);
    if (count == 0 || !data) return;
    ScopedStringName snResize("resize");
    ScopedVariant vLen(static_cast<int64_t>(count));
    GDExtensionConstVariantPtr callArgs[1] = { vLen.cptr() };
    RawVariant tmpRet{};
    g_api.variant_call(r_ret, snResize.cptr(), callArgs, 1, &tmpRet, &err);
    g_api.variant_destroy(&tmpRet);
    void* raw = g_api.ptr_packed_byte(r_ret);
    if (raw) {
        uint8_t* dst = g_api.packed_byte_index(raw, 0);
        if (dst) std::memcpy(dst, data, count);
    }
}

// ============================================================================
// LiquidWarsCore instance & bound methods
// ============================================================================
struct LiquidWarsCoreInstance {
    int dummy = 1;
};

using MethodHandler = void (*)(const GDExtensionConstVariantPtr* args, GDExtensionInt argc, GDExtensionVariantPtr r_ret);

void methodDispatcher(void* userdata, GDExtensionClassInstancePtr, const GDExtensionConstVariantPtr* args,
                      GDExtensionInt argc, GDExtensionVariantPtr r_ret, GDExtensionCallError* r_err) {
    if (r_err) {
        r_err->error = GDEXTENSION_CALL_OK;
        r_err->argument = 0;
        r_err->expected = 0;
    }
    auto fn = reinterpret_cast<MethodHandler>(userdata);
    if (fn) fn(args, argc, r_ret);
    else retNil(r_ret);
}

// --- Method implementations ---

void fn_init_assets(const GDExtensionConstVariantPtr* args, GDExtensionInt argc, GDExtensionVariantPtr r_ret) {
    std::lock_guard<std::mutex> g(g_stateMutex);
    std::string root = argString(args, argc, 0);
    if (!acLib) acLib = new ACLib();
    if (!acAssets) acAssets = new ACAssets(root);
    else acAssets->setRoot(root);
    bool hasBlank = acAssets->getFileSize("maps/blank-map.png") > 0;
    retBool(r_ret, hasBlank);
}

void fn_is_garden_valid(const GDExtensionConstVariantPtr*, GDExtensionInt, GDExtensionVariantPtr r_ret) {
    std::lock_guard<std::mutex> g(g_stateMutex);
    retBool(r_ret, acAssets != nullptr && garden3d::assetsValid());
}

void fn_set_pc_map_mode(const GDExtensionConstVariantPtr* args, GDExtensionInt argc, GDExtensionVariantPtr r_ret) {
    std::lock_guard<std::mutex> g(g_stateMutex);
    map_catalog::setPcWidescreenMode(argBool(args, argc, 0, true));
    retNil(r_ret);
}

void fn_is_pc_map_mode(const GDExtensionConstVariantPtr*, GDExtensionInt, GDExtensionVariantPtr r_ret) {
    std::lock_guard<std::mutex> g(g_stateMutex);
    retBool(r_ret, map_catalog::isPcWidescreenMode());
}

void fn_set_pc_maps_dir(const GDExtensionConstVariantPtr* args, GDExtensionInt argc, GDExtensionVariantPtr r_ret) {
    std::lock_guard<std::mutex> g(g_stateMutex);
    std::string dir = argString(args, argc, 0);
    if (acAssets) acAssets->setPcMapsDir(dir);
    retNil(r_ret);
}

void fn_has_game(const GDExtensionConstVariantPtr*, GDExtensionInt, GDExtensionVariantPtr r_ret) {
    std::lock_guard<std::mutex> g(g_stateMutex);
    retBool(r_ret, state != nullptr);
}

void fn_destroy_game(const GDExtensionConstVariantPtr*, GDExtensionInt, GDExtensionVariantPtr r_ret) {
    std::lock_guard<std::mutex> g(g_stateMutex);
    g_localPlanner.reset();
    clearExpeditionCommands();
    garden3d::resetVisual();
    resetVisual2D();
    if (state) {
        State* s = state;
        state = nullptr;
        delete s;
    }
    g_lastVisibleDots = 0;
    retNil(r_ret);
}

void fn_create_2d(const GDExtensionConstVariantPtr* args, GDExtensionInt argc, GDExtensionVariantPtr r_ret) {
    std::lock_guard<std::mutex> g(g_stateMutex);
    if (!acAssets) { retBool(r_ret, false); return; }
    g_localPlanner.reset();
    clearExpeditionCommands();
    garden3d::resetVisual();
    resetVisual2D();
    if (state) { delete state; state = nullptr; }

    int team = static_cast<int>(argInt(args, argc, 0, 0));
    int mapId = static_cast<int>(argInt(args, argc, 1, 1));
    int seed = static_cast<int>(argInt(args, argc, 2, 12345));
    int dotsPerTeam = static_cast<int>(argInt(args, argc, 3, 400));
    state = new State(team, mapId, seed, dotsPerTeam, false, 0);
    retBool(r_ret, state != nullptr && state->map != nullptr);
}

void fn_create_expedition(const GDExtensionConstVariantPtr* args, GDExtensionInt argc, GDExtensionVariantPtr r_ret) {
    std::lock_guard<std::mutex> g(g_stateMutex);
    if (!acAssets || !garden3d::assetsValid()) { retBool(r_ret, false); return; }
    g_localPlanner.reset();
    clearExpeditionCommands();
    garden3d::resetVisual();
    resetVisual2D();
    if (state) { delete state; state = nullptr; }

    int team = static_cast<int>(argInt(args, argc, 0, 0));
    int seats = static_cast<int>(argInt(args, argc, 1, 6));
    int seed = static_cast<int>(argInt(args, argc, 2, 12345));
    if (seats < 2 || seats > MAX_TEAMS || team < 0 || team >= seats) {
        retBool(r_ret, false);
        return;
    }
    state = new State(team, garden3d::MAP_ID, seed, garden3d::START, true, seats);
    if (!state || state->dots.size() != size_t(seats * garden3d::START) || state->operations->sites.size() != 2) {
        delete state;
        state = nullptr;
        retBool(r_ret, false);
        return;
    }
    garden3d::beginMatch();
    garden3d::sampleStep();
    retBool(r_ret, true);
}

void fn_configure_alliances(const GDExtensionConstVariantPtr* args, GDExtensionInt argc, GDExtensionVariantPtr r_ret) {
    std::lock_guard<std::mutex> g(g_stateMutex);
    if (!state) { retNil(r_ret); return; }
    auto vec = argPackedInt32(args, argc, 0);
    if (vec.size() != 6) { retNil(r_ret); return; }
    bool solo = true, paired = true;
    int cnt[3] = {0, 0, 0};
    for (int p = 0; p < 6; ++p) {
        solo &= (vec[p] == p);
        if (vec[p] < 0 || vec[p] > 2) paired = false;
        else cnt[vec[p]]++;
    }
    paired = paired && cnt[0] == 2 && cnt[1] == 2 && cnt[2] == 2;
    if (solo || paired) {
        for (int p = 0; p < 6; ++p) state->alliances[p] = vec[p];
        g_localPlanner.reset();
    }
    retNil(r_ret);
}

void fn_configure_operations(const GDExtensionConstVariantPtr* args, GDExtensionInt argc, GDExtensionVariantPtr r_ret) {
    std::lock_guard<std::mutex> g(g_stateMutex);
    if (state) state->operations->configure(*state, static_cast<int>(argInt(args, argc, 0, 0)));
    retNil(r_ret);
}

void fn_configure_modes(const GDExtensionConstVariantPtr* args, GDExtensionInt argc, GDExtensionVariantPtr r_ret) {
    std::lock_guard<std::mutex> g(g_stateMutex);
    if (state && state->modes) {
        state->modes->configure(*state, static_cast<int>(argInt(args, argc, 0, 0)), static_cast<int>(argInt(args, argc, 1, -1)));
        if (state->garden3D) garden3d::sampleStep();
    }
    retNil(r_ret);
}

void fn_set_ai_difficulty(const GDExtensionConstVariantPtr* args, GDExtensionInt argc, GDExtensionVariantPtr r_ret) {
    std::lock_guard<std::mutex> g(g_stateMutex);
    if (state) {
        int lvl = static_cast<int>(argInt(args, argc, 0, 1));
        state->aiDifficulty = std::clamp(lvl, 0, 3);
    }
    retNil(r_ret);
}

void fn_select_gene(const GDExtensionConstVariantPtr* args, GDExtensionInt argc, GDExtensionVariantPtr r_ret) {
    std::lock_guard<std::mutex> g(g_stateMutex);
    if (state && state->modes) {
        state->modes->selectGene(*state, static_cast<int>(argInt(args, argc, 0, 0)), static_cast<int>(argInt(args, argc, 1, 0)));
        if (state->garden3D) garden3d::sampleStep();
    }
    retNil(r_ret);
}

void fn_spawn_sandbox_item(const GDExtensionConstVariantPtr* args, GDExtensionInt argc, GDExtensionVariantPtr r_ret) {
    std::lock_guard<std::mutex> g(g_stateMutex);
    bool ok = (state && state->modes) && state->modes->spawnSandboxItem(*state, static_cast<int>(argInt(args, argc, 0, 0)));
    retBool(r_ret, ok);
}

void fn_expedition_set_bot(const GDExtensionConstVariantPtr* args, GDExtensionInt argc, GDExtensionVariantPtr r_ret) {
    std::lock_guard<std::mutex> g(g_stateMutex);
    int team = static_cast<int>(argInt(args, argc, 0, 0));
    bool bot = argBool(args, argc, 1, true);
    if (state && state->expedition && team >= 0 && team < state->teamCount) {
        state->expedition->seats[team].bot = bot;
        if (!bot) state->operations->clearTeam(*state, team);
    }
    retNil(r_ret);
}

void fn_set_player_targets(const GDExtensionConstVariantPtr* args, GDExtensionInt argc, GDExtensionVariantPtr r_ret) {
    std::lock_guard<std::mutex> g(g_stateMutex);
    int team = static_cast<int>(argInt(args, argc, 0, 0));
    auto coords = argPackedInt32(args, argc, 1);
    if (coords.size() < 10) { retNil(r_ret); return; }
    short xs[5], ys[5];
    for (int i = 0; i < 5; ++i) {
        xs[i] = static_cast<short>(coords[i]);
        ys[i] = static_cast<short>(coords[5 + i]);
    }
    applyPlayerPosition(team, xs, ys);
    retNil(r_ret);
}

void fn_step_dots(const GDExtensionConstVariantPtr* args, GDExtensionInt argc, GDExtensionVariantPtr r_ret) {
    std::lock_guard<std::mutex> g(g_stateMutex);
    int count = std::clamp(static_cast<int>(argInt(args, argc, 0, 1)), 1, 30);
    if (!state) { retNil(r_ret); return; }
    for (int i = 0; i < count; ++i) {
        drainExpeditionCommands();
        Move::stepDots();
        if (state->garden3D) garden3d::sampleStep();
    }
    retNil(r_ret);
}

void fn_update_ai_targets(const GDExtensionConstVariantPtr* args, GDExtensionInt argc, GDExtensionVariantPtr r_ret) {
    std::lock_guard<std::mutex> g(g_stateMutex);
    if (!state) { retPackedInt32(r_ret, nullptr, 0); return; }
    unsigned mask = static_cast<unsigned>(argInt(args, argc, 0, 0)) & 63u;
    int level = static_cast<int>(argInt(args, argc, 1, 1));
    auto targets = g_localPlanner.plan(*state, mask, level);
    std::vector<int32_t> out(60);
    for (int i = 0; i < 60; ++i) out[i] = targets[i];
    retPackedInt32(r_ret, out.data(), out.size());
}

void fn_get_nearest_dot(const GDExtensionConstVariantPtr* args, GDExtensionInt argc, GDExtensionVariantPtr r_ret) {
    std::lock_guard<std::mutex> g(g_stateMutex);
    if (!state) { retInt(r_ret, 0); return; }
    int p = static_cast<int>(argInt(args, argc, 0, 0));
    short px = static_cast<short>(argInt(args, argc, 1, 0));
    short py = static_cast<short>(argInt(args, argc, 2, 0));
    retInt(r_ret, AI::getNearestDot(p, px, py));
}

void fn_get_initial_positions(const GDExtensionConstVariantPtr*, GDExtensionInt, GDExtensionVariantPtr r_ret) {
    std::lock_guard<std::mutex> g(g_stateMutex);
    if (!state) { retPackedInt32(r_ret, nullptr, 0); return; }
    std::vector<int32_t> out(size_t(state->teamCount) * 2);
    for (int p = 0; p < state->teamCount; ++p) {
        bool own = !state->expeditionMode || p == state->me;
        out[p * 2] = own ? state->players[p].x[0] : -1;
        out[p * 2 + 1] = own ? state->players[p].y[0] : -1;
    }
    retPackedInt32(r_ret, out.data(), out.size());
}

void fn_expedition_command(const GDExtensionConstVariantPtr* args, GDExtensionInt argc, GDExtensionVariantPtr r_ret) {
    int actor = static_cast<int>(argInt(args, argc, 0, 0));
    int serial = static_cast<int>(argInt(args, argc, 1, -1));
    int kind = static_cast<int>(argInt(args, argc, 2, 0));
    int group = static_cast<int>(argInt(args, argc, 3, 0));
    int x = static_cast<int>(argInt(args, argc, 4, 0));
    int y = static_cast<int>(argInt(args, argc, 5, 0));
    if (actor < 0 || actor >= MAX_TEAMS) { retBool(r_ret, false); return; }
    std::lock_guard<std::mutex> lock(g_cmdMutex);
    if (g_expCommands.size() >= 64) { retBool(r_ret, false); return; }
    g_expCommands.push_back({actor, serial, kind, group, x, y});
    retBool(r_ret, true);
}

void fn_set_time_sidebar(const GDExtensionConstVariantPtr* args, GDExtensionInt argc, GDExtensionVariantPtr r_ret) {
    std::lock_guard<std::mutex> g(g_stateMutex);
    if (state) state->timeSidebar = static_cast<float>(argFloat(args, argc, 0, 0.0));
    retNil(r_ret);
}

void fn_get_map_info(const GDExtensionConstVariantPtr*, GDExtensionInt, GDExtensionVariantPtr r_ret) {
    std::lock_guard<std::mutex> g(g_stateMutex);
    if (!state || !state->map) { retPackedInt32(r_ret, nullptr, 0); return; }
    int32_t info[6] = {
        state->map->width,
        state->map->height,
        state->teamCount,
        state->map->id,
        state->map->transform(),
        state->map->revision()
    };
    retPackedInt32(r_ret, info, 6);
}

void fn_get_map_openings(const GDExtensionConstVariantPtr*, GDExtensionInt, GDExtensionVariantPtr r_ret) {
    std::lock_guard<std::mutex> g(g_stateMutex);
    if (!state || !state->map) { retPackedInt32(r_ret, nullptr, 0); return; }
    const auto& opens = state->map->openings();
    const int w = state->map->width, h = state->map->height;
    std::vector<int32_t> out;
    out.reserve(opens.size() * 2);
    for (int cell : opens) {
        int wx = cell % w;
        int wy = cell / w;
        out.push_back(wx);
        out.push_back(h - 1 - wy); // Godot 2D top-down Y
    }
    retPackedInt32(r_ret, out.data(), out.size());
}

void fn_is_wall(const GDExtensionConstVariantPtr* args, GDExtensionInt argc, GDExtensionVariantPtr r_ret) {
    std::lock_guard<std::mutex> g(g_stateMutex);
    if (!state || !state->map) { retBool(r_ret, true); return; }
    int x = static_cast<int>(argInt(args, argc, 0, 0));
    int y = static_cast<int>(argInt(args, argc, 1, 0));
    retBool(r_ret, state->map->isWall(x, y));
}

// Read-only 2D diorama wall depth mask in Godot top-down orientation (w * h * 4 RGBA8):
//   R = current wall (255=wall, 0=floor)
//   G = interior bevel/elevation field (0 on floor, ramps 28..255 deeper inside wall)
//   B = original base wall before Stone Eater excavation (255=was wall)
//   A = 255
void fn_get_wall_mask_rgba(const GDExtensionConstVariantPtr*, GDExtensionInt, GDExtensionVariantPtr r_ret) {
    std::lock_guard<std::mutex> g(g_stateMutex);
    if (!state || !state->map) { retPackedBytes(r_ret, nullptr, 0); return; }
    const int w = state->map->width;
    const int h = state->map->height;
    const size_t n = size_t(w) * size_t(h);
    std::vector<uint8_t> cur(n, 0);
    std::vector<uint8_t> dist(n, 0);
    for (int gy = 0; gy < h; ++gy) {
        int wy = h - 1 - gy;
        for (int x = 0; x < w; ++x) {
            if (state->map->isWall(x, wy)) {
                cur[size_t(gy) * w + x] = 1;
                dist[size_t(gy) * w + x] = 16;
            }
        }
    }
    // Fast 2-pass Chamfer distance inside walls for crisp 3D bevel/slope shading (0..16 cells)
    for (int y = 0; y < h; ++y) {
        for (int x = 0; x < w; ++x) {
            size_t idx = size_t(y) * w + x;
            if (!cur[idx]) continue;
            uint8_t d = 16;
            if (x == 0 || y == 0) d = 1;
            else {
                d = std::min<uint8_t>(d, uint8_t(dist[idx - 1] + 1));
                d = std::min<uint8_t>(d, uint8_t(dist[idx - w] + 1));
            }
            dist[idx] = d;
        }
    }
    for (int y = h - 1; y >= 0; --y) {
        for (int x = w - 1; x >= 0; --x) {
            size_t idx = size_t(y) * w + x;
            if (!cur[idx]) continue;
            uint8_t d = dist[idx];
            if (x == w - 1 || y == h - 1) d = std::min<uint8_t>(d, 1);
            else {
                d = std::min<uint8_t>(d, uint8_t(dist[idx + 1] + 1));
                d = std::min<uint8_t>(d, uint8_t(dist[idx + w] + 1));
            }
            dist[idx] = d;
        }
    }
    // Mark excavated openings in base mask (B=255 where currently wall OR in openings list)
    std::vector<uint8_t> baseMask = cur;
    for (int cell : state->map->openings()) {
        int ox = cell % w;
        int oy = cell / w;
        int gy = h - 1 - oy;
        if (ox >= 0 && ox < w && gy >= 0 && gy < h) {
            baseMask[size_t(gy) * w + ox] = 1;
        }
    }
    std::vector<uint8_t> rgba(n * 4);
    for (size_t i = 0; i < n; ++i) {
        rgba[i * 4 + 0] = cur[i] ? 255 : 0;
        rgba[i * 4 + 1] = cur[i] ? uint8_t(std::min(255, int(dist[i]) * 16)) : 0;
        rgba[i * 4 + 2] = baseMask[i] ? 255 : 0;
        rgba[i * 4 + 3] = 255;
    }
    retPackedBytes(r_ret, rgba.data(), rgba.size());
}

// Read-only bounded spatial scan for active 2D front-line clash midpoints (up to 28 points).
// Returns packed [gx, gy, teamA, teamB, ...] in Godot 2D top-down coordinates.
void fn_get_2d_clash_points(const GDExtensionConstVariantPtr* args, GDExtensionInt argc, GDExtensionVariantPtr r_ret) {
    std::lock_guard<std::mutex> g(g_stateMutex);
    if (!state || !state->map || state->dots.size() < 8) {
        retPackedFloat32(r_ret, nullptr, 0);
        return;
    }
    int viewer = static_cast<int>(argInt(args, argc, 0, state->me));
    bool showAll = argBool(args, argc, 1, false);
    const int w = state->map->width;
    const int h = state->map->height;
    const int cellSz = 5;
    const int cols = (w + cellSz - 1) / cellSz;
    const int rows = (h + cellSz - 1) / cellSz;
    const size_t total = state->dots.size();
    const size_t stride = std::max<size_t>(1, total / 1600);

    static thread_local std::vector<int16_t> bucketTeam;
    static thread_local std::vector<int16_t> bucketX;
    static thread_local std::vector<int16_t> bucketY;
    const size_t bSize = size_t(cols) * size_t(rows);
    bucketTeam.assign(bSize, -1);
    bucketX.resize(bSize);
    bucketY.resize(bSize);

    std::vector<float> out;
    out.reserve(28 * 4);
    std::vector<uint8_t> coarseSeen(size_t((w / 18) + 2) * size_t((h / 18) + 2), 0);
    const int cCols = (w / 18) + 2;

    for (size_t i = 0; i < total && out.size() < 28 * 4; i += stride) {
        const Dot* d = state->dots[i];
        int t = d->team;
        if (t < 0 || t >= state->teamCount) continue;
        if (!showAll && state->items->concealedFrom(*state, viewer, t)) continue;
        if (!showAll && state->modes && (state->modes->flags & ModesExt::FLAG_FOG) && !state->allied(viewer, t) && !state->modes->isVisibleTo(*state, viewer, d->x, d->y)) continue;
        int bx = std::clamp(int(d->x) / cellSz, 0, cols - 1);
        int by = std::clamp(int(d->y) / cellSz, 0, rows - 1);
        size_t bIdx = size_t(by) * cols + bx;
        int prev = bucketTeam[bIdx];
        if (prev < 0) {
            bucketTeam[bIdx] = int16_t(t);
            bucketX[bIdx] = int16_t(d->x);
            bucketY[bIdx] = int16_t(d->y);
        } else if (prev != t && !state->allied(prev, t)) {
            int cx = int(d->x) / 18;
            int cy = int(d->y) / 18;
            size_t cIdx = size_t(cy) * cCols + cx;
            if (cIdx < coarseSeen.size() && !coarseSeen[cIdx]) {
                coarseSeen[cIdx] = 1;
                float mx = 0.5f * (float(d->x) + float(bucketX[bIdx])) + 0.5f;
                float my = float(h) - (0.5f * (float(d->y) + float(bucketY[bIdx])) + 0.5f);
                out.push_back(mx);
                out.push_back(my);
                out.push_back(float(prev));
                out.push_back(float(t));
            }
        }
    }
    retPackedFloat32(r_ret, out.data(), out.size());
}

// High-speed Godot 4 MultiMeshInstance2D buffer generator (TRANSFORM_2D + use_colors = 12 floats/instance)
// Layout per instance: [m00, m01, 0, px,  m10, m11, 0, py,  r, g, b, a]
// Purely read-only visual presentation: 60-144 FPS sub-pixel spring interpolation,
// velocity-aligned aerodynamic liquid elongation, and coherent living surface-tension undulation.
void emit_2d_particles_buffer(int viewer, bool showAll, float scale, int capacity, float rawDt, GDExtensionVariantPtr r_ret) {
    std::lock_guard<std::mutex> g(g_stateMutex);
    if (!state || !state->map || state->dots.empty()) {
        g_lastVisibleDots = 0;
        g_flowWakes.clear();
        retPackedFloat32(r_ret, nullptr, 0);
        return;
    }

    const float mapH = static_cast<float>(state->map->height);
    const auto& fx = *state->items;

    // Precompute per-team & per-health RGBA lookup table (same rules as graphics.cpp)
    float lut[MAX_TEAMS][MAX_HEALTH + 1][4];
    bool concealedTeam[MAX_TEAMS]{};
    for (int t = 0; t < state->teamCount && t < MAX_TEAMS; ++t) {
        bool freeze = fx.active(t, Items::FREEZE);
        bool phase = fx.active(t, Items::PHASE);
        bool invinc = fx.active(t, Items::INVINCIBLE);
        bool invis = fx.enabled && fx.active(t, Items::INVISIBLE);
        concealedTeam[t] = !showAll && invis && fx.concealedFrom(*state, viewer, t);
        for (int hp = 0; hp <= MAX_HEALTH; ++hp) {
            float rgb[3];
            visual::teamColour(t, hp / float(MAX_HEALTH), rgb);
            float a = 1.0f;
            if (freeze) {
                rgb[0] = rgb[0] * 0.40f + 0.42f * 0.60f;
                rgb[1] = rgb[1] * 0.40f + 0.82f * 0.60f;
                rgb[2] = rgb[2] * 0.40f + 1.00f * 0.60f;
            }
            if (phase) {
                rgb[0] = rgb[0] * 0.55f + 0.82f * 0.45f;
                rgb[1] = rgb[1] * 0.55f + 0.66f * 0.45f;
                rgb[2] = rgb[2] * 0.55f + 1.00f * 0.45f;
                a = 0.65f;
            }
            if (invinc) {
                rgb[0] = std::min(1.0f, rgb[0] * 0.45f + 0.65f);
                rgb[1] = std::min(1.0f, rgb[1] * 0.45f + 0.62f);
                rgb[2] = std::min(1.0f, rgb[2] * 0.45f + 0.35f);
            }
            if (invis && !concealedTeam[t]) a = 0.48f;
            lut[t][hp][0] = rgb[0];
            lut[t][hp][1] = rgb[1];
            lut[t][hp][2] = rgb[2];
            lut[t][hp][3] = a;
        }
    }

    const size_t total = state->dots.size();
    const size_t outInstances = capacity > 0 ? std::max(size_t(capacity), total) : total;
    static thread_local std::vector<float> buf;
    buf.resize(outInstances * 12);

    const bool animate = (rawDt > 0.0001f);
    const float dt = animate ? std::clamp(rawDt, 0.001f, 0.050f) : 0.0f;
    if (animate) {
        g_vis2dTime += dt;
    }
    ++g_vis2dGen;
    if (g_vis2d.bucket_count() < total * 2) {
        g_vis2d.reserve(std::max<size_t>(total * 2, 4096));
    }

    const float kPos = animate ? (1.0f - std::exp(-dt * 23.0f)) : 0.0f;
    const float kVel = animate ? (1.0f - std::exp(-dt * 11.5f)) : 0.0f;
    const float kStr = animate ? (1.0f - std::exp(-dt * 13.0f)) : 0.0f;
    const float kAng = animate ? (1.0f - std::exp(-dt * 16.0f)) : 0.0f;

    g_flowWakes.clear();
    const int wakeCell = 28;
    const int wakeCols = (state->map->width / wakeCell) + 2;
    const int wakeRows = (state->map->height / wakeCell) + 2;
    static thread_local std::vector<uint8_t> wakeSeen;
    wakeSeen.assign(size_t(wakeCols) * size_t(wakeRows), 0);

    const bool checkFog = !showAll && state->modes && (state->modes->flags & ModesExt::FLAG_FOG) != 0;
    size_t written = 0;
    float* dst = buf.data();
    for (const Dot* d : state->dots) {
        int t = d->team;
        if (t < 0 || t >= MAX_TEAMS || concealedTeam[t]) continue;
        if (checkFog && !state->allied(viewer, t) && !state->modes->isVisibleTo(*state, viewer, d->x, d->y)) continue;
        int hp = std::clamp(int(d->health), 0, MAX_HEALTH);
        const float* rgba = lut[t][hp];

        const float tx = static_cast<float>(d->x) + 0.5f;
        const float ty = mapH - (static_cast<float>(d->y) + 0.5f);

        auto it = g_vis2d.find(d->visualId);
        VisDot2D* vp = nullptr;
        if (it == g_vis2d.end()) {
            VisDot2D init{};
            init.x = tx;
            init.y = ty;
            init.stretch = 1.0f;
            init.ang = float(d->visualId & 1023u) * 0.0061359f;
            init.seenGen = g_vis2dGen;
            vp = &g_vis2d.emplace(d->visualId, init).first->second;
        } else {
            vp = &it->second;
            vp->seenGen = g_vis2dGen;
            if (animate) {
                float dx = tx - vp->x;
                float dy = ty - vp->y;
                float d2 = dx * dx + dy * dy;
                if (d2 > 30.0f * 30.0f) {
                    // Instant jump (Blink Teleport / Time Rewind): snap cleanly
                    vp->x = tx;
                    vp->y = ty;
                    vp->vx = 0.0f;
                    vp->vy = 0.0f;
                    vp->stretch = 1.0f;
                } else {
                    float stepX = dx * kPos;
                    float stepY = dy * kPos;
                    vp->x += stepX;
                    vp->y += stepY;
                    float ivx = stepX / dt;
                    float ivy = stepY / dt;
                    vp->vx += (ivx - vp->vx) * kVel;
                    vp->vy += (ivy - vp->vy) * kVel;
                }
            }
        }

        const float speed = std::sqrt(vp->vx * vp->vx + vp->vy * vp->vy);
        if (animate) {
            if (speed > 4.0f) {
                float targetAng = std::atan2(vp->vy, vp->vx);
                float diff = targetAng - vp->ang;
                while (diff > 3.14159265f) diff -= 6.2831853f;
                while (diff < -3.14159265f) diff += 6.2831853f;
                vp->ang += diff * kAng;
            }
            float targetStr = 1.0f + std::min(0.86f, speed * 0.0135f);
            vp->stretch += (targetStr - vp->stretch) * kStr;
        }

        // Collect sparse fast-moving vanguard wake anchors for delicate water ripples (up to 16)
        if (animate && speed > 24.0f && g_flowWakes.size() < 16 * 5) {
            int wx = std::clamp(int(vp->x) / wakeCell, 0, wakeCols - 1);
            int wy = std::clamp(int(vp->y) / wakeCell, 0, wakeRows - 1);
            size_t wIdx = size_t(wy) * wakeCols + wx;
            if (!wakeSeen[wIdx]) {
                wakeSeen[wIdx] = 1;
                g_flowWakes.push_back(vp->x);
                g_flowWakes.push_back(vp->y);
                g_flowWakes.push_back(vp->vx);
                g_flowWakes.push_back(vp->vy);
                g_flowWakes.push_back(float(t));
            }
        }

        // Coherent living fluid undulation (spatially continuous waves so neighbors glide harmoniously!)
        const float ca = std::cos(vp->ang);
        const float sa = std::sin(vp->ang);
        const float waveA = std::sin(vp->x * 0.062f + vp->y * 0.038f - g_vis2dTime * 4.2f);
        const float waveB = std::cos(vp->x * 0.044f - vp->y * 0.068f + g_vis2dTime * 3.1f);
        const float moveFactor = std::min(1.0f, speed / 34.0f);
        const float slosh = (0.18f + 0.42f * moveFactor) * waveB;
        const float drawX = vp->x - sa * slosh;
        const float drawY = vp->y + ca * slosh;

        const float breath = 1.0f + 0.055f * waveA;
        const float squeeze = 1.0f / std::sqrt(std::max(1.0f, vp->stretch));
        const float sx = scale * vp->stretch * breath;
        const float sy = scale * squeeze * breath;

        float* row = dst + written * 12;
        row[0] = ca * sx;  row[1] = -sa * sy; row[2] = 0.0f; row[3] = drawX;
        row[4] = sa * sx;  row[5] =  ca * sy; row[6] = 0.0f; row[7] = drawY;
        row[8] = rgba[0];  row[9] = rgba[1];  row[10] = rgba[2]; row[11] = rgba[3];
        ++written;
    }

    // Prune stale visualIds occasionally after Evaporate / Rewind so table stays lean
    if (g_vis2d.size() > total + 512) {
        for (auto it = g_vis2d.begin(); it != g_vis2d.end();) {
            if (it->second.seenGen != g_vis2dGen) it = g_vis2d.erase(it);
            else ++it;
        }
    }

    g_lastVisibleDots = static_cast<int>(written);
    if (capacity > 0 && outInstances > written) {
        std::memset(dst + written * 12, 0, (outInstances - written) * 12 * sizeof(float));
    }
    size_t emitCount = capacity > 0 ? outInstances : written;
    retPackedFloat32(r_ret, buf.data(), emitCount * 12);
}

void fn_get_2d_particles_buffer(const GDExtensionConstVariantPtr* args, GDExtensionInt argc, GDExtensionVariantPtr r_ret) {
    int viewer = static_cast<int>(argInt(args, argc, 0, 0));
    bool showAll = argBool(args, argc, 1, false);
    float scale = static_cast<float>(argFloat(args, argc, 2, 1.0));
    int capacity = static_cast<int>(argInt(args, argc, 3, 0));
    emit_2d_particles_buffer(viewer, showAll, scale, capacity, 0.0f, r_ret);
}

void fn_get_2d_particles_buffer_live(const GDExtensionConstVariantPtr* args, GDExtensionInt argc, GDExtensionVariantPtr r_ret) {
    int viewer = static_cast<int>(argInt(args, argc, 0, 0));
    bool showAll = argBool(args, argc, 1, false);
    float scale = static_cast<float>(argFloat(args, argc, 2, 1.0));
    int capacity = static_cast<int>(argInt(args, argc, 3, 0));
    float dt = static_cast<float>(argFloat(args, argc, 4, 0.016667));
    emit_2d_particles_buffer(viewer, showAll, scale, capacity, dt, r_ret);
}

void fn_get_2d_flow_wakes(const GDExtensionConstVariantPtr*, GDExtensionInt, GDExtensionVariantPtr r_ret) {
    std::lock_guard<std::mutex> g(g_stateMutex);
    if (g_flowWakes.empty()) {
        retPackedFloat32(r_ret, nullptr, 0);
        return;
    }
    retPackedFloat32(r_ret, g_flowWakes.data(), g_flowWakes.size());
}

void fn_get_last_visible_dots(const GDExtensionConstVariantPtr*, GDExtensionInt, GDExtensionVariantPtr r_ret) {
    std::lock_guard<std::mutex> g(g_stateMutex);
    retInt(r_ret, g_lastVisibleDots);
}

void fn_get_2d_gravity_lines(const GDExtensionConstVariantPtr* args, GDExtensionInt argc, GDExtensionVariantPtr r_ret) {
    std::lock_guard<std::mutex> g(g_stateMutex);
    if (!state || !state->map || !state->items->blackHoleActive()) {
        retPackedFloat32(r_ret, nullptr, 0);
        return;
    }
    int viewer = static_cast<int>(argInt(args, argc, 0, state->me));
    bool showAll = argBool(args, argc, 1, false);
    const float mapH = static_cast<float>(state->map->height);
    const float cx = state->map->width * 0.5f;
    const float cy = mapH * 0.5f;
    std::vector<float> lines;
    lines.reserve(std::min<size_t>(state->dots.size(), 4000) * 4);
    size_t step = std::max<size_t>(1, state->dots.size() / 2400);
    for (size_t i = 0; i < state->dots.size(); i += step) {
        const Dot* d = state->dots[i];
        if (!state->items->pulling(d->team) || (!showAll && state->items->concealedFrom(*state, viewer, d->team))) continue;
        float dx = cx - d->x, dy = cy - d->y;
        float dist = std::sqrt(dx * dx + dy * dy);
        if (dist < 0.1f) continue;
        float len = std::min(dist, 3.0f + (uint32_t(d->visualId * 2654435761u) % 17) * 0.12f);
        lines.push_back(float(d->x));
        lines.push_back(mapH - float(d->y));
        lines.push_back(float(d->x) + dx / dist * len);
        lines.push_back(mapH - (float(d->y) + dy / dist * len));
    }
    retPackedFloat32(r_ret, lines.data(), lines.size());
}

// --- Snapshots & State Queries ---

void fn_get_team_scores(const GDExtensionConstVariantPtr*, GDExtensionInt, GDExtensionVariantPtr r_ret) {
    std::lock_guard<std::mutex> g(g_stateMutex);
    if (!state) { retPackedInt32(r_ret, nullptr, 0); return; }
    std::vector<int32_t> scores(size_t(state->teamCount));
    for (int i = 0; i < state->teamCount; ++i) scores[i] = state->players[i].score;
    retPackedInt32(r_ret, scores.data(), scores.size());
}

void fn_get_item_snapshot(const GDExtensionConstVariantPtr*, GDExtensionInt, GDExtensionVariantPtr r_ret) {
    std::vector<int> cached;
    if (garden3d::hudSnapshot(0, cached)) { retPackedInt32(r_ret, cached); return; }
    std::lock_guard<std::mutex> g(g_stateMutex);
    if (!state) { retPackedInt32(r_ret, nullptr, 0); return; }
    auto values = state->items->snapshot(*state);
    retPackedInt32(r_ret, values);
}

void fn_get_operations_snapshot(const GDExtensionConstVariantPtr* args, GDExtensionInt argc, GDExtensionVariantPtr r_ret) {
    int viewer = static_cast<int>(argInt(args, argc, 0, 0));
    bool showAll = argBool(args, argc, 1, false);
    std::vector<int> cached;
    if (!showAll && garden3d::hudSnapshot(1, cached)) { retPackedInt32(r_ret, cached); return; }
    std::lock_guard<std::mutex> g(g_stateMutex);
    if (!state) { retPackedInt32(r_ret, nullptr, 0); return; }
    auto values = state->operations->snapshot(*state, viewer, showAll);
    retPackedInt32(r_ret, values);
}

void fn_get_operation_winner(const GDExtensionConstVariantPtr*, GDExtensionInt, GDExtensionVariantPtr r_ret) {
    std::lock_guard<std::mutex> g(g_stateMutex);
    retInt(r_ret, state ? state->operations->winningTeam(*state) : -1);
}

void fn_get_modes_snapshot(const GDExtensionConstVariantPtr*, GDExtensionInt, GDExtensionVariantPtr r_ret) {
    std::vector<int> cached;
    if (garden3d::hudSnapshot(6, cached)) { retPackedInt32(r_ret, cached); return; }
    std::lock_guard<std::mutex> g(g_stateMutex);
    if (!state || !state->modes) { retPackedInt32(r_ret, nullptr, 0); return; }
    auto values = state->modes->snapshot(*state, state->me);
    retPackedInt32(r_ret, values);
}

void fn_get_minimap_snapshot(const GDExtensionConstVariantPtr* args, GDExtensionInt argc, GDExtensionVariantPtr r_ret) {
    bool showAll = argBool(args, argc, 0, false);
    std::vector<int> cached;
    if (!showAll && garden3d::hudSnapshot(2, cached)) { retPackedInt32(r_ret, cached); return; }
    std::lock_guard<std::mutex> g(g_stateMutex);
    if (!state) { retPackedInt32(r_ret, nullptr, 0); return; }
    auto values = minimap_sight::snapshot(*state, showAll);
    retPackedInt32(r_ret, values);
}

void fn_get_expedition_snapshot(const GDExtensionConstVariantPtr*, GDExtensionInt, GDExtensionVariantPtr r_ret) {
    std::vector<int> values;
    garden3d::hudSnapshot(3, values);
    retPackedInt32(r_ret, values);
}

void fn_get_audio_snapshot(const GDExtensionConstVariantPtr* args, GDExtensionInt argc, GDExtensionVariantPtr r_ret) {
    int viewer = static_cast<int>(argInt(args, argc, 0, 0));
    bool showAll = argBool(args, argc, 1, false);
    std::vector<int> cached;
    if (garden3d::hudSnapshot(5, cached)) { retPackedInt32(r_ret, cached); return; }
    std::lock_guard<std::mutex> g(g_stateMutex);
    if (!state || viewer < 0 || viewer >= state->teamCount) { retPackedInt32(r_ret, nullptr, 0); return; }
    auto values = state->items->audioSnapshot(*state, viewer, showAll);
    retPackedInt32(r_ret, values);
}

void fn_get_play_time_ms(const GDExtensionConstVariantPtr*, GDExtensionInt, GDExtensionVariantPtr r_ret) {
    std::vector<int> cached;
    if (garden3d::hudSnapshot(4, cached) && !cached.empty()) { retInt(r_ret, cached[0]); return; }
    std::lock_guard<std::mutex> g(g_stateMutex);
    retInt(r_ret, state ? state->items->elapsed : 0);
}

void fn_get_total_particles(const GDExtensionConstVariantPtr*, GDExtensionInt, GDExtensionVariantPtr r_ret) {
    std::lock_guard<std::mutex> g(g_stateMutex);
    retInt(r_ret, state ? static_cast<int64_t>(state->dots.size()) : 0);
}

void fn_is_black_hole_active(const GDExtensionConstVariantPtr*, GDExtensionInt, GDExtensionVariantPtr r_ret) {
    std::lock_guard<std::mutex> g(g_stateMutex);
    retBool(r_ret, state != nullptr && state->items->blackHoleActive());
}

void fn_are_allied(const GDExtensionConstVariantPtr* args, GDExtensionInt argc, GDExtensionVariantPtr r_ret) {
    std::lock_guard<std::mutex> g(g_stateMutex);
    int a = static_cast<int>(argInt(args, argc, 0, 0));
    int b = static_cast<int>(argInt(args, argc, 1, 0));
    retBool(r_ret, state != nullptr && a >= 0 && a < 6 && b >= 0 && b < 6 && state->alliances[a] == state->alliances[b]);
}

void fn_get_alliance_score(const GDExtensionConstVariantPtr* args, GDExtensionInt argc, GDExtensionVariantPtr r_ret) {
    std::lock_guard<std::mutex> g(g_stateMutex);
    int a = static_cast<int>(argInt(args, argc, 0, 0));
    if (!state || a < 0 || a >= 6) { retInt(r_ret, 0); return; }
    int total = 0;
    for (int t = 0; t < 6; ++t) if (state->alliances[a] == state->alliances[t]) total += state->players[t].score;
    retInt(r_ret, total);
}

void fn_get_model_terrain(const GDExtensionConstVariantPtr*, GDExtensionInt, GDExtensionVariantPtr r_ret) {
    std::lock_guard<std::mutex> g(g_stateMutex);
    if (!state) { retPackedBytes(r_ret, nullptr, 0); return; }
    auto bytes = model_observation::terrain(*state);
    retPackedBytes(r_ret, bytes.data(), bytes.size());
}

// --- 3D Expedition Godot Bridge ---

void fn_godot_frame(const GDExtensionConstVariantPtr* args, GDExtensionInt argc, GDExtensionVariantPtr r_ret) {
    float x = static_cast<float>(argFloat(args, argc, 0, 0.0));
    float y = static_cast<float>(argFloat(args, argc, 1, 0.0));
    float w = static_cast<float>(argFloat(args, argc, 2, 640.0));
    float h = static_cast<float>(argFloat(args, argc, 3, 360.0));
    bool spectator = argBool(args, argc, 4, false);
    auto data = garden3d::godotFrame(x, y, w, h, spectator);
    retPackedFloat32(r_ret, data.data(), data.size());
}

void fn_godot_fog(const GDExtensionConstVariantPtr* args, GDExtensionInt argc, GDExtensionVariantPtr r_ret) {
    int lastVer = static_cast<int>(argInt(args, argc, 0, -1));
    int ver = 0;
    std::vector<uint8_t> bytes;
    if (!garden3d::fogData(ver, bytes)) {
        std::lock_guard<std::mutex> g(g_stateMutex);
        if (state && !state->garden3D && state->modes && (state->modes->flags & ModesExt::FLAG_FOG) && !state->modes->fogSmooth.empty()) {
            ver = state->modes->fogVersion;
            if (ver == lastVer) { retPackedBytes(r_ret, nullptr, 0); return; }
            bytes = state->modes->fogSmooth;
        } else {
            retPackedBytes(r_ret, nullptr, 0);
            return;
        }
    }
    if (ver == lastVer || bytes.empty()) {
        retPackedBytes(r_ret, nullptr, 0);
        return;
    }
    std::vector<uint8_t> out(4 + bytes.size());
    out[0] = uint8_t(ver & 255);
    out[1] = uint8_t((ver >> 8) & 255);
    out[2] = uint8_t((ver >> 16) & 255);
    out[3] = uint8_t((ver >> 24) & 255);
    std::memcpy(out.data() + 4, bytes.data(), bytes.size());
    retPackedBytes(r_ret, out.data(), out.size());
}

void fn_godot_storm(const GDExtensionConstVariantPtr*, GDExtensionInt, GDExtensionVariantPtr r_ret) {
    std::vector<float> s;
    {
        std::lock_guard<std::mutex> g(g_stateMutex);
        if (state && !state->garden3D && state->modes && (state->modes->flags & ModesExt::FLAG_TERRAIN_STORM)) {
            s = { float(state->modes->stormStage), float(state->modes->stormX), float(state->modes->stormY),
                  float(state->modes->stormRadius), float(state->modes->stormTarget) };
        }
    }
    if (s.empty()) garden3d::stormState(s);
    retPackedFloat32(r_ret, s.data(), s.size());
}

void fn_godot_sample_origin(const GDExtensionConstVariantPtr*, GDExtensionInt, GDExtensionVariantPtr r_ret) {
    std::lock_guard<std::mutex> g(g_stateMutex);
    if (!state) { retPackedInt32(r_ret, nullptr, 0); return; }
    int32_t origin[2] = { state->birthX[state->me], state->birthY[state->me] };
    retPackedInt32(r_ret, origin, 2);
}

void fn_godot_pause_visual(const GDExtensionConstVariantPtr* args, GDExtensionInt argc, GDExtensionVariantPtr r_ret) {
    std::lock_guard<std::mutex> g(g_stateMutex);
    bool paused = argBool(args, argc, 0, false);
    if (state && state->garden3D) garden3d::pauseVisual(paused);
    retNil(r_ret);
}

// --- Windows Formal System Language, Crypto, Authenticode & Haoke v2 Updates ---

static std::string jsonEscape(const std::string& s) {
    std::string out;
    out.reserve(s.size() + 8);
    for (unsigned char c : s) {
        if (c == '\\') out += "\\\\";
        else if (c == '"') out += "\\\"";
        else if (c == '\n') out += "\\n";
        else if (c == '\r') out += "\\r";
        else if (c == '\t') out += "\\t";
        else if (c < 0x20) {
            char buf[8];
            std::snprintf(buf, sizeof(buf), "\\u%04x", c);
            out += buf;
        } else {
            out.push_back(static_cast<char>(c));
        }
    }
    return out;
}

void fn_verify_ed25519_raw(const GDExtensionConstVariantPtr* args, GDExtensionInt argc, GDExtensionVariantPtr r_ret) {
    auto pub = argPackedBytes(args, argc, 0);
    auto msg = argPackedBytes(args, argc, 1);
    auto sig = argPackedBytes(args, argc, 2);
    if (pub.size() != 32 || sig.size() != 64) {
        retBool(r_ret, false);
        return;
    }
    bool ok = haoke_win::verifyEd25519Raw(pub.data(), msg.empty() ? nullptr : msg.data(), msg.size(), sig.data());
    retBool(r_ret, ok);
}

void fn_sha256_hex(const GDExtensionConstVariantPtr* args, GDExtensionInt argc, GDExtensionVariantPtr r_ret) {
    auto data = argPackedBytes(args, argc, 0);
    retString(r_ret, haoke_win::sha256Hex(data.empty() ? nullptr : data.data(), data.size()));
}

void fn_get_system_primary_language(const GDExtensionConstVariantPtr*, GDExtensionInt, GDExtensionVariantPtr r_ret) {
    retString(r_ret, haoke_win::getSystemPrimaryLanguage());
}

void fn_get_windows_os_version(const GDExtensionConstVariantPtr*, GDExtensionInt, GDExtensionVariantPtr r_ret) {
    retString(r_ret, haoke_win::getWindowsOsVersion());
}

void fn_get_exe_authenticode_json(const GDExtensionConstVariantPtr* args, GDExtensionInt argc, GDExtensionVariantPtr r_ret) {
    std::string optPath = argc > 0 ? argString(args, argc, 0) : "";
    auto info = haoke_win::getExeAuthenticodeInfo(optPath);
    std::string js = std::string("{\"signed\":") + (info.signedOk ? "true" : "false") +
                     ",\"publisher\":\"" + jsonEscape(info.publisher) +
                     "\",\"certificateSha256\":\"" + jsonEscape(info.certSha256) + "\"}";
    retString(r_ret, js);
}

void fn_start_haoke_update_fetch(const GDExtensionConstVariantPtr* args, GDExtensionInt argc, GDExtensionVariantPtr r_ret) {
    std::string url = argString(args, argc, 0);
    int timeoutMs = static_cast<int>(argInt(args, argc, 1, 12000));
    retInt(r_ret, static_cast<int64_t>(haoke_win::startUpdateFetch(url, timeoutMs)));
}

void fn_poll_haoke_update_fetch_json(const GDExtensionConstVariantPtr* args, GDExtensionInt argc, GDExtensionVariantPtr r_ret) {
    uint64_t genId = static_cast<uint64_t>(std::max<int64_t>(0, argInt(args, argc, 0, 0)));
    auto r = haoke_win::pollUpdateFetch(genId);
    std::string js = std::string("{\"done\":") + (r.done ? "true" : "false") +
                     ",\"ok\":" + (r.ok ? "true" : "false") +
                     ",\"httpStatus\":" + std::to_string(r.httpStatus) +
                     ",\"code\":\"" + jsonEscape(r.code) +
                     "\",\"body\":\"" + jsonEscape(r.body) + "\"}";
    retString(r_ret, js);
}

void fn_cancel_haoke_update_fetch(const GDExtensionConstVariantPtr*, GDExtensionInt, GDExtensionVariantPtr r_ret) {
    haoke_win::cancelUpdateFetch();
    retNil(r_ret);
}

// ============================================================================
// Registration helpers
// ============================================================================
GDExtensionObjectPtr coreCreateInstance(void*) {
    ScopedStringName snParent("RefCounted");
    ScopedStringName snSelf("LiquidWarsCore");
    GDExtensionObjectPtr obj = g_api.classdb_construct_object(snParent.cptr());
    auto* inst = new LiquidWarsCoreInstance();
    g_api.object_set_instance(obj, snSelf.cptr(), inst);
    return obj;
}

void coreFreeInstance(void*, GDExtensionClassInstancePtr p_instance) {
    delete static_cast<LiquidWarsCoreInstance*>(p_instance);
}

void registerMethod(const char* className, const char* methodName, MethodHandler fn,
                    GDExtensionVariantType retType, const std::vector<GDExtensionVariantType>& argTypes) {
    ScopedStringName snClass(className);
    ScopedStringName snMethod(methodName);
    ScopedStringName snEmpty("");
    ScopedString strEmpty("");

    GDExtensionPropertyInfo retInfo{};
    retInfo.type = retType;
    retInfo.name = snEmpty.ptr();
    retInfo.class_name = snEmpty.ptr();
    retInfo.hint = 0;
    retInfo.hint_string = strEmpty.ptr();
    retInfo.usage = 6; // PROPERTY_USAGE_DEFAULT

    std::vector<GDExtensionPropertyInfo> argInfos(argTypes.size());
    std::vector<GDExtensionClassMethodArgumentMetadata> argMeta(argTypes.size(), GDEXTENSION_METHOD_ARGUMENT_METADATA_NONE);
    for (size_t i = 0; i < argTypes.size(); ++i) {
        argInfos[i].type = argTypes[i];
        argInfos[i].name = snEmpty.ptr();
        argInfos[i].class_name = snEmpty.ptr();
        argInfos[i].hint = 0;
        argInfos[i].hint_string = strEmpty.ptr();
        argInfos[i].usage = 6;
    }

    GDExtensionClassMethodInfo info{};
    info.name = snMethod.ptr();
    info.method_userdata = reinterpret_cast<void*>(fn);
    info.call_func = methodDispatcher;
    info.ptrcall_func = nullptr;
    info.method_flags = GDEXTENSION_METHOD_FLAGS_DEFAULT;
    info.has_return_value = (retType != GDEXTENSION_VARIANT_TYPE_NIL) ? 1 : 0;
    info.return_value_info = (retType != GDEXTENSION_VARIANT_TYPE_NIL) ? &retInfo : nullptr;
    info.return_value_metadata = GDEXTENSION_METHOD_ARGUMENT_METADATA_NONE;
    info.argument_count = static_cast<uint32_t>(argTypes.size());
    info.arguments_info = argTypes.empty() ? nullptr : argInfos.data();
    info.arguments_metadata = argTypes.empty() ? nullptr : argMeta.data();
    info.default_argument_count = 0;
    info.default_arguments = nullptr;

    g_api.classdb_register_extension_class_method(g_api.library, snClass.cptr(), &info);
}

void initializeModule(void*, GDExtensionInitializationLevel level) {
    if (level != GDEXTENSION_INITIALIZATION_SCENE) return;

    ScopedStringName snClass("LiquidWarsCore");
    ScopedStringName snParent("RefCounted");

    GDExtensionClassCreationInfo3 cls{};
    cls.is_virtual = 0;
    cls.is_abstract = 0;
    cls.is_exposed = 1;
    cls.is_runtime = 0;
    cls.create_instance_func = coreCreateInstance;
    cls.free_instance_func = coreFreeInstance;

    g_api.classdb_register_extension_class3(g_api.library, snClass.cptr(), snParent.cptr(), &cls);

    using VT = GDExtensionVariantType;
    const char* C = "LiquidWarsCore";

    registerMethod(C, "init_assets", fn_init_assets, VT::GDEXTENSION_VARIANT_TYPE_BOOL, {VT::GDEXTENSION_VARIANT_TYPE_STRING});
    registerMethod(C, "set_pc_map_mode", fn_set_pc_map_mode, VT::GDEXTENSION_VARIANT_TYPE_NIL, {VT::GDEXTENSION_VARIANT_TYPE_BOOL});
    registerMethod(C, "is_pc_map_mode", fn_is_pc_map_mode, VT::GDEXTENSION_VARIANT_TYPE_BOOL, {});
    registerMethod(C, "set_pc_maps_dir", fn_set_pc_maps_dir, VT::GDEXTENSION_VARIANT_TYPE_NIL, {VT::GDEXTENSION_VARIANT_TYPE_STRING});
    registerMethod(C, "is_garden_valid", fn_is_garden_valid, VT::GDEXTENSION_VARIANT_TYPE_BOOL, {});
    registerMethod(C, "has_game", fn_has_game, VT::GDEXTENSION_VARIANT_TYPE_BOOL, {});
    registerMethod(C, "destroy_game", fn_destroy_game, VT::GDEXTENSION_VARIANT_TYPE_NIL, {});
    registerMethod(C, "create_2d", fn_create_2d, VT::GDEXTENSION_VARIANT_TYPE_BOOL, {VT::GDEXTENSION_VARIANT_TYPE_INT, VT::GDEXTENSION_VARIANT_TYPE_INT, VT::GDEXTENSION_VARIANT_TYPE_INT, VT::GDEXTENSION_VARIANT_TYPE_INT});
    registerMethod(C, "create_expedition", fn_create_expedition, VT::GDEXTENSION_VARIANT_TYPE_BOOL, {VT::GDEXTENSION_VARIANT_TYPE_INT, VT::GDEXTENSION_VARIANT_TYPE_INT, VT::GDEXTENSION_VARIANT_TYPE_INT});
    registerMethod(C, "configure_alliances", fn_configure_alliances, VT::GDEXTENSION_VARIANT_TYPE_NIL, {VT::GDEXTENSION_VARIANT_TYPE_PACKED_INT32_ARRAY});
    registerMethod(C, "configure_operations", fn_configure_operations, VT::GDEXTENSION_VARIANT_TYPE_NIL, {VT::GDEXTENSION_VARIANT_TYPE_INT});
    registerMethod(C, "configure_modes", fn_configure_modes, VT::GDEXTENSION_VARIANT_TYPE_NIL, {VT::GDEXTENSION_VARIANT_TYPE_INT, VT::GDEXTENSION_VARIANT_TYPE_INT});
    registerMethod(C, "set_ai_difficulty", fn_set_ai_difficulty, VT::GDEXTENSION_VARIANT_TYPE_NIL, {VT::GDEXTENSION_VARIANT_TYPE_INT});
    registerMethod(C, "select_gene", fn_select_gene, VT::GDEXTENSION_VARIANT_TYPE_NIL, {VT::GDEXTENSION_VARIANT_TYPE_INT, VT::GDEXTENSION_VARIANT_TYPE_INT});
    registerMethod(C, "spawn_sandbox_item", fn_spawn_sandbox_item, VT::GDEXTENSION_VARIANT_TYPE_BOOL, {VT::GDEXTENSION_VARIANT_TYPE_INT});
    registerMethod(C, "expedition_set_bot", fn_expedition_set_bot, VT::GDEXTENSION_VARIANT_TYPE_NIL, {VT::GDEXTENSION_VARIANT_TYPE_INT, VT::GDEXTENSION_VARIANT_TYPE_BOOL});

    registerMethod(C, "set_player_targets", fn_set_player_targets, VT::GDEXTENSION_VARIANT_TYPE_NIL, {VT::GDEXTENSION_VARIANT_TYPE_INT, VT::GDEXTENSION_VARIANT_TYPE_PACKED_INT32_ARRAY});
    registerMethod(C, "step_dots", fn_step_dots, VT::GDEXTENSION_VARIANT_TYPE_NIL, {VT::GDEXTENSION_VARIANT_TYPE_INT});
    registerMethod(C, "update_ai_targets", fn_update_ai_targets, VT::GDEXTENSION_VARIANT_TYPE_PACKED_INT32_ARRAY, {VT::GDEXTENSION_VARIANT_TYPE_INT, VT::GDEXTENSION_VARIANT_TYPE_INT});
    registerMethod(C, "get_nearest_dot", fn_get_nearest_dot, VT::GDEXTENSION_VARIANT_TYPE_INT, {VT::GDEXTENSION_VARIANT_TYPE_INT, VT::GDEXTENSION_VARIANT_TYPE_INT, VT::GDEXTENSION_VARIANT_TYPE_INT});
    registerMethod(C, "get_initial_positions", fn_get_initial_positions, VT::GDEXTENSION_VARIANT_TYPE_PACKED_INT32_ARRAY, {});
    registerMethod(C, "expedition_command", fn_expedition_command, VT::GDEXTENSION_VARIANT_TYPE_BOOL, {VT::GDEXTENSION_VARIANT_TYPE_INT, VT::GDEXTENSION_VARIANT_TYPE_INT, VT::GDEXTENSION_VARIANT_TYPE_INT, VT::GDEXTENSION_VARIANT_TYPE_INT, VT::GDEXTENSION_VARIANT_TYPE_INT, VT::GDEXTENSION_VARIANT_TYPE_INT});
    registerMethod(C, "set_time_sidebar", fn_set_time_sidebar, VT::GDEXTENSION_VARIANT_TYPE_NIL, {VT::GDEXTENSION_VARIANT_TYPE_FLOAT});

    registerMethod(C, "get_map_info", fn_get_map_info, VT::GDEXTENSION_VARIANT_TYPE_PACKED_INT32_ARRAY, {});
    registerMethod(C, "get_map_openings", fn_get_map_openings, VT::GDEXTENSION_VARIANT_TYPE_PACKED_INT32_ARRAY, {});
    registerMethod(C, "is_wall", fn_is_wall, VT::GDEXTENSION_VARIANT_TYPE_BOOL, {VT::GDEXTENSION_VARIANT_TYPE_INT, VT::GDEXTENSION_VARIANT_TYPE_INT});
    registerMethod(C, "get_wall_mask_rgba", fn_get_wall_mask_rgba, VT::GDEXTENSION_VARIANT_TYPE_PACKED_BYTE_ARRAY, {});
    registerMethod(C, "get_2d_clash_points", fn_get_2d_clash_points, VT::GDEXTENSION_VARIANT_TYPE_PACKED_FLOAT32_ARRAY, {VT::GDEXTENSION_VARIANT_TYPE_INT, VT::GDEXTENSION_VARIANT_TYPE_BOOL});
    registerMethod(C, "get_2d_particles_buffer", fn_get_2d_particles_buffer, VT::GDEXTENSION_VARIANT_TYPE_PACKED_FLOAT32_ARRAY, {VT::GDEXTENSION_VARIANT_TYPE_INT, VT::GDEXTENSION_VARIANT_TYPE_BOOL, VT::GDEXTENSION_VARIANT_TYPE_FLOAT, VT::GDEXTENSION_VARIANT_TYPE_INT});
    registerMethod(C, "get_2d_particles_buffer_live", fn_get_2d_particles_buffer_live, VT::GDEXTENSION_VARIANT_TYPE_PACKED_FLOAT32_ARRAY, {VT::GDEXTENSION_VARIANT_TYPE_INT, VT::GDEXTENSION_VARIANT_TYPE_BOOL, VT::GDEXTENSION_VARIANT_TYPE_FLOAT, VT::GDEXTENSION_VARIANT_TYPE_INT, VT::GDEXTENSION_VARIANT_TYPE_FLOAT});
    registerMethod(C, "get_2d_flow_wakes", fn_get_2d_flow_wakes, VT::GDEXTENSION_VARIANT_TYPE_PACKED_FLOAT32_ARRAY, {});
    registerMethod(C, "get_last_visible_dots", fn_get_last_visible_dots, VT::GDEXTENSION_VARIANT_TYPE_INT, {});
    registerMethod(C, "get_2d_gravity_lines", fn_get_2d_gravity_lines, VT::GDEXTENSION_VARIANT_TYPE_PACKED_FLOAT32_ARRAY, {VT::GDEXTENSION_VARIANT_TYPE_INT, VT::GDEXTENSION_VARIANT_TYPE_BOOL});

    registerMethod(C, "get_team_scores", fn_get_team_scores, VT::GDEXTENSION_VARIANT_TYPE_PACKED_INT32_ARRAY, {});
    registerMethod(C, "get_item_snapshot", fn_get_item_snapshot, VT::GDEXTENSION_VARIANT_TYPE_PACKED_INT32_ARRAY, {});
    registerMethod(C, "get_operations_snapshot", fn_get_operations_snapshot, VT::GDEXTENSION_VARIANT_TYPE_PACKED_INT32_ARRAY, {VT::GDEXTENSION_VARIANT_TYPE_INT, VT::GDEXTENSION_VARIANT_TYPE_BOOL});
    registerMethod(C, "get_operation_winner", fn_get_operation_winner, VT::GDEXTENSION_VARIANT_TYPE_INT, {});
    registerMethod(C, "get_modes_snapshot", fn_get_modes_snapshot, VT::GDEXTENSION_VARIANT_TYPE_PACKED_INT32_ARRAY, {});
    registerMethod(C, "get_minimap_snapshot", fn_get_minimap_snapshot, VT::GDEXTENSION_VARIANT_TYPE_PACKED_INT32_ARRAY, {VT::GDEXTENSION_VARIANT_TYPE_BOOL});
    registerMethod(C, "get_expedition_snapshot", fn_get_expedition_snapshot, VT::GDEXTENSION_VARIANT_TYPE_PACKED_INT32_ARRAY, {});
    registerMethod(C, "get_audio_snapshot", fn_get_audio_snapshot, VT::GDEXTENSION_VARIANT_TYPE_PACKED_INT32_ARRAY, {VT::GDEXTENSION_VARIANT_TYPE_INT, VT::GDEXTENSION_VARIANT_TYPE_BOOL});
    registerMethod(C, "get_play_time_ms", fn_get_play_time_ms, VT::GDEXTENSION_VARIANT_TYPE_INT, {});
    registerMethod(C, "get_total_particles", fn_get_total_particles, VT::GDEXTENSION_VARIANT_TYPE_INT, {});
    registerMethod(C, "is_black_hole_active", fn_is_black_hole_active, VT::GDEXTENSION_VARIANT_TYPE_BOOL, {});
    registerMethod(C, "are_allied", fn_are_allied, VT::GDEXTENSION_VARIANT_TYPE_BOOL, {VT::GDEXTENSION_VARIANT_TYPE_INT, VT::GDEXTENSION_VARIANT_TYPE_INT});
    registerMethod(C, "get_alliance_score", fn_get_alliance_score, VT::GDEXTENSION_VARIANT_TYPE_INT, {VT::GDEXTENSION_VARIANT_TYPE_INT});
    registerMethod(C, "get_model_terrain", fn_get_model_terrain, VT::GDEXTENSION_VARIANT_TYPE_PACKED_BYTE_ARRAY, {});

    registerMethod(C, "godot_frame", fn_godot_frame, VT::GDEXTENSION_VARIANT_TYPE_PACKED_FLOAT32_ARRAY, {VT::GDEXTENSION_VARIANT_TYPE_FLOAT, VT::GDEXTENSION_VARIANT_TYPE_FLOAT, VT::GDEXTENSION_VARIANT_TYPE_FLOAT, VT::GDEXTENSION_VARIANT_TYPE_FLOAT, VT::GDEXTENSION_VARIANT_TYPE_BOOL});
    registerMethod(C, "godot_fog", fn_godot_fog, VT::GDEXTENSION_VARIANT_TYPE_PACKED_BYTE_ARRAY, {VT::GDEXTENSION_VARIANT_TYPE_INT});
    registerMethod(C, "godot_storm", fn_godot_storm, VT::GDEXTENSION_VARIANT_TYPE_PACKED_FLOAT32_ARRAY, {});
    registerMethod(C, "godot_sample_origin", fn_godot_sample_origin, VT::GDEXTENSION_VARIANT_TYPE_PACKED_INT32_ARRAY, {});
    registerMethod(C, "godot_pause_visual", fn_godot_pause_visual, VT::GDEXTENSION_VARIANT_TYPE_NIL, {VT::GDEXTENSION_VARIANT_TYPE_BOOL});

    registerMethod(C, "verify_ed25519_raw", fn_verify_ed25519_raw, VT::GDEXTENSION_VARIANT_TYPE_BOOL, {VT::GDEXTENSION_VARIANT_TYPE_PACKED_BYTE_ARRAY, VT::GDEXTENSION_VARIANT_TYPE_PACKED_BYTE_ARRAY, VT::GDEXTENSION_VARIANT_TYPE_PACKED_BYTE_ARRAY});
    registerMethod(C, "sha256_hex", fn_sha256_hex, VT::GDEXTENSION_VARIANT_TYPE_STRING, {VT::GDEXTENSION_VARIANT_TYPE_PACKED_BYTE_ARRAY});
    registerMethod(C, "get_system_primary_language", fn_get_system_primary_language, VT::GDEXTENSION_VARIANT_TYPE_STRING, {});
    registerMethod(C, "get_windows_os_version", fn_get_windows_os_version, VT::GDEXTENSION_VARIANT_TYPE_STRING, {});
    registerMethod(C, "get_exe_authenticode_json", fn_get_exe_authenticode_json, VT::GDEXTENSION_VARIANT_TYPE_STRING, {VT::GDEXTENSION_VARIANT_TYPE_STRING});
    registerMethod(C, "start_haoke_update_fetch", fn_start_haoke_update_fetch, VT::GDEXTENSION_VARIANT_TYPE_INT, {VT::GDEXTENSION_VARIANT_TYPE_STRING, VT::GDEXTENSION_VARIANT_TYPE_INT});
    registerMethod(C, "poll_haoke_update_fetch_json", fn_poll_haoke_update_fetch_json, VT::GDEXTENSION_VARIANT_TYPE_STRING, {VT::GDEXTENSION_VARIANT_TYPE_INT});
    registerMethod(C, "cancel_haoke_update_fetch", fn_cancel_haoke_update_fetch, VT::GDEXTENSION_VARIANT_TYPE_NIL, {});
}

void deinitializeModule(void*, GDExtensionInitializationLevel level) {
    if (level != GDEXTENSION_INITIALIZATION_SCENE) return;
    haoke_win::cancelUpdateFetch();
    {
        std::lock_guard<std::mutex> g(g_stateMutex);
        garden3d::resetVisual();
        resetVisual2D();
        if (state) { delete state; state = nullptr; }
        delete acAssets; acAssets = nullptr;
        delete acLib; acLib = nullptr;
    }
    ScopedStringName snClass("LiquidWarsCore");
    g_api.classdb_unregister_extension_class(g_api.library, snClass.cptr());
}

} // namespace

extern "C" __declspec(dllexport) GDExtensionBool liquidwars_gdext_init(
    GDExtensionInterfaceGetProcAddress p_get_proc_address,
    GDExtensionClassLibraryPtr p_library,
    GDExtensionInitialization* r_initialization) {

    if (!p_get_proc_address || !r_initialization) return 0;

    g_api.library = p_library;

    auto load = [&](auto& fn, const char* name) -> bool {
        fn = reinterpret_cast<std::remove_reference_t<decltype(fn)>>(p_get_proc_address(name));
        return fn != nullptr;
    };

    bool ok = true;
    ok &= load(g_api.variant_new_nil, "variant_new_nil");
    ok &= load(g_api.variant_new_copy, "variant_new_copy");
    ok &= load(g_api.variant_destroy, "variant_destroy");
    ok &= load(g_api.variant_call, "variant_call");
    ok &= load(g_api.variant_construct, "variant_construct");
    ok &= load(g_api.get_variant_from_type_constructor, "get_variant_from_type_constructor");
    ok &= load(g_api.get_variant_to_type_constructor, "get_variant_to_type_constructor");
    ok &= load(g_api.variant_get_ptr_internal_getter, "variant_get_ptr_internal_getter");
    ok &= load(g_api.variant_get_ptr_destructor, "variant_get_ptr_destructor");

    ok &= load(g_api.string_new_with_utf8_chars, "string_new_with_utf8_chars");
    ok &= load(g_api.string_to_utf8_chars, "string_to_utf8_chars");
    ok &= load(g_api.string_name_new_with_utf8_chars, "string_name_new_with_utf8_chars");

    ok &= load(g_api.packed_byte_index, "packed_byte_array_operator_index");
    ok &= load(g_api.packed_byte_index_const, "packed_byte_array_operator_index_const");
    ok &= load(g_api.packed_int32_index, "packed_int32_array_operator_index");
    ok &= load(g_api.packed_int32_index_const, "packed_int32_array_operator_index_const");
    ok &= load(g_api.packed_float32_index, "packed_float32_array_operator_index");

    ok &= load(g_api.classdb_construct_object, "classdb_construct_object");
    ok &= load(g_api.classdb_register_extension_class3, "classdb_register_extension_class3");
    ok &= load(g_api.classdb_register_extension_class_method, "classdb_register_extension_class_method");
    ok &= load(g_api.classdb_unregister_extension_class, "classdb_unregister_extension_class");
    ok &= load(g_api.object_set_instance, "object_set_instance");

    if (!ok) return 0;

    g_api.from_bool = g_api.get_variant_from_type_constructor(GDEXTENSION_VARIANT_TYPE_BOOL);
    g_api.from_int = g_api.get_variant_from_type_constructor(GDEXTENSION_VARIANT_TYPE_INT);
    g_api.from_float = g_api.get_variant_from_type_constructor(GDEXTENSION_VARIANT_TYPE_FLOAT);
    g_api.from_string = g_api.get_variant_from_type_constructor(GDEXTENSION_VARIANT_TYPE_STRING);

    g_api.to_bool = g_api.get_variant_to_type_constructor(GDEXTENSION_VARIANT_TYPE_BOOL);
    g_api.to_int = g_api.get_variant_to_type_constructor(GDEXTENSION_VARIANT_TYPE_INT);
    g_api.to_float = g_api.get_variant_to_type_constructor(GDEXTENSION_VARIANT_TYPE_FLOAT);
    g_api.to_string = g_api.get_variant_to_type_constructor(GDEXTENSION_VARIANT_TYPE_STRING);

    g_api.ptr_packed_byte = g_api.variant_get_ptr_internal_getter(GDEXTENSION_VARIANT_TYPE_PACKED_BYTE_ARRAY);
    g_api.ptr_packed_int32 = g_api.variant_get_ptr_internal_getter(GDEXTENSION_VARIANT_TYPE_PACKED_INT32_ARRAY);
    g_api.ptr_packed_float32 = g_api.variant_get_ptr_internal_getter(GDEXTENSION_VARIANT_TYPE_PACKED_FLOAT32_ARRAY);

    g_api.destroy_string = g_api.variant_get_ptr_destructor(GDEXTENSION_VARIANT_TYPE_STRING);
    g_api.destroy_string_name = g_api.variant_get_ptr_destructor(GDEXTENSION_VARIANT_TYPE_STRING_NAME);

    r_initialization->minimum_initialization_level = GDEXTENSION_INITIALIZATION_SCENE;
    r_initialization->userdata = nullptr;
    r_initialization->initialize = initializeModule;
    r_initialization->deinitialize = deinitializeModule;
    return 1;
}
