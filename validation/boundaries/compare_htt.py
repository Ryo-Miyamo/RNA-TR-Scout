"""Compare paired HTT reports and recount raw CAG/CTG runs without calling Scout.
Targets the verification fixtures, where one row and one read name correspond
to one HTT target. Output contains only aggregate counts.
"""
import argparse
import csv
from collections import Counter
import gzip
import json
from pathlib import Path
import re

def read_table(path):
    with gzip.open(path/'repeat_measurements.tsv.gz','rt') as f:
        rows = [r for r in csv.DictReader(f,delimiter='\t') if r['target_region_id']=='HD_HTT'
                and r['target_source']=='STRchive' and r['motif_source']=='SPECIFIED']
    d = {r['read_id']:r for r in rows}
    if not d or len(d)!=len(rows):
        raise ValueError('Need one HTT target per read and unique read IDs')
    return d

def maxrun(s, u, a=0, b=None):
    matches = [m.span() for m in re.compile('(?:'+u+')+').finditer(s,a,len(s) if b is None else b)]
    bp = max([y-x for x,y in matches],default=0)
    return str(bp//3), ';'.join(f'{x}-{y}' for x,y in matches if y-x==bp) or '.'

def reverse(s):
    return s.translate(str.maketrans('ACGT','TGCA'))[::-1]

def check(x, y, paths, refpath):
    if x.keys()!=y.keys():
        raise ValueError('Paired input sets differ')
    with refpath.open() as f:
        ref = ''.join(line.strip() for line in f if not line.startswith('>')).upper()
    l,r = 3074876-3034020,3074933-3034020
    if ref[l:r]!='CAG'*19:
        raise ValueError('Expected the bundled local chr4 HTT reference')
    left,right=ref[l-14:l],ref[r:r+14]
    def outer(side):
        for shift in range(20,89):
            a=l-shift-12 if side=='left' else r+shift
            word=ref[a:a+12]
            if ref.find(word)==ref.rfind(word) and reverse(word) not in ref:
                yield word
    def locate(s,words):
        for word in words:
            a=s.find(word)
            if a>=0 and s.find(word,a+1)==-1:return a
        return -1
    ol,orr=list(outer('left')),list(outer('right'))
    counts=Counter()
    seen=set()
    for path in paths:
        with (gzip.open if path.suffix=='.gz' else open)(path,'rt') as f:
            for h in f:
                rid=h[1:].split()[0]
                s=next(f).strip().upper()
                sep,qual=next(f),next(f).rstrip()
                if rid not in x:continue
                if not h.startswith('@') or not sep.startswith('+') or rid in seen or len(qual)!=len(s):
                    raise ValueError('Duplicate ID or invalid four-line FASTQ')
                seen.add(rid)
                a,b=x[rid],y[rid]
                if any(a[k]!=b[k] for k in ['run_id','sample_id','strand','evidence_id','sizing_status',
                                            'projected_target_read_start','projected_target_read_end']):
                    raise ValueError('Inconsistent paired records')
                old=a['accepted_count_once']=='1'
                new=b['accepted_count_once']=='1'
                counts['rows']+=1
                counts['dev4_accepted']+=old
                counts['dev5_accepted']+=new
                counts['lost']+=old and not new
                counts['changed_prior_values']+=a['longest_exact']!='.' and any(a[k]!=b[k] for k in ['longest_exact','runs','gap_start','gap_end'])
                if not new or old:continue
                counts['gains']+=1
                counts[b['count_status']]+=1
                strand=b['strand']
                u='CAG' if strand=='+' else 'CTG'
                expected=b['accepted_count'],b['accepted_runs']
                counts['whole_read_match']+=maxrun(s,u)==expected
                t=s if strand=='+' else reverse(s)
                def verify(start,stop):
                    if strand=='-':start,stop=len(s)-stop,len(s)-start
                    return maxrun(s,u,start,stop)==expected
                i,j=locate(t,[left]),locate(t,[right])
                anchor=i>=0 and i+14<j
                if anchor:
                    counts['paired14']+=1
                    counts['match14']+=verify(i+14,j)
                i,j=locate(t,ol),locate(t,orr)
                marker=i>=0 and i+12<j
                if marker:
                    counts['outside20']+=1
                    counts['outside_match']+=verify(i+12,j)
                counts['no_brackets']+=not (anchor or marker)
    if len(seen)!=len(x):
        raise ValueError('Missing FASTQ reads')
    return dict(counts)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('dev4',type=Path)
    p.add_argument('dev5',type=Path)
    p.add_argument('reference',type=Path)
    p.add_argument('fastq',type=Path,nargs='+')
    args=p.parse_args()
    print(json.dumps(check(read_table(args.dev4),read_table(args.dev5),args.fastq,args.reference),indent=2))
