#include "startup_retry.hpp"
#include <cstdlib>
#include <cstdio>
void check(bool ok){if(!ok)std::abort();}
int main(){
 unsigned calls=0,pauses=0,last=0;
 auto a=survival::prepare_retry<int>([]{return true;},[&]{++calls;return std::pair<std::optional<int>,unsigned>{calls<3?std::nullopt:std::optional<int>{5},calls<3?2000u:0u};},[&](unsigned,unsigned e){last=e;},[&]{++pauses;});
 check(a&&*a==5&&calls==3&&pauses==2&&last==0);
 calls=pauses=0;
 auto b=survival::prepare_retry<int>([]{return true;},[&]{++calls;return std::pair<std::optional<int>,unsigned>{std::nullopt,2000};},[&](unsigned,unsigned e){last=e;},[&]{++pauses;});
 check(!b&&calls==10&&pauses==9&&last==2000);
 calls=pauses=0;
 auto d=survival::prepare_retry<int>([&]{return calls==0;},[&]{++calls;return std::pair<std::optional<int>,unsigned>{5,1014};},[&](unsigned,unsigned e){last=e;},[&]{++pauses;});
 check(!d&&calls==1&&pauses==1&&last==90000);
 std::puts("Retry tests passed: transient recovery, bounded permanent failure, changed bytes stop.");
}
