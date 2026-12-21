"""Optional derivative of dev7 flanks_LOCAL_ONLY.tsv.gz. No network. No input changes."""
import argparse, csv, gzip, hashlib, io, itertools, json, os, sys, tempfile
from collections import Counter, defaultdict
from pathlib import Path
if __name__ == "__main__":
    sys.path.insert(0,str(Path(__file__).resolve().parent))
import catalog_review as cr

VERSION="catalog-review-1.0"
FIELDS=cr.KEY+tuple("""gene primary_source primary_id motif_forward primary_present
alternate_rows alternate_measured bounded extended pair_state primary_overlap_match
primary_changed bucket catalog_candidate rival_recheck extra_review primary_n primary_runs extended_n extended_runs
alternate_flags other_genomic third_overlaps unmeasured_neighbors""".split())+tuple(cr.PRIMARY_FIELDS)+("alternate_details",)


def digest(path):
    h=hashlib.sha256()
    with path.open("rb") as f:
        for b in iter(lambda:f.read(2**20),b""):
            h.update(b)
    return h.hexdigest()


def open_text(path):
    return (gzip.open if path.suffix==".gz" else open)(path,"rt",encoding="utf-8",newline="")


def reads(path):
    with open_text(path) as f:
        while header:=f.readline():
            seq=f.readline().rstrip("\r\n").upper()
            plus=f.readline()
            qual=f.readline().rstrip("\r\n")
            name=header[1:].split()
            cr.check(name and header.startswith("@") and plus.startswith("+")
                     and seq and len(seq)==len(qual), "Malformed four-line FASTQ")
            yield name[0],seq


def process(table, fastq, dest, rules=cr.PANEL, expected_rows=None, dev7=None):
    table,fastq,dest,rules=map(Path,(table,fastq,dest,rules))
    if dest.exists() or dest.is_symlink():
        raise FileExistsError(dest)
    panel=cr.Panel(rules)
    guard=None
    if dev7 is not None:
        from recheck_rival import make_guard
        guard=make_guard(Path(dev7))
    counts=Counter()
    summary=defaultdict(Counter)
    dest.parent.mkdir(parents=True,exist_ok=True)
    run_sample=None
    # The input is streamed in read order. Only keep IDs for reads with panel data.
    seen=set()
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        out=Path(tmp)/"output"
        out.mkdir(mode=0o700)
        local=out/"catalog_review_LOCAL_ONLY.tsv.gz"
        with open_text(table) as f, local.open("xb") as out_raw, \
             gzip.GzipFile(filename="",mode="wb",fileobj=out_raw,mtime=0,compresslevel=4) as z, \
             io.TextIOWrapper(z,encoding="utf-8",newline="") as detail:
            reader=csv.DictReader(f,delimiter="\t")
            names=reader.fieldnames or []
            cr.check(len(names)==len(set(names)) and cr.REQUIRED.issubset(names),
                     "Use the complete dev7 flanks_LOCAL_ONLY table, one run/sample")
            wr=csv.DictWriter(detail,fieldnames=FIELDS,delimiter="\t",lineterminator="\n")
            wr.writeheader()
            it=reads(fastq)
            for who,items in itertools.groupby(reader,lambda r:cr.key(r,cr.KEY)):
                if run_sample is None:
                    run_sample=who[:2]
                cr.check(who[:2]==run_sample and all(x not in cr.MISSING for x in who), "Mixed sample/run or missing ID")
                rows=list(items)
                cr.check(all(None not in r and None not in r.values() for r in rows), "Truncated or extra fields")
                counts["source_rows"]+=len(rows)
                counts["reads_with_candidates"]+=1
                wanted=any(cr.key(r,cr.SITES) in panel.index for r in rows)
                if not wanted:
                    continue
                cr.check(who[2] not in seen, "Duplicate read group")
                seen.add(who[2])
                for rid,seq in it:
                    if rid==who[2]:
                        break
                else:
                    raise ValueError("Missing read or wrong FASTQ order")
                results=cr.assess_read(seq,rows,panel,guard)
                for a in results:
                    wr.writerow(a)
                    c=summary[a["primary_id"]]
                    counts["audit_rows"]+=1
                    c["groups"]+=1
                    for k in ("primary_present","primary_overlap_match","primary_changed","catalog_candidate"):
                        c[k]+=a[k]
                    for k in ("bounded","extended","bucket","pair_state","rival_recheck"):
                        c[k+"/"+a[k]]+=1
                    if a["catalog_candidate"]:
                        c["candidate/"+a["measurement_class"]]+=1
                    if a["primary_overlap_match"]:
                        if a["pair_state"]=="SAME_STABLE":
                            c["matched_stable"]+=1
                        if a["third_overlaps"]!=".":
                            c["matched_with_third"]+=1
                        if a["needs_position_review"]=="1":
                            c["matched_position_warning"]+=1
            for rid,_ in it:
                cr.check(rid not in seen, "Repeated panel read in FASTQ")
        cr.check(counts["source_rows"]>0, "Empty candidate table")
        if expected_rows is not None:
            cr.check(counts["source_rows"]==expected_rows,"Source row count mismatch")
        # Non-identifying QC. No per-read IDs in the following files.
        names="""groups primary_present bounded/SAME extended/SAME pair_state/EXTENSION_ONLY
                 pair_state/SAME_CHANGED pair_state/DISCORDANT pair_state/UNPAIRED
                 primary_overlap_match matched_stable matched_with_third matched_position_warning
                 bucket/ADDITIONAL_REVIEW bucket/OTHER_ANNOTATION bucket/MATCH_ALT_FLAGS bucket/MATCH_NO_EXTRA_FLAGS
                 catalog_candidate candidate/POINT candidate/LOWER_BOUND candidate/OTHER""".split()
        with (out/"catalog_summary.tsv").open("x",encoding="utf-8",newline="") as f:
            wr=csv.writer(f,delimiter="\t",lineterminator="\n")
            wr.writerow(["gene","primary_id"]+names)
            for p,prof in sorted(panel.profiles.items()):
                c=summary[p[1]]
                cr.check(c["primary_overlap_match"]==c["groups"]-c["bucket/NOT_PAIR_ONLY"],"Unbalanced matches")
                wr.writerow([prof.gene,p[1]]+[c[k] for k in names])
        qc=dict(version=VERSION,assembly="GRCh38",counts=dict(counts),profiles=summary,
                rival_guard=bool(guard),
                input_sha256={"rules":digest(rules),"fastq":digest(fastq),"table":digest(table)},
                output_sha256={p.name:digest(p) for p in sorted(out.iterdir())})
        (out/"catalog_qc.json").write_text(json.dumps(qc,sort_keys=True,indent=2)+"\n")
        if dest.exists() or dest.is_symlink():
            raise FileExistsError(dest)
        out.rename(dest)
    return qc


def main():
    os.umask(0o077)
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--table",type=Path,required=True,help="Complete dev7 flanks_LOCAL_ONLY.tsv.gz")
    p.add_argument("--fastq",type=Path,required=True,help="Matching input in original read order")
    p.add_argument("--out",type=Path,required=True,help="A new directory")
    p.add_argument("--expected-rows",type=int)
    p.add_argument("--dev7",type=Path,help="Unpacked dev7 for rival-flank check; missing => keep as ADDITIONAL_REVIEW")
    p.add_argument("--rules",type=Path,default=cr.PANEL)
    a=p.parse_args()
    qc=process(a.table,a.fastq,a.out,a.rules,a.expected_rows,a.dev7)
    print(VERSION,qc["counts"])


if __name__=="__main__":
    main()
