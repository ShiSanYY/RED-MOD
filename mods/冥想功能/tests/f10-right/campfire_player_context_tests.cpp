#ifdef NDEBUG
#undef NDEBUG
#endif
#include "campfire_player_context.hpp"
#include <cassert>
#include <cstdio>
#include <unordered_map>
using A=std::uintptr_t;
std::unordered_map<A,unsigned char> memory;
template<class T> void put(A p,const T& v){auto* b=reinterpret_cast<const unsigned char*>(&v);for(unsigned i=0;i<sizeof(T);++i)memory[p+i]=b[i];}
bool read(A p,void* out,std::size_t n){auto* b=static_cast<unsigned char*>(out);for(unsigned i=0;i<n;++i){auto it=memory.find(p+i);if(it==memory.end())return false;b[i]=it->second;}return true;}
int main(){
    constexpr A base=0x10000000,cm=0x1000,user=0x2000,sm=0x3000,table=0x4000,values=0x5000,node=0x6000,
        su=0x7000,actor=0x8000,components=0x9000,tf=0xa000,field=0xb000,sector=0xc000;
    put(base+0x6c2dd58,A{0xd000});put(A{0xd008},cm);put(cm+0x58,user);put(user,base+0x54a6bb0);put(user+0x60,1u);
    put(base+0x6c2dd60,A{0xe000});put(A{0xe008},sm);put(sm,base+0x5a0d528);
    put(sm+0x98,1u);put(sm+0x9c,1u);put(sm+0xa8,table);put(sm+0xb0,values);
    put(table,1u);put(table+8,1u);put(table+12,0u);put(values,node);put(node+4,1u);put(node+8,su);
    put(su,base+0x5a0cf30);put(su+0x60,1u);put(su+0xd0,actor);put(actor,base+0x5a05ad8);
    put(actor+0x68,components);put(components+0x1a0,tf);put(tf+0x4e8,field);put(tf+0x528,sector);
    put(field,base+0x5a10c38);put(sector,base+0x5a10da8);put(field+0x250,sector);put(field+0x258,1u);
    meditation::campfire::prepare::Transform transform;transform.position[0]=3;transform.position[1]=5;transform.position[2]=7;
    put(tf+0x98,transform);put(tf+0xc0,std::int16_t{2});put(tf+0xc2,std::int16_t{-1});
    meditation::campfire::PlayerContext result;
    assert(meditation::campfire::player_context(read,base,result));
    assert(result.actor==actor&&result.field==field&&result.placement.position[0]==2003&&result.placement.position[1]==5&&std::abs(result.placement.position[2]+993.85f)<0.001f);
    transform.rotation[1]=0.70710678f;transform.rotation[3]=0.70710678f;put(tf+0x98,transform);
    assert(meditation::campfire::player_context(read,base,result));
    assert(std::abs(result.placement.position[0]-2002.15f)<0.001f&&std::abs(result.placement.position[2]+993)<0.001f);
    transform.rotation[1]=0;transform.rotation[3]=1;put(tf+0x98,transform);
    put(su+0x60,2u);assert(!meditation::campfire::player_context(read,base,result));put(su+0x60,1u);
    put(field+0x250,sector+1);assert(!meditation::campfire::player_context(read,base,result));put(field+0x250,sector);
    transform.rotation[3]=0;put(tf+0x98,transform);assert(!meditation::campfire::player_context(read,base,result));
    transform.rotation[3]=1;put(tf+0x98,transform);
    unsigned reads=0;auto moving=[&](A p,void* out,std::size_t n){if(p==tf+0x98&&++reads==2){transform.position[0]+=1;put(tf+0x98,transform);}return read(p,out,n);};
    assert(!meditation::campfire::player_context(moving,base,result));
    std::puts("PASS: placement tiles/forward, stale identity, foreign sector, invalid rotation, concurrent movement");
}

