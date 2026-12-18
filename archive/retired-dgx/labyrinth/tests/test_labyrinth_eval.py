"""Review the evaluation independently from the learned policy and the reader."""
import io
import json
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch

from experiments.labyrinth_vss import evaluate as ev


def turn(role, text, value=None):
    slots = [SimpleNamespace(value=value, kind='noun')] if value else []
    return SimpleNamespace(role=role, text=text, slots=slots, readable=True)


class Recorded:
    prior_actions = {'ask': 0.8, 'reply': 0.2}
    prior_effects = {'continue': 0.5, 'stop': 0.5}
    by_action = {'reply': {'stop': 0.8, 'continue': 0.2}}

    def __init__(self):
        self.conditioned = []
        self.planned = []

    def check_split(self, uid, turns):
        if uid == 'training':
            raise ValueError('leakage')

    def plan(self, history):
        self.planned.append([t.text for t in history])
        return dict(sentences=['How?'], status='complete', evidence=[],
                    explanation={'action': 'ask', 'reachable_texts': ['How?', 'Sure!'],
                                 'reachable_actions': ['ask', 'reply']}, calls=['a', 'b'])

    def actions(self, history):
        return dict(reply=1.)

    def effects(self, history, logged):
        self.conditioned.append(([t.text for t in history], logged))
        return {'continue': 1.}

    def seen(self, text):
        return text == 'how?'


class EvalTest(TestCase):
    def test_effect_conditions_on_logged_action_and_no_future(self):
        history = [turn('b', 'Apple.'), turn('a', 'Orange.'), turn('b', 'HOW?')]
        bot, stream = Recorded(), io.StringIO()
        with patch.object(ev, 'action', side_effect=['reply', 'ask']), patch.object(
                ev, 'effect', return_value='continue'):
            r = ev.evaluate(bot, [('id', history)], events=stream)
        self.assertEqual(bot.planned, [['Apple.'], ['Apple.', 'Orange.']])
        self.assertEqual(bot.conditioned, [(['Apple.'], 'reply')])
        self.assertEqual(r['pairs'], 2)
        self.assertEqual(r['recorded_ABA'], 1)
        self.assertEqual(r['planner']['action_accuracy'], .5)
        self.assertEqual(r['surface']['seen']['exact'], 1)
        self.assertEqual(r['surface']['unseen']['exact'], 0)
        self.assertEqual(r['constructibility']['observed_action_n'], 2)
        self.assertEqual(r['constructibility']['selected_action_if_reachable'], .5)
        self.assertEqual(r['constructibility']['exact_n'], 1)
        self.assertEqual(r['constructibility']['selected_exact_if_reachable'], 1.)
        self.assertEqual(r['observed_effect_forecast']['history_action']['brier'], 0.)
        self.assertAlmostEqual(r['observed_effect_forecast']['action_only']['brier'], 1.28)
        self.assertIsNone(json.loads(stream.getvalue().splitlines()[-1])['outcome'])
        json.dumps(r, allow_nan=False)

    def test_skip_same_speaker_and_missing_observation(self):
        history = [turn('a', 'One.'), turn('a', 'Two.'), turn('b', 'Three.')]
        with patch.object(ev, 'action', return_value='reply'):
            r = ev.evaluate(Recorded(), [('id', history)])
        self.assertEqual(r['pairs'], 1)
        self.assertEqual(r['skipped_same_speaker'], 1)
        self.assertIsNone(r['observed_effect_forecast']['history_action']['brier'])
        self.assertIsNone(r['surface']['seen']['rate'])

    def test_missing_reading_is_not_a_fictitious_effect(self):
        history = [turn('a', 'One.'), turn('b', 'Two.'), turn('a', 'Three.')]
        history[-1].readable = False
        bot = Recorded()
        with patch.object(ev, 'action', return_value='reply'):
            r = ev.evaluate(bot, [('id', history)])
        self.assertEqual(r['pairs'], 1)
        self.assertEqual(r['skipped_unreadable_pairs'], 1)
        self.assertEqual(r['skipped_unreadable_reactions'], 1)
        self.assertEqual(r['recorded_ABA'], 0)
        self.assertFalse(bot.conditioned)

    def test_no_training_or_duplicate_dialogues(self):
        history = [turn('a', 'One.'), turn('b', 'Two.')]
        with self.assertRaisesRegex(ValueError, 'leakage'):
            ev.evaluate(Recorded(), [('training', history)])
        with patch.object(ev, 'action', return_value='reply'), self.assertRaisesRegex(ValueError, 'duplicate'):
            ev.evaluate(Recorded(), [('id', history), ('variant', history)])

    def test_binding_interventions(self):
        history = [turn('a', 'My cat.', 'cat'), turn('b', 'Where?')]
        donor = [turn('a', 'A dog.', 'dog')]
        def bind(h):
            if not h[0].slots:
                return dict(sentences=[], evidence=[])
            name = h[0].slots[0].value
            return dict(sentences=[name + '!'], evidence=[dict(turn=0, value=name)])
        probes = {'earlier': ev.Counter(), 'current': ev.Counter()}
        for n in (1, 2):
            ev.interventions(SimpleNamespace(plan=bind), history[:n], bind(history[:n]), donor, probes)
        self.assertEqual(probes['current']['removed'], 0)
        self.assertEqual(probes['earlier']['removed_abstain'], 1)
        for counts in probes.values():
            self.assertEqual(counts['swapped_new_binding'], 1)
            self.assertEqual(counts['swapped_stale_text'], 0)

    def test_probability_and_cluster_statistics(self):
        self.assertEqual(ev.score({'a': .5, 'b': .5}, 'c'), (0, 1.5))
        with self.assertRaises(ValueError):
            ev.score({'a': .2}, 'a')
        r = ev.paired([(1., 1), (0., 3)])
        self.assertEqual(r['delta'], .25)
        self.assertEqual(r['groups'], 2)
        self.assertAlmostEqual(r['ci95'][1], .25 + 1.96 * .375)
