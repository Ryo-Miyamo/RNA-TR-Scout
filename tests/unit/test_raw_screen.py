"""Independent tests for the auxiliary read-level repeat screen."""
import random
import unittest
from rnatr_scout.exact_screen import spans

def naive(seq):
    s=seq.decode().upper()
    expected=[]
    for k in range(2,7):
        a=0
        for i in range(k,len(s)+1):
            if i<len(s) and s[i] in 'ACGT' and s[i]==s[i-k]:
                continue
            if (i-a)//k >= (90+k-1)//k:
                u=s[a:a+k]
                if all(k%j or u!=u[:j]*(k//j) for j in range(1,k)):
                    v=''.join(dict(A='T',C='G',G='C',T='A')[x] for x in reversed(u))
                    fam=min((p+p)[x:x+k] for p in (u,v) for x in range(k))
                    expected.append((a,i,fam))
            a=i-k+1
    return sorted(expected)

class TestExact13(unittest.TestCase):
    def test_edges_phase_and_threshold(self):
        for u in (b'GT',b'GCA',b'AGAA',b'GAGGA',b'GATCGA'):
            k=len(u)
            m=((90+k-1)//k)*k
            for gap in range(12):
                for n in range(m-1,m+k):
                    s=b'N'*gap+(u*60)[:n]+b'NN'
                    self.assertEqual(spans(s),naive(s))
                    self.assertEqual(len(spans(s)),int(n>=m))
        self.assertEqual(spans(b'a'*180+b'CG'*45+b'N'+b'A'*90),[(180,270,'CG')])
        self.assertEqual(spans(b'GCA'*30+b'GC'),[(0,92,'AGC')])
        self.assertEqual(spans(b'CTG'*40),[(0,120,'AGC')])
        self.assertEqual(spans(b'GT'*5000),[(0,10000,'AC')])
        self.assertEqual(spans(b'T'*10000+b'A'*10000),[])
        self.assertEqual(spans(b'AAGC'*22+b'AAG'),[])
        self.assertEqual(spans(b'GCA'*23+b'NNN'+b'GCA'*27),[])
        self.assertEqual(spans(b'AGAG'*26),[(0,104,'AG')])
        self.assertEqual(spans(b'GCTGCT'*19),[(0,114,'AGC')])

    def test_random_mixtures(self):
        r=random.Random(20261221)
        def dna(n):
            return bytes(r.choices(b'ACGT',k=n))
        for _ in range(600):
            parts=[dna(r.randrange(35))]
            for _ in range(r.randrange(1,5)):
                unit=dna(r.randrange(1,7))
                part=(unit*220)[:r.randrange(62,195)]
                j=r.randrange(len(part))
                if r.randrange(3)==0:
                    part=part[:j]+b'N'+part[j+1:]
                parts.append(part)
                parts.append(dna(r.randrange(4)))
            seq=b''.join(parts)
            self.assertEqual(spans(seq.lower()),naive(seq))

if __name__=='__main__':
    unittest.main()
