#include "sheathed_alert.cpp"
#include <cstdlib>
#include <vector>
struct Blob{alignas(16) unsigned char bytes[0x300]{};A addr(){return A(bytes);}template<class T>void set(unsigned off,T v){std::memcpy(bytes+off,&v,sizeof(v));}};
#define CHECK(x) do{if(!(x)){std::fprintf(stderr,"Failed line %d: %s\n",__LINE__,#x);std::exit(1);}}while(0)
A expected_args[7]{};unsigned cache_calls{};bool native_cache{};
__attribute__((noinline,optnone)) A cache_fixture(A a,A b,A c,A d,A e,A f,A g){
 A args[]={a,b,c,d,e,f,g};CHECK(!std::memcmp(args,expected_args,sizeof(args)));++cache_calls;
 native_cache=false;SetLastError(1234);return 0x123456789abcde00;
}

int main(){
    Blob world,manager,user,actor,table,controller,control,holder,slot[2],package[4],state[2],wrapper[4],name[4];
    std::vector<unsigned char> words[4];std::vector<std::uint16_t> indices[4];
    A worldcell=world.addr();base=A(&worldcell)-0x6d69190;
    world.set(0x30,manager.addr());manager.set(0x58,user.addr());user.set(0xd8,actor.addr());actor.set(0x68,table.addr());
    table.set(0x40,controller.addr());controller.set(0xe8,control.addr());control.set(0x88,holder.addr());
    holder.set(0,base+0x55b5460);holder.set(8,actor.addr());
    for(unsigned i=0;i<4;++i){const auto& p=alert::packages[i];
        package[i].set(0x18,wrapper[i].addr());wrapper[i].set(0,name[i].addr());std::strcpy(reinterpret_cast<char*>(name[i].bytes),p.name);
        words[i].resize(p.word_bytes);indices[i].resize(p.index_count);
        package[i].set(0x110,A(words[i].data()));package[i].set(0x118,p.word_bytes);
        package[i].set(0x120,p.index_count);package[i].set(0x128,A(indices[i].data()));
    }
    A imports[2]={package[2].addr(),package[3].addr()};
    for(unsigned i=0;i<2;++i){holder.set(0x88+i*8,slot[i].addr());slot[i].set(0,package[i].addr());slot[i].set(0x18,state[i].addr());state[i].set(0x10,package[i].addr());
        package[i].set(0x218,A(&imports[i]));package[i].set(0x2a3,static_cast<unsigned char>(1));}
    for(const auto& e:alert::expressions)for(unsigned i=0;i<e.guard_count;++i){const auto& g=e.guards[i];indices[e.package][g.index]=g.offset/4;std::memcpy(words[e.package].data()+g.offset,g.bytes,g.size);}
    struct Span{unsigned start,count;A data,strings;} span{};unsigned cursor{};unsigned char channel{};
    struct Storage{alert::BridgeFrame frame;unsigned char extra[256]{};} storage{};auto& f=storage.frame;
    std::memset(&f,0x5a,sizeof(f));f.rdi=0xef;f.r13=holder.addr();f.rsi=A(&span);f.rbx=A(&cursor);
    A metadata=A(&channel);std::memcpy(reinterpret_cast<unsigned char*>(&storage)+offsetof(alert::BridgeFrame,return_address)+0xa0,&metadata,8);
    expiry.store(GetTickCount64()+300000);
    for(const auto& e:alert::expressions){
        channel=static_cast<unsigned char>(alert::packages[e.package].channel);span={e.start,e.count,package[e.package].addr()+0x110,package[e.package].addr()+0x20};cursor=e.leaf_index-e.start;
        f.rax=0x123456789abcde00;auto original=f;mode.store(1);before(&f);CHECK(!std::memcmp(&f,&original,sizeof(f)));
        auto before_changes=blocked.load();mode.store(2);before(&f);CHECK(blocked.load()==before_changes+1&&f.rax==0x123456789abcde01);
        f.rax=original.rax;CHECK(!std::memcmp(&f,&original,sizeof(f)));CHECK(cursor==e.leaf_index-e.start);
        f.rax=0x123456789abcde02;before(&f);CHECK(f.rax==0x123456789abcde02&&blocked.load()==before_changes+1);
        auto deny=[&]{f.rax=0x123456789abcde00;auto previous=blocked.load();before(&f);CHECK(f.rax==0x123456789abcde00&&blocked.load()==previous);};
        mode.store(0);deny();mode.store(2);expiry.store(0);deny();expiry.store(GetTickCount64()+300000);
        ++cursor;deny();--cursor;f.rdi=0xf3;deny();f.rdi=0xef;
        channel^=1;deny();channel^=1;
        const auto& last=e.guards[e.guard_count-1];words[e.package][last.offset]^=1;deny();words[e.package][last.offset]^=1;
        name[0].bytes[0]='x';deny();name[0].bytes[0]='u';
        state[channel].set(0x10,A(0));deny();state[channel].set(0x10,package[channel].addr());
        holder.set(8,A(0));deny();holder.set(8,actor.addr());
        if(e.package>=2){A saved=imports[channel];imports[channel]=package[channel].addr();deny();imports[channel]=saved;}
        ++span.strings;deny();--span.strings;
        span.start+=1;deny();span.start-=1;
    }
    CHECK(blocked.load()==11&&unavailable.load()==11);
    mode.store(0);expiry.store(0);enable_permanent();
    CHECK(mode.load()==2&&expiry.load()==UINT64_MAX);
    CHECK(expiry.load()>GetTickCount64()+300000);
    f.rax=0x123456789abcde00;before(&f);
    CHECK(f.rax==0x123456789abcde01&&blocked.load()==12);
    CHECK(mode.load()==2&&expiry.load()==UINT64_MAX);
    for(unsigned i=0;i<4;++i)CHECK(changed_package[i].load()>0);
    auto installed=safetyhook::InlineHook::create(reinterpret_cast<void*>(&cache_fixture),reinterpret_cast<void*>(&on_evaluate),safetyhook::InlineHook::StartDisabled);CHECK(installed);
    original_evaluate=installed->original<Evaluate>();CHECK(installed->enable());
    expected_args[0]=A(&span);expected_args[1]=holder.addr();expected_args[2]=A(&channel);expected_args[4]=A(&cursor);expected_args[5]=0x12345678;expected_args[6]=0x98765432;
    volatile Evaluate dispatch=&cache_fixture;
    for(unsigned i=0;i<3000;++i){expected_args[3]=i%2; // normal and cached native branches share this return wrapper
      auto value=dispatch(expected_args[0],expected_args[1],expected_args[2],expected_args[3],expected_args[4],expected_args[5],expected_args[6]);
      CHECK(value==0x123456789abcde01&&!native_cache&&GetLastError()==1234);
    }
    CHECK(cache_calls==3000);CHECK(installed->disable());

    std::puts("Production permanent mode and all 11 scoped movement expressions: AL-only substitution, unknown preservation, weapon chart, player, channel, import, byte and lifetime guards passed");
}
