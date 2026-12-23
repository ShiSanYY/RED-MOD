from pathlib import Path
M=Path(__file__).resolve().parents[1];S=M/'src/direct-sit-1.6.0'
def edit(name,changes):
 p=S/name;s=p.read_text('utf8')
 for a,b in changes:
  assert s.count(a)==1,(name,a,s.count(a));s=s.replace(a,b)
 p.write_text(s,encoding='utf8')
edit('shared_entry.hpp', [('meditation, action','meditation, action, direct_sit'),('    bool can_reset(', '    bool direct() const {return entry_.load(std::memory_order_acquire)==Entry::direct_sit;}\n    bool can_reset(')])
edit('sequence_equipment.inl',[('bool equipment_context(Address system,trial::Context& context){','bool equipment_context(Address system,trial::Context& context){\n    if(gate.direct())return false;')])
edit('sequence_full_trial_runtime.cpp',[
 ('int action_key=0x7b;','int action_key=0x7b;\nint direct_key=0x79;'),
 ('#ifdef SEQUENCE_RANDOM_DANCE\n    std::uint32_t seed{};','    if(!gate.direct()){\n#ifdef SEQUENCE_RANDOM_DANCE\n    std::uint32_t seed{};'),
 ('    owned=r;\n#ifdef SEQUENCE_SIT_HANDOFF','    }\n    owned=r;\n#ifdef SEQUENCE_SIT_HANDOFF'),
 ('release_1_5_0_shared_f11_f12_loaded_no_hook_yet','release_1_6_0_f10_direct_sit_loaded_no_hook_yet'),
 ('    event("keyboard_enter_vk",meditation::controls::enter_key);','''    wchar_t direct[64]{};
    const auto direct_length=GetPrivateProfileStringW(L"Keys",L"DirectSit",L"0x79",direct,64,config.c_str());
    const auto direct_code=meditation::controls::parse_vk(direct_length<63?direct:L"invalid");
    if(!direct_code||int(*direct_code)==action_key||int(*direct_code)==meditation::controls::enter_key||int(*direct_code)==meditation::controls::accelerate_key){
        meditation::controls::enter_key=0x7a;meditation::controls::accelerate_key=0x20;action_key=0x7b;direct_key=0x79;
        event("invalid_or_conflicting_direct_key_all_defaults_restored");
    }else direct_key=int(*direct_code);
    event("keyboard_direct_sit_vk",direct_key);
    event("keyboard_enter_vk",meditation::controls::enter_key);'''),
 ('bool f7_was_down=true,f12_was_down=true;','bool f7_was_down=true,f12_was_down=true,f10_was_down=true;'),
 ('        if(!submitted_at.load())timeout_reported=false;','''        const bool f10_down=!sit_foreground()||(GetAsyncKeyState(direct_key)&0x8000)!=0;
        const bool direct_press=sit_foreground()&&f10_down&&!f10_was_down;f10_was_down=f10_down;
        if(direct_press){++generation;event(gate.request(meditation::Entry::direct_sit,generation,GetTickCount64())?"direct_sit_armed":"cycle_busy_ignored_direct_sit_key",generation);}
        if(!submitted_at.load())timeout_reported=false;''')])
edit('sequence_immediate_sit.inl',[
 ('        trial::Context context{};Memory memory;Address menu_event{};','        if(!gate.direct()){\n        trial::Context context{};Memory memory;Address menu_event{};'),
 ('        return;\n    }\n#ifdef SEQUENCE_CURRENT_IDLE_PREPARE','        return;\n        } // F10 uses the captured idle templates directly, without a native dance.\n    }\n    if(!gate.direct()){\n#ifdef SEQUENCE_CURRENT_IDLE_PREPARE'),
 ('    trial::Context context{};\n    if(!sit_context(system,context))','    }\n    trial::Context context{};\n    if(!sit_context(system,context))')])
b=(M/'tools/build_actions_merge.py').read_text('utf8').replace('actions-merged-1.5.0','direct-sit-1.6.0').replace("'version':'1.5.0'","'version':'1.6.0'")
b=b.replace("test('shared_entry',[MOD/'tests/actions-merged/shared_entry_tests.cpp'])","test('shared_entry',[MOD/'tests/actions-merged/shared_entry_tests.cpp'])\ntest('direct_sit',[MOD/'tests/direct_sit_tests.cpp'])")
(M/'tools/build_direct_sit.py').write_text(b,encoding='utf8')
