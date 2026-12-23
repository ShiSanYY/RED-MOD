#include "record_slots.hpp"
#include <array>
#include <cassert>
#include <cstring>
#include <cstdio>
int main(){
 struct List{std::uintptr_t data;unsigned count,cap;};
 std::array<std::uintptr_t,42> payload{};
 // Three descriptors: head, unrelated body, helmet. Put a decoy inside a record.
 payload[0]=11;payload[2]=99;payload[14]=22;payload[28]=99;
 const auto before=payload;
 List list{(std::uintptr_t)payload.data(),3,3};
 auto read=[](std::uintptr_t p,void* out,std::size_t n){std::memcpy(out,(void*)p,n);return true;};
 unsigned changed=0;
 assert(bijiaonei::record_slots((std::uintptr_t)&list,0x70,read,[&](auto p){auto& v=*(std::uintptr_t*)p;if(v==99){v=100;++changed;}}));
 assert(changed==1 && payload[28]==100 && payload[2]==99);
 payload[28]=99;assert(payload==before);
 std::array<std::uintptr_t,6> removal{11,99,22,99,99,0};
 list={(std::uintptr_t)removal.data(),3,3};changed=0;
 assert(bijiaonei::record_slots((std::uintptr_t)&list,0x10,read,[&](auto p){auto& v=*(std::uintptr_t*)p;if(v==99){v=100;++changed;}}));
 assert(changed==1 && removal[4]==100 && removal[1]==99 && removal[3]==99);
 list.count=65;unsigned visits=0;
 assert(!bijiaonei::record_slots((std::uintptr_t)&list,0x70,read,[&](auto){++visits;}));
 assert(!bijiaonei::record_slots((std::uintptr_t)&list,0x20,read,[&](auto){++visits;}));
 list.count=1;list.data=0;
 assert(!bijiaonei::record_slots((std::uintptr_t)&list,0x70,read,[&](auto){++visits;}));
 list.count=0;
 assert(bijiaonei::record_slots((std::uintptr_t)&list,0x70,read,[&](auto){++visits;}));
 assert(visits==0);
 // Engine 0x2bb0c90 compares cleanup input against temporary record's FIRST
 // wrapper, then consumes the realized descriptor and decrements the count.
 // Reproduce old attach=source / cleanup=target mismatch from live capture.
 constexpr std::uintptr_t source=99,target=100;
 std::uintptr_t temporary_key=source,cleanup=target;
 assert(temporary_key!=cleanup);
 std::array<std::uintptr_t,14> attach_input{};attach_input[0]=source;
 list={(std::uintptr_t)attach_input.data(),1,1};
 auto substitute=[&](auto p){auto& v=*(std::uintptr_t*)p;if(v==source)v=target;};
 assert(bijiaonei::record_slots((std::uintptr_t)&list,0x70,read,substitute));
 temporary_key=attach_input[0];attach_input[0]=source; // caller record restored
 std::array<std::uintptr_t,14> cleanup_input{};cleanup_input[0]=source;
 list={(std::uintptr_t)cleanup_input.data(),1,1};
 assert(bijiaonei::record_slots((std::uintptr_t)&list,0x70,read,substitute));
 assert(temporary_key==cleanup_input[0]);
 cleanup_input[0]=source;
 assert(attach_input[0]==source && cleanup_input[0]==source);
 puts("PASS: mixed record strides/bounds; reproduced old temporary cleanup mismatch; new attach/unlink keys match");
}
