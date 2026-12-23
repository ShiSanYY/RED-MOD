"""Create and verify a local maintenance snapshot. No game process or source-directory access."""
import ast
from datetime import datetime, timezone
import hashlib
import importlib.metadata
import json
from pathlib import Path
import sys
import zipfile

ROOT=Path(__file__).resolve().parents[1]
WORK=ROOT.parents[1]
PRIOR=ROOT.parent/'冥想功能'
OUT=ROOT/'backups'
EXCLUDED={'backups','zig-global-cache','zig-local-cache','__pycache__'}

def digest(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
    return h.hexdigest()

def main():
    OUT.mkdir(exist_ok=True)
    stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    name=f'CrimsonFirearmReload-1.0.0-maintenance-{stamp}.zip'
    files=set(p for p in ROOT.rglob('*') if p.is_file() and not EXCLUDED.intersection(p.relative_to(ROOT).parts))
    files.add(WORK/'AGENTS.md')
    files.add(PRIOR/'src/observer_host.hpp')
    dep=PRIOR/'research/third_party/safetyhook-0.6.9'
    files.update(dep/n for n in ['LICENSE','SOURCE.json','safetyhook.cpp','safetyhook.hpp','Zydis.c','Zydis.h'])
    # Follow only imports that name an actual local Python dependency.
    queue=list(ROOT.glob('tools/*.py'));seen=set()
    while queue:
        p=queue.pop()
        if p in seen:continue
        seen.add(p)
        tree=ast.parse(p.read_text(encoding='utf-8-sig'))
        for node in ast.walk(tree):
            names=([node.module] if isinstance(node,ast.ImportFrom) and node.module else
                   [a.name for a in node.names] if isinstance(node,ast.Import) else [])
            for module in names:
                candidate=PRIOR/'tools'/f'{module.split(".")[0]}.py'
                if candidate.exists():files.add(candidate);queue.append(candidate)
    for n in ['runtime_candidate_scan.json','playback_end_and_release_contract.txt','playback_clock_queries.txt']:
        p=PRIOR/'research'/n
        if p.exists():files.add(p)
    toolchain={'python':sys.version,'packages':{n:importlib.metadata.version(n) for n in ['ziglang','pefile','capstone']},
               'runtime_binaries_included':False,'restore':'Recreate the recorded Python/Zig environment. Workspace-relative source dependencies are included.',
               'binaries':[]}
    for p in [Path(sys.executable),PRIOR/'.venv/Lib/site-packages/ziglang/zig.exe']:
        toolchain['binaries'].append({'original_path':str(p),'sha256':digest(p)})
    notes={'scope':'Local maintenance snapshot, NOT a DMM installer; includes game research copies.',
           'created_utc':stamp,'excluded':sorted(EXCLUDED),'restore':'Extract into a new empty workspace; verify MANIFEST.json before restoring. Never extract into the game directory.',
           'game_sha256':'4d99c15c58bd20a94d354d10ae395d1fac777d59ef52cba8080dc3fc8dc6f454',
           'entries':[]}
    target=OUT/name
    with zipfile.ZipFile(target,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=5,allowZip64=True) as z:
        for p in sorted(files):
            if p.is_symlink():raise ValueError('Unexpected symlink: '+str(p))
            rel=p.relative_to(WORK).as_posix();h=hashlib.sha256();size=0
            # One stream defines the snapshot even if a runtime log receives later appends.
            limit=p.stat().st_size
            with p.open('rb') as source,z.open(rel,'w',force_zip64=True) as dest:
                while size<limit:
                    chunk=source.read(min(1024*1024,limit-size))
                    if not chunk:raise ValueError('File truncated during snapshot: '+str(p))
                    dest.write(chunk);h.update(chunk);size+=len(chunk)
            notes['entries'].append({'path':rel,'size':size,'sha256':h.hexdigest()})
        z.writestr('MANIFEST.json',json.dumps(notes,ensure_ascii=False,indent=2).encode('utf-8'))
        z.writestr('TOOLCHAIN.json',json.dumps(toolchain,ensure_ascii=False,indent=2).encode('utf-8'))
    with zipfile.ZipFile(target) as z:
        for item in notes['entries']:
            h=hashlib.sha256();size=0
            with z.open(item['path']) as f:
                for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk);size+=len(chunk)
            if size!=item['size'] or h.hexdigest()!=item['sha256']:raise ValueError('Backup verification failed: '+item['path'])
    report={'archive':str(target),'size':target.stat().st_size,'sha256':digest(target),'verified_files':len(notes['entries']),
            'uncompressed_bytes':sum(x['size'] for x in notes['entries']),'all_entry_hashes_verified':True,'toolchain_runtime_included':False}
    target.with_suffix('.zip.sha256').write_text(report['sha256']+'  '+target.name+'\n',encoding='ascii')
    target.with_suffix('.verified.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    (OUT/'LATEST.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(report,ensure_ascii=False,indent=2),flush=True)

if __name__=='__main__':main()
