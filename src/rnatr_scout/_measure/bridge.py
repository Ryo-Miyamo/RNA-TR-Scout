"""dev8, per-read bridge. Preserve every original measurement and reason."""
import csv, json, re, sys, gzip
from collections import Counter, defaultdict
from pathlib import Path
from statistics import median
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'catalog'))
import run_disease as rd
import catalog_review as cr
import disease_arms, disease_support as ds
from run_catalog_review import digest
require=cr.check
csv.field_size_limit(32000000)

class Auditor:
    def __init__(self,engine):
        self.engine=engine
        self.source=Counter()
        self.pairs=Counter()
        self.panel=Counter()
    def observe(self,rows,seq):
        for r in rows:
            self.source['rows']+=1
            self.source[r['decision']]+=1
            self.source['counted']+=int(r['count_once'])
            self.source[r['catalog_role']]+=1
            if r['support'] in ('BOUNDARY_CONFLICT','RUN_CONFLICT'):
                require(r['decision']=='REVIEW' and r['count_once']=='0' and r['run_units']=='.','conflict was promoted or imputed')
                self.source[r['support']]+=1
        prim=[r for r in rows if r['catalog_role']=='PRIMARY']
        if prim:
            by={x['primary_id']:x for x in cr.assess_read(seq,rows,self.engine.panel)}
            for r in prim:
                a=by[r['target_region_id']]
                require((r['profile_pair'],r['profile_pair_extended'])==(a['bounded'],a['extended']),'catalog pair mismatch')
                self.pairs[a['bounded']+'->'+a['extended']]+=1
    def evaluate(self,seq,rows):
        self.observe(rows,seq)
        native={r['target_region_id']:r for r in rows if self.engine.wanted(r)}
        if not native:return []
        results=self.engine.assess(seq,rows)
        require(len(native)==len(results)==len({a['primary_id'] for a in results}),'panel cardinality')
        counted=[]
        for a in results:
            old=native[a['primary_id']]
            for k in ('run_id','sample_id','read_id','evidence_id','run_units','run_positions','review_reasons','decision','count_once','measurement_class'):
                require(str(a[k])==str(old[k]),'native field changed '+k)
            if a['disease_count_once']:
                require(a['disease_decision'] in rd.SUPPORTED and a['disease_reasons']=='.' and a['rival_recheck']=='CLEAR','uncleared support')
                spans=cr.decode(a['disease_runs'])
                require(len(spans)==1 and a['disease_n']==a['extended_n'] and a['disease_runs']==a['extended_runs'] and int(a['disease_n'])>=2,'unstable support')
                require(not cr.overlaps(counted,spans),'duplicate supported tract')
                counted.extend(spans)
                require(a['measurement_class'] in ('POINT','LOWER_BOUND'),'invalid input class')
                i,j=spans[0]
                require(seq[i:j]==a['disease_read_unit']*int(a['disease_n']),'unsupported sequence')
                if a['resolution']!='SINGLE':
                    alts=json.loads(a['alternate_details'])
                    require(alts and all((str(x['extended']),x['extended_runs'])==(str(a['disease_n']),a['disease_runs']) for x in alts),'unreconciled alternate')
            if old['review_reasons']=='OVERLAPPING_CATALOG' and old['decision']=='REVIEW':
                self.panel['overlap_only']+=1
                self.panel['overlap_only_'+a['disease_decision']]+=1
            if a['disease_reasons']=='DEGENERATE_UNIT':
                self.panel['ambiguous_motif']+=1
        return results

from run_disease import detail_writer,reads,open_text,summary,tally,METRICS,LEAN
import disease_support
import itertools,tempfile
HERE=ROOT/"catalog"

def assess_table(audit, source, fastq, counts):
    reader = csv.DictReader(source, delimiter="\t")
    names = reader.fieldnames or []
    cr.check(len(names) == len(set(names)) and cr.REQUIRED.issubset(names),
             "Use a complete dev7 flanks_LOCAL_ONLY table from one sample and run")
    seen = set()
    run_sample = None
    it = reads(fastq)
    for who, items in itertools.groupby(reader, lambda r: cr.key(r, cr.KEY)):
        if run_sample is None:
            run_sample = who[:2]
        cr.check(who[:2] == run_sample and all(v not in cr.MISSING for v in who),
                 "Mixed sample/run or missing ID")
        rows = list(items)
        cr.check(all(None not in r and None not in r.values() for r in rows), "Invalid row width")
        counts["source_rows"] += len(rows)
        counts["reads_with_candidates"] += 1
        cr.check(who[2] not in seen, "Repeated or non-contiguous read group")
        for rid, seq in it:
            cr.check(rid not in seen, "Repeated candidate read in FASTQ")
            if rid == who[2]:
                break
        else:
            raise ValueError("Missing read or wrong FASTQ order")
        seen.add(who[2])
        result=audit.evaluate(seq,rows)
        if result:
            counts["panel_reads"] += 1
            yield from result
    for rid, _ in it:
        cr.check(rid not in seen, "Repeated candidate read in FASTQ")
