struct Definition {Address package{},table{},node{},config{};unsigned index{};};
lantern::ActionLease<Definition> action_lease;
Address action_package{};
std::atomic<unsigned> action_status{};
bool package_named(Memory& m,Address package) {
    Address vt{},wrapper{},chars{};std::array<char,128> text{};
    return m.read(package,&vt,8)&&vt==image_base+0x57eeeb8
        &&m.read(package+0x18,&wrapper,8)&&m.read(wrapper,&chars,8)&&m.read(chars,text.data(),text.size())
        &&std::memchr(text.data(),0,text.size())&&std::string_view(text.data())=="upperaction/1_pc/1_phm/basic_upper";
}
struct ActionApi {
    bool owns(const Definition& d) {
        Memory m;Address v{};
        return d.index>=4&&d.index<=7&&package_named(m,d.package)
            &&m.read(d.package+0x238,&v,8)&&v==d.table&&m.read(d.table+d.index*8,&v,8)&&v==d.node
            &&m.read(d.node+0x10,&v,8)&&v==d.package&&m.read(d.node+0x38,&v,8)&&v==d.config;
    }
    bool read(const Definition& d,std::array<std::uint8_t,152>& bytes) {
        Memory m;return owns(d)&&m.read(d.config,bytes.data(),bytes.size());
    }
    bool write(const Definition& d,const std::uint8_t* indices) {
        if(!owns(d))return false;
        const auto target=d.config+0x90;MEMORY_BASIC_INFORMATION mbi{};
        // Only ordinary private heap bytes: never a mapped resource file/image,
        // never change protection, never write a game asset on disk.
        if(VirtualQuery(reinterpret_cast<void*>(target),&mbi,sizeof(mbi))!=sizeof(mbi)
           ||mbi.State!=MEM_COMMIT||mbi.Type!=MEM_PRIVATE||mbi.Protect!=PAGE_READWRITE
           ||target+4>Address(mbi.BaseAddress)+mbi.RegionSize)return false;
        SIZE_T done{};
        if(!WriteProcessMemory(GetCurrentProcess(),reinterpret_cast<void*>(target),indices,4,&done)||done!=4)return false;
        Memory m;std::array<std::uint8_t,4> now{};
        return m.read(target,now.data(),4)&&!std::memcmp(now.data(),indices,4);
    }
};
void update_actions(Address actor) {
    Memory m;Address table{},control{},state{},holder{},slot{},package{},v{};
    auto p=[&](Address at,Address& to){return m.read(at,&to,8)&&to>=0x10000&&to<0x800000000000ULL;};
    if(!p(actor+0x68,table)||!p(table+0x40,control)||!p(control+8,v)||v!=actor
       ||!p(control+0xe8,state)||!p(state+0x88,holder)||!p(holder+8,v)||v!=actor
       ||!p(holder+0x88,slot)||!p(slot,package)||!package_named(m,package)) {
        ActionApi api;if(!action_lease.restore(api))action_status=4;else {action_status=0;action_package=0;}return;
    }
    if(package==action_package&&action_lease.active())return;
    ActionApi api;if(!action_lease.restore(api)){action_status=4;return;}
    if(!p(package+0x238,table)){action_status=2;return;}
    Address idle{},idle_config{};std::array<std::uint8_t,152> idle_bytes{};
    if(!p(table+3*8,idle)||!p(idle+0x10,v)||v!=package||!p(idle+0x38,idle_config)
       ||!m.read(idle_config,idle_bytes.data(),idle_bytes.size())||!lantern::action_matches(lantern::action_guards[0],idle_bytes,false)) {action_status=2;return;}
    std::array<Definition,4> definitions{};
    for(unsigned i=0;i<4;++i) {
        auto& d=definitions[i];d.package=package;d.table=table;d.index=i+4;
        if(!p(table+d.index*8,d.node)||!p(d.node+0x38,d.config)){action_status=2;return;}
    }
    if(!p(slot,v)||v!=package){action_status=2;return;}
    if(action_lease.apply(api,definitions)){action_package=package;action_status=3;}else action_status=2;
}
