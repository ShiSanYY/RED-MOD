 Snapshot s{};s.horse=12;s.horse_root=13;s.horse_pose.position={499,2,-499};s.horse_pose.tile={3,-7};
 BoneBinding b{};b.mesh=14;b.descriptor=15;b.scene_id=16;
 BoneFollower a_history,b_history;Transform ignored,first=s.horse_pose,second=first;
 first.position[1]+=1.2f;second.position[1]+=1.8f;second.rotation={0,.2f,0,.979795897f};
 assert(a_history.follow(s,b,first,ignored));assert(b_history.follow(s,b,second,ignored));
 for(unsigned n=0;n<20000;++n){
  Transform current=s.horse_pose;float angle=.08f*std::sin(n*.01f);
  current.rotation={0,0,std::sin(angle/2),std::cos(angle/2)};
  current.position[1]+=1.5f+.035f*std::sin(n*.02f);
  Transform a,bout,fresh_out;BoneFollower fresh;
  assert(a_history.follow(s,b,current,a)&&b_history.follow(s,b,current,bout)&&fresh.follow(s,b,current,fresh_out));
  assert(same_pose(a,bout)&&same_pose(a,fresh_out));
  auto replaced=b;++replaced.scene_id;assert(b_history.follow(s,replaced,current,bout)&&same_pose(a,bout));
  Transform placed{};assert(placement(a,selected,placed)&&finite(placed));
 }
 s.horse_needs_world=true;assert(!a_history.follow(s,b,first,ignored));s.horse_needs_world=false;
 first.position[0]+=50;assert(!a_history.follow(s,b,first,ignored));
