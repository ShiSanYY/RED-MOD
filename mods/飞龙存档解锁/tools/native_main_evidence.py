"""Read-only extraction of the audited main-mount getter and owner assignment.
Native bytes stay in local build evidence; the distributable contains source only.
"""
from pathlib import Path
import hashlib,struct,json
EXPECTED='57da440d72f4db974f25fef047cf84c4dadd999a88cb2a3c5af4c9bd67fde1e7'
def extract(output,game=Path('E:/Steam/steamapps/common/Crimson Desert/bin64/CrimsonDesert.exe')):
 raw=game.read_bytes();assert hashlib.sha256(raw).hexdigest()==EXPECTED
 pe=struct.unpack_from('<I',raw,0x3c)[0];count=struct.unpack_from('<H',raw,pe+6)[0];sections=pe+24+struct.unpack_from('<H',raw,pe+20)[0]
 def data(rva,length):
  for i in range(count):
   size,address,physical,offset=struct.unpack_from('<IIII',raw,sections+40*i+8)
   if address<=rva and rva+length<=address+physical:return raw[offset+rva-address:offset+rva-address+length]
  raise ValueError('native main-mount fixture unmapped')
 getter=data(0x18ab750,8);branch=data(0x2147b7b,43)
 assert hashlib.sha256(getter).hexdigest()=='303ca23da710abfbf40e9001704739bf696dc73f243d60ef1aff5c0d8034c6fd'
 assert hashlib.sha256(branch).hexdigest()=='e4fe9756cc3fc06b5bff4f04ddb34e4358067e651432ad64510b9ec24bdde6c6'
 # The registered property's exact name, offset and getter are independent of our implementation.
 lea=data(0x18ab78e,7);assert lea[:3]==bytes.fromhex('4c8d35')
 target=0x18ab78e+7+struct.unpack_from('<i',lea,3)[0];assert data(target,len(b'_isMainMercenary\0'))==b'_isMainMercenary\0'
 registration=data(0x18ab8db,17);assert registration[:2]==bytes.fromhex('c705') and registration[6:10]==struct.pack('<I',0xec)
 assert registration[10:13]==bytes.fromhex('488d05') and 0x18ab8e5+7+struct.unpack_from('<i',registration,13)[0]==0x18ab530
 output.write_bytes(getter+branch)
 (output.parent/'NATIVE-MAIN-EVIDENCE.json').write_text(json.dumps({'game_sha256':EXPECTED,'property':'_isMainMercenary','native_memory_offset':'0xec','getter_rva':'0x18ab750','owner_assignment_rva':'0x2147b7b','getter_sha256':hashlib.sha256(getter).hexdigest(),'branch_sha256':hashlib.sha256(branch).hexdigest(),'game_summon_verified':False},indent=2),'utf8')
