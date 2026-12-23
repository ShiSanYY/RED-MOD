#pragma once

#include "map_projection.hpp"

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <vector>

namespace xunlu {

struct OverlayColor {
    std::uint8_t red, green, blue, alpha;
};

class OverlayBitmap {
public:
    OverlayBitmap(int width, int height)
        : width_(width), height_(height), pixels_(
              width > 0 && height > 0 ? std::size_t(width) * height : 0, 0) {}

    int width() const { return width_; }
    int height() const { return height_; }
    const std::vector<std::uint32_t>& pixels() const { return pixels_; }
    void clear() { std::fill(pixels_.begin(), pixels_.end(), 0); }

    void draw_line(MapSegment line, OverlayColor color, double thickness,
                   bool dashed, const MapPoint* circle_center = nullptr,
                   double circle_radius = 0) {
        if (pixels_.empty() || !std::isfinite(line.first.x) ||
            !std::isfinite(line.first.y) || !std::isfinite(line.last.x) ||
            !std::isfinite(line.last.y) || !std::isfinite(thickness) ||
            thickness <= 0 || thickness > 32 || color.alpha == 0)
            return;
        const double dx = line.last.x - line.first.x;
        const double dy = line.last.y - line.first.y;
        const double length_sq = dx * dx + dy * dy;
        if (length_sq < 0.000001) return;
        const double length = std::sqrt(length_sq);
        const double border = thickness / 2 + 1;
        const int x0 = std::max(0, int(std::floor(
            std::min(line.first.x, line.last.x) - border)));
        const int y0 = std::max(0, int(std::floor(
            std::min(line.first.y, line.last.y) - border)));
        const int x1 = std::min(width_ - 1, int(std::ceil(
            std::max(line.first.x, line.last.x) + border)));
        const int y1 = std::min(height_ - 1, int(std::ceil(
            std::max(line.first.y, line.last.y) + border)));
        for (int y = y0; y <= y1; ++y) {
            for (int x = x0; x <= x1; ++x) {
                const double px = x + 0.5;
                const double py = y + 0.5;
                if (circle_center &&
                    std::hypot(px - circle_center->x,
                               py - circle_center->y) > circle_radius)
                    continue;
                const double t = std::clamp(
                    ((px - line.first.x) * dx + (py - line.first.y) * dy) /
                        length_sq,
                    0.0, 1.0);
                if (dashed && std::fmod(t * length, 10.0) >= 6.0) continue;
                const double distance = std::hypot(
                    px - line.first.x - t * dx,
                    py - line.first.y - t * dy);
                const double coverage = std::clamp(
                    thickness / 2 + 0.5 - distance, 0.0, 1.0);
                if (coverage <= 0) continue;
                blend(x, y, color, std::uint8_t(std::lround(coverage * color.alpha)));
            }
        }
    }

private:
    void blend(int x, int y, OverlayColor color, std::uint8_t alpha) {
        auto& pixel = pixels_[std::size_t(y) * width_ + x];
        const unsigned prior_alpha = pixel >> 24;
        const unsigned remainder = 255 - alpha;
        const unsigned next_alpha = alpha + (prior_alpha * remainder + 127) / 255;
        const auto combine = [&](unsigned source, unsigned prior) {
            const unsigned premultiplied = (source * alpha + 127) / 255;
            return premultiplied + (prior * remainder + 127) / 255;
        };
        const unsigned blue = combine(color.blue, pixel & 255);
        const unsigned green = combine(color.green, (pixel >> 8) & 255);
        const unsigned red = combine(color.red, (pixel >> 16) & 255);
        pixel = (next_alpha << 24) | (red << 16) | (green << 8) | blue;
    }

    int width_, height_;
    std::vector<std::uint32_t> pixels_;  // premultiplied BGRA for ULW_ALPHA
};

}  // namespace xunlu
