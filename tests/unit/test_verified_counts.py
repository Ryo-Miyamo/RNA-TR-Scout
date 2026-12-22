"""Dev10 proposals never alter a primary interval or prefer one of several maxima."""
from types import SimpleNamespace
import unittest
from rnatr_scout._measure import consensus as c, verified_counts as vc
from rnatr_scout._measure.catalog.disease_arms import load

L,R=load()["HD_HTT"]


class FirstBase(unittest.TestCase):
    def test_all_three_alternates_both_strands(self):
        for n in (19,60,100):
            for alt in "ATG":
                seq=L[:-1]+alt+"CAG"*n+R
                for strand,s in (("+",seq),("-",c.cr.rc(seq))):
                    t=c.review20.measure(s,strand,100,len(s)-100,L,R,"CAG")
                    v=vc.left_edge(s,strand,"CAG",t)
                    self.assertEqual((v["units"],v["runs"]),(n,f"100-{100+n*3}"))
                    self.assertEqual(t["result"],"DIFFERENT_RUNS")
                    self.assertEqual(v['start'],'.')

    def test_only_a_single_lost_edge(self):
        seq=L[:-1]+"A"+"CAG"*19+R
        t=c.review20.measure(seq,"+",100,157,L,R,"CAG")
        for patch in [dict(possible_starts="98,100,101"),dict(possible_starts="99,101"),
                      dict(possible_ends="157,158"),dict(possible_starts="101,102"),
                      dict(possible_starts="99,100"),dict(result="INVALID_INTERVAL")]:
            self.assertIsNone(vc.left_edge(seq,"+","CAG",dict(t,**patch)))
        for edited in [seq[:127]+"CAA"+seq[130:],seq[:157]+"CAG"+seq[160:],
                       seq[:97]+"CAG"+seq[100:],seq[:99]+"N"+seq[100:]]:
            self.assertIsNone(vc.left_edge(edited,"+","CAG",t))

    def test_other_unit_lengths(self):
        for unit in ("CA", "CAAT", "CAAGA", "CTGCTC"):
            s="G"*100+unit*5+"T"*100
            t=dict(result="DIFFERENT_RUNS", possible_starts="99,100,101",possible_ends=str(100+5*len(unit)))
            self.assertEqual(vc.left_edge(s,"+",unit,t)["units"],5)


class VerifiedTies(unittest.TestCase):
    def exercise(self, flags="TIED|PHASE_REVIEW_CHANGED", other=False, **patch):
        body="CAG"*9+"CAA"+"CAG"*9
        seq=L+body+R
        runs="100-127;130-157"
        row=dict(evidence_id="a",strand="+",raw_unit="CAG",target_chrom="chr4",
                 target_start=3074876,target_end=3074933,projected_target_read_start=100,
                 projected_target_read_end=157,decision="REVIEW",gap_start="100",gap_end="157",
                 support="SHORT_ONLY",short_pair_status="PAIRED",std_pair_status="BLOCK_SHORT",
                 terminal_side="NONE",block_geometry="SUFFICIENT",sizing_status="EXACT_SPAN",
                 catalog_role="OTHER",catalog_motif_used="true",review_reasons=flags,opposite_pair="0",
                 screen_runs=runs,projected_runs=runs,run_positions=runs,review_run_positions=".",
                 position_flag="MULTIPLE_BEST",short_wide_start="100",short_wide_end="157",
                 short_narrow_start="100",short_narrow_end="157")
        row.update(patch)
        rec=dict(evidence_id="a",motif_ref_forward="CAG",runs=runs,result="HELD",longest_exact="9",
                 gap_start="100",gap_end="157",gap_bp="57",point_count_once=0,
                 reason="TIED|TIED_LONGEST_RUNS|PHASE_REVIEW_CHANGED",position_status="MULTIPLE",
                 interval_status="MEASURED")
        geo=SimpleNamespace(check=lambda r,s:"CLEAR",contains_gap=lambda r:True)
        engine=SimpleNamespace(veto=lambda *a:"NONE")
        rows,records=[row],[rec]
        if other:
            rows.append(dict(row,evidence_id="b"))
            records.append(dict(rec,evidence_id="b"))
        c.finalize_read(seq,rows,records,{},lambda *a:(L,R),geo,engine,[False]*len(rows))
        return rec

    def test_all_runs_once(self):
        r=self.exercise()
        self.assertEqual((r["accepted_count"],r["accepted_runs"],r["accepted_count_once"],r["point_count_once"]),
                         (9,"100-127;130-157",1,0))
        self.assertEqual((r["result"],r["consensus_status"]),("COUNT_ONLY","TIED_MAXIMA"))

    def test_competitors_geometry_and_incomplete_projection(self):
        for patch in [dict(projected_runs="100-127"),dict(screen_runs="130-157"),
                      dict(position_flag="TIE_ACROSS_PRIOR"),dict(opposite_pair="1"),
                      dict(terminal_side="UPSTREAM"),dict(short_narrow_end="156"),dict(other=True),
                      dict(flags="TIED|PHASE_DISJOINT"),dict(projected_target_read_end=130)]:
            r=self.exercise(**patch)
            self.assertEqual((r["result"],r["accepted_count_once"]),("HELD",0),patch)
