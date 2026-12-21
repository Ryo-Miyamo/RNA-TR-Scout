"""Strict joins for one rc1 shard. Read IDs alone are not keys."""
import csv
import gzip
import hashlib
import json
import re

BASE = "run_id sample_id read_id".split()
MEAS = ("strand evidence_id gene primary_id disease_motif disease_motif_tx disease_read_unit "
        "disease_n disease_runs extended_n disease_decision disease_count_once attribution "
        "measurement_class disease_reasons supported_observed_n").split()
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


def verify(paths):
    digests = {k: sha(v) for k, v in paths.items()}
    for name, expected in RESOURCES.items():
        require(digests[name] == expected, f"Resource changed: {name}")
    if "qc" not in paths:
        return digests, "UNVERIFIED_ARCHIVE"
    q = json.loads(paths["qc"].read_text(encoding="utf-8"))
    require(q["complete"] is True and q["shards"] == 1, "Need a completed one-shard report")
    require(q["files"]["disease_measurements.tsv.gz"]["sha256"] == digests["measurements"],
            "Measurement file differs from QC.json")
    for k in ("calls", "projection", "alignment"):
        require(q["source"]["inputs"][k] == digests[k], f"{k} differs from QC.json")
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


def validate_measurement(r, c):
    require((r["gene"], r["disease_motif"], r["disease_motif_tx"]) ==
            (c["gene"], c["unit"], c["motif_tx"]), "Gene or motif differs from catalog")
    require(r["strand"] in {"+", "-"}, "Bad alignment strand")
    status = r["disease_decision"]
    supported = status in ("STANDARD_SUPPORT", "SHORT_SUPPORT")
    require((supported or status in ("REVIEW", "UNRESOLVED")) and
            r["disease_count_once"] == str(int(supported)), "Inconsistent disease decision")
    n, unit = r["disease_n"], c["unit"]
    if "N" in unit:
        require(n == r["disease_read_unit"] == "." and not supported, "Degenerate motif with count")
    else:
        expected = unit if r["strand"] == "+" else unit.translate(str.maketrans("ACGT","TGCA"))[::-1]
        require(r["disease_read_unit"] == expected, "Inconsistent read motif")
    require(n == "." or n.isdecimal(), "Invalid count")
    require(not supported or (n.isdecimal() and int(n) >= 2 and n == r["extended_n"]),
            "Invalid supported count")
    att = r["attribution"]
    require(att in ("SUPPORTED_OBSERVED", "TERMINAL_PROVISIONAL", "HELD"), "Unknown attribution")
    require((att == "SUPPORTED_OBSERVED" and supported and r["supported_observed_n"] == n) or
            (att != "SUPPORTED_OBSERVED" and r["supported_observed_n"] == "."), "Attribution conflict")
    spans = []
    if r["disease_runs"] != ".":
        for pair in r["disease_runs"].split(";"):
            require(re.fullmatch(r"[0-9]+-[0-9]+", pair), "Malformed repeat span")
            x, y = map(int, pair.split("-"))
            require(n.isdecimal() and y > x and y - x == int(n) * len(unit), "Repeat span conflict")
            spans.append((x, y))
    require(bool(spans) == (n.isdecimal() and int(n) > 0), "Count without span or span without count")
    require(not supported or len(spans) == 1, "Ambiguous supported positions")
    r["_spans"] = spans


def measures(paths, catalog):
    ms, pairs = {}, set()
    for m in rows(paths["measurements"], MEAS):
        u, t = key(m, "evidence_id"), key(m, "primary_id")
        require(u not in ms and t not in pairs, "Repeated measurement or read-target pair")
        require(m["primary_id"] in catalog, "Unknown primary target")
        validate_measurement(m, catalog[m["primary_id"]])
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
        yield m, p, a
