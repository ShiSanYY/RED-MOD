#pragma once

#include "overlay_bitmap.hpp"

#define WIN32_LEAN_AND_MEAN
#include <windows.h>

#include <cstring>

namespace xunlu {

class OverlayWindow {
public:
    OverlayWindow() = default;
    OverlayWindow(const OverlayWindow&) = delete;
    OverlayWindow& operator=(const OverlayWindow&) = delete;
    ~OverlayWindow() { close(); }

    bool open(HINSTANCE instance, int width, int height) {
        if (window_ || width <= 0 || height <= 0 || width > 10000 ||
            height > 10000) return false;
        WNDCLASSW kind{};
        kind.lpfnWndProc = DefWindowProcW;
        kind.hInstance = instance;
        kind.lpszClassName = L"XunLuStandaloneRouteOverlay";
        if (!RegisterClassW(&kind) && GetLastError() != ERROR_CLASS_ALREADY_EXISTS)
            return false;
        window_ = CreateWindowExW(
            WS_EX_LAYERED | WS_EX_TRANSPARENT | WS_EX_TOOLWINDOW |
                WS_EX_NOACTIVATE | WS_EX_TOPMOST,
            kind.lpszClassName, L"XunLu Route Overlay", WS_POPUP,
            0, 0, width, height, nullptr, nullptr, instance, nullptr);
        if (!window_) return false;
        screen_dc_ = GetDC(nullptr);
        if (!screen_dc_) {
            close();
            return false;
        }
        memory_dc_ = CreateCompatibleDC(screen_dc_);
        BITMAPINFO description{};
        description.bmiHeader.biSize = sizeof(BITMAPINFOHEADER);
        description.bmiHeader.biWidth = width;
        description.bmiHeader.biHeight = -height;
        description.bmiHeader.biPlanes = 1;
        description.bmiHeader.biBitCount = 32;
        description.bmiHeader.biCompression = BI_RGB;
        bitmap_ = CreateDIBSection(screen_dc_, &description, DIB_RGB_COLORS,
                                   &bits_, nullptr, 0);
        if (!screen_dc_ || !memory_dc_ || !bitmap_ || !bits_) {
            close();
            return false;
        }
        prior_bitmap_ = SelectObject(memory_dc_, bitmap_);
        width_ = width;
        height_ = height;
        return true;
    }

    bool present(const OverlayBitmap& image, int screen_x, int screen_y) {
        if (!window_ || !bits_ || image.width() != width_ ||
            image.height() != height_) return false;
        std::memcpy(bits_, image.pixels().data(),
                    std::size_t(width_) * height_ * sizeof(std::uint32_t));
        POINT destination{screen_x, screen_y};
        POINT source{0, 0};
        SIZE size{width_, height_};
        BLENDFUNCTION blend{AC_SRC_OVER, 0, 255, AC_SRC_ALPHA};
        if (!UpdateLayeredWindow(window_, screen_dc_, &destination, &size,
                                 memory_dc_, &source, 0, &blend, ULW_ALPHA))
            return false;
        return SetWindowPos(window_, HWND_TOPMOST, screen_x, screen_y,
                            width_, height_, SWP_NOACTIVATE | SWP_SHOWWINDOW) != 0;
    }

    void hide() {
        if (window_) ShowWindow(window_, SW_HIDE);
    }

    HWND handle() const { return window_; }

    void close() {
        hide();
        if (memory_dc_ && prior_bitmap_) SelectObject(memory_dc_, prior_bitmap_);
        if (bitmap_) DeleteObject(bitmap_);
        if (memory_dc_) DeleteDC(memory_dc_);
        if (screen_dc_) ReleaseDC(nullptr, screen_dc_);
        if (window_) DestroyWindow(window_);
        window_ = nullptr;
        screen_dc_ = memory_dc_ = nullptr;
        bitmap_ = nullptr;
        prior_bitmap_ = nullptr;
        bits_ = nullptr;
        width_ = height_ = 0;
    }

private:
    HWND window_ = nullptr;
    HDC screen_dc_ = nullptr;
    HDC memory_dc_ = nullptr;
    HBITMAP bitmap_ = nullptr;
    HGDIOBJ prior_bitmap_ = nullptr;
    void* bits_ = nullptr;
    int width_ = 0, height_ = 0;
};

}  // namespace xunlu
