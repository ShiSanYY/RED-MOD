"""Bounded read-only clock/resource identity capture across both actor sources.

No debugger, target calls or game inputs. Hash/anchor checks run once; links
are reacquired each sample. Source candidates are not assumed independent.
"""
import argparse
from datetime import datetime, timezone
import json
import time
from probe_playback_clock import ROOT, open_session, observe_clock, find_game


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--seconds',type=int,default=90)
    args=parser.parse_args()
    if not 1<=args.seconds<=120: raise ValueError('Expected 1..120 seconds')
    game,anchor=open_session()
    path=ROOT/'research/runtime_observations'/('playback_identity_'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')+'.jsonl')
    start=time.monotonic(); samples=stable=errors=0
    with path.open('x',encoding='utf-8') as output:
        output.write(json.dumps({'kind':'header','pid':game[0],'seconds':args.seconds,'scope':__doc__})+'\n')
        output.flush()
        print('CAPTURE_STARTED '+str(path),flush=True)
        for tick in range(args.seconds*5):
            if time.monotonic()-start>=args.seconds:break
            if tick%5==0:
                current=find_game()
                if not current or current[:3]!=game[:3]:
                    output.write(json.dumps({'kind':'stopped','reason':'process_changed'})+'\n');break
            for candidate in (False,True):
                row={'t':time.monotonic()-start,'ui_candidate':candidate}
                try:
                    row.update(observe_clock(game,anchor,candidate))
                    stable+=bool(row['links_stable'])
                except (OSError,ValueError,UnicodeError) as exc:
                    row['error']=str(exc);errors+=1
                samples+=1
                output.write(json.dumps(row)+'\n')
            output.flush()
            if tick%25==24:print(json.dumps({'samples':samples,'stable':stable,'errors':errors}),flush=True)
            time.sleep(max(0,start+(tick+1)*.2-time.monotonic()))
    print(json.dumps({'output':str(path),'samples':samples,'stable':stable,'errors':errors}),flush=True)


if __name__=='__main__': main()
