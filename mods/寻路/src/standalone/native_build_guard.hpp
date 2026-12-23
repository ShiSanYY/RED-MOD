#pragma once

#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <bcrypt.h>

#include <array>
#include <cstdint>
#include <vector>

namespace xunlu {

inline bool file_matches_expected_game_2976(const wchar_t* path) {
    constexpr std::array<std::uint8_t, 32> expected{
        0x57,0xda,0x44,0x0d,0x72,0xf4,0xdb,0x97,
        0x4f,0x25,0xfe,0xf0,0x47,0xcf,0x84,0xc4,
        0xda,0xdd,0x99,0x9a,0x88,0xcb,0x2a,0x3c,
        0x5a,0xf4,0xc9,0xbd,0x67,0xfd,0xe1,0xe7};
    if (!path || !*path) return false;
    HANDLE file = CreateFileW(path, GENERIC_READ,
                              FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE,
                              nullptr, OPEN_EXISTING, FILE_ATTRIBUTE_NORMAL, nullptr);
    if (file == INVALID_HANDLE_VALUE) return false;
    BCRYPT_ALG_HANDLE algorithm = nullptr;
    BCRYPT_HASH_HANDLE hash = nullptr;
    std::vector<std::uint8_t> object;
    bool valid = false;
    do {
        if (BCryptOpenAlgorithmProvider(&algorithm, BCRYPT_SHA256_ALGORITHM,
                                        nullptr, 0) < 0) break;
        DWORD object_size = 0, returned = 0;
        if (BCryptGetProperty(algorithm, BCRYPT_OBJECT_LENGTH,
                              reinterpret_cast<PUCHAR>(&object_size),
                              sizeof(object_size), &returned, 0) < 0 ||
            object_size == 0 || object_size > 1024 * 1024) break;
        object.resize(object_size);
        if (BCryptCreateHash(algorithm, &hash, object.data(),
                             object_size, nullptr, 0, 0) < 0) break;
        std::array<std::uint8_t, 65536> buffer{};
        for (;;) {
            DWORD count = 0;
            if (!ReadFile(file, buffer.data(), buffer.size(), &count, nullptr))
                break;
            if (!count) {
                std::array<std::uint8_t, 32> digest{};
                valid = BCryptFinishHash(hash, digest.data(), digest.size(), 0) >= 0 &&
                        digest == expected;
                break;
            }
            if (BCryptHashData(hash, buffer.data(), count, 0) < 0) break;
        }
    } while (false);
    if (hash) BCryptDestroyHash(hash);
    if (algorithm) BCryptCloseAlgorithmProvider(algorithm, 0);
    CloseHandle(file);
    return valid;
}

inline bool is_expected_game_2976() {
    wchar_t path[MAX_PATH]{};
    const DWORD length = GetModuleFileNameW(nullptr, path, MAX_PATH);
    return length && length < MAX_PATH &&
           file_matches_expected_game_2976(path);
}

}  // namespace xunlu
