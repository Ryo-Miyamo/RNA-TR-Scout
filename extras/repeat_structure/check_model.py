"""Check model.align against global edit distance for explicit whole-motif templates.
Run: python3 -B check_model.py
The oracle does not import alignment helpers or depend on the production model.
"""
from collections import Counter
from itertools import product
from pathlib import Path
from random import Random
import sys


def oracle(sequence, motif):
    """Return minimum cost and *all* optimal tracebacks for short test sequences."""
    n = len(sequence)
    # The empty template costs n. All templates longer than 2n have cost > n.
    best = n
    winners = set()
    for copies in range(2*n//len(motif)+1):
        template = motif*copies
        m = len(template)
        if abs(m-n) > best:
            continue
        cost = [list(range(m+1))]
        for i,a in enumerate(sequence,1):
            row = [i]
            for j,b in enumerate(template,1):
                row.append(min(cost[-1][j]+1, row[-1]+1, cost[-1][j-1]+int(a != b)))
            cost.append(row)
        score = cost[n][m]
        if score > best:
            continue
        if score < best:
            winners.clear()
            best = score
        todo = [(n,m,'')]
        while todo:
            i,j,tail = todo.pop()
            if i == j == 0:
                winners.add(tail)
                continue
            d = cost[i][j]
            if i and d == cost[i-1][j]+1:
                todo.append((i-1,j,'I'+tail))
            if j and d == cost[i][j-1]+1:
                todo.append((i,j-1,'D'+tail))
            if i and j:
                same = sequence[i-1]==template[j-1]
                if d == cost[i-1][j-1]+int(not same):
                    todo.append((i-1,j-1,('M' if same else 'X')+tail))
    assert winners
    return best, winners


def cases():
    # All short binary sequences vs every binary motif of lengths 1 to 3.
    motifs = [''.join(s) for k in (1,2,3) for s in product('AC',repeat=k)]
    for n in range(7):
        for letters in product('AC',repeat=n):
            for motif in motifs:
                yield ''.join(letters),motif
    # Nontrivial phases, boundary cases, and multiple paths above the 32-path cap.
    for motif in ['A','AC','CAG','GAA','AAAC','CAATG','TTAGGG']:
        for n in [0,1,2,4]:
            pure = motif*n
            yield pure,motif
            if pure:
                yield pure[1:],motif
                yield pure[:-1],motif
                yield 'G'+pure,motif
                yield pure+'T',motif
    for seq,motif in [('CAGCAACAG','CAG'),('CCAGCAG','CAG'),('AGCAGC','CAG'),
                      ('A'*12,'A'*8), ('A'*13,'A'*10), ('A'*9,'A'*6),
                      ('TTTT','G'), ('AAAAAAA','TTT'), ('CA','CAG')]:
        yield seq,motif
    rng=Random(394)
    for _ in range(400):
        motif=''.join(rng.choices('ACGT',k=rng.randint(1,6)))
        seq=''.join(rng.choices('ACGT',k=rng.randint(1,12)))
        yield seq,motif


def check(align):
    counts=Counter()
    errors=[]
    for seq,motif in dict.fromkeys(cases()):
        best,expected=oracle(seq,motif)
        try:
            score,ops,truncated=align(seq,motif)
            assert type(score) is int and score==best, f'cost {score!r} vs {best}'
            assert type(ops) is list and all(isinstance(x,str) for x in ops), 'expected list of strings'
            assert type(truncated) is bool and truncated==(len(expected)>32), f'truncated={truncated!r}'
            actual=set(ops)
            assert len(actual)==len(ops), 'duplicate operation strings'
            assert len(ops)==min(len(expected),32), f'returned {len(ops)} paths'
            assert actual<=expected, f'invalid operations {sorted(actual-expected)[:3]}'
            if not truncated:
                assert actual==expected, f'missing paths {sorted(expected-actual)[:3]}'
        except Exception as exc:
            errors.append((seq,motif,len(expected),type(exc).__name__,str(exc)[:200]))
            continue
        counts['truncated' if truncated else 'tied' if len(expected)>1 else 'unique']+=1
    print('PASS',sum(counts.values()),dict(counts),'FAIL',len(errors))
    for seq,motif,n,err,msg in errors[:12]:
        print(f'seq={seq!r} motif={motif!r} optimum_paths={n} {err} {msg}')
    return int(bool(errors))


if __name__=='__main__':
    sys.dont_write_bytecode=True
    sys.path.insert(0,str(Path(__file__).resolve().parents[2] / 'src'))
    from rnatr_scout._measure.repeat_structure import model
    raise SystemExit(check(model.align))
