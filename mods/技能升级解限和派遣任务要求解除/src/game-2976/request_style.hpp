#pragma once
#include "policy.hpp"
namespace jineng {
// 2850: 236aeb0 reason mapping; 208af80 accepts reason22 without a style.
// Read the requested LEVEL, since one skill can change learning styles by level.
template<class M> bool learning_reason(M& m,A root,unsigned level,unsigned cap,unsigned char& reason){
 A levels{},records{};unsigned count{},capacity{};
 if(!level||level>cap||!ptr(m,root+0x88,levels))return false;
 A entry=levels+(level-1)*0xe8;
 if(!ptr(m,entry+0x78,records)||!read(m,entry+0x80,count)
  ||!read(m,entry+0x84,capacity)||!count||count>capacity||capacity>32)return false;
 unsigned mask=0;
 for(unsigned i=0;i<count;++i){unsigned char style{};
  if(!read(m,records+i*0x58+0x44,style)||style>5||style==4)return false;
  mask|=1u<<style;
 }
 if(mask&(1u<<3))reason=19;
 else if(mask&(1u<<5))reason=20;
 else if(mask&(1u<<1))reason=14;
 else if(mask&(1u<<2))reason=15;
 else if(mask==1)reason=22; // Native scripted grant for non-manual skill definitions.
 else return false;
 return true;
}
}
