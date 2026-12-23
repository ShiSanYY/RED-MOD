#pragma once
#include <array>
#include <atomic>
#include <cstdint>
#include <cstring>

namespace meditation::sequence_observer {
using Address = std::uintptr_t;
using Request = std::array<std::uint8_t, 0x70>;
using Submit = Address (*)(Address, Address, Address, Address);
struct Record {
    std::uint64_t serial{}, tick{};
    std::uint32_t thread{}, result_code{};
    Address caller{}, manager{}, actor{}, output{}, request{}, bindings{}, returned{};
    Request before{}, after{};
    std::array<std::uint8_t,16> binding_header{};
    std::array<std::uint8_t,96> binding_records{};
    std::uint32_t binding_count{};
    bool bindings_read{};
    bool after_read{}, result_read{};
};

template<class Memory> bool read_bindings(Memory& memory, Address bindings, Record& record) noexcept {
    record.binding_count=0;
    if (!bindings) {record.bindings_read=true;return true;}
    if (!memory.read(bindings,record.binding_header.data(),record.binding_header.size())) return false;
    Address vector{};std::uint32_t count{},capacity{};
    std::memcpy(&vector,record.binding_header.data(),8);
    std::memcpy(&count,record.binding_header.data()+8,4);
    std::memcpy(&capacity,record.binding_header.data()+12,4);
    if (count>8 || capacity<count || capacity>65536) return false;
    if (count&&!memory.read(vector,record.binding_records.data(),count*12)) return false;
    std::array<std::uint8_t,16> after{};
    if (!memory.read(bindings,after.data(),after.size()) || after!=record.binding_header) return false;
    record.binding_count=count;record.bindings_read=true;return true;
}

// Slots are never reused. The hook performs no allocation, file I/O or waits.
// Only the producer owning a slot writes it; the worker reads published slots.
template<unsigned Capacity,class Value=Record> class Records {
    struct Slot { std::atomic<unsigned> state{}; Value data{}; };
    std::array<Slot, Capacity> slots{};
    std::atomic<unsigned> next{};
public:
    static constexpr unsigned unavailable = Capacity;
    unsigned reserve() noexcept {
        unsigned index = next.load(std::memory_order_relaxed);
        while (index < Capacity) {
            if (next.compare_exchange_weak(index,index+1,std::memory_order_relaxed)) return index;
        }
        return unavailable;
    }
    Value& writable(unsigned index) noexcept { return slots[index].data; }
    void publish(unsigned index) noexcept { slots[index].state.store(1,std::memory_order_release); }
    const Value* ready(unsigned index) const noexcept {
        return slots[index].state.load(std::memory_order_acquire)==1 ? &slots[index].data : nullptr;
    }
    void consumed(unsigned index) noexcept { slots[index].state.store(2,std::memory_order_release); }
};

template<class Memory> bool eligible(Memory& memory, Address base, Address manager,
                                      Address request, Record& record) noexcept {
    Address world{}, actors{}, user{}, actor{}, table{}, component{}, owner{}, vtable{};
    auto pointer = [&](Address address, Address& value) { return memory.read(address,&value,sizeof(value)); };
    if (!pointer(base+0x6d69190,world) || !pointer(world+0x30,actors)
        || !pointer(actors+0x58,user) || !pointer(user+0xd8,actor)
        || !pointer(actor,vtable) || vtable!=base+0x5585c40
        || !pointer(actor+0x68,table) || !pointer(table+21*8,component)
        || !pointer(component,vtable) || vtable!=base+0x55c3ee8
        || !pointer(component+0x18,owner) || owner!=manager
        || !pointer(manager,vtable) || vtable!=base+0x55c9720
        || !pointer(manager+0x18,owner) || owner!=actor
        || !memory.read(request,record.before.data(),record.before.size())) return false;
    // Observed stage type 08 / definition category 04. This alone does not
    // identify sword dance: the external sequence capture must confirm it.
    if (record.before[0x10]!=8 || record.before[0x11]!=4) return false;
    std::uint32_t actor_id{};
    if (!memory.read(actor+0x60,&actor_id,sizeof(actor_id))) return false;
    std::uint32_t request_actor{};
    std::memcpy(&request_actor,record.before.data(),sizeof(request_actor));
    if (actor_id!=request_actor) return false;
    Address check{};
    if (!pointer(user+0xd8,check) || check!=actor || !pointer(actor+0x68,check) || check!=table
        || !pointer(component+0x18,check) || check!=manager
        || !pointer(manager+0x18,check) || check!=actor
        || !pointer(base+0x6d69190,check) || check!=world) return false;
    record.actor=actor;
    return true;
}

template<class Memory> Address forward(Submit next, Memory& memory, Record& record,
                                       Address manager, Address output, Address request, Address bindings) {
    // Same arguments, caller thread and return value. No retry, retained game
    // reference, constructed request, or catch that might call the game twice.
    const auto result = next(manager,output,request,bindings);
    record.returned=result;
    record.after_read=memory.read(request,record.after.data(),record.after.size());
    record.result_read=memory.read(output,&record.result_code,sizeof(record.result_code));
    return result;
}
} // namespace meditation::sequence_observer
