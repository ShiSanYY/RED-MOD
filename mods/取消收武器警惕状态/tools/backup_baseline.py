"""Snapshot source, evidence and release for local maintenance; never install."""
import ast
from datetime import datetime, timezone
import hashlib
import importlib.metadata
import json
from pathlib import Path
import shutil
import subprocess
import sys
import zipfile

ROOT=Path(__file__).resolve().parents[1]
WORK=ROOT.parents[1]
PRIOR=ROOT.parent/'冥想功能'
EXCLUDED={'backups','verification','zig-global-cache','zig-local-cache','__pycache__','.venv','.git'}

def digest(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
    return h.hexdigest()

def main():
    stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    files=set()
    for p in ROOT.rglob('*'):
        rel=p.relative_to(ROOT)
        if not p.is_file() or EXCLUDED.intersection(rel.parts):continue
        if rel.parts[0]=='build':
            if p.suffix.lower() in {'.obj','.pdb','.lib','.a','.o','.exp','.exe'}:continue
            if p.suffix.lower()=='.dll' and rel.as_posix()!='build/trial-v5/SheathedAlert.dll':continue
            if 'portable-check' in rel.parts:continue
        files.add(p)
    files.add(WORK/'AGENTS.md')
    # Preserve research script imports while leaving all outputs in this mod.
    queue=list(ROOT.glob('tools/*.py'));seen=set()
    referenced=set()
    while queue:
        p=queue.pop()
        if p in seen:continue
        seen.add(p)
        tree=ast.parse(p.read_text(encoding='utf-8-sig'))
        for node in ast.walk(tree):
            names=([node.module] if isinstance(node,ast.ImportFrom) and node.module else
                   [a.name for a in node.names] if isinstance(node,ast.Import) else [])
            for module in names:
                local=PRIOR/'tools'/f'{module.split(".")[0]}.py'
                if local.is_file():files.add(local);queue.append(local)
            if isinstance(node,ast.Constant) and isinstance(node.value,str):
                value=node.value.replace('\\','/')
                if value.endswith(('.json','.txt')):
                    referenced.add(value.rsplit('/',1)[-1])
    for name in referenced|{'runtime_candidate_scan.json','playback_end_and_release_contract.txt','playback_clock_queries.txt'}:
        p=PRIOR/'research'/name
        if p.is_file():files.add(p)
    for relative in ('tools/debug_target_policy.py','src/observer_host.hpp','tests/native_dll_host.cpp'):
        files.add(PRIOR/relative)
    # Old trial build scripts refer to this shared location; retain its source too.
    for name in ('LICENSE','SOURCE.json','safetyhook.cpp','safetyhook.hpp','Zydis.c','Zydis.h'):
        files.add(PRIOR/'research/third_party/safetyhook-0.6.9'/name)
    out=ROOT/'backups';out.mkdir(exist_ok=True)
    target=out/f'CrimsonSheathedMovement-1.0.0-maintenance-{stamp}.zip'
    notes={'scope':'LOCAL MAINTENANCE ONLY: includes research resource copies; not a DMM installer',
           'created_utc':stamp,'game_sha256':'4d99c15c58bd20a94d354d10ae395d1fac777d59ef52cba8080dc3fc8dc6f454',
           'excluded':sorted(EXCLUDED),'entries':[],
           'restore':'Extract to a new empty project workspace, never the game directory. Verify every entry hash. Recreate the TOOLCHAIN environment; use build_release.ps1 -ZigPath and a fresh -Version.'}
    shell=shutil.which('pwsh.exe')
    if not shell:raise RuntimeError('PowerShell 7 required for the recorded build environment')
    toolchain={'python':sys.version,'packages':{n:importlib.metadata.version(n) for n in ('ziglang','pefile','capstone')},
               'powershell_version':subprocess.check_output([shell,'-NoProfile','-Command','$PSVersionTable.PSVersion.ToString()'],text=True).strip(),
               'runtime_binaries_included':False,
               'binaries':[{'original_path':str(p),'sha256':digest(p)} for p in (Path(sys.executable),PRIOR/'.venv/Lib/site-packages/ziglang/zig.exe',Path(shell))],
               'not_included':['full game executable','complete PAZ archives','PowerShell/Python/Zig runtime','manual saves','build caches'],
               'production_build_inputs':'src/release and vendor are self-contained; provide Zig compiler via -ZigPath'}
    with zipfile.ZipFile(target,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=5,allowZip64=True) as z:
        for p in sorted(files):
            if p.is_symlink():raise ValueError('Unexpected symbolic link: '+str(p))
            rel=p.relative_to(WORK).as_posix()
            h=hashlib.sha256();size=0;limit=p.stat().st_size
            with p.open('rb') as source,z.open(rel,'w',force_zip64=True) as dest:
                while size<limit:
                    chunk=source.read(min(1024*1024,limit-size))
                    if not chunk:raise ValueError('File truncated during snapshot: '+str(p))
                    dest.write(chunk);h.update(chunk);size+=len(chunk)
            notes['entries'].append({'path':rel,'size':size,'sha256':h.hexdigest()})
        z.writestr('MANIFEST.json',json.dumps(notes,ensure_ascii=False,indent=2).encode('utf-8'))
        z.writestr('TOOLCHAIN.json',json.dumps(toolchain,ensure_ascii=False,indent=2).encode('utf-8'))
    with zipfile.ZipFile(target) as z:
        if z.testzip() is not None:raise ValueError('Archive CRC error')
        for item in notes['entries']:
            h=hashlib.sha256();size=0
            with z.open(item['path']) as f:
                for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk);size+=len(chunk)
            if size!=item['size'] or h.hexdigest()!=item['sha256']:
                raise ValueError('Backup verification failed: '+item['path'])
    report={'archive':str(target),'size':target.stat().st_size,'sha256':digest(target),
            'verified_files':len(notes['entries']),'uncompressed_bytes':sum(x['size'] for x in notes['entries']),
            'all_entry_hashes_verified':True,'toolchain_runtime_included':False}
    target.with_suffix('.zip.sha256').write_text(report['sha256']+'  '+target.name+'\n',encoding='ascii')
    for p in (target.with_suffix('.verified.json'),out/'LATEST.json'):
        p.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(report,ensure_ascii=False,indent=2),flush=True)

if __name__=='__main__':
    main()
