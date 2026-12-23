/* Isolated debugger fixture. Never opens or controls another process. */
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <stdio.h>
#include <stdint.h>

__declspec(dllexport) __declspec(noinline)
uint64_t TracePoint(uint64_t marker, uint64_t sequence) {
    static volatile uint64_t value;
    value = marker ^ sequence;
    return value;
}

int main(int argc, char **argv) {
    setvbuf(stdout, NULL, _IONBF, 0);
    printf("READY %lu\n", GetCurrentProcessId());
    for (uint64_t i = 0; i < 600; ++i) {
        TracePoint(0x13572468, i);
        if (argc == 2) {
            FILE *heartbeat = fopen(argv[1], "wb");
            if (!heartbeat) return 2;
            fprintf(heartbeat, "%llu\n", (unsigned long long)i);
            fclose(heartbeat);
        }
        printf("HEARTBEAT %llu\n", (unsigned long long)i);
        Sleep(100);
    }
    return 0;
}
