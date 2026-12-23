#include "completion_policy.hpp"
#include <cassert>
#include <iostream>
int main(){
 jineng::CompletionNotice n;
 assert(!n.eligible(4,true,false)); // Already maxed save stays silent.
 n.observe(3);assert(!n.eligible(4,true,false)); // Sending is not upgrading.
 n.observe(1);
 for(unsigned result:{0u,1u,2u,3u,5u})assert(!n.eligible(result,true,false));
 assert(!n.eligible(4,false,false));assert(!n.eligible(4,true,true));
 assert(n.eligible(4,true,false)); // Failed thread creation must not consume notification.
 assert(n.eligible(4,true,false));n.started();
 for(unsigned i=0;i<100;++i)assert(!n.eligible(4,true,false));
 n.reset();assert(!n.eligible(3,true,false));assert(!n.eligible(4,true,false));
 n.observe(1);assert(n.eligible(4,true,false));
 std::cout<<"PASS: completion only, foreground deferral, single popup, failed creation retry, new context reset\n";
}
