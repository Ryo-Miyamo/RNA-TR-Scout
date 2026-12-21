"""Synthetic gene models and an offline check of the bundled reference panel."""
import gzip
from pathlib import Path
import tempfile
import unittest

from rnasplice.annotation import Annotation


def transcript(tid, intervals, strand="+", gid="G", chrom="chr1"):
    """Create deliberately unsorted GTF exon lines from half-open intervals."""
    attrs = f'gene_name "GENE"; gene_id "{gid}"; transcript_id "{tid}";'
    start, end = min(intervals)[0], max(intervals)[1]
    line = f'{chrom}\ttest\ttranscript\t{start+1}\t{end}\t.\t{strand}\t.\t{attrs}\n'
    ordered = sorted(intervals, reverse=strand == "-")
    for i, (a, b) in reversed(list(enumerate(ordered, 1))):
        line += f'{chrom}\ttest\texon\t{a+1}\t{b}\t.\t{strand}\t.\t{attrs} exon_number {i};\n'
    return line


EX = [(100, 120), (200, 220), (300, 320), (400, 420)]
GTF = (
    transcript("T.1", EX)
    + transcript("ALT", [EX[0], EX[2], EX[3]])
    + transcript("UPSTREAM", [(20, 40), EX[1]])
    + transcript("REV", EX, "-", "G2")
    + transcript("REV_ALT", [EX[1], EX[3]], "-", "G2")
    + transcript("UNRELATED", [EX[0], EX[3]], "+", "different_gene_id")
    + transcript("PARALOG", [EX[0], EX[3]], "+", "G", "chr2")
    + transcript("ONE", [EX[0]], "+", "single")
)
CATALOG = (
    "id\tgene\tchrom\ttranscript\tstrand\n"
    "P\tGENE\tchr1\tT.1\t+\n"
    "M\tGENE\tchr1\tREV\t-\n"
    "U\tGENE\tchr1\t.\t.\n"
    "WRONG_VERSION\tGENE\tchr1\tT.2\t+\n"
    "WRONG_STRAND\tGENE\tchr1\tT.1\t-\n"
    "S\tGENE\tchr1\tONE\t+\n"
)


class AnnotationTest(unittest.TestCase):
    def setUp(self):
        tmpdir = tempfile.TemporaryDirectory()
        self.addCleanup(tmpdir.cleanup)
        self.gtf = Path(tmpdir.name) / "tiny.gtf.gz"
        self.catalog = Path(tmpdir.name) / "catalog.tsv"
        self.model = self.load()

    def load(self, gtf=GTF, catalog=CATALOG):
        with gzip.open(self.gtf, "wt", encoding="utf-8") as out:
            out.write("# test\n" + gtf)
        self.catalog.write_text(catalog, encoding="utf-8")
        return Annotation(self.gtf, self.catalog)

    def check(self, target, left, right, event, label, dl, al, skipped="."):
        r = self.model.annotate(target, "chr1", left, right)
        self.assertTrue(all(isinstance(v, str) for v in r.values()))
        self.assertEqual((r["reference_event"], r["annotation"]), (event, label))
        self.assertEqual((r["donor_label"], r["acceptor_label"]), (dl, al))
        self.assertEqual(r["skipped_exons"], skipped)
        if target in ("P", "M"):
            cuts = (left, right) if target == "P" else (right, left)
            self.assertEqual((int(r["donor0"]), int(r["acceptor0"])), cuts)

    def test_tx_order_and_independent_results(self):
        self.assertEqual(self.model.exons("P"), EX)
        self.assertEqual(self.model.exons("M"), EX[::-1])
        self.model.exons("P").clear()
        self.assertEqual(self.model.exons("P"), EX)
        self.assertEqual(self.model.catalog["P"]["transcript"], "T.1")

    def test_reference_introns_on_both_strands(self):
        self.check("P", 120, 200, "ADJACENT", "KNOWN", "E1", "E2")
        self.check("M", 120, 200, "ADJACENT", "KNOWN", "E3", "E4")

    def test_skip_annotated_elsewhere_in_gene(self):
        self.check("P", 120, 300, "SKIP", "KNOWN", "E1", "E3", "2")
        self.check("M", 220, 400, "SKIP", "KNOWN", "E1", "E3", "2")
        self.check("M", 120, 300, "SKIP", "NEW_COMBINATION", "E2", "E4", "3")

    def test_new_combination_despite_paralog_match(self):
        for target in ("P", "M"):
            self.check(target, 120, 400, "SKIP", "NEW_COMBINATION", "E1", "E4", "2,3")

    def test_novel_endpoint_classes_and_one_base_shifts(self):
        self.check("P", 119, 200, "OTHER", "NEW_DONOR", "E1_INTERNAL", "E2")
        self.check("P", 121, 200, "OTHER", "NEW_DONOR", "I1", "E2")
        self.check("P", 120, 199, "OTHER", "NEW_ACCEPTOR", "E1", "I1")
        self.check("P", 120, 201, "OTHER", "NEW_ACCEPTOR", "E1", "E2_INTERNAL")
        self.check("P", 121, 299, "OTHER", "NEW_BOTH", "I1", "I2")
        self.check("M", 121, 200, "OTHER", "NEW_ACCEPTOR", "E3", "I3")
        self.check("M", 120, 201, "OTHER", "NEW_DONOR", "E3_INTERNAL", "E4")
        self.check("M", 120, 199, "OTHER", "NEW_DONOR", "I3", "E4")
        self.check("M", 121, 299, "OTHER", "NEW_BOTH", "I2", "I3")

    def test_alternative_and_out_of_gene_bounds(self):
        self.check("P", 40, 200, "OUTSIDE", "KNOWN", "OUTSIDE_REFERENCE", "E2")
        self.check("P", 20, 200, "OUTSIDE", "OUTSIDE", "OUTSIDE_REFERENCE", "E2")
        self.check("P", 120, 420, "OUTSIDE", "OUTSIDE", "E1", "OUTSIDE_REFERENCE")
        wrong = self.model.annotate("P", "chr2", 120, 200)
        self.assertEqual((wrong["reference_event"], wrong["annotation"]), ("OUTSIDE", "OUTSIDE"))
        self.assertEqual((wrong["donor0"], wrong["acceptor0"]), (".", "."))

    def test_single_exon_and_missing_models(self):
        self.check("S", 105, 110, "OTHER", "NEW_BOTH", "E1_INTERNAL", "E1_INTERNAL")
        for target in ("U", "WRONG_VERSION", "WRONG_STRAND"):
            self.assertEqual(self.model.exons(target), [])
            self.check(target, 120, 200, "NO_REFERENCE", "UNKNOWN", ".", ".")
        ambiguous = self.load(GTF + transcript("T.1", EX, "+", "copy"))
        self.assertEqual(ambiguous.exons("P"), [])

    def test_missing_and_malformed_inputs(self):
        with self.assertRaises(KeyError):
            self.model.annotate("missing", "chr1", 120, 200)
        for bounds in [(-1, 100), (0, 0), (200, 120), (1.1, 4)]:
            with self.assertRaises(ValueError):
                self.model.annotate("P", "chr1", *bounds)
        with self.assertRaises(ValueError):
            self.load(catalog=CATALOG + CATALOG.splitlines(True)[1])
        with self.assertRaises(ValueError):
            self.load(GTF + transcript("bad", [(10, 30), (20, 40)]))
        with self.assertRaises(ValueError):
            self.load("".join(line for line in GTF.splitlines(True) if "exon_number 2;" not in line))
        with self.assertRaises(ValueError):
            self.load("".join(line for line in GTF.splitlines(True) if "exon_number 4;" not in line))


class PanelTest(unittest.TestCase):
    def test_all_reference_pairs(self):
        """Exhaustive coordinate regression, not an estimate of biological frequencies."""
        panel = Path(__file__).resolve().parents[1] / "resources"
        model = Annotation(panel / "gencode50.panel.gtf.gz", panel / "catalog80.tsv")
        self.assertEqual(len(model.catalog), 80)
        absent = {r["gene"] for k, r in model.catalog.items() if not model.exons(k)}
        self.assertEqual(absent, {"MUC1", "NUTM2B-AS1", "MIR7-2"})
        adjacent = known_skip = other_skip = 0
        for target, row in model.catalog.items():
            exons = model.exons(target)
            for i, first in enumerate(exons, 1):
                for j, last in enumerate(exons[i:], i + 1):
                    low, high = sorted((first, last))
                    result = model.annotate(target, row["chrom"], low[1], high[0])
                    self.assertEqual(result["donor_label"], f"E{i}")
                    self.assertEqual(result["acceptor_label"], f"E{j}")
                    if j == i + 1:
                        self.assertEqual(result["reference_event"], "ADJACENT")
                        self.assertEqual(result["annotation"], "KNOWN")
                        adjacent += 1
                    else:
                        self.assertEqual(result["reference_event"], "SKIP")
                        self.assertIn(result["annotation"], ("KNOWN", "NEW_COMBINATION"))
                        if result["annotation"] == "KNOWN":
                            known_skip += 1
                        else:
                            other_skip += 1
        self.assertEqual((adjacent, known_skip, other_skip), (941, 241, 12279))


if __name__ == "__main__":
    unittest.main()
