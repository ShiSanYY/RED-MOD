#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <stdio.h>
#include <stdint.h>

_Alignas(8) volatile uint64_t context_value = 0x11111111;
__declspec(noinline) void update_context(void) { context_value = 0x22222222; }
int main(void) {
    setvbuf(stdout, NULL, _IONBF, 0);
    printf("ADDRESS %llx\n", (unsigned long long)(uintptr_t)&context_value);
    for (int i = 0; i < 150; ++i) {
        Sleep(100);
        update_context();
        printf("HEARTBEAT %d\n", i);
    }
    return 0;
}
