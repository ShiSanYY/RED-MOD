from pathlib import Path
M=Path(__file__).resolve().parents[1]
p=M/'tests/f10-transition/leaf_filter_tests.cpp';s=(M/'tests/leaf_filter_tests.cpp').read_text('utf8')
s='#define SEQUENCE_REPEATABLE\n#include "shared_entry.hpp"\n'+s
s=s.replace('std::atomic<unsigned> owned_key{};','std::atomic<unsigned> owned_key{};\nmeditation::SharedEntry gate;')
needle='    owned_key.store(0);refused();owned_key.store(1);'
assert needle in s
s=s.replace(needle,'''    owned_key.store(0);refused();
    check(gate.request(meditation::Entry::direct_sit,1,0));refused();
    check(gate.take(1)==1);c.r9=chars;leaf_filter_adjust(c);check(c.r9==0&&leaf_filter_suppressed.load()==2);
    leaf_filter_suppressed.store(1);check(gate.finish_cycle());refused();
    check(gate.request(meditation::Entry::action,2,2));check(gate.take(3)==2);refused();check(gate.finish_cycle());
    owned_key.store(1);''')
p.write_text(s,encoding='utf8')
s=(M/'tools/build_direct_sit.py').read_text('utf8').replace('direct-sit-1.6.0','f10-transition-1.6.2').replace("'version':'1.6.0'","'version':'1.6.2'")
s=s.replace("MOD/'tests/leaf_filter_tests.cpp'","MOD/'tests/f10-transition/leaf_filter_tests.cpp'")
(M/'tools/build_f10_transition.py').write_text(s,encoding='utf8')
