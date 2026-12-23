"""Prevent the command tool cancelling a handoff at the dance finalizer."""
import copy
import configparser
import sys
import unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import run_sequence_full_trial as trial


class SitCommandTests(unittest.TestCase):
    def test_background_requires_build_and_runtime_confirmation(self):
        manifest={'background_playback_supported':True,'entry_ready_before_claim':True}
        raw=configparser.ConfigParser();raw['Trial']={'AllowBackground':'1'}
        rows=[{'event':'background_playback_enabled_foreground_input_only'}]
        trial.check_background_build(manifest,raw['Trial'],rows)
        for mode in range(4):
            bad=manifest.copy();events=rows;raw['Trial']['AllowBackground']='1'
            if mode==0:bad['background_playback_supported']=False
            if mode==1:bad['entry_ready_before_claim']=False
            if mode==2:raw['Trial']['AllowBackground']='0'
            if mode==3:events=[]
            with self.assertRaises(ValueError):trial.check_background_build(bad,raw['Trial'],events)

    def test_feedback_waits_after_both_submissions(self):
        names={'owned_stage_finalized','sit_handoff_complete','sit_feedback_armed','sit_clock_installed'}
        self.assertIsNone(trial.terminal_result(names,True,True))
        for event in ('sit_feedback_replacements_observed','sit_feedback_window_finished',
                      'sit_feedback_cancelled_input_or_focus','sit_feedback_context_changed','sit_feedback_refused_player',
                      'sit_handoff_cancelled','sit_handoff_refused_completion','sit_handoff_refused_context'):
            self.assertEqual(trial.terminal_result(names|{event},True,True),event)

    def test_dance_finalizer_keeps_handoff_pending(self):
        names={'owned_stage_started','owned_stage_finalized','owned_stage_menu_return_suppressed'}
        self.assertIsNone(trial.terminal_result(names,True))
        self.assertEqual(trial.terminal_result(names,False),'owned_native_finalizer_return_observed')
        self.assertIsNone(trial.terminal_result(names|{'sit_native_accepted'},True))

    def test_all_handoff_terminal_paths(self):
        for event in ('sit_handoff_complete','sit_handoff_cancelled','sit_handoff_refused_completion','sit_handoff_refused_context'):
            self.assertEqual(trial.terminal_result({event},True),event)
        self.assertEqual(trial.terminal_result({'refused_current_context'},True),'command_refused_or_expired')

    def test_exact_stable_sit_resource(self):
        name='character/motion/1_pc/1_phm/cd_phm_basic_00_00_sit_std_meditation_stt_02.paa'
        resource={'vtable_rva':'0x5a46a48','inactive_15':0,'name':{'text':name,'hash':'0x377b9c4d'},'duration_8c':3.5}
        library={'pid':123,'links_stable':True,'meditation':{'collection':{'vtable_rva':'0x5a23a48','inactive_15':0},'clips':[{'target':name,'resource':resource}]}}
        with patch.object(trial,'observe_library',return_value=library):
            self.assertEqual(trial.checked_sit_library((123,0,0),0,{'sit_handoff':True}),library)
            with self.assertRaises(ValueError):trial.checked_sit_library((123,0,0),0,{})
        for mode in range(6):
            invalid=copy.deepcopy(library)
            if mode==0:invalid['pid']=124
            if mode==1:invalid['links_stable']=False
            if mode==2:invalid['meditation']['clips']=[]
            if mode==3:invalid['meditation']['clips'][0]['resource']['inactive_15']=1
            if mode==4:invalid['meditation']['clips'][0]['resource']['name']['text']='foreign'
            if mode==5:invalid['meditation']['clips'][0]['resource']['duration_8c']=float('nan')
            with patch.object(trial,'observe_library',return_value=invalid):
                with self.assertRaises(ValueError):trial.checked_sit_library((123,0,0),0,{'sit_handoff':True})


if __name__=='__main__':unittest.main()
