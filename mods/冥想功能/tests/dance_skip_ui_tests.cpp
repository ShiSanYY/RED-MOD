#define main lifecycle_fixture_main
#include "sequence_lifecycle_tests.cpp"
#undef main
#include "dance_skip_ui.hpp"
namespace su=meditation::dance_skip_ui;
int main(){try{
 auto m=fixture();Record own{};require(stage(m,base,callback,own,false),"fixture");
 constexpr Address svc=0xe0000,evt=0xf0000,panel=0x100000,selector=0x101000,id=0x102000;
 m.put(root+0x28,svc);m.put(svc+0x9a0,evt);m.put(evt,base+0x5497390);
 m.put(own.actor+0x60,std::uint32_t(42));m.put(id,std::uint64_t(0x17c));
 auto str=[&](Address a,const char* s){m.put(a,a+0x100);m.put(a+0x100,a+0x200);std::array<char,64> b{};std::strcpy(b.data(),s);m.put(a+0x200,b);};
 str(panel,"KeyGuidePanel");str(selector,"selector-stagechart-selection");
 auto check=[&](){return su::suppress(m,base,0x17c,own,base+0x57685e,evt,42,panel,selector,id);};
 require(check(),"own selection must hide");
 str(selector,"selector-stagechart-self");require(!check(),"cleanup must pass");
 str(selector,"selector-stagechart-selection");str(panel,"OtherPanel");require(!check(),"other panels must pass");str(panel,"KeyGuidePanel");
 require(!su::suppress(m,base,0,own,base+0x57685e,evt,42,panel,selector,id),"inactive");
 require(!su::suppress(m,base,0x17c,own,base+0x57685f,evt,42,panel,selector,id),"foreign caller");
 require(!su::suppress(m,base,0x17c,own,base+0x57685e,evt,43,panel,selector,id),"foreign actor");
 m.put(id,std::uint64_t(0x17d));require(!check(),"foreign stage");m.put(id,std::uint64_t(0x17c));
 m.put(stage_object+0x30,std::uint64_t(0x17d));require(!check(),"recycled stage");
 std::puts("PASS owned skip prompt only; cleanup, other panels, callers, actors, inactive and recycled stages forwarded");return 0;
}catch(const std::exception& e){std::fprintf(stderr,"%s\n",e.what());return 1;}}
