#define CAMERA_OBSERVER_FIXTURE
#include "camera_input_observer_runtime.cpp"
#include <iostream>
#include <stdexcept>
void check(bool b){if(!b)throw std::runtime_error("camera observer test failed");}
unsigned calls{};
Address seen[3]{};DWORD thread_seen{};
__attribute__((noinline)) Address target(Address a,Address b,Address c){
    ++calls;seen[0]=a;seen[1]=b;seen[2]=c;thread_seen=GetCurrentThreadId();check(GetLastError()==17);
    float data[]={1,2,3,4,5,6};std::memcpy(reinterpret_cast<void*>(b),data,sizeof(data));SetLastError(23);return b;
}
int main(){
    auto hook=safetyhook::InlineHook::create(&target,&input,safetyhook::InlineHook::StartDisabled);check(bool(hook));original_input.store(hook->original<Function>());check(bool(hook->enable()));
    std::array<std::uint8_t,0x200> script{};script[0x1e4]=1;std::array<float,6> output{};
    Function volatile call=&target;const auto a=Address(script.data()),b=Address(output.data());SetLastError(17);check(call(a,b,42)==b&&GetLastError()==23&&calls==1&&!records.ready(0));
    serial.store(1);expiry.store(GetTickCount64()+1000);SetLastError(17);check(call(a,b,77)==b&&GetLastError()==23&&calls==2);
    auto r=records.ready(0);check(r&&r->blocked==1&&r->before_ok&&r->after_ok&&r->values==output&&script[0x1e4]==1);
    check(seen[0]==a&&seen[1]==b&&seen[2]==77&&thread_seen==GetCurrentThreadId());
    expiry.store(0);SetLastError(17);call(a,b,99);check(calls==3&&GetLastError()==23&&!records.ready(1));check(bool(hook->disable()));
    std::cout<<"PASS passive camera hook: exact original call/arguments/return/thread/LastError, no script writes, output observation and expiry\n";
}
