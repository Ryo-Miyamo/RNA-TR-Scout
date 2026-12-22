from unittest import TestCase
from rnasplice.inputs import _accepted, CLASS_FIELDS, COUNT_FIELDS
from rnasplice.analyze import _geometry

class CountVersions(TestCase):
    def test_both_tied_positions_must_be_in_a_single_aligned_block(self):
        p=dict(read_length_bp=200,target_start=100,target_end=157)
        a=dict(strand="+",cigar="170M100N30M",ref_start=0,ref_end=300)
        ok=[(100,127),(130,157)]
        self.assertEqual(_geometry(a,p,ok,[],True,True),[])
        self.assertIn("TIED_CONSENSUS_RUNS",_geometry(a,p,ok,[],True,False))
        self.assertIn("CONSENSUS_OUTSIDE_BLOCK",_geometry(a,p,[ok[0],(160,187)],[],True,True))

    def test_accepted_tie_is_versioned(self):
        r=dict.fromkeys(CLASS_FIELDS+COUNT_FIELDS,".")
        r.update(count_status="COUNT_ONLY",accepted_count="9",accepted_runs="100-127;130-157",
                 accepted_count_once="1",consensus_status="TIED_MAXIMA",consensus_check="CLEAR",
                 specified_reasons="TIED|POSITION",terminal_side="NONE",sizing_status="EXACT_SPAN",
                 specified_class="HELD",specified_decision="REVIEW",specified_count_once="0",
                 attribution="HELD",run_check="MULTIPLE_POSITIONS",specified_repeat_count="9",
                 extended_n="9",specified_runs="100-127;130-157")
        spans=[(100,127),(130,157)]
        self.assertEqual(_accepted(r,"CAG",spans,"0.6.1.dev10"),spans)
        with self.assertRaises(ValueError):_accepted(r,"CAG",spans,"0.6.1.dev9")
        with self.assertRaises(ValueError):_accepted(dict(r,accepted_runs="100-127"),"CAG",spans,"0.6.1.dev10")
        with self.assertRaises(ValueError):_accepted(dict(r,specified_reasons="TIED|DETACHED"),"CAG",spans,"0.6.1.dev10")
