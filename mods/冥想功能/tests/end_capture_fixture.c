#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

/* Owned fixture; +4 is the NOP after saving and setting the clock register. */
__attribute__((naked, dllexport)) void EndPointRbx(void *clock) {
    __asm__("push %rbx\n\tmov %rcx, %rbx\n\tnop\n\tpop %rbx\n\tret");
}
__attribute__((naked, dllexport)) void EndPointRsi(void *clock) {
    __asm__("push %rsi\n\tmov %rcx, %rsi\n\tnop\n\tpop %rsi\n\tret");
}
int main(void) {
    unsigned char clock[0x130] = {0x45, 0x4e, 0x44, 0x43};
    unsigned char resource[0xa0] = {0x45, 0x4e, 0x44, 0x52};
    uintptr_t owner[12] = {0};
    const char *name = "FIXTURE_END_RESOURCE";
    const char **wrapper = &name;
    void *owner_ptr = owner, *resource_ptr = resource;
    memcpy(clock + 0x18, &owner_ptr, 8);
    memcpy(clock + 0x68, &resource_ptr, 8);
    memcpy(resource + 0x18, &wrapper, 8);
    uint32_t id = 0x12345678;
    memcpy(clock + 0xe0, &id, 4);
    float duration = 3.5f;
    memcpy(clock + 0xf0, &duration, 4);
    memcpy(clock + 0x100, &duration, 4);
    setvbuf(stdout, NULL, _IONBF, 0);
    for (int i = 0; i < 200; ++i) {
        Sleep(100);
        EndPointRbx(clock);
        EndPointRsi(clock);
        printf("HEARTBEAT %d\n", i);
    }
    return 0;
}
