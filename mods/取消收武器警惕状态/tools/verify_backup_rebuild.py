"""Rebuild production from archived inputs in a fresh project-owned directory."""
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path,PurePosixPath
import shutil
import subprocess
import sys
import zipfile

ROOT=Path(__file__).resolve().parents[1]

def main():
    latest=json.loads((ROOT/'backups/LATEST.json').read_text(encoding='utf-8'))
    archive=Path(latest['archive'])
    if hashlib.sha256(archive.read_bytes()).hexdigest()!=latest['sha256']:
        raise ValueError('Archive digest mismatch')
    stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    destination=ROOT/'verification'/f'from-backup-{stamp}'
    destination.mkdir(parents=True,exist_ok=False)
    prefix='mods/取消收武器警惕状态/'
    selected=[]
    with zipfile.ZipFile(archive) as z:
        manifest=json.loads(z.read('MANIFEST.json'))
        for item in manifest['entries']:
            name=item['path']
            if not name.startswith(prefix):continue
            rel=name[len(prefix):]
            if not (rel.startswith(('src/','tests/','vendor/')) or rel in
                    {'tools/build_release.ps1','tools/validate_release.py','build/trial-v5/SheathedAlert.dll'}):continue
            path=PurePosixPath(name)
            if path.is_absolute() or '..' in path.parts or any(':' in part for part in path.parts):
                raise ValueError('Unsafe archive path')
            target=(destination/Path(*path.parts)).resolve()
            if not target.is_relative_to(destination.resolve()):raise ValueError('Archive escaped destination')
            data=z.read(name)
            if len(data)!=item['size'] or hashlib.sha256(data).hexdigest()!=item['sha256']:
                raise ValueError('Entry digest mismatch')
            target.parent.mkdir(parents=True,exist_ok=True)
            with target.open('xb') as f:f.write(data)
            selected.append(name)
    restored=destination/prefix
    compiler=ROOT.parent/'冥想功能/.venv/Lib/site-packages/ziglang/zig.exe'
    # Only the compiler/runtime is external; all C/C++/assembly inputs come from the archive.
    shell=shutil.which('pwsh.exe')
    if not shell:raise RuntimeError('PowerShell 7 (pwsh.exe) is required, matching the release toolchain')
    build=subprocess.run([shell,'-NoProfile','-File',str(restored/'tools/build_release.ps1'),
                          '-ZigPath',str(compiler),'-Version','1.0.1'],cwd=restored,capture_output=True,timeout=120)
    (destination/'build-output.txt').write_bytes(build.stdout+build.stderr)
    if build.returncode:raise RuntimeError('Backup rebuild failed; see '+str(destination/'build-output.txt'))
    validation=subprocess.run([sys.executable,'-X','utf8',str(restored/'tools/validate_release.py'),'--version','1.0.1'],
                               cwd=restored,capture_output=True,timeout=60)
    (destination/'validation-output.txt').write_bytes(validation.stdout+validation.stderr)
    if validation.returncode:raise RuntimeError('Restored validation failed; see '+str(destination/'validation-output.txt'))
    result=json.loads((restored/'build/release-1.0.1/VALIDATION.json').read_text(encoding='utf-8'))
    report={'status':'PASS','source_archive':str(archive),'source_archive_sha256':latest['sha256'],
            'restored_directory':str(destination),'archived_input_files':len(selected),
            'external_dependency':'existing PowerShell 7, Zig compiler and Python/pefile runtime only',
            'production_inputs_loaded_from_archive':True,'restored_validation':result,
            'note':'1.0.1 here is an isolated rebuild test only, not a new public mod release'}
    (ROOT/'research/REBUILD_FROM_BACKUP.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':'PASS','restored_inputs':len(selected),'asi_sha256':result['asi_sha256'],'report':str(ROOT/'research/REBUILD_FROM_BACKUP.json')},ensure_ascii=False,indent=2))

if __name__=='__main__':
    main()
