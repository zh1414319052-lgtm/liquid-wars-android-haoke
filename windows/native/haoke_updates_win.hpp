// SPDX-License-Identifier: GPL-3.0-or-later
// Native Windows helpers for Haoke v2 signed client updates, primary UI language,
// actual OS version, Authenticode certificate inspection, and strict WinHTTP HTTPS fetch.
#pragma once

#include <cstdint>
#include <string>
#include <vector>

namespace haoke_win {

struct AuthenticodeInfo {
    bool signedOk = false;
    std::string publisher;
    std::string certSha256;
};

struct FetchResult {
    bool done = false;
    bool ok = false;
    int httpStatus = 0;
    std::string code; // "OK", "UNREGISTERED", "HTTP_REJECTED", "ENVELOPE_TOO_LARGE", "TIMEOUT", "CANCELLED", "UNTRUSTED_URL", "UNAVAILABLE"
    std::string body;
};

// Exact SHA-256 lowercase 64-hex via Windows CNG (bcrypt).
std::string sha256Hex(const uint8_t* data, size_t len);

// Exact RFC 8032 Ed25519 signature verification over exact message bytes.
// Rejects non-canonical S >= L, wrong sizes, and invalid curve points.
bool verifyEd25519Raw(const uint8_t pub32[32], const uint8_t* msg, size_t msgLen, const uint8_t sig64[64]);

// First tag of Windows GetUserPreferredUILanguages (e.g. "zh-CN", "zh-TW", "en-US").
std::string getSystemPrimaryLanguage();

// Real Windows version via RtlGetVersion (e.g. "10.0.26100").
std::string getWindowsOsVersion();

// Reads the actual embedded Authenticode signer certificate of the running executable (or a given path).
AuthenticodeInfo getExeAuthenticodeInfo(const std::string& optionalUtf8Path = "");

// Strict single-flight async WinHTTP fetch:
// - HTTPS https://haoke.org/api/client-updates/v2/... only
// - Zero redirects, zero cookies/credentials, no cache, <= 65536 bytes, <= 12000ms
// Returns generation ID (>0) or 0 if URL rejected immediately.
uint64_t startUpdateFetch(const std::string& url, int timeoutMs);
FetchResult pollUpdateFetch(uint64_t genId);
void cancelUpdateFetch();

} // namespace haoke_win
