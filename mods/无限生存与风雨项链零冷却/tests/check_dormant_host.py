"""Load candidate into this separate Python process; must refuse this host."""
import ctypes,sys
import hashlib
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
out=ROOT/('build/resource-trace-v1' if '--trace' in sys.argv else 'build/resource-trial-v2')
path=out/('ResourceTrace.dll' if '--trace' in sys.argv else 'ResourceTrial.dll')
if '--dual' in sys.argv:
    out=ROOT/'build/resource-dual-v1';path=out/'ResourceDual.dll'
if '--evaluated' in sys.argv:
    out=ROOT/'build/resource-evaluated-v1';path=out/'ResourceEvaluated.dll'
if '--evaluated-v2' in sys.argv:
    out=ROOT/'build/resource-evaluated-v2';path=out/'ResourceEvaluatedV2.dll'
if '--protection' in sys.argv:
    out=ROOT/'build/protection-trial-v1';path=out/'ProtectionTrial.dll'
if '--resource-release' in sys.argv:
    out=ROOT/'build/resource-release-candidate-v1';path=out/'ResourceReleaseCandidate.dll'
module=ctypes.WinDLL(str(path))
def call(name):
    fn=getattr(module,name);fn.argtypes=[ctypes.c_void_p];fn.restype=ctypes.c_ulong
    return fn(None)
if call('ResourceTrialState')!=0:raise AssertionError('Loading must remain dormant')
if call('ResourceTrialChanges')!=0:raise AssertionError('Loading must not change anything')
start=call('StartResourceTrial')
if start!=3 or call('ResourceTrialState')!=3:raise AssertionError('Non-game host was not refused')
if call('StopResourceTrial')!=0 or call('ResourceTrialChanges')!=0:raise AssertionError('Stop/state failure')
report={'dll_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'dormant_load':True,'non_game_host_refused':True,'start_result':start,'changes':0,'game_validation':False}
(out/'host_validation.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print(json.dumps(report))
