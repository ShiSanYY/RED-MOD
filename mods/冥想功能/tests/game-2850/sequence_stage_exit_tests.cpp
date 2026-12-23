#define main lifecycle_fixture_main
#include "sequence_lifecycle_tests.cpp"
#undef main
int main(){if(lifecycle_fixture_main())return 1;try{
    auto m=fixture();Record record{};m.put(stage_object+0x298,std::uint32_t(0xffffffff));
    require(!stage(m,base,callback,record),"playback filter no longer rejects missing id");
    require(stage(m,base,callback,record,false)&&record.sequence_id==0xffffffff,"finalizing stage identity lost after player id invalidation");
    m.put(stage_object+0x28,Address(0));require(!stage(m,base,callback,record,false),"finalization accepted foreign manager");
    m=fixture();m.put(chars,'X');require(!stage(m,base,callback,record,false),"finalization accepted non-dance");
    m=fixture();m.put(stage_object+0x15,std::uint8_t(1));require(!stage(m,base,callback,record,false),"destroyed stage accepted");
    std::cout<<"PASS: finalization tolerates invalidated playback id, retains current-player/name/lifetime validation.\n";
}catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}return 0;}
