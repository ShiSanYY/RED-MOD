#pragma once
#include "backshield_policy.hpp"
#include <array>
#include <cstring>

namespace backshield {
using Address = std::uintptr_t;
struct Model {
    Address component{}, component_reference{}, entity{}, entity_reference{}, parent{}, root{};
    std::uint64_t scene_id{};
    std::uint16_t item{}, visual{};
    bool enabled{};
    float opacity{};
    std::array<char, 64> socket{}, pivot{};
};
template<class Memory> bool weak(Memory& m, Address ref, Address& object) {
    Address sub{}; std::uint8_t dead{};
    if (!m.read(ref + 8, &sub, 8) || sub < 0x10028 || sub >= 0x800000000000ULL
        || !m.read(sub + 0x15, &dead, 1) || dead) return false;
    object = sub - 0x28;
    return true;
}
template<class Memory> bool name(Memory& m, Address base, std::uint32_t key, std::array<char, 64>& out) {
    Address pool{}, strings{}, chars{}; std::uint32_t limit{}; std::uint16_t length{};
    if (!m.read(base + 0x6b4ed70, &pool, 8) || !m.read(pool + 0x54, &limit, 4)
        || limit > 0x30000 || key >= limit || !m.read(pool + 0x58, &strings, 8)
        || !m.read(strings + key * 16, &chars, 8) || !m.read(strings + key * 16 + 12, &length, 2)
        || !length || length >= out.size() || !m.read(chars, out.data(), length + 1) || out[length]) return false;
    return std::strlen(out.data()) == length;
}
template<class Memory> bool identity(Memory& m, Address base, const Model& s) {
    Address component{}, entity{}, vt{}; std::uint64_t id{};
    return weak(m, s.component_reference, component) && component == s.component
        && m.read(component, &vt, 8) && vt == base + 0x5a30c48
        && m.read(component + 0x60, &vt, 8) && vt == s.entity_reference
        && weak(m, s.entity_reference, entity) && entity == s.entity
        && m.read(entity, &vt, 8) && vt == base + 0x546c4b0
        && m.read(entity + 0x200, &id, 8) && id == s.scene_id;
}
template<class Memory> bool read(Memory& m, Address base, Address expected_actor, Model& out) {
    Address world{}, actors{}, user{}, actor{}, table{}, equip{}, control{}, catalog{}, rows{}, vt{}, member{}, owner{}, state{}, map{}, rootref{};
    std::uint32_t count{};
    auto p = [&](Address at, Address& value) { return m.read(at, &value, 8) && value >= 0x10000 && value < 0x800000000000ULL; };
    auto u = [&](Address at, std::uint32_t& value) { return m.read(at, &value, 4); };
    if (!p(base + 0x6c29760, world) || !p(world + 0x30, actors) || !p(actors + 0x58, user)
        || !p(user + 0xd8, actor) || actor != expected_actor || !p(actor, vt) || vt != base + 0x54748e8
        || !p(actor + 0x68, table) || !p(table + 0x38, equip) || !p(equip, vt) || vt != base + 0x54aaba8
        || !p(equip + 8, vt) || vt != actor || !p(table + 0x40, control) || !p(control + 8, vt) || vt != actor
        || !p(equip + 0x90, catalog) || !p(catalog + 8, rows) || !u(catalog + 0x10, count) || !count || count > 64) return false;
    Model s{}; unsigned found{};
    for (unsigned i = 0; i < count; ++i) {
        std::uint16_t slot{}, item{}, visual{};
        if (!m.read(rows + i * 0xd0 + 0xc8, &slot, 2) || !m.read(rows + i * 0xd0 + 8, &item, 2)
            || !m.read(rows + i * 0xd0 + 0x90, &visual, 2)) return false;
        if (slot == 1) { ++found; s.item = item; s.visual = visual; }
    }
    if (found != 1 || s.item != 5924 || s.visual != 5924) return false;
    if (!p(control + 0x130, member) || !p(member, owner) || !p(owner + 8, state)) return false;
    state -= 0x28;
    if (!p(state, vt) || vt != base + 0x5a24e58 || !p(state + 0x60, rootref) || !weak(m, rootref, s.root)
        || !p(s.root, vt) || vt != base + 0x546c4b0 || !p(state + 0xa0, map) || !p(map + 0x58, rows)
        || !u(map + 0x60, count) || !count || count > 64) return false;
    found = 0;
    for (unsigned i = 0; i < count; ++i) {
        struct Row { std::uint32_t key, pad; Address value; } row{};
        std::array<char, 64> label{};
        if (!m.read(rows + i * 16, &row, 16)) return false;
        if (!name(m, base, row.key, label) || std::string_view(label.data()) != "CD_MainWeapon_Shield_L") continue;
        ++found;
        Address alt{}, templ{}, parentref{};
        std::uint8_t enabled{};
        std::array<std::uint32_t, 2> sockets{};
        if (!m.read(row.value + 0x78, &alt, 8) || alt || !m.read(row.value + 0x30, &templ, 8)
            || !p(row.value + 0x28, s.component_reference) || !weak(m, s.component_reference, s.component)
            || !p(s.component + 0x60, s.entity_reference) || !weak(m, s.entity_reference, s.entity)
            || s.entity + 0x28 == templ || !p(s.entity + 0x80, parentref) || !weak(m, parentref, s.parent)
            || !m.read(s.entity + 0x200, &s.scene_id, 8) || !identity(m, base, s)
            || !m.read(s.entity + 0x258, sockets.data(), 8)
            || !name(m, base, sockets[0], s.socket) || !name(m, base, sockets[1], s.pivot)
            || !m.read(s.component + 0x58, &enabled, 1) || enabled > 1
            || !m.read(s.component + 0xf4, &s.opacity, 4) || !std::isfinite(s.opacity) || s.opacity < 0.f || s.opacity > 1.f) return false;
        s.enabled = enabled != 0;
    }
    if (found != 1 || !p(user + 0xd8, vt) || vt != actor || !p(control + 0x130, vt) || vt != member
        || !p(state + 0xa0, vt) || vt != map || !identity(m, base, s)) return false;
    out = s;
    return true;
}
}
