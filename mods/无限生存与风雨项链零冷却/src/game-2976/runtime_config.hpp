#pragma once
#include <windows.h>
#include <string>
namespace survival {
enum Feature:unsigned {Health=1,Stamina=2,Spirit=4,Necklace=8,Drowning=16,Death=32,HorseStamina=64};
inline unsigned config_file(const wchar_t* path){
 unsigned mask{};
 for(auto item:{std::pair{L"InfiniteHealth",Health},std::pair{L"InfiniteStamina",Stamina},std::pair{L"InfiniteSpirit",Spirit},std::pair{L"ZeroNecklaceCooldown",Necklace},std::pair{L"DrowningProtection",Drowning},std::pair{L"InstantDeathProtection",Death},std::pair{L"InfiniteHorseStamina",HorseStamina}}){
  if(GetPrivateProfileIntW(L"Features",item.first,1,path)!=0)mask|=item.second;
 }
 return mask;
}
inline unsigned load_config(HINSTANCE module){
 wchar_t path[32768]{};auto size=GetModuleFileNameW(module,path,32768);
 if(!size||size>=32768)return 0;
 std::wstring file(path);auto slash=file.find_last_of(L"\\/");if(slash==std::wstring::npos)return 0;
 file.resize(slash+1);
#ifdef SURVIVAL_DMM
 file+=L"ShengCunHeLengQue.ini";
#else
 file+=L"Survival.ini";
#endif
 return config_file(file.c_str());
}
}
