using CameraInput=Address(*)(Address,Address,Address);
std::atomic<CameraInput> camera_original{};
safetyhook::InlineHook* camera_hook{};
std::atomic<unsigned> camera_override_count{};
__attribute__((noinline)) Address camera_input(Address script,Address output,Address frame){
    const auto error=GetLastError();const auto next=camera_original.load(std::memory_order_acquire);
    meditation::repeatable::Callbacks::Lease lease(cycle_callbacks);
    std::uint8_t flag{};float deltas[2]{};Memory memory;
    bool eligible=bool(lease)&&GetCurrentThreadId()==owned.thread&&seated_controls_active()
        &&reinterpret_cast<Address>(__builtin_return_address(0))==image_base+0x11b3dc0
        &&memory.read(frame+8,deltas,sizeof(deltas))&&std::isfinite(deltas[0])&&std::isfinite(deltas[1])&&deltas[0]>0&&deltas[1]>0
        &&meditation::camera_input::current_script(memory,image_base,script)
        &&memory.read(script+0x1e4,&flag,1)&&flag==1;
    if(!eligible){SetLastError(error);return next(script,output,frame);}
    if(camera_override_count.fetch_add(1,std::memory_order_relaxed)==0)sit_note("camera_seated_input_unblocked");
    SetLastError(error);
    return meditation::camera_input::forward(true,*reinterpret_cast<std::uint8_t*>(script+0x1e4),[&]{return next(script,output,frame);});
}
