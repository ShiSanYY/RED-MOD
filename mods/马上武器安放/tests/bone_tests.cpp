#include "native_api.hpp"
#include "frame_trace.hpp"
#include <thread>
#include <iostream>
#include <memory>
#include <vector>
#undef NDEBUG
#include <cassert>
using namespace mounted;
template<class T>void put(Address a,const T& v){std::memcpy(reinterpret_cast<void*>(a),&v,sizeof(v));}
struct Arena{std::vector<std::unique_ptr<unsigned char[]>> blocks;Address alloc(){blocks.push_back(std::make_unique<unsigned char[]>(4096));return Address(blocks.back().get());}};
unsigned calls{};Address wanted_mesh{},wanted_descriptor{};bool fail_get{},replace{};Transform returned;
bool get_bone(Address d,Transform* out,Address m){assert(d==wanted_descriptor&&m==wanted_mesh);++calls;*out=returned;if(replace)put(d+0x58,99u);return !fail_get;}
int main(){
 FrameTrace queue;FrameTrace::Record record{};
 for(unsigned i=0;i<512;++i){record[0]=i;assert(queue.push(record));}assert(!queue.push(record)&&queue.dropped==1);
 for(unsigned i=0;i<512;++i){assert(queue.pop(record)&&record[0]==i);}assert(!queue.pop(record));
 std::thread producer([&]{for(unsigned i=0;i<50000;++i){FrameTrace::Record item{};item.fill(i);while(!queue.push(item))std::this_thread::yield();}});
 for(unsigned i=0;i<50000;++i){while(!queue.pop(record))std::this_thread::yield();for(auto v:record)assert(v==i);}producer.join();
 Settings selected{.163f,.357f,1.614f,15.f,-14.4f,6.4f};Transform target{},expected{};
 expected.position={.163f,1.614f,-.357f};expected.rotation={-.5987513664f,.5204866221f,.5010936720f,.3456813697f};
 assert(placement(Transform{},selected,target)&&same_pose(target,expected)); // Saved Three.js preview quaternion, independent fixture.
 auto rearward=selected;rearward.forward=.057f;Transform shifted;
 assert(placement(Transform{},rearward,shifted));expected.position[2]+=.30f;
 assert(same_pose(shifted,expected)); // Only 30cm rearward, no angle/height/side change.
 auto refined=rearward;refined.forward-=.08f;refined.height+=.08f;
 assert(placement(Transform{},refined,shifted));expected.position[2]+=.08f;expected.position[1]+=.08f;
 assert(same_pose(shifted,expected)); // User requested 8cm rearward + 8cm upward from accepted 0.2.5.
 auto invalid=selected;invalid.face=NAN;assert(!placement(Transform{},invalid,target));
 Snapshot s{};s.horse=12;s.horse_root=13;s.horse_pose.position={499,2,-499};s.horse_pose.tile={3,-7};
 BoneBinding b{};b.mesh=14;b.descriptor=15;b.scene_id=16;
 Transform bone=s.horse_pose;bone.position[1]+=1.2f;BoneFollower follow;Transform virtual_root;
 assert(follow.follow(s,b,bone,virtual_root)&&same_pose(virtual_root,s.horse_pose));
 // The attachment stays relative to the chest as it breathes and rotates;
 // no integration from the previous frame, even across world tile boundaries.
 for(unsigned n=0;n<20000;++n){float angle=.08f*std::sin(n*.01f);bone.rotation={0,0,std::sin(angle/2),std::cos(angle/2)};
  bone.position[1]=3.2f+.035f*std::sin(n*.02f);assert(follow.follow(s,b,bone,virtual_root));
  Transform placed{};assert(placement(virtual_root,selected,placed));
  float x=selected.left,y=selected.height-1.2f;
  assert(std::abs(coordinate(placed,0)-(coordinate(bone,0)+std::cos(angle)*x-std::sin(angle)*y))<.003);
  assert(std::abs(placed.position[1]-(bone.position[1]+std::sin(angle)*x+std::cos(angle)*y))<.001);
 }
 bone=s.horse_pose;bone.position[1]+=1.2f;assert(follow.follow(s,b,bone,virtual_root)&&same_pose(virtual_root,s.horse_pose));
 s.horse_pose.rotation={0,.7071067812f,0,.7071067812f};bone=s.horse_pose;bone.position[1]+=1.2f;
 assert(follow.follow(s,b,bone,virtual_root)&&same_pose(virtual_root,s.horse_pose));
 s.horse_needs_world=true;assert(!follow.follow(s,b,bone,virtual_root));s.horse_needs_world=false;
 bone.position[0]+=50;assert(!follow.follow(s,b,bone,virtual_root));bone.position[0]-=50;
 ++b.scene_id;bone.position[1]+=.4f;assert(follow.follow(s,b,bone,virtual_root)&&same_pose(virtual_root,s.horse_pose));
 // A fake module validates the actual native wrapper and three-argument ABI.
 Address base=Address(VirtualAlloc(nullptr,0x7000000,MEM_RESERVE,PAGE_NOACCESS));assert(base);
 for(auto rva:{0x2c5e700u,0x5a2a530u,0x6b52e30u})assert(VirtualAlloc(reinterpret_cast<void*>((base+rva)&~Address(4095)),4096,MEM_COMMIT,PAGE_EXECUTE_READWRITE));
 unsigned char jump[]={0x48,0xb8,0,0,0,0,0,0,0,0,0xff,0xe0};Address fn=Address(&get_bone);std::memcpy(jump+2,&fn,8);std::memcpy(reinterpret_cast<void*>(base+0x2c5e700),jump,12);
 FlushInstructionCache(GetCurrentProcess(),reinterpret_cast<void*>(base+0x2c5e700),12);put(base+0x5a2a530+0x2b0,base+0x2c5e700);
 Arena a;BoneBinding binding{};binding.root=a.alloc();binding.cache=a.alloc();binding.tables=a.alloc();binding.table=a.alloc();binding.rows=a.alloc();binding.row=binding.rows;binding.mesh=a.alloc();binding.descriptor=a.alloc();binding.reference=a.alloc();binding.scene_id=42;binding.table_count=1;binding.count=1;binding.key=23;binding.index=46;
 put(binding.root,base+0x546f4c0);put(binding.root+0x200,binding.scene_id);put(binding.root+0x110,binding.cache);put(binding.cache+0x20,binding.tables);put(binding.cache+0x28,1u);put(binding.tables,binding.table);put(binding.table,binding.rows);put(binding.table+8,1u);put(binding.row,std::array<Address,2>{binding.mesh,binding.descriptor});
 put(binding.mesh,base+0x5a33e40);put(binding.descriptor,base+0x5a2a530);put(binding.descriptor+0x28,binding.key);put(binding.descriptor+0x58,binding.index);put(binding.mesh+0x60,binding.reference);put(binding.reference+8,binding.root+0x28);
 Address anim=a.alloc(),buffer=a.alloc(),skeleton=a.alloc(),mapping=a.alloc(),data=a.alloc(),matrices=a.alloc(),owner=a.alloc(),settings=a.alloc();
 put(binding.mesh+0xa8,anim);put(binding.mesh+0x1c0,settings);put(settings+0x84,1.f);put(anim+0x18,buffer);put(buffer+0x68,skeleton);put(anim+0x178,owner);put(owner+0x1c0,settings);put(skeleton+0x68,mapping);put(mapping+46*2,std::uint16_t(0));put(anim+0x90,data);put(data,matrices);
 Memory memory;View<Memory> view{memory,base};assert(binding.valid(view));Snapshot snapshot{};snapshot.horse_root=binding.root;
 Address pool=a.alloc(),names=a.alloc(),text=a.alloc();put(base+0x6b52e30,pool);put(pool+0x54,24u);put(pool+0x58,names);put(names+23*16,text);put(names+23*16+12,std::uint16_t(12));std::memcpy(reinterpret_cast<void*>(text),"Bip01 Spine3",13);
 BoneBinding found;assert(BoneBinding::find(view,binding.root,found)&&found.descriptor==binding.descriptor);
 // Real tables include unrelated socket classes before Spine3. Skip only
 // their types, while keeping the selected bone's strict validation.
 Address other=a.alloc();put(other,base+0x5a29bd8);put(binding.rows,std::array<Address,2>{binding.mesh,other});
 put(binding.rows+16,std::array<Address,2>{binding.mesh,binding.descriptor});put(binding.table+8,2u);
 memory.used=0;assert(BoneBinding::find(view,binding.root,found)&&found.row==binding.rows+16);
 put(binding.rows,std::array<Address,2>{binding.mesh,binding.descriptor});put(binding.table+8,1u);
 wanted_mesh=binding.mesh;wanted_descriptor=binding.descriptor;returned.position={11,12,13};NativeApi api{base};Transform observed;
 assert(api.bone_world(snapshot,binding,observed)&&same_pose(observed,returned)&&calls==1);
 unsigned reason=99;
 fail_get=true;assert(!api.bone_world(snapshot,binding,observed,&reason)&&calls==2&&reason==11);fail_get=false;
 replace=true;assert(!api.bone_world(snapshot,binding,observed)&&calls==3);replace=false;put(binding.descriptor+0x58,46u);
 put(settings+0xec,std::uint8_t(1));memory.used=0;assert(!binding.valid(view,&reason)&&reason==5);put(settings+0xec,std::uint8_t(0));
 put(binding.mesh+0x190,std::uint8_t(2));memory.used=0;assert(!binding.valid(view,&reason)&&reason==3);put(binding.mesh+0x190,std::uint8_t(0));
 put(settings+0x84,0.f);memory.used=0;assert(!binding.valid(view,&reason)&&reason==4);put(settings+0x84,1.f);
 memory.used=0;assert(binding.valid(view,&reason)&&reason==0);
 put(binding.root+0x200,std::uint64_t(43));memory.used=0;assert(!binding.valid(view,&reason)&&reason==1);
 VirtualFree(reinterpret_cast<void*>(base),0,MEM_RELEASE);
 std::cout<<"PASS saved preview pose; 20000 bone pivot frames; no drift, root yaw, replaced identity, world prerequisite; native ABI/false return/post-call replacement; LOD/lazy/identity refusal\n";
}
