"""Read completed reports and retained archives. No sharded table is concatenated."""
import csv
import gzip
import hashlib
import json
from concurrent.futures import ProcessPoolExecutor
from . import inputs as ip
from .inputs import key, require, sha

NAMES = ('flanks_LOCAL_ONLY.tsv.gz','read_target_projection.v0.3.3.tsv.gz','alignment_segments.tsv.gz')
DISEASE = ip.LEGACY
SCHEMA = 'rnatr-read-links-1'


def checked(path, expected=None):
    require(path.is_file() and not path.is_symlink(), 'Missing or linked '+path.name)
    data = path.read_bytes()
    if expected is not None:
        require(hashlib.sha256(data).hexdigest() == expected, 'Hash mismatch '+path.name)
    return json.loads(data)


def plan(root):
    legacy = (root/'manifest.json').exists()
    base = root if legacy else root/'read_links'
    index = base/'manifest.json'
    paths = dict(index=index)
    if not legacy:
        paths['report_qc'] = root/'QC.json'
    start = ip.stamp(paths)
    q = checked(index if legacy else paths['report_qc'])
    require(q['complete'] is True, 'Incomplete input')
    if legacy:
        require(q['schema']=='rnatr-retained-dev12-1', 'Wrong retained archive type')
        source = q
        name = DISEASE
        metadata = q['disease_files'][name]
        n = len(q['shards'])
    else:
        source = checked(index,q['read_links_sha256'])
        require(source['schema']==SCHEMA, 'Wrong read-links schema')
        name = ip.measurement_name(q['files'])
        metadata = q['files'][name]
        n = q['shards']
        require(len(source['shards']) == len(q.get('source',{}).get('inputs',[])) == n, 'Input shard count mismatch')
    require(type(n) is int and 1<=n<=512,'Bad shard count')
    paths['measurements'] = root/name
    start.extend(ip.stamp({'measurements': paths['measurements']}))
    checked_paths = paths.copy()
    require(not paths['measurements'].is_symlink() and paths['measurements'].stat().st_size==metadata['bytes']
            and sha(paths['measurements'])==metadata['sha256'], 'Panel measurement table mismatch')
    folders = {f'shard_{i:03d}' for i in range(n)}
    require({p.name for p in base.glob('shard_*')}==folders, 'Missing or surplus shard')
    jobs=[]
    for i,name in enumerate(sorted(folders)):
        folder = base/name
        require(not folder.is_symlink(), 'Linked shard')
        if legacy:
            rec = source['shards'][i]
            require((rec['index'],rec['folder'])==(i,name), 'Retained shard order mismatch')
            digest = rec['manifest_sha256']
        else:
            digest = source['shards'][name]
        m = folder/'manifest.json'
        header = checked(m,digest)
        require(header['index']==i and header['schema']==SCHEMA and header['joins']==source['joins']
                and set(header['files'])==set(NAMES), 'Unexpected shard manifest')
        meta=header['files']
        if not legacy:
            require(header['binding']=='MEASUREMENT_SHA256','Missing measurement binding')
            for field,file in zip(('projection','alignment'),NAMES[1:]):
                require(q['source']['inputs'][i][field]==meta[file]['sha256'],'Source fingerprint mismatch')
        jobs.append((folder,digest,meta))
        paths[name]=m
        paths.update({name+'/'+fn:folder/fn for fn in NAMES})
    require(start==ip.stamp(checked_paths),'Input changed during planning')
    return paths, jobs, q, ('RETAINED_LINKS' if legacy else 'RC2_LINKS')


def pick(path, meta, required, field, ids):
    """Skip decoding wide, unrelated records. The tables use one physical line per row."""
    require(path.is_file() and not path.is_symlink() and path.stat().st_size==meta['bytes']
            and sha(path)==meta['sha256'], 'Stored file mismatch '+path.name)
    fields = ip.BASE+required
    wanted={k.encode() for k in ids}
    with gzip.open(path,'rb') as fp:
        raw=fp.readline()
        require(hashlib.sha256(raw).hexdigest()==meta['header_sha256'],'Header hash mismatch')
        header=raw.decode('utf-8-sig').rstrip('\r\n').split('\t')
        require(len(header)==len(set(header)) and set(fields)<=set(header),'Missing or duplicate columns')
        idx=header.index(field)
        for line in fp:
            part=line.split(b'\t',idx+1)
            if len(part)<=idx:
                raise ValueError('Truncated retained row')
            if part[idx].strip(b'"\r\n') not in wanted and b'"' not in line[:96]:
                continue
            cells=next(csv.reader([line.decode('utf-8')],delimiter='\t',strict=True))
            require(len(cells)==len(header),'Bad retained record')
            if cells[idx] in ids:
                yield dict(zip(header,cells))


def _worker(param):
    csv.field_size_limit(max(csv.field_size_limit(),1 << 28))
    spec, targets = param
    folder,digest,meta=spec
    require(sha(folder/'manifest.json')==digest,'Shard manifest changed')
    def collect(which,fields,field,ids):
        name=NAMES[which]
        return pick(folder/name,meta[name],fields,field,ids)
    fc={}
    for r in collect(0,ip.CALL+['best_alignment_class'], 'target_source',{'STRchive'}):
        if r['target_region_id'] not in targets:
            continue
        k=key(r,'evidence_id')
        require(k not in fc,'Duplicate retained primary evidence')
        fc[k]={f:r[f] for f in ip.BASE+ip.CALL+['best_alignment_class']}
        fc[k].update({f:r[f] for f in ('gap_start','gap_end') if f in r})
    def exact(which,fields,field,wanted):
        out={}
        for r in collect(which,fields,field,{k[-1] for k in wanted}):
            k=key(r,field)
            if k in wanted:
                require(k not in out,'Ambiguous retained '+field)
                out[k]={f:r[f] for f in fields+ip.BASE}
        require(len(out)==len(wanted),'Incomplete retained '+field)
        return out
    proj=exact(1,ip.PROJ,'projection_id',{key(r,'projection_id') for r in fc.values()})
    al=exact(2,ip.ALN,'alignment_id',{key(r,'best_alignment_id') for r in proj.values()})
    data={}
    for k,r in fc.items():
        p=proj[key(r,'projection_id')]
        require(p['best_alignment_class']==r['best_alignment_class'],'Alignment class mismatch')
        data[k]=(r,p,al[key(p,'best_alignment_id')])
    return data


def iterate(ms,catalog,jobs,nworkers):
    """Each primary observation must have one match in exactly one shard."""
    out={}
    read_shards={}
    params=[(job,set(catalog)) for job in jobs]
    with ProcessPoolExecutor(max_workers=min(nworkers,len(jobs))) as pool:
        for i, data in enumerate(pool.map(_worker,params)):
            for k,row in data.items():
                require(k in ms and k not in out,'Extra or duplicate retained panel observation')
                require(read_shards.setdefault(k[:3],i)==i,'Read occurs in more than one shard')
                out[k]=row
            if i==0 or (i+1)%12==0 or i+1==len(jobs):
                print('Shards checked',str(i+1)+'/'+str(len(jobs)), 'Panel measurement rows', len(out),flush=True)
    require(len(ms)==len(out),'Unlinked panel observations')
    for k,m in ms.items():
        c,p,a=out[k]
        yield from ip.combine({k:m},{k:c},{key(c,'projection_id'):p},{key(p,'best_alignment_id'):a},catalog)
