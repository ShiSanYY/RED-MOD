from pathlib import Path
import re,pefile
root=Path(__file__).resolve().parents[1]
s=(root/'src/sequence_full_trial_runtime.cpp').read_text()
pe=pefile.PE(str(root/'research/binary_copy/CrimsonDesert.exe'),fast_load=True)
for address in (0x59c0f0,0x5727b0):
    value=re.search(r'code\(0x'+format(address,'x')+r',"([0-9a-f]+)"',s)[1]
    assert len(value)==64,'Runtime code() requires exactly 32 bytes'
    assert bytes.fromhex(value)==pe.get_data(address,32),'Pinned signature mismatch'
print('PASS UI entry signatures: exact 32-byte runtime contract and pinned EXE')
