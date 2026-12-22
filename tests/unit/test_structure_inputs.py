"""Small fixtures for the standalone primary-interval reader."""
import gzip
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from rnatr_scout._measure.repeat_structure import inputs


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def table(path, header, rows):
    first = ("\t".join(header) + "\n").encode()
    with gzip.open(path, "wb") as f:
        f.write(first)
        for row in rows:
            f.write(("\t".join(row[k] for k in header) + "\n").encode())
    return dict(bytes=path.stat().st_size, sha256=sha(path),
                header_sha256=hashlib.sha256(first).hexdigest())


class InputTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.report = Path(tmp.name)
        self.fq = self.report / "reads.fastq"
        self.fq.write_bytes(b"@one comment\nAACTGCTGTT\n+\nIIIIIIIIII\n@two\nAAA\n+\nIII\n")
        self.link = self.report / "read_links"
        self.shard = self.link / "shard_000"
        self.shard.mkdir(parents=True)
        first = dict(run_id="r", sample_id="s", read_id="one", evidence_id="e1",
                     primary_id="HD_HTT", gene="HTT", strand="-", specified_motif="CAG",
                     specified_read_unit="CTG", specified_repeat_count="2", specified_runs="2-8",
                     specified_decision="PASS_SHORT", specified_count_once="1", measurement_class="POINT")
        second = dict(first, read_id="two", evidence_id="e2", specified_repeat_count=".",
                      specified_runs=".", specified_decision="UNRESOLVED", specified_count_once="0")
        self.rows = [first, second]
        self.links = [
            dict(row, target_source="STRchive", target_region_id="HD_HTT",
                 gap_start=a, gap_end=b, gap_bp=size, short_gap_start="0", short_gap_end="3")
            for row, (a, b, size) in zip(self.rows, [("2", "8", "6"), (".", ".", ".")])
        ]
        self.bind()

    def bind(self):
        calls = table(self.report / inputs.MEASUREMENTS, inputs.META, self.rows)
        flank = table(self.shard / inputs.FLANKS, (*inputs.LINK, "short_gap_start", "short_gap_end"),
                      self.links)
        joins = dict(schema="rnatr-read-links-1", joins=dict(measurement_key=inputs.KEY))
        part = self.shard / "manifest.json"
        part.write_text(json.dumps(dict(joins, index=0, binding="MEASUREMENT_SHA256",
                                        files={inputs.FLANKS: flank})))
        index = self.link / "manifest.json"
        index.write_text(json.dumps(dict(joins, shards={"shard_000": sha(part)})))
        qc = dict(complete=True, version="0.6.1.dev1", report_schema="specified-motif-1",
                  output_mode="compact", shards=1, files={inputs.MEASUREMENTS: calls},
                  read_links_sha256=sha(index), source=dict(inputs=[dict(fastq=sha(self.fq))]),
                  views=dict(specified=len(self.rows)))
        (self.report / "QC.json").write_text(json.dumps(qc))

    def read(self, locus=None):
        return list(inputs.load(self.report, [self.fq], locus))

    def test_raw_strand_and_missing_primary(self):
        (a, seq), (b, absent) = self.read()
        self.assertEqual(seq, "CTGCTG")
        self.assertEqual(a["specified_motif"], "CAG")
        self.assertEqual(b["gap_start"], ".")
        self.assertIsNone(absent)
        self.assertEqual(self.read("HD_HTT"), self.read("HTT"))
        self.assertEqual(self.read("unknown"), [])
        self.assertEqual(set(a), set(inputs.META + inputs.GAP))
        self.assertTrue(all(isinstance(v, str) for v in a.values()))

    def test_integrity_chain(self):
        for path in (self.fq, self.link / "manifest.json", self.shard / "manifest.json",
                     self.report / inputs.MEASUREMENTS, self.shard / inputs.FLANKS):
            with self.subTest(path=path):
                original = path.read_bytes()
                path.write_bytes(original + b" ")
                with self.assertRaises(ValueError):
                    self.read()
                path.write_bytes(original)

    def test_wrong_or_missing_link(self):
        for field in ("run_id", "sample_id", "read_id", "evidence_id", "target_region_id",
                      "target_source", "strand", "measurement_class", "gap_bp"):
            with self.subTest(field=field):
                old = self.links[0][field]
                self.links[0][field] = "wrong"
                self.bind()
                with self.assertRaises(ValueError):
                    self.read()
                self.links[0][field] = old

    def test_duplicate_link(self):
        self.links.append(self.links[0])
        self.bind()
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            self.read()

    def test_bounds(self):
        self.links[0].update(gap_end="11", gap_bp="9")
        self.bind()
        with self.assertRaisesRegex(ValueError, "outside original read"):
            self.read()

    def test_read_orientation(self):
        self.rows[0]["specified_read_unit"] = "CAG"
        self.bind()
        with self.assertRaisesRegex(ValueError, "orientation"):
            self.read()


if __name__ == "__main__":
    unittest.main()
