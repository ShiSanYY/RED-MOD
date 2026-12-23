#include "hand_scope.hpp"
#include <array>
#include <cassert>
#include <cstring>
#include <map>
int main(){
 using namespace bijiaonei;using A=std::uintptr_t;
 std::map<A,A> memory{{0x108,0x200},{0x268,0x300},{0x340,0x400},{0x530,0x600},{0x600,0x700},{0x708,0x828},{0x8a0,0x900}};
 auto read=[&](A p,void* out,size_t n){auto it=memory.find(p);if(it==memory.end()||n!=8)return false;std::memcpy(out,&it->second,8);return true;};
 assert(hand_appearance_node(0x100,read)==0x900);
 for(auto [p,value]:memory){memory[p]=0;assert(hand_appearance_node(0x100,read)==0);memory[p]=value;}
 memory[0x708]=0x18;assert(hand_appearance_node(0x100,read)==0);memory[0x708]=0x828;
 memory[0xa00]=0x200;memory[0x338]=0x100;
 assert(event_appearance_node(0xa00,read)==0x900);
 memory[0xa00]=0;assert(event_appearance_node(0xa00,read)==0);memory[0xa00]=0x200;
 memory[0x108]=0x123;assert(event_appearance_node(0xa00,read)==0);memory[0x108]=0x200;
 for(auto c:{Character::kliff,Character::damiane,Character::oongka}){
  assert(hand_path_allowed(c,0xa5cd8a));assert(hand_path_allowed(c,0x6c47ba));assert(!hand_path_allowed(c,0x92315a));assert(!hand_path_allowed(c,0x2bbc8e3));
  HandScope scope(c);assert(hand_character==c);assert(current_scope==Character::unknown);
  {HandScope unknown(Character::unknown);assert(!hand_path_allowed(hand_character,0xa5cd8a));assert(!hand_path_allowed(hand_character,0x6c47ba));}
  assert(hand_character==c);
 }
 assert(hand_character==Character::unknown);assert(!hand_path_allowed(hand_character,0x92315a));
}
