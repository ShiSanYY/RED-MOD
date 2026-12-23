#include "../src/firearm_runtime_v2.cpp"
#include <array>
#include <cstdlib>
extern "C" {alignas(32) unsigned char fixture_vectors[512]{};}
extern "C" void fixture_native();
extern "C" void fixture_probe(void*,void*);
extern "C" void fixture_return();
struct alignas(16) Snapshot {
    float result{},remainder{};std::uint32_t calls{},padding{};
    std::uint64_t r9{},rdx{},r8{},r11{},rax{},flags{};
    std::uint32_t error{},mxcsr{};std::uint8_t pad[0x38]{},ymm[512]{},fx[512]{};
};
#define CHECK(x) do {if(!(x)){std::fprintf(stderr,"FAIL line %d: %s\n",__LINE__,#x);std::exit(1);}}while(0)
using Block=std::array<std::uint8_t,1024>;
template<class T> void put(Block& b,unsigned offset,T value){std::memcpy(b.data()+offset,&value,sizeof(value));}
Address addr(Block& b){return reinterpret_cast<Address>(b.data());}
int main(){
    // Full pointer chain in owned memory, including the unchanged production reader.
    Block root{},world{},manager{},user{},actor{},components{},controller{},control{},holder{},slot{},package{},context{},state{},config{},wrapper{},name{};
    std::array<Address,868> table{};
    put(root,0,addr(world));base=addr(root)-0x6c29760;
    put(world,0x30,addr(manager));put(manager,0x58,addr(user));put(user,0xd8,addr(actor));
    put(actor,0x68,addr(components));put(components,64,addr(controller));put(controller,0xe8,addr(control));
    put(control,0x88,addr(holder));put(holder,0x88,addr(slot));put(slot,0,addr(package));put(slot,0x10,addr(context));put(slot,0x18,addr(state));
    put(state,0x10,addr(package));put(state,0x18,addr(context));put(state,0x38,addr(config));
    put(package,0x18,addr(wrapper));put(wrapper,0,addr(name));
    std::strcpy(reinterpret_cast<char*>(name.data()),"upperaction/1_pc/2_phw/sub_pistol_upper");
    put(package,0x238,reinterpret_cast<Address>(table.data()));put(config,4,2.666667f);
    upper_slot.store(addr(slot));user_actor.store(addr(user));controlled_actor.store(addr(actor));expiry.store(UINT64_MAX);
    firearm::BridgeFrame frame{};frame.rcx=addr(slot)+0x18;frame.return_address=base+0x226fbfd;frame.scalar(1,.25f);frame.scalar(2,.125f);
    constexpr std::uint16_t animations[]{336,337,336,337,338,339,338,339};
    for(unsigned i=0;i<8;++i){
        put(context,0x54,std::uint32_t(615+i));put(config,0x90,animations[i]);put(config,0x92,animations[i]);table[615+i]=addr(state);
        for(unsigned m=0;m<3;++m){mode.store(m);frame.scalar(3,1.5f);firearm_before_step(&frame);CHECK(frame.scalar(3)==(m==2?1536.f:1.5f));}
        put(config,0x92,std::uint16_t(159));frame.scalar(3,1.5f);firearm_before_step(&frame);CHECK(frame.scalar(3)==1.5f);
    }
    CHECK(matches.load()==16&&changed.load()==8);
    // Real production callback + real hook: exercise failed pointer validation,
    // the branch that corrupts hidden R9 in the frozen v1 regression.
    float a=.25f,b=.125f,c=1.5f;
    std::memcpy(fixture_vectors+32,&a,4);std::memcpy(fixture_vectors+64,&b,4);std::memcpy(fixture_vectors+96,&c,4);
    Snapshot out{};fixture_probe(reinterpret_cast<void*>(&fixture_native),&out);const auto baseline=out;
    base=reinterpret_cast<Address>(&fixture_return)-0x226fbfd;upper_slot.store(reinterpret_cast<Address>(&out)-0x18);user_actor.store(reinterpret_cast<Address>(&out));
    auto made=safetyhook::InlineHook::create(reinterpret_cast<void*>(&fixture_native),&firearm_bridge_entry,safetyhook::InlineHook::StartDisabled);
    CHECK(made.has_value());firearm_original_entry=made->original<void*>();CHECK(made->enable().has_value());
    for(unsigned m=0;m<3;++m){mode.store(m);for(unsigned i=0;i<1000;++i){out={};fixture_probe(reinterpret_cast<void*>(&fixture_native),&out);CHECK(std::memcmp(&out,&baseline,sizeof(out))==0);}}
    CHECK(made->disable().has_value());
    std::puts("PASS: production v2 validates 8 reload branches, rejects mismatched animation, preserves exact baseline across 3000 hooked calls in 3 modes.");
}
