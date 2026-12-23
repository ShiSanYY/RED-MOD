"""Generate a patched dependency copy; frozen upstream sources stay untouched."""
from pathlib import Path
import hashlib,json,shutil
HERE=Path(__file__).resolve().parent
def prepare(original:Path,target:Path):
 target.mkdir(parents=True,exist_ok=True)
 for name in ['safetyhook.cpp','safetyhook.hpp','Zydis.c','Zydis.h']:
  shutil.copyfile(original/name,target/name)
 shutil.copyfile(HERE/'process_patch_guard.hpp',target/'process_patch_guard.hpp')
 p=target/'safetyhook.cpp';text=p.read_text('utf-8-sig')
 text=text.replace('#include "safetyhook.hpp"','#include "safetyhook.hpp"\n#include "process_patch_guard.hpp"',1)
 for method,timeout in [('enable','10000'),('disable','INFINITE')]:
  before=f'std::expected<void, InlineHook::Error> InlineHook::{method}() {{\n'
  assert text.count(before)==1
  text=text.replace(before,before+f'    redmod::ProcessPatchGuard process_guard({timeout});\n'
      +'    if (!process_guard) return std::unexpected{Error::failed_to_unprotect(m_target)};\n')
 p.write_text(text,encoding='utf8')
 record={'upstream':str(original),'change':'process mutex acquired before instance mutex; enable bounded, disable completes under same recursive mutex',
  'upstream_sha256':hashlib.sha256((original/'safetyhook.cpp').read_bytes()).hexdigest(),
  'patched_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),
  'guard_sha256':hashlib.sha256((target/'process_patch_guard.hpp').read_bytes()).hexdigest()}
 (target/'PATCH.json').write_text(json.dumps(record,indent=2),encoding='utf8')
 return record
