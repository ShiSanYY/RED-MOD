#pragma once
#ifndef WIN32_LEAN_AND_MEAN
#define WIN32_LEAN_AND_MEAN
#endif
#ifndef NOMINMAX
#define NOMINMAX
#endif
#include <windows.h>
#include <bcrypt.h>
#include <cstdint>
#include <cstring>
#include <vector>
namespace heilong::host {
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
    constexpr UCHAR expected[]={0x57,0xda,0x44,0x0d,0x72,0xf4,0xdb,0x97,0x4f,0x25,0xfe,0xf0,0x47,0xcf,0x84,0xc4,0xda,0xdd,0x99,0x9a,0x88,0xcb,0x2a,0x3c,0x5a,0xf4,0xc9,0xbd,0x67,0xfd,0xe1,0xe7};
    ok=ok&&std::memcmp(digest,expected,32)==0;
    if(file!=INVALID_HANDLE_VALUE)CloseHandle(file);if(hash)BCryptDestroyHash(hash);BCryptCloseAlgorithmProvider(alg,0);return ok;
}

} // namespace heilong::host
