#pragma once
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <stdexcept>

namespace meditation::native {

// The 0x98 request observed at 2CC6F10/2DABD90, NOT the 0x78 action request.
// Unknown fields retain their original bytes. Never serialize this as a file.
struct ClipBinding {
    void* name_space = nullptr;
    std::uint32_t name_key = 0;
    std::uint32_t padding = 0;
    void* resource = nullptr;
};
struct Request98 {
    std::int8_t channel = -1;
    std::uint8_t padding01[7]{};
    ClipBinding clip;
    std::uint8_t source_group = 0xff;
    std::uint8_t padding21[3]{};
    std::uint32_t source_id = 0xffffffffu;
    float rate = 1, start = 0, end = -1, current = 0, previous = 0, parameter3c = -1;
    std::uint8_t flags40[5]{};
    std::uint8_t padding45[3]{};
    std::uint8_t parameters48[0x28]{};
    void* reference70 = nullptr;
    std::uint8_t flag78 = 0;
    std::uint8_t padding79[7]{};
    void* reference80 = nullptr;
    std::uint8_t flag88 = 0;
    std::uint8_t padding89[7]{};
    std::uint32_t record_id = 0xffffffffu;
    std::uint8_t padding94[4]{};
};
static_assert(sizeof(void*) == 8, "Only the verified x64 request layout is supported");
static_assert(sizeof(ClipBinding) == 0x18 && sizeof(Request98) == 0x98);
static_assert(offsetof(Request98, clip) == 8 && offsetof(ClipBinding, resource) == 0x10);
static_assert(offsetof(Request98, source_group) == 0x20 && offsetof(Request98, source_id) == 0x24);
static_assert(offsetof(Request98, rate) == 0x28 && offsetof(Request98, end) == 0x30);
static_assert(offsetof(Request98, current) == 0x34 && offsetof(Request98, previous) == 0x38);
static_assert(offsetof(Request98, flags40) == 0x40 && offsetof(Request98, parameters48) == 0x48);
static_assert(offsetof(Request98, reference70) == 0x70 && offsetof(Request98, reference80) == 0x80);
static_assert(offsetof(Request98, record_id) == 0x90);

// Populate only after version/code verification, on the existing native submit
// call's thread. This file neither installs a hook nor attaches to a process.
struct RequestApi {
    void* empty_name = nullptr; // Verified game singleton, RVA 692A4C0.
    Request98* (*copy)(Request98*, const Request98*) = nullptr; // 3F7560
    void** (*assign_name)(void**, void* const*) = nullptr;      // 40BE00
    void** (*assign_reference)(void**, void* const*) = nullptr; // 404780
    std::uint32_t (*release_reference)(void**) = nullptr;      // 384A00
    void (*release_name)(void**) = nullptr;                    // 38E940
    bool valid() const {
        return empty_name && copy && assign_name && assign_reference
            && release_reference && release_name;
    }
};

// Freshly resolved borrowed handles. Their owner must remain alive for the
// duration of submit_clip_trial; never store a probe's old addresses here.
struct SelectedClip {
    void* name_space = nullptr;
    void* resource = nullptr;
    std::uint32_t name_key = 0;
    float duration = 0;
};

class OwnedRequestCopy {
public:
    OwnedRequestCopy(const RequestApi& api, const Request98& source) : api_(api) {
        if (!api.valid() || !source.clip.name_space)
            throw std::invalid_argument("Native name/reference API unavailable");
        // A zero name pointer is INVALID: 40BE00 reads old_name+10. Seed the
        // game's empty-name singleton before invoking its copy assignment.
        request_.clip.name_space = api_.empty_name;
        api_.copy(&request_, &source);
    }
    OwnedRequestCopy(const OwnedRequestCopy&) = delete;
    OwnedRequestCopy& operator=(const OwnedRequestCopy&) = delete;
    OwnedRequestCopy(OwnedRequestCopy&&) = delete;
    OwnedRequestCopy& operator=(OwnedRequestCopy&&) = delete;
    ~OwnedRequestCopy() {
        // Mirrors the caller's cleanup of every owned member, including +70
        // and the namespace string, which 2DA77B0 alone does not release.
        api_.release_reference(&request_.reference80);
        api_.release_reference(&request_.reference70);
        api_.release_reference(&request_.clip.resource);
        api_.release_name(&request_.clip.name_space);
    }
    Request98& get() { return request_; }
    void replace(const SelectedClip& target) {
        api_.assign_name(&request_.clip.name_space, &target.name_space);
        api_.assign_reference(&request_.clip.resource, &target.resource);
        request_.clip.name_key = target.name_key;
        request_.rate = 1;
        request_.start = request_.current = request_.previous = 0;
        request_.end = target.duration;
        request_.flags40[1] = 0; // Same non-loop value as the recorded ing/end requests.
        request_.record_id = 0xffffffffu; // Let the native submit allocate a new ID.
    }
private:
    const RequestApi& api_;
    Request98 request_{};
};

enum class TrialStatus { PassedThrough, SubmittedReplacement, NativeRejected };
struct TrialResult {
    TrialStatus status;
    std::uint32_t native_result;
    // SubmittedReplacement means the original function received this request;
    // it does NOT establish Started, NaturalEnd, Released, or visible playback.
};

// Small trial primitive for the future 2CC6F10 wrapper. The caller must verify
// current player/world, a normal idle source, a fresh loaded target, and native
// thread ownership before setting eligible. No remote-thread game calls.
// Auxiliary references are refused until their per-clip meaning is recovered.
template<class OriginalSubmit>
TrialResult submit_clip_trial(const RequestApi& api, bool eligible,
    const Request98& source, const SelectedClip& target, OriginalSubmit&& original) {
    const bool supported = eligible && api.valid() && source.channel >= 0 && source.channel <= 1
        && source.clip.name_space && source.clip.resource && !source.reference70 && !source.reference80
        && source.flags40[0] == 0 && source.flags40[1] == 0 && source.flags40[2] == 0
        && source.flags40[3] == 0 && source.flags40[4] == 0
        && target.name_space && target.resource && target.name_key != 0
        && std::isfinite(target.duration) && target.duration > 0 && target.duration <= 10;
    if (!supported)
        return {TrialStatus::PassedThrough, original(source)};
    OwnedRequestCopy copy(api, source);
    copy.replace(target);
    const auto result = original(copy.get());
    return {result == 0xffffffffu ? TrialStatus::NativeRejected : TrialStatus::SubmittedReplacement, result};
}
} // namespace meditation::native
