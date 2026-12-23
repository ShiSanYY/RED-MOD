/* Owned fixture only: measures one bounded batch, never accesses the game. */
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <stdio.h>
#include <stdint.h>
__declspec(dllexport) __declspec(noinline)
void HotPoint(uint64_t marker) { static volatile uint64_t value; value = marker; }
__declspec(dllexport) __declspec(noinline)
void BatchDone(uint64_t elapsed_us) { static volatile uint64_t value; value = elapsed_us; }
int main(void) {
    LARGE_INTEGER frequency, start, end;
    QueryPerformanceFrequency(&frequency);
    setvbuf(stdout, NULL, _IONBF, 0);
    for (int batch = 0; batch < 20; ++batch) {
        Sleep(1000);
        QueryPerformanceCounter(&start);
        for (int i = 0; i < 2000; ++i) HotPoint(0x13572468);
        QueryPerformanceCounter(&end);
        uint64_t us = (end.QuadPart - start.QuadPart) * 1000000 / frequency.QuadPart;
        BatchDone(us);
        printf("BATCH_US %llu\n", (unsigned long long)us);
    }
    return 0;
}
