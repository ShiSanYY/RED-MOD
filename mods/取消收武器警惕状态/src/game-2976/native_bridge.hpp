#pragma once
#include <cstddef>
#include <cstdint>
#include <cstring>
namespace alert {
// Layout shared with native_bridge.S; stack belongs exclusively to the bridge.
// Native return address, home space and fifth argument are read-only.
struct BridgeFrame {
    std::uint8_t shadow[0x20];
    std::uint8_t fx[0x200];
    std::uint8_t ymm[16][32];
    std::uint32_t last_error;
    std::uint32_t padding0;
    std::uint64_t resume;
    std::uint8_t padding[0x10];
    std::uint64_t r15,r14,r13,r12,r11,r10,r9,r8,rdi,rsi,rbp,rbx,rdx,rcx,rax,flags;
    std::uint64_t return_address,home[4],fifth;
    float scalar(unsigned reg) const noexcept {float value;std::memcpy(&value,ymm[reg],4);return value;}
    void scalar(unsigned reg,float value) noexcept {std::memcpy(ymm[reg],&value,4);}
};
static_assert(offsetof(BridgeFrame,fx)==0x20);
static_assert(offsetof(BridgeFrame,ymm)==0x220);
static_assert(offsetof(BridgeFrame,last_error)==0x420);
static_assert(offsetof(BridgeFrame,r15)==0x440);
static_assert(offsetof(BridgeFrame,r9)==0x470);
static_assert(offsetof(BridgeFrame,rcx)==0x4a8);
static_assert(offsetof(BridgeFrame,return_address)==0x4c0);
static_assert(offsetof(BridgeFrame,fifth)==0x4e8);
}
extern "C" void alert_bridge_entry();
extern "C" void* alert_original_entry;
extern "C" void alert_before_step(alert::BridgeFrame*) noexcept;


static_assert(offsetof(alert::BridgeFrame,resume)==0x428);
