// Reuse the current-player/stage fixture and the already tested real-hook ABI
// checks, then exercise the specific root terminal-dispatch ownership contract.
#define main lifecycle_fixture_main
#include "sequence_lifecycle_tests.cpp"
#undef main
#include "sequence_completion_observer.hpp"
namespace completion=meditation::sequence_completion;
constexpr Address player_object=0xe0000,argument_pointer=0xf0000,listeners_pointer=0x100000;
FakeMemory terminal_fixture(){
    auto m=fixture();m.put(player_object,base+0x5b57f20);m.put(player_object+0x98,Address(0));
    m.put(argument_pointer,player_object);m.put(player_object+0x1f8,callback);
    m.put(player_object+0x1d8,std::uint32_t(282));m.put(player_object+0xdc,std::uint8_t(3));
    m.put(player_object+0xea,std::uint8_t(1));m.put(player_object+0xe6,std::uint8_t(0));m.put(player_object+0xe9,std::uint8_t(0));
    m.put(player_object+0xc0,std::int32_t(540));m.put(player_object+0x4c,std::int32_t(540));
    m.put(player_object+0x150,listeners_pointer);m.put(player_object+0x158,std::uint32_t(1));
    m.put(player_object+0x1d1,std::uint8_t(1));
    std::array<std::uint8_t,0x20> listener{};listener[0]=0xab;m.put(listeners_pointer,listener);return m;
}
int main(){if(lifecycle_fixture_main())return 1;try{
    auto m=terminal_fixture();completion::Record record{};
    auto accept=[&](auto& memory,auto& value){return completion::eligible(memory,base,base+0x33e2138,player_object+0x150,argument_pointer,value);};
    require(accept(m,record)&&record.listener_count==1&&record.listeners[0]==0xab,"terminal event rejected");
    require(!completion::eligible(m,base,base+0x33e2137,player_object+0x150,argument_pointer,record),"wrong caller accepted");
    for(Address at:{argument_pointer,player_object,player_object+0x1f8}){
        m=terminal_fixture();m.put(at,Address(0));require(!accept(m,record),"wrong event ownership accepted");
    }
    m=terminal_fixture();m.put(player_object+0x98,Address(0xdead0));require(!accept(m,record),"child terminal accepted as root");
    m=terminal_fixture();m.put(player_object+0x1d8,std::uint32_t(283));require(!accept(m,record),"wrong player/stage id accepted");
    m=terminal_fixture();m.put(player_object+0xdc,std::uint8_t(2));require(!accept(m,record),"nonterminal state accepted");
    m=terminal_fixture();m.put(player_object+0x158,std::uint32_t(9));require(!accept(m,record),"listener budget exceeded");
    m=terminal_fixture();m.bytes.erase(listeners_pointer+31);require(!accept(m,record),"partial listener accepted");
    // Unexpected flags remain evidence rather than being mislabeled natural.
    m=terminal_fixture();m.put(player_object+0xe6,std::uint8_t(1));record={};require(accept(m,record)&&record.loop==1,"unexpected flag silently lost");
    m=terminal_fixture();record={};require(accept(m,record),"fixture restore failed");
    m.put(player_object+0x1d8,std::uint32_t(0xffffffff));completion::after(m,base,record);
    require(record.player_after_read&&record.after_player_id==0xffffffff,"invalidated id not captured");
    m=terminal_fixture();record={};require(accept(m,record),"fixture restore failed");m.put(player_object+0x1d8,std::uint32_t(900));completion::after(m,base,record);
    require(!record.player_after_read,"reused player accepted after dispatch");
    std::cout<<"PASS: exact terminal caller, root-player ownership, stage/player IDs, bounded listeners, abnormal flags retained, reuse rejected.\n";
}catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}}
