"""Bounded passive context/resource and playback observations, current player only.

The two structures can update at different times. Stable paired observations do
not prove matching resource identity, natural completion, or a callable API.
No debugger, game input, memory writes or target function calls.
"""
import argparse
from datetime import datetime, timezone
import json
import time
from probe_playback_clock import open_session, observe_clock
from probe_context_resources import observe
from probe_running_game import ROOT, Reader, find_game


def identity(snapshot):
    return (snapshot['actor'], snapshot['player'], snapshot['direct_records'],
            tuple((c['channel'], tuple((n['address'],
                n.get('embedded_request', {}).get('record_id'),
                n.get('embedded_request', {}).get('resource'))
                for n in c.get('query_chain', []))) for c in snapshot['channels']))


def sample(game, anchor):
    before = observe_clock(game, anchor)
    reader = Reader(*game[:3])
    try:
        resources = observe(reader, game[1], anchor)
    finally:
        reader.close()
    after = observe_clock(game, anchor)
    stable = (before['links_stable'] and after['links_stable'] and resources['stable']
              and identity(before) == identity(after) and before['actor'] == resources['actor'])
    return {'association_stable': stable, 'resources': resources, 'clock_before': before,
            'clock_after': after, 'atomic_snapshot': False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--seconds', type=int, default=60, choices=range(1,121), metavar='1..120')
    args = parser.parse_args()
    game, anchor = open_session()
    folder = ROOT/'research/runtime_observations'
    path = folder/('meditation_transition_'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')+'.jsonl')
    count = stable = errors = 0
    started = time.monotonic()
    with path.open('x',encoding='utf-8') as output:
        output.write(json.dumps({'kind':'header','pid':game[0],'utc':datetime.now(timezone.utc).isoformat(),
                                 'seconds':args.seconds,'scope':__doc__})+'\n')
        output.flush()
        print('CAPTURE_STARTED '+str(path),flush=True)
        for tick in range(args.seconds*5):
            if time.monotonic()-started >= args.seconds:
                break
            if tick%5 == 0 and find_game() != game:
                output.write(json.dumps({'kind':'stopped','reason':'process_changed'})+'\n')
                break
            row = {'t':time.monotonic()-started}
            try:
                row.update(sample(game,anchor))
                stable += bool(row['association_stable'])
            except (OSError,ValueError,UnicodeError) as exc:
                row['error'] = str(exc)
                errors += 1
            output.write(json.dumps(row)+'\n'); output.flush()
            count += 1
            if tick%25 == 24:
                print(json.dumps({'samples':count,'stable':stable,'errors':errors}),flush=True)
            time.sleep(max(0,started+(tick+1)*0.2-time.monotonic()))
    print(json.dumps({'output':str(path),'samples':count,'stable':stable,'errors':errors}),flush=True)


if __name__ == '__main__':
    main()
