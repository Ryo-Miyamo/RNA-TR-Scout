"""Check the native caller and paired flanks on fixed non-HTT catalog controls.

Run with Python 3.10+ on a platform supported by Scout's bundled native caller.
Example from the checkout root:

    python3 -B nonhtt_controls.py --repo . --out nonhtt_controls.tsv

Each artificial input contains a catalog motif and 100 bp of real reference
sequence on each side. The projected target equals the edited repeat interval.
No mapping, read assignment, competing-locus resolution or final QC is run.
The independently counted target is the longest uninterrupted run on the
edited read. Positions use zero-based half-open read coordinates. Positive
left or right extras mean extension beyond the constructed interval.
"""
import argparse
from collections import Counter
import csv
import importlib.util
from pathlib import Path
import sys

sys.dont_write_bytecode = True


def change_one(seq, pos):
    replacement = next(base for base in "ACGT" if base != seq[pos])
    return seq[:pos] + replacement + seq[pos+1:]


def controls(unit, n, right):
    tract = unit * n
    pos = (n // 2 - 1) * len(unit) + 1
    yield "pure", tract, right
    yield "sub", change_one(tract, pos), right
    yield "ins", tract[:pos] + "T" + tract[pos:], right
    yield "dele", tract[:pos] + tract[pos+1:], right
    yield "flank_sub", tract, change_one(right, 0)
    yield "flank_del", tract, right[1:]
    yield "flank_ins", tract, "A" + right


def expected(seq, unit, offset):
    """Enumerate every possible complete start independently of Scout."""
    hits = []
    for start in range(len(seq) - len(unit) + 1):
        end = start
        while seq.startswith(unit, end):
            end += len(unit)
        if end > start:
            hits.append((end - start, start, end))
    width = max(length for length, _, _ in hits)
    runs = ";".join(f"{x+offset}-{y+offset}" for length, x, y in hits if length == width)
    return width // len(unit), runs


def load(repo):
    src = repo.resolve() / "src" / "rnatr_scout"
    sys.path.insert(0, str(src / "_measure" / "core7"))
    import flank_core
    import rnatr_units
    caller_file = src / "general_caller/native_v0.4.1/rnatr_general_repeat_caller_ref_v0.4.1.py"
    spec = importlib.util.spec_from_file_location("native_caller", caller_file)
    caller = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = caller
    spec.loader.exec_module(caller)
    with (src / "_measure/catalog/disease_arms.tsv").open() as f:
        arms = [r for r in csv.DictReader(f, delimiter="\t")
                if r["status"] == "OK" and r["gene"] != "HTT"]
    return arms, caller, flank_core, rnatr_units


def evaluate(repo):
    arms, caller, flank_core, units = load(repo)
    for arm in arms:
        left, right, unit = arm["left100"], arm["right100"], arm["unit"]
        if len(left) != 100 or len(right) != 100:
            raise ValueError("Expected complete 100-bp flanks")
        canonical = units.canon(unit)
        for n in (14, 36, 100):
            for variant, tract, flank in controls(unit, n, right):
                seq = left + tract + flank
                start, end = len(left), len(left) + len(tract)
                ref_n, ref_runs = expected(tract, unit, start)
                c = caller.call_repeat(seq, start, end, [canonical],
                                       evidence_geometry="SPAN", sequence_context="PROJECTION_WINDOW")
                row = dict(projected_target_read_start=start, projected_target_read_end=end,
                           raw_tract_start=c.read_start, raw_tract_end=c.read_end,
                           raw_unit=unit, screen_runs=".", projected_runs=".")
                full, short, tag, opposite = flank_core.pair_test(seq, row, left, right)
                chosen = {"BOTH": full, "STANDARD_ONLY": full, "SHORT_ONLY": short}.get(tag)
                gap_ok = runs_ok = attr = gap_start = gap_end = count = runs = "."
                if chosen is not None:
                    gap_start, gap_end = chosen["gap_start"], chosen["gap_end"]
                    count, runs = chosen["run_units"], chosen["run_positions"]
                    attr = chosen["attribution"]
                    gap_ok = int((gap_start, gap_end) == (start, end))
                    runs_ok = int((count, runs) == (ref_n, ref_runs))
                yield dict(gene=arm["gene"], target=arm["id"], unit=unit, template_n=n,
                           variant=variant, true_start=start, true_end=end, expected_n=ref_n,
                           expected_runs=ref_runs, raw_start=c.read_start, raw_end=c.read_end,
                           raw_left_extra_bp=start-c.read_start, raw_right_extra_bp=c.read_end-end,
                           raw_span_delta_bp=c.repeat_bp_observed-len(tract),
                           sizing_status=c.sizing_status, motif_ok=int(c.canonical_motif==canonical),
                           pair_status=tag, opposite_pair=opposite, attribution=attr,
                           gap_start=gap_start, gap_end=gap_end, observed_n=count, observed_runs=runs,
                           gap_exact=gap_ok, count_and_positions_exact=runs_ok,
                           unique_inside=int(not opposite and attr == "UNIQUE_INSIDE"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    rows = list(evaluate(args.repo))
    with args.out.open("x", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), delimiter="\t", lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    for key in dict.fromkeys(r["variant"] for r in rows):
        selected = [r for r in rows if r["variant"] == key]
        print(key, "n", len(selected),
              "raw longer", sum(r["raw_span_delta_bp"] > 0 for r in selected),
              "paired status", dict(Counter(r["pair_status"] for r in selected)),
              "gap exact", sum(r["gap_exact"] == 1 for r in selected),
              "count and positions exact", sum(r["count_and_positions_exact"] == 1 for r in selected),
              "unique inside", sum(r["unique_inside"] for r in selected))


if __name__ == "__main__":
    main()
