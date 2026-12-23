#pragma once
#include "campfire_lifetime.hpp"
#include <mutex>

namespace meditation::campfire {
// An active native descriptor/ScopeAttacher must pin the actor for the whole
// registration. No engine calls are made while this mutex is held. Register
// before publishing; retire after native detachment and BEFORE releasing the
// last pinned reference, so a recycled address cannot suppress another actor.
class SaveGuard {
    mutable std::mutex mutex_;
    Identity owned_{};
    std::uint32_t entity_{};
public:
    bool protect(Identity identity,std::uint32_t entity) {
        if(!identity.valid() || !entity)return false;
        const std::lock_guard lock(mutex_);
        if(owned_.valid())return owned_==identity && entity_==entity;
        owned_=identity;entity_=entity;return true;
    }
    bool suppress(std::uintptr_t actor,std::uint32_t entity) const {
        const std::lock_guard lock(mutex_);
        return owned_.valid() && owned_.reference==actor && entity_==entity;
    }
    bool retire(Identity identity) {
        const std::lock_guard lock(mutex_);
        if(owned_!=identity || !identity.valid())return false;
        owned_={};entity_=0;return true;
    }
};
}
