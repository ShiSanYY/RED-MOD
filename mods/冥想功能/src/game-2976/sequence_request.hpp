#pragma once
#include <array>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <cstring>
#include <optional>
#include <string_view>

namespace meditation::sequence_request {
// Offsets/widths follow F1A9680's serializer and B84C10's binding decoder.
// This is a byte layout, not a public engine API or a lifetime guarantee.
struct Fields {
    std::uint32_t actor;
    std::array<std::uint8_t,4> padding04;
    std::uint64_t stage_key;
    std::uint8_t stage_type, definition_category;
    std::array<std::uint8_t,6> padding12;
    std::uint64_t definition_key;
    std::uint32_t name_hash, field24;
    std::array<float,3> position;
    float angle;
    std::uint32_t field38, transform_actor, field40;
    std::uint8_t field44;
    std::array<std::uint8_t,3> padding45;
    float field48;
    std::int32_t field4c;
    std::uint16_t instance;
    std::array<std::uint8_t,2> padding52;
    std::uint32_t field54, field58;
    std::array<std::uint8_t,4> padding5c;
    std::uint64_t field60;
    std::uint8_t field68;
    std::array<std::uint8_t,7> padding69;
};
static_assert(sizeof(Fields)==0x70);
static_assert(offsetof(Fields,stage_key)==8 && offsetof(Fields,definition_key)==0x18);
static_assert(offsetof(Fields,position)==0x28 && offsetof(Fields,angle)==0x34);
static_assert(offsetof(Fields,field44)==0x44 && offsetof(Fields,instance)==0x50);
static_assert(offsetof(Fields,field60)==0x60 && offsetof(Fields,field68)==0x68);
struct Binding {
    std::uint32_t slot, actor;
    std::uint8_t type, flag09, flag0a, padding0b;
};
static_assert(sizeof(Binding)==12 && offsetof(Binding,type)==8);
struct BindingView { const Binding* data; std::uint32_t count, capacity; };
static_assert(sizeof(BindingView)==16);
using Bytes=std::array<std::uint8_t,0x70>;

inline Fields decode(const Bytes& bytes) noexcept {
    Fields value{};std::memcpy(&value,bytes.data(),sizeof(value));return value;
}
inline Bytes encode(Fields value) noexcept {
    // Never carry historical stack residue into a new request.
    value.padding04={};value.padding12={};value.padding45={};
    value.padding52={};value.padding5c={};value.padding69={};
    Bytes result{};std::memcpy(result.data(),&value,sizeof(value));return result;
}
struct Definition {
    std::uint64_t key;
    std::uint32_t name_hash, slot;
    std::string_view verified_name;
};
struct FreshContext {
    std::uint32_t actor;
    // Must come from 1EBF300 in the current call context, never our own counter.
    std::uint64_t engine_stage_key;
    std::array<float,3> position;
    float angle;
};
struct Prepared {
    Fields fields{};
    Binding binding{};
    // Build a view at the call site. No self-pointer survives a copy/move.
    BindingView bindings() const noexcept { return {&binding,1,1}; }
    Bytes bytes() const noexcept { return encode(fields); }
};
inline bool known_dance_name(std::string_view name) noexcept {
    constexpr std::string_view actions[]={"cd_seq_skill_learned_basic","cd_seq_skill_learned_mp","cd_seq_skill_learned_hp","cd_seq_skill_learned_sp","cd_seq_skill_learned_basic_01","cd_seq_skill_learned_mana_01","cd_seq_skill_learned_basic_02","cd_seq_skill_learned_mana_02","cd_seq_skill_learned_basic_03","cd_seq_skill_learned_mana_03","cd_seq_skill_learned_basic_04"};
    for(auto action:actions)if(name==action)return true;
    constexpr std::string_view stem="cd_seq_skill_learned_sword";
    return name==stem || (name.size()==stem.size()+3 && name.substr(0,stem.size())==stem
        && name[stem.size()]=='_' && name[stem.size()+1]=='0'
        && name.back()>='1' && name.back()<='4');
}
inline std::optional<Prepared> prepare(const Definition& definition,const FreshContext& current) noexcept {
    // Local stage keys include the owning actor in the high half (DB26520).
    // Reject server-origin keys and a stage key generated for another actor.
    if(!current.actor || !definition.key || !definition.name_hash || !definition.slot
        || definition.slot!=0x20000001 || !known_dance_name(definition.verified_name)
        || std::uint32_t(current.engine_stage_key>>32)!=current.actor
        || !(current.engine_stage_key&0x1fffffffu) || !std::isfinite(current.angle)) return {};
    for(float coordinate:current.position) if(!std::isfinite(coordinate)) return {};
    Prepared out{};
    out.fields.actor=current.actor;out.fields.stage_key=current.engine_stage_key;
    out.fields.stage_type=8;out.fields.definition_category=4;
    out.fields.definition_key=definition.key;out.fields.name_hash=definition.name_hash;
    out.fields.position=current.position;out.fields.angle=current.angle;
    out.fields.transform_actor=current.actor;
    // Defaults are from the native 9DC1DA0/B84C10 constructors. Their complete
    // behavior with a locally generated key still requires a game trial.
    out.fields.field4c=0x7fffffff;out.fields.instance=0xffff;
    out.fields.field60=0xffffffffffffffffull;out.fields.field68=0xd;
    out.binding={definition.slot,current.actor,5,0,0,0};
    return out;
}
} // namespace meditation::sequence_request
