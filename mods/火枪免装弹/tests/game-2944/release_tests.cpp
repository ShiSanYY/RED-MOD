#include "../../src/game-2944/firearm_release.cpp"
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
    enable_permanent();CHECK(mode.load()==2&&expiry.load()==UINT64_MAX);
    // Full pointer chain in owned memory, including the unchanged production reader.
    Block root{},world{},manager{},user{},actor{},components{},controller{},control{},holder{},slot{},package{},context{},state{},config{},wrapper{},name{};
    std::array<Address,868> table{};
    put(root,0,addr(world));base=addr(root)-0x6d691b0;
    put(world,0x30,addr(manager));put(manager,0x58,addr(user));put(user,0xd8,addr(actor));
    put(actor,0x68,addr(components));put(components,64,addr(controller));put(controller,0xe8,addr(control));
    put(control,0x88,addr(holder));put(holder,0x88,addr(slot));put(slot,0,addr(package));put(slot,0x10,addr(context));put(slot,0x18,addr(state));
    put(state,0x10,addr(package));put(state,0x18,addr(context));put(state,0x38,addr(config));
    put(package,0x18,addr(wrapper));put(wrapper,0,addr(name));
    std::strcpy(reinterpret_cast<char*>(name.data()),"upperaction/1_pc/2_phw/sub_pistol_upper");
    put(package,0x238,reinterpret_cast<Address>(table.data()));put(config,4,2.666667f);
    upper_slot.store(addr(slot));user_actor.store(addr(user));controlled_actor.store(addr(actor));expiry.store(UINT64_MAX);
    Block leaf{},vt{},member{},owner{},refstate{},reference{},object{},player{},indirect{},clockholder{},resource{},reswrap{},resname{};
    put(controller,0x130,addr(member));put(member,0,addr(owner));put(owner,8,addr(refstate));put(refstate,0x50,addr(reference));
    put(reference,8,addr(object)+0x28);put(object,0x200,addr(player));put(player,0x1c8,addr(indirect));put(indirect,8,addr(clockholder));put(clockholder,0x38,addr(leaf));
    put(leaf,0,addr(vt));put(vt,0x38,base+0x2e6d130);put(leaf,0x68,addr(resource));put(resource,0x18,addr(reswrap));put(reswrap,0,addr(resname));
    std::strcpy(reinterpret_cast<char*>(resname.data()),"character/motion/1_pc/1_phm/cd_phm_msk_01_01_nor_base_std_reload_00.paa");
    put(leaf,0xf0,2.666667f);put(leaf,0x100,.25f);put(leaf,0x108,1.5f);
    firearm::BridgeFrame frame{};frame.rcx=addr(leaf);frame.r9=1;frame.return_address=base+0x2d9b9d8;
    constexpr std::uint16_t animations[]{336,337,336,337,338,339,338,339};
    for(unsigned i=0;i<8;++i){
        put(context,0x54,std::uint32_t(615+i));put(config,0x90,animations[i]);put(config,0x92,animations[i]);table[615+i]=addr(state);put(leaf,0xe0,std::uint32_t(100+i));
        for(unsigned m=0;m<3;++m){mode.store(m);frame.scalar(1,.016f);firearm_before_step(&frame);CHECK(frame.scalar(1)==(m==2?firearm::completion_delta(2,.25f,.016f,1.5f,2.666667f):.016f));}
        frame.scalar(1,.016f);firearm_before_step(&frame);CHECK(frame.scalar(1)==.016f); // same request never repeats
    }
    CHECK(changed.load()==8);
    auto rejected=[&](){frame.scalar(1,.016f);put(leaf,0xe0,std::uint32_t(999));firearm_before_step(&frame);CHECK(frame.scalar(1)==.016f);};
    put(leaf,0x118,addr(reference));rejected();put(leaf,0x118,Address(0));
    put(leaf,0x50,std::uint8_t(1));rejected();put(leaf,0x50,std::uint8_t(0));
    put(leaf,0x91,std::uint8_t(1));rejected();put(leaf,0x91,std::uint8_t(0));
    frame.r9=0;rejected();frame.r9=1;
    put(leaf,0x108,0.0f);rejected();put(leaf,0x108,1.5f);
    put(config,0x92,std::uint16_t(0));rejected();
    Block mounted_owner{},mounted_wrapper{},mounted_name{},mounted_chart{},mounted_chart_wrapper{},mounted_chart_name{};
    std::array<Address,200> mounted_table{};
    put(state,0x10,addr(mounted_owner));put(mounted_owner,0x18,addr(mounted_wrapper));
    put(mounted_wrapper,0,addr(mounted_name));
    std::strcpy(reinterpret_cast<char*>(mounted_name.data()),"upperaction/1_pc/1_phm/ride_bow_upper");
    put(mounted_owner,0x238,reinterpret_cast<Address>(mounted_table.data()));mounted_table[81]=addr(state);
    put(slot,8,addr(mounted_chart));put(mounted_chart,0x18,addr(mounted_chart_wrapper));
    put(mounted_chart_wrapper,0,addr(mounted_chart_name));
    std::strcpy(reinterpret_cast<char*>(mounted_chart_name.data()),"upperaction/1_pc/1_phm/ride_bow_upper");
    std::strcpy(reinterpret_cast<char*>(name.data()),"upperaction/1_pc/1_phm/basic_upper");
    std::strcpy(reinterpret_cast<char*>(resname.data()),"character/motion/1_pc/1_phm/00_riding/cd_phm_rd_prh_msk_01_01_nor_aim_std_shot_3_00.paa");
    frame.return_address=base+0x123456;
    put(context,0x54,std::uint32_t(81));put(config,0x90,std::uint16_t(39));put(config,0x92,std::uint16_t(39));
    put(config,4,.8f);put(leaf,0xf0,1.933333f);put(leaf,0x100,.45f);put(leaf,0x108,1.0f);
    put(leaf,0xe0,std::uint32_t(200));frame.scalar(1,.016f);firearm_before_step(&frame);
    CHECK(frame.scalar(1)==firearm::completion_delta(2,.45f,.016f,1.0f,1.933333f));CHECK(changed.load()==9);
    frame.scalar(1,.016f);firearm_before_step(&frame);CHECK(frame.scalar(1)==.016f);
    put(context,0x54,std::uint32_t(77));rejected();put(context,0x54,std::uint32_t(81));
    put(config,0x90,std::uint16_t(62));rejected();put(config,0x90,std::uint16_t(39));
    mounted_table[81]=0;rejected();mounted_table[81]=addr(state);
    frame.rcx=addr(package);rejected();frame.rcx=addr(leaf);
    std::strcpy(reinterpret_cast<char*>(mounted_chart_name.data()),"upperaction/1_pc/1_phm/basic_upper");rejected();
    std::strcpy(reinterpret_cast<char*>(mounted_chart_name.data()),"upperaction/1_pc/1_phm/ride_bow_upper");
    std::strcpy(reinterpret_cast<char*>(mounted_name.data()),"upperaction/1_pc/1_phm/basic_upper");rejected();
    std::strcpy(reinterpret_cast<char*>(mounted_name.data()),"upperaction/1_pc/1_phm/ride_bow_upper");
    std::strcpy(reinterpret_cast<char*>(resname.data()),"character/motion/1_pc/1_phm/00_riding/cd_phm_rd_prh_shotgun_01_01_nor_aim_std_shot_3_00.paa");rejected();
    std::strcpy(reinterpret_cast<char*>(resname.data()),"character/motion/1_pc/1_phm/00_riding/cd_phm_rd_prh_msk_01_01_nor_aim_std_shot_3_00.paa");
    // Real production callback + real hook: exercise failed pointer validation,
    // the branch that corrupts hidden R9 in the frozen v1 regression.
    float a=.25f,b=.125f,c=1.5f;
    std::memcpy(fixture_vectors+32,&a,4);std::memcpy(fixture_vectors+64,&b,4);std::memcpy(fixture_vectors+96,&c,4);
    Snapshot out{};fixture_probe(reinterpret_cast<void*>(&fixture_native),&out);const auto baseline=out;
    base=reinterpret_cast<Address>(&fixture_return)-0x2d9b9d8;upper_slot.store(reinterpret_cast<Address>(&out)-0x18);user_actor.store(reinterpret_cast<Address>(&out));
    auto made=safetyhook::InlineHook::create(reinterpret_cast<void*>(&fixture_native),&firearm_bridge_entry,safetyhook::InlineHook::StartDisabled);
    CHECK(made.has_value());firearm_original_entry=made->original<void*>();CHECK(made->enable().has_value());
    for(unsigned m=0;m<3;++m){mode.store(m);for(unsigned i=0;i<1000;++i){out={};fixture_probe(reinterpret_cast<void*>(&fixture_native),&out);CHECK(std::memcmp(&out,&baseline,sizeof(out))==0);}}
    CHECK(made->disable().has_value());
    // Check that the exact supported game entry prologue can be relocated by SafetyHook.
    void* clone=VirtualAlloc(nullptr,4096,MEM_COMMIT|MEM_RESERVE,PAGE_EXECUTE_READWRITE);CHECK(clone);
    std::memset(clone,0xcc,4096);
    constexpr char prologue[]="405641574881ec98000000c5fa1099f0000000c57829542440c4412857d2c578";
    for(unsigned i=0;i<32;++i){unsigned byte{};CHECK(std::sscanf(prologue+i*2,"%2x",&byte)==1);reinterpret_cast<std::uint8_t*>(clone)[i]=std::uint8_t(byte);}
    {
        auto entry_hook=safetyhook::InlineHook::create(clone,&firearm_bridge_entry,safetyhook::InlineHook::StartDisabled);
        CHECK(entry_hook.has_value());CHECK(entry_hook->enable().has_value());CHECK(entry_hook->disable().has_value());
    }
    CHECK(VirtualFree(clone,0,MEM_RELEASE));
    std::puts("PASS: ground 8 branches and mounted chart slot+8/owner-table state 81/animation 39; shot state 77 and wrong chart/owner/resource rejected; bridge passthrough 3000 calls; exact new entry prologue hookable.");
}
