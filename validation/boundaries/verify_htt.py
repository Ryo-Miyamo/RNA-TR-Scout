"""Check the HTT design against a dev4 or dev5 report. This performs no mapping."""
import argparse
from collections import Counter
import csv
import gzip
from pathlib import Path


def check(ok, message):
    if not ok:
        raise ValueError(message)


def read(path):
    with (gzip.open if path.suffix == ".gz" else open)(path, "rt", newline="") as handle:
        return list(csv.DictReader(handle, delimiter="\t"))


def verify(report):
    design = read(Path(__file__).resolve().parents[1] / "review20/htt_design.tsv")
    expected = {r["id"]:r for r in design}
    table = read(report / "repeat_measurements.tsv.gz")
    keys = [r["read_id"] for r in table]
    check(len(expected) == len(keys) == 273 and set(keys)==set(expected), "Expected the 273 synthetic reads")
    totals = Counter()
    for row in table:
        rid = row["read_id"]
        t = expected[rid]
        check(row["strand"]=="+" and row["motif_ref_forward"]=="CAG", rid)
        ends = ("120",str(120+int(t["copies"])*3))
        state = row["result"]
        totals[state] += 1
        check(row["point_count_once"]==str(int(state=="POINT")) and row["extension_count_once"]=="0", rid)
        check(row["accepted_count_once"]==str(int(state in {"POINT","COUNT_ONLY"})),rid)
        if state in {"POINT","COUNT_ONLY"}:
            check((row["accepted_count"],row["accepted_runs"])==(t["expected_n"],t["expected_runs"]),rid)
        if state == "COUNT_ONLY":
            check(row["gap_start"]==row["gap_end"]==row["gap_bp"]==row["observed_structure"]==".",rid)
            check(row["mismatch_bp"]==row["insertion_bp"]==row["deletion_bp"]==".",rid)
            check(row["consensus_status"]=="CONSENSUS20" and row["consensus_check"]=="CLEAR",rid)
            check((row["longest_exact"],row["runs"])==(t["expected_n"],t["expected_runs"]),rid)
        elif state == "UNRESOLVED":
            check(row["gap_bp"]==row["longest_exact"]==row["observed_structure"]==".", rid)
        else:
            check((row["gap_start"],row["gap_end"])==ends, rid)
            check((row["longest_exact"],row["runs"])==(t["expected_n"],t["expected_runs"]), rid)
            check((row["mismatch_bp"],row["insertion_bp"],row["deletion_bp"])==
                  (str(int(t["condition"]=="central")),"0","0"), rid)
        if row["position_status"]=="MULTIPLE":
            check(state=="HELD", rid)
            totals["tied"]+=1
        if row["extension_status"]=="CANDIDATE":
            check(state in {"COUNT_ONLY","UNRESOLVED"} and (row["candidate_start"],row["candidate_end"])==ends, rid)
            totals["candidate"]+=1
        if rid=="S183":
            check((row["caller_bp"],row["gap_bp"],row["longest_exact"])==("394","300","100"), rid)
    check(totals==dict(POINT=238,HELD=11,COUNT_ONLY=15,UNRESOLVED=9,tied=5,candidate=14),str(totals))
    print("PASS", dict(totals))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report",type=Path)
    verify(parser.parse_args().report)
