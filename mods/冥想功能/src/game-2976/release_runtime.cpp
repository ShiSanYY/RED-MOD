// Development, not delivered: integrated native campfire, repeated meditation, game-day cleanup.
#define SEQUENCE_RELEASE
#define SEQUENCE_ROTATING_DANCE
#ifndef MEDITATION_NPC_FACTOR
#define MEDITATION_NPC_FACTOR 15
#endif
#include "release_host.hpp"
#include "meditation_leaf_filter.hpp"
#include "sequence_equipment_v10_runtime.cpp"
static_assert(meditation::npc_speed::factor==15.f);
static_assert(meditation::environment_speed::factor==8.f);
