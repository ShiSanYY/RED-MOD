#include <windows.h>
#include <cstdio>
#include <cstdlib>
#include "meditation_day_clock.hpp"
#include "meditation_equipment.hpp"
#include "sequence_trial_context.hpp"
#include "sequence_menu_return.hpp"
#include "native_input_entry.hpp"
#include "native_input_code.hpp"
#include "native_dance_catalog.hpp"
#include "action_catalog.hpp"
#include "campfire_player_context.hpp"
#include "meditation_environment_speed.hpp"
#include "meditation_weather.hpp"
using A=std::uintptr_t;
struct Remote {
 HANDLE handle{};unsigned bytes{};
 bool read(A p,void* out,std::size_t n){
  if(p<0x10000||p>=0x800000000000ULL||!n||n>512||bytes+n>1024*1024)return false;
  bytes+=unsigned(n);SIZE_T got{};
  return ReadProcessMemory(handle,reinterpret_cast<const void*>(p),out,n,&got)&&got==n;
 }
 A ptr(A p){A value{};read(p,&value,8);return value;}
};
int main(int argc,char** argv){
 if(argc!=3)return 1;
 Remote m{OpenProcess(PROCESS_VM_READ,FALSE,std::strtoul(argv[1],nullptr,10))};if(!m.handle)return 2;
 A base=std::strtoull(argv[2],nullptr,0);
 meditation::sequence_lifecycle::Record life{};
 bool lifecycle=meditation::sequence_lifecycle::current(m,base,life);
 meditation::sequence_trial::Context context{};
 bool sequence=lifecycle&&meditation::sequence_trial::current(m,base,life.system,context);
 meditation::day_clock::Sample time{};bool day=lifecycle&&meditation::day_clock::read(m,base,life.actor,time);
 meditation::equipment::Snapshot equipment{};bool eq=lifecycle&&meditation::equipment::read(m,base,life.actor,equipment);
 A event{};bool menu=meditation::sequence_menu_return::event_target(m,base,event);
 meditation::native_input::Context input{};bool ni=lifecycle&&meditation::native_input::inspect(m,base,life.actor,input);
 bool code=meditation::native_input::code(m,base);
 meditation::campfire::PlayerContext camp{};
 bool fire=meditation::campfire::player_context([&](A p,void* out,std::size_t n){return m.read(p,out,n);},base,camp);
 unsigned dances{},actions{};
 for(unsigned i=0;i<meditation::sequence_trial::dance_definitions.size();++i)
  if(meditation::sequence_trial::cached(m,base,meditation::sequence_trial::dance_definitions[i]))dances|=1u<<i;
 for(unsigned i=0;i<actions::definitions.size();++i)
  if(meditation::sequence_trial::cached(m,base,actions::definitions[i]))actions|=1u<<i;
 bool env=meditation::environment_speed::receiver(m,base,0,false);
 A environment=m.ptr(m.ptr(base+0x6c8cea8)+0x60);A weather=m.ptr(environment+0xf68);
 bool weather_ok=meditation::weather::receiver(m,base,weather,0);
 std::printf("{\"lifecycle\":%s,\"sequence_context\":%s,\"day_clock\":%s,\"equipment\":%s,\"menu\":%s,\"native_input\":%s,\"native_input_code\":%s,\"campfire_context\":%s,\"environment\":%s,\"weather\":%s,\"dance_mask\":%u,\"action_mask\":%u,\"bytes_read\":%u,\"game_writes\":false}\n",
 lifecycle?"true":"false",sequence?"true":"false",day?"true":"false",eq?"true":"false",menu?"true":"false",ni?"true":"false",code?"true":"false",fire?"true":"false",env?"true":"false",weather_ok?"true":"false",dances,actions,m.bytes);
 CloseHandle(m.handle);return 0;
}
