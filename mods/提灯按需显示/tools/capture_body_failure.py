"""Read-only production-validator samples during user-controlled movement."""
from observe import *
import subprocess
game=find_game()
if not game:raise SystemExit('Game not running')
pid,base,size,path=game
with open(path,'rb') as f:
    if hashlib.file_digest(f,'sha256').hexdigest()!=EXPECTED:raise SystemExit('Game version mismatch')
host=ROOT/'build/diagnostic-0.1.2-failure/body_reader.exe'
out=ROOT/'research'/('body-failure-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')+'.jsonl')
m=Reader(pid,base,size);start=time.monotonic();last=None
print('CAPTURE_STARTED '+str(out),flush=True)
try:
    with out.open('x',encoding='utf8') as f:
        while time.monotonic()-start<120:
            m.bytes_read=0
            try:upper=observe(m,base).get('upper')
            except (ValueError,OSError,UnicodeError):upper=None
            run=subprocess.run([str(host),str(pid),hex(base)],capture_output=True,text=True)
            row={'pid':pid,'t':round(time.monotonic()-start,3),'upper':upper,'exit':run.returncode,'output':run.stdout,'detail':run.stderr,'read_only':True}
            f.write(json.dumps(row)+'\n');f.flush()
            sig=(run.returncode,run.stderr.split('times=')[0],tuple(x for x in run.stderr.splitlines() if x.startswith(('name=','failed'))))
            if sig!=last:print(json.dumps(row),flush=True);last=sig
            time.sleep(.25)
finally:m.close()
print('CAPTURE_FINISHED',flush=True)
