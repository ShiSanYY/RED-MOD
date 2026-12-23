#include "auto_policy.hpp"
#include <cassert>
#include <iostream>
int main(){
 jineng::SceneGate gate;
 assert(!gate.update(1,2,false,0));assert(!gate.update(1,2,true,100));
 assert(!gate.update(1,2,true,5099));assert(gate.update(1,2,true,5100));
 assert(!gate.update(1,3,true,5200));assert(!gate.update(1,3,false,5300));
 assert(!gate.update(1,3,true,5400));assert(gate.update(1,3,true,10400));
 jineng::AutoQueue q;std::array<unsigned,q.count> levels{};unsigned sends=0,ack=0;std::uint64_t now=0;
 auto read=[&](std::size_t i,unsigned& v){v=levels[i];return true;};
 auto send=[&](std::size_t i,unsigned v){assert(v==levels[i]+1&&v<=auto_targets[i].cap);auto parent=auto_targets[i].parent;if(parent<q.count)assert(levels[parent]==auto_targets[parent].cap);levels[i]=v;++sends;return true;};
 for(unsigned n=0;n<100000;++n,now+=10){if(q.pending<q.count)q.acknowledged=true;auto result=q.step(123,now,read,send);if(result==1)++ack;if(result==4)break;}
 unsigned total=0;for(std::size_t i=0;i<q.count;++i){assert(levels[i]==auto_targets[i].cap);total+=levels[i];}
 assert(sends==total&&ack==total);
 assert(now<=5000+total*330+2000); // Simulated fast acknowledgements, not a game benchmark.
 for(unsigned n=0;n<100;++n,now+=1000)q.step(456,now,read,send);
 assert(sends==total); // Character switch never relearns maxed records.
 levels.fill(0);q.reset(789,0);unsigned silent=0;
 auto no_ack=[&](std::size_t,unsigned){++silent;return true;};
 assert(q.step(789,5000,read,no_ack)==3);
 assert(q.step(789,9999,read,no_ack)==0&&silent==1);
 assert(q.step(789,10000,read,no_ack)==2);
 for(unsigned n=0;n<3000;++n)q.step(789,11000+n*6000,read,no_ack);
 assert(silent==162); // Rejected main rows never spam; dependent branches wait for parent max.
 q.reset(999,100000);assert(q.pending==q.count);
 auto bad_read=[](std::size_t,unsigned&){return false;};
 assert(q.step(999,106000,bad_read,no_ack)==0&&silent==162);
 q.reset(1000,0);levels.fill(0);
 assert(q.step(1000,5000,read,no_ack)==3);
 const auto first=q.pending;q.acknowledged=true;levels[first]=1;
 assert(q.step(1000,5250,read,no_ack)==0); // Transient change is not confirmation.
 levels[first]=0;
 assert(q.step(1000,5500,read,no_ack)==2&&q.failed[first]);
 q.reset(1001,0);levels.fill(0);
 assert(q.step(1001,5000,read,no_ack)==3);
 const auto second=q.pending;q.acknowledged=true;levels[second]=1;
 assert(q.step(1001,5250,read,no_ack)==0);
 assert(q.step(1001,5499,read,no_ack)==0);
 assert(q.step(1001,5500,read,no_ack)==1&&q.confirmed[second]==1);
 assert(q.step(1001,5549,read,no_ack)==0);
 levels[second]=0;q.cursor=second;
 assert(q.step(1001,5550,read,no_ack)==2&&q.failed[second]);
 q.reset(1002,0);levels.fill(0);
 assert(q.step(1002,5000,read,no_ack)==3);const auto retry_skill=q.pending;
 unsigned retry_sends=silent;std::uint64_t retry_now=5100;
 for(unsigned retry=1;retry<=3;++retry){
  assert(q.defer_scene(retry_now)&&q.cursor==retry_skill);
  assert(q.step(1002,retry_now+10000*retry-1,read,no_ack)==0&&silent==retry_sends);
  retry_now+=10000*retry;assert(q.step(1002,retry_now,read,no_ack)==3&&q.pending==retry_skill);
  ++retry_sends;assert(silent==retry_sends);retry_now+=100;
 }
 assert(!q.defer_scene(retry_now));q.reset(1003,retry_now);assert(!q.defer_scene(retry_now));
 q.reset(1004,0);levels.fill(0);assert(q.step(1004,5000,read,send)==3);
 assert(q.step(1004,6000,read,send)==0); // Client level alone cannot advance.
 assert(q.step(1004,10000,read,send)==2); // Missing server result stops, even with new level.
 q.reset(1005,0);levels.fill(0);assert(q.step(1005,5000,read,send)==3);q.acknowledged=true;
 q.reset(1006,5100);assert(!q.acknowledged&&q.pending==q.count);
 assert(q.step(1006,10099,read,send)==0); // New context gets a fresh wait.
 std::cout<<"PASS: all original caps, acknowledged progression, no repeats, transition delay, rejection and invalid-read guards\n";
}
