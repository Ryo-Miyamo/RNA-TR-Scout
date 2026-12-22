"""Public names for the report tables. Internal evidence stays in its original schema."""
from collections import Counter
from contextlib import contextmanager
import csv
import gzip
import io

from ._measure.review20 import FILE, FIELDS
from .finalize import digest, require

SCHEMA = "specified-motif-3"
FILENAMES = {
    "disease_measurements.tsv.gz": "specified_motif_measurements.tsv.gz",
    "disease_trials.tsv.gz": "specified_motif_trials.tsv.gz",
    "disease_panel.tsv": "specified_motif_panel.tsv",
    "supported_repeats.tsv.gz": "qc_pass_repeats.tsv.gz",
}
COLUMNS = {"disease_n": "specified_repeat_count", "in_disease": "in_specified",
           "supported": "qc_pass"}
DECISIONS = {"STANDARD_SUPPORT": "PASS_STANDARD", "SHORT_SUPPORT": "PASS_SHORT",
             "SUPPORTED_CALL": "QC_PASS"}
# Never apply terminology edits to user data, e.g. sample IDs or read IDs.
LABEL_FIELDS = frozenset("""
    decision disease_decision prior_decision metric panel flag_source flag_evidence
    disease_reasons primary_resolved_flags alternate_resolved_flags alternate_flags
    view_reason review_reasons trial_reasons distribution_source resolution specified_basis
""".split())


def field(key):
    if key.startswith("disease_"):
        return COLUMNS.get(key, "specified_" + key[len("disease_"):])
    return COLUMNS.get(key, key)


def label(value):
    if "DISEASE" in value:
        return value.replace("DISEASE", "SPECIFIED")
    if value == "disease":
        return "specified"
    return DECISIONS.get(value, value)


@contextmanager
def _write(path, compressed):
    if not compressed:
        with path.open("x", encoding="utf-8", newline="") as f:
            yield f
        return
    with path.open("xb") as raw, gzip.GzipFile(
            filename="", fileobj=raw, mode="wb", mtime=0, compresslevel=3) as gz, \
            io.TextIOWrapper(gz, encoding="utf-8", newline="") as f:
        yield f


def _convert(path, target, actions, results):
    """Stream one table. Leave unrelated tables byte-for-byte intact."""
    compressed = path.suffix == ".gz"
    tmp = target.with_suffix(target.suffix + ".new")
    with (gzip.open if compressed else open)(path, "rt", encoding="utf-8", newline="") as src:
        reader = csv.reader(src, delimiter="\t")
        header = next(reader)
        names = list(map(field, header))
        require(len(set(names)) == len(names), "Report field collision in " + target.name)
        fields = [i for i, k in enumerate(header) if k in LABEL_FIELDS]
        if not fields and names == header and target == path:
            return
        review = path.name == FILE
        if review:
            require(tuple(header) == FIELDS, "Unexpected review20 schema")
            ia, ir, ic = map(header.index, ("action", "result", "review_count_once"))
        with _write(tmp, compressed) as dest:
            writer = csv.writer(dest, delimiter="\t", lineterminator="\n")
            writer.writerow(names)
            for row in reader:
                require(len(row) == len(header), "Report row width in " + target.name)
                for i in fields:
                    row[i] = label(row[i])
                if review:
                    require(row[ic] == "0", "Review candidates must not count as QC passes")
                    actions[row[ia]] += 1
                    results[row[ir]] += 1
                writer.writerow(row)
    if target != path:
        require(not target.exists(), "Report file name collision")
        path.unlink()
    tmp.replace(target)


def publish(root, stats, review20):
    """Run inside a private staging directory after all original joins and checks."""
    files = {}
    actions, results = Counter(), Counter()
    for name, previous in stats["files"].items():
        path = root / name
        target = root / FILENAMES.get(name, name)
        require(digest(path) == previous["sha256"], "Report changed before naming")
        _convert(path, target, actions, results)
        files[target.name] = dict(bytes=target.stat().st_size, sha256=digest(target))
    require((FILE in files) == review20, "Missing or unexpected 20 bp review table")
    if review20:
        require(sum(actions.values()) == stats["views"]["disease"], "Incomplete review20 join")
        stats["review20"] = dict(actions=dict(actions), results=dict(results), added_to_qc_pass=0)
    for section in ("views", "loci"):
        public = {}
        for key, value in stats[section].items():
            name = "specified" if key == "disease" else field(key)
            name = name.replace("_supported", "_qc_pass")
            require(name not in public, "QC counter name collision")
            public[name] = value
        stats[section] = public
    stats["quality_decisions_changed"] = stats.pop("support_changed")
    stats.update(files=files, report_schema=SCHEMA)
