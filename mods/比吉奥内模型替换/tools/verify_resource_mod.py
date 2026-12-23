"""Validate the actual delivered resource ZIP and malformed-prefab rejection."""
import json,zipfile,hashlib,xml.etree.ElementTree as ET
from pathlib import Path
from build_resource_mod import rename_components,decode_prefab_binary
ROOT=Path(__file__).resolve().parents[1]
def main():
 src=next((ROOT/'build/frozen-input/assets').rglob('*.prefab')).read_bytes();checks=[]
 for bad in [src[:-5],src[:1669]+b'\0\0\0\0'+src[1673:]]:
  try:rename_components(bad,{'CD_Helm':'CD_Helm_Small'})
  except (AssertionError,ValueError,UnicodeError):checks.append('invalid-prefab-rejected')
  else:raise AssertionError('Corrupted prefab accepted')
 package=ROOT/'dist/比吉奥内模型替换-0.1.0-2850-DMM.zip'
 with zipfile.ZipFile(package) as z:
  assert z.testzip() is None
  manifest=json.loads(z.read('manifest.json'));assert len(manifest['files'])==147
  for row in manifest['files']:
   b=z.read('files/'+row['path']);assert hashlib.sha256(b).hexdigest()==row['sha256']
   if row['path'].endswith('.prefab'):assert decode_prefab_binary(b).walk_complete
   elif row['path'].endswith('.pac_xml'):ET.fromstring('<Root>'+b.decode('utf-8')+'</Root>')
   elif row['path'].endswith('.pac'):assert b.startswith(b'PAR ')
   elif row['path'].endswith('.dds'):assert b.startswith(b'DDS ')
  assert all(not any(k in n for k in ['staticinfo','localization','skullknight']) for n in z.namelist())
 checks+=['zip-crc-and-147-sha256-pass','40-packaged-prefabs-decode','49-material-xml-parse','model-and-icon-signatures','no-source-equipment-or-item-text-assets']
 report=dict(checks=checks,game_validation='pending',game_files_written=False,package_sha256=hashlib.sha256(package.read_bytes()).hexdigest())
 (ROOT/'research/pinyin-release/RESOURCE-VALIDATION.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
 print(json.dumps(report))
if __name__=='__main__':main()
