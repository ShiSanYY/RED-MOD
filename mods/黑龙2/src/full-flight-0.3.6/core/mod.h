#pragma once
#include <Windows.h>

namespace fp::Mod
{
    void Initialize(HMODULE module);
    void Shutdown(bool processExiting);
}

#ifdef HEILONG_TESTING
namespace fp::Mod {bool FixtureInitialize();void FixtureRemove();}
#endif
