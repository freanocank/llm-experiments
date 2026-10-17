"""Independent, read-only result checks and derived tables, outside run-bound code."""
from pathlib import Path
import json,hashlib,collections,csv,statistics,math,datetime
ROOT=Path(__file__).resolve().parents[2]; BASE=ROOT/'results/completion'
def read(p): return [json.loads(x) for x in p.read_text().splitlines() if x.strip()] if p.exists() else []
def digest(x): return hashlib.sha256(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    plan=json.loads((BASE/'plan.json').read_text()); audits=[]; curves=[]; primary=[]; pairs=[]
    excluded={'burst','push','flash','skip','tempo','drop','lock','life'}
    for j in plan:
        p=ROOT/j['output']; mp=p.with_suffix('.run.json'); rs=read(p)
        result={'name':j['name'],'file':j['output'],'rows':len(rs),'status':'not_complete','checks':{}}
        if not mp.exists(): audits.append(result); continue
        m=json.loads(mp.read_text()); result['manifest_state']=m['status']; result['signature']=m['signature']
        if m['status']!='complete': audits.append(result); continue
        identity=m['identity']; fields=identity['key_fields']; keys=[tuple(r[f] for f in fields) for r in rs]
        checks=result['checks']; checks['manifest_signature']=digest(identity)==m['signature']
        checks['unique_keys']=len(keys)==len(set(keys)); checks['exact_expected_coverage']=set(keys)=={tuple(k) for k in identity['expected_keys']}
        checks['plan_count']=len(rs)==j['expected_keys']
        source_dir=BASE/'code' if identity['entrypoint']=='score_candidates.py' else ROOT/'scripts'
        checks['source_hashes']=all((source_dir/f).exists() and sha(source_dir/f)==h for f,h in identity['sources_sha256'].items())
        checks['dependency_hashes']=all(sha(ROOT/'scripts'/f)==h for f,h in identity['settings'].get('dependencies',{}).items())
        checks['local_model']=Path(identity['model_path']).is_dir()
        if j['name'].startswith('score-') and 'reference' not in j['name']:
            checks['finite_scores']=all(math.isfinite(r[f]) for r in rs for f in ('margin_first_soft','margin_seq_norm','margin_word_raw'))
            checks['candidate_sum']=all(abs(r['word_logp_'+role]-sum(r[role+'_logprobs']))<1e-8 and r['n_tok_'+role]==len(r[role+'_token_ids'])==len(r[role+'_logprobs']) for r in rs for role in ('everyday','gaming'))
            checks['soft_difference']=all(abs(r['margin_first_soft']-(r['gaming_logprobs'][0]-r['everyday_logprobs'][0]))<1e-8 for r in rs)
        if '-lens-' in j['name']:
            config=json.loads((Path(identity['model_path'])/'config.json').read_text()); n=config['num_hidden_layers']
            expected=sorted(set(range(1,n+1,2))|{n})
            checks['explicit_layers']=all(r['lens_layers']==expected and len(r['margin_by_layer'])==len(expected) for r in rs)
            checks['lens_check_recorded']=all(isinstance(r.get('lens_error'),(int,float)) and math.isfinite(r['lens_error']) for r in rs)
            grouped=collections.defaultdict(list)
            for r in rs:
                if r['term'] in excluded: continue
                for L,value in zip(r['lens_layers'],r['margin_by_layer']):
                    if math.isfinite(value): grouped[(r['condition'],L)].append(value)
            for (c,L),v in grouped.items(): curves.append({'source':p.name,'condition':c,'layer':L,'n':len(v),'mean_margin':statistics.mean(v)})
        if 'i-fields-' in j['name']:
            checks['chat_span_valid']=all(r.get('term_span_status')=='ok' and isinstance(r.get('term_end'),int) and r['term_end']<=r['readout_pos'] for r in rs)
        if '-patch-' in j['name']:
            grouped=collections.defaultdict(dict)
            for r in rs: grouped[(r['term'],r['layer'])][r['mode']]=r
            modes={'term_src','term_self','term_rand_delta','term_donor_delta','term_zero'}
            checks['all_five_controls']=all(set(x)==modes for x in grouped.values())
            checks['self_zero']=all(abs(r['shift'])<=0.05 for r in rs if r['mode']=='term_self')
            checks['distance_matched']=all(abs(v[m]['interv_dist']-v['term_src']['interv_dist'])<=max(0.05*v['term_src']['interv_dist'],1e-5) for v in grouped.values() for m in ('term_rand_delta','term_donor_delta'))
            checks['final_layer_excluded']=all(not r['usable_layer'] for r in rs if r['layer']==27)
        if rs and 'margin_readout' in rs[0]:
            grouped=collections.defaultdict(list); by={}
            for r in rs:
                if r['term'] in excluded or r.get('margin_readout') is None: continue
                grouped[r['condition']].append(r['margin_readout']); by[(r['term'],r['condition'])]=r['margin_readout']
            for c,v in grouped.items(): primary.append({'source':p.name,'condition':c,'n':len(v),'mean_margin':statistics.mean(v)})
            for c1,c0,label in [('cond2_gaming','cond1_default','context'),('cond5_frame_gaming','cond4_frame_everyday','frame'),('cond6_glossary_explain','cond7_glossary_clean','condition_difference_not_copying')]:
                ts=sorted({t for t,c in by if c==c1}&{t for t,c in by if c==c0})
                vals=[by[t,c1]-by[t,c0] for t in ts]
                if vals: pairs.append({'source':p.name,'comparison':label,'n_paired_terms':len(vals),'mean_difference':statistics.mean(vals)})
        result['status']='verified' if all(checks.values()) else 'failed_verification'; audits.append(result)
    for filename,data in [('lens_curves.csv',curves),('primary_readout.csv',primary),('paired_condition_differences.csv',pairs)]:
        if data:
            with (BASE/'summaries'/filename).open('w') as f:
                w=csv.DictWriter(f,fieldnames=list(data[0]));w.writeheader();w.writerows(data)
    output={'checked_at':datetime.datetime.now().astimezone().isoformat(),'jobs':audits,'verified':sum(x['status']=='verified' for x in audits),'planned':len(audits),'failed_verification':[x['name'] for x in audits if x['status']=='failed_verification']}
    (BASE/'evidence/independent_verification.json').write_text(json.dumps(output,ensure_ascii=False,indent=2))
    print({k:v for k,v in output.items() if k!='jobs'})
if __name__=='__main__':main()
