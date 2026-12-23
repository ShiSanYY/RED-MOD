using GestureSubmit=std::uint32_t(*)(Address,const meditation::native::Request98*,bool);
std::atomic<GestureSubmit> gesture_original{};
std::atomic<unsigned> action_status{};
std::atomic<unsigned long long> gesture_replaced{},gesture_unresolved{},gesture_rejected{};
std::atomic<unsigned long long> body_followed{};
safetyhook::InlineHook* gesture_hook{};
meditation::native::RequestApi gesture_api;
thread_local bool in_gesture{};
std::uint32_t gesture_submit(Address player,const meditation::native::Request98* request,bool flag) {
    const auto next=gesture_original.load(std::memory_order_acquire);
    if(!next)return 0xffffffffu;
    if(!ready.load(std::memory_order_acquire)||in_gesture)return next(player,request,flag);
    Memory memory;meditation::native::Request98 source{};
    if(!memory.read(Address(request),&source,sizeof(source))||source.channel<0||source.channel>1)return next(player,request,flag);
    const bool right=source.channel==0&&(source.clip.name_key==0xe2c8d93a||source.clip.name_key==0x6bf0f3e4);
    if(!right&&source.channel!=1)return next(player,request,flag);
    meditation::native::Request98 upper{},body{};std::uint32_t mask{};
    try {
        lantern::BodyFollow<Memory> follower(memory,image_base);
        follower.scope(player,right);
        if(right){upper=source;body=follower.current(player,1);}
        else {upper=follower.current(player,0);body=source;}
        if(upper.channel!=0||upper.source_group!=0)throw 1;
        follower.binding(upper,false);follower.binding(body,true);mask=follower.mask(body);
    } catch(...) {if(right)++gesture_unresolved;return next(player,request,flag);}
    in_gesture=true;
    struct Reset {~Reset(){in_gesture=false;}} reset;
    // Scope ends after original returns; native reference copy/cleanup is reused
    // unchanged from meditation. Never retain addresses between submissions.
    meditation::native::OwnedRequestCopy copy(gesture_api,upper);
    lantern::follow_body(copy.get(),body,mask,gesture_api);
    if(right){
        const auto result=next(player,&copy.get(),flag);
        ++gesture_replaced;if(result==0xffffffffu)++gesture_rejected;
        return result;
    }
    // Let the game's lower/full-body request run exactly once. Keep the upper
    // action's existing record ID while following this start/stop/turn change.
    const auto result=next(player,request,flag);
    if(result!=0xffffffffu){
        try {
            Memory check;lantern::BodyFollow<Memory> fresh(check,image_base);fresh.scope(player);
            if(fresh.current(player,0).record_id!=upper.record_id)return result;
        } catch(...) {return result;}
        const auto mirrored=next(player,&copy.get(),flag);
        ++body_followed;if(mirrored!=upper.record_id)++gesture_rejected;
    }
    return result;
}
bool init_gesture() {
    action_status=1;
    if(!code(0x2daded0,"488bc4448840184889501048894808555356574154415541564157488d68984881")
       ||!code(0x3f7b80,"48895c2408488974241048897c241841564883ec200fb602488bf28801488bf9")
       ||!code(0x40c420,"48895c2410574883ec20488b39488bd9488b0a488d158620520648890b483bca")
       ||!code(0x404da0,"48895c2408574883ec20488bfa488bd9483bd17464488b09483b0a745c4885c9")
       ||!code(0x385020,"4883ec28488bc1488b094885c9744648c700000000008079140048895c242074")
       ||!code(0x38ef60,"48895c24104889742418574883ec20488b19488d3547f55906488bf9483bde74")) {action_status=2;return false;}
    gesture_api={reinterpret_cast<void*>(image_base+0x692e4c0),
      reinterpret_cast<decltype(gesture_api.copy)>(image_base+0x3f7b80),
      reinterpret_cast<decltype(gesture_api.assign_name)>(image_base+0x40c420),
      reinterpret_cast<decltype(gesture_api.assign_reference)>(image_base+0x404da0),
      reinterpret_cast<decltype(gesture_api.release_reference)>(image_base+0x385020),
      reinterpret_cast<decltype(gesture_api.release_name)>(image_base+0x38ef60)};
    constexpr unsigned char entry[]={0x48,0x8b,0xc4,0x44,0x88,0x40,0x18};
    auto hook=survival::prepare_exact<safetyhook::InlineHook>(reinterpret_cast<void*>(image_base+0x2daded0),entry,7,
      [&]{return safetyhook::InlineHook::create(reinterpret_cast<void*>(image_base+0x2daded0),reinterpret_cast<void*>(&gesture_submit),safetyhook::InlineHook::StartDisabled);},preparation,3);
    if(!hook){action_status=4;return false;}
    gesture_hook=new safetyhook::InlineHook(std::move(*hook));
    gesture_original.store(gesture_hook->original<GestureSubmit>(),std::memory_order_release);
    if(!gesture_hook->enable()){action_status=4;return false;}
    action_status=3;return true;
}
