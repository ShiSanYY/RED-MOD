// 1.2.0-rc4: numeric keys and rotating dances only.
#define SEQUENCE_RELEASE
#define SEQUENCE_ROTATING_DANCE
#ifndef MEDITATION_NPC_FACTOR
#define MEDITATION_NPC_FACTOR 8
#endif
#include "release_host.hpp"
#include "sequence_equipment_v10_runtime.cpp"
static_assert(meditation::npc_speed::factor==8.f);
static_assert(meditation::environment_speed::factor==4.f);
