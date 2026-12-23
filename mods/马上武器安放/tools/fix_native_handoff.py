from pathlib import Path
m=Path('mods/马上武器安放')
p=m/'src/mount_policy.hpp';s=p.read_text('utf8');s=s.replace('if(!api.matches(model,written))return false; // someone else owns the changed state','''if(!api.matches(model,written)){
            // Only the exact native back-to-hand reset can release our remaining flags.
            if(!api.hand_off(model))return false;
            active=false;return true;
        }''');p.write_text(s,encoding='utf8')
p=m/'src/native_api.hpp';s=p.read_text('utf8');needle='    bool inherit(const Model& m,std::array<std::uint8_t,3> flags){';method='''    bool hand_off(const Model& model){
        Memory memory;View<Memory> view{memory,base};
        if(model.pose!=Pose::back||model.inherit!=std::array<std::uint8_t,3>{1,1,1}||!view.alive(model))return false;
        std::array<char,240> label{},socket{},pivot{};std::array<std::uint32_t,2> keys{};
        std::array<std::uint8_t,3> flags{};Transform local{};
        if(!view.name(model.key,label)||std::string_view(label.data())!="CD_TwoHandWeapon_Sword"
           ||!view.read(model.entity+0x258,keys)||!view.name(keys[0],socket)||!view.name(keys[1],pivot)
           ||pose(socket.data(),pivot.data())!=Pose::hand||!view.read(model.entity+0x1cc,local)
           ||std::memcmp(&local,&View<Memory>::TransformIdentity,44)!=0
           ||!view.read(model.entity+0x1a0,flags)
           ||(flags!=std::array<std::uint8_t,3>{0,0,1}&&flags!=model.inherit))return false;
        if(flags==model.inherit)return true;
        // The native draw reset already supplied the hand-local identity. Keep it.
        SIZE_T done{};
        return WriteProcessMemory(GetCurrentProcess(),reinterpret_cast<void*>(model.entity+0x1a0),model.inherit.data(),3,&done)
            &&done==3&&view.read(model.entity+0x1a0,flags)&&flags==model.inherit;
    }
''';assert needle in s;s=s.replace(needle,method+needle);p.write_text(s,encoding='utf8')
p=m/'tests/policy_tests.cpp';s=p.read_text('utf8').replace('bool alive=true;','bool alive=true;bool hand=false;');s=s.replace('    bool matches(','''    bool hand_off(const Model& m){auto& o=objects.at(m.entity);
        if(!o.hand||!same_pose(o.local,Transform{})||o.inherit!=std::array<std::uint8_t,3>{0,0,1})return false;
        o.inherit=m.inherit;++mutations;return true;}
    bool matches(''');s=s.replace('    std::cout<<', '''    // Reproduce native draw reset between our post and next pre callback.
    Mock hand_api;auto hs=fixture();for(auto& m:hs.models)hand_api.objects[m.entity]={};Session hand_session;
    assert(hand_session.apply(hand_api,hs,cfg));auto& ho=hand_api.objects[1000];ho.local={};ho.inherit={0,0,1};ho.hand=true;
    assert(hand_session.restore(hand_api));assert((ho.inherit==std::array<unsigned char,3>{1,1,1}));
    hs.models[0].pose=Pose::hand;assert(hand_session.apply(hand_api,hs,cfg));
    assert(!hand_session.leases[0].active&&hand_session.leases[1].active);assert(hand_session.restore(hand_api));
    std::cout<<''');p.write_text(s,encoding='utf8')
