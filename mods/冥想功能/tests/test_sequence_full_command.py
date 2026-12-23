"""Command preflight regression with all process access replaced by fixtures."""
import configparser
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import run_sequence_full_trial as trial


class CommandTests(unittest.TestCase):
    def setUp(self):
        self.fixture=trial.ROOT/'build/sequence-full-trial/command-fixture'
        self.assertTrue(self.fixture.resolve().is_relative_to(trial.ROOT.resolve()))
        self.fixture.mkdir(parents=True,exist_ok=True)
        (self.fixture/'BUILD.json').write_text(json.dumps({'dll_sha256':'fixture'}))
        self.patches=[patch.object(trial,'BUILD',self.fixture),
                      patch.object(trial,'CONFIG',self.fixture/'SequenceFullTrial.ini'),
                      patch.object(trial,'LOG',self.fixture/'SequenceFullTrial.jsonl'),
                      patch.object(trial,'open_session',return_value=((123,0x140000000,1),0x6c29760)),
                      patch.object(trial,'sha',return_value='fixture'),
                      patch.object(trial,'modules',return_value=[{'path':self.fixture/'SequenceFullTrial.dll'}]),
                      patch.object(trial,'definition_observe',return_value={'links_stable':True,'definitions':[{'selected':True,'name':'cd_seq_skill_learned_sword_04'}]}),
                      patch.object(trial,'transform_observe',return_value={'links_stable':True})]
        for item in self.patches:item.start()
        self.addCleanup(lambda:[item.stop() for item in reversed(self.patches)])
        self.rows=[{'event':'loaded_no_hook_yet','pid':123},{'event':'ready_passthrough','pid':123}]
        self.save_log()
        raw=configparser.ConfigParser();raw.optionxform=str
        raw['Trial']={'Enabled':'1','Execute':'0','RequestSerial':'0'}
        trial.set_command(raw,0,0)

    def save_log(self):
        trial.LOG.write_text(''.join(json.dumps(row)+'\n' for row in self.rows),encoding='ascii')

    def test_preflight_does_not_arm(self):
        raw,serial,report=trial.preflight(123)
        self.assertEqual(serial,1)
        self.assertEqual(raw['Trial'].getint('Execute'),0)
        self.assertEqual(trial.config()['Trial'].getint('RequestSerial'),0)
        self.assertFalse(report['game_files_written'])

    def test_wrong_pid_and_stale_log(self):
        with self.assertRaises(ValueError):trial.preflight(456)
        self.rows.extend([{'event':'loaded_no_hook_yet','pid':789},{'event':'ready_passthrough','pid':789}]);self.save_log()
        with self.assertRaises(ValueError):trial.preflight(123)

    def test_repeated_command_rejected(self):
        self.rows.append({'event':'armed_one_native_attempt','serial':1});self.save_log()
        with self.assertRaises(ValueError):trial.preflight(123)

    def test_pending_or_unready_rejected(self):
        trial.set_command(trial.config(),1,1)
        with self.assertRaises(ValueError):trial.preflight(123)
        trial.set_command(trial.config(),0,2);self.rows=self.rows[:1];self.save_log()
        with self.assertRaises(ValueError):trial.preflight(123)

    def test_wrong_dll_rejected(self):
        with patch.object(trial,'sha',return_value='different'):
            with self.assertRaises(ValueError):trial.preflight(123)
        with patch.object(trial,'modules',return_value=[]):
            with self.assertRaises(ValueError):trial.preflight(123)

    def test_unstable_or_wrong_definition_rejected(self):
        for definition in ({'links_stable':False,'definitions':[]},
                           {'links_stable':True,'definitions':[{'selected':True,'name':'foreign'}]}):
            with patch.object(trial,'definition_observe',return_value=definition):
                with self.assertRaises(ValueError):trial.preflight(123)
        with patch.object(trial,'transform_observe',return_value={'links_stable':False}):
            with self.assertRaises(ValueError):trial.preflight(123)

    def test_log_incomplete_line_is_not_ready(self):
        self.assertEqual(trial.lines('{"event":"ready_passthrough"}'),[])


if __name__=='__main__':unittest.main(verbosity=2)
