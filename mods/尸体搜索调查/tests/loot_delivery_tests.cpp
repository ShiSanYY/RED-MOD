#define CORPSE_SEARCH_TEST
#include "../src/random_condition.cpp"
#include <array>
#include <cstdlib>
using namespace corpse_search;
void require(bool x){if(!x)std::abort();}
struct Block{std::array<unsigned char,0x500> b{};A at(unsigned o=0){return A(b.data()+o);}template<class T>void set(unsigned o,T v){std::memcpy(b.data()+o,&v,sizeof(v));}};
Block desc,event,payload,queue;
unsigned submissions{},lookups{};bool allocation_failure{};
void tls_stub(){}
A desc_stub(A,unsigned id,unsigned mask){++lookups;require(id==0x7e8&&mask==0x1234);return desc.at();}
A alloc_stub(A,unsigned n){require(n==7);return allocation_failure?0:event.at();}
template<class T>T get(A p){T v{};std::memcpy(&v,reinterpret_cast<void*>(p),sizeof(v));return v;}
void queue_stub(A q,A e,A d,A z){
 require(q==queue.at()&&e==event.at()&&d==desc.at()&&!z);
 require(get<unsigned>(e+0x30)==1&&get<unsigned>(e+0x40)==0&&get<A>(e+0x48)==0);
 require(get<unsigned>(e+0x50)==0xa0100001&&get<unsigned>(e+0x54)==0&&get<unsigned>(e+0x58)==7);
 require(get<A>(e+0x60)==d&&get<unsigned short>(e+0x68)==7&&get<unsigned char>(e+0x78)==1);
 require(get<unsigned short>(payload.at())==0x7e8&&payload.b[2]==0xff&&get<unsigned>(payload.at(3))==0xb010037d);
 ++submissions;
}
int main(){
 auto image=static_cast<unsigned char*>(VirtualAlloc(nullptr,0x7000000,MEM_RESERVE,PAGE_READWRITE));require(image!=nullptr);base=A(image);
 for(unsigned off:{0x6d69000u,0x6a65000u})require(VirtualAlloc(image+off,0x1000,MEM_COMMIT,PAGE_READWRITE)!=nullptr);
 Block registry,manager,store,buckets,records,record,player,corpse,pt,ct,catcher,loot,items,coins;
 constexpr unsigned id=0xb010037d;
 put(base,0x6d694d8,registry.at());registry.set(0x10,manager.at());manager.set(0,base+0x55b62c8);manager.set(8,store.at());
 store.set(0x88,1u);store.set(0x8c,1u);store.set(0x98,buckets.at());store.set(0xa0,records.at());
 buckets.set(0,1u);buckets.set(8,id);buckets.set(12,0u);records.set(0,record.at());record.set(4,id);record.set(8,corpse.at());
 corpse.set(0x60,id);corpse.set(0x68,ct.at());ct.set(0xc8,loot.at());loot.set(0,base+0x55be5d8);loot.set(8,corpse.at());
 loot.set(0x6c,static_cast<unsigned char>(1));loot.set(0x58,items.at());loot.set(0x60,1u);loot.set(0x48,coins.at());
 player.set(0x60,0xa0100001u);player.set(0x58,7u);player.set(0x68,pt.at());pt.set(0x70,catcher.at());catcher.set(0,base+0x55bae48);catcher.set(8,player.at());catcher.set(0x38,id);
 A found{};require(find_actor(id,found)&&found==corpse.at());require(!find_actor(id+1,found));
 record.set(4,id+1);require(!find_actor(id,found));record.set(4,id);
 buckets.set(0,32u);require(!find_actor(id,found));buckets.set(0,1u);
 LootTarget target{};unsigned states=0;
 for(unsigned mask=0;mask<4;++mask)for(unsigned removed=0;removed<2;++removed){
  items.set(0,mask);items.set(8,static_cast<unsigned char>(removed));
  require(held_loot(player.at(),target)==((mask&1)&&!removed?LootState::populated:LootState::empty));++states;
 }
 loot.set(0x60,0u);loot.set(0x50,1u);
 for(unsigned mask=0;mask<4;++mask)for(std::int64_t amount=-1;amount<=2;++amount){
  coins.set(0,mask);coins.set(16,amount);require(held_loot(player.at(),target)==((mask&1)&&amount>0?LootState::populated:LootState::empty));++states;
 }
 loot.set(0x6c,static_cast<unsigned char>(0));require(held_loot(player.at(),target)==LootState::unknown);loot.set(0x6c,static_cast<unsigned char>(1));
 loot.set(0x50,0u);loot.set(0x60,1u);items.set(0,1u);items.set(8,static_cast<unsigned char>(0));
 require(held_loot(player.at(),target)==LootState::populated);
 request_api={tls_stub,desc_stub,alloc_stub,queue_stub};desc.set(0,base+0x5b34858);event.set(0x70,payload.at());
 put(base,0x6d69680,queue.at());put(base,0x6a65564,0x1234u);
 Block world,world_manager,user,controller,control,holder,slot,package,state,name,outer,context;
 put(base,0x6d69190,world.at());world.set(0x30,world_manager.at());world_manager.set(0x58,user.at());user.set(0xd8,player.at());
 pt.set(0x40,controller.at());controller.set(0xe8,control.at());control.set(0x88,holder.at());holder.set(0,base+0x55b5460);holder.set(8,player.at());holder.set(0x88,slot.at());
 slot.set(0,outer.at());slot.set(0x18,state.at());state.set(0x10,package.at());package.set(0x18,name.at());
 const char chart[128]="upperaction/1_pc/1_phm/basic_upper_interactive";name.set(0,A(chart));
 std::array<unsigned char,spec::word_bytes> words{};
 for(unsigned k=0;k<3;++k)std::memcpy(words.data()+spec::marker_offset+16*k,spec::markers[k],16);
 package.set(0x110,A(words.data()));package.set(0x118,unsigned(words.size()));package.set(0x120,unsigned(spec::index_count));
 A wrapper=A(words.data()+spec::marker_offset+16);SetLastError(123);
 require(on_leaf(holder.at(),A(&wrapper),package.at()+0x20,4,5,6,7)==0&&GetLastError()==123&&pending.target_id==id);
 // Only the successful release context can consume the pending loot.
 slot.set(0x10,context.at());context.set(24,0x456d1fbcu);
 wrapper+=16;
 unsigned why{};require(!allowed(holder.at(),wrapper,package.at()+0x20,2,nullptr,&why)&&why==12);
 require(on_leaf(holder.at(),A(&wrapper),package.at()+0x20,4,5,6,7)==1&&submissions==0&&pending.target_id==id);
 context.set(24,spec::release_key);
 // The original Catch may still be present while getting up.
 wrapper-=16;
 wrapper+=16;
 require(on_leaf(holder.at(),A(&wrapper),package.at()+0x20,4,5,6,7)==1&&submissions==1&&GetLastError()==123);
 require(on_leaf(holder.at(),A(&wrapper),package.at()+0x20,4,5,6,7)==1&&submissions==1);
 require(!deliver(player.at())&&submissions==1);
 remember(target,true);require(!deliver(player.at())&&submissions==1); // Duplicate callback/session request.
 last_submitted=0;target.at=GetTickCount64()-20001;remember(target,true);require(!deliver(player.at()));
 target.at=GetTickCount64();remember(target,true);player.set(0x60,0xa0100002u);require(!deliver(player.at()));player.set(0x60,0xa0100001u);
 last_submitted=0;remember(target,true);items.set(8,static_cast<unsigned char>(1));require(!deliver(player.at()));items.set(8,static_cast<unsigned char>(0));
 allocation_failure=true;last_submitted=0;remember(target,true);require(!deliver(player.at())&&submissions==1);allocation_failure=false;
 last_submitted=0;remember(target,false);require(!deliver(player.at())&&submissions==1);
 desc.set(0,base+0x5b34850);require(!send_loot_request(target)&&submissions==1);
 VirtualFree(image,0,MEM_RELEASE);
 std::printf("PASS %u item/currency states; unknown cache, stale identity, successful get-up only, cancel blocked, one-shot delivery, animation not interrupted, duplicate/expired/changed/empty/cancel/allocation/descriptor rejection\n",states);
}
