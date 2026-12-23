#include "campfire_prepare.hpp"
#include "campfire_native_descriptor.hpp"
#ifdef NDEBUG
#undef NDEBUG
#endif
#include <cassert>
#include <cstdio>
#include <string>
#include <vector>
using namespace meditation::campfire::prepare;
namespace {
int mode{},constructs{},destroys{};
struct Configuration {Address vtable{0x2222};std::byte rest[0x3d8-8]{};} configuration;
std::vector<std::string> phases;
void* construct(void* p,Address unused,std::uint8_t style){
    assert(unused==0 && style==15);++constructs;
    const Address vt=0x1111,config=reinterpret_cast<Address>(&configuration);
    std::memcpy(p,&vt,8);std::memcpy(static_cast<std::byte*>(p)+0xe0,&config,8);return p;
}
void destroy(void*){++destroys;}
void* uuid(void* p){std::memset(p,0x42,16);return p;}
void* initialize(void* p,std::uint32_t* error,void* field,const char* path,const void* id,
                 const void* origin,std::uint32_t key,const Transform* transform,const char* label){
    assert(field==reinterpret_cast<void*>(0x1000));
    assert(std::string(path).ends_with("campfire_05.prefab"));
    assert(key==0 && label[0]==0 && transform->scale[0]==1 && transform->rotation[3]==1);
    for(int i=0;i<16;++i){assert(static_cast<const unsigned char*>(id)[i]==0x42);
        assert(static_cast<const unsigned char*>(origin)[i]==0);}
    const std::uint16_t ordinal=mode==2?0x1234:0x31f9;
    std::memcpy(static_cast<std::byte*>(p)+8,&ordinal,2);
    *error=mode==1?123u:0u;return error;
}
void* validate(void*,std::uint32_t* error){*error=mode==3?456u:0u;return error;}
bool read(Address p,void* out,std::size_t count){
    if(mode==4)return false;
    assert(p==reinterpret_cast<Address>(&configuration) && count==8);
    std::memcpy(out,&configuration,count);return true;
}
void phase(const char* p){phases.emplace_back(p);}
}
int main(){
    const Api api{construct,destroy,uuid,initialize,validate,read,phase,0x1111,0x2222};
    for(mode=0;mode<5;++mode){
        constructs=destroys=0;phases.clear();
        const auto result=run(api,reinterpret_cast<void*>(0x1000));
        assert(constructs==1 && destroys==1 && result.constructed && result.released);
        assert(result.validated==(mode==0));
        assert(result.initialized==(mode==0 || mode==3));
        assert(phases[phases.size()-2]=="release_begin" && phases.back()=="release_complete");
        if(mode==1)assert(result.error==123);
        if(mode==3)assert(result.error==456);
    }
    constructs=destroys=0;
    assert(!run(api,nullptr).constructed);
    auto missing=api;missing.destroy=nullptr;
    assert(!run(missing,reinterpret_cast<void*>(0x1000)).constructed);
    assert(constructs==0 && destroys==0);
    mode=0;
    {
        Descriptor descriptor(api);
        assert(descriptor.prepare(reinterpret_cast<void*>(0x1000),Transform{},0x150b14d0)==0);
        std::uint32_t state{};
        std::memcpy(&state,reinterpret_cast<std::byte*>(&configuration)+0x21c,4);
        assert(state==0x150b14d0 && descriptor.get() && !descriptor.actor());
        assert(descriptor.prepare(reinterpret_cast<void*>(0x1000),Transform{},0)==0xffffffffu);
        assert(constructs==1 && destroys==0);
        descriptor.reset();descriptor.reset();assert(destroys==1 && !descriptor.get());
    }
    assert(destroys==1);
    mode=1;constructs=destroys=0;
    {Descriptor descriptor(api);assert(descriptor.prepare(reinterpret_cast<void*>(0x1000),Transform{},0)==123);
        assert(!descriptor.get());}
    assert(constructs==1 && destroys==1);
    std::puts("PASS: success, init error, wrong asset, validation error, unreadable config, missing context/API; exact-once teardown");
    std::puts("PASS: retained descriptor state field, duplicate prepare refusal, no premature release, idempotent cleanup");
}
