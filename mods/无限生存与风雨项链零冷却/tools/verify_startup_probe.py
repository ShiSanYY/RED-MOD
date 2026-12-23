import ctypes,argparse
import time
from pathlib import Path
root=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser();p.add_argument('--version',choices=['v1','v2'],default='v1');args=p.parse_args()
dll=ctypes.WinDLL(str(root/f'build/startup-probe-{args.version}'/('StartupProbe.dll' if args.version=='v1' else 'StartupProbeV2.dll')))
fn=dll.StartupProbeResult;fn.restype=ctypes.c_ulong
deadline=time.monotonic()+10
while time.monotonic()<deadline and fn()==0xffffffff:time.sleep(.02)
assert fn()==3, fn()
print('Probe wrong-host guard passed; no gameplay started.')
