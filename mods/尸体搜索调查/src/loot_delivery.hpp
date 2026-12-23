#pragma once
// Included within corpse_search after the bounded read helpers.
enum class LootState { unknown=-1, empty=0, populated=1 };
struct LootTarget { A player{},actor{};unsigned player_id{},target_id{},route{};ULONGLONG at{}; };

// Native ClientActorManager::lookup (8ae1a0 -> 464290), without borrowed handles.
bool find_actor(unsigned id,A& actor){
 Memory m;A registry{},manager{},vt{},store{},buckets{},records{},record{};
 unsigned count{},used{},bucket_size{},found_index{},found_key{},again{};
 if(!id||!ptr(m,base+0x6d694d8,registry)||!ptr(m,registry+0x10,manager)
  ||!ptr(m,manager,vt)||vt!=base+0x55b62c8||!ptr(m,manager+8,store)
  ||!rd(m,store+0x88,count)||!count||count>65536||!rd(m,store+0x8c,used)||!used
  ||!ptr(m,store+0x98,buckets)||!ptr(m,store+0xa0,records))return false;
 const A bucket=buckets+A(id%count)*256;
 if(!rd(m,bucket,bucket_size)||bucket_size>31)return false;
 for(unsigned i=0;i<bucket_size;++i){
  if(!rd(m,bucket+8+i*8,found_key)||!rd(m,bucket+12+i*8,found_index))return false;
  if(found_key!=id)continue;
  if(found_index>0x100000||!ptr(m,records+A(found_index)*8,record)||!rd(m,record+4,again)||again!=id
   ||!ptr(m,record+8,actor)||!rd(m,actor+0x60,again)||again!=id)return false;
  A current{};
  return ptr(m,record+8,current)&&current==actor&&rd(m,record+4,again)&&again==id;
 }
 return false;
}
LootState loot_state(A actor){
 Memory m;A table{},loot{},vt{},owner{},items{},coins{};unsigned n{},c{};unsigned char cached{};
 if(!ptr(m,actor+0x68,table)||!ptr(m,table+0xc8,loot)||!ptr(m,loot,vt)||vt!=base+0x55be5d8
  ||!ptr(m,loot+8,owner)||owner!=actor||!rd(m,loot+0x6c,cached)||cached!=1
  ||!rd(m,loot+0x58,items)||!rd(m,loot+0x60,n)||!rd(m,loot+0x48,coins)||!rd(m,loot+0x50,c)
  ||n>128||c>128)return LootState::unknown;
 bool available=false;
 for(unsigned i=0;i<n&&!available;++i){
  unsigned mask{};unsigned char removed{};
  if(!rd(m,items+A(i)*64,mask)||!rd(m,items+A(i)*64+8,removed))return LootState::unknown;
  available=(mask&1)&&removed==0;
 }
 for(unsigned i=0;i<c&&!available;++i){
  unsigned mask{};std::int64_t amount{};
  if(!rd(m,coins+A(i)*24,mask)||!rd(m,coins+A(i)*24+16,amount))return LootState::unknown;
  available=(mask&1)&&amount>0;
 }
 A check_items{},check_coins{};unsigned check_n{},check_c{};unsigned char check_cached{};
 if(!rd(m,loot+0x58,check_items)||check_items!=items||!rd(m,loot+0x48,check_coins)||check_coins!=coins
  ||!rd(m,loot+0x60,check_n)||check_n!=n||!rd(m,loot+0x50,check_c)||check_c!=c
  ||!rd(m,loot+0x6c,check_cached)||check_cached!=cached)return LootState::unknown;
 return available?LootState::populated:LootState::empty;
}
LootState held_loot(A player,LootTarget& out){
 Memory m;A table{},catcher{},vt{},owner{};unsigned again{};
 out={};out.player=player;out.at=GetTickCount64();
 if(!rd(m,player+0x60,out.player_id)||!out.player_id||!rd(m,player+0x58,out.route)
  ||!ptr(m,player+0x68,table)||!ptr(m,table+0x70,catcher)||!ptr(m,catcher,vt)||vt!=base+0x55bae48
  ||!ptr(m,catcher+8,owner)||owner!=player||!rd(m,catcher+0x38,out.target_id)
  ||!find_actor(out.target_id,out.actor)||out.actor==player)return LootState::unknown;
 auto result=loot_state(out.actor);
 if(!rd(m,catcher+0x38,again)||again!=out.target_id)return LootState::unknown;
 return result;
}

struct RequestApi {
 void (*tls)(){};
 A (*descriptor)(A,unsigned,unsigned){};
 A (*allocate)(A,unsigned){};
 void (*enqueue)(A,A,A,A){};
} request_api;
template<class T>void put(A p,unsigned offset,T value){std::memcpy(reinterpret_cast<void*>(p+offset),&value,sizeof(value));}
// 2acd5f0 native request layout; IDs only, no animation entry or borrowed actor pointer.
bool send_loot_request(const LootTarget& target){
 Memory m;A queue{},descriptor{},vt{},event{},payload{};unsigned mask{};
 if(!request_api.tls||!request_api.descriptor||!request_api.allocate||!request_api.enqueue
  ||!ptr(m,base+0x6d69680,queue)||!rd(m,base+0x6a65564,mask))return false;
 request_api.tls();descriptor=request_api.descriptor(0,0x7e8,mask);
 if(!ptr(m,descriptor,vt)||vt!=base+0x5b34858)return false;
 event=request_api.allocate(0,7);
 if(!event||!ptr(m,event+0x70,payload))return false;
 put(event,0x30,1u);put(event,0x40,0u);put(event,0x48,A(0));
 put(event,0x50,target.player_id);put(event,0x54,0u);put(event,0x58,target.route);
 put(event,0x60,descriptor);put(event,0x68,static_cast<unsigned short>(7));put(event,0x78,static_cast<unsigned char>(1));
 put(payload,0,static_cast<unsigned short>(0x7e8));put(payload,2,static_cast<unsigned char>(0xff));put(payload,3,target.target_id);
 request_api.enqueue(queue,event,descriptor,0);
 return true; // Queued is not an inventory acknowledgement.
}

SRWLOCK pending_lock=SRWLOCK_INIT;
LootTarget pending{};
unsigned last_submitted{};ULONGLONG last_submitted_at{};
void remember(const LootTarget& target,bool valid){
 AcquireSRWLockExclusive(&pending_lock);pending=valid?target:LootTarget{};ReleaseSRWLockExclusive(&pending_lock);
}
bool deliver(A player,unsigned* reason=nullptr){
 if(reason)*reason=0;
 auto fail=[&](unsigned why){if(reason)*reason=why;return false;};
 AcquireSRWLockExclusive(&pending_lock);
 const LootTarget target=pending;pending={}; // Consume BEFORE callbacks or submission.
 const ULONGLONG now=GetTickCount64();
 bool valid=target.player==player&&target.target_id&&now-target.at<=20000
  &&!(last_submitted==target.target_id&&now-last_submitted_at<10000);
 if(valid){last_submitted=target.target_id;last_submitted_at=now;}
 ReleaseSRWLockExclusive(&pending_lock);
 if(!valid)return fail(1); // Missing/expired session, wrong player, or recent duplicate.
 Memory m;unsigned id{},route{};A actor{};
 if(!rd(m,player+0x60,id)||id!=target.player_id||!rd(m,player+0x58,route)||route!=target.route)return fail(2);
 if(!find_actor(target.target_id,actor)||actor!=target.actor)return fail(3);
 if(loot_state(actor)!=LootState::populated)return fail(4);
 if(!send_loot_request(target))return fail(5);
 return true;
}
