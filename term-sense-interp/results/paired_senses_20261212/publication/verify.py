"""Run in the original bilingual study checkout, with the project's Python.
Uses cached tokenizers only. Never rewrites the local design lock or the data.
"""
from pathlib import Path
from contextlib import redirect_stdout
from io import StringIO
import json, os, re, sys, tempfile, subprocess
from audit import HERE, BASE, run, load, read, check

sys.path.insert(0, str(BASE))
os.environ.update(HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1", TOKENIZERS_PARALLELISM="false")
import analyze, sensitivity, validate, crosscheck, referee_checks

def verify_appendix():
    """Reconstruct prompts independently, using printed records and the locked test inputs."""
    appendix=(HERE/'manuscript/appendix.tex').read_text()
    table=(HERE/'manuscript/examples.tex').read_text()
    rendered=[]
    for block in re.findall(r'\\begin\{quote\}(.*?)\\end\{quote\}',appendix,re.DOTALL):
        lines=[]
        for raw in block.splitlines():
            if raw.startswith((r'\begin',r'\end',r'\small')) or not raw.strip():
                continue
            lines.append(re.sub(r'\\cn\{([^}]+)\}', r'\1',raw.removesuffix(r'\\')))
        rendered.append(lines)
    word,query,whole,tail=rendered
    label=re.search(r'prepends \\cn\{([^}]+)\}',appendix)[1]
    check(query[:2]==[tail[3],'level'] and len(tail)==5, 'typeset mage example')
    records={}
    for n,s,t in re.findall(r'^(\d+) & (.+?) & \\cn\{(.+?)\}',table,re.M):
        term=re.search(r'\\emph\{(\w+)\}',s)[1]
        plain=s.replace(r'\emph{'+term+'}',term)
        records[int(n)]=[plain,term,query[2]+t]
    check(len(records)==12,'demonstration table')
    a=list(range(1,9))
    b=[6,7,1,4,8,2,5,3]
    order={(1,'A'):a,(1,'L'):a,(1,'B'):a[:4]+[9,10]+a[6:],
           (2,'A'):b,(2,'B'):[6,11,12]+b[3:]}
    items={c['id']:c for c in read('sentences.jsonl')}
    for model in ('qwen','yi'):
        for p in read(model+'_inputs.jsonl'):
            item=items[p['id']]
            demos=[line for n in order[p['pack'],p['kind']] for line in records[n]]
            if p['task']=='word':
                start=([label] if p['kind']=='L' else [])+[''.join(word)]
                end=[item['source'],item['term'],query[2]]
            else:
                start=[''.join(whole)]
                end=[*tail[:3],item['source'],tail[-1]]
            check('\n'.join(start+demos+end)==p['prompt'], 'Appendix A mismatch '+model+' '+p['id'])
            if p['task']=='word' and p['kind']=='A' and p['pack']==1 and item['source']==query[0]:
                positions=(p['demos'],p['sentence'],p['target'],p['cue'],p['control'],len(p['ids'])-1)
                expected=([17,159],[159,167],[160],[163],[162],173) if model=='qwen' else (
                          [19,173],[173,183],[174],[177,178],[176,179],189)
                check(positions==expected, 'mage token positions '+model)

def verify_gear():
    # The two panels use x=143+9*margin. Check open, filled and equal-shift markers.
    graph=(HERE/'manuscript/gear.tex').read_text()
    rows={(x['id'][-1],x['arm']):x for x in read('qwen_run01/records.jsonl')
          if x['id'].startswith('27-1') and x['pack']==1 and x['condition']=='clean' and x['task']=='word'}
    avg=sum(rows[s,'B']['margin']-rows[s,'A']['margin'] for s in 'GO')/2
    check(avg==4.1875,'gear shift')
    for s,y in (('G',56),('O',35)):
        a,b=(rows[s,c]['margin'] for c in 'AB')
        for number,height,mark in [(a,y,r'\circle{5}'),(b,y,r'\circle*{5.5}'),(a+avg,y-5,r'\line(0,1){10}')]:
            check(r'\put('+str(143+9*number)+','+str(height)+'){'+mark+'}' in graph, 'gear marker '+s)

def verify():
    check(__debug__,"Python optimization would suppress checks")
    verify_appendix()
    verify_gear()
    diagnostics=json.loads(json.dumps(referee_checks.run()))
    check(diagnostics==load('publication/referee_checks.json'), 'referee_checks.json')
    shared=diagnostics['common_baseline']
    check((shared['eligible'],shared['pairs'],shared['nouns'])==(44,24,15), 'joint misses')
    check(shared['overlap']==[['gear',2,1],['suit',1,1],['suit',1,2]], 'coincident gains')
    for m,nterms,shift,mask_pairs,ntok,d1,d2 in [
            ('qwen',27,(0.90,0.50,1.31),(10,13,7,7),75,13.01,11.01),
            ('yi',28,(0.64,0.12,1.25),(8,9,3,3),80,5.99,4.27)]:
        out=diagnostics[m]
        check(out['remaining_terms']==nterms and tuple(round(x,2) for x in out['remaining_margin_interaction'])==shift,
              'prefix exclusion '+m)
        check(tuple(out['mask_counts'][op][a]['pairs'] for op in ('reference','mask') for a in 'AB')==mask_pairs,
              'mask counts '+m)
        d=out['distances']['GO']
        check((d['n'],round(d['cue'],2),round(d['control'],2))==(ntok,d1,d2), 'swap size '+m)
    check([round(x,3) for x in diagnostics['yi']['cue_control']['omitted']['level']]==[.059,-.003,.132],
          'Yi without level')
    letters=diagnostics['yi']['latin_letter_check']
    check(not diagnostics['qwen']['latin_letter_check']['outputs'] and
          sorted(z['answer'] for z in letters['outputs'])==['BOSS','bug','bug'] and
          all(z['item'].endswith('G') and z['pack']==1 and z['arm']=='B' and z['specialist']==1
              for z in letters['outputs']), 'Latin-letter answers')
    check(letters['counts']=={'A':dict(G=71,O=11,pairs=57),'B':dict(G=78,O=12,pairs=62)} and
          [round(100*x,1) for x in letters['D']+letters['paired_change']]==[5.,-3.3,13.3,4.2,-4.2,12.5],
          'alternative Latin-letter scoring')
    with redirect_stdout(StringIO()):
        results=run()
        crosscheck.main()
        combined, contrasts, probes = {},[],[]
        for m in ('qwen','yi'):
            check(validate.validate(m, m+'_run01') == load(m+'_run01/checks.json'), 'tokenizer or intervention mismatch')
            combined[m],words,ops = analyze.calc(m)
            contrasts.extend(words)
            probes.extend(ops)
        check(combined==load('estimates.json'),'estimates.json')
        check(sensitivity.sensitivity()==load('sensitivity.json'),'sensitivity.json')
        with tempfile.TemporaryDirectory() as tmpdir:
            for filename, rows in [('word_contrasts.csv', contrasts), ('interventions.csv', probes)]:
                dest=Path(tmpdir)/filename
                analyze.writecsv(dest,rows)
                check(dest.read_bytes()==(BASE/filename).read_bytes(),filename)
        table=subprocess.check_output([sys.executable,'-B',str(BASE/'paper/figure.py')]).decode()
        check(table.strip()==(HERE/'manuscript/terms.tex').read_text().strip(),'per-term figure')
    overlap=results['same_pair_same_pack']
    check((overlap['eligible_both_models'],overlap['qwen_in_eligible'],overlap['yi_in_eligible'],overlap['gains'])==(44,7,7,3),'gains for shared baseline misses')
    for model,expected in [('qwen',(66,12,3,39,23,8,1,82,5,92,6,92,8)),('yi',(52,13,5,50,30,9,2,72,12,84,11,82,11))]:
        r=results[model]
        cells=tuple(r['transition']['both'][k] for k in ('11','01','10','00'))
        e=r['gains_in_eligible']
        observed=cells+(r['eligible_both_packs'],e['pairs'],e['both_packs'])+tuple(r['positive_margins'][k] for k in ('AG','AO','BG','BO','equal_shiftG','equal_shiftO'))
        check(observed==expected,'event counts '+model)
    print("PASS | 9 locked files | 1280 prompt/token reconstructions | 2240 rows | 2 blinded packets")
    print("PASS | Appendix A prompts and positions, gear markers, Latin-letter alternative")
    print("PASS | prefix exclusions, common misses, leave-one-out, intervention counts and distances")
    print("PASS | estimates, sensitivity, both CSVs, terms figure, transition counts and equal shifts")
if __name__ == '__main__':
    verify()
