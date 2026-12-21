from pathlib import Path
import tempfile
import unittest
import linked
from report_cli import UPSTREAM, FULL_ID, validate
from test_links import fixture

class SupportedReportTests(unittest.TestCase):
    def test_versions(self):
        for version,code in UPSTREAM.items():
            q=dict(version=version,source=dict(code=code),complete=True,
                   shards=144,views=dict(reads=5312696))
            self.assertEqual(validate(q,version),version)
            self.assertEqual(validate(dict(q,shards=1)),version)
            for invalid in [dict(q,shards=1),dict(q,complete=False),dict(q,fixture=True),
                            dict(q,version='0.6.0rc5'),dict(q,source=dict(code='a'*64)),
                            dict(q,views=dict(reads=5000))]:
                with self.assertRaises(ValueError):validate(invalid,version)
            with self.assertRaises(ValueError):validate(q,'wrong')
    def test_wrong_enrichment_sample(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'input'
            fixture(root)
            with self.assertRaisesRegex(ValueError,'run/sample'):
                linked.run(root,Path(d)/'out',1,run_sample=FULL_ID)
