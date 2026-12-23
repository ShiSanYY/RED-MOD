"""Compile the real equipment-context body against controlled animation states."""
from pathlib import Path
import sys
M=Path(__file__).resolve().parents[1];R=M.parents[1]
sys.path.insert(0,str(R/'tools/patch-coordination'))
from build_updates import run,ZIG
S=M/'src/f11-direction-1.7.3';O=M/'build/f11-direction-1.7.3'
t=(S/'sequence_equipment.inl').read_text('utf8')
body=t[t.index('bool equipment_context('):t.index('void equipment_restore(')]
prefix=r'''
#include "meditation_equipment.hpp"
#include <atomic>
#include <algorithm>
#undef NDEBUG
#include <cassert>
#include <iostream>
#define SEQUENCE_EQUIPMENT_V3
using Address=std::uintptr_t;
namespace equipment=meditation::equipment;
namespace trial {struct Context{};struct Gate{enum State{idle,claimed};State value{claimed};bool direct_value{true};
State state(){return value;}bool direct(){return direct_value;}};}
trial::Gate gate;
enum class SitPhase{idle,complete};std::atomic<SitPhase> sit_phase{SitPhase::complete};
enum class SeatedPhase{idle,await_boundary,await_install,complete,cancelled};
SeatedPhase seated_phase=SeatedPhase::await_boundary;
std::atomic<bool> sit_stop{};bool direction{},context_valid=true;
bool sit_direction(){return direction;}bool sit_context(Address,trial::Context&){return context_valid;}
struct Session {bool value{};bool active(){return value;}} equipment_session;
std::uint64_t now=1000,seated_boundary_at=950;
std::uint64_t GetTickCount64(){return now;}
struct SitMemory{};Address image_base{},sit_feedback_receiver{},sit_feedback_player{};
namespace native {
struct BoundaryWatch {enum State{watching,finished,cancelled};std::atomic<State> state{cancelled};std::uint64_t returned_at{};};
struct ClipClockSample{std::uint32_t key{};};
std::array<std::uint32_t,2> keys={0x377b9c4d,0x377b9c4d};bool readable=true;
bool read_clip_clock(SitMemory&,Address,Address,Address,int i,ClipClockSample& out){out.key=keys[i];return readable;}
}
std::array<native::BoundaryWatch,2> boundary_watches;
'''
suffix=r'''
int main(){trial::Context c;
 assert(equipment_context(0,c)); // F10 sitting may START a placement
 native::keys={0,0};assert(!equipment_context(0,c));
 equipment_session.value=true;seated_phase=SeatedPhase::await_install;
 assert(equipment_context(0,c)); // existing placement survives final-frame input
 equipment_session.value=false;assert(!equipment_context(0,c)); // never create in a gap
 equipment_session.value=true;now=1101;assert(!equipment_context(0,c)); // bounded grace
 now=1000;direction=true;assert(!equipment_context(0,c));direction=false;
 context_valid=false;assert(!equipment_context(0,c));context_valid=true;
 sit_stop=true;assert(!equipment_context(0,c));sit_stop=false;
 gate.value=trial::Gate::idle;assert(!equipment_context(0,c));gate.value=trial::Gate::claimed;
 seated_phase=SeatedPhase::complete;native::keys={0x5423917c,0x5423917c};assert(equipment_context(0,c));
 native::keys[1]=0;assert(!equipment_context(0,c));
 gate.direct_value=false;seated_phase=SeatedPhase::await_install;assert(!equipment_context(0,c));
 for(auto& w:boundary_watches){w.state=native::BoundaryWatch::finished;w.returned_at=950;}
 assert(equipment_context(0,c)); // F11 original boundary path
 std::cout<<"PASS actual runtime F10/F11 scope, entry, handoff, timeout, direction, actor and cancellation\n";
}
'''
p=O/'equipment_context_fixture.cpp';p.write_text(prefix+body+suffix,encoding='utf8')
run([ZIG,'c++','-std=c++23','-O2','-Wall','-Wextra','-Werror','-I',S,p,'-o',O/'equipment_context.exe'],O,'equipment_context-compile')
print(run([O/'equipment_context.exe'],O,'equipment_context'))
