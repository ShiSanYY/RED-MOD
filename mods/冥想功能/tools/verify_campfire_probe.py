"""Verify the probe byte guard against the exact read-only game EXE."""
import hashlib
import json
import re
from pathlib import Path
import pefile

ROOT = Path(__file__).resolve().parents[1]
source = (ROOT / 'src/campfire-2850/campfire_probe.cpp').read_text(encoding='utf8')
literal = re.search(r'constexpr unsigned char expected\[\]=\{([^}]+)\}', source).group(1)
expected = bytes(int(x, 16) for x in literal.split(','))
data = Path('E:/Steam/steamapps/common/Crimson Desert/bin64/CrimsonDesert.exe').read_bytes()
sha = hashlib.sha256(data).hexdigest()
if sha != 'bcbf623ad5690147dc462aeaed5b4f97bd73296ba0d6ab54663586e7088b1c0e':
    raise ValueError('Wrong game version')
pe = pefile.PE(data=data, fast_load=True)
if pe.get_data(0x857970, len(expected)) != expected:
    raise ValueError('Native hook byte guard mismatch')
out = ROOT / 'research/campfire-update/probe-static-check.json'
out.write_text(json.dumps({'exe_sha256': sha, 'rva': '0x857970', 'bytes': expected.hex(), 'matched': True}, indent=2), encoding='utf8')
print('Probe native byte guard matches the pinned 2850 EXE.')
