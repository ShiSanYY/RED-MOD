#include "mount_memory.hpp"
#include "phase_trace.hpp"
#include "draw_fade.hpp"
#include "transition_trace.hpp"
#include "transition_ease.hpp"
#include "waist_hide.hpp"
#include <map>
#include <iostream>
#undef NDEBUG
#include <cassert>
using namespace mounted;
struct Bytes {
    std::map<Address,unsigned char> bytes;
    bool read(Address at,void* out,std::size_t n){auto* p=static_cast<unsigned char*>(out);
        for(std::size_t i=0;i<n;++i){auto x=bytes.find(at+i);if(x==bytes.end())return false;p[i]=x->second;}return true;}
    template<class T> void put(Address at,const T& value){auto* p=reinterpret_cast<const unsigned char*>(&value);for(unsigned i=0;i<sizeof(T);++i)bytes[at+i]=p[i];}
    void zero(Address at,unsigned n){for(unsigned i=0;i<n;++i)bytes[at+i]=0;}
    void text(Address at,std::string_view s,unsigned size){zero(at,size);for(unsigned i=0;i<s.size();++i)bytes[at+i]=s[i];}
    Address next=0x100000;
    Address alloc(){auto a=next;next+=0x2000;zero(a,0x1000);return a;}
};
constexpr Address base=0x140000000;
struct Fixture {
    Bytes m;Address manager,user,player,control,hierarchy,horse,horse_root,player_path,horse_path,array;
    std::array<Address,2> entities,refs;
    Fixture(){
        auto world=m.alloc();manager=m.alloc();user=m.alloc();player=m.alloc();auto pt=m.alloc();control=m.alloc();hierarchy=m.alloc();
        horse=m.alloc();auto ht=m.alloc(),hc=m.alloc();horse_root=m.alloc();array=m.alloc();
        m.put(base+0x6d69190,world);m.put(world+0x30,manager);m.put(manager,base+0x55b62c8);m.put(manager+0x58,user);
        m.put(user,base+0x55b59f0);m.put(user+0xd8,player);m.put(player,base+0x5585c40);m.put(player+0x68,pt);
        m.put(pt+0x40,control);m.put(control,base+0x55b5460);m.put(control+8,player);
        m.put(pt+55*8,hierarchy);m.put(hierarchy,base+0x5578bb8);m.put(hierarchy+8,player);m.put(hierarchy+0x1c,0xb0100002u);
        m.put(manager+0x128,array);m.put(manager+0x134,4u);m.put(array+16,horse);
        m.put(horse,base+0x5585c40);m.put(horse+0x60,0xb0100002u);m.put(horse+0x68,ht);m.put(ht+0x40,hc);
        m.put(hc,base+0x55b5460);m.put(hc+8,horse);
        auto appearance=[&](Address c,std::string_view path){auto holder=m.alloc(),str=m.alloc(),chars=m.alloc();
            m.put(c+0x40,holder);m.put(holder+0x38,str);m.put(str,chars);m.text(chars,path,160);return chars;};
        player_path=appearance(control,"character/appearance/1_pc/1_phm/cd_phm_macduff/cd_phm_macduff_00000.app_xml");
        horse_path=appearance(hc,"character/appearance/4_riding/cd_r0002_00_horse/cd_r0002_00_horse_01007.app_xml");
        auto root_chain=[&](Address c,Address root){auto member=m.alloc(),owner=m.alloc(),state=m.alloc(),ref=m.alloc();
            m.put(c+0x130,member);m.put(member,owner);m.put(owner+8,state+0x28);m.put(state,base+0x5b409a0);
            m.put(state+0x60,ref);m.put(ref+8,root+0x28);m.put(root,base+0x557e120);return std::array<Address,2>{state,ref};};
        root_chain(hc,horse_root);Transform t;t.position={-954,20,499};t.tile={-11,2};m.put(horse_root+0x1cc,t);
        auto root=m.alloc();auto chain=root_chain(control,root);auto map=m.alloc(),rows=m.alloc();
        m.put(chain[0]+0xa0,map);m.put(map+0x58,rows);m.put(map+0x60,2u);
        auto pool=m.alloc(),strings=m.alloc();m.put(base+0x6c8cce8,pool);m.put(pool+0x54,10u);m.put(pool+0x58,strings);
        std::array<std::string_view,6> names={"CD_TwoHandWeapon_Sword","CD_TwoHandWeapon_Sword_IN","Spine2_B_SubWeapon_Socket","Spine2_B_SubWeapon_ChildSocket","RHand_Socket","Basic_ChildSocket"};
        for(unsigned i=0;i<names.size();++i){auto chars=m.alloc();m.text(chars,names[i],240);m.put(strings+(i+1)*16,chars);m.put(strings+(i+1)*16+12,std::uint16_t(names[i].size()));}
        for(unsigned i=0;i<2;++i){auto record=m.alloc(),ref=m.alloc(),component=m.alloc(),eref=m.alloc(),entity=m.alloc();entities[i]=entity;refs[i]=ref;
            m.put(rows+i*16,std::array<Address,2>{i+1,record});m.put(record+0x28,ref);m.put(ref+8,component+0x28);
            m.put(component,base+0x5b4c6c0);m.put(component+0x60,eref);m.put(eref+8,entity+0x28);m.put(entity,base+0x557e120);
            m.put(entity+0x80,chain[1]);m.put(entity+0x200,std::uint64_t(i+100));m.put(entity+0x258,std::array<unsigned,2>{3,4});
            m.put(entity+0x1a0,std::array<unsigned char,3>{1,1,1});m.put(entity+0x1cc,Transform{});
            m.put(component+0x58,std::uint8_t(1));m.put(component+0xf4,1.f);
        }
    }
    bool read(Snapshot& s){return View<Bytes>{m,base}.snapshot(s);}
};
int main(){Fixture f;Snapshot s;assert(f.read(s)&&s.player==f.player&&s.horse==f.horse&&s.models[0].pose==Pose::back);
    {Fixture x;View<Bytes> v{x.m,base};Address pool{},strings{};assert(v.ptr(base+0x6c8cce8,pool)&&v.ptr(pool+0x58,strings));
     const std::array<std::string_view,4> names={"CD_MainWeapon_Sword_R","CD_MainWeapon_Sword_IN_R","Pelvis_L_Socket","Pelvis_L_ChildSocket"};
     for(unsigned i=0;i<names.size();++i){Address chars{};assert(v.ptr(strings+(i+1)*16,chars));x.m.text(chars,names[i],240);x.m.put(strings+(i+1)*16+12,std::uint16_t(names[i].size()));}
     WaistModels waist{};auto baseline=x.m.bytes;assert(waist_snapshot(v,waist)&&waist[0].waist&&waist[1].waist&&x.m.bytes==baseline);
     assert(!x.read(s)); // No secondary sword required for waist hiding.
     x.m.put(x.entities[0]+0x258,std::array<unsigned,2>{5,6});assert(waist_snapshot(v,waist)&&!waist[0].waist&&waist[1].waist);
     x.m.put(x.entities[1]+0x258,std::array<unsigned,2>{5,6});assert(waist_snapshot(v,waist)&&!waist[1].waist);x.m.bytes=baseline;
     x.m.put(x.entities[0]+0x1a0,std::array<unsigned char,3>{0,0,0});assert(waist_snapshot(v,waist)&&!waist[0].waist&&waist[1].waist);x.m.bytes=baseline;
     x.m.put(x.hierarchy+0x1c,0u);assert(!waist_snapshot(v,waist));x.m.bytes=baseline;
     x.m.text(x.player_path,"character/appearance/2_phw/damiane.app_xml",160);assert(!waist_snapshot(v,waist));x.m.bytes=baseline;
     assert(waist_snapshot(v,waist));x.m.put(waist[0].model.record+0x78,Address(0x999999));assert(!waist_snapshot(v,waist));x.m.bytes=baseline;
     assert(waist_snapshot(v,waist));x.m.put(waist[0].model.component+0xf4,NAN);assert(!waist_snapshot(v,waist));
    }
    assert(f.read(s));
    {PhaseTrace queue;View<Bytes> v{f.m,base};auto before=f.m.bytes;
     capture_phase(v,queue,s.models[0],5,0,123,456);PhaseTrace::Record record;
     assert(queue.pop(record)&&record[0]==123&&record[1]==456&&record[2]==5&&record[3]==s.models[0].entity);
     assert(record[4]==(std::uint64_t(3)|(std::uint64_t(4)<<32))&&record[5]==0x10101);
     Transform captured;std::memcpy(&captured,record.data()+6,44);assert(same_pose(captured,Transform{}));
     assert(queue.pop(record)&&record[2]==21&&!queue.pop(record)&&before==f.m.bytes);
     f.m.put(s.models[0].entity+0x200,std::uint64_t(999));capture_phase(v,queue,s.models[0],6,0,124,456);assert(!queue.pop(record));
     f.m.put(s.models[0].entity+0x200,s.models[0].scene_id);}
    auto reject=[&](auto mutate){Fixture x;Snapshot y;mutate(x);assert(!x.read(y));};
    reject([](auto& x){x.m.put(x.hierarchy+0x1c,0u);});
    reject([](auto& x){x.m.put(x.horse+0x60,0xb0200002u);});
    reject([](auto& x){x.m.text(x.player_path,"character/appearance/2_phw/damiane.app_xml",160);});
    reject([](auto& x){x.m.text(x.horse_path,"character/appearance/2_mon/cat.app_xml",160);});
    reject([](auto& x){x.m.put(x.manager+0x134,2u);});
    reject([](auto& x){x.m.put(x.horse_root+0x80,Address(0x999999));});
    reject([](auto& x){x.m.put(x.entities[1]+0x258,std::array<unsigned,2>{5,6});});
    reject([](auto& x){x.m.put(x.entities[0]+0x1a0,std::array<unsigned char,3>{0,0,0});});
    reject([](auto& x){Transform t;t.position[0]=1;x.m.put(x.entities[0]+0x1cc,t);});
    reject([](auto& x){x.m.put(x.refs[0]+8,Address(0));});
    reject([](auto& x){x.m.bytes.erase(x.horse+0x60);});
    // Reproduce the failed live session: ID low bits=2, horse actually at slot 3.
    Fixture reordered;auto wrong=reordered.m.alloc();reordered.m.put(wrong,base+0x5585c40);reordered.m.put(wrong+0x60,0xb0100004u);
    reordered.m.put(reordered.array+16,wrong);reordered.m.put(reordered.array+24,reordered.horse);
    assert(reordered.read(s)&&s.horse==reordered.horse);
    Fixture drawn;drawn.m.put(drawn.entities[0]+0x258,std::array<unsigned,2>{5,6});assert(drawn.read(s)&&s.models[0].pose==Pose::hand&&s.models[1].pose==Pose::back);
    // Reproduce the live obstacle: same horse ID, plain parent with inherit 110.
    Fixture obstacle;auto parent=obstacle.m.alloc(),parent_ref=obstacle.m.alloc();
    obstacle.m.put(parent,base+0x557e120);obstacle.m.put(parent+0x200,std::uint64_t(501));
    Transform platform;platform.position={100,20,30};platform.scale={1.15f,1.15f,1.15f};
    obstacle.m.put(parent+0x1cc,platform);obstacle.m.put(parent+0x1a0,std::array<unsigned char,3>{1,1,1});
    obstacle.m.put(parent_ref+8,parent+0x28);obstacle.m.put(obstacle.horse_root+0x80,parent_ref);
    obstacle.m.put(obstacle.horse_root+0x1a0,std::array<unsigned char,3>{1,1,0});
    assert(obstacle.read(s)&&s.horse_needs_world&&s.horse_hierarchy.count==2);
    assert(s.horse_hierarchy.nodes[1].entity==parent);
    assert((View<Bytes>{obstacle.m,base}.same_horse_chain(s.horse_hierarchy)));
    obstacle.m.put(parent+0x200,std::uint64_t(502));
    assert((!View<Bytes>{obstacle.m,base}.same_horse_chain(s.horse_hierarchy)));
    obstacle.m.put(parent+0x258,std::array<unsigned,2>{3,4});assert(!obstacle.read(s));
    obstacle.m.put(parent+0x258,std::array<unsigned,2>{});
    obstacle.m.put(parent+0x80,parent_ref);assert(!obstacle.read(s)); // Cycle.
    obstacle.m.put(parent+0x80,Address(0));
    obstacle.m.put(parent+0x3d,std::uint8_t(1));assert(!obstacle.read(s)); // Dead weak target.
    obstacle.m.put(parent+0x3d,std::uint8_t(0));
    obstacle.m.put(obstacle.horse_root+0x80,Address(0));assert(obstacle.read(s)&&!s.horse_needs_world);
    // A different generation is safe only when parent and actual horse IDs agree.
    Fixture generation;generation.m.put(generation.hierarchy+0x1c,0xb0200002u);generation.m.put(generation.horse+0x60,0xb0200002u);assert(generation.read(s));
    {Fixture x;Snapshot snap;assert(x.read(snap));View<Bytes> v{x.m,base};auto model=snap.models[0];
     Address member{},owner{},sub{};assert(v.ptr(model.control+0x130,member)&&v.ptr(member,owner)&&v.ptr(owner+8,sub));
     auto ref=x.m.alloc(),receiver=x.m.alloc(),player=x.m.alloc(),indirect=x.m.alloc(),holder=x.m.alloc(),leaf=x.m.alloc();
     auto resource=x.m.alloc(),wrapper=x.m.alloc(),chars=x.m.alloc();
     x.m.put(sub+0x50,ref);x.m.put(ref+8,receiver+0x28);x.m.put(receiver+0x200,player);x.m.put(player+0x1c8,indirect);
     x.m.put(indirect+8,holder);x.m.put(holder+0x38,leaf);x.m.put(leaf,base+0x5b628b0);x.m.put(base+0x5b628b0+0x38,base+0x2e6d1b0);
     x.m.put(leaf+0x68,resource);x.m.put(resource+0x18,wrapper);x.m.put(wrapper,chars);
     x.m.text(chars,"character/motion/1_pc/1_phm/00_riding/cd_prh_lswd_01_01_nor_std_weapon_out_00.paa",192);
     x.m.put(leaf+0xe0,7u);x.m.put(leaf+0xf0,1.333333f);x.m.put(leaf+0x100,.2f);DrawClock clock;
     auto saved=x.m.bytes;assert(draw_clock(v,model,clock)&&clock.request==7&&clock.current==.2f&&x.m.bytes==saved);
     {TransitionTrace queue;TransitionTrace::Record row{};
      x.m.put(holder,base+0x5b62828);x.m.put(holder+0x40,leaf);auto before=x.m.bytes;
      capture_transition(v,queue,model,123,456,0);unsigned n=0;while(queue.pop(row)){assert(row[0]==123&&row[1]==456);++n;}
      assert(n==12&&x.m.bytes==before);
      x.m.put(holder,Address(0));capture_transition(v,queue,model,123,456,0);assert(!queue.pop(row));x.m.bytes=saved;}
     for(auto offset:{0x50,0x91}){x.m.put(leaf+offset,std::uint8_t(1));assert(!draw_clock(v,model,clock));x.m.bytes=saved;}
     x.m.put(leaf+0x100,NAN);assert(!draw_clock(v,model,clock));x.m.bytes=saved;
     x.m.text(chars,"foreign.paa",192);assert(!draw_clock(v,model,clock));x.m.bytes=saved;
     x.m.put(ref+8,Address(0));assert(!draw_clock(v,model,clock));x.m.bytes=saved;
     auto delegate=x.m.alloc(),vt=x.m.alloc();x.m.put(holder+0x38,delegate);x.m.put(delegate,vt);
     x.m.put(vt+0x38,base+0x2e67300);x.m.put(delegate+0x98,leaf);assert(draw_clock(v,model,clock));
     x.m.put(delegate+0x98,delegate);assert(!draw_clock(v,model,clock));
     // Real holder/wrapper/leaf chain, exact previous draw and current held clip.
     x.m.bytes=saved;
     auto masked=x.m.alloc(),old_masked=x.m.alloc(),old_leaf=x.m.alloc(),old_resource=x.m.alloc(),old_wrapper=x.m.alloc(),old_chars=x.m.alloc();
     x.m.put(holder,base+0x5b62828);x.m.put(holder+0x38,masked);x.m.put(holder+0x40,old_masked);
     x.m.put(masked,base+0x5b625f0);x.m.put(old_masked,base+0x5b625f0);
     x.m.put(masked+0x98,leaf);x.m.put(old_masked+0x98,old_leaf);x.m.put(old_leaf,base+0x5b628b0);
     x.m.put(old_leaf+0xe0,6u);x.m.put(old_leaf+0x68,old_resource);x.m.put(old_resource+0x18,old_wrapper);x.m.put(old_wrapper,old_chars);
     x.m.text(old_chars,"character/motion/1_pc/1_phm/00_riding/cd_prh_lswd_01_01_nor_std_weapon_out_00.paa",192);
     x.m.text(chars,"character/motion/1_pc/1_phm/00_riding/cd_prh_lswd_01_01_mask_std_idle_00.paa",192);
     x.m.put(holder+0x4c,std::uint8_t(30));x.m.put(holder+0x4d,std::uint8_t(2));x.m.put(holder+0x50,.35f);
     BlendState blend;auto unchanged=x.m.bytes;
     assert(blend_state(v,model,blend)&&blend.relevant&&blend.requests[1]==6&&blend.curve==30&&x.m.bytes==unchanged);
     x.m.text(chars,"foreign.paa",192);assert(blend_state(v,model,blend)&&!blend.relevant);x.m.bytes=unchanged;
     x.m.put(holder+0x54,NAN);assert(!blend_state(v,model,blend));x.m.bytes=unchanged;
     x.m.put(masked,Address(0));assert(!blend_state(v,model,blend));
    }
    std::cout<<"PASS reader: mounted/sheathed/drawn, matching generation, dismount/foreign actor/wrong horse/stale ID/dead reference/missing bytes/unsupported offsets and inherited overrides rejected; draw clock identity, name, channel, loop, finite time, delegation and cycle checks\n";
}
