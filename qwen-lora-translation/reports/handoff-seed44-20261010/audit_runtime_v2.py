import ast
import csv
import hashlib
import json
import os
import re
import subprocess
from pathlib import Path
from string import Template

os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1')
from transformers import AutoTokenizer
from sacrebleu import corpus_bleu, corpus_chrf

ROOT=Path('/workspace/Qwen35-4B-EK2-Research-20261010')
REPORT=Path(__file__).parent
PROJECT=REPORT.parents[1]


def read(p):
    return json.loads(p.read_text(encoding='utf-8'))


def rows(p):
    return [json.loads(l) for l in p.read_text(encoding='utf-8-sig').splitlines() if l.strip()]


def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(8*1024**2),b''):
            h.update(b)
    return h.hexdigest()


def tree_hash(p):
    return {str(x.relative_to(p)):sha(x) for x in p.rglob('*') if x.is_file()}


def main():
    tokenizer=AutoTokenizer.from_pretrained(ROOT/'model',local_files_only=True,trust_remote_code=False)
    template=read(ROOT/'prompt.json')
    original_template=PROJECT/'data/prepared/ek2-expanded-sft-v2-lore-ui/prompt.json'
    assert sha(ROOT/'prompt.json')==sha(original_template)
    canonical={r['segment_id']:r for r in rows(PROJECT/'data/prepared/ek2-real-v0.1/canonical/valid.jsonl')}
    for r in rows(ROOT/'examples/dev200.jsonl'):
        c=canonical[r['segment_id']]
        assert all(r[k]==c[k] for k in ['source','module','context','key']) and r['reference']==c['target']
    history={r['segment_id']:r for r in rows(ROOT/'historical/dev200-translations.jsonl')}
    audits=[]
    custom=[{'segment_id':'custom-001','source':'[local source string]','module':'event_other','context':'English event title'}]
    for folder,inputs in [('cpu-fp16-smoke3',rows(ROOT/'examples/smoke3.jsonl')),('mps-fp16-demo12',rows(ROOT/'examples/demo12.jsonl')),('custom-text-smoke',custom)]:
        path=ROOT/'verification'/folder
        manifest=read(path/'run.json')
        outputs=rows(path/'translations.jsonl')
        prompts=rows(path/'prompts.jsonl')
        assert manifest['status']=='COMPLETE' and manifest['completed_rows']==len(inputs)==len(outputs)==len(prompts)
        assert not any(read(path/'loading.json').values())
        same=0
        for inp,out,prompt in zip(inputs,outputs,prompts):
            assert inp['segment_id']==out['segment_id']==prompt['segment_id']
            assert inp['source']==out['source'] and inp.get('reference','')==out['reference']
            assert tokenizer.decode(out['generated_token_ids'],skip_special_tokens=False)==out['raw_text']
            assert out['translation']==out['raw_text'].strip()
            assert out['output_tokens']==len(out['generated_token_ids'])
            assert out['stop_reason']=='eos' and out['stop_token_id'] in [248044,248046]
            assert out['translation']
            messages=[{'role':'system','content':template['system']},{'role':'user','content':Template(template['user_template']).substitute(module=inp['module'],context=inp['context'],source=inp['source'])}]
            expected=tokenizer.apply_chat_template(messages,add_generation_prompt=True,tokenize=True,return_dict=False,**template['chat_template_kwargs'])
            assert prompt['messages']==messages and prompt['prompt_token_ids']==expected
            if inp['segment_id'] in history:
                same+=out['translation']==history[inp['segment_id']]['seed44_translation']
        metrics=read(path/'metrics.json')
        if all(r.get('reference') for r in inputs):
            hyp=[r['translation'] for r in outputs];refs=[[r['reference'] for r in outputs]]
            assert abs(corpus_bleu(hyp,refs,tokenize='zh').score-metrics['BLEU'])<1e-10
            assert abs(corpus_chrf(hyp,refs).score-metrics['chrF'])<1e-10
        else:
            assert metrics['BLEU'] is None and metrics['chrF'] is None
        with (path/'人工评价.csv').open(encoding='utf-8-sig',newline='') as f:
            review=list(csv.DictReader(f))
        assert len(review)==len(inputs) and all(not r['human_rating'] and not r['human_notes'] for r in review)
        audits.append({'run':folder,'rows':len(outputs),'device':manifest['device'],'dtype':manifest['dtype'],
            'all_tokens_decoded_exactly':True,'all_prompts_rebuilt_exactly':True,'reference_not_injected':True,
            'loading_clean':True,'eos':len(outputs),'caps':0,'empty':0,'same_text_as_historical_MLX':same,
            'seconds_generation_only':sum(r['seconds'] for r in outputs),
            'BLEU':metrics['BLEU'],'chrF':metrics['chrF'],'COMET':None,
            'files':tree_hash(path)})
    # Verify that an accidental repeated --output cannot damage prior ratings.
    previous=ROOT/'verification/cpu-fp16-smoke3'
    before=tree_hash(previous)
    run=subprocess.run([str(PROJECT/'.venv-eval/bin/python'),str(ROOT/'scripts/translate.py'),'--input',str(ROOT/'examples/smoke3.jsonl'),'--device','cpu','--output',str(previous)],capture_output=True,text=True)
    assert run.returncode!=0 and 'FileExistsError' in run.stderr
    assert before==tree_hash(previous)
    (REPORT/'existing-directory-protection.log').write_text(run.stdout+run.stderr)
    ast_checks=[]
    local_links=[]
    secret_flags=[]
    for p in ROOT.rglob('*'):
        assert not p.is_symlink()
        if not p.is_file(): continue
        assert '.venv' not in p.parts and 'optimizer' not in p.name
        if p.suffix=='.py':
            ast.parse(p.read_text());ast_checks.append(str(p.relative_to(ROOT)))
        if p.suffix in ['.md','.py','.sh','.ps1','.csv','.json','.jsonl','.txt','.jinja'] and p.stat().st_size<5*1024**2:
            text=p.read_text(encoding='utf-8-sig')
            assert '/home/researcher' not in text,p
            if re.search(r'(?:sk-[A-Za-z0-9]{20,}|hf_[A-Za-z0-9]{25,}|BEGIN (?:RSA |OPENSSH )?PRIVATE KEY)',text):secret_flags.append(str(p.relative_to(ROOT)))
        if p.suffix=='.md':
            for link in re.findall(r'\]\(([^)]+)\)',p.read_text()):
                if '://' in link or link.startswith('#'):continue
                target=(p.parent/link.split('#')[0]).resolve()
                assert target.exists(),(p,link)
                local_links.append(str(target.relative_to(ROOT)))
    assert not secret_flags
    result={'status':'PASS','runs':audits,'all_original_dev200_fields_and_prompt_exact':True,
        'existing_output_protection':True,'public_Python_syntax':ast_checks,'local_markdown_links_checked':len(local_links),
        'secret_scan_flags':secret_flags,'symlinks_or_venvs_or_optimizers':False,
        'CUDA_Windows_Linux_hardware_test':'NOT_RUN; receiving machine acceptance required',
        'shell_installers':'bash syntax checked; installers not executed; PowerShell reviewed but not executed on Windows',
        'no_new_training_or_API':True,'no_new_COMET':True}
    (ROOT/'verification/runtime-audit.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k!='runs'},ensure_ascii=False))


if __name__=='__main__': main()
