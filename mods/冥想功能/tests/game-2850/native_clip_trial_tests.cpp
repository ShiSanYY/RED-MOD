#include "native_clip_trial.hpp"
#include <cstring>
#include <iostream>
#include <limits>
#include <memory>
#include <type_traits>
#ifdef TRIAL_REAL_HOOK
#include "safetyhook.hpp"
#include <windows.h>
#endif

using namespace meditation::native;
namespace {
struct Ref { int count; };
Ref empty{-1}, old_name{1}, new_name{1}, old_clip{1}, sit_clip{1}, extra70{1}, extra80{1};
int native_copies = 0;
void require(bool value, const char* message) {
    if (!value) throw std::runtime_error(message);
}
void retain(void* ref) {
    if (ref && static_cast<Ref*>(ref)->count >= 0) ++static_cast<Ref*>(ref)->count;
}
std::uint32_t release(void** slot) {
    auto* ref = static_cast<Ref*>(*slot);
    *slot = nullptr;
    if (!ref) return 0;
    require(ref->count > 0, "invalid reference release");
    return static_cast<std::uint32_t>(--ref->count);
}
void release_name(void** slot) {
    require(*slot != nullptr, "native string cleanup cannot accept null");
    auto* ref = static_cast<Ref*>(*slot);
    if (ref->count >= 0) {
        require(ref->count > 0, "invalid name release");
        --ref->count;
    }
    *slot = &empty;
}
void** assign_name(void** dst, void* const* src) {
    require(*dst && *src, "40BE00 requires initialized name pointers");
    retain(*src);
    release_name(dst);
    *dst = *src;
    return dst;
}
void** assign_ref(void** dst, void* const* src) {
    if (*dst != *src) {
        release(dst);
        *dst = *src;
        retain(*dst);
    }
    return dst;
}
Request98* copy_request(Request98* dst, const Request98* src) {
    ++native_copies;
    void* name = dst->clip.name_space;
    void* clip = dst->clip.resource;
    void* ref70 = dst->reference70;
    void* ref80 = dst->reference80;
    assign_name(&name, &src->clip.name_space);
    assign_ref(&clip, &src->clip.resource);
    assign_ref(&ref70, &src->reference70);
    assign_ref(&ref80, &src->reference80);
    *dst = *src;
    dst->clip.name_space = name;
    dst->clip.resource = clip;
    dst->reference70 = ref70;
    dst->reference80 = ref80;
    return dst;
}
RequestApi api{&empty, copy_request, assign_name, assign_ref, release, release_name};
Request98 source() {
    Request98 value;
    value.channel = 0;
    value.clip = {&old_name, 0x687aaa19u, 0, &old_clip};
    value.source_group = 1;
    value.source_id = 0x11223344;
    value.rate = 1.25f;
    value.start = 0.1f; value.current = 1; value.previous = 0.9f; value.end = 3;
    value.record_id = 0x12345678;
    value.parameters48[7] = 0xa5;
    return value;
}
SelectedClip target{&new_name, &sit_clip, 0x377b9c4du, 3.5000002f};
void balanced() {
    for (auto* ref : {&old_name, &new_name, &old_clip, &sit_clip, &extra70, &extra80})
        require(ref->count == 1, "leaked or over-released reference");
    require(empty.count == -1, "empty string singleton changed");
}
#ifdef TRIAL_REAL_HOOK
using FixtureSubmit = std::uint32_t(*)(void*, const Request98*);
FixtureSubmit fixture_original = nullptr;
bool fixture_armed = false;
volatile unsigned fixture_calls = 0;
void* fixture_owner = nullptr;
Request98 fixture_received{};
DWORD fixture_thread = 0;
__attribute__((noinline)) std::uint32_t fixture_submit(void* owner, const Request98* request) {
    fixture_calls = fixture_calls + 1;
    fixture_owner = owner; fixture_received = *request; fixture_thread = GetCurrentThreadId();
    return request->clip.name_key;
}
__attribute__((noinline)) std::uint32_t fixture_replacement(void* owner, const Request98* request) {
    return submit_clip_trial(api,fixture_armed,*request,target,[&](const Request98& actual) {
        return fixture_original(owner,&actual);
    }).native_result;
}
void real_hook_test() {
    auto incoming = source(); const auto before = incoming;
    int owner=42;
    FixtureSubmit volatile invoke=&fixture_submit;
    require(invoke(&owner,&incoming)==incoming.clip.name_key,"fixture baseline failed");
    auto made=safetyhook::InlineHook::create(&fixture_submit,&fixture_replacement,safetyhook::InlineHook::StartDisabled);
    require(bool(made),"real hook could not be constructed");
    auto hook=std::move(*made);
    fixture_original=hook.original<FixtureSubmit>();
    require(bool(hook.enable()),"real hook enable failed");
    require(invoke(&owner,&incoming)==incoming.clip.name_key,"disarmed hook changed request");
    fixture_armed=true;
    require(invoke(&owner,&incoming)==target.name_key,"selected clip did not reach real trampoline call");
    require(fixture_received.clip.resource==target.resource && fixture_received.end==target.duration,
        "real hooked function received wrong clip");
    require(fixture_thread==GetCurrentThreadId() && fixture_owner==&owner,"thread or owner changed");
    require(fixture_calls==3,"real hook duplicated original call");
    require(std::memcmp(&incoming,&before,sizeof incoming)==0,"real hook changed source");
    balanced();
    fixture_armed=false;
    require(bool(hook.disable()),"fixture hook restore failed");
    require(invoke(&owner,&incoming)==incoming.clip.name_key && fixture_calls==4,"restored function failed");
    std::cout << "Real inline hook: selected clip delivered through trampoline on caller thread; restore passed.\n";
}
#endif
}
int main() {
    static_assert(!std::is_copy_constructible_v<OwnedRequestCopy>);
    static_assert(!std::is_move_constructible_v<OwnedRequestCopy>);
    int tests = 0;
    try {
        {
            const auto incoming = source();
            const auto original_bytes = incoming;
            std::unique_ptr<OwnedRequestCopy> engine_retained;
            int calls = 0;
            auto result = submit_clip_trial(api, true, incoming, target, [&](const Request98& actual) {
                ++calls;
                require(&actual != &incoming, "must not mutate caller request");
                require(actual.clip.resource == &sit_clip && actual.clip.name_space == &new_name,
                        "selected resource and namespace must reach original submit");
                require(actual.clip.name_key == target.name_key && actual.end == target.duration,
                        "name key or native clip duration not replaced");
                require(actual.rate == 1 && actual.start == 0 && actual.current == 0 && actual.previous == 0,
                        "trial must start from the first frame at normal animation rate");
                require(actual.record_id == 0xffffffffu, "do not reuse the old native instance ID");
                require(actual.channel == incoming.channel && actual.source_group == incoming.source_group
                    && actual.source_id == incoming.source_id && actual.parameters48[7] == 0xa5,
                    "unrelated request fields changed");
                engine_retained = std::make_unique<OwnedRequestCopy>(api, actual);
                return 42u;
            });
            require(calls == 1 && result.native_result == 42 && result.status == TrialStatus::SubmittedReplacement,
                    "original submit must be called exactly once");
            require(std::memcmp(&incoming, &original_bytes, sizeof incoming) == 0, "source was changed");
            require(sit_clip.count == 2 && new_name.count == 2, "engine's retained copy was prematurely released");
            engine_retained.reset(); balanced(); ++tests;
        }
        {
            int calls = 0;
            auto result = submit_clip_trial(api, true, source(), target, [&](const Request98&) {
                ++calls; return 0xffffffffu;
            });
            require(calls == 1 && result.status == TrialStatus::NativeRejected, "native refusal must stay a refusal");
            balanced(); ++tests;
        }
        {
            bool caught = false;
            try {
                submit_clip_trial(api, true, source(), target, [](const Request98&) -> std::uint32_t {
                    throw std::runtime_error("owned test submit failure");
                });
            } catch (const std::runtime_error&) { caught = true; }
            require(caught, "test exception missing"); balanced(); ++tests;
        }
        {
            auto with_extra = source();
            with_extra.reference70 = &extra70; with_extra.reference80 = &extra80;
            { OwnedRequestCopy owned(api, with_extra);
              require(extra70.count == 2 && extra80.count == 2, "copy must hold all references"); }
            balanced(); ++tests;
        }
        {
            // Unknown/unsafe cases pass through intact and do not acquire references.
            for (int mode = 0; mode < 12; ++mode) {
                auto incoming = source(); auto selected = target; auto bindings = api;
                bool eligible = true;
                if (mode == 0) eligible = false;
                if (mode == 1) incoming.channel = -1;
                if (mode == 2) incoming.channel = 2;
                if (mode == 3) incoming.reference70 = &extra70;
                if (mode == 4) incoming.reference80 = &extra80;
                if (mode == 5) incoming.flags40[1] = 1;
                if (mode == 6) selected.resource = nullptr;
                if (mode == 7) selected.name_key = 0;
                if (mode == 8) selected.duration = std::numeric_limits<float>::quiet_NaN();
                if (mode == 9) selected.duration = 11;
                if (mode == 10) selected.duration = 0;
                if (mode == 11) bindings.empty_name = nullptr;
                const int before = native_copies;
                int calls = 0;
                auto result = submit_clip_trial(bindings, eligible, incoming, selected, [&](const Request98& actual) {
                    ++calls; require(&actual == &incoming, "pass-through request identity changed"); return 7u;
                });
                require(calls == 1 && native_copies == before && result.status == TrialStatus::PassedThrough,
                        "unsupported request must pass through once without native copying");
                balanced();
            }
            ++tests;
        }
        {
            auto incoming = source(); incoming.channel = 1;
            submit_clip_trial(api, true, incoming, target, [](const Request98& actual) {
                require(actual.channel == 1, "lower channel changed"); return 8u;
            });
            balanced(); ++tests;
        }
        std::cout << tests << "/6 native request trial tests passed (owned simulation only, no game calls).\n";
#ifdef TRIAL_REAL_HOOK
        real_hook_test();
#endif
    } catch (const std::exception& error) {
        std::cerr << "FAIL after " << tests << " tests: " << error.what() << '\n';
        return 1;
    }
    return 0;
}
