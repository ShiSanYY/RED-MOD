#include <windows.h>
// Own process for testing the Windows DLL loading path and non-game refusal.
// No game APIs, debugger, hooks or external process access in this fixture.
int main() { Sleep(12000); return 0; }
