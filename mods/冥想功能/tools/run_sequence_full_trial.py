"""Bounded full sword04 trial. Default only checks; --execute sends one command.

No process injection, UI input, manual save access or game directory writes.
Requires the fixed full-trial module already initialized in this exact PID.
"""
import argparse
import configparser
import ctypes
from ctypes import wintypes
import io
import json
import os
import time
from load_native_trial import modules, sha
from probe_playback_clock import open_session
from probe_running_game import ROOT
from probe_dance_request_definition import observe as definition_observe
from probe_dance_transform import observe as transform_observe
from probe_native_clip_library import observe_library

BUILD=ROOT/'build/sequence-full-trial'
CONFIG=BUILD/'SequenceFullTrial.ini'
LOG=BUILD/'SequenceFullTrial.jsonl'
MENU_RETURN=False
MENU_RETURN_REVISION=0
SIT_HANDOFF=False
IMMEDIATE_SIT=False
SIT_FEEDBACK=False
SIT_FEEDBACK_V2=False


def checked_sit_library(game,anchor,manifest):
    if manifest.get('sit_handoff') is not True:
        raise ValueError('This build does not contain the sit handoff')
    library=observe_library(game,anchor)
    wanted='character/motion/1_pc/1_phm/cd_phm_basic_00_00_sit_std_meditation_stt_02.paa'
    meditation=library.get('meditation',{})
    collection=meditation.get('collection') or {}
    selected=[row.get('resource') for row in meditation.get('clips',[]) if row.get('target')==wanted]
    if (library.get('pid')!=game[0] or not library.get('links_stable')
            or collection.get('vtable_rva')!='0x5a23a48' or collection.get('inactive_15')!=0
            or len(selected)!=1 or not selected[0]):
        raise ValueError('Current sit library is missing or changed; no native request')
    resource=selected[0]
    if (resource.get('vtable_rva')!='0x5a46a48' or resource.get('inactive_15')!=0
            or resource.get('name',{}).get('text')!=wanted
            or resource.get('name',{}).get('hash')!='0x377b9c4d'
            or not 0<resource.get('duration_8c',0)<=10):
        raise ValueError('Current sit resource contract changed; no native request')
    return library


def terminal_result(names,sit_handoff=False,sit_feedback=False):
    if sit_feedback:
        for event in ('sit_feedback_replacements_observed','sit_feedback_window_finished',
                      'sit_feedback_cancelled_input_or_focus','sit_feedback_context_changed','sit_feedback_refused_player',
                      'sit_handoff_cancelled','sit_handoff_refused_completion','sit_handoff_refused_context'):
            if event in names:return event
    elif sit_handoff:
        for event in ('sit_handoff_complete','sit_handoff_cancelled',
                      'sit_handoff_refused_completion','sit_handoff_refused_context'):
            if event in names:return event
    elif 'owned_stage_finalized' in names:
        return 'owned_native_finalizer_return_observed'
    if any(name and name.startswith('refused_') for name in names) or 'command_expired_no_call' in names:
        return 'command_refused_or_expired'
    return None


def lines(raw):
    return [json.loads(line) for line in raw.splitlines(keepends=True) if line.endswith('\n')]


def config():
    raw=configparser.ConfigParser()
    raw.optionxform=str
    raw.read(CONFIG,encoding='ascii')
    return raw


def set_command(raw,execute,serial):
    raw['Trial']['Execute']=str(execute)
    raw['Trial']['RequestSerial']=str(serial)
    out=io.StringIO()
    raw.write(out)
    temporary=CONFIG.with_suffix('.pending.ini')
    temporary.write_text(out.getvalue(),encoding='ascii')
    os.replace(temporary,CONFIG)


def current_log(raw,pid):
    parsed=lines(raw)
    starts=[i for i,row in enumerate(parsed) if row.get('event')=='loaded_no_hook_yet']
    if not starts or parsed[starts[-1]].get('pid')!=pid:
        raise ValueError('No initialization log for this exact PID')
    return parsed[starts[-1]:]


def preflight(pid):
    game,anchor=open_session()
    if game[0]!=pid:
        raise ValueError('Game process changed')
    dll=BUILD/'SequenceFullTrial.dll'
    manifest=json.loads((BUILD/'BUILD.json').read_text(encoding='utf-8-sig'))
    loaded=[m for m in modules(pid) if m['path'].name.lower()==dll.name.lower()]
    if sha(dll)!=manifest['dll_sha256'] or len(loaded)!=1 or loaded[0]['path'].resolve()!=dll.resolve():
        raise ValueError('Exact full trial module must already be loaded')
    rows=current_log(LOG.read_text(encoding='ascii'),pid)
    if not any(r.get('event')=='ready_passthrough' for r in rows):
        raise ValueError('Full trial did not initialize')
    if manifest.get('repeatable') is True:
        armed=[r.get('serial',0) for r in rows if r.get('event')=='armed_one_native_attempt']
        finished=[r.get('serial',0) for r in rows if r.get('event') in ('cycle_finished_ready_again','cycle_ready_after_unused_command')]
        if armed and max(finished,default=0)<max(armed):
            raise ValueError('Current cycle has not returned to verified idle')
    elif any(r.get('event')=='armed_one_native_attempt' for r in rows):
        raise ValueError('Lifetime command already used; no repeat or hot reload')
    raw=config()
    settings=raw['Trial']
    serial=settings.getint('RequestSerial')+1
    if settings.getint('Enabled')!=1 or settings.getint('Execute')!=0 or not 0<serial<0xfffffffe:
        raise ValueError('Trial disabled or a command is already pending')
    definition=definition_observe(game,0xf425300000000)
    transform=transform_observe(game,anchor)
    selected=[d for d in definition['definitions'] if d.get('selected')]
    if (not definition['links_stable'] or not transform['links_stable'] or len(selected)!=1
            or selected[0].get('name')!='cd_seq_skill_learned_sword_04'):
        raise ValueError('Definition or current actor changed during preflight')
    menu_event=None
    if MENU_RETURN:
        from probe_menu_return_event import observe as observe_menu_event
        menu_event=observe_menu_event()
        listeners=menu_event['subscribers']
        if (manifest.get('scoped_menu_return_filter') is not True
                or manifest.get('menu_return_revision',1)!=MENU_RETURN_REVISION or menu_event['pid']!=pid
                or not menu_event['links_stable'] or menu_event['event_rtti']['vtable_rva']!='0x5499c08'
                or len(listeners)!=1 or listeners[0]['function_rva']!='0xcfed30'
                or listeners[0]['owner_rtti']['vtable_rva']!='0x5553290'):
            raise ValueError('Menu return contract changed; no native request')
    sit_library=checked_sit_library(game,anchor,manifest) if SIT_HANDOFF else None
    if IMMEDIATE_SIT and manifest.get('immediate_sit') is not True:
        raise ValueError('This build does not contain immediate paired sit submission')
    if SIT_FEEDBACK and manifest.get('sit_feedback') is not True:
        raise ValueError('This build does not contain passive sit clock feedback')
    if SIT_FEEDBACK_V2:
        check_background_build(manifest,settings,rows)
    return raw,serial,{'pid':pid,'dll_sha256':manifest['dll_sha256'],
                       'definition':definition,'transform':transform,
                       'scoped_menu_return_filter':MENU_RETURN,'menu_event':menu_event,
                       'sit_handoff':SIT_HANDOFF,'sit_library':sit_library,
                       'immediate_sit':IMMEDIATE_SIT,
                       'sit_feedback':SIT_FEEDBACK,
                       'background_playback':SIT_FEEDBACK_V2,
                       'debugger_started':False,'game_files_written':False,
                       'visual_weapon_camera_result':'requires_user_observation'}


def check_background_build(manifest,settings,rows):
    if (manifest.get('background_playback_supported') is not True
            or manifest.get('entry_ready_before_claim') is not True
            or settings.getint('AllowBackground',0)!=1
            or not any(r.get('event')=='background_playback_enabled_foreground_input_only' for r in rows)):
        raise ValueError('Background build or initialized background policy not confirmed')


def focus_sampler(pid):
    # Read only a boolean relative to the target game, not titles/screens or
    # other apps' input. Timestamp shares the native log's GetTickCount64 clock.
    user=ctypes.WinDLL('user32',use_last_error=True)
    kernel=ctypes.WinDLL('kernel32',use_last_error=True)
    user.GetForegroundWindow.argtypes=[];user.GetForegroundWindow.restype=wintypes.HWND
    user.GetWindowThreadProcessId.argtypes=[wintypes.HWND,ctypes.POINTER(wintypes.DWORD)]
    user.GetWindowThreadProcessId.restype=wintypes.DWORD
    kernel.GetTickCount64.argtypes=[];kernel.GetTickCount64.restype=ctypes.c_ulonglong
    def sample():
        foreground=wintypes.DWORD()
        user.GetWindowThreadProcessId(user.GetForegroundWindow(),ctypes.byref(foreground))
        return {'tick':kernel.GetTickCount64(),'game_focused':foreground.value==pid}
    return sample


def main():
    global BUILD,CONFIG,LOG,MENU_RETURN,MENU_RETURN_REVISION,SIT_HANDOFF,IMMEDIATE_SIT,SIT_FEEDBACK,SIT_FEEDBACK_V2
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pid',type=int,required=True)
    parser.add_argument('--execute',action='store_true')
    variant=parser.add_mutually_exclusive_group()
    variant.add_argument('--menu-return',action='store_true',help='Select the first candidate with an owned-stage menu filter')
    variant.add_argument('--menu-return-v2',action='store_true',help='Select the corrected bounded-name candidate')
    variant.add_argument('--sit-handoff',action='store_true',help='Full dance then one sit request per body channel')
    variant.add_argument('--immediate-sit',action='store_true',help='Prepare channels first, full dance then direct paired sit submission')
    variant.add_argument('--sit-feedback',action='store_true',help='Immediate sit followed by bounded passive clock identity observation')
    variant.add_argument('--sit-feedback-v2',action='store_true',help='Background-capable sit feedback with foreground-only direction input')
    args=parser.parse_args()
    SIT_FEEDBACK_V2=args.sit_feedback_v2
    SIT_FEEDBACK=args.sit_feedback or SIT_FEEDBACK_V2
    IMMEDIATE_SIT=args.immediate_sit or SIT_FEEDBACK
    SIT_HANDOFF=args.sit_handoff or IMMEDIATE_SIT
    MENU_RETURN=args.menu_return or args.menu_return_v2 or SIT_HANDOFF
    MENU_RETURN_REVISION=2 if args.menu_return_v2 or SIT_HANDOFF else 1 if args.menu_return else 0
    if MENU_RETURN:
        BUILD=ROOT/('build/sequence-sit-feedback-v2' if SIT_FEEDBACK_V2 else 'build/sequence-sit-feedback' if SIT_FEEDBACK else 'build/sequence-immediate-sit' if IMMEDIATE_SIT else 'build/sequence-sit-trial' if SIT_HANDOFF else 'build/sequence-menu-trial-v2' if args.menu_return_v2 else 'build/sequence-menu-trial')
        CONFIG=BUILD/'SequenceFullTrial.ini'
        LOG=BUILD/'SequenceFullTrial.jsonl'
    raw,serial,report=preflight(args.pid)
    report.update(execute_requested=args.execute,serial=serial)
    path=BUILD/('trial-'+str(time.time_ns())+'.json')
    if not args.execute:
        report['result']='read_only_preflight_passed'
        path.write_text(json.dumps(report,indent=2),encoding='utf-8')
        print(json.dumps({'report':str(path),'result':report['result']},indent=2),flush=True)
        return
    offset=LOG.stat().st_size
    sample_focus=focus_sampler(args.pid) if SIT_FEEDBACK_V2 else None
    focus_samples=[]
    def tail():
        with LOG.open('rb') as file:
            file.seek(offset)
            return lines(file.read().decode('ascii'))
    try:
        # The resident module re-resolves actor/transform/cache on the game
        # update before generating a fresh native key. No preflight pointer
        # is written into a command or reused as a native request parameter.
        set_command(raw,1,serial)
        print('ONE_FULL_SWORD04_COMMAND_SENT',flush=True)
        deadline=time.monotonic()+(45 if SIT_HANDOFF else 35)
        while time.monotonic()<deadline:
            if sample_focus:focus_samples.append(sample_focus())
            events=tail()
            names={r.get('event') for r in events}
            result=terminal_result(names,SIT_HANDOFF,SIT_FEEDBACK)
            if result:
                report['result']=result
                break
            time.sleep(.1)
        else:
            report['result']='no_handoff_terminal_observed_no_automatic_repeat' if SIT_HANDOFF else 'no_finalizer_observed_no_automatic_repeat'
    finally:
        latest=config()
        if latest['Trial'].getint('RequestSerial')==serial:
            set_command(latest,0,serial+1)
        time.sleep(.2)
        report['events']=tail()
        if sample_focus:
            report['focus_samples']=focus_samples
            report['background_samples']=sum(not row['game_focused'] for row in focus_samples)
            report['foreground_samples']=sum(row['game_focused'] for row in focus_samples)
        if MENU_RETURN:
            report['menu_return_suppressed']=sum(row.get('event')=='owned_stage_menu_return_suppressed' for row in report['events'])
            report['menu_visual_result']='requires_user_confirmation_no_auto_menu_then_manual_menu'
        report['config_execute']=config()['Trial'].getint('Execute')
        path.write_text(json.dumps(report,indent=2),encoding='utf-8')
        print(json.dumps({'report':str(path),'result':report.get('result','interrupted_unknown_do_not_repeat'),
                          'events':report['events'],'config_execute':report['config_execute']},indent=2),flush=True)


if __name__=='__main__':
    main()
