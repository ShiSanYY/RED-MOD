#ifdef NDEBUG
#undef NDEBUG
#endif

#include "../src/standalone/overlay_window.hpp"

#include <cassert>

int main() {
    xunlu::OverlayWindow overlay;
    assert(overlay.open(GetModuleHandleW(nullptr), 32, 32));
    xunlu::OverlayBitmap transparent(32, 32);
    assert(overlay.present(transparent, 0, 0));
    assert(overlay.handle() && IsWindow(overlay.handle()));
    overlay.hide();
    overlay.close();
    assert(!overlay.handle());
}
