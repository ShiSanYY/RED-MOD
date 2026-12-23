#include "alert_trial.cpp"
#include <cstdlib>
struct Blob{alignas(16) unsigned char bytes[0x300]{};A addr(){return A(bytes);}template<class T>void set(unsigned off,T v){std::memcpy(bytes+off,&v,sizeof(v));}};
#define CHECK(x) do{if(!(x)){std::fprintf(stderr,"Failed line %d: %s\n",__LINE__,#x);std::exit(1);}}while(0)
int main(){
    Blob world,manager,user,actor,table,controller,control,holder,slot,package,state,wrapper,name,graph,link,input,native;
    A worldcell=world.addr();base=A(&worldcell)-0x6c29760;
    world.set(0x30,manager.addr());manager.set(0x58,user.addr());user.set(0xd8,actor.addr());actor.set(0x68,table.addr());
    table.set(0x40,controller.addr());controller.set(0xe8,control.addr());control.set(0x88,holder.addr());
    holder.set(0,base+0x54a35d8);holder.set(8,actor.addr());holder.set(0x88,slot.addr());
    slot.set(0,package.addr());slot.set(0x18,state.addr());state.set(0x10,package.addr());state.set(0x18,graph.addr());
    package.set(0x18,wrapper.addr());wrapper.set(0,name.addr());
    std::strcpy(reinterpret_cast<char*>(name.bytes),"upperaction/1_pc/1_phm/basic_upper");
    unsigned char direct[764*0x34]{};auto* record=direct+132*0x34;
    unsigned target=0xd0bb6cbf;std::memcpy(record+0x14,&target,4);
    std::uint16_t condition=644;std::memcpy(record+0x24,&condition,2);record[0x2a]=12;
    package.set(0x138,A(direct));package.set(0x130,unsigned(764));
    graph.set(0x18,unsigned(0x12345678));link.set(0,A(record));link.set(8,input.addr());link.set(0x18,package.addr());
    native.set(0x70,holder.addr());native.set(0x80,static_cast<unsigned char>(0));
    input.set(0x19,static_cast<unsigned char>(8));input.set(0xc,std::uint16_t(132));
    unsigned result{};
    alert::BridgeFrame f{};std::memset(&f,0x5a,sizeof(f));
    f.rbp=native.addr();f.r13=link.addr();f.rdi=A(&result);
    const auto original=f;expiry.store(GetTickCount64()+300000);mode.store(1);
    before(&f);CHECK(used==1&&samples[0].row.ref==132&&samples[0].row.condition==644&&samples[0].row.result==0);
    CHECK(samples[0].hits==1&&!std::memcmp(&f,&original,sizeof(f))&&result==0);
    before(&f);CHECK(used==1&&samples[0].hits==2);
    result=7;before(&f);CHECK(used==2&&samples[1].row.result==7&&result==7);
    auto reject=[&]{unsigned long long sum{};for(unsigned i=0;i<used;++i)sum+=samples[i].hits;before(&f);unsigned long long after{};for(unsigned i=0;i<used;++i)after+=samples[i].hits;CHECK(sum==after&&!std::memcmp(&f,&original,sizeof(f))&&result==7);};
    mode.store(0);reject();mode.store(2);reject();mode.store(1);
    expiry.store(0);reject();expiry.store(GetTickCount64()+300000);
    native.set(0x80,static_cast<unsigned char>(1));reject();native.set(0x80,static_cast<unsigned char>(0));
    native.set(0x70,A(1));reject();native.set(0x70,holder.addr());
    link.set(0x18,A(1));reject();link.set(0x18,package.addr());
    link.set(0,A(record+1));reject();link.set(0,A(direct+sizeof(direct)));reject();link.set(0,A(record));
    package.set(0x130,unsigned(0));reject();package.set(0x130,unsigned(764));
    target=0x98765432;std::memcpy(record+0x14,&target,4);reject();
    graph.set(0x18,unsigned(0xd0bb6cbf));before(&f);CHECK(used==3&&samples[2].row.source==0xd0bb6cbf);
    CHECK(!std::memcmp(&f,&original,sizeof(f))&&result==7);
    Blob imported,import_wrapper,import_name;
    imported.set(0x18,import_wrapper.addr());import_wrapper.set(0,import_name.addr());
    std::strcpy(reinterpret_cast<char*>(import_name.bytes),"loweraction/1_pc/1_phm/common_lower_branchset");
    imported.set(0x138,A(direct));imported.set(0x130,unsigned(764));link.set(0x18,imported.addr());
    before(&f);CHECK(used==4&&std::strcmp(samples[3].row.package_name,"loweraction/1_pc/1_phm/common_lower_branchset")==0);
    holder.set(0x90,slot.addr());native.set(0x80,static_cast<unsigned char>(1));
    std::strcpy(reinterpret_cast<char*>(name.bytes),"loweraction/1_pc/1_phm/basic_lower");
    before(&f);CHECK(used==5&&samples[4].row.channel==1);
    CHECK(!std::memcmp(&f,&original,sizeof(f))&&result==7);
    std::puts("Link probe read-only, identity, record bounds, scope and lifetime checks passed");
}
