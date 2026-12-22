"""The new vocabulary is confined to final fields and controlled labels."""
import csv
import gzip
from pathlib import Path
import tempfile
import unittest

from rnatr_scout import cli, report_names as names
from rnatr_scout.finalize import digest


class PublicReport(unittest.TestCase):
    def test_cli(self):
        parser = cli.build_parser()
        for options in ("report --core-dir core --out new",
                        "run --fastq reads.fastq --sample-id s --output-dir out",
                        "measure-and-report --fastq f --calls c --alignment a --projection p --fasta r --fai i --out out"):
            self.assertFalse(parser.parse_args(options.split()).review20)
            self.assertTrue(parser.parse_args(options.split() + ["--review20"]).review20)

    def test_no_identifier_rewriting(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "disease_measurements.tsv.gz"
            with gzip.open(source, "wt") as f:
                f.write("sample_id\tread_id\tdecision\tdisease_decision\tdisease_n\tdisease_reasons\n"
                        "STANDARD_SUPPORT\tDISEASE_GAP\tSHORT_SUPPORT\tREVIEW\t0\tDISEASE_COLLISION|TIED\n")
            stats = dict(files={source.name: dict(sha256=digest(source))},
                         views=dict(disease=1, disease_counted=0, supported=1),
                         loci=dict(disease_supported=0), support_changed=False)
            names.publish(root, stats, False)
            dest = root / "specified_motif_measurements.tsv.gz"
            with gzip.open(dest, "rt") as f:
                row, = csv.DictReader(f, delimiter="\t")
            self.assertEqual(row, dict(sample_id="STANDARD_SUPPORT", read_id="DISEASE_GAP",
                                      decision="PASS_SHORT", specified_decision="REVIEW",
                                      specified_repeat_count="0", specified_reasons="SPECIFIED_COLLISION|TIED"))
            self.assertEqual(stats["views"], dict(specified=1, specified_counted=0, qc_pass=1))
            self.assertEqual(stats["loci"], dict(specified_qc_pass=0))
            self.assertFalse(stats["quality_decisions_changed"])
            self.assertEqual(digest(dest), stats["files"][dest.name]["sha256"])
            self.assertFalse(source.exists())

    def test_header_collision_blocks_publication(self):
        with tempfile.TemporaryDirectory() as directory:
            f = Path(directory) / "locus_summary.tsv"
            f.write_text("qc_pass\tsupported\n0\t0\n")
            with self.assertRaisesRegex(ValueError, "collision"):
                names.publish(f.parent, dict(files={f.name: dict(sha256=digest(f))}), False)

    def test_controlled_values(self):
        self.assertEqual(names.label("STANDARD_SUPPORT"), "PASS_STANDARD")
        self.assertEqual(names.label("SUPPORTED_CALL"), "QC_PASS")
        self.assertEqual(names.label("SUPPORTED_OBSERVED"), "SUPPORTED_OBSERVED")
        self.assertEqual(names.label("DISEASE_GAP"), "SPECIFIED_GAP")
        self.assertEqual(names.field("disease_count_once"), "specified_count_once")
        self.assertEqual(names.field("in_disease"), "in_specified")
