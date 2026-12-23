std::atomic<native::ClockAdvance> boundary_original{};
std::array<native::BoundaryWatch,2> boundary_watches;
std::atomic<bool> boundary_active{};
native::PreparedSitPair* seated_pair{};
enum class SeatedPhase {idle,capturing,await_boundary,await_install,complete,cancelled};
SeatedPhase seated_phase{SeatedPhase::idle};
std::uint64_t seated_deadline{},seated_boundary_at{};
void seated_prepare();bool seated_capture(const native::Request98&);void seated_submitted();void seated_after_update(Address);
void boundary_note(const char* name,int channel,const native::ClipClockSample& sample,std::uint64_t returned=0){
    TrialRecord r{};r.context=owned;r.context.stage_key=owned_key.load(std::memory_order_acquire);
    r.context.tick=GetTickCount64();r.context.thread=GetCurrentThreadId();r.context.caller=0;r.event=name;
    r.clip_channel=channel;r.clip_key=sample.key;r.clip_id=sample.id;r.expected_clip_id=sample.id;
    r.clip_clock=sample.clock;r.clip_previous=sample.previous;r.clip_current=sample.current;r.clip_end=sample.end;
    r.clip_wrap=sample.wrap;r.clip_boundary=sample.boundary_flag;r.native_return_tick=returned;publish(r);
}
void bind_sit_boundary(const native::ClipClockSample& sample){
    if(sample.channel<0||sample.channel>1||sample.key!=0x377b9c4d)return;
    if(boundary_watches[sample.channel].arm(sample)){
        boundary_active.store(true,std::memory_order_release);boundary_note("sit_native_boundary_bound",sample.channel,sample);
    }
}
__attribute__((noinline)) Address boundary_advance(Address clock,float a,float b,Address notify,Address output){
#ifdef SEQUENCE_REPEATABLE
    meditation::repeatable::Callbacks::Lease lease(cycle_callbacks);if(!lease)return boundary_original.load()(clock,a,b,notify,output);
#endif
    const auto next=boundary_original.load(std::memory_order_acquire);
    if(!boundary_active.load(std::memory_order_acquire))return next(clock,a,b,notify,output);
    for(auto& watch:boundary_watches){
        if(!watch.matches(clock)||watch.busy.test_and_set(std::memory_order_acquire))continue;
        struct Guard {native::BoundaryWatch& w;~Guard(){w.busy.clear(std::memory_order_release);}} guard{watch};
        return native::probe_advance(next,[&](Address at,native::ClipClockSample& value){
            const auto error=GetLastError();SitMemory memory;
            const bool ok=native::read_advance_sample(memory,image_base,at,watch.expected.player,value);
            SetLastError(error);return ok;
        },[&](const auto&,const native::ClipClockSample& after){
            const auto error=GetLastError();const auto tick=GetTickCount64();
            if(boundary_active.load(std::memory_order_acquire)&&watch.finish(tick))
                boundary_note("sit_native_update_crossed_end_returned",after.channel,after,tick);
            SetLastError(error);
        },watch.expected,clock,a,b,notify,output);
    }
    return next(clock,a,b,notify,output);
}
bool boundary_chained_firearm{};
bool boundary_code(){
    constexpr Address rva=0x2e6daa0;
    // The exact concrete clock vtable is already required by read_advance_sample.
    // It has one dispatch slot for the native update and one for its query.
    Memory memory;Address advance{},query{};
    if(!memory.read(image_base+0x5b628c8,&advance,sizeof(advance))||advance!=image_base+rva
       ||!memory.read(image_base+0x5b628e8,&query,sizeof(query))||query!=image_base+0x2e6d1b0)return false;
    if(code(rva,"405641574881ec98000000c5fa1099f0000000c57829542440c4412857d2c578"))return true;
    // Firearm 1.0.6 hooks this same native leaf before meditation's worker starts.
    // Accept only its live E9 -> FF25 relay; arbitrary modified code still fails closed.
    const auto firearm=GetModuleHandleW(L"HuoQiangMianZhuangDan.asi");
    if(!firearm)return false;
    const auto status=reinterpret_cast<unsigned(*)()>(GetProcAddress(firearm,"FirearmReloadStatus"));
    if(!status||status()!=3)return false;
    std::uint8_t site[32]{},relay[14]{};
    if(!memory.read(image_base+rva,site,sizeof(site))||site[0]!=0xe9)return false;
    constexpr std::uint8_t tail[]={0xc5,0xfa,0x10,0x99,0xf0,0x00,0x00,0x00,0xc5,0x78,0x29,0x54,0x24,0x40,0xc4,0x41,0x28,0x57,0xd2,0xc5,0x78};
    for(unsigned i=5;i<11;++i)if(site[i]!=0x90)return false;
    if(std::memcmp(site+11,tail,sizeof(tail))!=0)return false;
    std::int32_t displacement{};std::memcpy(&displacement,site+1,4);
    const auto relay_address=image_base+rva+5+displacement;
    if(!memory.read(relay_address,relay,sizeof(relay))||
       std::memcmp(relay,"\xff\x25\x00\x00\x00\x00",6)!=0)return false;
    Address destination{};std::memcpy(&destination,relay+6,8);
    HMODULE owner{};
    if(!GetModuleHandleExW(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS|GET_MODULE_HANDLE_EX_FLAG_UNCHANGED_REFCOUNT,
            reinterpret_cast<LPCWSTR>(destination),&owner)||owner!=firearm)return false;
    boundary_chained_firearm=true;return true;
}
bool boundary_ready(){
    // Firearm may be between enabling its jump and publishing status 3.
    // A short retry covers that transition; unknown code remains rejected.
    for(unsigned attempt=0;attempt<50;++attempt){
        if(boundary_code())return true;
        const auto firearm=GetModuleHandleW(L"HuoQiangMianZhuangDan.asi");
        if(!firearm)return false;
        const auto status=reinterpret_cast<unsigned(*)()>(GetProcAddress(firearm,"FirearmReloadStatus"));
        if(!status||status()==2||status()==4)return false;
        Sleep(20);
    }
    return false;
}
bool boundary_install(){
    const auto target=reinterpret_cast<void*>(image_base+0x2e6daa0);
    boundary_original.store(reinterpret_cast<native::ClockAdvance>(target),std::memory_order_release);
    return meditation::boundary_vtable_slot::install(
        reinterpret_cast<void* volatile*>(image_base+0x5b628c8),target,
        reinterpret_cast<void*>(&boundary_advance));
}
