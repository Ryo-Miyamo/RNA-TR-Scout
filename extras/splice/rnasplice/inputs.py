"""Strict joins for one rc1 shard. Read IDs alone are not keys."""
import csv
import gzip
import hashlib
import json
import re

BASE = "run_id sample_id read_id".split()
LEGACY = "disease_measurements.tsv.gz"
SPECIFIED = "specified_motif_measurements.tsv.gz"
CLASS_SCHEMA = "specified-motif-2"
COUNT_SCHEMA = "specified-motif-3"
ONE_SIDED_REPORTS = ("0.6.1.dev5", "0.6.1.dev6", "0.6.1.dev7", "0.6.1.dev8", "0.6.1.dev9", "0.6.1.dev10")
SCHEMAS = {"0.6.1.dev3": CLASS_SCHEMA, "0.6.1.dev4": COUNT_SCHEMA,
           **dict.fromkeys(ONE_SIDED_REPORTS, COUNT_SCHEMA)}
CLASS_FIELDS = ("specified_class specified_basis sizing_status run_check closed_n geometry "
                "placement terminal_side").split()
COUNT_FIELDS = ("count_status accepted_count accepted_runs accepted_count_once "
                "consensus_status consensus_check").split()
MEAS = ("strand evidence_id gene primary_id specified_motif specified_motif_tx specified_read_unit "
        "specified_repeat_count specified_runs extended_n specified_decision specified_count_once attribution "
        "measurement_class specified_reasons supported_observed_n").split()
# Older reports retain the original names in their measurement table.
LEGACY_FIELDS = {key: ("disease_n" if key == "specified_repeat_count" else
                       key.replace("specified_", "disease_"))
                 for key in MEAS if key.startswith("specified_")}
LEGACY_DECISIONS = {"STANDARD_SUPPORT": "PASS_STANDARD", "SHORT_SUPPORT": "PASS_SHORT",
                    "REVIEW": "REVIEW", "UNRESOLVED": "UNRESOLVED"}
CALL = "strand evidence_id projection_id target_source target_region_id best_mapq".split()
PROJ = ("strand projection_id target_source target_region_id target_chrom target_start target_end "
        "best_alignment_id best_alignment_class best_mapq read_length_bp").split()
ALN = ("strand alignment_id alignment_class chrom ref_start ref_end mapq sam_flag cigar "
       "sa_tag_present is_chimeric_candidate qc_status").split()
RESOURCES = {
    "catalog80.tsv": "85d269c8bac35e6c78f3873f8f0c7d20456876881b99889cebccc3870c4b758d",
    "gencode50.panel.gtf.gz": "37d51c87a8ad372205a7b51affc0747eafc411260f58e34b498d755f2d8507a4",
}


def require(ok, why):
    if not ok:
        raise ValueError(why)


def sha(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def stamp(paths):
    return [(s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns, s.st_ctime_ns)
            for s in (p.stat() for p in paths.values())]


def measurement_name(files):
    names = [name for name in (SPECIFIED, LEGACY) if name in files]
    require(len(names) == 1, "Expected one panel measurement table in QC.json")
    return names[0]


def class_schema(q):
    """New reports cannot silently fall back to an older eligibility rule."""
    version = q.get("version")
    schema = q.get("report_schema")
    if version in SCHEMAS or schema in SCHEMAS.values():
        require(version in SCHEMAS and schema == SCHEMAS[version] and
                measurement_name(q.get("files", {})) == SPECIFIED, "Incompatible specified-motif schema")
        return schema
    return None


def verify(paths):
    digests = {k: sha(v) for k, v in paths.items()}
    for name, expected in RESOURCES.items():
        require(digests[name] == expected, f"Resource changed: {name}")
    if "qc" not in paths:
        return digests, "UNVERIFIED_ARCHIVE"
    q = json.loads(paths["qc"].read_text(encoding="utf-8"))
    require(q["complete"] is True and q["shards"] == 1, "Need a completed one-shard report")
    name = measurement_name(q["files"])
    require(paths["measurements"].name == name and
            q["files"][name]["sha256"] == digests["measurements"],
            "Measurement file differs from QC.json")
    inputs = q["source"]["inputs"]
    if isinstance(inputs, list):
        require(len(inputs) == 1, "Expected one set of source fingerprints")
        inputs = inputs[0]
    for k in ("calls", "projection", "alignment"):
        require(inputs[k] == digests[k], f"{k} differs from QC.json")
    return digests, ("SYNTHETIC" if q.get("demo") else "MATCHED_QC")


def rows(path, required, select=None):
    with (gzip.open if path.suffix == ".gz" else open)(path, "rt", newline="", encoding="utf-8-sig") as f:
        reader = csv.reader(f, delimiter="\t", strict=True)
        header = next(reader, [])
        missing = set(BASE + required) - set(header)
        require(not missing and len(header) == len(set(header)),
                f"{path.name}: duplicate or missing fields {sorted(missing)}")
        if select:
            idx, ids = header.index(select[0]), select[1]
        for n, values in enumerate(reader, 2):
            require(len(values) == len(header), f"{path.name}: malformed row {n}")
            if not select or values[idx] in ids:
                yield dict(zip(header, values))


def key(r, field):
    k = tuple(r[a] for a in BASE + [field])
    require(all(v not in {"", "."} for v in k), f"Missing identity for {field}")
    return k


def subset(path, required, field, wanted):
    found = {}
    ids = {k[-1] for k in wanted}
    for r in rows(path, required, (field, ids)):
        k = key(r, field)
        if k in wanted:
            require(k not in found, f"Ambiguous join on {field}")
            found[k] = r
    require(len(found) == len(wanted), f"{path.name}: missing {len(wanted)-len(found)} links on {field}")
    return found


def _spans(runs, n, unit):
    spans = []
    if runs != ".":
        for pair in runs.split(";"):
            require(re.fullmatch(r"[0-9]+-[0-9]+", pair), "Malformed repeat span")
            x, y = map(int, pair.split("-"))
            require(n.isdecimal() and y > x and y - x == int(n) * len(unit), "Repeat span conflict")
            spans.append((x, y))
    require(bool(spans) == (n.isdecimal() and int(n) > 0), "Count without span or span without count")
    return spans


def _sizing_allowed(r, version):
    """Dev5 through dev10 can verify a run inside a tract initially censored on one side."""
    if r["sizing_status"] in ("EXACT_SPAN", "CONTEXT_LIMITED_LOWER_BOUND"):
        return True
    return (version in ONE_SIDED_REPORTS and r["measurement_class"] == "LOWER_BOUND"
            and r["sizing_status"] in ("LOWER_BOUND_LEFT_CENSORED", "LOWER_BOUND_RIGHT_CENSORED")
            and r.get("accepted_count_once") == "1" and r.get("count_status") in ("POINT", "COUNT_ONLY"))


def _accepted(r, unit, primary, version):
    """Keep the original interval decision separate from an accepted run."""
    require(all(k in r for k in CLASS_FIELDS + COUNT_FIELDS), "Incomplete accepted count evidence")
    status, n, runs = r["count_status"], r["accepted_count"], r["accepted_runs"]
    if status == "COUNT_ONLY" and version == "0.6.1.dev10" and r["consensus_status"] == "TIED_MAXIMA":
        reasons = set(r["specified_reasons"].split("|"))
        require(r["accepted_count_once"] == "1" and n.isdecimal() and int(n) >= 2 and "N" not in unit
                and r["consensus_check"] == "CLEAR" and r["terminal_side"] == "NONE"
                and _sizing_allowed(r, version) and r["specified_class"] == "HELD"
                and r["specified_decision"] == "REVIEW" and r["specified_count_once"] == "0"
                and r["attribution"] == "HELD" and r["run_check"] == "MULTIPLE_POSITIONS"
                and r["specified_repeat_count"] == n == r["extended_n"]
                and r["specified_runs"] == runs and len(primary) > 1
                and all(y < x for (_, y), (x, _) in zip(primary, primary[1:]))
                and "TIED" in reasons and reasons <= {"TIED", "POSITION", "PHASE_REVIEW_CHANGED",
                                                      "SPECIFIED_PHASE_REVIEW_CHANGED"},
                "Unverified tied count")
        return primary
    if status == "COUNT_ONLY":
        require(r["accepted_count_once"] == "1" and n.isdecimal() and int(n) >= 2 and "N" not in unit
                and (r["consensus_status"] == "CONSENSUS20"
                     or (version == "0.6.1.dev10" and r["consensus_status"] == "LEFT_EDGE_1BP"
                         and int(n) >= 3 and ";" not in runs))
                and r["consensus_check"] == "CLEAR"
                and r["terminal_side"] == "NONE"
                and _sizing_allowed(r, version)
                and r["specified_class"] == r["specified_decision"] == "UNRESOLVED"
                and r["specified_count_once"] == "0" and r["attribution"] == "HELD"
                and r["specified_repeat_count"] == r["specified_runs"] == "."
                and r.get("gap_start", ".") == r.get("gap_end", ".") == ".",
                "Unverified count-only consensus")
        return _spans(runs, n, unit)
    require(status == r["specified_class"], "Inconsistent accepted class")
    if status == "POINT":
        require(r["accepted_count_once"] == "1" and n == r["specified_repeat_count"]
                and runs == r["specified_runs"], "Inconsistent accepted point")
    else:
        require(r["accepted_count_once"] == "0" and n == runs == ".", "Held count was accepted")
    return primary


def validate_measurement(r, c, version=None):
    require((r["gene"], r["specified_motif"], r["specified_motif_tx"]) ==
            (c["gene"], c["unit"], c["motif_tx"]), "Gene or motif differs from catalog")
    require(r["strand"] in {"+", "-"}, "Bad alignment strand")
    status = r["specified_decision"]
    supported = status in ("PASS_STANDARD", "PASS_SHORT")
    require((supported or status in ("REVIEW", "UNRESOLVED")) and
            r["specified_count_once"] == str(int(supported)), "Inconsistent repeat QC decision")
    n, unit = r["specified_repeat_count"], c["unit"]
    if "N" in unit:
        require(n == r["specified_read_unit"] == "." and not supported, "Degenerate motif with count")
    else:
        expected = unit if r["strand"] == "+" else unit.translate(str.maketrans("ACGT","TGCA"))[::-1]
        require(r["specified_read_unit"] == expected, "Inconsistent read motif")
    require(n == "." or n.isdecimal(), "Invalid count")
    require(not supported or (n.isdecimal() and int(n) >= 2 and n == r["extended_n"]),
            "Invalid repeat count for a QC pass")
    att = r["attribution"]
    require(att in ("SUPPORTED_OBSERVED", "TERMINAL_PROVISIONAL", "HELD"), "Unknown attribution")
    require((att == "SUPPORTED_OBSERVED" and supported and r["supported_observed_n"] == n) or
            (att != "SUPPORTED_OBSERVED" and r["supported_observed_n"] == "."), "Attribution conflict")
    if "specified_class" in r or "specified_basis" in r:
        require(all(k in r for k in CLASS_FIELDS), "Incomplete specified class evidence")
        require(r["specified_class"] in ("POINT", "HELD", "UNRESOLVED"), "Unknown specified class")
        if r["specified_class"] == "POINT":
            require(supported and r["specified_count_once"] == "1" and att == "SUPPORTED_OBSERVED"
                    and r["supported_observed_n"] == r["closed_n"] == n
                    and r["run_check"] == "BOTH_ENDS_SEEN"
                    and r["geometry"] == r["placement"] == "CLEAR" and r["terminal_side"] == "NONE"
                    and _sizing_allowed(r, version),
                    "Unverified specified POINT")
    spans = _spans(r["specified_runs"], n, unit)
    require(not supported or len(spans) == 1, "Ambiguous positions for a QC pass")
    r["_spans"] = _accepted(r, unit, spans, version) if any(k in r for k in COUNT_FIELDS) else spans


def measures(paths, catalog, report=None):
    ms, pairs = {}, set()
    path = paths["measurements"]
    legacy = path.name != SPECIFIED
    fields = [LEGACY_FIELDS.get(k,k) for k in MEAS] if legacy else MEAS
    if report is None and "qc" in paths:
        report = json.loads(paths["qc"].read_bytes())
    schema = class_schema(report) if report is not None else None
    version = report.get("version") if report is not None else None
    if schema:
        fields = fields + CLASS_FIELDS
    if schema == COUNT_SCHEMA:
        fields = fields + COUNT_FIELDS
    for m in rows(path, fields):
        if legacy or (report is not None and schema != COUNT_SCHEMA):
            require(not any(k in m for k in COUNT_FIELDS), "Mixed accepted count schemas")
        if legacy:
            require("specified_class" not in m and "specified_basis" not in m, "Mixed measurement schemas")
            for name, old in LEGACY_FIELDS.items():
                require(name not in m, "Mixed measurement schemas")
                m[name] = m.pop(old)
            require(m["specified_decision"] in LEGACY_DECISIONS, "Unknown legacy repeat decision")
            m["specified_decision"] = LEGACY_DECISIONS[m["specified_decision"]]
            m["specified_reasons"] = m["specified_reasons"].replace("DISEASE", "SPECIFIED")
        else:
            require(not any(k in m for k in LEGACY_FIELDS.values()), "Mixed measurement schemas")
        u, t = key(m, "evidence_id"), key(m, "primary_id")
        require(u not in ms and t not in pairs, "Repeated measurement or read-target pair")
        require(m["primary_id"] in catalog, "Unknown primary target")
        validate_measurement(m, catalog[m["primary_id"]], version)
        ms[u] = m
        pairs.add(t)
    require(len({k[:2] for k in ms}) <= 1, "Multiple runs/samples in one measurement file")
    return ms


def joined(paths, catalog):
    ms = measures(paths,catalog)
    if not ms:
        return
    calls = subset(paths["calls"], CALL, "evidence_id", set(ms))
    projections = subset(paths["projection"], PROJ, "projection_id",
                         {key(c, "projection_id") for c in calls.values()})
    alignments = subset(paths["alignment"], ALN, "alignment_id",
                        {key(p, "best_alignment_id") for p in projections.values()})
    yield from combine(ms,calls,projections,alignments,catalog)


def combine(ms,calls,projections,alignments,catalog):
    for k, m in ms.items():
        c = calls[k]
        p = projections[key(c, "projection_id")]
        a = alignments[key(p, "best_alignment_id")]
        cat = catalog[m["primary_id"]]
        require(c["target_source"] == p["target_source"] == "STRchive" and
                c["target_region_id"] == p["target_region_id"] == m["primary_id"], "Target ID mismatch")
        require(p["target_chrom"] == a["chrom"] == cat["chrom"] and
                (p["target_start"], p["target_end"]) == (cat["start0"], cat["end0"]),
                "Wrong reference or target coordinates")
        require(c["strand"] == m["strand"] == p["strand"] == a["strand"] and
                c["best_mapq"] == p["best_mapq"] == a["mapq"] and
                p["best_alignment_class"] == a["alignment_class"], "Alignment metadata conflict")
        length = int(p["read_length_bp"])
        require(all(y <= length for _, y in m["_spans"]), "Repeat outside read")
        if m.get("count_status") == "COUNT_ONLY" and m.get("consensus_status") == "TIED_MAXIMA":
            left, right = c.get("gap_start", "."), c.get("gap_end", ".")
            require(left.isdecimal() and right.isdecimal() and int(right) <= length
                    and all(int(left) <= x < y <= int(right) for x, y in m["_spans"]),
                    "Tied count outside the measured interval")
        elif m.get("count_status") == "COUNT_ONLY":
            require(c.get("gap_start", ".") == c.get("gap_end", ".") == ".",
                    "Consensus conflicts with primary interval")
        yield m, p, a
