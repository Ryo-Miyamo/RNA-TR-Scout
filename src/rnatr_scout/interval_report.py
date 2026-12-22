"""Merge the selected-motif table and add independent point distributions."""
from collections import Counter, defaultdict
import csv
import gzip
import json

from ._measure import boundaries as bounds, consensus
from .finalize import _merge_gzip, digest, require
from .locusview import _median

SUMMARY = ["accepted_reads", "accepted_median", "accepted_max", "count_only",
           "bounded_point", "bounded_point_median", "bounded_point_max"]


def _save(stats, path):
    stats["files"][path.name] = dict(bytes=path.stat().st_size, sha256=digest(path))


def _summarize(path, hist, accepted, stats, panel):
    """Identify historical caller stratification explicitly in the public view."""
    tmp = path.with_suffix(".tsv.new")
    matched = 0
    with path.open(encoding="utf-8", newline="") as src, tmp.open("x", encoding="utf-8", newline="") as dst:
        reader = csv.DictReader(src, delimiter="\t")
        columns = list(reader.fieldnames)
        at = columns.index("qc_pass")+1
        columns[at:at] = SUMMARY
        writer = csv.writer(dst, delimiter="\t", lineterminator="\n")
        writer.writerow(["caller_"+name if ("point" in name or "lower_bound" in name)
                         and name not in SUMMARY else name for name in columns])
        for row in reader:
            kind = "SPECIFIED" if row["metric"] == "SPECIFIED_LONGEST_EXACT_IN_GAP" else "GENERAL"
            key = (kind, row.get("target_source", "STRchive"), row["target_region_id"], row["motif_ref_forward"])
            counter = hist.get(key, {})
            total = sum(counter.values())
            selected = kind == "SPECIFIED" or row.get("catalog_role") == "OTHER"
            if row["qc_pass"] != "." and selected:
                require(total <= int(row["qc_pass"]), "More bounded points than QC passes")
                combined = accepted.get(key, {})
                n = sum(combined.values())
                require(total <= n <= int(row["observed"]), "Invalid accepted read count")
                matched += n
                row.update(accepted_reads=n, accepted_median=_median(combined),
                           accepted_max=max(combined, default="."), count_only=n-total)
                row.update(bounded_point=total, bounded_point_median=_median(counter),
                           bounded_point_max=max(counter, default="."))
            else:
                row.update(dict.fromkeys(SUMMARY, "."))
            writer.writerow([row[k] for k in columns])
    require(matched == sum(sum(v.values()) for k,v in accepted.items() if not panel or k[0]=="SPECIFIED"),
            "Missing accepted counts in locus summary")
    tmp.replace(path)
    _save(stats, path)


def merge(slots, result, stats):
    paths = []
    for slot in slots:
        shard = slot/"measurements"
        meta = json.loads((shard/"measurement.json").read_bytes())
        path = shard/(bounds.STEM+"_LOCAL_ONLY.tsv.gz")
        require(path.is_file() and not path.is_symlink() and digest(path) == meta["files"][path.name],
                "Missing or altered bounded measurements")
        paths.append(path)
    path = result/bounds.FILE
    _merge_gzip(paths, path, stats["views"]["eligible"])
    _save(stats, path)
    hist, accepted, counts = defaultdict(Counter), defaultdict(Counter), Counter()
    counts.update(recovered_points=0, recovered_count_only=0)
    review_counts = Counter()
    with gzip.open(path, "rt", encoding="utf-8", newline="") as f:
        rows = csv.DictReader(f, delimiter="\t")
        require(rows.fieldnames == consensus.TABLE_FIELDS, "Unexpected selected-motif schema")
        for r in rows:
            if r["interval_status"] != "MEASURED":
                require(all(r[field] == "." for field in bounds.ANNOTATIONS if field != "caller_purity"),
                        "Structure annotation without a measured interval")
            else:
                lo, hi = float(r["gap_base_identity_min"]), float(r["gap_base_identity_max"])
                require(0 <= lo <= hi <= 1 and (r["gap_base_identity"] == "." if lo != hi else
                        float(r["gap_base_identity"]) == lo), "Invalid gap identity bounds")
                coverage = r["gap_motif_purity"]
                require((coverage == "." if r["overlap"] == "1" else 0 <= float(coverage) <= 1),
                        "Invalid complete motif coverage")
                flag = r["structure_review"]
                require(flag in ("NO_FLAG", "NOT_ASSESSED", "BOUNDARY_1BP", "SCORE_ONLY_1BP"),
                        "Unknown structure review state")
                if flag in ("BOUNDARY_1BP", "SCORE_ONLY_1BP"):
                    require(r["boundary_shift"] != "." and all(int(x) <= int(r["total_edits_before"])
                            for x in r["total_edits_after"].split(",")), "Invalid boundary comparison")
                review_counts[flag] += 1
                require(0 <= int(r["template_copies_min"]) <= int(r["template_copies_max"]),
                        "Invalid template copy limits")
                if r["overlap"] == "0":
                    require(int(r["partial_bp"]) == int(r["remainder_bp"])+int(r["unphased_bp"]),
                            "Residual lengths disagree")
                if r["tx_strand"] == ".":
                    require(all(r[k] == "." for k in ("motif_tx", "observed_structure_tx",
                            "unit_counts_tx", "residual_fragments_tx")), "Orphan transcript annotations")
                else:
                    require(r["tx_strand"] in ("+", "-") and r["observed_structure_tx"] != "."
                            and r["tx_source"] in ("PANEL", "PANEL_ALTERNATE", "EXON"),
                            "Invalid transcript orientation")
            status = r["result"]
            point = status == "POINT"
            rescued = status == "COUNT_ONLY"
            require(r["count_status"] == status and r["accepted_count_once"] == str(int(point or rescued)),
                    "Count status mismatch")
            if point or rescued:
                require((r["accepted_count"],r["accepted_runs"]) == (r["longest_exact"],r["runs"])
                        and int(r["accepted_count"]) >= 2 and r["runs"] != ".", "Inconsistent accepted run")
                key = tuple(r[k] for k in ("motif_source","target_source","target_region_id","motif_ref_forward"))
                accepted[key][int(r["accepted_count"])] += 1
                counts["accepted_reads"] += 1
                if r["sizing_status"] in bounds.ONE_SIDED:
                    counts["recovered_points" if point else "recovered_count_only"] += 1
                else:
                    require(r["sizing_status"] in bounds.ALLOWED, "Unsupported initial sizing for accepted count")
            else:
                require(r["accepted_count"] == r["accepted_runs"] == ".", "Count assigned to a held row")
            if rescued and r["consensus_status"] == "TIED_MAXIMA":
                spans = consensus.cr.decode(r["accepted_runs"])
                require(r["reason"] == "TIED_MAXIMA" and r["consensus_check"] == "CLEAR"
                        and r["interval_status"] == "MEASURED" and r["position_status"] == "MULTIPLE"
                        and len(spans) > 1 and consensus.cr.encode(spans) == r["runs"]
                        and all(int(r["gap_start"]) <= x < y <= int(r["gap_end"])
                                and y-x == int(r["accepted_count"])*len(r["motif_ref_forward"]) for x,y in spans),
                        "Invalid tied count")
                counts["tied_maxima"] += 1
            elif rescued:
                require(r["consensus_status"] in {"CONSENSUS20", "LEFT_EDGE_1BP"}
                        and r["reason"] == r["consensus_status"] and r["consensus_check"] == "CLEAR"
                        and int(r["candidate_pairs"]) > 1 and r["interval_status"] == "NO_PRIMARY_INTERVAL"
                        and all(r[k]=="." for k in ("gap_start","gap_end","gap_bp","observed_structure",
                                                    "mismatch_bp","insertion_bp","deletion_bp")),
                        "Invalid consensus measurement")
                if r["consensus_status"] == "LEFT_EDGE_1BP":
                    require(r["position_status"] == "UNIQUE" and int(r["accepted_count"]) >= 3,
                            "Invalid left edge count")
                    counts["left_edge_1bp"] += 1
            require(status in {"POINT","HELD","UNRESOLVED","COUNT_ONLY"} and r["point_count_once"] == str(int(point))
                    and r["extension_count_once"] == "0", "Invalid bounded measurement status")
            counts[status] += 1
            if r["motif_source"] == "SPECIFIED":
                counts["specified_rows"] += 1
            if r["extension_status"] == "CANDIDATE":
                require(status in {"UNRESOLVED","COUNT_ONLY"} and r["gap_start"] == ".", "Extension was counted")
                counts["extension_candidates"] += 1
            if point:
                require(r["interval_status"] == "MEASURED" and r["position_status"] == "UNIQUE"
                        and r["reason"] == "FLANK_BOUNDED", "Invalid point interval")
                key = tuple(r[k] for k in ("motif_source","target_source","target_region_id","motif_ref_forward"))
                hist[key][int(r["longest_exact"])] += 1
                counts["context_limited_points"] += int(r["sizing_status"] == "CONTEXT_LIMITED_LOWER_BOUND")
    require(counts["specified_rows"] == stats["views"]["specified"], "Missing selected panel records")
    for name in ("locus_summary.tsv","specified_motif_panel.tsv"):
        _summarize(result/name, hist, accepted, stats, name.startswith("specified"))
    stats["bounded_measurements"] = dict(counts)
    stats["structure_review"] = dict(review_counts)
