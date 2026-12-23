#include "sequence_request.hpp"
#include <cstdlib>
#include <iostream>
#include <limits>
using namespace meditation::sequence_request;
void check(bool ok,const char* why) {if(!ok){std::cerr<<why<<'\n';std::exit(1);}}
Bytes unhex(std::string_view text) {
    check(text.size()==224,"fixture size");Bytes out{};
    auto digit=[](char c){return c>='a'?c-'a'+10:c-'0';};
    for(std::size_t i=0;i<out.size();++i) out[i]=std::uint8_t(digit(text[2*i])*16+digit(text[2*i+1]));
    return out;
}
int main() {
    // Actual closed observer capture, PID20252: padding deliberately retained.
    auto observed=unhex("010010a02b0400007c010000000000000804ffff000000000000000048420f00921ad0a5000000008cfc20c6fb90214460084ac5fa242f3f00000000010010a0000000000004000000000000ffffff7f01008a100000000000000000fc7f0000ffffffffffffffff0d12614501000000");
    auto f=decode(observed);
    check(f.actor==0xa0100001 && f.stage_key==0x17c && f.instance==1,"real request identity");
    check(f.definition_key==0xf424800000000ull && f.name_hash==0xa5d01a92,"real resource identity");
    auto canonical=encode(f);
    const std::array<std::pair<int,int>,6> gaps{{{4,4},{0x12,6},{0x45,3},{0x52,2},{0x5c,4},{0x69,7}}};
    for(int i=0;i<0x70;++i) {
        bool padding=false;for(auto [offset,size]:gaps) padding|=i>=offset&&i<offset+size;
        check(canonical[i]==(padding?0:observed[i]),"serializer changed a meaningful byte or leaked padding");
    }
    Definition d{f.definition_key,f.name_hash,0x20000001,"cd_seq_skill_learned_sword"};
    FreshContext c{f.actor,(std::uint64_t(f.actor)<<32)|0x1234,f.position,f.angle};
    auto p=prepare(d,c);check(p.has_value(),"valid local parameters rejected");
    check(p->fields.instance==0xffff && p->fields.transform_actor==c.actor,"fresh instance/transform");
    check(p->fields.stage_key==c.engine_stage_key && p->fields.stage_key!=f.stage_key,"old stage reused");
    check(p->binding.slot==d.slot && p->binding.actor==c.actor && p->binding.type==5,"explicit binding");
    auto copied=*p;check(copied.bindings().data==&copied.binding && copied.bindings().data!=p->bindings().data,"view points to old copy");
    c.engine_stage_key=f.stage_key;check(!prepare(d,c),"server stage key accepted");
    c.engine_stage_key=(std::uint64_t(f.actor+1)<<32)|1;check(!prepare(d,c),"foreign actor key accepted");
    c.engine_stage_key=(std::uint64_t(f.actor)<<32);check(!prepare(d,c),"empty serial accepted");
    c.engine_stage_key=(std::uint64_t(f.actor)<<32)|1;
    c.position[0]=std::numeric_limits<float>::infinity();check(!prepare(d,c),"invalid position accepted");
    c.position=f.position;c.angle=std::numeric_limits<float>::quiet_NaN();check(!prepare(d,c),"invalid angle accepted");
    c.angle=f.angle;d.verified_name="cd_seq_skill_learned_sword_05";check(!prepare(d,c),"unverified resource family accepted");
    for(auto name:{"cd_seq_skill_learned_sword_01","cd_seq_skill_learned_sword_02","cd_seq_skill_learned_sword_03","cd_seq_skill_learned_sword_04"}){
        d.verified_name=name;check(prepare(d,c).has_value(),"known name rejected");
    }
    d.slot=0xffffffff;check(!prepare(d,c),"invalid actor slot accepted");
    std::cout<<"PASS: actual request layout, padding removal, fresh actor/stage binding, copy lifetime, invalid contexts and resource family. No game calls.\n";
}
