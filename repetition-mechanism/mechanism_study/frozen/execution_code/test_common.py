"""Necessary measurement checks: primitive cycles, offsets, EOS and non-cycles."""
import unittest
from common import longest_cycle

class CycleChecks(unittest.TestCase):
    def test_primitive_period_and_partial_end(self):
        result = longest_cycle([9,8]+[1,2,3]*5+[1])
        self.assertEqual((result['start'],result['period'],result['coverage_tokens']), (2,3,16))
    def test_no_two_copy_false_positive(self):
        self.assertIsNone(longest_cycle([1,2,3]*2))
    def test_eos_not_counted(self):
        self.assertEqual(longest_cycle([1,2]*4+[151643])['end_exclusive'], 8)
    def test_one_token_period(self):
        self.assertEqual(longest_cycle([7]*9)['period'], 1)
    def test_noncontiguous_is_not_loop(self):
        self.assertIsNone(longest_cycle([1,2,3,4,1,2,3,5,1,2,3]))

if __name__ == '__main__':
    unittest.main()
