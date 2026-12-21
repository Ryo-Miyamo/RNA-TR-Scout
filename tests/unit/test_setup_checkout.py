"""Release checks for editable installations, with no environment manager or network."""
import json
from pathlib import Path
import runpy
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from rnatr_scout import __version__
from rnatr_scout.cli import build_parser


ROOT = Path(__file__).resolve().parents[2]
SETUP = runpy.run_path(str(ROOT / "scripts/rnatr_setup_source_checkout_v0.1.1.py"))
VERIFY = SETUP["verify_package"]
ERROR = SETUP["SetupError"]


class CheckoutSetupTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.prefix = Path(tmp.name)
        (self.prefix / "bin").mkdir()
        (self.prefix / "bin/rnatr-scout").touch()
        self.info = dict(name="rna-tr-scout", expected=__version__,
                         module=__version__, distribution=__version__,
                         path=str(ROOT / "src/rnatr_scout/__init__.py"))

    def verify(self, version=__version__, **changes):
        calls = [
            subprocess.CompletedProcess([], 0, stdout=json.dumps({**self.info, **changes})),
            subprocess.CompletedProcess([], 0, stdout=version+"\n"),
        ]
        with patch.dict(VERIFY.__globals__, run_in_env=unittest.mock.Mock(side_effect=calls)):
            return VERIFY("conda", self.prefix, ROOT)

    def test_accept_matching_version(self):
        self.assertEqual(self.verify()["version"], __version__)

    def test_reject_stale_components(self):
        for key in ("version", "module", "distribution", "expected"):
            with self.subTest(key=key), self.assertRaisesRegex(ERROR, "version drift"):
                self.verify(**{key: "0.0.0"})

    def test_reject_wrong_checkout_and_invalid_metadata(self):
        with self.assertRaisesRegex(ERROR, "checkout bound"):
            self.verify(path=str(self.prefix/"rnatr_scout/__init__.py"))
        for change in (dict(name="other"), dict(expected=""), dict(expected=None)):
            with self.subTest(change=change), self.assertRaisesRegex(ERROR, "project metadata"):
                self.verify(**change)

    def test_script_must_be_in_requested_environment(self):
        (self.prefix/"bin/rnatr-scout").unlink()
        with self.assertRaisesRegex(ERROR, "missing/invalid"):
            self.verify()

    def test_editable_refreshes_stale_metadata(self):
        install = SETUP["editable_install_state"]
        check = unittest.mock.Mock(side_effect=[ERROR("stale"), self.info])
        runner = unittest.mock.Mock(return_value=subprocess.CompletedProcess([], 0))
        with patch.dict(install.__globals__, verify_package=check, run_in_env=runner):
            self.assertEqual(install("conda", self.prefix, ROOT), "PASS_INSTALLED_EDITABLE")
            self.assertEqual(check.call_count, 2)
            self.assertIn("--editable", runner.call_args.args[2])

    def test_release_metadata_and_examples(self):
        self.assertIn(f'version = "{__version__}"', (ROOT/"pyproject.toml").read_text().splitlines())
        readme = (ROOT / "README.md").read_text().replace("\\\n", " ")
        examples = [line.split()[1:] for line in readme.splitlines() if line.startswith("rnatr-scout run ")]
        self.assertGreaterEqual(len(examples), 2)
        for args in examples[:2]:
            parsed = build_parser().parse_args(args)
            self.assertTrue(parsed.with_report)
            self.assertEqual(parsed.output_mode, "compact")
