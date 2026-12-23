"""Generate immutable code comparisons from the hash-pinned project EXE."""
import hashlib
from pathlib import Path
import pefile
ROOT=Path(__file__).resolve().parents[1]
data=(ROOT/'research/binary_copy/CrimsonDesert.exe').read_bytes()
assert hashlib.sha256(data).hexdigest()=='4d99c15c58bd20a94d354d10ae395d1fac777d59ef52cba8080dc3fc8dc6f454'
pe=pefile.PE(data=data,fast_load=True)
windows=[(0x1eafe40,5),(0xda883d0,0x137),(0x495ca0,32),(0x49a2f0,32)]
lines=['// Generated from the SHA256-pinned project copy. Do not learn signatures from live memory.', '#pragma once', '#include <array>', '#include <cstring>', 'namespace meditation::native_input {','template<class Memory> bool code(Memory& m,std::uintptr_t base){']
for index,(rva,size) in enumerate(windows):
    raw=pe.get_data(rva,size)
    lines += ['{ constexpr std::array<unsigned char,'+str(size)+'> expected{'+','.join(hex(x) for x in raw)+'};', 'std::array<unsigned char,'+str(size)+'> actual{};', f'if(!m.read(base+{hex(rva)},actual.data(),actual.size())||actual!=expected)return false; }}']
lines+=['return true;','}','}']
(ROOT/'src/native_input_code.hpp').write_text('\n'.join(lines)+'\n',encoding='utf-8')
print('Generated native_input_code.hpp from pinned copy')
