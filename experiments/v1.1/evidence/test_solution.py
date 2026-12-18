import unittest
from solution import merge_intervals

class Acceptance(unittest.TestCase):
    def test_empty(self): self.assertEqual(merge_intervals([]), [])
    def test_single(self): self.assertEqual(merge_intervals([(1,3)]), [(1,3)])
    def test_overlap(self): self.assertEqual(merge_intervals([(1,3),(2,5)]), [(1,5)])
    def test_touch(self): self.assertEqual(merge_intervals([(1,3),(3,5)]), [(1,5)])
    def test_sort(self): self.assertEqual(merge_intervals([(5,7),(1,3)]), [(1,3),(5,7)])
    def test_nested(self): self.assertEqual(merge_intervals([(1,10),(2,3),(4,8)]), [(1,10)])
    def test_negative(self): self.assertEqual(merge_intervals([(-5,-1),(-2,4)]), [(-5,4)])
    def test_points(self): self.assertEqual(merge_intervals([(1,1),(1,1)]), [(1,1)])
    def test_preserve(self):
        x=[(5,7),(1,3)]; merge_intervals(x); self.assertEqual(x,[(5,7),(1,3)])
    def test_invalid(self):
        for x in [[(5,1)],[(1,10),(5,1)]]:
            with self.assertRaises(ValueError): merge_intervals(x)
