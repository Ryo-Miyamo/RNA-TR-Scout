"""Run all audit modules together per read, preserving their input decisions."""
from contextlib import ExitStack
from collections import Counter
from pathlib import Path
import csv, json, time
from bridge import Auditor,assess_table,cr,ds,rd,require,digest
from geometry9 import Geometry
import general9,all9,observed9,try10
import review20 as review
import boundaries, consensus, transcripts, boundary_review
from repeat_structure.structure import Tables

NAMES={'observed':list(ds.FIELDS)+observed9.EXTRA+boundaries.SPECIFIED+consensus.FIELDS,'general_ends':general9.FIELDS,
       'general_rescue':all9.LOCAL+all9.GROUP+all9.EXTRA,
       **{k:try10.ID+v for k,v in try10.COLUMNS.items()}}
DETAILS=tuple(k+'_LOCAL_ONLY.tsv.gz' for k in NAMES)

def strings(r):
    return {k:str(v) if v is not None else '' for k,v in r.items()}

def load_geometry(root,table):
    with rd.open_text(table) as f:
        it=csv.reader(f,delimiter='\t')
        fields=next(it)
        rid,decision,once,src=(fields.index(k) for k in ['read_id','decision','count_once','target_source'])
        positions=fields.index('run_positions')
        wanted={r[rid] for r in it if r[decision]=='UNRESOLVED' or r[once]=='1' or r[src]=='STRchive' or ';' in r[positions]}
    return Geometry(root,wanted)

class OnePass:
    def __init__(self,geo,engine,stream,index,w):
        self.geo,self.e,self.w=geo,engine,w
        self.disease=Auditor(engine)
        self.native=general9.Native(w['general_ends'])
        self.retry=all9.Audit(all9._reference(stream,index))
        self.extra=try10.Audit(geo,try10.reference(stream,index),{},{},{},w)
        self.tally=Counter()
        self.status=Counter()
        self.progress=25000
        self.review_writer=None
    def evaluate(self,seq,rows):
        pending=self.extra
        seq=seq.upper()
        closed={}
        panel={}
        for r in rows:
            if r['count_once']!='1':continue
            require(r['decision'] in rd.SUPPORTED,'unsupported record counted')
            v=general9.native(seq,r)
            closed[r["evidence_id"]]=v
            self.native.writer.writerow(v)
            self.native.groups[tuple(v[k] for k in ('measurement_class','decision','closed_status','gap_kind'))]+=1
            if v['closed_status']=='EXTENSION_CHANGED':
                try10.add_unique(pending.warn,strings(v))
        for d in self.disease.evaluate(seq,rows):
            r,=[r for r in rows if r['evidence_id']==d['evidence_id'] and r['target_region_id']==d['primary_id']]
            extra=observed9.classify(self.e,self.geo,seq,rows,r,d)
            observed9.rescue(self.e,self.geo,seq,r,d,extra,rows)
            entry=strings({**d,**extra})
            entry["specified_class"],entry["specified_basis"]=boundaries.specified(seq,r,entry,self.geo)
            strand,source=transcripts.resolve(r,self.exons)
            detail=self.structures.primary(seq,r,entry,tx_strand=strand,
                                           arms=lambda: self.retry.arms(*cr.region(r)))
            detail["tx_source"]=source
            panel[r["evidence_id"]]=(entry,detail)
            if self.review_writer is not None:
                self.review_writer.writerow(review.observation(seq,r,d,self.e.arms))
            self.tally['panel_'+d['disease_decision']]+=1
            self.tally['panel_'+extra['attribution']]+=1
        records=[]
        duplicates=boundaries.conflicts(rows)
        for r,conflict in zip(rows,duplicates,strict=True):
            key=r["evidence_id"]
            record=boundaries.observation(seq,r,self.geo,closed.get(key),panel.get(key),conflict,self.exons)
            if key not in panel:
                record.update(boundary_review.assess(seq,r,record,lambda: self.retry.arms(*cr.region(r))))
            records.append(record)
        consensus.finalize_read(seq,rows,records,panel,self.retry.arms,self.geo,self.e,duplicates)
        for entry,_ in panel.values():
            self.w['observed'].writerow(entry)
            try10.add_unique(pending.pan,entry)
        for record in records:
            self.interval_writer.writerow(record)
            self.tally["interval_"+record["result"]]+=1
            if record["extension_status"]=="CANDIDATE":
                self.tally["extension_candidates"]+=1
        for d in self.retry.evaluate(seq,rows):
            k=try10.key(d)
            require(k not in pending.prior,'duplicate unresolved event')
            self.w['general_rescue'].writerow(d)
            pending.prior[k]=(d['short20_status'],d['short20_runs'])
            self.status[d['short20_status']]+=1
            self.tally['short_values']+=int(d['short20_n']!='.')
        pending.evaluate(seq,rows)
        require(not pending.pan and not pending.warn and not pending.prior,'incomplete within-read join')
        if getattr(self,'view',None):self.view.consume(seq,rows)
        self.tally['seen']+=len(rows)
        if self.tally['seen']>=self.progress:
            print('Checking merged results',self.tally['seen'],'records',flush=True)
            self.progress+=25000
        return []


def merge(root,fq,fa,ix,out,arms,alts,shards=None,limits=None,review20=False,tx_index=None):
    start=time.monotonic()
    table=root/'flanks_LOCAL_ONLY.tsv.gz'
    geo=load_geometry(root if shards is None else shards,table)
    e=ds.Engine(arms=arms)
    e.alternate_arms=alts
    q=Counter()
    with ExitStack() as stack:
        w={k:stack.enter_context(rd.detail_writer(out,False,k,columns)) for k,columns in NAMES.items()}
        import discovery12
        view=discovery12.View(stack,out,limits,w) if limits else None
        one=OnePass(geo,e,stack.enter_context(fa.open('rb')),ix,view.w if view else w)
        one.structures=Tables(stack,out,shard=True)
        one.exons=transcripts.Exons(tx_index) if tx_index else None
        one.interval_writer=stack.enter_context(rd.detail_writer(out,False,boundaries.STEM,consensus.TABLE_FIELDS))
        if review20:
            one.review_writer=stack.enter_context(review.writer(out))
        one.view=view
        with rd.open_text(table) as f:
            for _ in assess_table(one,f,fq,q):raise ValueError('unexpected row')
        alerts=view.finish() if view else {}
    q.pop('panel_reads',None)
    require(one.tally['seen']==q['source_rows']==one.disease.source['rows'],'source balance')
    require(one.disease.source['counted']==one.extra.counts['supported_source'],'support balance')
    require(sum(one.status.values())==one.extra.counts['unresolved']==one.disease.source['UNRESOLVED'],'unresolved balance')
    native=one.native.finish(out)
    for k,ctr in one.extra.aggs.items():
        require(sum(ctr.values())==one.extra.counts[k],'category balance')
        with (out/(k+'.tsv')).open('x',newline='') as f:
            writer=csv.writer(f,delimiter='\t',lineterminator='\n')
            writer.writerow([*try10.GROUPS[k],'rows'])
            for g,n in sorted(ctr.items()):writer.writerow([*g,n])
    return {**alerts,'structure':one.structures.summary(),'counts':dict(q+one.extra.counts),'decisions':dict(one.tally),'general_ends':native,
            'short':dict(one.status),'seconds':round(time.monotonic()-start,3)}
