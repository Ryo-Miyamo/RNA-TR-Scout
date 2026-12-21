"""Disease motif evidence on the original FASTQ. No dev7 decisions are edited.
Use one Engine per process. Pass all targets for one read at a time.
"""
from pathlib import Path
from hashlib import sha256
import csv
import sys
import re
import catalog_review as cr
import recheck_rival as rr
import disease_arms

ROOT=Path(__file__).resolve().parent
VERSION="1.0"
FIELDS=tuple("""run_id sample_id read_id evidence_id gene primary_id strand native_motif decision count_once
measurement_class run_units run_positions review_reasons disease_motif disease_motif_tx disease_read_unit
disease_n disease_runs extended_n extended_runs disease_decision disease_count_once disease_reasons
resolution alternate_rows alternate_measured alternate_ids identical_ids alternate_flags other_genomic third_overlaps
unmeasured_neighbors rival_recheck support flank_status flank_pure flank_longest_units
primary_resolved_flags alternate_resolved_flags alternate_details""".split())
PHASE_SHA="6672095c50c1fd780be09170832de20d94d19f298fd9d11efbd0b33cdfddc0a6"
REF=ROOT/"catalog80.tsv"
RECOUNT=set("OVERLAPPING_CATALOG CROSSES_BOUNDARY TIED ONE_UNIT NO_UNIT SCALE_SENSITIVE CHECK_MOTIF".split())
TAGS={"BOTH":"STANDARD_SUPPORT","STANDARD_ONLY":"STANDARD_SUPPORT","SHORT_ONLY":"SHORT_SUPPORT"}
M=cr.MISSING


def orient(u,strand):
    cr.check(strand in ("+","-"),"Missing orientation")
    return u if strand=="+" else cr.rc(u)


def contained(one,two):
    """Only a unique, strictly shorter alternate seed can be reconciled."""
    return (len(one[1])==len(two[1])==1 and 2<=one[0]<two[0] and
            two[1][0][0]<=one[1][0][0]<one[1][0][1]<=two[1][0][1])


def widths(s,r,u,target,permit_shortening):
    """Reuse motif-independent placements. Recount each successful wide/narrow pair."""
    branches=tuple(b for b in ("std","short") if r[b+"_pair_status"]=="PAIRED")
    if {"BOTH":("std","short"),"SHORT_ONLY":("short",),"STANDARD_ONLY":("std",)}.get(r["support"])!=branches:
        return False
    main=int(r["gap_start"]),int(r["gap_end"])
    for i,b in enumerate(branches):
        wide=None
        for kind in ("wide","narrow"):
            prefix=b+"_"+kind+"_"
            a,c=(int(r[prefix+k]) for k in ("start","end"))
            if kind=="wide":
                wide=(a,c)
                if i==0 and wide!=main:return False
            if max(abs(x-y) for x,y in zip((a,c),wide if kind=="narrow" else main))>2:return False
            if re.search("[^ACGT]",s[a:c]):return False
            fixed,ext=cr.measure(s,u,a,c)
            if ext!=target or not (fixed==target or permit_shortening and contained(fixed,target)):
                return False
    return True


def map_ok(r):
    return (r["best_alignment_class"]=="primary" and str(r["best_mapq"]).isdigit()
            and 20<=int(r["best_mapq"])<255)


def identical_placement(r,t):
    """An identical reference interval alone is insufficient. Compare all read endpoints.
    Only aliases of an existing *measured* call may enter this route. A discrepant
    definition stays in the third-target screen. IDs do not imply replication.
    """
    if t["target_source"]!="TRExplorer" or r["gap_start"] in M:return False
    if cr.region(t)!=cr.region(r):return False
    keys=("strand","raw_unit","canonical_motif","projected_target_read_start",
          "projected_target_read_end","gap_start","gap_end","run_units","run_positions")
    return all(str(r[k])==str(t[k]) for k in keys) and bool(cr.decode(r["run_positions"]))


class Engine:
    def __init__(self,dev7=ROOT/"dev7_guard",arms=None):
        root=Path(dev7).resolve()
        self.veto=rr._veto(root)
        cr.check(sha256((root/"phaseqc.py").read_bytes()).hexdigest()==PHASE_SHA,"phaseqc version")
        sys.path.insert(0,str(root))
        try:
            import rnatr_units,phaseqc
        finally:
            sys.path.pop(0)
        cr.check(Path(phaseqc.__file__).resolve()==root/"phaseqc.py","Conflicting phaseqc import")
        self.units,self.phase=rnatr_units,phaseqc
        self.arms=disease_arms.load() if arms is None else arms
        self.panel=cr.Panel()
        with REF.open() as f:
            self.registry={x["id"]:x for x in csv.DictReader(f,delimiter="\t")}
        cr.check(len(self.registry)==80,"Expected dev7 catalog80")
        for (_,name),p in self.panel.profiles.items():
            t=self.registry[name]
            cr.check((t["unit"],t["gene"],t["chrom"],int(t["start0"]),int(t["end0"]))==
                     (p.motif,p.gene,*p.interval),"Mismatched panel")

    def wanted(self,row):
        return row["target_source"]=="STRchive" and row["target_region_id"] in self.registry

    def assess(self,seq,rows):
        if not rows:return []
        seq=seq.upper()
        cr.check(all(cr.key(r,cr.KEY)==cr.key(rows[0],cr.KEY) for r in rows),"Mixed reads")
        seen=set()
        obs=[]
        for r in rows:
            site=cr.key(r,cr.SITES)
            if site in self.panel.index:
                cr.check(cr.region(r)==self.panel.intervals[site],"Unexpected comparison coordinates")
            if not self.wanted(r):continue
            cr.check(site not in seen,"Duplicate primary for read")
            seen.add(site)
            meta=self.registry[site[1]]
            region=(meta["chrom"],int(meta["start0"]),int(meta["end0"]))
            cr.check(cr.region(r)==region,"Unexpected primary coordinates")
            p=cr.Profile(meta["gene"],meta["unit"],site,region)
            alts=[t for t in rows if t is not r and (
                  self.panel.index.get(cr.key(t,cr.SITES))==p or
                  (cr.key(t,cr.SITES) not in self.panel.index and identical_placement(r,t)))]
            obs.append(self._one(seq,r,alts,rows,p,meta))
        for a in obs:
            if any(b is not a and cr.overlaps(cr.decode(a["disease_runs"]),cr.decode(b["disease_runs"]))
                   for b in obs):
                a["disease_decision"]="REVIEW"
                a["disease_count_once"]=0
                a["primary_resolved_flags"]=a["alternate_resolved_flags"]="."
                a["disease_reasons"]=cr.pack((set(a["disease_reasons"].split("|"))-{"."})|{"DISEASE_COLLISION"})
        return obs

    def _screen(self,s,r,p,target,issues):
        d=self.units.measure(s,r["strand"],p.motif,*(int(r[c]) for c in self.units.BOUNDS),r["compound_status"])
        f=self.phase.flags(s,{**r,**d})
        for k in ("weak_seed","phase_disjoint","phase_review_changed","phase_range_ge2"):
            if f[k]:issues.add("DISEASE_"+k.upper())
        if d["needs_position_review"]:issues.add("POSITION")
        if (d["screen_units"],cr.decode(d["screen_runs"]))!=target:issues.add("SCREEN_DISAGREEMENT")

    def _rival(self,s,r,u,name):
        if name not in self.arms:return "NO_REFERENCE_ARMS"
        left,right=self.arms[name]
        if r["strand"]=="-":left,right=cr.rc(right),cr.rc(left)
        tmp=dict(r,raw_unit=u,decision=TAGS[r["support"]],gap_start=int(r["gap_start"]),gap_end=int(r["gap_end"]))
        reason=self.veto(s,tmp,left,right)
        return "CLEAR" if reason=="NONE" else reason

    def _unplaced_screen(self,seq,primary,alt,unit,target):
        """Veto a single-source call when an unplaced alternate is discordant.

        Recount on the read in the disease phase, without substituting these
        screening bounds for a missing flank pair. Never supplies support.
        """
        if alt["strand"]!=primary["strand"]:
            return "STRAND"
        if (not map_ok(alt) or str(alt["opposite_pair"])!="0" or alt["terminal_side"]!="NONE"):
            return "ALT_GEOMETRY"
        if (len(alt["raw_unit"])!=len(unit) or alt["raw_unit"] not in unit+unit[:-1]
                or alt["canonical_motif"]!=self.units.canon(unit)):
            return "ALT_MOTIF_FAMILY"
        if alt["position_flag"]!="AGREE" or len(target[1])!=1 or target[0]<2:
            return "ALT_POSITION"
        forward=unit if primary["strand"]=="+" else cr.rc(unit)
        result=self.units.measure(seq,alt["strand"],forward,
            *(int(alt[k]) for k in self.units.BOUNDS),alt["compound_status"])
        if result["position_flag"]!="AGREE":
            return "ALT_POSITION"
        for scope in ("screen","projected"):
            if (result[scope+"_units"],cr.decode(result[scope+"_runs"]))!=target:
                return "ALT_CONFLICT"
        return None

    def _resolve(self,s,r,alts,u,target,a,issues):
        if a["third_overlaps"]!=".":issues.add("OTHER_TARGET_HIT")
        if a["unmeasured_neighbors"]!=".":issues.add("UNMEASURED_NEIGHBOR")
        overlap="OVERLAPPING_CATALOG" in cr.flags(r)
        measured=[b for b in alts if b["gap_start"] not in M]
        if not measured:
            if overlap:
                issues.add("UNEXPLAINED_OVERLAP")
                return "CONFLICT"
            # An unresolved alternate is still present. Never infer agreement
            # from containment, and never clear an overlap using this path.
            for b in alts:
                reason=self._unplaced_screen(s,r,b,u,target)
                if reason:
                    issues.update(("MISSING_ALT",reason))
            if alts and "MISSING_ALT" in issues:
                return "CONFLICT"
            return "SINGLE"
        if len(measured)!=len(alts):issues.add("MISSING_ALT")
        if overlap and not any(cr.overlaps(cr.decode(r["run_positions"]),cr.decode(b["run_positions"])) for b in measured):
            issues.add("UNEXPLAINED_OVERLAP")
        resolved="SAME"
        for b in measured:
            if b["strand"]!=r["strand"]:
                issues.add("STRAND")
                return "CONFLICT"
            if b["terminal_side"]!="NONE" or not map_ok(b) or str(b["opposite_pair"])!="0":
                issues.add("ALT_GEOMETRY")
            if len(b["raw_unit"])!=len(u) or b["raw_unit"] not in u+u[:-1] or \
               b["canonical_motif"]!=self.units.canon(u):
                issues.add("ALT_MOTIF_FAMILY")
            issues.update("ALT_"+k for k in cr.flags(b)-RECOUNT)
            fixed,ext=cr.value(b,s,u)
            shorter=fixed!=target
            if ext!=target or (shorter and not contained(fixed,target)):
                issues.add("ALT_CONFLICT")
                return "CONFLICT"
            if not cr.overlaps(cr.decode(b["run_positions"]),fixed[1]):
                issues.add("ALT_DETACHED")
            if not widths(s,b,u,target,shorter):issues.add("ALT_SCALES")
            if cr.outside(b,fixed[1]) or str(b["needs_position_review"])!="0":
                issues.add("ALT_POSITION")
            if shorter:resolved="ALT_EXTENDED"
        return resolved

    def _one(self,s,r,alts,rows,p,meta):
        out={k:(r[k] if r.get(k) not in M else ".") for k in FIELDS}
        u=orient(p.motif,r["strand"]) if re.fullmatch("[ACGT]+",p.motif) else None
        out.update(gene=p.gene,primary_id=p.locus[1],native_motif=orient(r["raw_unit"],r["strand"]),
                   disease_motif=p.motif,disease_motif_tx=meta["motif_tx"],disease_read_unit=u or ".",
                   disease_n=".",disease_runs=".",extended_n=".",extended_runs=".",
                   disease_decision="UNRESOLVED",disease_count_once=0,disease_reasons=".",
                   resolution="UNRESOLVED",rival_recheck="NOT_RUN",alternate_rows=len(alts),
                   alternate_ids=cr.pack(b["target_region_id"] for b in alts),
                   identical_ids=cr.pack(b["target_region_id"] for b in alts if cr.region(b)==p.interval),
                   alternate_measured=sum(b["gap_start"] not in M for b in alts))
        out["alternate_details"]=cr.details(alts,{cr.key(b,cr.SITES):None for b in alts})
        out["alternate_flags"]=cr.pack(k for b in alts for k in cr.flags(b))
        if u is None:
            out["disease_reasons"]="DEGENERATE_UNIT"
            return out
        audit=cr._assess(s,rows,p,[r]+alts,None)
        for k in ("alternate_flags","third_overlaps","other_genomic","unmeasured_neighbors","alternate_details"):
            out[k]=audit[k]
        if r["gap_start"] in M:
            out["disease_reasons"]="NO_PRIMARY_GAP"
            if r["decision"]=="REVIEW":
                out.update(disease_decision="REVIEW",resolution="CONFLICT",
                           disease_reasons=cr.pack(cr.flags(r)|{"NO_PRIMARY_GAP"}))
            return out
        target,ext=cr.value(r,s,u)
        n,spans=target
        out.update(disease_n=n,disease_runs=cr.encode(spans),extended_n=ext[0],extended_runs=cr.encode(ext[1]))
        issues=cr.flags(r)-RECOUNT
        if r["catalog_motif_used"]!="true" or self.units.canon(p.motif)!=r["canonical_motif"] or \
               r["raw_unit"] not in u+u[:-1] or len(r["raw_unit"])!=len(u):
            issues.add("MOTIF_FAMILY")
        if r["decision"] not in ("STANDARD_SUPPORT","SHORT_SUPPORT","REVIEW") or (
                r["decision"]=="REVIEW" and not cr.flags(r)):
            issues.add("NATIVE_STATUS")
        if r["measurement_class"] not in ("POINT","LOWER_BOUND"):issues.add("SIZING")
        if not map_ok(r):issues.add("ALIGNMENT")
        if r["terminal_side"]!="NONE" or str(r["opposite_pair"])!="0":issues.add("FLANK_GEOMETRY")
        if n<2:issues.add("TOO_SHORT")
        if len(spans)>1 or len(ext[1])>1:issues.add("TIED")
        if target!=ext:issues.add("PRIMARY_CHANGED")
        if cr.outside(r,spans) or not cr.overlaps(cr.decode(r["run_positions"]),spans):issues.add("DETACHED")
        if any(x<len(u) or len(s)-y<len(u) for x,y in spans):issues.add("READ_EDGE")
        if not widths(s,r,u,target,False):issues.add("PRIMARY_SCALES")
        self._screen(s,r,p,target,issues)
        how=self._resolve(s,r,alts,u,target,audit,issues)
        if n>=2 and r["support"] in TAGS and r["terminal_side"]=="NONE":
            out["rival_recheck"]=self._rival(s,r,u,p.locus[1])
            if out["rival_recheck"]!="CLEAR":issues.add(out["rival_recheck"])
        else:
            issues.add("NO_RIVAL_TEST")
        out.update(resolution=how,disease_decision="REVIEW" if issues else TAGS[r["support"]],
                   disease_count_once=int(not issues),disease_reasons=cr.pack(issues))
        if not issues:
            out["primary_resolved_flags"]=cr.pack(cr.flags(r))
            if how in ("SAME","ALT_EXTENDED"):
                out["alternate_resolved_flags"]=out["alternate_flags"]
        return out
