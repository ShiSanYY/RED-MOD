#pragma once
#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
#include <bcrypt.h>
#include <cstdint>
#include <cstring>
#include <vector>
namespace meditation::observer_host {
using Address=std::uintptr_t;
struct Memory {
    std::size_t used{};
    bool read(Address address,void* target,std::size_t size) noexcept {
        if (address<0x10000 || !size || size>512 || address>0x800000000000ULL-size || used+size>4096) return false;
        used+=size; SIZE_T done{};
        return ReadProcessMemory(GetCurrentProcess(),reinterpret_cast<void*>(address),target,size,&done) && done==size;
    }
};
inline bool supported_file(const wchar_t* path) {
    BCRYPT_ALG_HANDLE alg=nullptr;BCRYPT_HASH_HANDLE hash=nullptr;
    if(BCryptOpenAlgorithmProvider(&alg,BCRYPT_SHA256_ALGORITHM,nullptr,0)<0)return false;
    DWORD size{},done{};bool ok=BCryptGetProperty(alg,BCRYPT_OBJECT_LENGTH,reinterpret_cast<PUCHAR>(&size),sizeof(size),&done,0)>=0;
    std::vector<UCHAR> object(size);ok=ok&&BCryptCreateHash(alg,&hash,object.data(),size,nullptr,0,0)>=0;
    HANDLE file=CreateFileW(path,GENERIC_READ,FILE_SHARE_READ|FILE_SHARE_WRITE|FILE_SHARE_DELETE,nullptr,OPEN_EXISTING,FILE_ATTRIBUTE_NORMAL,nullptr);
    ok=ok&&file!=INVALID_HANDLE_VALUE;std::vector<UCHAR> buffer(1<<20);
    while(ok){if(!ReadFile(file,buffer.data(),DWORD(buffer.size()),&done,nullptr)){ok=false;break;}if(!done)break;ok=BCryptHashData(hash,buffer.data(),done,0)>=0;}
    UCHAR digest[32]{};ok=ok&&BCryptFinishHash(hash,digest,sizeof(digest),0)>=0;
    constexpr UCHAR expected[]={0x4d,0x99,0xc1,0x5c,0x58,0xbd,0x20,0xa9,0x4d,0x35,0x4d,0x10,0xae,0x39,0x5d,0x1f,0xac,0x77,0x7d,0x59,0xef,0x52,0xcb,0xa8,0x08,0x0d,0xc3,0xfc,0x8d,0xc6,0xf4,0x54};
    ok=ok&&std::memcmp(digest,expected,32)==0;
    if(file!=INVALID_HANDLE_VALUE)CloseHandle(file);if(hash)BCryptDestroyHash(hash);BCryptCloseAlgorithmProvider(alg,0);return ok;
}

} // namespace meditation::observer_host
