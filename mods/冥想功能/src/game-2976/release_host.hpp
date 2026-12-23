#pragma once
#include "observer_host.hpp"
#include <atomic>
#include <string>

namespace meditation::release {
inline std::atomic<DWORD> initialization_result{0xffffffffu};
inline std::atomic<unsigned long long> log_bytes{};
constexpr unsigned long long log_limit=8*1024*1024;

inline bool option(const std::wstring& config,const wchar_t* key) {
    // The complete accepted feature set also works if DMM deploys only the ASI.
    return GetPrivateProfileIntW(L"Meditation",key,1,config.c_str())==1;
}
inline HANDLE open_log() {
    wchar_t root[32768]{};
    const DWORD n=GetEnvironmentVariableW(L"LOCALAPPDATA",root,32768);
    if(!n||n>=32768||n<3||root[1]!=L':'||(root[2]!=L'\\'&&root[2]!=L'/'))return INVALID_HANDLE_VALUE;
    const std::wstring folder=std::wstring(root,n)+L"\\CrimsonMeditation";
    if(!CreateDirectoryW(folder.c_str(),nullptr)&&GetLastError()!=ERROR_ALREADY_EXISTS)return INVALID_HANDLE_VALUE;
    const auto file=CreateFileW((folder+L"\\CrimsonMeditation.jsonl").c_str(),FILE_APPEND_DATA,
        FILE_SHARE_READ,nullptr,OPEN_ALWAYS,FILE_ATTRIBUTE_NORMAL,nullptr);
    if(file!=INVALID_HANDLE_VALUE){
        LARGE_INTEGER size{};
        if(!GetFileSizeEx(file,&size)||size.QuadPart<0||static_cast<unsigned long long>(size.QuadPart)>=log_limit){CloseHandle(file);return INVALID_HANDLE_VALUE;}
        log_bytes.store(static_cast<unsigned long long>(size.QuadPart));
    }
    return file; // Logging is optional; it never falls back to the game folder.
}
inline bool reserve_log(std::size_t size){
    auto used=log_bytes.load();
    while(size<=log_limit-used){
        if(log_bytes.compare_exchange_weak(used,used+size))return true;
    }
    return false;
}
}
