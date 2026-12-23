#ifdef NDEBUG
#undef NDEBUG
#endif

#include "../src/standalone/overlay_bitmap.hpp"

#include <cassert>
#include <cstring>
#include <fstream>

int main(int argc, char** argv) {
    assert(argc == 2);
    xunlu::OverlayBitmap image(320, 240);
    image.draw_line({{20, 40}, {300, 40}}, {255, 180, 60, 220}, 3, false);
    image.draw_line({{20, 100}, {300, 100}}, {255, 255, 255, 220}, 2, true);
    const xunlu::MapPoint center{160, 175};
    image.draw_line({{20, 175}, {300, 175}}, {80, 220, 255, 220}, 3, false,
                    &center, 50);
    const auto& pixels = image.pixels();
    const auto alpha = [&](int x, int y) {
        return pixels[std::size_t(y) * image.width() + x] >> 24;
    };
    assert(alpha(160, 40) > 0);
    assert(alpha(20, 20) == 0);
    assert(alpha(160, 175) > 0);
    assert(alpha(50, 175) == 0);
    assert(alpha(31, 100) > 0 && alpha(27, 100) == 0);

    // A 32-bit BGRA BMP preserves the renderer's premultiplied alpha sample.
    const std::uint32_t row_bytes = image.width() * 4;
    const std::uint32_t payload_bytes = row_bytes * image.height();
    const std::uint32_t file_bytes = 54 + payload_bytes;
    std::uint8_t header[54]{};
    header[0] = 'B'; header[1] = 'M';
    std::memcpy(header + 2, &file_bytes, 4);
    const std::uint32_t pixel_offset = 54, dib_size = 40;
    const std::int32_t width = image.width(), height = -image.height();
    const std::uint16_t planes = 1, bits_per_pixel = 32;
    std::memcpy(header + 10, &pixel_offset, 4);
    std::memcpy(header + 14, &dib_size, 4);
    std::memcpy(header + 18, &width, 4);
    std::memcpy(header + 22, &height, 4);
    std::memcpy(header + 26, &planes, 2);
    std::memcpy(header + 28, &bits_per_pixel, 2);
    std::memcpy(header + 34, &payload_bytes, 4);
    std::ofstream output(argv[1], std::ios::binary);
    assert(output);
    output.write(reinterpret_cast<const char*>(header), sizeof(header));
    output.write(reinterpret_cast<const char*>(pixels.data()), payload_bytes);
    assert(output.good());
    image.clear();
    assert(alpha(160, 40) == 0);
}
