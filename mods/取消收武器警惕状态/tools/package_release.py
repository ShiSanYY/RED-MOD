"""Package a validated release for DMM, without installing or touching the game."""
import argparse
import hashlib
import json
from pathlib import Path
import zipfile
import pefile

ROOT=Path(__file__).resolve().parents[1]
NAME='CrimsonSheathedMovement.asi'

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--version',default='1.0.0')
    args=parser.parse_args()
    if len(args.version.split('.'))!=3 or not all(x.isdigit() for x in args.version.split('.')):
        raise ValueError('Invalid version')
    build=ROOT/f'build/release-{args.version}'
    data=(build/NAME).read_bytes()
    digest=hashlib.sha256(data).hexdigest()
    validation=json.loads((build/'VALIDATION.json').read_text(encoding='utf-8'))
    manifest=json.loads((build/'BUILD.json').read_text(encoding='utf-8'))
    if validation['status']!='PASS' or validation['asi_sha256']!=digest or manifest['asi_sha256']!=digest:
        raise ValueError('Matching successful release validation required')
    for item in manifest['inputs']:
        if hashlib.sha256((ROOT/item['path']).read_bytes()).hexdigest()!=item['sha256']:
            raise ValueError('Build input changed: '+item['path'])
    pe=pefile.PE(data=data)
    exports={x.name for x in pe.DIRECTORY_ENTRY_EXPORT.symbols}
    if pe.FILE_HEADER.Machine!=0x8664 or not pe.FILE_HEADER.Characteristics&0x2000 or pe.OPTIONAL_HEADER.Magic!=0x20b:
        raise ValueError('Expected x64 DLL')
    if not {b'SheathedAlertStatus',b'SheathedAlertLicenses'}<=exports or b'Boost Software License' not in data or b'Permission is hereby granted' not in data:
        raise ValueError('Release exports / notices missing')
    dist=ROOT/'dist';dist.mkdir(exist_ok=True)
    target=dist/f'CrimsonSheathedMovement-{args.version}-DMM.zip'
    with zipfile.ZipFile(target,'x',compression=zipfile.ZIP_DEFLATED) as z:
        info=zipfile.ZipInfo(NAME,(2026,9,9,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED
        z.writestr(info,data)
    with zipfile.ZipFile(target) as z:
        if z.namelist()!=[NAME] or z.testzip() is not None or z.read(NAME)!=data:
            raise ValueError('Package verification failed')
    report={'zip':str(target),'version':args.version,'size':target.stat().st_size,
            'sha256':hashlib.sha256(target.read_bytes()).hexdigest(),'asi_sha256':digest,
            'entries':[NAME],'dmm_structure_verified':True,'actual_dmm_install_verified':False}
    target.with_suffix('.zip.sha256').write_text(report['sha256']+'  '+target.name+'\n',encoding='ascii')
    target.with_suffix('.verified.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    (dist/'THIRD_PARTY_NOTICES.txt').write_bytes((ROOT/'docs/THIRD_PARTY_NOTICES.txt').read_bytes())
    (dist/'安装与撤销说明.md').write_bytes((ROOT/'docs/安装与撤销说明.md').read_bytes())
    # Published versions cannot be accidentally rebuilt over the delivered artifact.
    (build/'PUBLISHED.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(report,ensure_ascii=False,indent=2))

if __name__=='__main__':
    main()
