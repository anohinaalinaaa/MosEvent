import unittest
from core.services.metrics import *
S='2026-12-10T09:00:00Z';E='2026-12-10T10:00:00Z'
class MetricsTests(unittest.TestCase):
    def test_merge_overlap(self):
        self.assertEqual(duration_seconds([(S,'2026-12-10T09:30:00Z'),('2026-12-10T09:20:00Z','2026-12-10T09:45:00Z')],S,E),2700)
    def test_clip(self):
        self.assertEqual(duration_seconds([('2026-12-10T08:55:00Z','2026-12-10T10:10:00Z')],S,E),3600)
    def test_duplicate(self):
        self.assertEqual(duration_seconds([(S,E),(S,E)],S,E),3600)
    def test_disjoint(self):
        self.assertEqual(duration_seconds([(S,'2026-12-10T09:10:00Z'),('2026-12-10T09:20:00Z','2026-12-10T09:30:00Z')],S,E),1200)
    def test_invalid(self):
        with self.assertRaises(ValueError):duration_seconds([(E,S)],S,E)
    def test_naive(self):
        with self.assertRaises(ValueError):timestamp('2026-12-10T09:00:00')
    def test_presence(self):
        self.assertEqual(presence(2700,3600),75)
        self.assertEqual(presence(4000,3600),100)
        self.assertIsNone(presence(0,0))
    def test_threshold(self):
        self.assertTrue(attended(300,3600));self.assertFalse(attended(299,3600));self.assertTrue(attended(180,180))
    def test_attendance_rate(self):
        self.assertEqual(attendance_rate([True,False,True,False]),50)
        self.assertIsNone(attendance_rate([True,None]));self.assertIsNone(attendance_rate([]))
    def test_coverage(self):
        self.assertEqual(coverage([1,2,3,4],[1,1,3,5]),50);self.assertIsNone(coverage([],[]))
    def test_normalize(self):
        r={'id':'x','participant':'employee','joined_at':S,'left_at':E}
        a=normalize({'complete':True,'sessions':[r,r]},S,E)
        self.assertEqual(len(a['employee']['sessions']),1);self.assertEqual(a['employee']['seconds'],3600)
    def test_conflict(self):
        r={'id':'x','participant':'employee','joined_at':S,'left_at':E}
        with self.assertRaises(ValueError):normalize({'complete':True,'sessions':[r,{**r,'participant':'other'}]},S,E)
    def test_incomplete(self):
        with self.assertRaises(ValueError):normalize({'complete':False,'sessions':[]},S,E)
