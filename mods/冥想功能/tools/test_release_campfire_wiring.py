"""Regression for the prepared-sit branch bypassing the campfire request.

Checks the real release include chain, then compiles the actual shared function
body against fake native submission results. Does not run or change the game.
"""
from pathlib import Path
import re, subprocess, sys

src, out, zig = map(Path, sys.argv[1:])
visited = set()
def includes(path):
    if path in visited: return ''
    visited.add(path)
    text = path.read_text(encoding='utf8')
    for name in re.findall(r'^#include "([^"]+)"', text, re.M):
        child = src / name
        if child.exists(): text += '\n' + includes(child)
    return text

chain = includes(src / 'release_runtime.cpp')
assert '#define SEQUENCE_IMMEDIATE_SIT' in chain
immediate = (src / 'sequence_immediate_sit.inl').read_text(encoding='utf8')
assert 'record.submission=submit_dance(context);' in immediate
assert 'trial::submit(' not in immediate
runtime = (src / 'sequence_full_trial_runtime.cpp').read_text(encoding='utf8')
assert runtime.count('trial::submit(') == 1
start = runtime.index('trial::Submission submit_dance(')
end = runtime.index('\n}', start) + 2
body = runtime[start:end]
test = r'''
#include <cassert>
#include <cstdint>
using Address=std::uintptr_t;
namespace trial {
struct Context {};
struct Submission {bool submit_called; unsigned result; bool output_matches;};
using NewKey=void(*)();
Submission result{}; bool returned{}; unsigned calls{};
Submission submit(NewKey,void(*)(),const Context&){++calls;returned=true;return result;}
}
Address image_base{};
void tracked_submit(){}
namespace campfire_native {
unsigned calls{};
void request(){assert(trial::returned);++calls;}
}
''' + body + r'''
int main(){
    trial::Context context;
    for(bool called:{false,true})for(unsigned code:{0u,1u,0xffffffffu})for(bool matched:{false,true}){
        trial::result={called,code,matched};trial::returned=false;trial::calls=0;campfire_native::calls=0;
        const auto actual=submit_dance(context);
        assert(trial::calls==1);
        assert(actual.submit_called==called&&actual.result==code&&actual.output_matches==matched);
        assert(campfire_native::calls==unsigned(called&&code==0&&matched));
    }
}
'''
test = '#include <initializer_list>\n' + test
out.mkdir(parents=True, exist_ok=True)
cpp = out/'campfire_wiring_test.cpp'; cpp.write_text(test,encoding='utf8')
exe = out/'campfire_wiring_test.exe'
subprocess.run([str(zig),'c++','-std=c++23','-Wall','-Wextra','-Werror',str(cpp),'-o',str(exe)],check=True)
subprocess.run([str(exe)],check=True)
print('PASS: release prepared-sit path calls shared submit; 12 native result cases; request only after confirmed success')
