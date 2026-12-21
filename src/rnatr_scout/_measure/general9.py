"""Local cross-check of uninterrupted runs at the dev7 native phase."""
from collections import Counter
import csv
from bridge import rd,cr,require
from observed9 import closure

FIELDS='run_id sample_id read_id evidence_id target_source target_region_id strand raw_unit sizing_status measurement_class decision run_units run_positions closed_n closed_status gap_kind'.split()

def native(s,r):
    """Input support is retained. The inferred allele and interrupted tract are separate."""
    u=r['raw_unit']
    a,b=int(r['gap_start']),int(r['gap_end'])
    fixed,ext=cr.measure(s,u,a,b)
    require(fixed==(int(r['run_units']),cr.decode(r['run_positions'])),'native unit replay mismatch')
    d=dict(disease_read_unit=u,disease_n=fixed[0],disease_runs=cr.encode(fixed[1]),
           extended_n=ext[0],extended_runs=cr.encode(ext[1]))
    flag=closure(s,d,r)
    if flag=='BOTH_ENDS_SEEN':
        for branch in ('std','short'):
            if r[branch+'_pair_status']!='PAIRED':continue
            for w in ('wide','narrow'):
                j,k=[int(r[branch+'_'+w+'_'+k]) for k in ('start','end')]
                if cr.measure(s,u,j,k)!=(fixed,fixed):flag='SCALE_CONFLICT'
    kind='PURE' if fixed[1]==((a,b),) else 'PARTIAL_OR_INTERRUPTED'
    return {**{k:r[k] for k in FIELDS[:-3]},'closed_n':fixed[0] if flag=='BOTH_ENDS_SEEN' else '.',
            'closed_status':flag,'gap_kind':kind}

class Native:
    def __init__(self,writer):
        self.writer=writer
        self.groups=Counter()
    def __call__(self,s,rows):
        for r in rows:
            if r['count_once']!='1':continue
            require(r['decision'] in rd.SUPPORTED,'non-supported native call')
            item=native(s,r)
            self.writer.writerow(item)
            self.groups[tuple(item[k] for k in ('measurement_class','decision','closed_status','gap_kind'))]+=1
    def finish(self,out):
        with (out/'general_ends.tsv').open('x',newline='') as f:
            w=csv.writer(f,delimiter='\t',lineterminator='\n')
            w.writerow(['input_class','dev7_decision','closed_status','gap_kind','rows'])
            for group,n in sorted(self.groups.items()):w.writerow([*group,n])
        return dict(supported=sum(self.groups.values()),
                    lower_bound=sum(v for k,v in self.groups.items() if k[0]=='LOWER_BOUND'),
                    lower_bound_closed=sum(v for k,v in self.groups.items() if k[0]=='LOWER_BOUND' and k[2]=='BOTH_ENDS_SEEN'),
                    point_closed=sum(v for k,v in self.groups.items() if k[0]=='POINT' and k[2]=='BOTH_ENDS_SEEN'))
