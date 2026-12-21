import unittest
from rnatr_scout.rnatr_units import measure,rc,SINGLE,SPLIT

class DualTests(unittest.TestCase):
    def call(self,s,p,q,kind=SINGLE,sub=None):
        l,h=0,len(s)
        x,y=sub or (l,h)
        return measure(s,'+','CAG',p,q,l,h,x,y,kind)

    def test_just_touching_no_overlap(self):
        s='TTT'+'CAG'*7+'A'*6+'CAG'*17+'TTT'
        r=self.call(s,24,30)
        self.assertEqual(r['projected_units'],0)
        self.assertEqual(r['projected_runs'],'.')
        self.assertEqual(r['position_flag'],'NO_UNIT_TOUCHES_PRIOR')
        self.assertEqual(r['needs_position_review'],1)

    def test_one_base_sufficient_and_full_sequence_reported(self):
        s='TTT'+'CAG'*7+'A'*6+'CAG'*17+'TTT'
        r=self.call(s,23,30)
        self.assertEqual(r['projected_units'],7)
        self.assertEqual(r['screen_units'],17)
        self.assertEqual(r['projected_runs'],'3-24')
        self.assertEqual(r['screen_runs'],'30-81')
        self.assertEqual(r['position_flag'],'LONGEST_OUTSIDE_PRIOR')
        self.assertEqual(r['needs_position_review'],1)

    def test_ties_on_both_sides(self):
        s='A'*6+'CAG'*5+'AAA'+'CAG'*5+'AAA'+'CAG'*5+'AAA'
        r=self.call(s,20,25)
        self.assertEqual(r['position_flag'],'TIE_ACROSS_PRIOR')
        self.assertEqual(r['needs_position_review'],1)
        self.assertIsNone(r['projected_start'])
        self.assertEqual(r['projected_runs'],'6-21;24-39')
        self.assertEqual(r['screen_runs'],'6-21;24-39;42-57')
        r=self.call(s,6,57)
        self.assertEqual(r['position_flag'],'MULTIPLE_BEST')
        self.assertEqual(r['needs_position_review'],1)

    def test_direct_and_reverse(self):
        s='AAA'+'CAG'*3+'A'*7+'CAG'*5+'TTT'
        n=len(s)
        r=measure(rc(s),'-','CAG',n-12,n-3,0,n,0,n,SINGLE)
        self.assertEqual(r['projected_units'],3)
        self.assertEqual(r['screen_units'],5)
        self.assertEqual(r['position_flag'],'LONGEST_OUTSIDE_PRIOR')
        self.assertEqual(r['projected_runs'],f'{n-12}-{n-3}')

    def test_split_screen_and_candidate_are_distinct(self):
        s='TTT'+'CAG'*7+'A'*6+'CAG'*17+'TTT'
        r=self.call(s,3,24,SPLIT,(3,24))
        self.assertEqual(r['inner_position_flag'],'AGREE')
        self.assertEqual(r['position_flag'],'LONGEST_OUTSIDE_PRIOR')
        self.assertEqual(r['projected_units'],r['inner_units'])
        self.assertEqual(r['detached'],1)

    def test_only_one_run_and_none(self):
        r=self.call('CAG'*7,2,6)
        self.assertEqual(r['position_flag'],'AGREE')
        self.assertEqual(r['projected_units'],7)
        z=self.call('TTT'*7,2,6)
        self.assertEqual(z['position_flag'],'NO_COMPLETE_UNIT')
        self.assertEqual(z['needs_position_review'],0)
        self.assertEqual(z['screen_runs'],'.')
