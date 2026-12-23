from pathlib import Path
import sys,subprocess
src,out,zig=map(Path,sys.argv[1:]);text=(src/'sequence_immediate_sit.inl').read_text('utf8')
start=text.index('void direct_native_sit(){');end=text.index('\nvoid sit_prepare(){',start)
body=text[start:end]
assert 'if(gate.direct()){direct_native_sit();return;}' in text
assert text.index('if(gate.direct()){direct_native_sit();return;}')<text.index('sit_pair=new native::PreparedSitPair;')
test=r'''
#include <atomic>
#include <cassert>
#include <cstdint>
#include <cstring>
using Address=std::uintptr_t;
Address image_base=0x140000000,sit_receiver=0x20000,sit_feedback_receiver{},sit_feedback_player{},player_value=0x30000;
bool code_ok=true,inspect_ok=true,read_ok=true;unsigned submits{},aborts{};
struct {Address actor=0x10000;} owned;
enum class SitPhase {idle,complete};std::atomic<SitPhase> sit_phase{SitPhase::idle};
enum class SeatedPhase {idle,await_install};SeatedPhase seated_phase=SeatedPhase::idle;
std::atomic<bool> boundary_active{true};std::uint64_t seated_deadline{};
unsigned GetTickCount64(){return 123;}
void sit_request_stop(const char*){} void sit_abort(){++aborts;} void sit_note(const char*){}
struct Memory {bool read(Address at,void* out,unsigned n){assert(at==sit_receiver+0x200&&n==8);std::memcpy(out,&player_value,8);return read_ok;}};
namespace meditation::native_input {
using Entry=void(*)(Address,unsigned,unsigned);struct Context{};
bool code(Memory&,Address){return code_ok;}
bool inspect(Memory&,Address,Address a,Context&){assert(a==owned.actor);return inspect_ok;}
void submit(Entry entry,const Context&){assert(reinterpret_cast<Address>(entry)==image_base+0x1eb12e0);
 assert(sit_phase==SitPhase::complete&&seated_phase==SeatedPhase::await_install&&!boundary_active);
 assert(sit_feedback_receiver==sit_receiver&&sit_feedback_player==player_value&&seated_deadline==5123);++submits;}
}
'''+body+r'''
int main(){
 code_ok=false;direct_native_sit();assert(submits==0&&aborts==1);code_ok=true;
 inspect_ok=false;direct_native_sit();assert(submits==0&&aborts==2);inspect_ok=true;
 read_ok=false;direct_native_sit();assert(submits==0&&aborts==3);read_ok=true;
 player_value=1;direct_native_sit();assert(submits==0&&aborts==4);player_value=0x30000;
 direct_native_sit();assert(submits==1&&aborts==4);
}
'''
p=out/'direct_native_wiring.cpp';p.write_text(test,encoding='utf8');exe=out/'direct_native_wiring.exe'
subprocess.run([zig,'c++','-std=c++23','-O2',p,'-o',exe],check=True)
subprocess.run([exe],check=True);print('PASS actual F10 function: native state published before call, no clip replacement, code/actor/player refusal')
