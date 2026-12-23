"""Apply the reviewed shared-entry integration to the project-local source copy."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
SRC=ROOT/'src/actions-merged-1.5.0'
p=SRC/'sequence_full_trial_runtime.cpp';s=p.read_text('utf8')
def replace(a,b):
 global s
 assert s.count(a)==1,(a,s.count(a))
 s=s.replace(a,b)
replace('#include "meditation_controls.hpp"','#include "meditation_controls.hpp"\n#include "shared_entry.hpp"\n#include "action_catalog.hpp"\n#include "action_rotation.hpp"')
replace('trial::Gate gate;','meditation::SharedEntry gate;\nactions::Rotation<11> action_rotation;\nunsigned selected_action_index{};\nint action_key=0x7b;')
replace('if(phase==SitPhase::preparing', 'if(phase==SitPhase::preparing') if False else None
replace('campfire_native::tick(safe||speed_seated(),gate.state()==trial::Gate::claimed);','campfire_native::tick(safe||speed_seated(),gate.meditation_claimed());')
anchor='    record.position=context.fields.position;record.angle=context.fields.angle;\n#ifdef SEQUENCE_RANDOM_DANCE'
replace(anchor,'''    record.position=context.fields.position;record.angle=context.fields.angle;
    if(gate.action()){
        std::uint32_t seed{};
        if(!action_rotation.initialized()&&BCryptGenRandom(nullptr,reinterpret_cast<PUCHAR>(&seed),sizeof(seed),BCRYPT_USE_SYSTEM_PREFERRED_RNG)<0){
            record.event="action_refused_random_source";publish(record);return;
        }
        unsigned available{};
        for(unsigned i=0;i<actions::definitions.size();++i){Memory m;if(trial::cached(m,image_base,actions::definitions[i]))available|=1u<<i;}
        std::minstd_rand random(seed);const auto choice=action_rotation.select(available,random);
        if(!choice){record.event="action_refused_definition_not_cached";publish(record);return;}
        if(!call_sites()){record.event="action_refused_submission_code_changed";publish(record);return;}
        Address menu_event{};Memory menu_memory;
        if(!menu_return::event_target(menu_memory,image_base,menu_event)){record.event="action_refused_menu_contract";publish(record);return;}
        selected_action_index=*choice;trial::selected_definition=actions::definitions[*choice];
        std::memcpy(r.name.data(),trial::selected_definition.verified_name.data(),trial::selected_definition.verified_name.size());
        owned=r;
        // No sitting handoff, equipment hiding, speed mode, or campfire request.
        record.submission=trial::submit(reinterpret_cast<trial::NewKey>(image_base+0x1ec07a0),&tracked_submit,context);
        r.stage_key=record.submission.key;r.tick=GetTickCount64();
        record.event=record.submission.submit_called?"action_native_request_returned":"action_refused_native_key";publish(record);return;
    }
#ifdef SEQUENCE_RANDOM_DANCE''')
replace('    event(dance_rotation.started(selected_dance_index)?"dance_rotation_advanced_on_start":"dance_rotation_commit_refused",selected_dance_index);','''    if(gate.action())event(action_rotation.started(selected_action_index)?"action_rotation_advanced_on_start":"action_rotation_commit_refused",selected_action_index);
    else event(dance_rotation.started(selected_dance_index)?"dance_rotation_advanced_on_start":"dance_rotation_commit_refused",selected_dance_index);''')
replace('    sit_finalizer_at.store(r.native_return_tick,std::memory_order_release);','    if(gate.action())return result;\n    sit_finalizer_at.store(r.native_return_tick,std::memory_order_release);')
replace('event("release_1_2_0_rc4_loaded_no_hook_yet");','event("release_1_5_0_shared_f11_f12_loaded_no_hook_yet");')
replace('    event("keyboard_enter_vk",bindings.enter);event("keyboard_accelerate_vk",bindings.accelerate);','''    wchar_t action[64]{};
    const auto action_length=GetPrivateProfileStringW(L"Keys",L"IdleAction",L"0x7b",action,64,config.c_str());
    const auto action_code=meditation::controls::parse_vk(action_length<63?action:L"invalid");
    if(!action_code||int(*action_code)==bindings.enter||int(*action_code)==bindings.accelerate){
        meditation::controls::enter_key=0x7a;meditation::controls::accelerate_key=0x20;action_key=0x7b;
        event("invalid_or_conflicting_action_key_all_defaults_restored");
    }else action_key=int(*action_code);
    event("keyboard_enter_vk",meditation::controls::enter_key);event("keyboard_accelerate_vk",meditation::controls::accelerate_key);event("keyboard_action_vk",action_key);''')
replace('bool f7_was_down=true;std::uint64_t generation=0;', 'bool f7_was_down=true,f12_was_down=true;std::uint64_t generation=0;')
replace('        if(press){++generation;event(gate.arm(generation,GetTickCount64())?"armed_one_native_attempt":"cycle_busy_ignored_entry_key",generation);}', '''        const bool f12_down=!sit_foreground()||(GetAsyncKeyState(action_key)&0x8000)!=0;
        const bool action_press=sit_foreground()&&f12_down&&!f12_was_down;f12_was_down=f12_down;
        // Simultaneous edges give F11 priority; the other edge is consumed, never queued.
        if(press){++generation;event(gate.request(meditation::Entry::meditation,generation,GetTickCount64())?"armed_one_native_attempt":"cycle_busy_ignored_entry_key",generation);}
        if(action_press){++generation;event(gate.request(meditation::Entry::action,generation,GetTickCount64())?"action_armed_shared_entry":"cycle_busy_ignored_action_key",generation);}''')
p.write_text(s,encoding='utf8')
p=SRC/'sequence_repeatable.inl';s=p.read_text('utf8');needle='    if(gate.state()!=trial::Gate::claimed)return;';assert s.count(needle)==1
s=s.replace(needle,needle+'\n    // Submission can precede native stage start by several frames. Do not recycle it early.\n    if(!gate.can_reset(owned_key.load(std::memory_order_acquire),finalized.load(std::memory_order_acquire)))return;')
p.write_text(s,encoding='utf8')
