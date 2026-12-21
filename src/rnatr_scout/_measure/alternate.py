import csv
from bridge import ROOT, disease_arms

def alternate_references(fa,fai):
    # Called immediately after load_fasta has checked both exact inputs.
    with fai.open() as f:
        index={t[0]:tuple(map(int,t[1:5])) for t in (line.split() for line in f)}
    ans={}
    with fa.open('rb') as f, (ROOT/'catalog/catalog_pairs.tsv').open() as h:
        for spec in csv.DictReader(h,delimiter='\t'):
            chrom=spec['chrom']
            i,j=int(spec['alt_start']),int(spec['alt_end'])
            l=disease_arms._fetch(f,index[chrom],i-100,i)
            r=disease_arms._fetch(f,index[chrom],j,j+100)
            if not set(l+r)-set('ACGT'):ans[chrom,i,j]=l,r
    return ans
