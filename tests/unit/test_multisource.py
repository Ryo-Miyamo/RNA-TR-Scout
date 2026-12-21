"""Cross-check interval geometry and portable fresh shard export."""
import csv
import gzip
import json
import tempfile
from pathlib import Path

from rnatr_scout.multisource import build
from rnatr_scout.multisource.events import flips, geometry, parse
from rnatr_scout.multisource.linkage import TABLES, exact, link
from rnatr_scout.multisource.schema import FIELDS as SCHEMA
import unittest
from rnatr_scout.multisource.geometry import analyze, FIELDS


def row(cig='10S20M70S',flag=0,x=100,y=120,chrom='chrM',**kw):
    return dict(chrom=chrom,sam_flag=str(flag),strand='-' if flag&16 else '+',
                ref_start=x,ref_end=y,cigar=cig,**kw)


def check(*rows,parts=((10,20),(80,90)),target=(100,120)):
    return analyze(100,list(parts),list(rows),'MT',*target)


class TestGeometry(unittest.TestCase):
    def test_distinct(self):
        v=check(row(),row('5H5S10=10X70H',2064,sa_tag_present='true',is_chimeric_candidate='true'))
        self.assertEqual(tuple(v),FIELDS)
        self.assertEqual(v['aln_status'],'OK')
        self.assertEqual(v['aln_has_sa'],1)
        self.assertEqual(v['aln_has_chimera'],1)
        self.assertTrue(all(v[k]==1 for k in v if k.startswith('aln_opp_')))
        self.assertEqual(v['aln_supp_contig'],1)
        for reverse in (False,True):
            a,b=(row(flag=16),row('10H20M70H',2048)) if reverse else (row(),row('10H20M70H',2064))
            v=check(a,b,parts=[(10,20),(70,80)])
            self.assertEqual(v['aln_opp_distinct_target'],1)
            self.assertEqual(v['aln_opp_distinct_parts'],0)

    def test_shared_raw_footprint(self):
        v=check(row(),row('70H20M10H',2064))
        self.assertEqual(v['aln_opp_shared_ref'],1)
        self.assertEqual(v['aln_opp_distinct_target'],0)
        self.assertEqual(v['aln_opp_distinct_parts'],0)
        v=check(row(),row('10H20M70H',2064),parts=[(10,90)])
        self.assertEqual(v['aln_opp_distinct_target'],1)
        self.assertEqual(v['aln_opp_distinct_parts'],0)

    def test_overlapping_parts(self):
        v=check(row(),row('10H20M70H',2064),parts=[(10,50),(49,90)])
        self.assertEqual(v['aln_status'],'OK')
        self.assertEqual(v['aln_opp_distinct_target'],1)
        self.assertEqual(v['aln_opp_distinct_parts'],0)
        v=check(row(),row('10H20M70H',2064),parts=[(10,50),(49,56),(70,90)])
        self.assertEqual(v['aln_opp_distinct_parts'],1)

    def test_secondary_and_contig(self):
        v=check(row(),row('10H20M70H',272))
        self.assertEqual(v['aln_opp_distinct_parts'],1)
        self.assertEqual(v['aln_opp_supp_distinct_parts'],0)
        self.assertEqual(v['aln_opp_supp_contig'],0)
        v=check(row(),row('10H20M70H',2064,chrom='chr2'))
        self.assertEqual(v['aln_opp_contig'],0)
        self.assertEqual(v['aln_supp_contig'],0)
        v=check(row(),row('10H20M70H',2048))
        self.assertEqual(v['aln_opp_contig'],0)
        self.assertEqual(v['aln_supp_contig'],1)

    def test_gaps(self):
        for op in ('N','D'):
            v=check(row(),row('10H10M20'+op+'10M70H',2064,90,130))
            self.assertEqual(v['aln_opp_span_target'],1)
            self.assertEqual(v['aln_opp_paired_target'],0)
            self.assertEqual(v['aln_opp_shared_ref'],0)
            self.assertEqual(v['aln_opp_distinct_parts'],0)
        v=check(row('10S10M80S',0,100,110),row('10H10M80H',2064,110,120))
        self.assertEqual(v['aln_opp_paired_target'],1)
        self.assertEqual(v['aln_opp_shared_ref'],0)
        self.assertEqual(v['aln_opp_distinct_target'],0)

    def test_insertions(self):
        for flag,parts in [(0,[(12,15),(19,23)]),(16,[(77,81),(85,88)])]:
            v=check(row('10H5M10I15M60H',flag),parts=parts)
            self.assertEqual(v['aln_primary_max_i_bp'],10)
            self.assertEqual(v['aln_primary_part_i_bp'],4)
        v=check(row('10H5M10I15M60H'),row('10H20M70H',2064),parts=[(15,25),(70,90)])
        self.assertEqual(v['aln_opp_distinct_target'],1)
        self.assertEqual(v['aln_opp_distinct_parts'],0)

    def test_partial(self):
        self.assertEqual(check()['aln_status'],'NO_ALIGNMENT')
        self.assertEqual(check(row('*',4))['aln_status'],'NO_ALIGNMENT')
        for bad in (row('bad'),row('1M3S19M77S'),{},None):
            v=check(bad)
            self.assertEqual(v['aln_status'],'UNCHECKED')
            self.assertEqual(v['aln_bad_n'],1)
        v=check(row(),row('10H20M',2064),row('!'))
        self.assertEqual(v['aln_bad_n'],1)
        self.assertEqual(v['aln_partial_n'],1)
        self.assertEqual(v['aln_status'],'PARTIAL')
        self.assertEqual(v['aln_opp_contig'],0)
        self.assertEqual(check(row(),target=('.',None))['aln_status'],'PARTIAL')
        self.assertEqual(check(row(),parts=[(0,10),(9,111)])['aln_status'],'PARTIAL')
        self.assertEqual(check(row(),parts=[])['aln_status'],'PARTIAL')


def write_table(path, record):
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "wt", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(record), delimiter="\t")
        writer.writeheader()
        writer.writerow(record)


class FreshTable(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = base = Path(tmp.name)
        self.shard = base / "shard_001"
        self.shard.mkdir()
        for filename in TABLES.values():
            # The non-eligible event has no matching rows in measurement views.
            write_table(self.shard / filename, {"evidence_id": "else", "read_id": "else"})
        self.seq = "CAG" * 4 + "A" * 36 + "CTG" * 4
        self.fq = base / "reads.fastq"
        self.fq.write_text("@r comment\n" + self.seq + "\n+\n" + "I" * 60 + "\n")
        self.calls = base / "input.tsv.gz"
        self.proj = base / "projection.tsv.gz"
        self.aln = base / "alignment.tsv"
        self.out = base / "multi.tsv.gz"
        base_call = dict(run_id="run", sample_id="s", read_id="r", projection_id="p",
                         target_region_id="TR:8-10-22:family", target_source="catalog",
                         representative_locus_id="8-10-22-AGC", strand="+",
                         candidate_window_read_start="0", candidate_window_read_end="60")
        self.projected = dict(base_call, target_chrom="chr8", target_start=10,
                              target_end=22, read_length_bp=60)
        self.call = dict(base_call, schema_version="0.4.2", caller_record_id="cid",
                         evidence_id="ev", repeat_event_id="event", integration_status="CALLED",
                         materialization_status="RETAINED_PRIMARY_EVENT", call_status="PASS",
                         compound_status="COMPLEX", canonical_motif="AGC", oriented_motif="CAG",
                         exact_repeat_bp="60", sizing_status="EXACT", lps_exact_sequence_bp="12",
                         purity="0.4", raw_tract_start=0, raw_tract_end=60,
                         repeat_bp_observed=60, repeat_segment_count=2,
                         repeat_segments_json=json.dumps([
                             dict(read_start=0, read_end=12, oriented_motif="CAG"),
                             dict(read_start=48, read_end=60, oriented_motif="CTG")]),
                         interruption_segments_json=json.dumps([
                             dict(read_start=12, read_end=48, length_bp=36, sequence="A"*36)]))
        write_table(self.calls, self.call)
        write_table(self.proj, self.projected)
        write_table(self.aln, dict(read_id="r", run_id="run", sample_id="s",
                                  **row("12M48S", 0, 10, 22, "chr8")))

    def run_shard(self):
        return build(self.shard, self.fq, self.calls, self.proj, self.aln, self.out, 1)

    def test_export(self):
        self.assertEqual(self.run_shard(), 1)
        with gzip.open(self.out, "rt") as f:
            (record,) = csv.DictReader(f, delimiter="\t")
        self.assertEqual(tuple(record), SCHEMA)
        expected = dict(shard="1", span_bp="60", union_bp="24", gap_bp="36",
                        cohort="GT50", review_geometry="1", flip_phase="1",
                        gate="OTHER_STRUCTURE", support_table="0", raw_checked="0",
                        decision="NOT_SELECTED", aln_status="OK")
        self.assertEqual({k: record[k] for k in expected}, expected)
        with self.assertRaises(FileExistsError):
            self.run_shard()

    def test_empty_header(self):
        write_table(self.calls, dict(self.call, repeat_segment_count=1))
        self.assertEqual(self.run_shard(), 0)
        with gzip.open(self.out, "rt") as f:
            self.assertEqual(list(csv.reader(f, delimiter="\t")), [list(SCHEMA)])

    def test_mismatched_sources(self):
        write_table(self.proj, dict(self.projected, sample_id="unrelated"))
        with self.assertRaisesRegex(ValueError, "projection"):
            self.run_shard()
        self.assertFalse(self.out.exists())
        write_table(self.proj, self.projected)
        self.fq.write_text("@r\n" + "C" * 60 + "\n+\n" + "I" * 60 + "\n")
        with self.assertRaisesRegex(ValueError, "gap sequence"):
            self.run_shard()
        self.assertFalse(self.out.exists())

    def test_gap_linkage(self):
        t = parse(self.call)
        self.assertEqual(link([(2, 8)], t), "ONE_PART")
        self.assertEqual(link([(12, 30)], t), "IN_GAP")
        self.assertEqual(link([(2, 54)], t), "MULTIPLE_PARTS")
        self.assertEqual(link([(70, 73)], t), "ELSEWHERE")
        self.assertEqual(geometry([(2, 8), (6, 10), (11, 15)]), (12, [(10, 11)]))
        self.assertEqual(parse(dict(self.call, exact_repeat_bp="."))["cohort"], "NO_EXACT")
        self.assertEqual(exact(self.seq, "CTG", "4", "48-60"), 12)
        with self.assertRaisesRegex(ValueError, "FASTQ"):
            exact(self.seq, "CAG", "4", "48-60")
        self.assertEqual(flips(["CAG", "TGC"])["flip_phase"], 1)
        self.assertEqual(flips(["CAG", "TGC"])["flip_rc"], 0)
        self.assertEqual(flips(["AT", "TA"])["flip_phase"], 0)
        self.assertEqual(flips(["AT", "TA"])["strand_ambiguous"], 1)
