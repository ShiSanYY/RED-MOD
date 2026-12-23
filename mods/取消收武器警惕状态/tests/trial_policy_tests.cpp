#include "alert_trial.cpp"
#include <cstdlib>
struct Blob{alignas(16) unsigned char bytes[0x300]{};A addr(){return A(bytes);}template<class T>void set(unsigned off,T v){std::memcpy(bytes+off,&v,sizeof(v));}};
#define CHECK(x) do{if(!(x)){std::fprintf(stderr,"Failed line %d: %s\n",__LINE__,#x);std::exit(1);}}while(0)
int main(){
    Blob world,manager,user,actor,table,controller,control,holder,slot,package,state,wrapper,name;
    A worldcell=world.addr();base=A(&worldcell)-0x6c29760;
    world.set(0x30,manager.addr());manager.set(0x58,user.addr());user.set(0xd8,actor.addr());actor.set(0x68,table.addr());
    table.set(0x40,controller.addr());controller.set(0xe8,control.addr());control.set(0x88,holder.addr());
    holder.set(0,base+0x54a35d8);holder.set(8,actor.addr());holder.set(0x88,slot.addr());
    slot.set(0,package.addr());slot.set(0x18,state.addr());state.set(0x10,package.addr());
    package.set(0x18,wrapper.addr());wrapper.set(0,name.addr());
    std::strcpy(reinterpret_cast<char*>(name.bytes),"upperaction/1_pc/1_phm/basic_upper");
    unsigned char words[0x2558]{};std::uint16_t indices[0x656]{};
    package.set(0x110,A(words));package.set(0x118,unsigned(0x2558));package.set(0x120,unsigned(0x656));package.set(0x128,A(indices));
    for(const auto& g:alert::enter_guards){indices[g.index]=g.offset/4;std::memcpy(words+g.offset,g.bytes,g.size);}
    for(const auto& g:alert::leave_guards){indices[g.index]=g.offset/4;std::memcpy(words+g.offset,g.bytes,g.size);}
    struct Span{unsigned start,count;A data,strings;} span{752,12,package.addr()+0x110,package.addr()+0x20};
    unsigned char channel{};
    struct TestFrame{alert::BridgeFrame frame;unsigned char extra[256];} storage{};auto& f=storage.frame;
    f.rsi=A(&span);f.r12=holder.addr();
    auto* native=reinterpret_cast<unsigned char*>(&f.return_address);
    A caller=base+0x2273bf0,metadata=A(&channel);
    std::memcpy(native+0x68,&caller,8);std::memcpy(native+0x80,&metadata,8);
    f.rax=0x1122334455667788;alert_original_entry=reinterpret_cast<void*>(A(0xabcdef));expiry.store(GetTickCount64()+300000);
    mode.store(1);before(&f);CHECK(enters.load()==1&&f.rax==0x1122334455667788);
    mode.store(2);before(&f);CHECK(blocked.load()==1&&f.rax==0x1122334455667701);
    auto deny=[&]{f.rax=0x1122334455667788;before(&f);CHECK(f.rax==0x1122334455667788);};
    channel=1;deny();channel=0;
    caller++;std::memcpy(native+0x68,&caller,8);deny();caller--;std::memcpy(native+0x68,&caller,8);
    f.r12++;deny();f.r12--;
    span.data++;deny();span.data--;
    words[alert::enter_guards[0].offset]^=1;deny();words[alert::enter_guards[0].offset]^=1;
    name.bytes[0]='x';deny();name.bytes[0]='u';
    state.set(0x10,A(0));deny();state.set(0x10,package.addr());
    holder.set(8,A(0));deny();holder.set(8,actor.addr());
    span.start=1204;span.count=11;before(&f);CHECK(exited.load()==1&&(f.rax&255)==0);
    expiry.store(0);deny();expiry.store(GetTickCount64()+300000);mode.store(0);deny();
    CHECK(blocked.load()==1&&exited.load()==1);
    std::puts("Trial identity, expression, channel, recursion, mode and expiry guards passed");
}
