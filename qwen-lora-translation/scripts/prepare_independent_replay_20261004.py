"""Select unchanged, training-only original targets for independent replay."""
import hashlib
import json
import random
import re
import shutil
import unicodedata
from collections import Counter
from pathlib import Path
from critical_spans_v2_20260928 import matched_target_spans
from replay_pilot_support_20260927 import ROOT, read, read_jsonl, save, item, utc

OLD = ROOT/'data/prepared/ek2-expanded-sft-v2-lore-ui'
PAIR = ROOT/'data/prepared/ek2-coverage-preference-v2-20261003/preference-pairs.json'
NEW = ROOT/'data/prepared/ek2-independent-replay-20261004'
QUEUE = ROOT/'reports/independent-replay-queue-20261004'
EXCLUDED = {
    'EK2-0599b613c32574451e57':'no longer possible changed to unlikely; prior source-reviewed exclusion retained',
    'EK2-65c3aaff0678c8028a18':'accumulating wisdom and experience changed to 演算智慧与试验; prior exclusion',
    'EK2-d77532cceb36c8399349':'under46 changed to equivalent46; prior exclusion',
    'EK2-4ac5a4af1d47d561e46d':'festival games/rewards omitted; prior exclusion',
    'EK2-06009d3f0bce96ca69ca':'你们民 surface typo and awkward subject; exclude from strict retention pilot without rewriting',
    'EK2-85ea908828e869007035':'ominous storm typo and eldritch-incantation information omitted',
    'EK2-88e7fa4b587258ae2a3a':'goading with victor light attacks assigned to foe in reference; actor ambiguity',
    'EK2-f582fd446b455d83f87a':'lost tribe of our people collapsed into our people; group relation ambiguity',
    'EK2-4dbb1f21e9b74b8326c2':'practically never diplomats made absolute no diplomats; strict retention pilot exclusion',
    'EK2-2ce810f57f30447a0fb0':'any corpse sufficient for testing condition not explicitly retained',
    'EK2-cd844aa1834c38ed57db':'reference joins journey-delay and alternative awkwardly; game viewpoint unresolved',
    'EK2-2517d74665eeeddca290':'verse adaptation may be valid creative localization but unsuitable as literal-retention anchor without context',
    'EK2-b49051820d2b90ef4cf1':'never equal our betters softened to someone always better; relation/scope uncertain',
    'EK2-99c5b0e18602953639e9':'respective half of same province changed to respective province',
    'EK2-85785acefe9d10ccbc68':'Vthardenzel/Vvardenfell endonym equivalence needs project context, not certified error',
    'EK2-b7165f142ff3d7b42ca6':'hands move while murmuring changed to hands chanting; GetHerHis|E also changed; unsuitable literal retention anchor',
    'EK2-fd191414c24d38361579':'reference includes occupations/religions sentence absent in supplied source; exclude unverified version mismatch',
    'EK2-33cbd3ce63167193d3a5':'Thousand-Strong rendered as Sedor tribe; named-entity equivalence unresolved, not certified error',
    'EK2-c451a7e5343dd228e044':'rarely moves from refuge lacks 从 in reference; unfathomably huge rendered with mystery interpretation',
    'EK2-9137d127cc591a9b4d4f':'if I have to rendered if so; necessity-condition needs gameplay context, not certified error',
}


def priority(row):
    return hashlib.sha256(('independent-replay44-20261004:'+row['segment_id']).encode()).hexdigest()


def select():
    rows = read_jsonl(OLD/'canonical/train_sft.jsonl')
    assert len(rows) == 6928 and item(OLD/'canonical/train_sft.jsonl')['sha256'] == '4957f1a525bd2afa6d230f1f63e3b583ba962dfdfc822185c818a095ca0cd3f3'
    pairs = read(PAIR)
    ids={p['segment_id'] for p in pairs};groups={p['group_id'] for p in pairs}
    usable=[r for r in rows if r['segment_id'] not in ids|set(EXCLUDED) and r['leakage_group_id'] not in groups]
    features={r['segment_id']:matched_target_spans(r['source'],r['target']) for r in usable}
    picked=[];seen=Counter()
    def take(pop,k,tag):
        count=0
        for r in sorted(pop,key=priority):
            if count==k:break
            if seen[r['leakage_group_id']]>=2:continue
            picked.append((r,tag));seen[r['leakage_group_id']]+=1;count+=1
        assert count==k,(tag,count)
    icons=[r for r in usable if any(s['kind']=='icon' for s in features[r['segment_id']])]
    icon_ids={r['segment_id'] for r in icons}
    take(icons,12,'icon')
    take([r for r in usable if r['segment_id'] not in icon_ids and features[r['segment_id']] and 8<=len(r['source'].split())<=120],10,'other_structure')
    ordinary=[r for r in usable if not features[r['segment_id']] and 8<=len(r['source'].split())<=160]
    take([r for r in ordinary if len(r['source'].split())>=80],6,'ordinary_long')
    chosen={r['segment_id'] for r,_ in picked}
    take([r for r in ordinary if r['segment_id'] not in chosen],16,'ordinary')
    assert len(picked)==44 and len({r['segment_id'] for r,_ in picked})==44
    return picked,rows,features


def main():
    picked,rows,features=select()
    assert not NEW.exists() and not QUEUE.exists()
    QUEUE.mkdir();NEW.mkdir()
    reviews=[{'segment_id':r['segment_id'],'group_id':r['leakage_group_id'],'category':tag,'source':r['source'],'target':r['target'],
        'exact_matched_spans':features[r['segment_id']],'assistant_review':'PENDING','human_gold':False} for r,tag in picked]
    byid={r['segment_id']:r for r in rows}
    save(QUEUE/'selection-candidates.json',{'utc':utc(),'status':'SOURCE_REVIEW_PENDING','rows':reviews,
        'pool':item(OLD/'canonical/train_sft.jsonl'),'preference_data':item(PAIR),
        'quotas':{'icon':12,'other_structure':10,'ordinary_long':6,'ordinary':16},
        'group_cap':2,'selection':'SHA priority, training-pool only; exclusions source-reviewed, no model-score selection',
        'exclusions':[{'segment_id':sid,'reason':reason,'source':byid[sid]['source'],'target':byid[sid]['target'],
            'assistant_judgment_not_human_gold':True} for sid,reason in EXCLUDED.items()],
        'targets_rewritten':False,'challenge_opened':False},exclusive=True)
    print(json.dumps(reviews,ensure_ascii=False,indent=2))


def finalize():
    """Called only after the assistant has read every selected full source/target."""
    assert (QUEUE/'selection-candidates.json').exists()
    assert not (NEW/'replay-examples.json').exists()
    picked,pool,features=select()
    original_messages=read_jsonl(OLD/'training/sft/train.jsonl')
    index={r['segment_id']:i for i,r in enumerate(pool)}
    rows=[r for r,_ in picked]
    messages=[original_messages[index[r['segment_id']]] for r in rows]
    def jsonl(path,data):
        path.parent.mkdir(parents=True,exist_ok=True)
        with path.open('x') as f:
            for value in data:f.write(json.dumps(value,ensure_ascii=False,allow_nan=False)+'\n')
    jsonl(NEW/'canonical/train_sft.jsonl',rows)
    jsonl(NEW/'training/sft/train.jsonl',messages)
    for src,dst in [('canonical/valid.jsonl','canonical/valid.jsonl'),('training/sft/valid.jsonl','training/sft/valid.jsonl'),('prompt.json','prompt.json')]:
        (NEW/dst).parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(OLD/src,NEW/dst)
    from transformers import AutoTokenizer
    from sft_support import serialize_data
    tok=AutoTokenizer.from_pretrained('/home/researcher/Models/mlx/Qwen3.5-4B-MLX-4bit',local_files_only=True)
    tokenized=serialize_data(NEW,tok,'train_sft')
    assert len(tokenized)==44
    syntax=re.compile(r'@[A-Za-z_0-9]+!|\$[^$\n]+\$|\[[^\]\n]+\]')
    notes={
        'EK2-9c4276ffad517bc49bf7':'Original adds 像其他文化一样 as contextual explanation; condition and functional literals retained; not a certified literal gold.',
        'EK2-73ac9c30669a79e67d92':'Short project slogan kept as original style; no new rewrite or literal-quality certification.',
        'EK2-837d80348490d9007342':'Pronoun bracket is excluded by existing non-pronoun cue extractor but full literal counter matches; ordinary category is a selection cue, not semantic absence of variables.',
        'EK2-cebe1ddd6a8323d066b0':'All rash, blood, indiscriminate victim contrasts, distance and approaching threat checked; metaphors follow original target.',
        'EK2-f8f29db6b5fe63642932':'graceful/passsionate retained as 优雅多情; no supplied gameplay evidence needed for visible assertion.',
    }
    reviews=[]
    for (r,category),msg,t in zip(picked,messages,tokenized):
        assert r['synthetic'] is False and msg['messages'][-1]['content']==r['target']
        assert Counter(syntax.findall(r['source']))==Counter(syntax.findall(r['target'])),r['segment_id']
        assert r['source'] in msg['messages'][1]['content']
        reviews.append({'segment_id':r['segment_id'],'group_id':r['leakage_group_id'],'category':category,
            'source':r['source'],'target':r['target'],'exact_matched_spans':features[r['segment_id']],
            'assistant_review':'FULL_SOURCE_TARGET_READ_NO_CLEAR_EXCLUSION_IN_VISIBLE_TEXT',
            'review_note':notes.get(r['segment_id'],'Visible main propositions, actor/condition cues and supplied functional literals checked; original project target retained.'),
            'human_gold':False,'target_rewritten':False})
    pairs=read(PAIR)
    random.Random(42).shuffle(tokenized)
    save(NEW/'replay-examples.json',tokenized,exclusive=True)
    def norm(s):return re.sub(r'\s+',' ',unicodedata.normalize('NFKC',s).casefold()).strip()
    blocked={
        'preference44':[{'segment_id':p['segment_id'],'group_id':p['group_id'],'source':p['source']} for p in pairs],
        'dev200':[{'segment_id':r['segment_id'],'group_id':r['leakage_group_id'],'source':r['source']} for r in read_jsonl(OLD/'canonical/valid.jsonl')],
        'exposed_regression300':read_jsonl(ROOT/'runs/2026-09-27_independent_test300_01/inputs/prompts.jsonl'),
    }
    audits={}
    selected_ids={r['segment_id'] for r in rows};selected_groups={r['leakage_group_id'] for r in rows};selected_sources={norm(r['source']) for r in rows}
    assert len(selected_ids)==len(selected_sources)==44
    for name,pop in blocked.items():
        audits[name]={'id_overlap':sorted(selected_ids&{r['segment_id'] for r in pop}),
            'group_overlap':sorted(selected_groups&{r['group_id'] for r in pop}),
            'normalized_source_overlap':sorted(selected_sources&{norm(r['source']) for r in pop})}
        assert not any(audits[name].values()),(name,audits[name])
    byid={r['segment_id']:r for r in pool}
    report={'status':'PASS_SCOPED_DATA_ISOLATION_NOT_HUMAN_GOLD','utc':utc(),'rows':reviews,
        'input_pool':item(OLD/'canonical/train_sft.jsonl'),'original_messages':item(OLD/'training/sft/train.jsonl'),
        'preference_data':item(PAIR),'candidate_review1':item(QUEUE/'selection-candidates.json'),
        'quotas':dict(Counter(c for _,c in picked)),'group_cap':2,'groups':len(selected_groups),
        'isolation':audits,'selection':'SHA priority within previously authorized SFT pool, assistant-visible-source exclusions; no candidate metric selection',
        'exclusions':[{'segment_id':sid,'reason':reason,'source':byid[sid]['source'],'target':byid[sid]['target'],'assistant_judgment_not_human_gold':True} for sid,reason in EXCLUDED.items()],
        'token_counts':{'replay_supervised':sum(t['target_tokens'] for t in tokenized),'max_complete_sequence':max(len(t['tokens']) for t in tokenized),'rows':44,'EOS_included':True},
        'targets_rewritten':False,'challenge_opened':False,
        'limitations':['Original source-export revision match remains unverified; visible mismatches excluded, not a complete provenance certification.','Source grouping is an inherited heuristic, not a proof of no semantic overlap.','Exact syntax counters and assistant reading do not certify translation quality.','Replay is disjoint from DPO pairs, not unseen by the parent SFT model; 44 examples are a pilot, not full domain coverage.']}
    save(NEW/'review-and-isolation.json',report,exclusive=True)
    print(json.dumps({k:v for k,v in report.items() if k not in ['rows','exclusions']},ensure_ascii=False,indent=2))


if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--finalize',action='store_true');a=p.parse_args()
    finalize() if a.finalize else main()
