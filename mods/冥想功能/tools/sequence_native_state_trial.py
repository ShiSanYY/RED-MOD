"""Integrated sword04 -> sit -> native meditation candidate; explicit stages."""
import argparse
import json
import time
import load_native_trial as loader
import load_sequence_full_trial as full_loader
import run_sequence_full_trial as runner
from probe_input_imports import inspect_imports
from probe_playback_clock import open_session
BUILD=loader.ROOT/'build/sequence-native-state'
def configure():
    loader.TRIAL=BUILD;loader.DLL=BUILD/'SequenceFullTrial.dll';loader.FIXTURE=BUILD/'native_dll_host.exe'
    runner.BUILD=BUILD;runner.CONFIG=BUILD/'SequenceFullTrial.ini';runner.LOG=BUILD/'SequenceFullTrial.jsonl'
    runner.MENU_RETURN=True;runner.MENU_RETURN_REVISION=2
    runner.SIT_HANDOFF=runner.IMMEDIATE_SIT=runner.SIT_FEEDBACK=runner.SIT_FEEDBACK_V2=True
def main():
    global BUILD
    p=argparse.ArgumentParser(description=__doc__);mode=p.add_mutually_exclusive_group()
    p.add_argument('--world-time',action='store_true',help='Native world clock without animation acceleration')
    p.add_argument('--weather',action='store_true',help='Native daylight and separate native weather timers')
    p.add_argument('--weather-native',action='store_true',help='Additional native climate/cloud-coordinate tick candidate, visual weather unverified')
    p.add_argument('--equipment',action='store_true',help='Equipment tableau candidate, retaining accepted native cloud clock')
    p.add_argument('--equipment-v2',action='store_true',help='Corrected front layout, short sword above, starts with SitDown')
    p.add_argument('--equipment-v3',action='store_true',help='Crossed swords embedded one fifth at front side, centred upright lantern and bounded native transition bridge')
    p.add_argument('--equipment-v4',action='store_true',help='Closer one-time world placement with bone inheritance paused and independent visibility')
    p.add_argument('--equipment-v5',action='store_true',help='V4 layout plus original lantern preset at the frozen lantern, preserving native light state')
    p.add_argument('--equipment-v6',action='store_true',help='Active native lamp light without handheld spotlight; preserves existing CrimsonRoute input callbacks')
    p.add_argument('--equipment-v7',action='store_true',help='Separate frozen local/world pose verification; V6 lamp and input compatibility')
    p.add_argument('--equipment-v8',action='store_true',help='Native shield/scabbard render component disable and restore; lantern midpoint at 0.70 m')
    p.add_argument('--equipment-v10',action='store_true',help='V9 shadow fix and scoped native NPC/environment speed')
    p.add_argument('--equipment-v9',action='store_true',help='Native opacity zero and restore for hidden shield/scabbards; shadow correction candidate')
    p.add_argument('--day-target',action='store_true',help='Use automatic 10s/12h candidate')
    p.add_argument('--features',action='store_true',help='Use random/immediate preparation/speed candidate')
    p.add_argument('--repeatable',action='store_true',help='Use repeatable F7 build')
    mode.add_argument('--fixture',action='store_true');mode.add_argument('--load',action='store_true');mode.add_argument('--execute',action='store_true')
    args=p.parse_args()
    if args.repeatable:BUILD=loader.ROOT/'build/sequence-repeatable'
    if args.features:BUILD=loader.ROOT/'build/sequence-features'
    if args.day_target:BUILD=loader.ROOT/'build/sequence-day-target'
    if args.world_time:BUILD=loader.ROOT/'build/sequence-world-time'
    if args.weather:BUILD=loader.ROOT/'build/sequence-weather'
    if args.weather_native:BUILD=loader.ROOT/'build/sequence-weather-native'
    if args.equipment:BUILD=loader.ROOT/'build/sequence-equipment'
    if args.equipment_v2:BUILD=loader.ROOT/'build/sequence-equipment-v2'
    if args.equipment_v3:BUILD=loader.ROOT/'build/sequence-equipment-v3'
    if args.equipment_v4:BUILD=loader.ROOT/'build/sequence-equipment-v4'
    if args.equipment_v5:BUILD=loader.ROOT/'build/sequence-equipment-v5'
    if args.equipment_v6:BUILD=loader.ROOT/'build/sequence-equipment-v6'
    if args.equipment_v7:BUILD=loader.ROOT/'build/sequence-equipment-v7'
    if args.equipment_v8:BUILD=loader.ROOT/'build/sequence-equipment-v8'
    if args.equipment_v9:BUILD=loader.ROOT/'build/sequence-equipment-v9'
    if args.equipment_v10:BUILD=loader.ROOT/'build/sequence-equipment-v10'
    configure()
    manifest=json.loads((BUILD/'BUILD.json').read_text(encoding='utf-8-sig'))
    if not manifest.get('native_state'):raise ValueError('Not a native-state build')
    if args.equipment and not manifest.get('equipment_tableau_candidate'):raise ValueError('Not an equipment build')
    if args.equipment_v2 and manifest.get('equipment_revision')!=2:raise ValueError('Not equipment revision 2')
    if args.equipment_v3 and manifest.get('equipment_revision')!=3:raise ValueError('Not equipment revision 3')
    if args.equipment_v4 and manifest.get('equipment_revision')!=4:raise ValueError('Not equipment revision 4')
    if args.equipment_v5 and manifest.get('equipment_revision')!=5:raise ValueError('Not equipment revision 5')
    if args.equipment_v6 and manifest.get('equipment_revision')!=6:raise ValueError('Not equipment revision 6')
    if args.equipment_v7 and manifest.get('equipment_revision')!=7:raise ValueError('Not equipment revision 7')
    if args.equipment_v8 and manifest.get('equipment_revision')!=8:raise ValueError('Not equipment revision 8')
    if args.equipment_v9 and manifest.get('equipment_revision')!=9:raise ValueError('Not equipment revision 9')
    if args.equipment_v10 and (manifest.get('equipment_revision')!=10 or not manifest.get('npc_native_scale_candidate') or not manifest.get('environment_clock_candidate')):raise ValueError('Not integrated NPC/environment build')
    if args.fixture:report=full_loader.self_test()
    else:
        game,_=open_session();pid=game[0]
        for m in loader.modules(pid):
            if m['path'].name.lower()=='crimsonmeditation.asi':
                raise ValueError('Installed CrimsonMeditation ASI remains resident; user must disable it in DMM before a normal new game process for candidate testing')
            if m['path'].resolve().is_relative_to((loader.ROOT/'build').resolve()) and m['path'].resolve()!=loader.DLL.resolve():
                raise ValueError('Old project DLL remains resident; normal user restart required, no hot replacement')
        if args.execute:
            raw,serial,report=runner.preflight(pid)
            offset=runner.LOG.stat().st_size
            def tail():
                with runner.LOG.open('rb') as f:f.seek(offset);return runner.lines(f.read().decode('ascii'))
            try:
                runner.set_command(raw,1,serial);print('ONE_INTEGRATED_COMMAND_SENT',flush=True)
                deadline=time.monotonic()+45
                while time.monotonic()<deadline:
                    events=tail();names={r.get('event','') for r in events}
                    if 'native_state_seated_both_channels_observed' in names:
                        report['result']='native_state_seated_both_channels_observed';break
                    failed=[n for n in names if n.startswith(('refused_','native_state_cancelled','native_state_context_changed','native_state_input_contract','native_state_boundary_or_install_timeout'))]
                    if failed:report['result']=sorted(failed);break
                    time.sleep(.1)
                else:report['result']='no_native_state_install_observed_no_retry'
            finally:
                latest=runner.config()
                if latest['Trial'].getint('RequestSerial')==serial:runner.set_command(latest,0,serial+1)
                time.sleep(.2);report['events']=tail()
        else:
            report=full_loader.code_preflight(pid,True,True)
            if args.equipment_v5 or args.equipment_v6 or args.equipment_v7 or args.equipment_v8 or args.equipment_v9 or args.equipment_v10:
                report['input_imports']=inspect_imports(game,args.equipment_v6 or args.equipment_v7 or args.equipment_v8 or args.equipment_v9 or args.equipment_v10)
                if not report['input_imports']['compatible']:raise ValueError('Input import preflight refused before DLL load')
            report['loader']=loader.run(pid,load=args.load)
    path=BUILD/('trial-'+str(time.time_ns())+'.json');path.write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps({'report':str(path),**report},indent=2))
if __name__=='__main__':main()
