"""Pure Python checks for shape key reorder correctness and operator-count bounds."""
import importlib.util
import itertools
from pathlib import Path
import random
import unittest


ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('shape_key_reorder', ROOT / 'core' / 'reorder.py')
reorder = importlib.util.module_from_spec(spec)
spec.loader.exec_module(reorder)


def apply_plan(order, moves):
    result = list(order)
    for name, mode, repetitions in moves:
        for _ in range(repetitions):
            index = result.index(name)
            if mode == 'TOP':
                result.insert(1, result.pop(index))
            elif mode == 'BOTTOM':
                result.append(result.pop(index))
            else:
                if mode != 'UP' or index <= 1:
                    raise AssertionError('Invalid native move in reorder plan')
                result.insert(index - 1, result.pop(index))
    return result


class ReorderTests(unittest.TestCase):
    def assert_reorders(self, current, desired, allow_top=True):
        moves = reorder.plan_moves(current, desired, allow_top=allow_top)
        self.assertEqual(apply_plan(current, moves), desired)
        self.assertLessEqual(sum(count for _, _, count in moves), max(0, len(current) - 1))

    def test_all_permutations_of_six_keys(self):
        current = ['Basis'] + list('abcdef')
        for permutation in itertools.permutations(current[1:]):
            self.assert_reorders(current, ['Basis'] + list(permutation))

    def test_shuffled_large_orders(self):
        rng = random.Random(26118)
        for _ in range(100):
            current = [f'key_{index}' for index in range(220)]
            desired = list(current)
            rng.shuffle(current)
            rng.shuffle(desired)
            self.assert_reorders(['Basis'] + current, ['Basis'] + desired)

    def test_absolute_key_plans_never_use_top_and_still_cover_all_permutations(self):
        current = ['Basis'] + list('abcdef')
        for permutation in itertools.permutations(current[1:]):
            desired = ['Basis'] + list(permutation)
            moves = reorder.plan_moves(current, desired, allow_top=False)
            self.assertNotIn('TOP', [mode for _, mode, _ in moves])
            self.assert_reorders(current, desired, allow_top=False)

    def test_empty_or_unchanged_orders_need_no_moves(self):
        for current in ([], ['Basis'], ['Basis', 'a', 'b', 'c']):
            self.assertEqual(reorder.plan_moves(current, current), [])

    def test_adjacent_edits_need_only_one_call(self):
        current = ['Basis'] + list('abcdefghij')
        for index in range(1, len(current) - 1):
            desired = list(current)
            desired[index], desired[index + 1] = desired[index + 1], desired[index]
            moves = reorder.plan_moves(current, desired)
            self.assertEqual(sum(count for _, _, count in moves), 1)
            self.assertEqual(apply_plan(current, moves), desired)

    def test_long_rotations_need_one_call(self):
        current = ['Basis'] + [f'key_{index}' for index in range(220)]
        for desired in ([current[0], current[-1]] + current[1:-1],
                        current[:1] + current[2:] + current[1:2]):
            moves = reorder.plan_moves(current, desired)
            self.assertEqual(sum(count for _, _, count in moves), 1)
            self.assertEqual(apply_plan(current, moves), desired)

    def test_invalid_orders_are_rejected_before_moving_keys(self):
        for desired in (['a', 'Basis', 'b'], ['Basis', 'a'], ['Basis', 'a', 'a'],
                        ['Basis', 'a', 'missing']):
            with self.assertRaises(ValueError):
                reorder.plan_moves(['Basis', 'a', 'b'], desired)


if __name__ == '__main__':
    unittest.main()
