"""Common reporting options. Keep optional post-caller stages separate from core artifacts."""
from pathlib import Path

from ._measure import adapter


def configure(parser, *, from_core=False):
    if from_core:
        parser.add_argument("--core-dir", type=Path, required=True,
                            help="Completed RNA-TR-Scout run directory, including work/core")
    for key in adapter.FIELDS:
        if not from_core or key in ("fasta","fai"):
            parser.add_argument("--" + key, type=Path, required=not from_core)
    parser.add_argument("--jobs", type=int, default=4, choices=range(1, 65), metavar="N")
    parser.add_argument("--out", type=Path, required=True, help="New local output directory")
    parser.add_argument("--output-mode", choices=["compact", "full"], default="compact",
                        help="Both modes preserve per-read, projection and alignment tables.")
    parser.add_argument("--resume", action="store_true", help="Check and reuse completed report shards")


def execute(args):
    from .report_pipeline import Inputs, core_report, run
    if args.command == "report":
        core_report(args.core_dir, args.out, args.jobs, args.output_mode, args.resume, args.fasta, args.fai)
    else:
        paths = [getattr(args, key).expanduser().absolute() for key in adapter.FIELDS]
        run([Inputs(*paths[:4])], paths[4], paths[5], args.out, args.jobs, args.output_mode, args.resume,
            log=lambda line: print(line, flush=True))
    return 0
