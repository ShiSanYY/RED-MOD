"""Offline suspension checks; never starts a debugger or opens the game."""
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import debug_target_policy as policy
import bounded_debugger as debugger
import check_game_debugger_attach
import trace_animation_callsite
import trace_context_write
import trace_playback_record_id


class PolicyTests(unittest.TestCase):
    def test_only_known_owned_build_paths(self):
        for name in policy.FIXTURES:
            policy.validate_fixture_path(policy.ROOT / 'build' / name)
        for path in (policy.ROOT / 'trace_fixture.exe',
                     policy.ROOT / 'build/CrimsonDesert.exe',
                     Path('E:/Steam/steamapps/common/Crimson Desert/bin64/CrimsonDesert.exe'),
                     policy.ROOT / 'build/../research/trace_fixture.exe'):
            with self.subTest(path=str(path)), self.assertRaisesRegex(RuntimeError, 'suspended'):
                policy.validate_fixture_path(path)

    def test_query_rejects_this_python_process(self):
        # Exercises the query-only Win32 path on the process running this test.
        with self.assertRaisesRegex(RuntimeError, 'suspended'):
            policy.assert_debug_target_allowed(os.getpid())

    def test_shared_runner_rejects_before_debugger_work(self):
        with patch.object(debugger, 'assert_debug_target_allowed', side_effect=RuntimeError('suspended')):
            with patch.object(debugger.subprocess, 'Popen') as launch:
                with self.assertRaisesRegex(RuntimeError, 'suspended'):
                    debugger.run_session(123, '', policy.ROOT, 'rejected', 1)
                launch.assert_not_called()

    def test_private_runner_cannot_bypass_suspension(self):
        with patch.object(debugger, 'assert_debug_target_allowed', side_effect=RuntimeError('suspended')):
            with patch.object(debugger.subprocess, 'Popen') as launch:
                with self.assertRaisesRegex(RuntimeError, 'suspended'):
                    debugger._run_session(123, '', policy.ROOT, 'rejected', 1, None, None, True)
                launch.assert_not_called()

    def test_game_attach_preflight_rejected_before_inspection(self):
        with patch.object(check_game_debugger_attach, 'inspect') as inspect:
            with self.assertRaisesRegex(RuntimeError, 'suspended'):
                check_game_debugger_attach.main()
            inspect.assert_not_called()

    def test_observation_commands_rejected_before_inspection(self):
        for module, args in ((trace_animation_callsite, ['--end', '--observe']),
                             (trace_context_write, ['--observe']),
                             (trace_playback_record_id, ['--pending', '--observe'])):
            with self.subTest(module=module.__name__):
                with patch.object(sys, 'argv', [module.__name__] + args):
                    with self.assertRaisesRegex(RuntimeError, 'suspended'):
                        module.main()


if __name__ == '__main__':
    unittest.main(verbosity=2)
