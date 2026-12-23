#pragma once
#include <string>
#include <string_view>
inline bool input_chain_path_equal(std::wstring_view path,std::wstring_view expected){
    if(path.size()!=expected.size())return false;
    auto lower=[](wchar_t c){return c>=L'A'&&c<=L'Z'?wchar_t(c+L'a'-L'A'):c;};
    for(std::size_t i=0;i<path.size();++i)if(lower(path[i])!=lower(expected[i]))return false;
    return true;
}
inline bool sibling_input_chain_path(std::wstring_view path,std::wstring_view exe){
    const auto slash=exe.find_last_of(L"\\/");
    if(slash==std::wstring_view::npos)return false;
    return input_chain_path_equal(path,std::wstring(exe.substr(0,slash+1))+L"CrimsonRoute.asi");
}
inline bool supported_input_chain_path(std::wstring_view path){
#ifdef SEQUENCE_RELEASE
    wchar_t exe[32768]{};const DWORD n=GetModuleFileNameW(nullptr,exe,32768);
    return n&&n<32768&&sibling_input_chain_path(path,std::wstring_view(exe,n));
#else
    return input_chain_path_equal(path,L"E:\\Steam\\steamapps\\common\\Crimson Desert\\bin64\\CrimsonRoute.asi");
#endif
}
inline bool retain_input_chain(Address address,HMODULE* retained){
    MEMORY_BASIC_INFORMATION info{};
    if(!address||!VirtualQuery(reinterpret_cast<void*>(address),&info,sizeof(info))
        ||info.State!=MEM_COMMIT||info.Type!=MEM_IMAGE||(info.Protect&PAGE_GUARD)
        ||!(info.Protect&(PAGE_EXECUTE|PAGE_EXECUTE_READ|PAGE_EXECUTE_READWRITE|PAGE_EXECUTE_WRITECOPY)))return false;
    HMODULE module{};
    if(!GetModuleHandleExW(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS,reinterpret_cast<LPCWSTR>(address),&module))return false;
    wchar_t path[32768]{};const DWORD n=GetModuleFileNameW(module,path,32768);
    if(!n||n>=32768||info.AllocationBase!=module||!supported_input_chain_path(std::wstring_view(path,n))){FreeLibrary(module);return false;}
    *retained=module;return true;
}
// Holding our own module references keeps the previously installed callbacks
// callable. No patch, unload, or setting change is made to CrimsonRoute.
inline HMODULE input_chain_modules[3]{};
inline bool (*input_chain_retain)(Address,HMODULE*)=&retain_input_chain;
inline void (*input_chain_release)(HMODULE)=[](HMODULE module){FreeLibrary(module);};
