#!/usr/bin/env python3
"""Download pinned official COMET weights and XLM-R config/tokenizer only."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
from huggingface_hub import HfApi, hf_hub_download


def digest(p,kind='sha256'):
    h=hashlib.new(kind)
    if kind=='sha1':h.update(f'blob {p.stat().st_size}\0'.encode())
    with p.open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    return h.hexdigest()


def main():
    experiment=Path(__file__).resolve().parents[1]
    receipt=experiment/'resources/comet_download_20260922.local.json'
    if receipt.exists():raise ValueError('Receipt already exists; do not overwrite')
    root=Path.home()/'Models/metrics';api=HfApi();records=[]
    repositories=[('Unbabel/wmt22-comet-da','2760a223ac957f30acfb18c8aa649b01cf1d75f2','wmt22-comet-da',None),
                  ('FacebookAI/xlm-roberta-large',None,'xlm-roberta-large-tokenizer',{'config.json','tokenizer.json','tokenizer_config.json','sentencepiece.bpe.model','special_tokens_map.json','README.md'})]
    for repo,revision,folder,names in repositories:
        info=api.model_info(repo,revision=revision,files_metadata=True,token=False)
        for f in info.siblings:
            if names is not None and f.rfilename not in names:continue
            print(json.dumps({'downloading':repo+'/'+f.rfilename,'revision':info.sha,'bytes':f.size}),flush=True)
            p=Path(hf_hub_download(repo,f.rfilename,revision=info.sha,local_dir=root/folder,token=False))
            expected=f.lfs.sha256 if f.lfs else f.blob_id
            actual=digest(p,'sha256' if f.lfs else 'sha1')
            if actual!=expected or p.stat().st_size!=f.size:raise ValueError('Remote digest/size mismatch: '+str(p))
            records.append({'repo':repo,'revision':info.sha,'file':f.rfilename,'path':str(p),'bytes':f.size,'sha256':digest(p),'remote_digest':expected,'verified':True})
    receipt.write_text(json.dumps({'utc':datetime.now(timezone.utc).isoformat(),'files':records,'pretrained_encoder_weights':'NOT_DOWNLOADED; encoder weights are inside COMET checkpoint','total_bytes':sum(r['bytes'] for r in records)},indent=2)+'\n')
    print(json.dumps({'status':'DOWNLOADED_HASH_VERIFIED','receipt':str(receipt),'files':len(records)}),flush=True)

if __name__=='__main__':main()
