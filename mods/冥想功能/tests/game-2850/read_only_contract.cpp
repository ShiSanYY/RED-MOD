#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#define SEQUENCE_EQUIPMENT_V9
#include <windows.h>
#include <cstdio>
#include <cstdlib>
#include "meditation_day_clock.hpp"
#include "meditation_equipment.hpp"
#include "sequence_menu_return.hpp"
struct Remote {
 HANDLE process{};std::size_t bytes{};
 bool read(std::uintptr_t at,void* dest,std::size_t count){
  if(at<0x10000||at>0x800000000000ULL-count||!count||count>512||bytes+count>65536)return false;
  bytes+=count;SIZE_T done{};return ReadProcessMemory(process,reinterpret_cast<void*>(at),dest,count,&done)&&done==count;
 }
};
int main(int argc,char** argv){
 if(argc!=4)return 10;
 auto pid=std::strtoul(argv[1],nullptr,10);auto base=std::strtoull(argv[2],nullptr,0);auto actor=std::strtoull(argv[3],nullptr,0);
 auto process=OpenProcess(PROCESS_VM_READ,FALSE,pid);if(!process)return 11;
 Remote day{process},equipment{process},menu{process};meditation::day_clock::Sample sample{};meditation::equipment::Snapshot models{};std::uintptr_t event{};
 bool a=meditation::day_clock::read(day,base,actor,sample);
 bool b=meditation::equipment::read(equipment,base,actor,models);
 bool c=meditation::sequence_menu_return::event_target(menu,base,event);
 std::printf("{\"day_clock\":%s,\"equipment\":%s,\"menu_event\":%s,\"bytes_read\":%llu,\"game_writes\":false}\n",a?"true":"false",b?"true":"false",c?"true":"false",static_cast<unsigned long long>(day.bytes+equipment.bytes+menu.bytes));
 CloseHandle(process);return a&&b&&c?0:1;
}
