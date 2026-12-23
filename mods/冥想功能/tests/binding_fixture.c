#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <stdio.h>
/* Owned fixture only. At +3 RAX is resource and RDX the name wrapper. */
__attribute__((naked, dllexport)) void BindingPoint(void *resource, void *name) {
    __asm__("mov %rcx, %rax\n\tnop\n\tret");
}
int main(void) {
    unsigned char resource[160] = {0x42, 0x49, 0x4e, 0x44};
    const char *name = "FIXTURE_BINDING_RESOURCE";
    const char **holder = &name;
    setvbuf(stdout, NULL, _IONBF, 0);
    for (int i=0;i<100;i++) {
        Sleep(100);
        BindingPoint(resource, &holder);
        printf("HEARTBEAT %d\n", i);
    }
    return 0;
}
