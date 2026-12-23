"""Preserve the licenses of the bundled hook/disassembler and compiler runtimes."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
dep=ROOT/'research/third_party/safetyhook-0.6.9'
zig=ROOT/'.venv/Lib/site-packages/ziglang'
parts=['Crimson Meditation 1.0.0 - third-party notices\n\nThe game executable and game assets are not distributed.\n']
parts.append('SafetyHook 0.6.9\nhttps://github.com/cursey/safetyhook\n\n'+(dep/'LICENSE').read_text())
for filename in ['Zydis.h','Zydis.c']:
    data=(dep/filename).read_text()
    # Preserve all distinct embedded permissive license notices, not just the
    # first amalgamated file header (Zydis and Zycore have different authors).
    import re
    for block in re.findall(r'/\*.*?\*/',data,re.S):
        if ('Permission is hereby granted' in block or 'Redistribution and use' in block) and block not in parts:
            parts.append(block)
for name,relative in [('Zig compiler runtime','LICENSE'),('LLVM libc++','lib/libcxx/LICENSE.TXT'),('LLVM libc++abi','lib/libcxxabi/LICENSE.TXT'),('LLVM libunwind','lib/libunwind/LICENSE.TXT'),('mingw-w64','lib/libc/mingw/COPYING')]:
    parts.append(name+'\n\n'+(zig/relative).read_text())
(ROOT/'THIRD_PARTY_NOTICES.txt').write_text('\n\n'.join(parts)+'\n',encoding='utf-8')
print('Saved THIRD_PARTY_NOTICES.txt')
