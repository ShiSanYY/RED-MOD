#include "native_clip_resolver.hpp"
#include <algorithm>
#include <iostream>
#include <map>
#include <vector>
using namespace meditation::native;
namespace {
void require(bool ok) { if(!ok) throw std::runtime_error("resolver assertion failed"); }
struct Memory {
    std::map<Address,std::vector<std::uint8_t>> regions;
    Address next=0x300000000, fail=0, change=0; unsigned changed_reads=0;
    std::size_t bytes=0;
    Address alloc(std::size_t n=512) { auto p=next; next+=0x1000; regions[p].resize(n); return p; }
    void put(Address p, const void* in, std::size_t n) {
        auto it=regions.upper_bound(p); require(it!=regions.begin()); --it;
        require(p+n<=it->first+it->second.size()); std::memcpy(it->second.data()+p-it->first,in,n);
    }
    template<class T> void set(Address p,T value) { put(p,&value,sizeof value); }
    bool read(Address p,void* out,std::size_t n) {
        bytes+=n; if(p==fail || bytes>65536 || n>512) return false;
        auto it=regions.upper_bound(p); if(it==regions.begin()) return false; --it;
        if(p+n>it->first+it->second.size()) return false;
        std::memcpy(out,it->second.data()+p-it->first,n);
        if(p==change && ++changed_reads==2) { Address other=0x777777770; std::memcpy(out,&other,n); }
        return true;
    }
    Address name(std::string_view text) {
        auto wrapper=alloc(),chars=alloc(); put(chars,text.data(),text.size());
        set(wrapper,chars); set(wrapper+8,std::uint32_t(text.size())); set(wrapper+12,name_hash(text)); return wrapper;
    }
};
struct Fixture {
    static constexpr Address base=0x140000000;
    Memory m;
    Address world, actor, controller, pool, collection, complete, source_ref, source_name, resources, holder;
    Address receiver=0, dance=0, charts[2]{}, packages[2]{}, namespaces[2]{};
    Address target[3]{};
    Request98 source;
    Fixture() {
        m.regions[base+0x6c2d9f0].resize(8);
        world=m.alloc(); auto manager=m.alloc(),user=m.alloc(); actor=m.alloc();
        auto table=m.alloc(); controller=m.alloc(); auto member=m.alloc(),owner=m.alloc(),state=m.alloc();
        auto ref=m.alloc(); complete=m.alloc(1024); auto player=m.alloc(1024);
        auto control=m.alloc(),holder_member=m.alloc(),holder_owner=m.alloc(); holder=m.alloc();
        pool=m.alloc(); auto collections=m.alloc(); collection=m.alloc(); resources=m.alloc();
        m.set(base+0x6c2d9f0,world); m.set(world+0x30,manager); m.set(manager+0x58,user); m.set(user+0xd8,actor);
        m.set(actor+0x68,table); m.set(table+0x40,controller); m.set(controller+0x130,member);
        m.set(member,owner); m.set(owner+8,state); m.set(state+0x50,ref); m.set(ref+8,complete+0x28);
        m.set(complete+0x200,player); m.set(controller+0xe8,control); m.set(control+0x88,holder);
        m.set(holder+0x130,holder_member); m.set(holder_member,holder_owner); m.set(holder_owner+8,state);
        m.set(state+0x98,pool); m.set(pool+0x30,collections); m.set(pool+0x38,1u); m.set(collections,collection);
        m.set(collection,base+0x5a26c50); m.set(collection+0x10,1u);
        m.set(collection+0x28,m.name("upperaction/1_pc/1_phm/basic_upper"));
        m.set(collection+0x38,resources); m.set(collection+0x40,3u);
        type(user,1,".?AVClientUserActor@pa@@"); type(actor,2,".?AVClientChildOnlyInGameActor@pa@@");
        type(controller,3,".?AVClientCharacterControlActorComponent@pa@@");
        std::vector<std::pair<std::uint32_t,Address>> sorted;
        for(int i=0;i<3;++i) { auto spec=clip_spec(TrialClip(i+1)); target[i]=resource(spec.path); sorted.push_back({spec.key,target[i]}); }
        std::sort(sorted.begin(),sorted.end());
        for(std::size_t i=0;i<sorted.size();++i) m.set(resources+i*8,sorted[i].second);
        source_ref=resource("character/motion/1_pc/1_phm/cd_phm_basic_00_00_nor_std_idle_00.paa");
        source.channel=0; source.clip={reinterpret_cast<void*>(m.name("upperaction/1_pc/1_phm/basic_upper")),0x687aaa19,0,reinterpret_cast<void*>(source_ref)};
        m.read(source_ref+0x18,&source_name,8);
    }
    void type(Address p,unsigned slot,const char* name) {
        const Address storage=base+0x100000+slot*0x1000,vt=storage+8,loc=storage+0x80,descr=storage+0x100;
        m.regions[storage].resize(512); m.set(p,vt); m.set(vt-8,loc); m.set(loc,1u);
        m.set(loc+12,std::uint32_t(descr-base)); m.set(loc+20,std::uint32_t(loc-base)); m.put(descr+16,name,std::strlen(name)+1);
    }
    Address resource(std::string_view name) {
        const auto p=m.alloc(); m.set(p,base+0x5a49c88); m.set(p+0x10,1u); m.set(p+0x18,m.name(name)); m.set(p+0x8c,3.5f); return p;
    }
    void prepare_dance(unsigned variant=3) {
        receiver=m.alloc(); m.set(holder+0x110,receiver);
        dance=resource(meditation::dance_pairs[variant].body);
        m.set(dance+0x8c,9.266667366f); m.set(receiver+0xd8,dance);
        for(unsigned channel=0;channel<2;++channel) {
            charts[channel]=m.alloc(); packages[channel]=m.alloc(1024);
            namespaces[channel]=m.name("SeqBodyAnimationActionChartPackage");
            m.set(controller+0x70+channel*8,charts[channel]);
            m.set(charts[channel]+0x48,packages[channel]);
            m.set(packages[channel]+0x18,namespaces[channel]);
            type(charts[channel],4+channel*2,".?AVActionChartPackageSet@pa@@");
            type(packages[channel],5+channel*2,".?AVActionChartPackage_BaseData@pa@@");
        }
        // Demonstrate that a retained sequence clip works without searching
        // ordinary collections (where the real dance was not found).
        m.set(pool+0x38,0u);
    }
    auto resolve(TrialClip clip=TrialClip::SitDown) { return ClipResolver(m,base).resolve(complete,source,clip); }
};
}
int main() {
    try {
        for(unsigned i=1;i<=3;++i) {
            Fixture f; auto r=f.resolve(TrialClip(i));
            require(r.actor==f.actor && r.world==f.world && r.complete==f.complete && r.keep_alive_reference==f.collection);
            require(Address(r.clip.resource)==f.target[i-1] && r.clip.name_key==clip_spec(TrialClip(i)).key);
        }
        for(int mode=0;mode<12;++mode) {
            Fixture f;
            if(mode==0) f.complete+=8; // foreign owner / invalid player chain
            if(mode==1) f.source.clip.name_key=123; // full source/request mismatch
            if(mode==2) f.m.set(f.target[0]+0x15,std::uint8_t(1));
            if(mode==3) f.m.set(f.target[0]+0x8c,11.f);
            if(mode==4) f.m.set(f.pool+0x38,5000u);
            if(mode==5) f.m.set(f.collection+0x40,0u);
            if(mode==6) f.m.set(f.target[0],Fixture::base+0x1234);
            if(mode==7) f.m.set(f.source_name+12,0xffffffffu);
            if(mode==8) f.m.set(f.target[0]+0x10,0u);
            if(mode==9) f.m.change=Fixture::base+0x6c2d9f0;
            if(mode==10) f.m.fail=f.controller+0xe8;
            if(mode==11) f.m.set(f.collection+0x28,f.m.name("upperaction/1_pc/1_phm/wrong_chart"));
            bool rejected=false; try { (void)f.resolve(); } catch(const ResolveFailure&) { rejected=true; }
            require(rejected);
        }
        for(unsigned variant=0;variant<5;++variant) for(unsigned channel=0;channel<2;++channel) {
            Fixture f; f.prepare_dance(variant); f.source.channel=std::int8_t(channel);
            auto r=f.resolve(TrialClip(10+variant));
            require(r.keep_alive_reference==f.dance && Address(r.clip.resource)==f.dance);
            require(Address(r.clip.name_space)==f.namespaces[channel]);
            require(r.clip.name_key==name_hash(meditation::dance_pairs[variant].body));
        }
        for(unsigned mode=0;mode<15;++mode) {
            Fixture f; f.prepare_dance();
            if(mode==0) f.m.set(f.receiver+0xd8,Address(0));
            if(mode==1) f.m.set(f.dance+0x15,std::uint8_t(1));
            if(mode==2) f.m.set(f.dance,Fixture::base+0x5a26c50);
            if(mode==3) f.m.set(f.dance+0x18,f.m.name(meditation::dance_pairs[1].body));
            if(mode==4) f.m.set(f.packages[0]+0x18,f.m.name("wrong_namespace"));
            if(mode==5) f.m.set(f.packages[0]+0x2a6,std::uint8_t(1));
            if(mode==6) f.type(f.charts[0],4,".?AVWrongChart@pa@@");
            if(mode==7) f.type(f.packages[0],5,".?AVWrongPackage@pa@@");
            if(mode==8) f.m.change=f.receiver+0xd8;
            if(mode==9) f.complete+=8;
            if(mode==10) f.source.channel=2;
            if(mode==11) f.m.set(f.dance+0x8c,std::numeric_limits<float>::quiet_NaN());
            if(mode==12) f.m.set(f.dance+0x10,0u);
            if(mode==13) f.m.set(f.packages[0]+0x2a7,std::uint8_t(1));
            if(mode==14) f.source.clip.name_key=123;
            bool rejected=false;
            try { (void)f.resolve(TrialClip::Dance03); } catch(const ResolveFailure&) { rejected=true; }
            require(rejected);
        }
        require(!valid_trial_choice(0) && !valid_trial_choice(4) && !valid_trial_choice(15));
        std::cout << "40/40 resolver scenarios passed (synthetic memory only); invalid commands refused.\n";
    } catch(const std::exception& e) { std::cerr << e.what() << '\n'; return 1; }
    catch(const ResolveFailure&) { std::cerr << "unexpected resolver rejection\n"; return 1; }
}
