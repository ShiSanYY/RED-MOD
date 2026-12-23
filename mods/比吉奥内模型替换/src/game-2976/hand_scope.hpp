#pragma once
#include "scope.hpp"
#include <cstdint>
namespace bijiaonei {
// Reserved-slot equipment component -> actor -> appearance state -> attach node.
template<class Read> std::uintptr_t hand_appearance_node(std::uintptr_t equipment,Read read){
 std::uintptr_t actor{},table{},control{},member{},owner{},sub{},node{};
 if(!read(equipment+8,&actor,8)||!actor)return 0;
 if(!read(actor+0x68,&table,8)||!table||!read(table+0x40,&control,8)||!control||
    !read(control+0x130,&member,8)||!member||!read(member,&owner,8)||!owner||
    !read(owner+8,&sub,8)||sub<0x28||!read(sub-0x28+0xa0,&node,8))return 0;
 return node;
}
inline thread_local Character hand_character=Character::unknown;
// The fifth frame-event argument points to {actor, ..., flags}.
template<class Read> std::uintptr_t event_appearance_node(std::uintptr_t context,Read read){
 std::uintptr_t actor{},table{},equipment{},owner{};
 if(!read(context,&actor,8)||!actor||!read(actor+0x68,&table,8)||!table||
    !read(table+0x38,&equipment,8)||!equipment||!read(equipment+8,&owner,8)||owner!=actor)return 0;
 return hand_appearance_node(equipment,read);
}
class HandScope {
 Character previous_;
public:
 explicit HandScope(Character c):previous_(hand_character){hand_character=c;}
 ~HandScope(){hand_character=previous_;}
 HandScope(const HandScope&)=delete;
};
constexpr bool hand_path_allowed(Character who,std::uintptr_t caller){
 return who!=Character::unknown&&(caller==0xa5cdea||caller==0x6c481a);
}
}
