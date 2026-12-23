"""Generate bounded native lighting code guards from the pinned project EXE."""
from pathlib import Path
import hashlib
import pefile
ROOT=Path(__file__).resolve().parents[1]
raw=(ROOT/'research/binary_copy/CrimsonDesert.exe').read_bytes()
if hashlib.sha256(raw).hexdigest()!='4d99c15c58bd20a94d354d10ae395d1fac777d59ef52cba8080dc3fc8dc6f454':
    raise ValueError('Wrong project EXE copy')
pe=pefile.PE(data=raw,fast_load=True)
rvas=(0x2ec16b0,0x3a8220,0x747790,0x939b4d0,0x2ef1840,0x2ef3080,
      0x2ecab30,0x3aacf0,0x3835e0,0x2ef49d0,0x114bd170,0x2f22570,
      0x300fee0,0x300ed30,0x3010494)
lines=['#pragma once','struct LanternCodeBytes {std::uintptr_t rva;const char* hex;};',
       'inline constexpr LanternCodeBytes lantern_code_bytes[]={']
for rva in rvas:lines.append('    {0x%x,"%s"},'%(rva,pe.get_data(rva,32).hex()))
lines.append('};')
(ROOT/'src/native_lantern_code.hpp').write_text('\n'.join(lines)+'\n',encoding='utf-8')
print(f'Generated {len(rvas)} native lantern byte guards from pinned EXE copy')
