// Freestanding extension to the hash-locked supplied 8.1.2 ASI. No game hooks or imports.
using U64=unsigned long long;
using U32=unsigned int;
using U8=unsigned char;
extern "C" void* _AddressOfReturnAddress();
#pragma intrinsic(_AddressOfReturnAddress)
struct Vec3 { float x,y,z; };
struct Vec2 { float x,y; };
template<class T> struct Vector { T* first; T* last; T* capacity; };
struct Config { U64 self_rva; };
extern "C" __declspec(dllexport) Config xunlu_config={0};
extern "C" int xunlu_entry(){return 1;}
static U64 base(){return reinterpret_cast<U64>(&xunlu_config)-xunlu_config.self_rva;}
template<class F> static F native(U64 rva){return reinterpret_cast<F>(base()+rva);}
template<class T> static T& field(void* p,U64 offset){return *reinterpret_cast<T*>(reinterpret_cast<U8*>(p)+offset);}
static float square(float v){return v*v;}
static float distance2(Vec3 a,Vec3 b){return square(a.x-b.x)+square(a.y-b.y)+square(a.z-b.z);}
static bool finite(float f){union {float f; U32 u;}v={f};return (v.u&0x7f800000)!=0x7f800000;}
static bool finite(Vec3 v){return finite(v.x)&&finite(v.y)&&finite(v.z);}
using Route=bool(*)(void*,const Vec3*,const Vec3*,void*,void*,float,float,float,U64,U64,void*,U64,float,U64);
using Validate=bool(*)(void*,float,U64,U64,const char*);
using Log=void(*)(const char*,const char*,...);
static bool cancelled(void* token){
    return token && field<U64>(token,0x10) && native<bool(*)(void*)>(0x2d6d40)(token);
}
static void reset(void* out){
    field<U8>(out,0)=0;
    field<U64>(out,0x10)=field<U64>(out,8);
    native<void(*)(void*,const char*)>(0x5d260)(reinterpret_cast<U8*>(out)+0xe0,"");
}
static bool validate(void* out,Vec3 start,Vec3 target,U64 sh,U64 th){
    float horizontal=__builtin_sqrtf(square(start.x-target.x)+square(start.z-target.z));
    return native<Validate>(0xe51c0)(out,horizontal,sh,th,"XunLu_road");
}
struct Candidate { Vec3 point; float distance; };
struct RecordedRoute { Vec3 first,last,target; U64 count; bool prefix,suffix; };
struct VisibleRoute { Vec3 target; bool prefix,suffix; };
static RecordedRoute records[32];
static U32 next_record=0,record_lock=0;
static bool same(Vec3 a,Vec3 b){return distance2(a,b)<0.0001f;}
static void remember(void* out,bool prefix,Vec3 target){
    auto v=field<Vector<Vec3>>(out,8);
    if(!v.first || v.last-v.first<2)return;
    if(__atomic_exchange_n(&record_lock,1,__ATOMIC_ACQUIRE))return;
    U32 slot=next_record++%32;
    for(U32 i=0;i<32;i++)if(records[i].count && same(records[i].first,*v.first) && same(records[i].last,v.last[-1])){slot=i;break;}
    Vec3 road_end=v.last[-1];
    bool suffix=square(road_end.x-target.x)+square(road_end.z-target.z)>4.0f;
    records[slot]={*v.first,road_end,target,static_cast<U64>(v.last-v.first),prefix,suffix};
    __atomic_store_n(&record_lock,0,__ATOMIC_RELEASE);
}
static VisibleRoute visible_route(){
    auto v=*reinterpret_cast<Vector<Vec3>*>(base()+0x39aa28);
    if(!v.first || v.last-v.first<2)return {};
    if(__atomic_exchange_n(&record_lock,1,__ATOMIC_ACQUIRE))return {};
    VisibleRoute found{};
    for(U32 i=0;i<32;i++)if(records[i].count && same(records[i].first,*v.first) && same(records[i].last,v.last[-1])){
        found={records[i].target,records[i].prefix,records[i].suffix};break;
    }
    __atomic_store_n(&record_lock,0,__ATOMIC_RELEASE);
    return found;
}
// A bounded shortlist keeps a cancelled or disconnected request responsive.
static constexpr U32 limit=32;
static void offer(Candidate* c,U32& count,Vec3 point,Vec3 start){
    float d=distance2(point,start);
    if(!finite(point)||!finite(d)||(count==limit && d>=c[count-1].distance))return;
    for(U32 i=0;i<count;i++)if(distance2(point,c[i].point)<0.01f)return;
    U32 at=count<limit?count++:limit-1;
    while(at && d<c[at-1].distance){c[at]=c[at-1];--at;}
    c[at]={point,d};
}
static bool contains(Vector<U32> values,U32 index){
    U64 n=values.last-values.first;
    if(n>4096)return false;
    U64 lo=0,hi=n;
    while(lo<hi){U64 mid=lo+(hi-lo)/2;if(values.first[mid]<index)lo=mid+1;else hi=mid;}
    return lo<n && values.first[lo]==index;
}
extern "C" __declspec(dllexport) bool xunlu_route(
    void* graph,const Vec3* start,const Vec3* target,void* out,void* token,
    float max_start,float max_target,float search_radius,U64 start_height,U64 target_height,
    void* constraints,U64 topology,float weight,U64 mode){
    auto run=native<Route>(0x234980);
    bool ok=run(graph,start,target,out,token,max_start,max_target,search_radius,
                start_height,target_height,constraints,topology,weight,mode);
    if(ok && validate(out,*start,*target,start_height,target_height)){remember(out,false,*target);return true;}
    if(cancelled(token)||!finite(*start)||!finite(*target))return false;
    U8* nodes=field<U8*>(graph,0);U8* end=field<U8*>(graph,8);
    U64 bytes=reinterpret_cast<U64>(end)-reinterpret_cast<U64>(nodes);
    if(!nodes || bytes%0xe8 || bytes/0xe8>2000000)return false;
    U64 n=bytes/0xe8;
    Candidate candidates[limit],goals[limit];U32 count=0,goal_count=0;
    for(U32 i=0;i<n;i++){
        if(!(i&1023) && cancelled(token))return false;
        void* node=nodes+i*0xe8;
        auto edges=field<Vector<U32>>(node,0x10);
        auto flags=field<Vector<U8>>(node,0x28);
        U64 ec=edges.last-edges.first;
        if(ec>4096)continue;
        bool aligned_flags=static_cast<U64>(flags.last-flags.first)==ec;
        for(U32 k=0;k<ec;k++){
            U32 j=edges.first[k];
            if(j<=i || j>=n)continue;
            // Same three road qualifications used by original 2feac0, not all graph edges.
            if(!(aligned_flags && flags.first[k]) && !contains(field<Vector<U32>>(node,0x58),j)
                && !contains(field<Vector<U32>>(node,0x40),j))continue;
            if(native<bool(*)(void*,void*,U32,U32)>(0xfdc0)(nodes,end,i,j))continue;
            Vec3 a=field<Vec3>(node,0),b=field<Vec3>(nodes+j*0xe8,0);
            Vec3 ab={b.x-a.x,b.y-a.y,b.z-a.z};
            float len=distance2(a,b);
            if(!finite(a)||!finite(b)||!finite(len)||len<0.0001f)continue;
            float t=((start->x-a.x)*ab.x+(start->y-a.y)*ab.y+(start->z-a.z)*ab.z)/len;
            if(t<0)t=0;if(t>1)t=1;
            offer(candidates,count,{a.x+t*ab.x,a.y+t*ab.y,a.z+t*ab.z},*start);
            float g=((target->x-a.x)*ab.x+(target->y-a.y)*ab.y+(target->z-a.z)*ab.z)/len;
            if(g<0)g=0;if(g>1)g=1;
            offer(goals,goal_count,{a.x+g*ab.x,a.y+g*ab.y,a.z+g*ab.z},*target);
        }
    }
    for(U32 i=0;i<count;i++){
        if(cancelled(token))return false;
        reset(out);
        const Vec3& p=candidates[i].point;
        ok=run(graph,&p,target,out,token,max_start,max_target,search_radius,
               1,target_height,constraints,topology,weight,mode);
        if(ok && validate(out,p,*target,1,target_height)){
            remember(out,true,*target);
            native<Log>(0x26a970)("XunLuConnector","road_start=(%.3f,%.3f,%.3f); candidate=%u/%u; road_points=%llu; prefix=thin_dashed",
                double(p.x),double(p.y),double(p.z),i+1,count,U64(field<Vector<Vec3>>(out,8).last-field<Vector<Vec3>>(out,8).first));
            return true;
        }
    }
    for(U32 j=0;j<goal_count;j++){
        if(cancelled(token))return false;
        reset(out);
        const Vec3& q=goals[j].point;
        ok=run(graph,start,&q,out,token,max_start,max_target,search_radius,
               start_height,1,constraints,topology,weight,mode);
        if(ok && validate(out,*start,q,start_height,1)){
            remember(out,false,*target);
            return true;
        }
    }
    U32 start_limit=count<8?count:8,goal_limit=goal_count<8?goal_count:8;
    for(U32 i=0;i<start_limit;i++)for(U32 j=0;j<goal_limit;j++){
        if(cancelled(token))return false;
        reset(out);
        const Vec3& p=candidates[i].point;
        const Vec3& q=goals[j].point;
        ok=run(graph,&p,&q,out,token,max_start,max_target,search_radius,
               1,1,constraints,topology,weight,mode);
        if(ok && validate(out,p,q,1,1)){
            remember(out,true,*target);
            return true;
        }
    }
    native<Log>(0x26a970)("XunLuConnector","no_valid_road_suffix; candidates=%u; no_line_fabricated",count);
    return false;
}

using WorldDraw=void(*)(void*,float,const void*,const void*,U64,float,float,float,float,float,float,float);
using MiniDraw=void(*)(U64,float,float,const void*,const void*,U64,float,float,float,float,float,float,float);
static Vec2 unpack(U64 p){union {U64 u;Vec2 v;}x={p};return x.v;}
static bool current_player(Vec3& p){
    return native<bool(*)(float*,float*,float*)>(0x5c00)(&p.x,&p.y,&p.z) && finite(p);
}
static bool segment(Vec2 from,Vec2 to,Vector<Vec2>& saved,Vec2* points){
    if(!finite(from.x)||!finite(from.y)||!finite(to.x)||!finite(to.y))return false;
    auto& pixels=*reinterpret_cast<Vector<Vec2>*>(base()+0x39ab20);
    if(!pixels.first || pixels.last-pixels.first<2)return false;
    if(square(from.x-to.x)+square(from.y-to.y)<1)return false;
    saved=pixels;points[0]=from;points[1]=to;pixels={points,points+2,points+2};
    return true;
}
// These adapters are called only at the identified primary-route draw callsites.
// The MS ABI intrinsic points at the saved return address; +8 is caller RSP.
extern "C" __declspec(dllexport) __attribute__((noinline)) void xunlu_world(
    void* clip,float width,const void* color,const void* border,U64 style,
    float dash,float gap,float bw,float dots,float arrows,float spacing,float scale){
    U8* frame=reinterpret_cast<U8*>(_AddressOfReturnAddress())+8;
    auto draw=native<WorldDraw>(0xcbad0);
    draw(clip,width,color,border,style,dash,gap,bw,dots,arrows,spacing,scale);
    VisibleRoute extras=visible_route();
    if(!extras.prefix && !extras.suffix)return;
    auto project=native<U64(*)(void*,void*,float,float)>(0x4c4b0);
    auto& pixels=*reinterpret_cast<Vector<Vec2>*>(base()+0x39ab20);
    if(!pixels.first || pixels.last-pixels.first<2)return;
    Vector<Vec2> saved;Vec2 points[2];float clear[4]={0,0,0,0};
    Vec3 player;
    if(extras.prefix && current_player(player) && segment(
        unpack(project(frame+0x3e0,field<void*>(frame,0x1b0),player.x,player.z)),
        pixels.first[0],saved,points)){
        draw(clip,1.25f,color,clear,2,6,4,0,dots,arrows,spacing,1.25f);
        *reinterpret_cast<Vector<Vec2>*>(base()+0x39ab20)=saved;
    }
    if(extras.suffix && segment(
        pixels.last[-1],unpack(project(frame+0x3e0,field<void*>(frame,0x1b0),
                                      extras.target.x,extras.target.z)),saved,points)){
        draw(clip,1.25f,color,clear,2,6,4,0,dots,arrows,spacing,1.25f);
        *reinterpret_cast<Vector<Vec2>*>(base()+0x39ab20)=saved;
    }
}
extern "C" __declspec(dllexport) __attribute__((noinline)) void xunlu_mini(
    U64 center,float radius,float width,const void* color,const void* border,U64 style,
    float dash,float gap,float bw,float dots,float arrows,float spacing,float scale){
    U8* frame=reinterpret_cast<U8*>(_AddressOfReturnAddress())+8;
    auto draw=native<MiniDraw>(0xcc720);
    draw(center,radius,width,color,border,style,dash,gap,bw,dots,arrows,spacing,scale);
    VisibleRoute extras=visible_route();
    if(!extras.prefix && !extras.suffix)return;
    auto project=native<U64(*)(void*,float,float)>(0x253d30);
    auto& pixels=*reinterpret_cast<Vector<Vec2>*>(base()+0x39ab20);
    if(!pixels.first || pixels.last-pixels.first<2)return;
    Vec2 c=unpack(center);
    Vector<Vec2> saved;Vec2 points[2];float clear[4]={0,0,0,0};
    Vec3 player;
    if(extras.prefix && current_player(player)){
        Vec2 p=unpack(project(frame+0x464,player.x,player.z));
        p.x+=c.x;p.y+=c.y;
        if(segment(p,pixels.first[0],saved,points)){
            draw(center,radius,1.25f,color,clear,2,6,4,0,dots,arrows,spacing,scale);
            *reinterpret_cast<Vector<Vec2>*>(base()+0x39ab20)=saved;
        }
    }
    if(extras.suffix){
        Vec2 q=unpack(project(frame+0x464,extras.target.x,extras.target.z));
        q.x+=c.x;q.y+=c.y;
        if(segment(pixels.last[-1],q,saved,points)){
        draw(center,radius,1.25f,color,clear,2,6,4,0,dots,arrows,spacing,scale);
        *reinterpret_cast<Vector<Vec2>*>(base()+0x39ab20)=saved;
        }
    }
}
