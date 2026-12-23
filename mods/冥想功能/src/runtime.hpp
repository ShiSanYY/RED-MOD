#pragma once
#include "config.hpp"
#include "meditation.hpp"
#include <array>

namespace meditation {
// The bridge supplies actual keyboard state and verified game observations.
// Missing game capabilities leave this controller disabled by construction.
class Runtime {
public:
    Runtime(std::filesystem::path path, Capabilities caps)
        : config_(std::move(path)), controller_(caps) {}
    Desired tick(Frame frame, const std::array<bool, 256>& keyboard) {
        const bool changed = config_.poll(frame.real_seconds);
        frame.enter_down = keyboard[config_.keys().enter];
        frame.accelerate_down = keyboard[config_.keys().accelerate];
        for (auto key : config_.keys().exit_directions) {
            frame.direction_down = frame.direction_down || keyboard[key];
            frame.direction_pressed = frame.direction_pressed || (keyboard[key] && !previous_keyboard_[key]);
        }
        previous_keyboard_ = keyboard;
        if (changed) {
            controller_.cancel(frame.real_seconds);
            controller_.reset_keys(frame.enter_down, frame.direction_down);
            frame.direction_pressed = false;
        }
        if (!config_.valid()) frame.gameplay = false;
        return controller_.tick(frame);
    }
    void complete(Completion event, double now) { controller_.complete(event, now); }
    void stop(double now) { controller_.cancel(now); }
    const std::string& config_error() const { return config_.error(); }
private:
    ConfigFile config_;
    Controller controller_;
    std::array<bool,256> previous_keyboard_{};
};
} // namespace meditation
