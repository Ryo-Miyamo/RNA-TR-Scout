"""Offline review of aggregate counts. No read IDs or subject identifiers."""
from html import escape
from .analyze import PANEL, SITE_COUNTS, COMPARISON, CHOICES

STYLE = """
*{box-sizing:border-box}
body{background:#f4f6f8;margin:0;color:#162d45;font:15px/1.65 system-ui,sans-serif}
main{max-width:1240px;margin:auto;padding:28px 26px 60px}
header{background:#173653;color:white;padding:24px 30px;border-radius:14px}
.tag{letter-spacing:.09em;font-size:13px;font-weight:650;color:#97e1db}
h1{font-size:clamp(21px,3vw,30px);font-weight:650;line-height:1.5;margin:6px 0}
header p{color:#dfebf4;margin:6px 0}p{margin:10px 0}
.stats{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin:16px 0}
.stats div,article{background:white;border-radius:12px;border:1px solid #dae2e9}
.stats div{padding:14px 17px;font-size:14px;font-weight:600}
b{font-size:29px;color:#176d71;display:block;line-height:1.4;font-variant-numeric:tabular-nums}
article{margin:18px 0;padding:19px 22px}h2{font-size:19px;margin:0 0 8px}
.wrap{overflow:auto;max-height:510px;border:1px solid #e1e7e9;border-radius:8px;margin:11px 0}
table{width:100%;border-collapse:separate;border-spacing:0;white-space:nowrap;font-size:14px;text-align:right;font-variant-numeric:tabular-nums}
th,td{padding:7px 11px;border-bottom:1px solid #e8edef}th{background:#e7eff5;position:sticky;top:0;z-index:1}
td:first-child,th:first-child{text-align:left;font-weight:600}
td:nth-child(2){text-align:left}tr:hover{background:#eef9f8}
p,li{font-size:14px}summary{cursor:pointer;font-weight:bold}
.note{padding:10px 15px;border-left:4px solid #cb823e;background:#fff7e9;margin:12px 0;font-size:14px}
nav{display:flex;align-items:center;flex-wrap:wrap;gap:12px;margin:17px 0}
select{padding:7px 12px;border:1px solid #c5d3de;border-radius:6px;background:white;color:#173653;font-size:15px}
.muted,small{color:#536579}
a{color:#075c72;text-decoration:underline;text-underline-offset:4px}
[data-site] td:last-child{white-space:normal;text-align:left;min-width:135px;max-width:325px}
[hidden]{display:none!important}
@media(max-width:780px){main{padding:10px}header,article{padding:14px}.stats{grid-template-columns:1fr 1fr;gap:7px}.stats div{padding:10px;font-size:12px}td,th{padding:6px 9px}}
@media print{.wrap{overflow:visible;max-height:none}nav{display:none}article{padding:5px}th,td{font-size:9px;padding:4px}}
"""
JS = """
const choose=document.querySelector('#choose');
function filter(){
 document.querySelectorAll('tr[data-id]').forEach(tr=>tr.hidden=!!choose.value && tr.dataset.id!==choose.value);
 document.querySelectorAll('.wrap').forEach(div=>{
 div.scrollTop=0;
 const none=div.querySelectorAll('tbody tr:not([hidden])').length===0;
 div.hidden=none;div.nextElementSibling.hidden=!none;
 });
}
choose.addEventListener('change',filter);filter();
"""
LABEL = dict(KNOWN='Annotated',NEW_COMBINATION='Known sites, unannotated pair',
             NEW_ACCEPTOR='Unannotated acceptor',NEW_DONOR='Unannotated donor',
             NEW_BOTH='Both sites unannotated',UNKNOWN='Unknown',OUTSIDE='Outside gene')


def esc(v):
    return escape(str(v))


def table(headers, rows, sites=False):
    header = ''.join('<th>'+esc(h)+'</th>' for h in headers)
    data = []
    for target, values in rows:
        cells = ''.join('<td>'+esc(x)+'</td>' for x in values)
        data.append(f'<tr data-id="{esc(target)}">{cells}</tr>')
    attr = ' data-site' if sites else ''
    return (f'<div class="wrap"><table{attr}><thead><tr>{header}</tr></thead><tbody>'
            + ''.join(data) + '</tbody></table></div><p class="muted" hidden>No rows match this selection.</p>')


def locus(r):
    return r['gene'] if r['gene'] not in ('HOXA13','ARX') else r['primary_id']


def render(dest,qc,panel,sites,contrasts,choices):
    source = qc['source']
    title = {'SYNTHETIC':'Synthetic demo · No experimental measurements',
             'UNVERIFIED_ARCHIVE':'Archived data · Original QC.json unavailable for verification',
             'RC2_LINKS':'Retained read links',
             'REPORT_LINKS':'RNA-TR-Scout '+str(qc.get('upstream_version',''))+' · Retained read links',
             'RETAINED_LINKS':'Retained RC1 results linked with RC2',
             'MATCHED_QC':'Inputs verified against QC.json'}[source]
    hg = source == 'MATCHED_QC' and qc.get('upstream_scope','').startswith(
        'RESEARCH_TEST_ONLY: HG002 targeted 1,596-read')
    if hg:
        title = 'HG002 · Validation subset of 1,596 reads from selected panel loci'
    p = qc['pairs']
    targets = [dict(zip(PANEL,r)) for r in panel if r[5]]
    targets.sort(key=locus)
    cards = [('Read–interval pairs',p['read_target_pairs']),
             ('Eligible repeat counts',p['aligned_point'] + p['aligned_count_only']),
             ('Pairs with a qualifying junction',p['with_pass_link']),
             ('Pairs with exon skipping',p['with_pass_skip'])]
    stats = ''.join(f'<div><b>{n:,}</b>{esc(label)}</div>' for label,n in cards)
    opts = ''.join(f'<option value="{esc(t["primary_id"])}">{esc(locus(t))}</option>' for t in targets)
    grid = table(['Gene','Motif','All pairs','Passed primary QC','Eligible points','Eligible consensus counts','Linked','Skipping','Unannotated junction','Unannotated site','No CIGAR N'],
                 [(r['primary_id'], [locus(r)]+[r[k] for k in (
                    'motif_tx','read_target_pairs','numeric_qc_pass','aligned_point','aligned_count_only','with_pass_link',
                    'with_pass_skip','with_pass_unregistered','with_pass_new_site','no_N')]) for r in targets])
    sides = table(['Gene','Linked','Upstream only','Downstream only','Both sides'],
                  [(r['primary_id'], [locus(r),r['with_pass_link'],r['with_pass_upstream_only'],
                                      r['with_pass_downstream_only'],r['with_pass_both']]) for r in targets])
    records = [dict(zip(COMPARISON,r)) for r in contrasts]
    records.sort(key=lambda r:(locus(r),r['donor_exon'],r['acceptor_exon'],r['analysis_n']))
    skip = table(['Gene','Junction','Skipped exons','Annotation','Repeat count','Skipping','Reference path','Either path','Other or incomplete'],
                 [(r['primary_id'],[locus(r),f"E{r['donor_exon']} → E{r['acceptor_exon']}",
                    r['skipped_exons'],LABEL[r['annotation']],f"{r['motif_tx']} × {r['analysis_n']}",
                    r['skipped'],r['reference_path'],r['two_path_total'],r['other_or_incomplete']]) for r in records])
    values = [dict(zip(SITE_COUNTS,r)) for r in sites if r[-2]]
    values.sort(key=lambda v:(-v['pass_pairs'],locus(v),v['left0']))
    def sitetable(data):
        return table(['Gene','Junction','Annotation','Donor → acceptor (0-based)','All pairs','Passing pairs','Repeat count × pairs'],
                     [(r['primary_id'],[locus(r), r['donor_label']+' → '+r['acceptor_label'],
                         LABEL[r['annotation']], f"{r['chrom']}  {r['donor0']} → {r['acceptor0']}",
                         r['all_pairs'], r['pass_pairs'], r['pass_n_counts'].replace('=', ' × ').replace(';', ', ')])
                      for r in data], True)
    new = sitetable(r for r in values if r['annotation'].startswith('NEW_'))
    known = sitetable(r for r in values if r['annotation']=='KNOWN')
    sources = table(['Gene','Interval ID','Reference transcript'],
                    [(r['primary_id'],[locus(r),r['primary_id'],r['transcript']]) for r in targets])
    partners = table(['Gene','Candidate junction','Shared site','Repeat count','Candidate','Reference','Other','All at shared site'],
           [(r['primary_id'],[locus(r),r['donor_label']+' → '+r['acceptor_label'],
             ('Donor ' if r['shared_end']=='donor0' else 'Acceptor ')+r[r['shared_end']],
             f"{r['motif_tx']} × {r['analysis_n']}",r['unregistered_site'],r['reference_junction'],
             r['other_pass_junctions'],r['same_end_total']])
            for r in (dict(zip(CHOICES,row)) for row in choices)])
    message = ('The test included 312 reads with an HTT projection and up to 100 reads at each of 14 other intervals. '
               'RC1 used verified reference fragments. The test did not assess sample-wide frequencies or effects of repeat length.'
               if hg else 'This exploratory summary links repeat counts and splice junctions on individual reads. '
                          'It does not measure gene expression or determine disease status.')
    page = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>RNA-TR-Scout | Repeat counts and splice junctions</title>
<style>{STYLE}</style></head><body><main>
<header><div class="tag">RNA-TR-SCOUT · SPLICE {esc(qc['version'])} · GRCh38 · GENCODE v50</div>
<h1>Repeat counts and splice junctions on the same RNA read</h1><p>{esc(title)}</p></header>
<section class="stats">{stats}</section>
<p>{esc(message)}</p>
<div class="note">A junction that skips an exon of the reference transcript may occur in another annotated transcript.
“Unannotated” means the gene annotation lacks this exact junction. Independent evidence is needed to establish novelty or biological significance.</div>
<nav><label>Filter tables by interval <select id="choose"><option value="">All {len(targets)} observed intervals</option>{opts}</select></label>
<a href="#locus">Intervals</a><a href="#skip">Exon skipping</a><a href="#partners">Shared sites</a><a href="#sites">Unannotated junctions</a><a href="#more">Criteria</a></nav>
<article id="locus"><h2>1. Which intervals have qualifying junctions?</h2>
<p>Each column counts a read–interval pair at most once. Linked pairs have an eligible repeat count and at least one qualifying junction. A pair can show both exon skipping and an unannotated junction.</p>
{grid}<small>“No CIGAR N” means the selected alignment has no reference skip. It cannot establish normal splicing. The panel.tsv file also includes intervals without measurements.</small>
<h3>Where are the junctions relative to the repeat?</h3>
<p>Upstream and downstream follow the direction of transcription relative to the registered repeat interval. Each linked pair contributes once.</p>
{sides}<small>“Both sides” requires at least one qualifying junction on each side of the repeat on the same read. A read with a junction on just one side may not extend far enough to cover the other.</small></article>
<article id="skip"><h2>2. Exon skipping by repeat count</h2>
<p>Each comparison requires at least one qualifying skip. For example, when comparing E1 → E3 with the reference path, both E1 → E2 and E2 → E3 must pass in sequence on a single read to count toward the reference path.</p>
{skip}
<small>“Either path” combines the skip and reference counts. Other paths and incomplete coverage remain separate. The same read may contribute to several comparisons.</small></article>
<article id="partners"><h2>3. Alternative partners at a shared splice site</h2>
<p>For junctions with one unannotated end, compare partners at the other, known end within each repeat count. I10 marks a position in intron 10 of the reference transcript. “Other” counts alternative junctions at the shared site. Compare counts within a row.</p>
{partners}<small>Only qualifying junctions using the shared site contribute. These counts cannot estimate population frequencies.</small></article>
<article id="sites"><h2>4. Junctions absent from the gene annotation</h2>
<p>E marks an exon, I an intron and INTERNAL a position within an exon. The table includes unannotated combinations of known splice sites.
“All pairs” includes every observation of that junction. “Passing pairs” counts observations that pass both repeat and junction checks.</p>
{new}
<p class="muted">Observations at the same coordinates may come from the same molecule. Consider amplification and alignment errors.</p>
<details><summary>Show annotated junctions</summary>{known}</details></article>
<article id="more"><h2>5. Comparison criteria</h2><ul>
<li>Count consecutive complete copies in the longest uninterrupted run of the specified motif. Eligible point estimates pass repeat QC, checks at both ends and locus attribution.</li>
<li>Starting with v0.6.1.dev4, a consensus count can qualify when all candidate intervals agree on the run and it has one position inside the aligned block containing the target. The precise interval remains unresolved. These counts require MAPQ of at least 20 and are listed separately from point estimates.</li>
<li>Use the primary alignment selected for the repeat with MAPQ ≥ {qc['min_mapq']} and below 255. Exclude alignments with supplementary alignment tags, suspected chimerism, duplicates or other quality flags. A reference skip overlapping the repeat interval also excludes the pair.</li>
<li>Require at least {qc['min_anchor']} consecutive M or = bases on each side of the junction. M may include mismatches. Coordinates refer to boundaries between bases. On the negative strand, the donor has the larger coordinate.</li>
<li>Each CIGAR N denotes a candidate junction. If the read skips the repeat-containing exon, it cannot provide a paired count for that repeat. The analysis covers only reads in the panel measurement table.</li>
</ul><details><summary>Reference transcripts</summary>{sources}</details></article>
<small>Research use only · Filters apply to tables only · See QC.json for input and output verification</small>
</main><script>{JS}</script></body></html>"""
    dest.write_text(page,encoding='utf-8')
