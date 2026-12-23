#include "../f10-right/session_fixture.hpp"
int main(){
 eq::Snapshot s{};
 for(unsigned i=0;i<5;++i){auto& m=s.models[i];m.record=i+1;m.entity=100+i;m.key=i;m.inherit={1,1,1};
  m.bounds=i<2?std::array<float,6>{-.062586f,-.025681f,-.921705f,.062586f,.025681f,.161128f}
              :std::array<float,6>{-.148542f,-.040300f,-1.281690f,.145502f,.040166f,.398219f};}
 for(unsigned cycle=0;cycle<1000;++cycle){Api api;eq::Session session;
  check(session.begin(api,s,{0,20,0},float(cycle%8)*.7f));check(api.world_count==2);
  for(unsigned frame=0;frame<240;++frame){api.bone_tick();check(session.hold(api));}
  check(api.world_count==2);check(api.frozen[0]&&api.frozen[2]);
  check(session.restore(api));check(api.local_count==2);
  for(unsigned i=0;i<5;++i)check(!api.frozen[i]);
  for(unsigned i:{0u,2u})check(std::memcmp(&api.pose[i],&s.models[i].original,44)==0);
 }
 for(int i:{0,2}){Api api;api.failed_world=i;eq::Session session;check(!session.begin(api,s,{0,0,0},0));
  check(session.rollback_complete);for(auto frozen:api.frozen)check(!frozen);}
 Api changed;eq::Session active;check(active.begin(changed,s,{0,0,0},0));
 changed.live[0]=false;const auto writes=changed.writes[0];check(!active.hold(changed));check(changed.writes[0]==writes);
 auto bad=s;bad.models[0].bounds[2]=NAN;Api invalid;eq::Session refused;
 check(!refused.begin(invalid,bad,{0,0,0},0));for(auto n:invalid.writes)check(n==0);
 std::cout<<"PASS F11 1000 cycles x 240 frames, two one-time placements, restoration, partial rollback, replaced object and invalid preflight\n";
}
