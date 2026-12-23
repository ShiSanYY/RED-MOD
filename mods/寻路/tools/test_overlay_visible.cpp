#include "../src/standalone/overlay_window.hpp"

#include <windows.h>

int main() {
    xunlu::OverlayWindow overlay;
    if (!overlay.open(GetModuleHandleW(nullptr), 240, 80)) return 1;
    xunlu::OverlayBitmap image(240, 80);
    image.draw_line({{10, 40}, {230, 40}}, {0, 230, 255, 255}, 4, true);
    if (!overlay.present(image, 300, 1100)) return 2;
    Sleep(30000);
    overlay.close();
    return 0;
}
