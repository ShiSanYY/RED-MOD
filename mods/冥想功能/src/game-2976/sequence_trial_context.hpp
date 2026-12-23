#pragma once
#include "sequence_lifecycle_observer.hpp"

namespace meditation::sequence_trial {
using Address=std::uintptr_t;
using meditation::sequence_request::Definition;
using meditation::sequence_request::FreshContext;
// One already-observed full performance for the first isolated replay. Random
// selection and uncached loading are deliberately not part of this trial.
#ifdef SEQUENCE_RANDOM_DANCE
inline Definition selected_definition{0xf425300000000ULL,0x8daa6d3f,0x20000001,"cd_seq_skill_learned_sword_04"};
#else
inline constexpr Definition selected_definition{0xf425300000000ULL,0x8daa6d3f,0x20000001,"cd_seq_skill_learned_sword_04"};
#endif
struct Context {
    meditation::sequence_lifecycle::Record objects{};
    FreshContext fields{};
};

template<class Memory> bool cached(Memory& m,Address base,const Definition& definition) noexcept {
    Address root{},buckets_ptr{},rows{},row{},cache{},owner{},array{},wrapper{},chars{},value{};
    std::uint32_t buckets{},entries{},count{},slot{},index{},cache_count{},array_count{};
    auto p=[&](Address at,Address& v){return m.read(at,&v,8);};
    auto u=[&](Address at,std::uint32_t& v){return m.read(at,&v,4);};
    const auto high=std::uint32_t(definition.key>>32),low=std::uint32_t(definition.key);
    if(low || !p(base+0x6d6aa28,root)||!u(root+0x68,buckets)||!buckets||buckets>65536
        ||!u(root+0x6c,entries)||!entries||entries>65536||!p(root+0x78,buckets_ptr)
        ||!p(root+0x80,rows))return false;
    const Address bucket=buckets_ptr+(high%buckets)*0x100;
    if(!u(bucket,count)||count>31)return false;
    unsigned matches{};std::array<std::uint32_t,62> pairs{};
    if(count&&!m.read(bucket+8,pairs.data(),count*8))return false;
    for(unsigned i=0;i<count;++i){
        if(pairs[i*2]!=high)continue;std::uint32_t stored{};
        slot=pairs[i*2+1];if(slot>=65536||!p(rows+slot*8,row)||!u(row+4,stored)||stored!=high||!u(row+8,index))return false;
        ++matches;
    }
    if(matches!=1||!u(root+8,cache_count)||!cache_count||cache_count>65536||index>=cache_count
        ||!p(root+0x58,cache)||!p(cache+index*8,owner)||!owner
        ||!u(owner+0x58,array_count)||!array_count||array_count>256||!p(owner+0x50,array)
        ||!p(array+8,wrapper)||!p(wrapper,chars))return false;
    std::array<char,48> name{};
    if(!m.read(chars,name.data(),name.size()))return false;
    const auto zero=std::memchr(name.data(),0,name.size());
    if(!zero||std::string_view(name.data(),static_cast<const char*>(zero)-name.data())!=definition.verified_name)return false;
    return p(base+0x6d6aa28,value)&&value==root&&p(root+0x78,value)&&value==buckets_ptr
        &&p(root+0x80,value)&&value==rows&&p(root+0x58,value)&&value==cache
        &&p(cache+index*8,value)&&value==owner&&p(owner+0x50,value)&&value==array
        &&p(array+8,value)&&value==wrapper&&p(wrapper,value)&&value==chars;
}

inline bool transform(const std::array<std::uint8_t,0x78>& raw,float cell,FreshContext& out) noexcept {
    auto f=[&](unsigned at){float v{};std::memcpy(&v,raw.data()+at,4);return v;};
    auto h=[&](unsigned at){std::int16_t v{};std::memcpy(&v,raw.data()+at,2);return v;};
    if(cell!=1000.f || f(0x38)!=1.f||f(0x3c)!=1.f||f(0x40)!=1.f
        ||f(0x44)!=0.f||f(0x48)!=0.f||f(0x4c)!=0.f||f(0x50)!=1.f
        ||f(0x54)!=0.f||f(0x58)!=0.f||f(0x5c)!=0.f||h(0x60)||h(0x62))return false;
    const float qx=f(0xc),qy=f(0x10),qz=f(0x14),qw=f(0x18);
    const float norm=qx*qx+qy*qy+qz*qz+qw*qw;
    if(!std::isfinite(norm)||std::abs(norm-1.f)>.02f)return false;
    out.position={f(0x1c)+float(h(0x28))*cell,f(0x20),f(0x24)+float(h(0x2a))*cell};
    for(float v:out.position)if(!std::isfinite(v))return false;
    out.angle=std::atan2(2.f*(qx*qz+qy*qw),1.f-2.f*(qx*qx+qy*qy));return std::isfinite(out.angle);
}
template<class Memory> bool current(Memory& m,Address base,Address system,Context& out) noexcept {
    if(!meditation::sequence_lifecycle::current(m,base,out.objects)||out.objects.system!=system)return false;
    Address table{},component{},value{};float cell{};
    auto p=[&](Address at,Address& v){return m.read(at,&v,8);};
    auto actor=out.objects.actor;
    std::array<std::uint8_t,0x78> raw{},again{};
    if(!m.read(actor+0x60,&out.fields.actor,4)||!out.fields.actor
        ||!p(actor+0x68,table)||!p(table+0x1a0,component)||!p(component,value)||value!=base+0x55bf248
        ||!m.read(component+0x98,raw.data(),raw.size())||!m.read(base+0x5d736f4,&cell,4)
        ||!transform(raw,cell,out.fields))return false;
    for(Address offset:{0x1a0,0x1b0,0x1c0}){std::uint32_t n{};if(!m.read(out.objects.manager+offset+8,&n,4)||n)return false;}
    std::uint32_t same_actor{};
    return p(actor+0x68,value)&&value==table&&p(table+0x1a0,value)&&value==component
        &&m.read(actor+0x60,&same_actor,4)&&same_actor==out.fields.actor
        &&m.read(component+0x98,again.data(),again.size())&&again==raw;
}

using NewKey=Address(*)(Address,std::uint64_t*,std::uint8_t);
using Submit=Address(*)(Address,std::uint32_t*,meditation::sequence_request::Fields*,meditation::sequence_request::BindingView*);
struct Submission {std::uint64_t key{};std::uint32_t result{0xffffffff};bool output_matches{},key_called{},submit_called{};};
inline Submission submit(NewKey new_key,Submit submit_request,Context current_context) {
    Submission out{};out.key_called=true;
    if(new_key(current_context.objects.manager,&out.key,0)!=reinterpret_cast<Address>(&out.key))return out;
    current_context.fields.engine_stage_key=out.key;
    auto prepared=meditation::sequence_request::prepare(selected_definition,current_context.fields);
    if(!prepared)return out;
    auto bindings=prepared->bindings();out.submit_called=true;
    const auto returned=submit_request(current_context.objects.manager,&out.result,&prepared->fields,&bindings);
    // Do not retain an address of a stack result as a future command parameter.
    out.output_matches=returned==reinterpret_cast<Address>(&out.result);
    return out;
}
} // namespace meditation::sequence_trial
