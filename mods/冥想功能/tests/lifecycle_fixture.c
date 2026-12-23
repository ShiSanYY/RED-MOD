#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <stdio.h>
#include <stdint.h>
__declspec(dllexport) __declspec(noinline) void StageBegin(uint64_t value) { static volatile uint64_t v; v=value; }
__declspec(dllexport) __declspec(noinline) void StageEnd(uint64_t value) { static volatile uint64_t v; v=value; }
__declspec(dllexport) __declspec(noinline) void StageAfter(uint64_t value) { static volatile uint64_t v; v=value; }
int main(int argc, char **argv) {
    if (argc!=2) return 2;
    for (unsigned i=0;i<300;i++) {
        StageBegin(0x13572468); Sleep(100); StageEnd(0x13572468); StageAfter(0x13572468);
        FILE *f=fopen(argv[1],"wb"); if (!f) return 3;
        fprintf(f,"%u",i); fclose(f); Sleep(100);
    }
    return 0;
}
