#pragma once
#include "gesture_resolver.hpp"
#include "lantern_memory.hpp"
namespace lantern {
using meditation::native::Request98;
inline bool ordinary_body(std::string_view s) {
    return s.starts_with("character/motion/1_pc/1_phm/cd_phm_basic_00_00_nor_move_")
        ||s.starts_with("character/motion/1_pc/1_phm/cd_phm_basic_01_00_nor_move_")
        ||s.starts_with("character/motion/1_pc/1_phm/cd_kliff_basic_00_00_nor_std_idle_")
        ||s==meditation::native::idle_path
        ||s=="character/motion/1_pc/1_phm/cd_phm_basic_00_00_normal_stand_turn_90_l_001.paa"
        ||s=="character/motion/1_pc/1_phm/01_npc/cd_phm_adult_00_00_nor_move_walk_s_ing_00.paa";
}
// Read-only adaptation of the verified player chain and animation-clock reader.
// Every read is fresh; borrowed handles survive only within this native call.
template<class M> class BodyFollow {
    M& m;Address base;
    template<class T>T get(Address at){T x{};if(!m.read(at,&x,sizeof(x)))throw 1;return x;}
    Address ptr(Address at){auto x=get<Address>(at);if(x<0x10000||x>=0x800000000000ULL)throw 1;return x;}
    void require(bool b){if(!b)throw 1;}
    std::string_view text(Address wrapper,std::array<char,240>& buf){
        auto n=get<std::uint32_t>(wrapper+8);require(n>0&&n<buf.size());
        require(m.read(ptr(wrapper),buf.data(),n+1)&&buf[n]==0);
        auto s=std::string_view(buf.data(),n);
        require(meditation::native::name_hash(s)==get<std::uint32_t>(wrapper+12));return s;
    }
public:
    BodyFollow(M& memory,Address image):m(memory),base(image){}
    void scope(Address player,bool entering=false){
        auto world=ptr(base+0x6c2d9f0),user=ptr(ptr(world+0x30)+0x58),actor=ptr(user+0xd8);
        require(ptr(actor)==base+0x54778f8);
        auto ctrl=ptr(ptr(actor+0x68)+0x40);require(ptr(ctrl+8)==actor);
        auto state=ptr(ptr(ptr(ctrl+0x130))+8);
        auto ref=ptr(state+0x50),sub=ptr(ref+8);require(get<std::uint8_t>(sub+0x15)==0);
        require(ptr(sub-0x28+0x200)==player&&get<std::uint8_t>(player+0x15)==0);
        auto holder=ptr(ptr(ctrl+0xe8)+0x88);require(ptr(holder+8)==actor);
        auto slot=ptr(holder+0x88),package=ptr(slot);require(ptr(package)==base+0x57eeeb8);
        std::array<char,240> buf{};require(text(ptr(package+0x18),buf)=="upperaction/1_pc/1_phm/basic_upper");
        if(entering){require(ptr(user+0xd8)==actor);return;}
        auto node=ptr(slot+0x18),table=ptr(package+0x238);require(ptr(node+0x10)==package);
        bool matched=false;for(unsigned i=4;i<=7;++i)matched|=ptr(table+i*8)==node;
        require(matched&&ptr(user+0xd8)==actor);
    }
    Request98 current(Address player,unsigned channel){
        require(channel<=1);
        auto indirect=ptr(player+0x1c8),holder=ptr(indirect+channel*0x20+8),clock=ptr(holder+0x38);
        for(unsigned i=0;i<4;++i){
            const auto vt=ptr(clock);
            if(vt==base+0x5a49ef0){auto r=get<Request98>(clock+0x50);require(r.channel==int(channel)&&r.record_id!=0xffffffffu);return r;}
            require(vt==base+0x5a49de0);clock=ptr(clock+0x98);
        }
        throw 1;
    }
    bool binding(const Request98& r,bool body){
        require(r.clip.name_space&&r.clip.resource&&!r.reference70);
        if(r.reference80){
            // Native movement requests legitimately retain this reference.
            // Verified from failed 0.1.2 samples: exact interface and live count.
            // OwnedRequestCopy and native assignment manage graph lifetime.
            const auto ref=Address(r.reference80);
            require(ptr(ref)==base+0x5a523e0&&get<std::uint8_t>(ref+0x15)==0
                &&get<std::uint32_t>(ref+0x10)>0);
        }
        const auto resource=Address(r.clip.resource);require(ptr(resource)==base+0x5a49c88);
        require(get<std::uint8_t>(resource+0x15)==0&&get<std::uint32_t>(resource+0x10)>0);
        std::array<char,240> buf{},ns{};
        auto path=text(ptr(resource+0x18),buf);require(meditation::native::name_hash(path)==r.clip.name_key);
        auto space=text(Address(r.clip.name_space),ns);
        require(space=="loweraction/1_pc/1_phm/basic_lower"||space=="upperaction/1_pc/1_phm/basic_upper");
        require(body?ordinary_body(path):(ordinary_body(path)||meditation::native::empty_hand_path(path)));
        require(std::isfinite(r.rate)&&r.rate>=0&&r.rate<=10&&std::isfinite(r.start)&&std::isfinite(r.end)
            &&std::isfinite(r.current)&&std::isfinite(r.previous));
        return true;
    }
    std::uint32_t mask(const Request98& body){
        std::uint32_t key{};std::memcpy(&key,body.parameters48+0x18,4);
        std::array<char,64> label{};require(lantern::name(m,base,key,label));
        if(std::string_view(label.data())=="DefaultMask_System")return key;
        // Verified 2850 built-in pair. Never rely on adjacency without checking
        // the complete second name: ordinary shared idle uses None on channel 1.
        require(std::string_view(label.data())=="NoneMask_System"&&key<0x2ffff);
        label={};require(lantern::name(m,base,key+1,label));
        require(std::string_view(label.data())=="DefaultMask_System");return key+1;
    }
};
inline void follow_body(Request98& out,const Request98& body,std::uint32_t mask,
    const meditation::native::RequestApi& api){
    api.assign_name(&out.clip.name_space,&body.clip.name_space);
    api.assign_reference(&out.clip.resource,&body.clip.resource);
    out.clip.name_key=body.clip.name_key;
    out.rate=body.rate;out.start=body.start;out.end=body.end;out.current=body.current;out.previous=body.previous;
    std::memcpy(out.flags40,body.flags40,sizeof(out.flags40));
    std::memcpy(out.parameters48+0x18,&mask,4);
    // 2DAE20F..2DAE33F also consumes the reference80 resource/node graph.
    // Live 0.1.3 had a null upper graph while lower locomotion had 4/17 clips.
    // Follow that complete graph as well as its top-level clip; visual result
    // remains unverified until this candidate runs in the game.
    // Assign through the verified native ref API, including the null-body case.
    api.assign_reference(&out.reference80,&body.reference80);
    out.flag88=body.flag88;
    // Upper channel, action owner and record ID stay intact. Both graphs keep
    // correct native ownership; the caller's original request is never edited.
}
}
