#pragma once
#include <array>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <string_view>

namespace meditation::equipment {
using Address=std::uintptr_t;
inline constexpr std::array<std::string_view,5> names={
    "CD_MainWeapon_Sword_R","CD_MainWeapon_Sword_IN_R","CD_TwoHandWeapon_Sword",
    "CD_TwoHandWeapon_Sword_IN","CD_MainWeapon_Shield_L"};
struct Transform {
    std::array<float,3> scale{1,1,1};
    std::array<float,4> rotation{0,0,0,1};
    std::array<float,3> position{};
    std::array<std::int16_t,2> tile{};
};
static_assert(sizeof(Transform)==44);
struct Model {
    Address record{},reference{},component{},entity_reference{},entity{},parent_reference{},parent{},parameters{},render{},render_state{};
    std::uint32_t key{},mask{},render_flags{};
    std::uint8_t enabled{1};
    float opacity{1.f};
    std::uint64_t scene_id{};
    std::array<std::uint32_t,2> sockets{};
    std::array<std::uint8_t,3> inherit{};
    Transform original{};
    std::array<float,6> bounds{};
};
struct Snapshot {
    Address actor{},control{},state{},map{},root{};
    std::array<Model,5> models{};
};
inline bool finite(const Transform& t){
    for(float f:t.scale)if(!std::isfinite(f)||f<.001f||f>100.f)return false;
    for(float f:t.position)if(!std::isfinite(f)||std::abs(f)>100000.f)return false;
    float norm{};for(float f:t.rotation){if(!std::isfinite(f))return false;norm+=f*f;}
    return std::abs(norm-1.f)<.02f;
}
inline bool same_world_pose(const Transform& a,const Transform& b){
    if(!finite(a)||!finite(b))return false;
    for(unsigned i=0;i<3;++i){
        const double ax=a.position[i]+(i==1?0.:1000.*a.tile[i==0?0:1]);
        const double bx=b.position[i]+(i==1?0.:1000.*b.tile[i==0?0:1]);
        if(std::abs(ax-bx)>.002||std::abs(a.scale[i]-b.scale[i])>.00001f)return false;
    }
    // Native setters may normalize quaternions; q and -q describe one rotation.
    float same{},opposite{};
    for(unsigned i=0;i<4;++i){same+=std::pow(a.rotation[i]-b.rotation[i],2.f);opposite+=std::pow(a.rotation[i]+b.rotation[i],2.f);}
    return std::fmin(same,opposite)<.00000001f;
}
inline bool active_pose(std::uint32_t upper,std::uint32_t lower){
    const auto sitting=[](std::uint32_t key){return key==0x377b9c4d||key==0x5423917c;};
    return sitting(upper)&&sitting(lower);
}
inline bool keep_handoff(bool active,bool transition,std::uint64_t now,std::uint64_t boundary){
    // Only an existing placement may bridge the native input installation gap.
    // The caller checks ownership, direction and cancellation first.
    return active&&transition&&boundary&&now>=boundary&&now-boundary<=150;
}
inline bool socket_compatible(const Model& model,const std::array<std::uint32_t,2>& now){
    if(now==model.sockets)return true;
    const Transform identity{};
    // Native sheathing may select another socket during SitDown. An original
    // identity offset can safely be restored onto that current native socket;
    // never write the old socket back or transfer a non-identity offset.
    return std::memcmp(&model.original,&identity,44)==0;
}
template<class Memory> bool read(Memory& m,Address base,Address expected_actor,Snapshot& out,bool sheathed=false){
    Snapshot s{};Address world{},actors{},user{},table{},equip{},member{},owner{},sub{},rows{},pool{},strings{},again{};
    std::uint32_t count{},name_limit{};
    auto p=[&](Address a,Address& v){return m.read(a,&v,8)&&v>=0x10000&&v<0x800000000000ULL;};
    auto vt=[&](Address a,Address v){Address x{};return p(a,x)&&x==base+v;};
    auto weak=[&](Address ref,Address& object){Address v{};std::uint8_t dead{};
        if(!p(ref+8,v)||!m.read(v+0x15,&dead,1)||dead)return false;object=v-0x28;return true;};
    if(!p(base+0x6d69190,world)||!p(world+0x30,actors)||!p(actors+0x58,user)||!p(user+0xd8,s.actor)
        ||s.actor!=expected_actor||!p(s.actor+0x68,table)||!p(table+0x38,equip)||!vt(equip,0x55bcc38)
        ||!p(equip+8,again)||again!=s.actor||!p(table+0x40,s.control)||!p(s.control+8,again)||again!=s.actor
        ||!p(s.control+0x130,member)||!p(member,owner)||!p(owner+8,sub))return false;
    s.state=sub-0x28;
    if(!vt(s.state,0x5b409a0)||!p(s.state+0xa0,s.map)||!p(s.map+0x58,rows)
        ||!m.read(s.map+0x60,&count,4)||!count||count>64
        ||!p(s.state+0x60,again)||!weak(again,s.root)||!vt(s.root,0x557e120)
        ||!p(base+0x6c8cce8,pool)||!m.read(pool+0x54,&name_limit,4)||!name_limit||name_limit>0x30000
        ||!p(pool+0x58,strings))return false;
    for(std::uint32_t i=0;i<count;++i){
        struct Row{std::uint32_t key,pad;Address value;} row{};
        if(!m.read(rows+i*16,&row,16)||row.key>=name_limit)return false;
        std::array<std::uint8_t,16> name_row{};Address chars{};std::uint16_t length{};
        if(!m.read(strings+row.key*16,name_row.data(),16))return false;
        std::memcpy(&chars,name_row.data(),8);std::memcpy(&length,name_row.data()+12,2);
        if(!length||length>239)return false;
        std::array<char,240> text{};
        if(!m.read(chars,text.data(),length+1)||text[length])return false;
        unsigned index=names.size();for(unsigned j=0;j<names.size();++j)if(names[j]==std::string_view(text.data(),length))index=j;
        if(index==names.size()||(sheathed&&index==4))continue;
        auto& model=s.models[index];if(model.record)return false;
        model.record=row.value;model.key=row.key;
        Address alternative{},templ{};
        if(!m.read(row.value+0x78,&alternative,8)||alternative
            ||!p(row.value+0x28,model.reference)||!weak(model.reference,model.component)||!vt(model.component,0x5b4c6c0)
            ||!p(model.component+0x60,model.entity_reference)||!weak(model.entity_reference,model.entity)||!vt(model.entity,0x557e120)
            ||!m.read(row.value+0x30,&templ,8)||model.entity+0x28==templ
            ||!p(model.entity+0x80,model.parent_reference)||!weak(model.parent_reference,model.parent)||model.parent!=s.root
            ||!p(model.component+0xb8,model.parameters)||!m.read(model.parameters+0x158,&model.mask,4)
            ||!m.read(model.component+0x58,&model.enabled,1)||model.enabled>1
#ifdef SEQUENCE_EQUIPMENT_V9
            ||!m.read(model.component+0xf4,&model.opacity,4)||!std::isfinite(model.opacity)||model.opacity<0.f||model.opacity>1.f
#endif
            ||!p(model.component+0x1c0,model.render)||!p(model.render+0x1b8,model.render_state)
            ||!m.read(model.render_state+0x1f8,&model.render_flags,4)
            ||!m.read(model.entity+0x1cc,&model.original,44)||!finite(model.original)
            ||!m.read(model.entity+0x1a0,model.inherit.data(),3)||model.inherit!=std::array<std::uint8_t,3>{1,1,1}
            ||!m.read(model.entity+0x258,model.sockets.data(),8)||!m.read(model.entity+0xe0,model.bounds.data(),24))return false;
        if(!m.read(model.entity+0x200,&model.scene_id,8))return false;
        for(unsigned axis=0;axis<3;++axis){float lo=model.bounds[axis],hi=model.bounds[axis+3];
            if(!std::isfinite(lo)||!std::isfinite(hi)||lo>hi||hi-lo>10.f)return false;}
        // Recheck ownership, excluding mutable transforms/masks which native updates may refresh.
        if(!p(row.value+0x28,again)||again!=model.reference||!weak(model.reference,again)||again!=model.component
            ||!weak(model.entity_reference,again)||again!=model.entity||!p(model.entity+0x80,again)||again!=model.parent_reference)return false;
    }
    std::uint32_t n{};
    if(!p(user+0xd8,again)||again!=s.actor||!p(s.actor+0x68,again)||again!=table
        ||!p(s.control+0x130,again)||again!=member||!p(owner+8,again)||again!=sub
        ||!p(s.state+0xa0,again)||again!=s.map||!p(s.map+0x58,again)||again!=rows
        ||!m.read(s.map+0x60,&n,4)||n!=count)return false;
    // This first layout requires both bare swords; unsupported weapon categories are untouched.
    if(sheathed){
        if(bool(s.models[2].record)!=bool(s.models[3].record)
            ||(!s.models[0].record&&!s.models[1].record&&!s.models[2].record))return false;
    }else if(!s.models[0].record||!s.models[2].record)return false;
    for(unsigned i=0;i<names.size();++i)for(unsigned j=0;j<i;++j)
        if(s.models[i].entity&&s.models[i].entity==s.models[j].entity)return false;
    out=s;return true;
}
template<class Memory> bool owns(Memory& m,Address base,const Snapshot& s,const Model& model,bool frozen=false){
    Address v{},table{},member{},owner{},rows{};std::uint32_t count{};std::uint64_t id{};
    std::array<std::uint32_t,2> sockets{};std::array<std::uint8_t,3> inherit{};
    auto p=[&](Address a,Address expected){return m.read(a,&v,8)&&v==expected;};
    auto live=[&](Address ref,Address entity){std::uint8_t dead{};return p(ref+8,entity+0x28)&&m.read(entity+0x3d,&dead,1)&&!dead;};
    if(!model.entity||!p(s.control+8,s.actor)||!m.read(s.actor+0x68,&table,8)||!p(table+0x40,s.control)
        ||!m.read(s.control+0x130,&member,8)||!m.read(member,&owner,8)||!p(owner+8,s.state+0x28)
        ||!p(s.state,base+0x5b409a0)||!p(s.state+0xa0,s.map)||!m.read(s.map+0x58,&rows,8)
        ||!m.read(s.map+0x60,&count,4)||count>64)return false;
    bool found=false;
    for(unsigned i=0;i<count;++i){struct Row{std::uint32_t key,pad;Address value;} row{};
        if(!m.read(rows+i*16,&row,16))return false;
        if(row.key==model.key&&row.value==model.record)found=true;}
    return found&&p(model.record+0x28,model.reference)&&live(model.reference,model.component)
        &&p(model.record+0x78,0)&&p(s.state+0x60,model.parent_reference)
        &&p(model.component,base+0x5b4c6c0)&&p(model.component+0x60,model.entity_reference)
        &&live(model.entity_reference,model.entity)&&p(model.entity,base+0x557e120)
        &&m.read(model.entity+0x200,&id,8)&&id==model.scene_id
        &&p(model.entity+0x80,model.parent_reference)&&live(model.parent_reference,model.parent)
        &&p(model.parent,base+0x557e120)&&p(model.component+0xb8,model.parameters)
        &&m.read(model.entity+0x258,sockets.data(),8)&&socket_compatible(model,sockets)
        &&m.read(model.entity+0x1a0,inherit.data(),3)
        &&(inherit==model.inherit||(frozen&&inherit==std::array<std::uint8_t,3>{}))
        &&p(model.component+0x1c0,model.render)&&p(model.render+0x1b8,model.render_state);
}
inline std::array<float,3> rotate(const std::array<float,4>& q,const std::array<float,3>& v){
    const std::array<float,3> t={2*(q[1]*v[2]-q[2]*v[1]),2*(q[2]*v[0]-q[0]*v[2]),2*(q[0]*v[1]-q[1]*v[0])};
    return {v[0]+q[3]*t[0]+q[1]*t[2]-q[2]*t[1],v[1]+q[3]*t[1]+q[2]*t[0]-q[0]*t[2],v[2]+q[3]*t[2]+q[0]*t[1]-q[1]*t[0]};
}
inline std::array<float,4> multiply(const std::array<float,4>& a,const std::array<float,4>& b){
    return {a[3]*b[0]+a[0]*b[3]+a[1]*b[2]-a[2]*b[1],
            a[3]*b[1]-a[0]*b[2]+a[1]*b[3]+a[2]*b[0],
            a[3]*b[2]+a[0]*b[1]-a[1]*b[0]+a[2]*b[3],
            a[3]*b[3]-a[0]*b[0]-a[1]*b[1]-a[2]*b[2]};
}
// Keep the 1.7.4 group anchor; turn the blade's broad-face normal toward
// the player. Fit a separating plane between complete transformed mesh bounds.
inline bool prior_ground_layout(const Snapshot& s,std::array<float,3> feet,float heading,std::array<Transform,5>& out){
    for(float f:feet)if(!std::isfinite(f)||std::abs(f)>100000.f)return false;
    if(!std::isfinite(heading)||!s.models[0].record||!s.models[2].record)return false;
    const float facing=heading+3.14159265358979323846f,sn=std::sin(facing),cs=std::cos(facing);
    const std::array<float,3> center={cs*.72f+sn*.64f,0,-sn*.72f+cs*.64f};
    const float old_depth=(s.models[0].bounds[4]-s.models[0].bounds[1]
        +s.models[2].bounds[4]-s.models[2].bounds[1])/2+.04f;
    const float old_gap=std::hypot(.16f,old_depth);
    if(!std::isfinite(old_gap)||old_gap<.01f)return false;
    const std::array<float,3> axis={(cs*.16f+sn*old_depth)/old_gap,0,(-sn*.16f+cs*old_depth)/old_gap};
    const std::array<float,4> upright={-.70710678f,0,0,.70710678f};
    std::array<std::array<float,3>,2> anchors{};
    std::array<float,2> lo{},hi{};
    for(unsigned j=0;j<2;++j){const unsigned i=j*2;const auto& b=s.models[i].bounds;
        for(unsigned a=0;a<3;++a)if(!std::isfinite(b[a])||!std::isfinite(b[a+3])||b[a]>b[a+3]||b[a+3]-b[a]>10.f)return false;
        const float length=b[5]-b[2];if(length<.05f)return false;
        // Local Y is the broad-face normal; upright maps it to -Z.
        const float yaw_angle=std::atan2(center[0],center[2])+(j==0?-.0698131701f:.1221730476f);
        const std::array<float,4> yaw={0,std::sin(yaw_angle/2),0,std::cos(yaw_angle/2)};
        const float previous_tilt=j==0?.2094395102f:-.1745329252f;
        const auto spacing_rotation=multiply(yaw,multiply({0,0,std::sin(-previous_tilt/2),std::cos(-previous_tilt/2)},upright));
        // Keep 1.7.5 anchors/spacing exactly; only reduce opposite vertical lean.
        const float tilt=j==0?.0698131701f:-.1221730476f;
        out[i].rotation=multiply(yaw,multiply({0,0,std::sin(-tilt/2),std::cos(-tilt/2)},upright));
        const std::array<float,3> anchor={(b[0]+b[3])/2,(b[1]+b[4])/2,b[2]+length*.2f};
        anchors[j]=rotate(out[i].rotation,anchor);lo[j]=1e9f;hi[j]=-1e9f;
        for(unsigned corner=0;corner<8;++corner){std::array<float,3> v{};
            for(unsigned a=0;a<3;++a)v[a]=b[a+(((corner>>a)&1)*3)]-anchor[a];
            v=rotate(spacing_rotation,v);const float projected=v[0]*axis[0]+v[2]*axis[2];
            lo[j]=std::fmin(lo[j],projected);hi[j]=std::fmax(hi[j],projected);}
    }
    // Minimum separation along the original pair axis, with a real 1cm gap.
    // Safety takes precedence over making oversized custom equipment closer.
    const float gap=std::fmax(.06f,hi[0]-lo[1]+.01f);
    if(!std::isfinite(gap)||gap>2.f)return false;
    for(unsigned j=0;j<2;++j){auto& t=out[j*2];const float offset=(j==0?-.5f:.5f)*gap;
        t.position={feet[0]+center[0]+axis[0]*offset-anchors[j][0],feet[1]-anchors[j][1],
                    feet[2]+center[2]+axis[2]*offset-anchors[j][2]};
        for(unsigned a:{0u,2u}){const float cell=std::floor((t.position[a]+500.f)/1000.f);
            t.tile[a==0?0:1]=std::int16_t(cell);t.position[a]-=cell*1000.f;}
        if(!finite(t))return false;
    }
    return true;
}
// User-selected preview: X screen-right, Y up, Z toward the front observer.
// Preserve the old secondary ground anchor and 20% insertion for real meshes.
inline std::array<float,4> preview_rotation(unsigned j){
    constexpr float degree=3.14159265358979323846f/180.f;
    const float lean=(j==0?-9.f:7.f)*degree,pitch=(j==0?-1.5f:-1.f)*degree,yaw=(j==0?-15.f:7.f)*degree;
    return multiply({0,std::sin(yaw/2),0,std::cos(yaw/2)},
        multiply({std::sin(pitch/2),0,0,std::cos(pitch/2)},
                 {0,0,std::sin(lean/2),std::cos(lean/2)}));
}
inline bool layout(const Snapshot& s,std::array<float,3> feet,float heading,std::array<Transform,5>& out){
    std::array<Transform,5> prior{};
    if(!prior_ground_layout(s,feet,heading,prior))return false;
    const float facing=heading+3.14159265358979323846f,sn=std::sin(facing),cs=std::cos(facing);
    const float front=std::atan2(cs*.72f+sn*.64f,-sn*.72f+cs*.64f)+3.14159265358979323846f;
    const std::array<float,4> frame={0,std::sin(front/2),0,std::cos(front/2)};
    // Mesh X -> preview -X; mesh Y (face normal) -> preview +Z; mesh Z -> preview +Y.
    const std::array<float,4> mesh_to_preview={0,.70710678f,.70710678f,0};
    std::array<std::array<float,3>,2> ground{},local_anchor{};
    std::array<Transform,5> targets{};
    float real_visible{},preview_visible{};
    for(unsigned j=0;j<2;++j){
        const auto& b=s.models[j*2].bounds;const float length=b[5]-b[2];
        local_anchor[j]={(b[0]+b[3])/2,(b[1]+b[4])/2,b[2]+length*.2f};
        const auto orientation=preview_rotation(j);const auto axis=rotate(orientation,{0,1,0});
        ground[j]={ (j==0?-.165f:.035f)+axis[0]*.12f/axis[1],0,
                    (j==0?-.04f:.06f)+axis[2]*.12f/axis[1] };
        real_visible+=length*.8f*axis[1];preview_visible+=1.25f*axis[1]-.12f;
        targets[j*2].rotation=multiply(frame,multiply(orientation,mesh_to_preview));
    }
    const float size=real_visible/preview_visible;
    auto secondary=rotate(prior[2].rotation,local_anchor[1]);
    for(unsigned a=0;a<3;++a)secondary[a]+=prior[2].position[a]+(a==1?0.f:1000.f*prior[2].tile[a==0?0:1]);
    for(unsigned j=0;j<2;++j){
        auto& t=targets[j*2];std::array<float,3> delta{};
        for(unsigned a=0;a<3;++a)delta[a]=(ground[j][a]-ground[1][a])*size;
        // 1.7.10: main one-handed sword belongs on the actor-facing side.
        // Reverse only relative depth; preserve screen X, ground Y and rotations.
        delta[2]=-delta[2];
        // 1.7.13: reduce the 1.7.12 lateral separation by two thirds.
        delta[0]*=(1.f/18.f);
        delta=rotate(frame,delta);const auto anchor=rotate(t.rotation,local_anchor[j]);
        for(unsigned a=0;a<3;++a)t.position[a]=secondary[a]+delta[a]-anchor[a];
        for(unsigned a:{0u,2u}){const float cell=std::floor((t.position[a]+500.f)/1000.f);
            t.tile[a==0?0:1]=std::int16_t(cell);t.position[a]-=cell*1000.f;}
        if(!finite(t))return false;
    }
    // Real hilts/blades are wider than the illustrative cuboids. Preserve the
    // selected front projection; only increase depth if full mesh boxes overlap
    // the secondary broad-face separating plane. Never silently rotate either sword.
    const auto normal=rotate(targets[2].rotation,{0,-1,0});const auto depth=rotate(frame,{0,0,-1});
    std::array<float,3> relative{};
    for(unsigned a=0;a<3;++a)relative[a]=targets[2].position[a]-targets[0].position[a]
        +(a==1?0.f:1000.f*(targets[2].tile[a==0?0:1]-targets[0].tile[a==0?0:1]));
    float high=-1e9f,low=1e9f;
    for(unsigned j=0;j<2;++j)for(unsigned corner=0;corner<8;++corner){
        const auto& b=s.models[j*2].bounds;std::array<float,3> p{};
        for(unsigned a=0;a<3;++a)p[a]=b[a+(((corner>>a)&1)*3)];
        p=rotate(targets[j*2].rotation,p);float projection{};
        for(unsigned a=0;a<3;++a)projection+=(p[a]+(j==1?relative[a]:0.f))*normal[a];
        if(j==0)high=std::fmax(high,projection);else low=std::fmin(low,projection);
    }
    const float rate=normal[0]*depth[0]+normal[2]*depth[2];
    const float extra=std::fmax(0.f,(high-low+.0101f)/rate);
    if(!std::isfinite(extra)||extra>.3f||rate<.5f)return false;
    for(unsigned a:{0u,2u}){
        auto& t=targets[0];const unsigned k=a==0?0:1;
        const float position=t.position[a]+1000.f*t.tile[k]-extra*depth[a];
        const float cell=std::floor((position+500.f)/1000.f);
        t.tile[k]=std::int16_t(cell);t.position[a]=position-cell*1000.f;
    }
    if(!finite(targets[0]))return false;
    // 1.7.15: apply the saved real-model preview deltas in actor space.
    // Preserve the captured 20%-blade pivot; quaternion composition is YXZ,
    // not addition to the old Euler angles. Translation is in metres.
    const std::array<float,4> actor={0,std::sin(heading/2),0,std::cos(heading/2)};
    const std::array<float,4> inverse_actor={0,-actor[1],0,actor[3]};
    constexpr float degree=3.14159265358979323846f/180.f;
    for(unsigned j=0;j<2;++j){
        const float y=(j==0?25.5f:19.f)*degree;
        const auto xz=j==0?std::array<float,4>{0,0,0,1}:
            multiply({std::sin(4.3f*degree/2),0,0,std::cos(4.3f*degree/2)},
                     {0,0,std::sin(3.6f*degree/2),std::cos(3.6f*degree/2)});
        const auto local_turn=multiply({0,std::sin(y/2),0,std::cos(y/2)},xz);
        auto& t=targets[j*2];const auto before=rotate(t.rotation,local_anchor[j]);
        t.rotation=multiply(multiply(actor,multiply(local_turn,inverse_actor)),t.rotation);
        const auto after=rotate(t.rotation,local_anchor[j]);
        const auto shift=rotate(actor,j==0?std::array<float,3>{-.113f,0,.004f}:std::array<float,3>{-.025f,0,-.069f});
        for(unsigned a=0;a<3;++a){
            float position=t.position[a]+before[a]-after[a]+shift[a];
            if(a!=1){const unsigned k=a==0?0:1;position+=1000.f*t.tile[k];
                const float cell=std::floor((position+500.f)/1000.f);
                t.tile[k]=std::int16_t(cell);position-=cell*1000.f;}
            t.position[a]=position;
        }
        if(!finite(t))return false;
    }
    out=targets;return true;
}
}
