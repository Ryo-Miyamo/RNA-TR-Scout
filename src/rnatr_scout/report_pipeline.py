"""Opt-in post-caller workflow for one verified sharded core run, or explicit inputs."""
from __future__ import annotations

import csv
import fcntl
import gzip
import hashlib
import json
import os
from pathlib import Path
import shutil
import sqlite3
import tempfile
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing, contextmanager
from dataclasses import dataclass

from . import __version__, exact_screen, multisource, retention, structure_report, interval_report
from ._measure import adapter, review20 as review, transcripts
from .report_names import publish, SCHEMA
from .finalize import assemble, digest, require, write_json


@dataclass(frozen=True)
class Inputs:
    fastq: Path
    calls: Path
    projection: Path
    alignment: Path

    def paths(self):
        return (self.fastq, self.calls, self.projection, self.alignment)


def _read(path):
    return json.loads(path.read_bytes())


def _fingerprint(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, allow_nan=False).encode()).hexdigest()


def _code():
    root = Path(__file__).parent
    return _fingerprint({p.relative_to(root).as_posix(): digest(p) for p in root.rglob("*")
                         if p.is_file() and p.suffix in (".py", ".tsv")})


def _expected_hash(path, sha):
    require(path.is_file() and not path.is_symlink() and digest(path) == sha,
            "Missing or changed core artifact: " + path.name)


def core_inputs(folder):
    """Resolve only recorded successful attempts. Never concatenate candidate tables across runs."""
    folder = Path(folder).expanduser().resolve()
    work = folder / "work/core"
    state = work / "state"
    run, final = _read(state / "run.json"), _read(state / "final.json")
    _expected_hash(folder / "final/core_result_manifest.json", final["core_result_manifest_sha256"])
    _expected_hash(work / "partitions/partition_manifest.tsv", run["partition_manifest_sha256"])
    n, run_id = run["shards"], run["run_id"]
    require(type(n) is int and 0 < n <= 512 and run_id and Path(run_id).name == run_id
            and run_id not in (".",".."), "Invalid core identity or shard count")
    result = []
    for i in range(n):
        key = f"shard_{i:03d}"
        j = _read(state / (key + ".json"))
        require(j["shard"] == key and j["status"] == "COMPLETE" and j["validator_status"] == "PASS"
                and type(j["attempt"]) is int and j["attempt"] > 0, "Incomplete core shard")
        attempt = work / "units" / key / f"attempt_{j['attempt']:03d}"
        data = attempt / "work/project/results"
        table = attempt / "result/general_repeat_calls.tsv"
        fq = work / "partitions" / key / "source_reads.fastq.gz"
        _expected_hash(attempt / "result/core_result_manifest.json", j["core_result_manifest_sha256"])
        _expected_hash(fq, j["input_fastq_sha256"])
        calls, = [c for c in j["tables"] if c["table"] == "general_repeat_calls"]
        _expected_hash(table, calls["sha256"])
        with table.open(encoding="utf8", newline="") as f:
            row = next(csv.DictReader(f, delimiter="\t"), None)
            require(row and row["run_id"] == run_id and row["sample_id"] == run["sample_id"],
                    "Empty or mismatched core calls")
        result.append(Inputs(fq, table, data / "11_projection" / run_id / "v0.3.3" / retention.PROJECTION,
                             data / "11_assignment" / run_id / retention.ALIGNMENT))
    return result


def _unique_reads(inputs, scratch):
    """Check actual identifiers across partitions before adding locus counts."""
    with closing(sqlite3.connect(scratch)) as db:
        db.execute("PRAGMA temp_store=MEMORY")
        db.execute("PRAGMA cache_size=-131072")
        db.execute("CREATE TABLE seen (rid BLOB PRIMARY KEY) WITHOUT ROWID")
        sizes = []
        for item in inputs:
            n = 0
            with (gzip.open if item.fastq.suffix.lower() == ".gz" else open)(item.fastq, "rb") as f:
                for line in f:
                    ids = line[1:].split(None, 1)
                    require(line.startswith(b"@") and ids, "Invalid FASTQ identifier")
                    seq = f.readline().rstrip(b"\r\n")
                    require(seq and f.readline().startswith(b"+") and
                            len(seq) == len(f.readline().rstrip(b"\r\n")), "Invalid FASTQ record")
                    try:
                        db.execute("INSERT INTO seen VALUES (?)", (ids[0],))
                    except sqlite3.IntegrityError:
                        raise ValueError("Duplicate read ID within or across input shards") from None
                    n += 1
            require(n, "Empty FASTQ shard")
            sizes.append(n)
            db.commit()
    return sizes


def _hashes(root):
    result = {}
    for path in root.rglob("*"):
        require(not path.is_symlink(), "Unexpected symlink in report checkpoint")
        if path.is_file() and path != root / "checkpoint.json":
            result[path.relative_to(root).as_posix()] = digest(path)
    return result


def _slot(index, inputs, reference, slot, workers, binding, nreads, review20=False, tx_index=None):
    if slot.exists():
        require(slot.is_dir() and not slot.is_symlink(), "Invalid saved shard")
        saved = _read(slot / "checkpoint.json")
        require(saved["binding"] == binding and saved["files"] == _hashes(slot),
                "Saved reporting shard changed. Use a new directory.")
        return True
    with tempfile.TemporaryDirectory(dir=slot.parent) as temp:
        part = Path(temp) / "completed"
        part.mkdir()
        shard = part / "measurements"
        paths = inputs.paths()
        opts = {"tx_index": str(tx_index)} if tx_index else {}
        info = adapter.build(*paths, *reference, shard, jobs=workers, review20=review20, **opts)
        raw, _ = exact_screen.direct(inputs.fastq, shard)
        require(raw["reads"] == info["result"]["measurement"]["reads"] == nreads,
                "FASTQ and measurement read counts disagree")
        multisource.build(shard, *paths, part / "multi.tsv.gz", index=index)
        retention.retain(shard, inputs.projection, inputs.alignment, part / "read_links", index=index)
        write_json(part / "checkpoint.json", dict(binding=binding, files=_hashes(part)))
        part.rename(slot)
    return False


def _merge(slots, stage, provenance, jobs, mode, log, review20=False):
    from .combine_measurements import combine
    root = stage / "work"
    split = root / "split"
    (root / "shards").mkdir(parents=True)
    split.mkdir()
    for slot in slots:
        (root / "shards" / slot.name).symlink_to(slot / "measurements", target_is_directory=True)
        (split / (slot.name + ".tsv.gz")).symlink_to(slot / "multi.tsv.gz")
    full = root / "full"
    raw = root / "raw_repeats_LOCAL_ONLY.tsv.gz"
    log("Reconciling post-caller measurements across shards")
    expected = combine([s / "measurements" for s in slots], full, raw)
    extra = {k + ".tsv.gz": full / (k + "_LOCAL_ONLY.tsv.gz") for k in
             ("disease_trials", "support_changes", "general_ends", "general_rescue",
              "candidate_check", "changed_ends")}
    result = stage / "report"
    stats = assemble(root, raw, split, result, jobs, expected=expected,
                     provenance=provenance, progress=log, extra_files=extra)
    if review20:
        from .finalize import _merge_gzip
        files = []
        for slot in slots:
            shard = slot / "measurements"
            manifest = _read(shard / "measurement.json")
            path = shard / review.FILE
            _expected_hash(path, manifest["files"][review.FILE])
            files.append(path)
        output = result / review.FILE
        _merge_gzip(files, output, stats["views"]["disease"])
        stats["files"][review.FILE] = dict(bytes=output.stat().st_size, sha256=digest(output))
    publish(result, stats, review20)
    log("Checking repeat structures against primary flank intervals")
    structure_report.merge(slots, result, stats)
    interval_report.merge(slots, result, stats)
    manifests, full_manifests = {}, {}
    for slot in slots:
        # Only link within our checkpoint, never to the caller's raw files.
        links = result / "read_links" / slot.name
        shutil.copytree(slot / "read_links", links, copy_function=os.link)
        meta = retention.verify(links)
        require(meta["index"] == int(slot.name.split("_")[1]), "Retention shard order mismatch")
        manifests[slot.name] = digest(links / "manifest.json")
        if mode == "full":
            dest = result / "measurements" / slot.name
            shutil.copytree(slot / "measurements", dest, copy_function=os.link)
            meta = _read(slot / "checkpoint.json")
            hashes = {k.split("/", 1)[1]: v for k, v in meta["files"].items()
                      if k.startswith("measurements/")}
            write_json(dest / "checkpoint.json", dict(binding=meta["binding"], files=hashes))
            full_manifests[slot.name] = digest(dest / "checkpoint.json")
    manifest = result / "read_links/manifest.json"
    write_json(manifest, dict(schema=retention.SCHEMA, joins=retention.JOINS, shards=manifests))
    stats.update(output_mode=mode, read_links_sha256=digest(manifest), full_manifests=full_manifests)
    write_json(stage / "QC.json", stats)
    (stage / "QC.json").replace(result / "QC.json")
    return result, stats


def _discard_own_checkpoints(slots, checkpoint):
    # Delete only our known generated files; leave any unrecognized content intact.
    try:
        for s in slots:
            meta = _read(s / "checkpoint.json")
            if _hashes(s) != meta["files"]:
                return
            for k in meta["files"]:
                (s / k).unlink()
            (s / "checkpoint.json").unlink()
            (s / "measurements").rmdir()
            (s / "read_links").rmdir()
            s.rmdir()
        (checkpoint / "plan.json").unlink()
        checkpoint.rmdir()
    except OSError:
        return


@contextmanager
def _lock(folder):
    fd = os.open(folder, os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield
    finally:
        os.close(fd)


def _annotation(fasta, requested):
    """Use only authenticated local standard annotation unless explicitly supplied."""
    if requested is not None:
        path = Path(requested).expanduser().absolute()
        require(path.is_file(), "Transcript annotation file is missing")
        return path, dict(source="EXPLICIT", format=transcripts.format_of(path), sha256=digest(path))
    for path, expected in transcripts.standard_files(fasta):
        if path.is_file() and digest(path) == expected:
            return path, dict(source="GENCODE_V50", format=transcripts.format_of(path), sha256=expected)
    return None, dict(source="PANEL_ONLY")


def _plan(paths, jobs, mode, count, review20=False, annotation=None):
    with ThreadPoolExecutor(max_workers=min(4, jobs)) as pool:
        content = list(pool.map(digest, paths))
    if annotation and annotation["source"] == "GENCODE_V50" and content[-2] != transcripts.FASTA_SHA:
        annotation = dict(source="PANEL_ONLY")
    return dict(version=__version__, code=_code(), shards=count, hashes=content, mode=mode,
                transcript_annotation=annotation,
                report_schema=SCHEMA, review20=review20)


def _complete(target, plan):
    """Revalidate existing results without editing them or rerunning measurements."""
    qc = _read(target / "QC.json")
    stamp = _fingerprint(plan)
    require(qc["complete"] and qc["source"]["plan_sha256"] == stamp
            and qc["shards"] == plan["shards"] and qc["output_mode"] == plan["mode"],
            "Existing report uses different inputs, software or settings")
    require(qc["source"].get("transcript_annotation") == plan["transcript_annotation"],
            "Transcript annotation metadata mismatch")
    require(qc.get("report_schema") == SCHEMA and
            len(qc["files"]) == 17 + int(plan["review20"]) and
            "repeat_measurements.tsv.gz" in qc["files"] and "bounded_measurements" in qc and
            (review.FILE in qc["files"]) == plan["review20"] and
            bool(qc.get("review20")) == plan["review20"], "Incomplete report")
    for name, meta in qc["files"].items():
        require(Path(name).name == name, "Invalid result file name")
        _expected_hash(target / name, meta["sha256"])
    structure_report.verify(target, qc)
    root = target / "read_links"
    _expected_hash(root / "manifest.json", qc["read_links_sha256"])
    links = _read(root / "manifest.json")
    require(links["schema"] == retention.SCHEMA and len(links["shards"]) == plan["shards"],
            "Incomplete retained measurements")
    for i in range(plan["shards"]):
        key = f"shard_{i:03d}"
        _expected_hash(root / key / "manifest.json", links["shards"][key])
        require(retention.verify(root / key)["index"] == i, "Unexpected retained shard")
        if plan["mode"] == "full":
            folder = target / "measurements" / key
            _expected_hash(folder / "checkpoint.json", qc["full_manifests"][key])
            cp = _read(folder / "checkpoint.json")
            require(cp["binding"] == _fingerprint([stamp, i]) and cp["files"] == _hashes(folder),
                    "Saved full measurements changed")
    return qc


def run(inputs, fasta, fai, target, jobs=4, mode="compact", resume=False, log=print, review20=False, transcript_annotation=None):
    """Create an atomic report. A failed run preserves completed, digest-bound shards."""
    require(0 < len(inputs) <= 512 and 1 <= jobs <= 64, "Invalid shard count or worker budget")
    require(mode in ("compact", "full"), "Invalid storage mode")
    target = Path(target).expanduser().absolute()
    reference = (Path(fasta).absolute(), Path(fai).absolute())
    paths = [p for item in inputs for p in item.paths()] + list(reference)
    annotation_path, annotation = _annotation(reference[0], transcript_annotation)
    tracked = paths + ([annotation_path] if annotation_path else [])
    original = adapter._state(tracked)
    if target.exists() or target.is_symlink():
        if resume and target.is_dir() and not target.is_symlink():
            stats = _complete(target, _plan(paths, jobs, mode, len(inputs), review20, annotation))
            require(original == adapter._state(tracked), "Inputs changed during verification")
            log("Verified complete report " + str(target))
            return stats
        raise FileExistsError("Use a new report path. An existing complete report cannot be overwritten.")
    target.parent.mkdir(parents=True, exist_ok=True)
    checkpoint = target.with_name(target.name + ".partial")
    if checkpoint.is_symlink():
        raise ValueError("Invalid reporting checkpoint")
    checkpoint.mkdir(mode=0o700, exist_ok=resume)
    slots = [checkpoint / f"shard_{i:03d}" for i in range(len(inputs))]
    with _lock(checkpoint):
        with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
            stage = Path(tmp)
            log("Checking FASTQ read identities and source fingerprints")
            plan = _plan(paths, jobs, mode, len(inputs), review20, annotation)
            content = plan["hashes"]
            if (checkpoint / "plan.json").exists():
                require(resume and plan == _read(checkpoint / "plan.json"),
                        "Checkpoint was created by different inputs, settings or software")
            else:
                require(not any(checkpoint.iterdir()), "No valid report plan")
                write_json(stage / "plan.json", plan)
                (stage / "plan.json").rename(checkpoint / "plan.json")
            tx_index = None
            if plan["transcript_annotation"]["source"] != "PANEL_ONLY":
                tx_index = stage / "exon_index.json"
                log("Indexing annotated exons for transcript-oriented display")
                transcripts.prepare(annotation_path, tx_index)
                require(digest(annotation_path) == annotation["sha256"], "Transcript annotation changed")
            else:
                log("No matching exon annotation. Using registered transcript strands only.")
            sizes = _unique_reads(inputs, stage / "reads.sqlite")
            stamp = _fingerprint(plan)
            workers = min(jobs, len(slots))
            reused = 0
            def process(i):
                return _slot(i, inputs[i], reference, slots[i], max(1, jobs // workers),
                             _fingerprint([stamp, i]), sizes[i], review20, tx_index)
            with ThreadPoolExecutor(max_workers=workers) as pool:
                for number, existing in enumerate(pool.map(process, range(len(slots))), 1):
                    reused += int(existing)
                    log(f"Report shards validated {number}/{len(slots)} (reused {reused})")
            provenance = dict(plan_sha256=stamp, code=plan["code"], raw_screen_mapping="NOT_ASSESSED",
                              transcript_annotation=plan["transcript_annotation"],
                              inputs=[_read(s / "measurements/measurement.json")["input_sha256"] for s in slots],
                              assignments=[_read(s / "measurements/base.json")["assignment"] for s in slots])
            for i, recorded in enumerate(provenance["inputs"]):
                require([recorded[k] for k in adapter.FIELDS] == content[i*4:i*4+4] + content[-2:],
                        "Measurement input binding failed")
            result, stats = _merge(slots, stage, provenance, jobs, mode, log, review20)
            require(original == adapter._state(tracked), "Inputs changed during reporting")
            require(not target.exists() and not target.is_symlink(), "Output path acquired concurrently")
            result.rename(target)
        _discard_own_checkpoints(slots, checkpoint)
    log(str(target / "locus_summary.tsv"))
    log(str(target / "repeat_measurements.tsv.gz"))
    log(str(target / "structure/read_structure.tsv"))
    return stats


def core_report(folder, target, jobs, mode, resume, fasta=None, fai=None, review20=False, transcript_annotation=None):
    if (fasta is None) != (fai is None):
        raise ValueError("Specify both --fasta and --fai")
    if fasta is None:
        from .public_workflow import project_root
        fasta = project_root() / "refs/gencode_v50/GRCh38.primary_assembly.genome.fa"
        fai = Path(str(fasta) + ".fai")
    inputs = core_inputs(folder)
    return run(inputs, Path(fasta).expanduser(), Path(fai).expanduser(), target, jobs, mode, resume,
               log=lambda line: print(line, flush=True), review20=review20,
               transcript_annotation=transcript_annotation)
