"""Run production resolver against live process with read-only access."""
from probe_horse_stamina import *
import subprocess
def main():
 game=find_game();require(game,'game not running')
 require(hashlib.sha256(Path(game[3]).read_bytes()).hexdigest()==EXPECTED,'game hash')
 report=json.loads((OUT/f'SERVER-AND-MODULES-{game[0]}.json').read_text('utf8'))
 server=report['server_horse']['resources']['root']
 exe=MOD/'build/horse-stamina-1.0.8/horse_live_reader.exe'
 p=subprocess.run([str(exe),str(game[0]),hex(game[1]),server,'production-reader-memory.txt'],cwd=OUT,capture_output=True,timeout=20)
 (OUT/'production-reader-result.txt').write_bytes(p.stdout+p.stderr)
 (OUT/'production-reader-identity.txt').write_text(f'{game[1]:x} {int(server,16):x}\n',encoding='ascii')
 print((p.stdout+p.stderr).decode('utf8','replace'));require(p.returncode==0,'production live read-only gate failed')
if __name__=='__main__':main()
