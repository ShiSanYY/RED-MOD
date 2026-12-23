#define main inherited_trial_main
#include "sequence_lifecycle_tests.cpp"
#undef main
#include "native_input_entry.hpp"
#include "sequence_trial_gate.hpp"
namespace trial=meditation::sequence_trial;
namespace input=meditation::native_input;
constexpr Address input_component=0x210000,equipment=0x220000;
FakeMemory input_fixture(){auto m=fixture();m.put(table+0xb0,input_component);m.put(input_component,base+0x54afe50);m.put(input_component+8,actor);m.put(input_component+0x148,std::uint32_t(0));m.put(table+0x38,equipment);m.put(equipment,base+0x54adbf8);m.put(equipment+8,actor);m.put(equipment+0x22a,std::uint8_t(0));m.put(base+0x54778f8+0x3c8,base+0x4962c0);m.put(base+0x54778f8+0x400,base+0x49a910);return m;}
unsigned input_calls{};
void input_mock(Address component,std::uint32_t target,std::uint32_t key){require(component==input_component&&target==0&&key==0x6eba5b5a,"wrong native input parameters");++input_calls;}
int main(){try{
    input::Context c{};auto m=input_fixture();require(input::inspect(m,base,actor,c),"valid input fixture rejected");
    input::submit(input_mock,c);require(input_calls==1,"single native entry failed");
    m=input_fixture();m.put(input_component+0x148,std::uint32_t(1));require(!input::inspect(m,base,actor,c),"existing input overwritten");
    m=input_fixture();m.put(input_component+8,actor+8);require(!input::inspect(m,base,actor,c),"wrong component owner accepted");
    m=input_fixture();m.put(equipment+0x22a,std::uint8_t(1));require(!input::inspect(m,base,actor,c),"changed equipment baseline accepted");
    m=input_fixture();m.put(base+0x54778f8+0x3c8,Address(0));require(!input::inspect(m,base,actor,c),"changed virtual method accepted");
    m=input_fixture();m.put(equipment+8,actor+8);require(!input::inspect(m,base,actor,c),"wrong equipment owner accepted");
    trial::Gate once;require(once.arm(1,100)&&once.take(101)==1&&!once.take(102)&&!once.arm(2,103),"input gate repeats");
    std::cout<<"PASS native input parameters, ownership, pending input, equipment baseline, method identity, one-shot gate\n";
}catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}return 0;}
