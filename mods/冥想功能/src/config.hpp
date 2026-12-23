#pragma once
#include <algorithm>
#include <cctype>
#include <filesystem>
#include <fstream>
#include <sstream>
#include <stdexcept>
#include <string>
#include <vector>

namespace meditation {
struct Keys {
    unsigned enter = 0x76; // Windows VK_F7
    unsigned accelerate = 0x20; // Windows VK_SPACE
    std::vector<unsigned> exit_directions{'W','A','S','D',0x26,0x25,0x28,0x27};
    bool operator==(const Keys& other) const {
        return enter == other.enter && accelerate == other.accelerate && exit_directions == other.exit_directions;
    }
};
inline std::string clean(std::string s) {
    const auto begin = s.find_first_not_of(" \t\r\n");
    if (begin == std::string::npos) return {};
    s = s.substr(begin, s.find_last_not_of(" \t\r\n") - begin + 1);
    for (char& c : s) c = static_cast<char>(std::toupper(static_cast<unsigned char>(c)));
    return s;
}
inline unsigned parse_key(std::string text) {
    text = clean(text);
    if (text.size() == 1 && ((text[0] >= 'A' && text[0] <= 'Z') ||
                             (text[0] >= '0' && text[0] <= '9'))) return text[0];
    if (text.size() >= 2 && text.size() <= 3 && text[0] == 'F' &&
        text[1] >= '1' && text[1] <= '9' &&
        std::all_of(text.begin()+1, text.end(), [](char c){return c >= '0' && c <= '9';})) {
        unsigned n = static_cast<unsigned>(std::stoul(text.substr(1)));
        if (n >= 1 && n <= 24) return 0x6f + n;
    }
    if (text == "SPACE") return 0x20;
    if (text == "UP") return 0x26;
    if (text == "LEFT") return 0x25;
    if (text == "DOWN") return 0x28;
    if (text == "RIGHT") return 0x27;
    if (text == "HOME") return 0x24;
    if (text == "END") return 0x23;
    if (text == "INSERT") return 0x2d;
    if (text == "DELETE") return 0x2e;
    if (text == "PAGEUP") return 0x21;
    if (text == "PAGEDOWN") return 0x22;
    throw std::runtime_error("Unsupported key: " + text);
}
inline Keys parse_config(std::string data) {
    if (data.size() > 16384) throw std::runtime_error("Configuration too large");
    if (data.compare(0, 3, "\xef\xbb\xbf") == 0) data.erase(0, 3);
    std::istringstream input(data);
    std::string line, section;
    bool has_enter = false, has_accelerate = false, has_directions = false;
    Keys keys;
    while (std::getline(input, line)) {
        line = clean(line.substr(0, line.find_first_of(";#")));
        if (line.empty()) continue;
        if (line.front() == '[' && line.back() == ']') {
            section = clean(line.substr(1, line.size()-2));
            if (section != "KEYS") throw std::runtime_error("Unknown INI section");
            continue;
        }
        auto split = line.find('=');
        if (section != "KEYS" || split == std::string::npos) throw std::runtime_error("Invalid INI entry");
        auto name = clean(line.substr(0, split));
        if (name == "EXITDIRECTIONS" && !has_directions) {
            const auto value = clean(line.substr(split+1));
            if (value.empty() || value.back() == ',') throw std::runtime_error("Empty exit direction");
            std::istringstream list(value);
            std::string item;
            keys.exit_directions.clear();
            while (std::getline(list,item,',')) {
                auto key = parse_key(item);
                if (keys.exit_directions.size() >= 16 ||
                    std::find(keys.exit_directions.begin(),keys.exit_directions.end(),key) != keys.exit_directions.end())
                    throw std::runtime_error("Duplicate or excessive exit directions");
                keys.exit_directions.push_back(key);
            }
            has_directions = true;
            continue;
        }
        auto key = parse_key(line.substr(split+1));
        // Legacy ToggleMeditation is accepted as an entry-only alias.
        if ((name == "ENTERMEDITATION" || name == "TOGGLEMEDITATION") && !has_enter) { keys.enter = key; has_enter = true; }
        else if (name == "ACCELERATE" && !has_accelerate) { keys.accelerate = key; has_accelerate = true; }
        else throw std::runtime_error("Unknown or duplicate INI key");
    }
    if (!has_enter || !has_accelerate) throw std::runtime_error("Entry and acceleration bindings are required");
    if (keys.enter == keys.accelerate ||
        std::find(keys.exit_directions.begin(),keys.exit_directions.end(),keys.enter) != keys.exit_directions.end() ||
        std::find(keys.exit_directions.begin(),keys.exit_directions.end(),keys.accelerate) != keys.exit_directions.end())
        throw std::runtime_error("Entry, acceleration and exit bindings must not overlap");
    return keys;
}
// Poll at most twice a second using the bridge's unscaled monotonic clock.
// A valid change must cancel active meditation and resynchronize held keys.
class ConfigFile {
public:
    explicit ConfigFile(std::filesystem::path path) : path_(std::move(path)) {}
    bool poll(double now) {
        if (now < next_poll_) return false;
        next_poll_ = now + 0.5;
        try {
            std::ifstream stream(path_, std::ios::binary);
            if (!stream) throw std::runtime_error("Cannot read config.ini");
            std::string data(16385, '\0');
            stream.read(data.data(), static_cast<std::streamsize>(data.size()));
            data.resize(static_cast<size_t>(stream.gcount()));
            if (stream.bad()) throw std::runtime_error("Failed reading config.ini");
            auto proposed = parse_config(data);
            const bool changed = !(proposed == keys_);
            keys_ = proposed; valid_ = true; error_.clear();
            return changed;
        } catch (const std::exception& ex) {
            error_ = ex.what(); // Keep previous good configuration.
            return false;
        }
    }
    const Keys& keys() const { return keys_; }
    bool valid() const { return valid_; } // Initial invalid config must disable activation.
    const std::string& error() const { return error_; }
private:
    std::filesystem::path path_;
    Keys keys_;
    bool valid_ = false;
    double next_poll_ = -1;
    std::string error_;
};
} // namespace meditation
