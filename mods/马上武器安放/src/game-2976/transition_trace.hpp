#pragma once
#include "mount_memory.hpp"
#include "frame_trace.hpp"
namespace mounted {
using TransitionTrace=RecordQueue<4096>;
// Observe the temporal blender (holder), not just its latest masked child.
// No callbacks, virtual methods, or animation data writes are performed.
template<class Memory> void capture_transition(View<Memory>& v,TransitionTrace& q,const Model& model,
        std::uint64_t tick,std::uint64_t frame,unsigned phase){
    Address member{},owner{},sub{},ref{},receiver{},player{},indirect{},holder{};
    if(!v.alive(model)||!v.ptr(model.control+0x130,member)||!v.ptr(member,owner)||!v.ptr(owner+8,sub)
       ||!v.ptr(sub+0x50,ref)||!v.weak(ref,receiver)||!v.ptr(receiver+0x200,player)
       ||!v.ptr(player+0x1c8,indirect)||!v.ptr(indirect+8,holder)||!v.type(holder,0x5b62828))return;
    std::array<Address,2> children{},leaves{};std::array<std::array<unsigned char,0xc2>,2> data{};
    bool relevant=false;
    for(unsigned i=0;i<2;++i){
        if(!v.ptr(holder+0x38+i*8,children[i]))return;auto leaf=children[i];
        if(v.type(leaf,0x5b625f0)){if(!v.ptr(leaf+0x98,leaf))return;}
        if(!v.type(leaf,0x5b628b0)||!v.read(leaf+0x50,data[i]))return;
        leaves[i]=leaf;Address resource{},wrapper{},chars{};std::array<char,192> name{};
        if(!v.ptr(leaf+0x68,resource)||!v.ptr(resource+0x18,wrapper)||!v.ptr(wrapper,chars)
           ||!v.read(chars,name)||!std::memchr(name.data(),0,name.size()))return;
        const std::string_view text(name.data());
        relevant|=text=="character/motion/1_pc/1_phm/00_riding/cd_prh_lswd_01_01_nor_std_weapon_out_00.paa"
               ||text=="character/motion/1_pc/1_phm/00_riding/cd_prh_lswd_01_01_nor_std_weapon_in_00.paa";
    }
    if(!relevant)return;
    std::array<unsigned char,48> blend{};
    if(!v.read(holder+0x48,blend)||!v.is(holder+0x38,children[0])||!v.is(holder+0x40,children[1])||!v.alive(model))return;
    TransitionTrace::Record record={tick,frame,100+phase,model.actor,holder,children[0],children[1],leaves[0],leaves[1],0,0,0};q.push(record);
    record={tick,frame,110+phase,holder,0,0,0,0,0,0,0,0};std::memcpy(record.data()+6,blend.data(),48);q.push(record);
    for(unsigned i=0;i<2;++i)for(unsigned chunk=0;chunk<5;++chunk){
        record={tick,frame,120+i,leaves[i],chunk,phase,0,0,0,0,0,0};
        const unsigned offset=chunk*48,n=offset+48<=data[i].size()?48:unsigned(data[i].size())-offset;
        std::memcpy(record.data()+6,data[i].data()+offset,n);q.push(record);
    }
}
}
