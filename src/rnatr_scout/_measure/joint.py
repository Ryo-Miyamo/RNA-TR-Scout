from bridge import require
import merge11, reconcile11

LIMITS = (30, 90)
def joint(p7,fq,out,FA,IX,ARMS,ALTS,shards,review20=False,tx_index=None):
    q=merge11.merge(p7,fq,FA,IX,out,ARMS,ALTS,shards=shards,limits=LIMITS,review20=review20,tx_index=tx_index)
    j=reconcile11.reconcile(p7,out,out,out)
    c=q['counts']
    require(c['source_rows']==j['native_candidate_rows'] and c['reads_with_candidates']==j['reads_with_candidates'],
            'candidate reconciliation failed')
    require(c.get('disease_split',0)==j['disease_candidate_rows'],'disease candidate reconciliation failed')
    require(q['impact']['rows']==c['source_rows'] and q['impact']['original_counted']==c.get('supported_source',0)
            and q['impact']['disease_rows']==c.get('disease_split',0),'incomplete change audit')
    q['reconciled']=j
    require(j['native_measured']<=j['native_observed'] and
            sum(q['short'].values())==c.get('unresolved',0),'invalid per-read totals')
    return q
