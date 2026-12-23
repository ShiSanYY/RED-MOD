// Isolated tests use saved native evidence, never the game's process or files.
#include <windows.h>
#include <array>
#include <cfloat>
#include <cstdio>
#include <cstring>
#include <string>
#include <vector>
#include "core/mod.h"
#include "core/paths.h"
#include "game/mem.h"
#include "fixture_native.h"
extern "C" unsigned HeiLong2InitializationStatus();
extern "C" unsigned HeiLong2EnabledFeatures();
extern "C" unsigned HeiLong2AppliedFeatures();
extern "C" unsigned HeiLong2TakeoffRefusals();
static unsigned failed=0;
static void check(bool v,const char* name) {printf("%s %s\n",v?"PASS":"FAIL",name);if(!v)++failed;}
static unsigned char* image;
static void put(unsigned rva,const void* p,size_t n) {
    const unsigned lo=rva&~4095u,hi=(rva+unsigned(n)+4095u)&~4095u;
    if(!VirtualAlloc(image+lo,hi-lo,MEM_COMMIT,PAGE_EXECUTE_READWRITE)) {puts("commit failed");ExitProcess(20);}
    memcpy(image+rva,p,n);
}
static void jump(unsigned rva,unsigned target) {
    unsigned char code[5]={0xe9};const int rel=int(target)-int(rva+5);memcpy(code+1,&rel,4);put(rva,code,5);
}
struct Row {std::array<unsigned char,1024> data{};char name[32]{};uintptr_t text{};};
static Row vehicle[34],region[2];
static uintptr_t defs[34],rdefs[2];
static unsigned char vtable[128],rtable[128];
static void table(const NativeTable& t,unsigned char* object,unsigned rows,uintptr_t* addresses,Row* data) {
    for(unsigned i=0;i<rows;++i) {
        data[i].text=reinterpret_cast<uintptr_t>(data[i].name);
        const uintptr_t stringObj=reinterpret_cast<uintptr_t>(&data[i].text);memcpy(data[i].data.data()+8,&stringObj,8);
        addresses[i]=reinterpret_cast<uintptr_t>(data[i].data.data());
    }
    memcpy(object+8,&rows,4);const uintptr_t array=reinterpret_cast<uintptr_t>(addresses);memcpy(object+0x58,&array,8);
    const uintptr_t obj=reinterpret_cast<uintptr_t>(object);put(t.global,&obj,8);
    put(t.resolver,t.bytes,t.len);put(t.name,t.text,strlen(t.text)+1);
}
static unsigned forwarded=0;
static uintptr_t captured[4]={};
static void makeContinuation() {
    std::vector<unsigned char> code;
    const auto emit=[&](std::initializer_list<unsigned char> b){code.insert(code.end(),b);};
    const auto absolute=[&](uintptr_t a){emit({0x48,0xb8});const auto p=reinterpret_cast<const unsigned char*>(&a);code.insert(code.end(),p,p+8);};
    // The independently saved first native block keeps rcx in rdi, r8 in rsi, r9 in rbx.
    absolute(reinterpret_cast<uintptr_t>(captured));emit({0x48,0x89,0x38,0x48,0x89,0x50,0x08,0x48,0x89,0x70,0x10,0x48,0x89,0x58,0x18});
    absolute(reinterpret_cast<uintptr_t>(&forwarded));emit({0xff,0x00,0xb8,0x01,0x00,0x00,0x00});
    emit({0x48,0x83,0xc4,0x50,0x5f,0x48,0x8b,0x5c,0x24,0x08,0x48,0x8b,0x74,0x24,0x10,0xc3});
    put(0x1800,code.data(),code.size());jump(native_action+0x40,0x1800);
}
int main(int argc,char**argv) {
    setvbuf(stdout,nullptr,_IONBF,0);if(argc!=2)return 2;const std::string mode=argv[1];
    image=static_cast<unsigned char*>(VirtualAlloc(nullptr,0x18000000,MEM_RESERVE,PAGE_NOACCESS));if(!image)return 3;
    for(const auto& g:native_guards)put(g.rva,g.bytes,g.len);
    put(0x17ae080,damage_native_entry,sizeof(damage_native_entry));
    put(native_action,native_action_bytes,sizeof native_action_bytes);makeContinuation();
    for(unsigned i=0;i<34;++i) {
        snprintf(vehicle[i].name,sizeof vehicle[i].name,i==0?"Dragon":i==1?"Wyvern":"Ground%02u",i);
        const float v=i<2?1350.0f:FLT_MAX;memcpy(vehicle[i].data.data()+native_ceiling_offset,&v,4);
        // A decoy field shares exactly the two stock heights; it must never be selected.
        const float decoy=i<2?1350.0f:0.0f;memcpy(vehicle[i].data.data()+0x120,&decoy,4);
    }
    strcpy(region[0].name,"RegionOne");strcpy(region[1].name,"RegionTwo");
    table(native_tables[0],vtable,34,defs,vehicle);table(native_tables[1],rtable,2,rdefs,region);
    fp::mem::SetTestGame(reinterpret_cast<uintptr_t>(image),0x18000000);
    fp::Paths::Init(GetModuleHandleW(nullptr));
    const auto ini=fp::Paths::File(L"HeiLong2.ini");DeleteFileW(ini.c_str());
    if(mode=="disabled") {
        FILE*f=_wfopen(ini.c_str(),L"wb");fputs("[settings]\nCeiling=0\nNoFlyZones=0\nAbyssSummon=0\nTownFlight=0\nBlackstarStays=0\n",f);fclose(f);
    }
    if(mode=="custom" || mode=="bad_config" || mode=="protected_settings") {
        FILE*f=_wfopen(ini.c_str(),L"wb");
        fputs(mode=="custom"?"[settings]\nCeiling=2100\n":mode=="bad_config"?"[settings]\nCeiling=nan\nNoFlyZones=garbage\n":"[settings]\nPlatformSummon=1\nProbe=1\n[patch]\nunsafe = 0x1778BE0 : CC\n",f);fclose(f);
    }
    if(mode=="bad_damage_byte")image[0x17ae080]=0xe9;
    if(mode=="bad_byte")image[native_guards[0].rva]=0xe9;
    if(mode=="already_patched") {image[native_guards[0].rva]=0x31;image[native_guards[0].rva+1]=0xc0;image[native_guards[0].rva+2]=0xc3;}
    if(mode=="bad_caller")image[native_guards[4].rva]=0xcc;
    if(mode=="bad_loader")image[native_guards[5].rva]=0xcc;
    if(mode=="wrong_row")strcpy(vehicle[0].name,"GroundFake");
    if(mode=="extra_ceiling") {const float v=1350;memcpy(vehicle[2].data.data()+native_ceiling_offset,&v,4);}
    if(mode=="stale_record")defs[0]=0x5100000000ULL;
    if(mode=="missing_table")memset(image+native_tables[0].global,0,8);
    const bool initialized=fp::Mod::FixtureInitialize();
    if(mode=="bad_loader"||mode=="bad_damage_byte") {
        check(!initialized && HeiLong2InitializationStatus()==5 && HeiLong2AppliedFeatures()==0,"native mismatch rejects before writes");
    } else if(mode=="wrong_row"||mode=="extra_ceiling"||mode=="stale_record") {
        check(!initialized && HeiLong2InitializationStatus()==4,"invalid table rejects ceiling");
        float v=0;memcpy(&v,vehicle[0].data.data()+native_ceiling_offset,4);check(v==1350,"invalid native identity writes no rows");
    } else if(mode=="missing_table")check(!initialized,"unavailable table safely pending");
    else {
        check(initialized,"production normal initialization");
        check(HeiLong2EnabledFeatures()==(mode=="disabled"?0u:1u) && HeiLong2AppliedFeatures()==(mode=="disabled"?0u:1u),"shared options forcibly disabled even in old user INI");
        for(unsigned i=0;i<34;++i) {
            float v=0;memcpy(&v,vehicle[i].data.data()+native_ceiling_offset,4);
            float expected=i==0?(mode=="disabled"?1350.0f:mode=="custom"?2100.0f:FLT_MAX):i==1?1350.0f:FLT_MAX;
            check(v==expected,"only Dragon ceiling changes; Wyvern stays native");
            float decoy=0;memcpy(&decoy,vehicle[i].data.data()+0x120,4);check(decoy==(i<2?1350.0f:0.0f),"other fields preserved");
        }
    }
    check(memcmp(image+native_action,native_action_bytes,15)==0,"shared takeoff entry untouched");
    for(unsigned i=0;i<3;++i)check(memcmp(image+native_guards[i].rva,native_guards[i].bytes,native_guards[i].len)==0,"global flight patch absent");
    fp::Mod::FixtureRemove();VirtualFree(image,0,MEM_RELEASE);
    printf("RESULT %s failed=%u\n",mode.c_str(),failed);return failed?1:0;
}
