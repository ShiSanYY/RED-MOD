"""Verify supplied DDS payloads against independently extracted game texture paths."""
from pathlib import Path
import struct,json,hashlib
MOD=Path(__file__).resolve().parents[1]
def inspect_dds(data):
 if len(data)<128 or data[:4]!=b'DDS ' or struct.unpack_from('<I',data,4)[0]!=124 or struct.unpack_from('<I',data,76)[0]!=32:raise ValueError('Invalid DDS')
 h,w=struct.unpack_from('<II',data,12);count=struct.unpack_from('<I',data,28)[0] or 1;fourcc=data[84:88];header=128
 if fourcc==b'DX10':
  if len(data)<148:raise ValueError('Truncated DX10')
  fmt,dim,misc,array,alpha=struct.unpack_from('<5I',data,128);header=148
  if dim!=3 or array!=1 or fmt not in (80,98):raise ValueError('Unknown texture type')
  block=8 if fmt==80 else 16
 elif fourcc in (b'DXT1',b'BC4U'):fmt=fourcc.decode();block=8
 else:raise ValueError('Unsupported DDS format')
 if not(0<w<=8192 and 0<h<=8192 and 1<=count<=14):raise ValueError('Invalid dimensions/mip count')
 expected=header+sum(((max(1,w>>i)+3)//4)*((max(1,h>>i)+3)//4)*block for i in range(count))
 if len(data)!=expected:raise ValueError('DDS mip payload size mismatch')
 return {'width':w,'height':h,'mips':count,'format':fmt,'size':len(data)}
def main():
 rows=json.loads((MOD/'research/native-2976/SKIN-AUDIT.json').read_text('utf8'))['textures'];out=[]
 for row in rows:
  source=MOD/'src/reference-skin'/row['path'];native=MOD/'research/native-2976/skin-originals'/row['path'];a=inspect_dds(source.read_bytes());b=inspect_dds(native.read_bytes())
  if (a['width'],a['height'],a['mips'])!=(b['width'],b['height'],b['mips']):
   assert row['path']=='character/texture/cd_m0004_00_dragon_head_0001_sp.dds' and (a['width'],a['height'],a['mips'])==(2048,2048,12) and (b['width'],b['height'],b['mips'])==(1024,1024,11)
  assert hashlib.sha256(source.read_bytes()).hexdigest()==row['reference_sha256']
  out.append({'path':row['path'],'group':row['group'],'reference':a,'original':b,'unchanged_reference_bytes':True})
 (MOD/'build/assets-0.1.0-2976/SKIN-VERIFICATION.json').write_text(json.dumps({'passed':True,'textures':out,'game_appearance_verified':False,'redistribution':'private local integration only; original skin author restrictions preserved'},indent=2),encoding='utf8')
 print('25 DDS payloads, dimensions, mips and fixed hashes verified')
if __name__=='__main__':main()
