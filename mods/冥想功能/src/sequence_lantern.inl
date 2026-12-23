#include "sequence_lantern_api.hpp"
#include "native_lantern_code.hpp"
lantern::Session lantern_session;
bool lantern_enabled{};
bool lantern_code(){
    for(const auto& entry:lantern_code_bytes)if(!code(entry.rva,entry.hex))return false;
    return true;
}
void lantern_finish(){
    if(!lantern_session.active())return;
    const bool borrowed=lantern_session.borrowed();LanternApi api;
    if(!lantern_session.finish(api))event("lantern_cleanup_manager_changed");
    else event(borrowed?"lantern_original_light_preserved":"lantern_owned_light_stopped");
}
void lantern_begin(const equipment::Snapshot& snapshot,const equipment::Transform& target){
    if(!lantern_enabled)return;
    LanternApi api;
    if(!lantern_session.begin(api,snapshot,target)){event("lantern_start_refused_or_failed");return;}
    event(lantern_session.borrowed()?"lantern_original_light_borrowed":"lantern_owned_light_created");
}
void lantern_hold(){
    if(!lantern_session.active())return;
    LanternApi api;if(!lantern_session.hold(api))event("lantern_effect_expired_no_recreate");
}
