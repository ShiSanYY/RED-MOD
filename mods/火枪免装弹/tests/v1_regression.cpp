// Compile the frozen, exact v1 callback without launching its DLL worker.
#include "../src/firearm_runtime.cpp"
extern "C" {alignas(32) unsigned char fixture_vectors[512]{};}
extern "C" void fixture_native();
extern "C" void fixture_probe(void*,void*);
extern "C" void fixture_return();
struct alignas(16) Snapshot {
    float result{},remainder{};std::uint32_t calls{},padding{};
    std::uint64_t r9{},rdx{},r8{},r11{},rax{},flags{};
    std::uint32_t error{},mxcsr{};std::uint8_t pad[0x38]{},ymm[512]{},fx[512]{};
};
int main(){
    float a=.25f,b=.125f,c=1.5f;
    std::memcpy(fixture_vectors+32,&a,4);std::memcpy(fixture_vectors+64,&b,4);std::memcpy(fixture_vectors+96,&c,4);
    Snapshot out{};fixture_probe(reinterpret_cast<void*>(&fixture_native),&out);
    const auto expected=out.r9;
    original.store(reinterpret_cast<Function>(&fixture_native));mode.store(1);expiry.store(UINT64_MAX);
    base=reinterpret_cast<Address>(&fixture_return)-0x226fbfd;
    upper_slot.store(reinterpret_cast<Address>(&out)-0x18);
    user_actor.store(reinterpret_cast<Address>(&out));
    out={};fixture_probe(reinterpret_cast<void*>(&step),&out);
    if(out.r9==expected){std::puts("FAIL: v1 hidden R9 failure not reproduced");return 1;}
    std::printf("PASS: frozen v1 observation reproduces hidden R9 corruption: expected=%llx actual=%llx; native calls=%u\n",(unsigned long long)expected,(unsigned long long)out.r9,out.calls);
}
