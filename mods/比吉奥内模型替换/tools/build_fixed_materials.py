"""Export live dye overrides onto frozen source XML, with semantic matching.

No runtime pointers enter output. Refuse ambiguous submesh matches unless their
exported overrides are identical. Do not modify input files or the game.
"""
import json,struct,hashlib,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def sha(b):return hashlib.sha256(b).hexdigest()
def primitive(e):
 v=e.get('_value')
 if v is None:return None
 if e.tag=='MaterialParameterColor':
  b=bytes.fromhex(v.removeprefix('#'));return bytes([b[2],b[1],b[0],b[3]]).hex()
 if e.tag in ('MaterialParameterByte4','MaterialParameterBitFlag32','MaterialParameterUint'):return struct.pack('<I',int(v)).hex()
 if e.tag=='MaterialParameterFloat':return struct.pack('<f',float(v)).hex()
 raise ValueError('Unexpected primitive '+e.tag)
def export(p):
 name=p['name'];v=bytes.fromhex(p['value']);vt=struct.unpack_from('<Q',bytes.fromhex(p['raw']))[0]-0x140000000
 tags={0x5bec028:'MaterialParameterColor',0x5beb428:'MaterialParameterByte4',0x5bed228:'MaterialParameterBitFlag32',0x5bf55f8:'MaterialParameterTexture'}
 tag=tags[vt]
 if tag=='MaterialParameterColor':value='#'+bytes([v[2],v[1],v[0],v[3]]).hex()
 elif tag=='MaterialParameterTexture':
  value=p['texture_path'];assert (value.startswith('character/texture/') or value=='texture/nonetexture0x00000000.dds') and value.endswith('.dds')
 else:value=str(struct.unpack_from('<I',v)[0])
 return dict(name=name,tag=tag,value=value)
def main():
 frozen=ROOT/'build/frozen-input';snap=json.loads((frozen/'snapshot.json').read_text(encoding='utf-8'))
 live_path=frozen/'resolved-parameters.json'
 if not live_path.exists():
  live_path.write_bytes((ROOT/'research/resolved-parameters.json').read_bytes())
 live=json.loads(live_path.read_text(encoding='utf-8'))
 out=ROOT/'build/fixed-materials';out.mkdir(parents=True,exist_ok=True);report=[]
 for asset in snap['assets']:
  if not asset['path'].endswith('.pac_xml'):continue
  raw=(frozen/'assets'/asset['path']).read_bytes();assert sha(raw)==asset['sha256']
  tree=ET.fromstring('<Root>'+raw.decode('utf-8-sig')+'</Root>')
  model='CD_Helm_Acc' if asset['path'].endswith('_01.pac_xml') else 'CD_Helm'
  for wrapper in tree.iter('SkinnedMeshMaterialWrapper'):
   vector=wrapper.find('./Material/Vector[@Name="_parameters"]');assert vector is not None
   authored={e.get('_name'):primitive(e) for e in vector if e.get('_name') in live['tokens'] and e.get('_value') is not None}
   candidates=[]
   for row in live['materials']:
    if row['model']!=model:continue
    inherited={p['name']:p['value'][:8] for p in row['layers'][1]['parameters'] if p['name'] and not p['name'].startswith('_detail')}
    if inherited==authored:candidates.append(row)
   if not candidates:raise ValueError('Cannot match source material '+wrapper.get('_subMeshName'))
   overlays=[]
   for row in candidates:
    params=row['layers'][0]['parameters']
    if any(p['name'] is None for p in params):raise ValueError('Unknown live override token')
    overlays.append(sorted([export(p) for p in params],key=lambda x:x['name']))
   if any(x!=overlays[0] for x in overlays):raise ValueError('Ambiguous material mapping')
   dye=next(m for m in snap['dye_mappings'] if m['path'].replace('/model/','/modelproperty/').removesuffix('.pac')+'.pac_xml'==asset['path'])
   binding=next(p for p in dye['parts'] if p['name']==wrapper.get('_subMeshName'))
   by_name={o['name']:o for o in overlays[0]}
   for channel,slot in zip('RGB',binding['slots']):
    if slot<0:continue
    rgb=snap['dye_records'][slot]['rgb'];expected='#'+bytes(rgb+[255]).hex()
    if by_name['_dyeingColorMask'+channel]['value']!=expected:raise ValueError('Live appearance no longer matches frozen dye')
   for o in overlays[0]:
    found=[e for e in vector if e.get('_name')==o['name']]
    if len(found)>1:raise ValueError('Duplicate XML parameter')
    e=found[0] if found else ET.SubElement(vector,o['tag'],{'StringItemID':o['name'],'ItemID':str(900000000+len(vector)),'_name':o['name'],'Index':str(len(vector))})
    if e.tag!=o['tag']:raise ValueError('Native/XML type mismatch')
    if o['tag']=='MaterialParameterTexture':
     node=e.find('ResourceReferencePath_ITexture')
     if node is None:node=ET.SubElement(e,'ResourceReferencePath_ITexture',{'Name':'_value'})
     node.set('_path',o['value'])
    else:e.set('_value',o['value'])
   report.append(dict(submesh=wrapper.get('_subMeshName'),runtime_indices=[x['index'] for x in candidates],parameters=overlays[0]))
  ET.indent(tree,space='\t');data=('\n\n'.join(ET.tostring(e,encoding='unicode') for e in tree)+'\n').encode('utf-8')
  path=out/Path(asset['path']).name;path.write_bytes(data)
  ET.fromstring('<Root>'+data.decode()+'</Root>')
 result=dict(status='material_export_only_game_visuals_unverified',source_capture_sha256=sha(live_path.read_bytes()),submeshes=report,files={p.name:sha(p.read_bytes()) for p in out.glob('*.pac_xml')})
 (out/'BUILD.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
 print('Exported',len(report),'submeshes;',sum(len(x['parameters']) for x in report),'overrides')
if __name__=='__main__':main()
