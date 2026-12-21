"""Read-only diagnostic for a unique longest pure run in a dev4 flank interval.
All positions are 0-based, half-open, in the original read orientation.
Return None when the inner run is missing or tied. Does not alter any decision.
"""
import re

def extend_same_run(seq, row):
    """Follow complete units from each end, never jumping a mismatch or a spacer."""
    if row['run_positions'] in ('.',None,'') or ';' in row['run_positions']:
        return None
    unit = row['raw_unit']
    if not re.fullmatch('[ACGT]+',unit):
        raise ValueError('invalid repeat unit')
    k = len(unit)
    x,y = map(int,row['run_positions'].split('-'))
    a,b = int(row['gap_start']), int(row['gap_end'])
    n = int(row['run_units'])
    if not (0 <= a <= x < y <= b <= len(seq) and y-x == n*k and seq[x:y] == unit*n):
        raise ValueError('sequence and unit coordinates disagree')
    left,right=x,y
    while left>=k and seq.startswith(unit,left-k):
        left-=k
    while seq.startswith(unit,right):
        right+=k
    if left!=x and x-a>=k or right!=y and b-y>=k:
        raise ValueError('input run is not maximal within gap')
    extra=(right-left)//k-n
    return dict(extended_start=left, extended_end=right,
                left_excess_bp=max(0,a-left), right_excess_bp=max(0,right-b),
                extra_units=extra, extended_units=n+extra,
                read_edge=int(left<k or len(seq)-right<k))
