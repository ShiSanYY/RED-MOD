#pragma once
#include "mount_memory.hpp"
namespace mounted {
struct BoneBinding {
    Address root{},cache{},tables{},table{},rows{},row{},mesh{},descriptor{},reference{};
    std::uint64_t scene_id{};std::uint32_t table_count{},count{},key{},index{};
    template<class M> bool valid(View<M>& v,unsigned* reason=nullptr)const{
        auto stage=[&](unsigned n){if(reason)*reason=n;};stage(1);
        Address object{},animation{},buffer{},skeleton{},mapping{},matrices{},data{},owner{},settings{};
        std::uint64_t id{};std::uint32_t n{},k{},ix{};std::uint8_t active{},flags{},lod{};std::uint16_t mapped{};
        std::array<Address,2> pair{};std::array<float,16> matrix{};
        if(!v.type(root,0x557e120)||!v.read(root+0x200,id)||id!=scene_id||!v.is(root+0x110,cache)
           ||!v.is(cache+0x20,tables)||!v.read(cache+0x28,n)||n!=table_count||!v.is(tables,table)
           ||!v.is(table,rows)||!v.read(table+8,n)||n!=count||!v.read(row,pair)
           ||pair!=std::array<Address,2>{mesh,descriptor})return false;
        stage(2);
        if(!v.type(mesh,0x5b4c6c0)
           ||!v.type(descriptor,0x5b423e0)||!v.is(v.base+0x5b423e0+0x2b0,v.base+0x2d2f130)
           ||!v.read(descriptor+0x28,k)||k!=key||!v.read(descriptor+0x58,ix)||ix!=index
           ||!v.is(mesh+0x60,reference)||!v.weak(reference,object)||object!=root)return false;
        stage(3);
        if(!v.read(mesh+0x190,flags)||(flags&2)||!v.ptr(mesh+0xa8,animation))return false;
        stage(4);
        if(!v.ptr(mesh+0x1c0,settings)||!v.read(settings+0x84,matrix[0])
           ||!std::isfinite(matrix[0])||matrix[0]<.01f||matrix[0]>10.f)return false;
        stage(5);
        if(!v.read(animation+0x28,active)||active>1||!v.ptr(animation+0x18+active*8,buffer)
           ||!v.ptr(buffer+0x68,skeleton)||!v.ptr(animation+0x178,owner)||!v.ptr(owner+0x1c0,settings)
           ||!v.read(settings+0xec,lod)||lod!=0)return false;
        stage(6);
        if(!v.ptr(skeleton+0x68,mapping)
           ||!v.read(mapping+index*2,mapped)||mapped>=512||!v.ptr(animation+0x90,data)
           ||!v.ptr(data,matrices)||!v.read(matrices+mapped*64,matrix))return false;
        for(auto x:matrix)if(!std::isfinite(x)||std::abs(x)>100.f)return false;
        stage(0);return true;
    }
    template<class M> static bool find(View<M>& v,Address root,BoneBinding& out,unsigned* reason=nullptr){
        auto stage=[&](unsigned n){if(reason)*reason=n;};stage(7);
        BoneBinding b{};b.root=root;
        // Native lookup visits the first table before armor overlays. Only use
        // this observed main-horse table, never a same-named armor socket.
        if(!v.type(root,0x557e120)||!v.read(root+0x200,b.scene_id)||!v.ptr(root+0x110,b.cache)
           ||!v.ptr(b.cache+0x20,b.tables)||!v.read(b.cache+0x28,b.table_count)
           ||!b.table_count||b.table_count>64||!v.ptr(b.tables,b.table)||!v.ptr(b.table,b.rows)
           ||!v.read(b.table+8,b.count)||!b.count||b.count>512)return false;
        for(unsigned i=0;i<b.count;++i){
            stage(8);
            b.row=b.rows+i*16;std::array<char,240> label{};
            if(!v.ptr(b.row,b.mesh)||!v.ptr(b.row+8,b.descriptor))return false;
            // Socket tables also contain light/gimmick sockets. An unrelated
            // descriptor type is not a reason to abandon later bone entries.
            if(!v.type(b.descriptor,0x5b423e0))continue;
            if(!v.read(b.descriptor+0x28,b.key)||!v.name(b.key,label))return false;
            if(std::string_view(label.data())!="Bip01 Spine3")continue;
            stage(9);
            if(!v.read(b.descriptor+0x58,b.index)||b.index!=46||!v.ptr(b.mesh+0x60,b.reference))return false;
            if(!b.valid(v,reason))return false;
            out=b;return true;
        }
        stage(10);return false;
    }
};
inline auto inverse_rotation(const std::array<float,4>& q){return std::array<float,4>{-q[0],-q[1],-q[2],q[3]};}
inline double coordinate(const Transform& t,unsigned i){return double(t.position[i])+(i==1?0.:1000.*t.tile[i==0?0:1]);}
inline bool set_coordinate(Transform& t,unsigned i,double value){
    if(!std::isfinite(value))return false;
    if(i!=1){double cell=std::floor((value+500.)/1000.);if(cell<INT16_MIN||cell>INT16_MAX)return false;
        t.tile[i==0?0:1]=std::int16_t(cell);value-=cell*1000.;}
    t.position[i]=float(value);return true;
}
struct BoneFollower {
    Address horse{},root{},mesh{},descriptor{};std::uint64_t scene_id{};
    Transform reference{};bool calibrated{};
    bool follow(const Snapshot& s,const BoneBinding& b,const Transform& bone,Transform& out){
        if(s.horse_needs_world||!finite(s.horse_pose)||!finite(bone))return false;
        const auto& h=s.horse_pose;
        for(unsigned i=0;i<3;++i){double d=coordinate(bone,i)-coordinate(h,i);if(std::abs(d)>8)return false;}
        if(!calibrated||horse!=s.horse||root!=s.horse_root||mesh!=b.mesh||descriptor!=b.descriptor||scene_id!=b.scene_id){
            // Fixed reference from PID27560, the capture used for the user's
            // final 0.2.15 placement. Never recalibrate from the first live frame.
            reference={};
            reference.position={-.009020622819662094f,1.42266845703125f,.2518428862094879f};
            reference.rotation={.4778008460998535f,.4219326972961426f,-.538200318813324f,.5513797998428345f};
            horse=s.horse;root=s.horse_root;mesh=b.mesh;descriptor=b.descriptor;scene_id=b.scene_id;calibrated=true;
        }
        out=h;out.rotation=multiply(bone.rotation,inverse_rotation(reference.rotation));
        auto pivot=reference.position;for(unsigned i=0;i<3;++i)pivot[i]*=h.scale[i];
        auto offset=rotate(out.rotation,pivot);
        for(unsigned i=0;i<3;++i)if(!set_coordinate(out,i,coordinate(bone,i)-offset[i]))return false;
        return finite(out);
    }
};
}
