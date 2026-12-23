#pragma once
#include <array>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <string_view>

namespace meditation::equipment {
using Address=std::uintptr_t;
inline constexpr std::array<std::string_view,7> names={
    "CD_MainWeapon_Sword_R","CD_MainWeapon_Sword_IN_R","CD_TwoHandWeapon_Sword",
    "CD_TwoHandWeapon_Sword_IN","CD_MainWeapon_Shield_L","CD_Lantern","CD_Lantern_Ring"};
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
    std::array<Model,7> models{};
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
template<class Memory> bool read(Memory& m,Address base,Address expected_actor,Snapshot& out){
    Snapshot s{};Address world{},actors{},user{},table{},equip{},member{},owner{},sub{},rows{},pool{},strings{},again{};
    std::uint32_t count{},name_limit{};
    auto p=[&](Address a,Address& v){return m.read(a,&v,8)&&v>=0x10000&&v<0x800000000000ULL;};
    auto vt=[&](Address a,Address v){Address x{};return p(a,x)&&x==base+v;};
    auto weak=[&](Address ref,Address& object){Address v{};std::uint8_t dead{};
        if(!p(ref+8,v)||!m.read(v+0x15,&dead,1)||dead)return false;object=v-0x28;return true;};
    if(!p(base+0x6c29760,world)||!p(world+0x30,actors)||!p(actors+0x58,user)||!p(user+0xd8,s.actor)
        ||s.actor!=expected_actor||!p(s.actor+0x68,table)||!p(table+0x38,equip)||!vt(equip,0x54aaba8)
        ||!p(equip+8,again)||again!=s.actor||!p(table+0x40,s.control)||!p(s.control+8,again)||again!=s.actor
        ||!p(s.control+0x130,member)||!p(member,owner)||!p(owner+8,sub))return false;
    s.state=sub-0x28;
    if(!vt(s.state,0x5a24e58)||!p(s.state+0xa0,s.map)||!p(s.map+0x58,rows)
        ||!m.read(s.map+0x60,&count,4)||!count||count>64
        ||!p(s.state+0x60,again)||!weak(again,s.root)||!vt(s.root,0x546c4b0)
        ||!p(base+0x6b4ed70,pool)||!m.read(pool+0x54,&name_limit,4)||!name_limit||name_limit>0x30000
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
        if(index==names.size())continue;
        auto& model=s.models[index];if(model.record)return false;
        model.record=row.value;model.key=row.key;
        Address alternative{},templ{};
        if(!m.read(row.value+0x78,&alternative,8)||alternative
            ||!p(row.value+0x28,model.reference)||!weak(model.reference,model.component)||!vt(model.component,0x5a30c48)
            ||!p(model.component+0x60,model.entity_reference)||!weak(model.entity_reference,model.entity)||!vt(model.entity,0x546c4b0)
            ||!m.read(row.value+0x30,&templ,8)||model.entity+0x28==templ
            ||!p(model.entity+0x80,model.parent_reference)||!weak(model.parent_reference,model.parent)||model.parent!=s.root
            ||!p(model.component+0xb8,model.parameters)||!m.read(model.parameters+0x158,&model.mask,4)
            ||!m.read(model.component+0x58,&model.enabled,1)||model.enabled>1
#ifdef SEQUENCE_EQUIPMENT_V9
            ||!m.read(model.component+0xf4,&model.opacity,4)||!std::isfinite(model.opacity)||model.opacity<0.f||model.opacity>1.f
#endif
            ||!p(model.component+0x1c0,model.render)||!p(model.render+0x1c0,model.render_state)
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
    if(!s.models[0].record||!s.models[2].record)return false;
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
        ||!p(s.state,base+0x5a24e58)||!p(s.state+0xa0,s.map)||!m.read(s.map+0x58,&rows,8)
        ||!m.read(s.map+0x60,&count,4)||count>64)return false;
    bool found=false;
    for(unsigned i=0;i<count;++i){struct Row{std::uint32_t key,pad;Address value;} row{};
        if(!m.read(rows+i*16,&row,16))return false;
        if(row.key==model.key&&row.value==model.record)found=true;}
    return found&&p(model.record+0x28,model.reference)&&live(model.reference,model.component)
        &&p(model.record+0x78,0)&&p(s.state+0x60,model.parent_reference)
        &&p(model.component,base+0x5a30c48)&&p(model.component+0x60,model.entity_reference)
        &&live(model.entity_reference,model.entity)&&p(model.entity,base+0x546c4b0)
        &&m.read(model.entity+0x200,&id,8)&&id==model.scene_id
        &&p(model.entity+0x80,model.parent_reference)&&live(model.parent_reference,model.parent)
        &&p(model.parent,base+0x546c4b0)&&p(model.component+0xb8,model.parameters)
        &&m.read(model.entity+0x258,sockets.data(),8)&&socket_compatible(model,sockets)
        &&m.read(model.entity+0x1a0,inherit.data(),3)
        &&(inherit==model.inherit||(frozen&&inherit==std::array<std::uint8_t,3>{}))
        &&p(model.component+0x1c0,model.render)&&p(model.render+0x1c0,model.render_state);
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
// Initial flat-ground composition; native world setter handles character/socket space.
inline bool layout(const Snapshot& s,std::array<float,3> feet,float heading,std::array<Transform,7>& out){
    for(float f:feet)if(!std::isfinite(f)||std::abs(f)>100000.f)return false;
    if(!std::isfinite(heading))return false;
    // Game-visible Kliff forward is local -Z (confirmed by the first tableau
    // trial); the actor heading represents the opposite +Z axis.
    const float facing=heading+3.14159265358979323846f;
    const float sn=std::sin(facing),cs=std::cos(facing);
    const std::array<float,4> yaw={0,std::sin(facing/2),0,std::cos(facing/2)};
    const std::array<float,4> upright={-.70710678f,0,0,.70710678f};
    const float depth_gap=(s.models[0].bounds[4]-s.models[0].bounds[1]
        +s.models[2].bounds[4]-s.models[2].bounds[1])/2+.004f;
    for(unsigned i:{0u,2u,5u,6u}){
        if(!s.models[i].record)continue;
        auto& t=out[i];const auto& bounds=s.models[i].bounds;
        std::array<float,3> anchor{};
        for(unsigned axis=0;axis<3;++axis)anchor[axis]=(bounds[axis]+bounds[axis+3])/2;
        // User requested the midpoint between the earlier 0.94 m and 0.46 m lantern positions.
        float x{},z=i<5?.48f:.70f,y{};
        if(i<5){
            const float length=bounds[5]-bounds[2];if(length<.05f)return false;
            // Local -Z is the sword tip. Tilt toward each other by 12 / 10
            // degrees, while leaving a 4 mm gap between their depth bounds.
            const float tilt=i==0?.2094395102f:-.1745329252f;
            t.rotation=multiply(yaw,multiply({0,0,std::sin(-tilt/2),std::cos(-tilt/2)},upright));
            anchor[2]=bounds[2]+length*.2f;
            x=i==0?.46f:.72f;z+=(i==0?-.5f:.5f)*depth_gap;
            anchor=rotate(t.rotation,anchor);y=feet[1]-anchor[1];
        }else{
            // Flip the inverted lantern from the visual trial; +Z points up.
            t.rotation=multiply(yaw,upright);anchor=rotate(t.rotation,anchor);
            float miny=100.f,maxy=-100.f;
            for(unsigned corner=0;corner<8;++corner){std::array<float,3> v{};
                for(unsigned axis=0;axis<3;++axis)v[axis]=bounds[axis+((corner>>axis)&1)*3];
                const float cy=rotate(t.rotation,v)[1];miny=std::fmin(miny,cy);maxy=std::fmax(maxy,cy);}
            y=i==6?feet[1]-.005f-maxy:feet[1]-.012f-miny;
        }
        t.position={feet[0]+cs*x+sn*z-anchor[0],y,feet[2]-sn*x+cs*z-anchor[2]};
        for(unsigned axis:{0u,2u}){float cell=std::floor((t.position[axis]+500.f)/1000.f);
            t.tile[axis==0?0:1]=std::int16_t(cell);t.position[axis]-=cell*1000.f;}
        if(!finite(t))return false;
    }
    return true;
}
}
