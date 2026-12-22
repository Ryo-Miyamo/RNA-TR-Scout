"""Assemble primary-gap structures after the original report has been validated."""
from collections import Counter
import csv
import gzip
import json

from ._measure.repeat_structure import structure as st
from .finalize import _merge_gzip, digest, require, write_json


FILES = {name: name + (".tsv" if name == "read_structure" else ".tsv.gz") for name in st.COLUMNS}


def _check_file(path, expected):
    require(path.is_file() and not path.is_symlink() and digest(path) == expected,
            "Missing or altered structure file " + path.name)


def _summary(paths, dest, primary, expected):
    """Verify all original identities, measurements and decisions while merging."""
    total = 0
    header = st.COLUMNS["read_structure"]
    with gzip.open(primary, "rt", encoding="utf-8", newline="") as src, \
            dest.open("x", encoding="utf-8", newline="") as out:
        existing = csv.reader(src, delimiter="\t")
        names = next(existing)
        indices = [names.index(k) for k in st.inputs.META]
        writer = csv.writer(out, delimiter="\t", lineterminator="\n")
        writer.writerow(header)
        for path in paths:
            with gzip.open(path, "rt", encoding="utf-8", newline="") as f:
                rows = csv.reader(f, delimiter="\t")
                require(next(rows, None) == list(header), "Unexpected structure header")
                for row in rows:
                    original = next(existing, None)
                    require(original is not None and len(row) == len(header) and
                            row[:len(indices)] == [original[i] for i in indices],
                            "Structure does not match specified-motif measurement")
                    writer.writerow(row)
                    total += 1
        require(total == expected and next(existing, None) is None, "Incomplete structure table")


def merge(slots, result, stats):
    root = result / "structure"
    root.mkdir(mode=0o700)
    totals = {k: Counter() for k in ("rows", "models", "intervals")}
    files = {name: [] for name in FILES}
    for slot in slots:
        shard = slot / "measurements"
        manifest = json.loads((shard / "measurement.json").read_bytes())
        info = manifest["result"]["structure"]
        for k in totals:
            totals[k].update(info[k])
        for name in FILES:
            path = shard / st.shard_file(name)
            _check_file(path, manifest["files"][path.name])
            files[name].append(path)
    expected = stats["views"]["specified"]
    require(sum(totals["intervals"].values()) == totals["rows"]["read_structure"] == expected
            and sum(totals["models"].values()) == totals["intervals"]["MEASURED"],
            "Inconsistent primary-gap totals")
    primary = result / st.inputs.MEASUREMENTS
    for name, filename in FILES.items():
        if name == "read_structure":
            _summary(files[name], root / filename, primary, expected)
        else:
            _merge_gzip(files[name], root / filename, totals["rows"][name])
    details = dict(version=st.VERSION, source_sha256=stats["files"][primary.name]["sha256"],
                   orientation="reference_forward", transcript_columns=st.TX,
                   max_paths=st.model.MAX_PATHS,
                   sha256={name: digest(root / name) for name in FILES.values()}, complete=True,
                   **{k: dict(v) for k, v in totals.items()})
    write_json(root / "QC.json", details)
    stats["structure"] = dict(qc_sha256=digest(root / "QC.json"),
                              intervals=details["intervals"], models=details["models"], rows=details["rows"])


def verify(target, stats):
    root = target / "structure"
    require(root.is_dir() and not root.is_symlink() and "structure" in stats,
            "Missing structure directory or manifest")
    info = stats["structure"]
    _check_file(root / "QC.json", info["qc_sha256"])
    details = json.loads((root / "QC.json").read_bytes())
    require(details["complete"] and details["version"] == st.VERSION
            and details["source_sha256"] == stats["files"][st.inputs.MEASUREMENTS]["sha256"]
            and details["rows"]["read_structure"] == stats["views"]["specified"]
            and all(details[k] == info[k] for k in ("rows", "intervals", "models"))
            and set(details["sha256"]) == set(FILES.values()), "Incomplete structure report")
    for filename in FILES.values():
        _check_file(root / filename, details["sha256"][filename])
