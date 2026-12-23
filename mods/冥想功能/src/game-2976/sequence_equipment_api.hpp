#pragma once
namespace equipment=meditation::equipment;
struct EquipmentMemory {
    std::size_t used{};
    bool read(Address at,void* out,std::size_t n) noexcept {
        if(at<0x10000||!n||n>512||at>0x800000000000ULL-n||used+n>16384)return false;
        used+=n;SIZE_T done{};
        return ReadProcessMemory(GetCurrentProcess(),reinterpret_cast<void*>(at),out,n,&done)&&done==n;
    }
};
struct EquipmentApi {
    using TransformCall=void(*)(Address,const equipment::Transform*,bool,bool);
    using VisibilityCall=void(*)(Address,std::uint32_t,bool,bool,Address);
    using ReadWorldCall=const equipment::Transform*(*)(Address,equipment::Transform*);
    using EnableCall=void(*)(Address,const std::uint8_t*);
    using OpacityCall=void(*)(Address,const float*);
    TransformCall world_call=reinterpret_cast<TransformCall>(image_base+0x26d4b40);
    TransformCall local_call=reinterpret_cast<TransformCall>(image_base+0x26d4f60);
    VisibilityCall visibility_call=reinterpret_cast<VisibilityCall>(image_base+0x2c7be70);
    ReadWorldCall read_world_call=reinterpret_cast<ReadWorldCall>(image_base+0x26d3840);
    EnableCall enable_call=reinterpret_cast<EnableCall>(image_base+0x466130);
    OpacityCall opacity_call=reinterpret_cast<OpacityCall>(image_base+0x2d8c080);
    bool opacity(const equipment::Model& model,float value){
        EquipmentMemory m;float now{};
        if(!std::isfinite(value)||value<0.f||value>1.f
            ||!m.read(model.component+0xf4,&now,4)||!std::isfinite(now)||now<0.f||now>1.f)return false;
        if(now==value)return true;
        // Original attachment fade 2BAA160 calls this before component enable.
        // The setter publishes the component's native material-property change.
        opacity_call(model.component,&value);
        return m.read(model.component+0xf4,&now,4)&&now==value;
    }
    bool enabled(const equipment::Model& model,bool value){
        EquipmentMemory m;std::uint8_t now{},requested=std::uint8_t(value);
        if(!m.read(model.component+0x58,&now,1)||now>1)return false;
        if(now==requested)return true;
        // Native component setter invokes the mesh render enable/disable
        // callbacks and invalidates its render cache. No raw renderer writes.
        enable_call(model.component,&requested);
        return m.read(model.component+0x58,&now,1)&&now==requested;
    }
    bool owns(const equipment::Snapshot& s,const equipment::Model& model,bool frozen){
        EquipmentMemory m;return equipment::owns(m,image_base,s,model,frozen);
    }
    bool freeze(const equipment::Model& model,bool enabled){
        // Verified SceneObject flags: position, rotation, scale inheritance.
        // Change only these three owned-instance bytes, then the caller uses
        // the native transform setter to refresh scene/render caches.
        const auto flags=enabled?std::array<std::uint8_t,3>{}:model.inherit;
        EquipmentMemory m;std::array<std::uint8_t,3> now{};
        if(!m.read(model.entity+0x1a0,now.data(),3)
            ||(now!=model.inherit&&now!=std::array<std::uint8_t,3>{}))return false;
        if(now==flags)return true;
        SIZE_T done{};
        if(!WriteProcessMemory(GetCurrentProcess(),reinterpret_cast<void*>(model.entity+0x1a0),flags.data(),3,&done)||done!=3)return false;
        return m.read(model.entity+0x1a0,now.data(),3)&&now==flags;
    }
    bool fixed(const equipment::Model& model,const equipment::Transform& local,const equipment::Transform& world){
        EquipmentMemory m;std::array<std::uint8_t,3> flags{};equipment::Transform now{};
        if(!m.read(model.entity+0x1a0,flags.data(),3)||flags!=std::array<std::uint8_t,3>{}
            ||!m.read(model.entity+0x1cc,&now,44)||std::memcmp(&now,&local,44)!=0)return false;
        equipment::Transform observed{};
        return read_world_call(model.entity,&observed)==&observed&&equipment::same_world_pose(observed,world);
    }
    bool world(const equipment::Model& model,const equipment::Transform& t,equipment::Transform& stored){
        world_call(model.entity,&t,false,true);
        // 2619990 first removes the model's own socket via 2619300. Thus the
        // stored local offset need not equal the requested world pose even
        // with parent inheritance disabled. Keep both coordinate spaces.
        EquipmentMemory m;equipment::Transform local{};
        if(!m.read(model.entity+0x1cc,&local,44)||!equipment::finite(local)||!fixed(model,local,t))return false;
        stored=local;return true;
    }
    bool local(const equipment::Model& model,const equipment::Transform& t){
        local_call(model.entity,&t,false,true);
        EquipmentMemory m;equipment::Transform observed{};
        return m.read(model.entity+0x1cc,&observed,44)&&std::memcmp(&observed,&t,44)==0;
    }
    bool hidden(const equipment::Snapshot& s,const equipment::Model& model,bool hide,bool independent){
        // Native mask helper also refreshes render caches. Change only the
        // established attachment visibility bit; retain all other game bits.
        // The fourth native argument also controls render-state bit 0. False
        // keeps root-attached models on the shared path even when mask bit 2
        // is set (observed visible scabbards/shield). Request their own path
        // for the tableau; restore the captured original bit on exit.
        EquipmentMemory m;std::uint32_t mask{},flags{};
        if(!m.read(model.parameters+0x158,&mask,4)||!m.read(model.render_state+0x1f8,&flags,4))return false;
        if(bool(mask&2)==hide&&bool(flags&1)==independent)return true;
        visibility_call(model.record,2,hide,independent,s.state);
        return m.read(model.parameters+0x158,&mask,4)&&bool(mask&2)==hide
            &&m.read(model.render_state+0x1f8,&flags,4)&&bool(flags&1)==independent;
    }
};
