#include "mount_memory.hpp"
#include <fstream>
#include <map>
#include <iostream>
#undef NDEBUG
#include <cassert>
struct Trace {
    std::map<mounted::Address,unsigned char> data;
    bool read(mounted::Address a,void* out,std::size_t n){auto* p=static_cast<unsigned char*>(out);
        for(std::size_t i=0;i<n;++i){auto x=data.find(a+i);if(x==data.end())return false;p[i]=x->second;}return true;}
    template<class T>void put(mounted::Address a,const T& v){auto* p=reinterpret_cast<const unsigned char*>(&v);for(unsigned i=0;i<sizeof(T);++i)data[a+i]=p[i];}
};
int main(int argc,char** argv){
    assert(argc==3);auto base=std::strtoull(argv[1],nullptr,16);std::ifstream file(argv[2],std::ios::binary);assert(file);Trace m;
    while(file.peek()!=EOF){mounted::Address a{};std::uint32_t n{};file.read(reinterpret_cast<char*>(&a),8);file.read(reinterpret_cast<char*>(&n),4);assert(n&&n<=512);
        for(unsigned i=0;i<n;++i){char c{};file.get(c);assert(file);m.data[a+i]=static_cast<unsigned char>(c);}}
    mounted::Snapshot s;assert((mounted::View<Trace>{m,base}.snapshot(s)));
    auto reject=[&](auto change){auto copy=m;change(copy);mounted::Snapshot x;assert((!mounted::View<Trace>{copy,base}.snapshot(x)));};
    reject([&](auto& x){x.put(s.horse+0x60,std::uint32_t(s.horse_id^0x100000));});
    reject([&](auto& x){x.put(s.horse_root+0x80,mounted::Address(0x100000));});
    reject([&](auto& x){x.put(s.models[0].reference+8,mounted::Address(0));});
    reject([&](auto& x){x.put(s.models[1].entity+0x1a0,std::array<unsigned char,3>{0,0,0});});
    reject([&](auto& x){x.data.erase(s.player+0x68);});
    if(s.horse_needs_world){
        assert(s.horse_hierarchy.count>=2);
        assert((mounted::View<Trace>{m,base}.same_horse_chain(s.horse_hierarchy)));
    }else{mounted::Transform target;assert(mounted::placement(s.horse_pose,{},target));}
    std::cout<<"PASS actual mounted memory replay plus stale horse/reference, foreign parent, inherited override and torn-read refusal; parented="<<s.horse_needs_world<<" (world getter tested separately)\n";
}
