#pragma once
#include <array>
#include <atomic>
#include <cstdint>
namespace mounted {
// Single frame-thread producer and worker consumer. Full detection precedes
// writes, so unread records cannot be overwritten or torn.
template<unsigned Capacity> struct RecordQueue {
    using Record=std::array<std::uint64_t,12>;
    std::array<Record,Capacity> records{};
    std::atomic<std::uint64_t> write{},read{},dropped{};
    bool push(const Record& value){auto w=write.load(std::memory_order_relaxed);
        if(w-read.load(std::memory_order_acquire)>=records.size()){++dropped;return false;}
        records[w%records.size()]=value;write.store(w+1,std::memory_order_release);return true;
    }
    bool pop(Record& value){auto r=read.load(std::memory_order_relaxed);
        if(r==write.load(std::memory_order_acquire))return false;
        value=records[r%records.size()];read.store(r+1,std::memory_order_release);return true;
    }
};
using FrameTrace=RecordQueue<512>;
using PhaseTrace=RecordQueue<2048>;
}
