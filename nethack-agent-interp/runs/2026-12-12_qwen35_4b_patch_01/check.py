"""Reconstruct the score tables from stored raw records with Python's standard library."""
from pathlib import Path
import hashlib
import json
import math
import struct
import sys

RUN = Path(__file__).resolve().parent
ROOT = RUN.parents[2]
M = json.loads((RUN/'run-manifest.json').read_bytes())
OLD = RUN.parent/M['baseline_run_id']
TENSOR = RUN/'outputs/vectors.safetensors'
DIR = {'north':'south','south':'north','east':'west','west':'east'}
STAGES = (8,16,24,28,32)

def rows(p):
    return [json.loads(r) for r in p.read_text().splitlines()]

def check_artifacts():
    assert M['status']=='complete'
    for f in M['inputs']+M['outputs']:
        p=ROOT/f['path']
        if p==TENSOR and not p.exists() and '--vectors' not in sys.argv:
            continue
        b=p.read_bytes()
        assert len(b)==f['bytes'] and hashlib.sha256(b).hexdigest()==f['sha256'],p
    idx=json.loads((RUN/'outputs/vector-index.json').read_bytes())
    names={f's{i:02d}_o{site}_L{layer}' for i in range(1,9) for site in (10,16) for layer in STAGES}
    assert idx.keys()==names
    if not TENSOR.exists():
        return 'unavailable'
    raw=TENSOR.read_bytes()
    offset=8+struct.unpack('<Q',raw[:8])[0]
    header=json.loads(raw[8:offset])
    assert not header.pop('__metadata__',{})
    assert header.keys()==names
    used=[]
    for name,row in header.items():
        assert row['shape']==idx[name]['shape']==[1,1,2560] and row['dtype']=='BF16'
        start,end=row['data_offsets']
        used+=list(range(start,end,2))
        assert end-start==5120
        values=struct.unpack('<2560H',raw[offset+start:offset+end])
        numbers=[struct.unpack('<f',struct.pack('<I',v<<16))[0] for v in values]
        assert math.isclose(math.sqrt(sum(x*x for x in numbers)),idx[name]['norm'],rel_tol=1e-5)
    assert sorted(used)==list(range(0,len(raw)-offset,2))
    return 'verified'

def check():
    print('Tensors:',check_artifacts())
    old={r['id']:r for r in rows(OLD/'outputs/decisions.jsonl')}
    key=json.loads((OLD/'inputs/directions-key.json').read_bytes())
    ids=M['generation']['direction_token_ids']
    base={}
    raw=rows(RUN/'outputs/records.jsonl')
    records={(r['case'],r['layer'],r['condition']):r for r in raw}
    assert len(records)==len(raw)==168 and key.keys()==old.keys() and len(key)==8
    def top(r):
        return r['top'],r['top_id'],r['logits'],r['ln_p']
    def margin(r):
        d=key[r['case']]['direction']
        return r['logits'][DIR[d]]-r['logits'][d]
    for item in records.values():
        assert set(item['logits'])==set(item['ln_p'])==set(DIR)
        assert item['top_id']==ids[item['top']]
        for name in ('logits','ln_p'):
            assert all(math.isfinite(z) for z in item[name].values())
            assert item[name][item['top']]==max(item[name].values())
        assert len({item['logits'][d]-item['ln_p'][d] for d in DIR})==1
    differences=[]
    for i,r in old.items():
        b=base[i]=records[i,None,'base']
        assert b['hits']==0 and b['top_id']==r['output_ids'][16]==ids[r['action']]
        assert r['output_ids'][:16]==old['s01']['output_ids'][:16]
        assert r['output_ids'][9]==r['output_ids'][15]==198
        orig=r['direction_tokens'][0]
        assert orig['output_index']==16
        differences.extend([abs(b['ln_p'][d]-orig['ln_p'][d]) for d in DIR])
    print('Baseline, exact historical scores and max absolute difference:',differences.count(0),max(differences))
    print('Layer condition increased changed changed_to_mirror_choice changed_to_mirror_label mean_margin_change')
    for depth in STAGES:
        for cond in ('mirror','self','earlier','same'):
            shifts=[]
            flips=to_peer=to_key=0
            for i,k in key.items():
                opposite,=[j for j,v in key.items() if j!=i and v['pair']==k['pair']]
                same,=[j for j,v in key.items() if j!=i and v['direction']==k['direction']]
                p=records[i,depth,cond]
                assert p['hits']==1 and p['position']==(10 if cond=='earlier' else 16)
                src={'mirror':opposite,'earlier':opposite,'same':same,'self':i}[cond]
                assert p['source']==src
                if cond=='self' or depth==32:
                    assert top(p)==top(base[i if cond=='earlier' else src])
                shifts.append(margin(p)-margin(base[i]))
                if base[i]['top']!=p['top']:
                    flips+=1
                    to_peer+=int(p['top']==base[opposite]['top'])
                    to_key+=int(p['top']==key[opposite]['direction'])
                if depth==24 and cond=='mirror':
                    print(i,base[i]['top'],p['top'],margin(base[i]),margin(p),shifts[-1])
            print(depth,cond,sum(x>0 for x in shifts),flips,to_peer,to_key,sum(shifts)/8)
    print('PASS',len(records),'observations')

if __name__=='__main__':
    if not __debug__:sys.exit('Enable assertions.')
    check()
