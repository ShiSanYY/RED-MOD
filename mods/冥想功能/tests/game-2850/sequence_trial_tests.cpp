#define main lifecycle_fixture_main
#include "sequence_lifecycle_tests.cpp"
#undef main
#include "sequence_trial_context.hpp"
#include "sequence_trial_gate.hpp"
#include <cstdio>
namespace trial=meditation::sequence_trial;
constexpr Address catalog=0x120000,buckets_address=0x130000,rows_address=0x140000,row_address=0x150000,
    cache_address=0x160000,owner_address=0x170000,array_address=0x180000,wrapper_address=0x190000,name_address=0x1a0000,transform_address=0x1b0000;
std::array<std::uint8_t,0x78> transform_fixture(){
    constexpr char hex[]="0000803f0000803f0000803f00000000359b6dbf000000000392be3e70fe97c3cb95214491d566c3f6fffdff0000803fffffffffffffffff0000803f0000803f0000803f0000000000000000000000000000803f000000000000000000000000000000000000000000000000000000000000803f00000000";
    std::array<std::uint8_t,0x78> raw{};for(unsigned i=0;i<raw.size();++i){unsigned v{};std::sscanf(hex+i*2,"%2x",&v);raw[i]=std::uint8_t(v);}return raw;
}
FakeMemory trial_fixture(){
    auto m=fixture();m.put(base+0x6c2f268,catalog);m.put(catalog+0x68,std::uint32_t(1));m.put(catalog+0x6c,std::uint32_t(1));
    m.put(catalog+0x78,buckets_address);m.put(catalog+0x80,rows_address);m.put(buckets_address,std::uint32_t(1));
    m.put(buckets_address+8,std::uint32_t(trial::selected_definition.key>>32));m.put(buckets_address+12,std::uint32_t(0));
    m.put(rows_address,row_address);m.put(row_address+4,std::uint32_t(trial::selected_definition.key>>32));m.put(row_address+8,std::uint32_t(0));
    m.put(catalog+8,std::uint32_t(1));m.put(catalog+0x58,cache_address);m.put(cache_address,owner_address);
    m.put(owner_address+0x58,std::uint32_t(1));m.put(owner_address+0x50,array_address);m.put(array_address+8,wrapper_address);m.put(wrapper_address,name_address);
    std::array<char,48> name{};std::strcpy(name.data(),"cd_seq_skill_learned_sword_04");m.put(name_address,name);
    m.put(actor+0x60,std::uint32_t(0xa0100005));m.put(table+0x1a0,transform_address);m.put(transform_address,base+0x54b0220);
    m.put(transform_address+0x98,transform_fixture());m.put(base+0x5c5743c,1000.f);
    for(Address offset:{0x1a0,0x1b0,0x1c0})m.put(manager+offset+8,std::uint32_t(0));return m;
}
unsigned keys{},submits{};std::uint64_t generated=0xa010000500000077ULL;bool bad_key_result{};
Address key_mock(Address got_manager,std::uint64_t* output,std::uint8_t category){
    require(got_manager==manager&&category==0,"wrong key context");++keys;*output=generated;return bad_key_result?0:reinterpret_cast<Address>(output);
}
Address submit_mock(Address got_manager,std::uint32_t* output,meditation::sequence_request::Fields* request,meditation::sequence_request::BindingView* bindings){
    ++submits;require(got_manager==manager&&keys==1,"submission order/context wrong");
    require(request->stage_key==generated&&request->actor==0xa0100005&&request->definition_key==trial::selected_definition.key,"submission not fresh");
    require(bindings->count==1&&bindings->capacity==1&&bindings->data->slot==0x20000001&&bindings->data->actor==request->actor,"binding lifetime/content wrong");
    *output=0;return reinterpret_cast<Address>(output);
}
int main(){if(lifecycle_fixture_main())return 1;try{
    trial::Gate gate;require(gate.take(0)==0&&!gate.arm(0,0),"startup/zero serial executed");
    require(gate.arm(9,100)&&gate.take(101)==9&&!gate.take(102)&&!gate.arm(10,103),"one-shot gate repeated");
    gate.cancel();require(gate.state()==trial::Gate::claimed,"cancel pretends native request was undone");
    trial::Gate stale;require(stale.arm(1,100)&&!stale.take(10100)&&stale.state()==trial::Gate::expired,"expired command executed");
    trial::Gate cancelled;require(cancelled.arm(1,100),"cancel fixture failed");cancelled.cancel();require(!cancelled.take(101),"cancelled command executed");
    trial::Gate asleep;require(asleep.arm(1,100),"expiry fixture failed");asleep.expire(10100);require(!asleep.take(10101),"worker expiry ignored");
    auto m=trial_fixture();require(trial::cached(m,base,trial::selected_definition),"valid cached descriptor rejected");
    m.put(name_address,'X');require(!trial::cached(m,base,trial::selected_definition),"wrong definition accepted");
    m=trial_fixture();m.put(cache_address,Address(0));require(!trial::cached(m,base,trial::selected_definition),"uncached definition accepted");
    m=trial_fixture();m.put(buckets_address,std::uint32_t(32));require(!trial::cached(m,base,trial::selected_definition),"oversize bucket accepted");
    m=trial_fixture();m.put(row_address+4,std::uint32_t(7));require(!trial::cached(m,base,trial::selected_definition),"wrong key accepted");
    m=trial_fixture();trial::Context context{};require(trial::current(m,base,system_object,context),"valid current context rejected");
    require(context.fields.position[0]==-10303.98828125f&&context.fields.position[2]==-3230.834228515625f&&std::abs(context.fields.angle+2.37881974f)<0.00001f,"coordinate decode differs from real observation");
    m.put(transform_address+0x98+0x38,2.f);require(!trial::current(m,base,system_object,context),"unsupported parent accepted");
    m=trial_fixture();m.put(manager+0x1a8,std::uint32_t(1));require(!trial::current(m,base,system_object,context),"pending known manager queue accepted");
    m=trial_fixture();require(trial::current(m,base,system_object,context),"fixture restore failed");
    auto result=trial::submit(key_mock,submit_mock,context);
    require(result.key_called&&result.submit_called&&result.result==0&&result.output_matches&&keys==1&&submits==1,"single submit/result contract failed");
    keys=submits=0;generated=0xa010000600000078ULL;result=trial::submit(key_mock,submit_mock,context);
    require(keys==1&&!submits&&!result.submit_called,"wrong-owner generated key submitted");
    keys=submits=0;bad_key_result=true;result=trial::submit(key_mock,submit_mock,context);
    require(keys==1&&!submits&&!result.submit_called,"invalid key-generator output accepted");
    std::cout<<"PASS: one-shot/expiry/cancel gate, cached-only definition identity/bounds, observed world transform, pending queues, current actor key generation, stack binding lifetime and exactly one request.\n";
}catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}return 0;}
