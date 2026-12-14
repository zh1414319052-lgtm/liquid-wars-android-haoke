// SPDX-License-Identifier: GPL-3.0-or-later
#include "assets.hpp"
#include "map_catalog.hpp"
#include <cstdio>
#include <cstring>
#include <vector>

#ifdef _WIN32
#ifndef NOMINMAX
#define NOMINMAX
#endif
#include <windows.h>
#endif

ACAssets* acAssets = nullptr;
bool map_catalog::g_pcWidescreenMode = true;

static std::string normalizeRoot(const std::string& raw) {
    std::string s = raw;
    for (char& c : s) {
        if (c == '\\') c = '/';
    }
    while (!s.empty() && s.back() == '/') s.pop_back();
    return s;
}

ACAssets::ACAssets(const std::string& root) : rootDir(normalizeRoot(root)) {}

void ACAssets::setRoot(const std::string& root) {
    rootDir = normalizeRoot(root);
}

void ACAssets::setPcMapsDir(const std::string& dir) {
    pcMapsDir = normalizeRoot(dir);
}

static FILE* openUtf8File(const std::string& fullPath) {
#ifdef _WIN32
    int needed = MultiByteToWideChar(CP_UTF8, 0, fullPath.c_str(), -1, nullptr, 0);
    if (needed <= 0) return nullptr;
    std::wstring wide(size_t(needed), L'\0');
    MultiByteToWideChar(CP_UTF8, 0, fullPath.c_str(), -1, &wide[0], needed);
    FILE* f = nullptr;
    if (_wfopen_s(&f, wide.c_str(), L"rb") != 0) return nullptr;
    return f;
#else
    return std::fopen(fullPath.c_str(), "rb");
#endif
}

static std::string joinPath(const std::string& root, const char* rel) {
    if (!rel) return "";
    std::string r = rel;
    for (char& c : r) if (c == '\\') c = '/';
    while (!r.empty() && r.front() == '/') r.erase(r.begin());
    if (root.empty()) return r;
    return root + "/" + r;
}

static FILE* openResolvedAsset(const std::string& rootDir, const std::string& pcMapsDir, const char* fileName) {
    if (!fileName || !*fileName) return nullptr;
    if (map_catalog::g_pcWidescreenMode && std::strncmp(fileName, "maps/", 5) == 0) {
        const char* tail = fileName + 5;
        if (!pcMapsDir.empty()) {
            FILE* f = openUtf8File(joinPath(pcMapsDir, tail));
            if (f) return f;
        }
        std::string alt = std::string("maps_pc/") + tail;
        FILE* f = openUtf8File(joinPath(rootDir, alt.c_str()));
        if (f) return f;
    }
    if (map_catalog::g_pcWidescreenMode && std::strncmp(fileName, "garden3d/", 9) == 0) {
        const char* tail = fileName + 9;
        if (!pcMapsDir.empty()) {
            std::string sibling = pcMapsDir + "/../pc_garden3d";
            FILE* f = openUtf8File(joinPath(sibling, tail));
            if (f) return f;
        }
        std::string alt = std::string("garden3d_pc/") + tail;
        FILE* f = openUtf8File(joinPath(rootDir, alt.c_str()));
        if (f) return f;
    }
    return openUtf8File(joinPath(rootDir, fileName));
}

unsigned char* ACAssets::getFile(const char* fileName, int* size) {
    if (size) *size = 0;
    FILE* f = openResolvedAsset(rootDir, pcMapsDir, fileName);
    if (!f) return nullptr;
    if (std::fseek(f, 0, SEEK_END) != 0) {
        std::fclose(f);
        return nullptr;
    }
    long len = std::ftell(f);
    if (len < 0) {
        std::fclose(f);
        return nullptr;
    }
    std::rewind(f);
    unsigned char* buf = static_cast<unsigned char*>(std::malloc(size_t(len) + 1));
    if (!buf) {
        std::fclose(f);
        return nullptr;
    }
    size_t readLen = len > 0 ? std::fread(buf, 1, size_t(len), f) : 0;
    std::fclose(f);
    buf[readLen] = 0;
    if (size) *size = static_cast<int>(readLen);
    return buf;
}

unsigned int ACAssets::getFileSize(const char* fileName) {
    FILE* f = openResolvedAsset(rootDir, pcMapsDir, fileName);
    if (!f) return 0;
    if (std::fseek(f, 0, SEEK_END) != 0) {
        std::fclose(f);
        return 0;
    }
    long len = std::ftell(f);
    std::fclose(f);
    return len > 0 ? static_cast<unsigned int>(len) : 0;
}
