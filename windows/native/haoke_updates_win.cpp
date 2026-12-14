// SPDX-License-Identifier: GPL-3.0-or-later
// Native Windows helpers for Haoke v2 signed client updates:
// - Pure C++17 RFC 8032 Ed25519 verify (TweetNaCl GF25519 group ops + Windows CNG SHA-512)
// - Windows CNG SHA-256
// - Win32 GetUserPreferredUILanguages, RtlGetVersion, CryptQueryObject Authenticode inspector
// - Strict zero-redirect WinHTTP HTTPS fetcher (<= 65536 bytes, <= 12000ms, real cancellation)

#include "haoke_updates_win.hpp"

#include <windows.h>
#include <bcrypt.h>
#include <wincrypt.h>
#include <wintrust.h>
#include <winhttp.h>

#include <algorithm>
#include <atomic>
#include <chrono>
#include <cstring>
#include <mutex>
#include <thread>

namespace haoke_win {
namespace {

// ============================================================================
// Windows CNG SHA-256 & SHA-512
// ============================================================================
bool cngHash(LPCWSTR algId, const uint8_t* data, size_t len, uint8_t* out, size_t outLen) {
    BCRYPT_ALG_HANDLE hAlg = nullptr;
    BCRYPT_HASH_HANDLE hHash = nullptr;
    bool ok = false;
    if (BCryptOpenAlgorithmProvider(&hAlg, algId, nullptr, 0) == 0) {
        if (BCryptCreateHash(hAlg, &hHash, nullptr, 0, nullptr, 0, 0) == 0) {
            NTSTATUS st = 0;
            if (len > 0) {
                st = BCryptHashData(hHash, const_cast<PUCHAR>(data), static_cast<ULONG>(len), 0);
            }
            if (st == 0 && BCryptFinishHash(hHash, out, static_cast<ULONG>(outLen), 0) == 0) {
                ok = true;
            }
            BCryptDestroyHash(hHash);
        }
        BCryptCloseAlgorithmProvider(hAlg, 0);
    }
    return ok;
}

bool cngSha512Parts(const uint8_t* p1, size_t n1, const uint8_t* p2, size_t n2,
                    const uint8_t* p3, size_t n3, uint8_t out64[64]) {
    BCRYPT_ALG_HANDLE hAlg = nullptr;
    BCRYPT_HASH_HANDLE hHash = nullptr;
    bool ok = false;
    if (BCryptOpenAlgorithmProvider(&hAlg, BCRYPT_SHA512_ALGORITHM, nullptr, 0) == 0) {
        if (BCryptCreateHash(hAlg, &hHash, nullptr, 0, nullptr, 0, 0) == 0) {
            NTSTATUS st = 0;
            if (st == 0 && n1 > 0) st = BCryptHashData(hHash, const_cast<PUCHAR>(p1), static_cast<ULONG>(n1), 0);
            if (st == 0 && n2 > 0) st = BCryptHashData(hHash, const_cast<PUCHAR>(p2), static_cast<ULONG>(n2), 0);
            if (st == 0 && n3 > 0) st = BCryptHashData(hHash, const_cast<PUCHAR>(p3), static_cast<ULONG>(n3), 0);
            if (st == 0 && BCryptFinishHash(hHash, out64, 64, 0) == 0) ok = true;
            BCryptDestroyHash(hHash);
        }
        BCryptCloseAlgorithmProvider(hAlg, 0);
    }
    return ok;
}

std::string bytesToHexLower(const uint8_t* data, size_t len) {
    static const char* kHex = "0123456789abcdef";
    std::string out(len * 2, '0');
    for (size_t i = 0; i < len; ++i) {
        out[i * 2] = kHex[(data[i] >> 4) & 0xF];
        out[i * 2 + 1] = kHex[data[i] & 0xF];
    }
    return out;
}

std::string wideToUtf8(const std::wstring& ws) {
    if (ws.empty()) return "";
    int needed = WideCharToMultiByte(CP_UTF8, 0, ws.data(), static_cast<int>(ws.size()), nullptr, 0, nullptr, nullptr);
    if (needed <= 0) return "";
    std::string out(static_cast<size_t>(needed), '\0');
    WideCharToMultiByte(CP_UTF8, 0, ws.data(), static_cast<int>(ws.size()), &out[0], needed, nullptr, nullptr);
    return out;
}

std::wstring utf8ToWide(const std::string& s) {
    if (s.empty()) return L"";
    int needed = MultiByteToWideChar(CP_UTF8, 0, s.data(), static_cast<int>(s.size()), nullptr, 0);
    if (needed <= 0) return L"";
    std::wstring out(static_cast<size_t>(needed), L'\0');
    MultiByteToWideChar(CP_UTF8, 0, s.data(), static_cast<int>(s.size()), &out[0], needed);
    return out;
}

// ============================================================================
// RFC 8032 Ed25519 Verification (Public-Domain TweetNaCl GF25519 arithmetic)
// ============================================================================
using gf = int64_t[16];

static const gf gf0 = {0};
static const gf gf1 = {1};
static const gf D = {0x78a3, 0x1359, 0x4dca, 0x75eb, 0xd8ab, 0x4141, 0x0a4d, 0x0070,
                     0xe898, 0x7779, 0x4079, 0x8cc7, 0xfe73, 0x2b6f, 0x6cee, 0x5203};
static const gf D2 = {0xf159, 0x26b2, 0x9b94, 0xebd6, 0xb156, 0x8283, 0x149a, 0x00e0,
                      0xd130, 0xeef3, 0x80f2, 0x198e, 0xfce7, 0x56df, 0xd9dc, 0x2406};
static const gf X = {0xd51a, 0x8f25, 0x2d60, 0xc956, 0xa7b2, 0x9525, 0xc760, 0x692c,
                     0xdc5c, 0xfdd6, 0xe231, 0xc0a4, 0x53fe, 0xcd6e, 0x36d3, 0x2169};
static const gf Y = {0x6658, 0x6666, 0x6666, 0x6666, 0x6666, 0x6666, 0x6666, 0x6666,
                     0x6666, 0x6666, 0x6666, 0x6666, 0x6666, 0x6666, 0x6666, 0x6666};
static const gf I = {0xa0b0, 0x4a0e, 0x1b27, 0xc4ee, 0xe478, 0xad2f, 0x1806, 0x2f43,
                     0xd7a7, 0x3dfb, 0x0099, 0x2b4d, 0xdf0b, 0x4fc1, 0x2480, 0x2b83};

static const uint8_t L_ORDER[32] = {
    0xed, 0xd3, 0xf5, 0x5c, 0x1a, 0x63, 0x12, 0x58,
    0xd6, 0x9c, 0xf7, 0xa2, 0xde, 0xf9, 0xde, 0x14,
    0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
    0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x10
};

void set25519(gf r, const gf a) {
    for (int i = 0; i < 16; ++i) r[i] = a[i];
}

void car25519(gf o) {
    for (int i = 0; i < 16; ++i) {
        o[i] += (1LL << 16);
        int64_t c = o[i] >> 16;
        o[(i + 1) * (i < 15)] += c - 1 + 37 * (c - 1) * (i == 15);
        o[i] -= c << 16;
    }
}

void sel25519(gf p, gf q, int b) {
    int64_t c = ~(b - 1);
    for (int i = 0; i < 16; ++i) {
        int64_t t = c & (p[i] ^ q[i]);
        p[i] ^= t;
        q[i] ^= t;
    }
}

void pack25519(uint8_t* o, const gf n) {
    gf m, t;
    for (int i = 0; i < 16; ++i) t[i] = n[i];
    car25519(t);
    car25519(t);
    car25519(t);
    for (int j = 0; j < 2; ++j) {
        m[0] = t[0] - 0xffed;
        for (int i = 1; i < 15; ++i) {
            m[i] = t[i] - 0xffff - ((m[i - 1] >> 16) & 1);
            m[i - 1] &= 0xffff;
        }
        m[15] = t[15] - 0x7fff - ((m[14] >> 16) & 1);
        int b = static_cast<int>((m[15] >> 16) & 1);
        m[14] &= 0xffff;
        sel25519(t, m, 1 - b);
    }
    for (int i = 0; i < 16; ++i) {
        o[2 * i] = static_cast<uint8_t>(t[i] & 0xff);
        o[2 * i + 1] = static_cast<uint8_t>(t[i] >> 8);
    }
}

int neq25519(const gf a, const gf b) {
    uint8_t c[32], d[32];
    pack25519(c, a);
    pack25519(d, b);
    uint32_t diff = 0;
    for (int i = 0; i < 32; ++i) diff |= (c[i] ^ d[i]);
    return diff != 0 ? 1 : 0;
}

uint8_t par25519(const gf a) {
    uint8_t d[32];
    pack25519(d, a);
    return d[0] & 1;
}

void unpack25519(gf o, const uint8_t* n) {
    for (int i = 0; i < 16; ++i) o[i] = n[2 * i] + (static_cast<int64_t>(n[2 * i + 1]) << 8);
    o[15] &= 0x7fff;
}

void A(gf o, const gf a, const gf b) { for (int i = 0; i < 16; ++i) o[i] = a[i] + b[i]; }
void Z(gf o, const gf a, const gf b) { for (int i = 0; i < 16; ++i) o[i] = a[i] - b[i]; }

void M(gf o, const gf a, const gf b) {
    int64_t t[31] = {0};
    for (int i = 0; i < 16; ++i)
        for (int j = 0; j < 16; ++j)
            t[i + j] += a[i] * b[j];
    for (int i = 0; i < 15; ++i) t[i] += 38 * t[i + 16];
    for (int i = 0; i < 16; ++i) o[i] = t[i];
    car25519(o);
    car25519(o);
}

void S(gf o, const gf a) { M(o, a, a); }

void inv25519(gf o, const gf i) {
    gf c;
    for (int a = 0; a < 16; ++a) c[a] = i[a];
    for (int a = 253; a >= 0; --a) {
        S(c, c);
        if (a != 2 && a != 4) M(c, c, i);
    }
    for (int a = 0; a < 16; ++a) o[a] = c[a];
}

void pow2523(gf o, const gf i) {
    gf c;
    for (int a = 0; a < 16; ++a) c[a] = i[a];
    for (int a = 250; a >= 0; --a) {
        S(c, c);
        if (a != 1) M(c, c, i);
    }
    for (int a = 0; a < 16; ++a) o[a] = c[a];
}

void addPoint(gf p[4], gf q[4]) {
    gf a, b, c, d, t, e, f, g, h;
    Z(a, p[1], p[0]);
    Z(t, q[1], q[0]);
    M(a, a, t);
    A(b, p[0], p[1]);
    A(t, q[0], q[1]);
    M(b, b, t);
    M(c, p[3], q[3]);
    M(c, c, D2);
    M(d, p[2], q[2]);
    A(d, d, d);
    Z(e, b, a);
    Z(f, d, c);
    A(g, d, c);
    A(h, b, a);
    M(p[0], e, f);
    M(p[1], h, g);
    M(p[2], g, f);
    M(p[3], e, h);
}

void cswapPoint(gf p[4], gf q[4], uint8_t b) {
    for (int i = 0; i < 4; ++i) sel25519(p[i], q[i], b);
}

void packPoint(uint8_t r[32], gf p[4]) {
    gf tx, ty, zi;
    inv25519(zi, p[2]);
    M(tx, p[0], zi);
    M(ty, p[1], zi);
    pack25519(r, ty);
    r[31] ^= par25519(tx) << 7;
}

void scalarMult(gf p[4], gf q[4], const uint8_t* s) {
    set25519(p[0], gf0);
    set25519(p[1], gf1);
    set25519(p[2], gf1);
    set25519(p[3], gf0);
    for (int i = 255; i >= 0; --i) {
        uint8_t b = (s[i / 8] >> (i & 7)) & 1;
        cswapPoint(p, q, b);
        addPoint(q, p);
        addPoint(p, p);
        cswapPoint(p, q, b);
    }
}

void scalarMultBase(gf p[4], const uint8_t* s) {
    gf q[4];
    set25519(q[0], X);
    set25519(q[1], Y);
    set25519(q[2], gf1);
    M(q[3], X, Y);
    scalarMult(p, q, s);
}

int unpackNeg(gf r[4], const uint8_t p[32]) {
    gf t, chk, num, den, den2, den4, den6;
    set25519(r[2], gf1);
    unpack25519(r[1], p);
    S(num, r[1]);
    M(den, num, D);
    Z(num, num, r[2]);
    A(den, r[2], den);
    S(den2, den);
    S(den4, den2);
    M(den6, den4, den2);
    M(t, den6, num);
    M(t, t, den);
    pow2523(t, t);
    M(t, t, num);
    M(t, t, den);
    M(t, t, den);
    M(r[0], t, den);
    S(chk, r[0]);
    M(chk, chk, den);
    if (neq25519(chk, num)) M(r[0], r[0], I);
    S(chk, r[0]);
    M(chk, chk, den);
    if (neq25519(chk, num)) return -1;
    if (par25519(r[0]) == (p[31] >> 7)) Z(r[0], gf0, r[0]);
    M(r[3], r[0], r[1]);
    return 0;
}

void reduce64(uint8_t r[64]) {
    int64_t x[64];
    for (int i = 0; i < 64; ++i) x[i] = static_cast<int64_t>(r[i]);
    for (int i = 63; i >= 32; --i) {
        int64_t carry = 0;
        for (int j = i - 32; j < i - 12; ++j) {
            x[j] += carry - 16 * x[i] * static_cast<int64_t>(L_ORDER[j - (i - 32)]);
            carry = (x[j] + 128) >> 8;
            x[j] -= carry << 8;
        }
        x[i - 12] += carry;
        x[i] = 0;
    }
    int64_t carry = 0;
    for (int j = 0; j < 32; ++j) {
        x[j] += carry - (x[31] >> 4) * static_cast<int64_t>(L_ORDER[j]);
        carry = x[j] >> 8;
        x[j] &= 255;
    }
    for (int j = 0; j < 32; ++j) x[j] -= carry * static_cast<int64_t>(L_ORDER[j]);
    for (int i = 0; i < 32; ++i) {
        x[i + 1] += x[i] >> 8;
        r[i] = static_cast<uint8_t>(x[i] & 255);
    }
}

bool isCanonicalS(const uint8_t s[32]) {
    // Strictly require s < L_ORDER (RFC 8032 non-malleability).
    for (int i = 31; i >= 0; --i) {
        if (s[i] < L_ORDER[i]) return true;
        if (s[i] > L_ORDER[i]) return false;
    }
    return false;
}

// ============================================================================
// Strict Single-Flight Async WinHTTP Fetcher
// ============================================================================
std::mutex g_fetchMutex;
std::atomic<uint64_t> g_fetchGen{0};
uint64_t g_activeGen = 0;
HINTERNET g_activeSession = nullptr;
HINTERNET g_activeConnect = nullptr;
HINTERNET g_activeRequest = nullptr;
FetchResult g_lastResult{};
std::thread g_worker;

bool parseAllowedUpdateUrl(const std::string& url, std::wstring& outPath) {
    const std::string prefix = "https://haoke.org/api/client-updates/v2/";
    if (url.size() <= prefix.size() || url.size() > 512) return false;
    if (url.compare(0, prefix.size(), prefix) != 0) return false;
    for (char c : url) {
        if (c == '?' || c == '#' || c == '@' || c == '\\' || static_cast<unsigned char>(c) < 0x21 || static_cast<unsigned char>(c) > 0x7E) {
            return false;
        }
    }
    outPath = utf8ToWide(url.substr(std::string("https://haoke.org").size()));
    return !outPath.empty();
}

void closeActiveHandlesLocked() {
    if (g_activeRequest) { WinHttpCloseHandle(g_activeRequest); g_activeRequest = nullptr; }
    if (g_activeConnect) { WinHttpCloseHandle(g_activeConnect); g_activeConnect = nullptr; }
    if (g_activeSession) { WinHttpCloseHandle(g_activeSession); g_activeSession = nullptr; }
}

} // namespace

std::string sha256Hex(const uint8_t* data, size_t len) {
    uint8_t digest[32] = {0};
    if (!cngHash(BCRYPT_SHA256_ALGORITHM, data, len, digest, sizeof(digest))) return "";
    return bytesToHexLower(digest, sizeof(digest));
}

bool verifyEd25519Raw(const uint8_t pub32[32], const uint8_t* msg, size_t msgLen, const uint8_t sig64[64]) {
    if (!pub32 || !sig64) return false;
    if (msgLen > 0 && !msg) return false;
    if (!isCanonicalS(sig64 + 32)) return false;

    gf p[4], q[4];
    if (unpackNeg(q, pub32) != 0) return false;

    uint8_t h[64] = {0};
    if (!cngSha512Parts(sig64, 32, pub32, 32, msg, msgLen, h)) return false;
    reduce64(h);

    scalarMult(p, q, h);
    scalarMultBase(q, sig64 + 32);
    addPoint(p, q);

    uint8_t t[32] = {0};
    packPoint(t, p);

    uint32_t diff = 0;
    for (int i = 0; i < 32; ++i) diff |= (t[i] ^ sig64[i]);
    return diff == 0;
}

std::string getSystemPrimaryLanguage() {
    ULONG numLangs = 0;
    ULONG bufSize = 0;
    if (GetUserPreferredUILanguages(MUI_LANGUAGE_NAME, &numLangs, nullptr, &bufSize) && bufSize > 1) {
        std::wstring buf(bufSize, L'\0');
        if (GetUserPreferredUILanguages(MUI_LANGUAGE_NAME, &numLangs, &buf[0], &bufSize) && numLangs >= 1) {
            size_t firstEnd = buf.find(L'\0');
            if (firstEnd != std::wstring::npos && firstEnd > 0) {
                return wideToUtf8(buf.substr(0, firstEnd));
            }
        }
    }
    wchar_t localeName[LOCALE_NAME_MAX_LENGTH] = {0};
    if (GetUserDefaultLocaleName(localeName, LOCALE_NAME_MAX_LENGTH) > 0) {
        return wideToUtf8(localeName);
    }
    return "en-US";
}

std::string getWindowsOsVersion() {
    using RtlGetVersionFn = LONG (WINAPI*)(PRTL_OSVERSIONINFOW);
    HMODULE hNtdll = GetModuleHandleW(L"ntdll.dll");
    if (hNtdll) {
        auto fn = reinterpret_cast<RtlGetVersionFn>(GetProcAddress(hNtdll, "RtlGetVersion"));
        if (fn) {
            RTL_OSVERSIONINFOW info{};
            info.dwOSVersionInfoSize = sizeof(info);
            if (fn(&info) == 0 && info.dwMajorVersion > 0) {
                return std::to_string(info.dwMajorVersion) + "." +
                       std::to_string(info.dwMinorVersion) + "." +
                       std::to_string(info.dwBuildNumber);
            }
        }
    }
    return "10.0.0";
}

AuthenticodeInfo getExeAuthenticodeInfo(const std::string& optionalUtf8Path) {
    AuthenticodeInfo res{};
    std::wstring wpath;
    if (!optionalUtf8Path.empty()) {
        wpath = utf8ToWide(optionalUtf8Path);
    } else {
        wchar_t buf[MAX_PATH * 4] = {0};
        DWORD len = GetModuleFileNameW(nullptr, buf, static_cast<DWORD>(std::size(buf)));
        if (len > 0) wpath.assign(buf, len);
    }
    if (wpath.empty()) return res;

    DWORD encoding = 0, contentType = 0, formatType = 0;
    HCERTSTORE hStore = nullptr;
    HCRYPTMSG hMsg = nullptr;
    if (!CryptQueryObject(CERT_QUERY_OBJECT_FILE, wpath.c_str(),
                          CERT_QUERY_CONTENT_FLAG_PKCS7_SIGNED_EMBED,
                          CERT_QUERY_FORMAT_FLAG_BINARY,
                          0, &encoding, &contentType, &formatType, &hStore, &hMsg, nullptr)) {
        return res;
    }

    DWORD signerSize = 0;
    if (CryptMsgGetParam(hMsg, CMSG_SIGNER_INFO_PARAM, 0, nullptr, &signerSize) && signerSize > 0) {
        std::vector<uint8_t> signerBuf(signerSize);
        if (CryptMsgGetParam(hMsg, CMSG_SIGNER_INFO_PARAM, 0, signerBuf.data(), &signerSize)) {
            auto* signerInfo = reinterpret_cast<PCMSG_SIGNER_INFO>(signerBuf.data());
            CERT_INFO searchInfo{};
            searchInfo.Issuer = signerInfo->Issuer;
            searchInfo.SerialNumber = signerInfo->SerialNumber;
            PCCERT_CONTEXT cert = CertFindCertificateInStore(
                hStore, X509_ASN_ENCODING | PKCS_7_ASN_ENCODING, 0, CERT_FIND_SUBJECT_CERT, &searchInfo, nullptr);
            if (cert) {
                DWORD nameLen = CertNameToStrW(X509_ASN_ENCODING, &cert->pCertInfo->Subject,
                                               CERT_X500_NAME_STR, nullptr, 0);
                if (nameLen > 1) {
                    std::wstring wsubj(nameLen - 1, L'\0');
                    CertNameToStrW(X509_ASN_ENCODING, &cert->pCertInfo->Subject,
                                   CERT_X500_NAME_STR, &wsubj[0], nameLen);
                    res.publisher = wideToUtf8(wsubj);
                }
                res.certSha256 = sha256Hex(cert->pbCertEncoded, cert->cbCertEncoded);
                res.signedOk = (!res.publisher.empty() && res.certSha256.size() == 64);
                CertFreeCertificateContext(cert);
            }
        }
    }

    if (hStore) CertCloseStore(hStore, 0);
    if (hMsg) CryptMsgClose(hMsg);
    return res;
}

void cancelUpdateFetch() {
    std::thread workerToJoin;
    {
        std::lock_guard<std::mutex> lock(g_fetchMutex);
        g_fetchGen.fetch_add(1);
        closeActiveHandlesLocked();
        if (g_worker.joinable() && g_worker.get_id() != std::this_thread::get_id()) {
            workerToJoin = std::move(g_worker);
        }
    }
    if (workerToJoin.joinable()) {
        workerToJoin.join();
    }
}

uint64_t startUpdateFetch(const std::string& url, int timeoutMs) {
    std::wstring path;
    if (!parseAllowedUpdateUrl(url, path)) return 0;
    if (timeoutMs < 1000 || timeoutMs > 12000) timeoutMs = 12000;

    std::thread oldWorker;
    uint64_t myGen = 0;
    {
        std::lock_guard<std::mutex> lock(g_fetchMutex);
        myGen = g_fetchGen.fetch_add(1) + 1;
        g_activeGen = myGen;
        closeActiveHandlesLocked();
        g_lastResult = FetchResult{};
        if (g_worker.joinable()) oldWorker = std::move(g_worker);
    }
    if (oldWorker.joinable()) oldWorker.join();

    std::lock_guard<std::mutex> lock(g_fetchMutex);
    if (g_fetchGen.load() != myGen) return 0;

    g_worker = std::thread([myGen, path, timeoutMs]() {
        constexpr size_t MAX_ENVELOPE = 65536;
        auto deadline = std::chrono::steady_clock::now() + std::chrono::milliseconds(timeoutMs);
        FetchResult r{};
        r.done = true;
        r.ok = false;
        r.code = "UNAVAILABLE";

        HINTERNET hSession = WinHttpOpen(L"LiquidWarsOS-Windows/2.15",
                                         WINHTTP_ACCESS_TYPE_AUTOMATIC_PROXY,
                                         WINHTTP_NO_PROXY_NAME, WINHTTP_NO_PROXY_BYPASS, 0);
        if (!hSession) {
            std::lock_guard<std::mutex> lk(g_fetchMutex);
            if (g_activeGen == myGen) g_lastResult = r;
            return;
        }
        {
            std::lock_guard<std::mutex> lk(g_fetchMutex);
            if (g_fetchGen.load() != myGen) { WinHttpCloseHandle(hSession); return; }
            g_activeSession = hSession;
        }

        WinHttpSetTimeouts(hSession, timeoutMs, timeoutMs, timeoutMs, timeoutMs);
        DWORD redirPolicy = WINHTTP_OPTION_REDIRECT_POLICY_NEVER;
        WinHttpSetOption(hSession, WINHTTP_OPTION_REDIRECT_POLICY, &redirPolicy, sizeof(redirPolicy));

        HINTERNET hConnect = WinHttpConnect(hSession, L"haoke.org", INTERNET_DEFAULT_HTTPS_PORT, 0);
        if (hConnect) {
            {
                std::lock_guard<std::mutex> lk(g_fetchMutex);
                if (g_fetchGen.load() != myGen) { closeActiveHandlesLocked(); return; }
                g_activeConnect = hConnect;
            }
            HINTERNET hRequest = WinHttpOpenRequest(hConnect, L"GET", path.c_str(), nullptr,
                                                    WINHTTP_NO_REFERER, WINHTTP_DEFAULT_ACCEPT_TYPES,
                                                    WINHTTP_FLAG_SECURE | WINHTTP_FLAG_REFRESH);
            if (hRequest) {
                {
                    std::lock_guard<std::mutex> lk(g_fetchMutex);
                    if (g_fetchGen.load() != myGen) { closeActiveHandlesLocked(); return; }
                    g_activeRequest = hRequest;
                }
                DWORD reqRedir = WINHTTP_OPTION_REDIRECT_POLICY_NEVER;
                WinHttpSetOption(hRequest, WINHTTP_OPTION_REDIRECT_POLICY, &reqRedir, sizeof(reqRedir));
                DWORD disableCookies = WINHTTP_DISABLE_COOKIES | WINHTTP_DISABLE_REDIRECTS;
                WinHttpSetOption(hRequest, WINHTTP_OPTION_DISABLE_FEATURE, &disableCookies, sizeof(disableCookies));

                const wchar_t* hdrs = L"Accept: application/json\r\nCache-Control: no-store\r\n";
                if (WinHttpSendRequest(hRequest, hdrs, static_cast<DWORD>(wcslen(hdrs)),
                                       WINHTTP_NO_REQUEST_DATA, 0, 0, 0) &&
                    WinHttpReceiveResponse(hRequest, nullptr)) {
                    DWORD statusCode = 0;
                    DWORD statusSize = sizeof(statusCode);
                    WinHttpQueryHeaders(hRequest, WINHTTP_QUERY_STATUS_CODE | WINHTTP_QUERY_FLAG_NUMBER,
                                        WINHTTP_HEADER_NAME_BY_INDEX, &statusCode, &statusSize, WINHTTP_NO_HEADER_INDEX);
                    r.httpStatus = static_cast<int>(statusCode);
                    if (statusCode == 404) {
                        r.code = "UNREGISTERED";
                    } else if (statusCode != 200) {
                        r.code = "HTTP_REJECTED";
                    } else {
                        DWORD contentLen = 0, clSize = sizeof(contentLen);
                        bool tooBig = false;
                        if (WinHttpQueryHeaders(hRequest, WINHTTP_QUERY_CONTENT_LENGTH | WINHTTP_QUERY_FLAG_NUMBER,
                                                WINHTTP_HEADER_NAME_BY_INDEX, &contentLen, &clSize, WINHTTP_NO_HEADER_INDEX)) {
                            if (contentLen > MAX_ENVELOPE) tooBig = true;
                        }
                        if (tooBig) {
                            r.code = "ENVELOPE_TOO_LARGE";
                        } else {
                            std::string body;
                            body.reserve(4096);
                            bool failed = false;
                            while (true) {
                                if (g_fetchGen.load() != myGen) { r.code = "CANCELLED"; failed = true; break; }
                                if (std::chrono::steady_clock::now() > deadline) { r.code = "TIMEOUT"; failed = true; break; }
                                DWORD avail = 0;
                                if (!WinHttpQueryDataAvailable(hRequest, &avail)) { failed = true; break; }
                                if (avail == 0) break;
                                if (body.size() + avail > MAX_ENVELOPE) { r.code = "ENVELOPE_TOO_LARGE"; failed = true; break; }
                                size_t oldSz = body.size();
                                body.resize(oldSz + avail);
                                DWORD readBytes = 0;
                                if (!WinHttpReadData(hRequest, &body[oldSz], avail, &readBytes)) { failed = true; break; }
                                body.resize(oldSz + readBytes);
                                if (readBytes == 0) break;
                            }
                            if (!failed) {
                                r.ok = true;
                                r.code = "OK";
                                r.body = std::move(body);
                            }
                        }
                    }
                } else {
                    DWORD err = GetLastError();
                    if (g_fetchGen.load() != myGen) r.code = "CANCELLED";
                    else if (err == ERROR_WINHTTP_TIMEOUT) r.code = "TIMEOUT";
                    else r.code = "UNAVAILABLE";
                }
            }
        }

        std::lock_guard<std::mutex> lk(g_fetchMutex);
        if (g_activeGen == myGen) {
            closeActiveHandlesLocked();
            g_lastResult = std::move(r);
        }
    });
    return myGen;
}

FetchResult pollUpdateFetch(uint64_t genId) {
    FetchResult out{};
    std::thread workerToJoin;
    {
        std::lock_guard<std::mutex> lock(g_fetchMutex);
        if (genId == 0 || genId != g_activeGen) {
            out.done = true;
            out.ok = false;
            out.code = "CANCELLED";
            return out;
        }
        out = g_lastResult;
        if (out.done && g_worker.joinable() && g_worker.get_id() != std::this_thread::get_id()) {
            workerToJoin = std::move(g_worker);
        }
    }
    if (workerToJoin.joinable()) {
        workerToJoin.join();
    }
    return out;
}

} // namespace haoke_win
