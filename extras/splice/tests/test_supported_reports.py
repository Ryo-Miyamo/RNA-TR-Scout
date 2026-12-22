from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import linked
from report_cli import UPSTREAM, FULL_ID, current_source, validate
from rnasplice.inputs import LEGACY, SPECIFIED
from test_links import fixture

class SupportedReportTests(unittest.TestCase):
    @patch('report_cli.current_source', return_value=('0.6.1.dev2', 'b' * 64))
    def test_archived_specified_report_requires_original_code_and_table(self, _source):
        code='11720940af940635583fa8d34d5f96979e6773b1c615b4f2ae6405edf49a9898'
        q=dict(version='0.6.1.dev1',source=dict(code=code),complete=True,files={SPECIFIED:{}})
        self.assertEqual(validate(q),'0.6.1.dev1')
        current=dict(q,version='0.6.1.dev2',source=dict(code='b' * 64))
        self.assertEqual(validate(current),'0.6.1.dev2')
        for invalid in (dict(q,source=current['source']),dict(q,version=current['version']),
                        dict(q,files={LEGACY:{}}),dict(q,files={LEGACY:{},SPECIFIED:{}}),
                        dict(q,version='0.6.0',source=dict(code=UPSTREAM['0.6.0'])),
                        dict(q,demo=True),dict(q,complete=False),dict(q,fixture=True)):
            with self.assertRaises(ValueError):
                validate(invalid)

    def test_current_report_requires_local_version_and_fingerprint(self):
        version,code=current_source()
        q=dict(version=version,source=dict(code=code),complete=True,files={SPECIFIED:{}})
        if version == '0.6.1.dev3':
            q['report_schema']='specified-motif-2'
        if version in ('0.6.1.dev4','0.6.1.dev5','0.6.1.dev6','0.6.1.dev7','0.6.1.dev8','0.6.1.dev9','0.6.1.dev10'):
            q['report_schema']='specified-motif-3'
        self.assertEqual(validate(q),version)
        for invalid in (dict(q,version='unknown'),dict(q,source=dict(code='wrong')),
                        dict(q,fixture=True),dict(q,complete=False)):
            with self.assertRaises(ValueError):
                validate(invalid)

    @patch('report_cli.current_source', return_value=('0.6.1.dev3', 'c' * 64))
    def test_dev3_requires_schema_and_matching_code(self, _source):
        q=dict(version='0.6.1.dev3', source=dict(code='c' * 64), complete=True,
               report_schema='specified-motif-2', files={SPECIFIED:{}})
        old=dict(q, version='0.6.1.dev2', report_schema='specified-motif-1',
                 source=dict(code='e891cd3ac95f2c8bde9cfe06412941e24f9f16f78a2549c6b869ed89a0d8432d'))
        self.assertEqual(validate(q), q['version'])
        self.assertEqual(validate(old), old['version'])
        for invalid in (dict(q, report_schema=None), dict(q, report_schema='specified-motif-1'),
                        dict(q, source=old['source']), dict(old, source=q['source']),
                        dict(old, report_schema=q['report_schema']), dict(q, files={LEGACY:{}})):
            with self.assertRaises(ValueError):
                validate(invalid)

    @patch('report_cli.current_source', return_value=('0.6.1.dev4', 'd' * 64))
    def test_dev4_requires_schema_and_retains_dev3_fingerprint(self, _source):
        q=dict(version='0.6.1.dev4', source=dict(code='d' * 64), complete=True,
               report_schema='specified-motif-3', files={SPECIFIED:{}})
        old=dict(q, version='0.6.1.dev3', report_schema='specified-motif-2',
                 source=dict(code='ab48fcc8085490751d5999d8bce356d065e396b1326e81cf7f0cc7f61ee81853'))
        self.assertEqual(validate(q), q['version'])
        self.assertEqual(validate(old), old['version'])
        for invalid in (dict(q, report_schema=None), dict(q, report_schema=old['report_schema']),
                        dict(q, source=old['source']), dict(old, source=q['source']),
                        dict(old, report_schema=q['report_schema']), dict(q, files={LEGACY:{}})):
            with self.assertRaises(ValueError):
                validate(invalid)

    @patch('report_cli.current_source', return_value=('0.6.1.dev5', 'e' * 64))
    def test_dev5_shares_dev4_schema_only(self, _source):
        q=dict(version='0.6.1.dev5',source=dict(code='e' * 64),complete=True,
               report_schema='specified-motif-3',files={SPECIFIED:{}})
        old=dict(q,version='0.6.1.dev4',
                 source=dict(code='b59953781594f3947d9b4a6bbd369eb6a5fb6e03a4fb02a271b0757c6d912409'))
        self.assertEqual(validate(q),q['version'])
        self.assertEqual(validate(old),old['version'])
        for invalid in (dict(q,report_schema=None),dict(q,report_schema='specified-motif-2'),
                        dict(q,source=old['source']),dict(old,source=q['source']),dict(q,files={LEGACY:{}})):
            with self.assertRaises(ValueError):
                validate(invalid)

    @patch('report_cli.current_source', return_value=('0.6.1.dev9', 'a' * 64))
    def test_dev9_preserves_dev5_through_dev8_archive_identities(self, _source):
        current=dict(version='0.6.1.dev9',source=dict(code='a' * 64),complete=True,
                     report_schema='specified-motif-3',files={SPECIFIED:{}})
        dev5=dict(current,version='0.6.1.dev5',
                  source=dict(code='96a97023468c91dada12374af3688340333b37328b87628fdf55804611f6fa80'))
        dev6=dict(current,version='0.6.1.dev6',
                  source=dict(code='54f318c812ff7867c981270af3e19da342166555c70102b0c30e1aec3643dd99'))
        dev7=dict(current,version='0.6.1.dev7',
                  source=dict(code='53882b67d7e5203354ec3357a1dd00431d46b6ae664746ece18090452f9c81d5'))
        dev8=dict(current,version='0.6.1.dev8',
                  source=dict(code='5a43e37951d46ca404e44192fcf2d811391358d344a930cfbda5953b7b33214b'))
        reports=(current,dev5,dev6,dev7,dev8)
        for report in reports:
            self.assertEqual(validate(report),report['version'])
            for other in reports:
                if other is not report:
                    with self.assertRaises(ValueError):
                        validate(dict(report,source=other['source']))
            for invalid in (dict(report,report_schema=None),dict(report,report_schema='specified-motif-2'),
                            dict(report,files={LEGACY:{}})):
                with self.assertRaises(ValueError):
                    validate(invalid)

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
