"""All-locus output and independent transcript annotation."""
import gzip
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from rnatr_scout import cli, report_pipeline as rp
from rnatr_scout._measure import boundaries, consensus, transcripts as tx
from rnatr_scout.finalize import digest


class TranscriptAnnotations(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def index(self, name, text):
        p = self.root/name
        with (gzip.open if name.endswith(".gz") else open)(p, "wt") as f:
            f.write(text)
        dest = self.root/(name+".json")
        tx.prepare(p, dest)
        return tx.Exons(dest)

    def test_gtf_bounds_nested_exons_and_conflicts(self):
        db = self.index("test.gtf.gz",
            'chr1\tx\texon\t11\t90\t.\t+\t.\t.\n'
            'chr1\tx\texon\t14\t16\t.\t+\t.\t.\n'
            'chr1\tx\texon\t21\t100\t.\t-\t.\t.\n'
            'chr2\tx\tgene\t4\t90\t.\t-\t.\t.\n')
        self.assertEqual(db.strand("chr1", 10, 90), ("+", "EXON"))
        self.assertEqual(db.strand("chr1", 15, 18), ("+", "EXON"))
        self.assertEqual(db.strand("chr1", 9, 90), (None, "NO_EXON"))
        self.assertEqual(db.strand("chr1", 20, 90), (None, "CONFLICT"))
        self.assertEqual(db.strand("chr1", 20, 100), ("-", "EXON"))
        self.assertEqual(db.strand("chr2", 30, 40), (None, "NO_EXON"))

    def test_bed12_does_not_bridge_introns(self):
        db = self.index("test.bed12", "chr1\t100\t300\ta\t0\t-\t100\t300\t0\t2\t50,80,\t0,120,\n")
        for left, right in [(100, 150), (220, 300)]:
            self.assertEqual(db.strand("chr1", left, right), ("-", "EXON"))
        for left, right in [(149, 151), (150, 220), (100, 300)]:
            self.assertEqual(db.strand("chr1", left, right), (None, "NO_EXON"))
        with self.assertRaisesRegex(ValueError, "line 1"):
            self.index("bad.bed", "chr1\t100\t300\ta\t0\t-\t100\t300\t0\t2\t50,81,\t0,120,\n")

    def test_real_panel_gtf_at_nonpanel_positions(self):
        path = Path(__file__).resolve().parents[2]/"extras/splice/resources/gencode50.panel.gtf.gz"
        if not path.exists():
            self.skipTest("Optional splice test data absent")
        dest = self.root/"index"
        tx.prepare(path, dest)
        db = tx.Exons(dest)
        self.assertEqual(db.strand("chr4", 3041400, 3041450), ("+", "EXON"))
        self.assertEqual(db.strand("chr12", 111598800, 111598850), ("-", "EXON"))

    def test_reference_and_annotation_binding(self):
        fasta, fai, annotation = [self.root/n for n in ("r.fa", "r.fa.fai", "exons.gtf")]
        for p in (fasta, fai, annotation):
            p.write_text(p.name)
        with patch.object(tx, "standard_files", return_value=[(annotation, digest(annotation))]):
            p, src = rp._annotation(fasta, None)
            self.assertEqual((p, src["source"]), (annotation, "GENCODE_V50"))
            def source():
                return rp._plan([fasta, fai], 1, "compact", 1, annotation=src)["transcript_annotation"]
            self.assertEqual(source()["source"], "PANEL_ONLY")
            with patch.object(tx, "FASTA_SHA", digest(fasta)):
                self.assertEqual(source(), src)
            annotation.write_text("changed")
            self.assertEqual(rp._annotation(fasta, None)[1]["source"], "PANEL_ONLY")
            self.assertEqual(rp._annotation(fasta, annotation)[1]["source"], "EXPLICIT")
        with self.assertRaises(ValueError):
            rp._annotation(fasta, self.root/"absent.gtf")

    def test_report_options(self):
        for command in ("report --core-dir core --out o", "run --sample-id s --fastq f --output-dir o",
                        "measure-and-report --fastq f --calls c --alignment a --projection p --fasta r --fai i --out o"):
            args = cli.build_parser().parse_args(command.split()+["--transcript-annotation", "a.gtf.gz"])
            self.assertEqual(args.transcript_annotation, Path("a.gtf.gz"))

    def test_general_direction_and_limits(self):
        db = self.index("reverse.gtf", 'chr1\tx\texon\t1\t200\t.\t-\t.\t.\n')
        seq = "CTG"*2 + "TTG" + "CTG"*3
        row = dict(strand="+", catalog_role="OTHER", target_chrom="chr1", target_start="0",
                   target_end="12", gap_bp="18", gap_start="0", gap_end="18", raw_unit="CTG",
                   run_units="3", run_positions="9-18", read_id="x")
        obs = boundaries._structure(seq, row, "CTG", db)
        self.assertEqual(obs["observed_structure_tx"], "(CAG)3-CAA-(CAG)2")
        self.assertEqual(obs["unit_counts_tx"], "CAG=5,CAA=1")
        self.assertEqual(obs["unit_counts"], "CTG=5,TTG=1")
        self.assertEqual((obs["template_copies_min"], obs["template_copies_max"]), (6, 6))
        self.assertNotIn("observed_structure_tx", boundaries._structure(seq, row, "CTG"))
        self.assertEqual(len(consensus.TABLE_FIELDS), 81)
        self.assertEqual(consensus.TABLE_FIELDS[57], "possible_ends")

    def test_size_limit_still_reports_extrema(self):
        n = 22223
        seq = "CAG"*n
        row = dict(strand="+", catalog_role="OTHER", gap_start="0", gap_end=str(len(seq)),
                   gap_bp=str(len(seq)), raw_unit="CAG", run_units=str(n),
                   run_positions=f"0-{len(seq)}", read_id="long")
        obs = boundaries._structure(seq, row, "CAG")
        self.assertEqual(obs["alignment"], "SIZE_LIMIT")
        self.assertEqual((obs["template_copies_min"], obs["template_copies_max"]), (n, n))
        self.assertEqual(obs["unit_counts"], f"CAG={n}")
