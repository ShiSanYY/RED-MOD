from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'tools'))
from analyze_native_meditation_loop import analyze, ING, END


def sample(t, name, record, clock, actor='actor1', stable=True):
    node = {'embedded_request': {'record_id': record, 'resource_name':
            {'text': name, 'length_matches': True, 'hash_matches': True}},
            'query_fields': {'0x100': clock, '0xf0': 5.333}, 'wrap_mode_91': 0}
    return {'association_stable': stable, 'body_clock': {'end': t, 'value':
            {'links_stable': True, 'actor': actor, 'channels':
             [{'channel': ch, 'query_chain': [node]} for ch in (0, 1)]}}}


class LoopAnalysisTests(unittest.TestCase):
    def test_record_restart_is_not_natural_end_callback(self):
        value = analyze([sample(1, ING, 10, 5.2), sample(1.2, ING, 11, .1)])
        self.assertEqual(len(value['transitions']), 2)
        self.assertEqual(value['transitions'][0]['kind'], 'loop_record_replaced')
        self.assertFalse(value['natural_end_callback_observed'])

    def test_mid_cycle_stand_preserves_clock_and_observation_bracket(self):
        value = analyze([sample(1, ING, 10, 4.3), sample(1.2, END, 11, .08)])
        event = value['transitions'][0]
        self.assertEqual(event['kind'], 'stand_observed')
        self.assertEqual(event['observation_bracket'], [1, 1.2])
        self.assertEqual(event['previous_last_clock'], 4.3)
        self.assertFalse(value['input_callback_observed'])

    def test_foreign_actor_gap_and_unstable_sample_break_transitions(self):
        for tail in ([sample(1.2, END, 11, .1, actor='actor2')],
                     [sample(3, END, 11, .1)],
                     [sample(1.1, ING, 10, 4.4, stable=False), sample(1.2, END, 11, .1)]):
            self.assertEqual(analyze([sample(1, ING, 10, 4.3), *tail])['transitions'], [])

    def test_ambiguous_channel_cannot_prove_transition(self):
        row = sample(1.2, END, 11, .1)
        for channel in row['body_clock']['value']['channels']:
            channel['query_chain'] *= 2
        self.assertEqual(analyze([sample(1, ING, 10, 4.3), row])['transitions'], [])


if __name__ == '__main__':
    unittest.main()
