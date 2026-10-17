"""Validate evidence/artifact preservation, scan credentials, and make the ZIP.

No inference or network. --check-originals additionally checks the live source
files on the original workstation; omit that option on another computer.
"""
from pathlib import Path
from collections import Counter
from datetime import datetime, timezone
import argparse
import hashlib
import json
import re
import zipfile

from markdown_it import MarkdownIt

ROOT = Path(__file__).resolve().parents[1]
ZIP_NAME = '提示词调整与重复生成_资料包.zip'
RECORD_RE = re.compile(r'^#### ([ABC]\d{2}) ·.*$', re.M)


def digest(b):
    return hashlib.sha256(b).hexdigest()


def read(path):
    return json.loads(path.read_text())


def source_rows(path):
    return [json.loads(s) for s in path.read_text().splitlines() if s.strip()]


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--check-originals',action='store_true')
    args=parser.parse_args()
    indices=read(ROOT/'source_index.json')
    for item in indices:
        assert digest((ROOT/item['package_path']).read_bytes())==item['package_sha256']
        if args.check_originals:
            assert digest(Path(item['source_path']).read_bytes())==item['source_sha256'], item['source_path']
    registry=source_rows(ROOT/'derived/全量记录索引.jsonl')
    assert Counter(r['group'] for r in registry)=={'A':24,'B':8,'C':20}
    assert len({r['id'] for r in registry})==52
    source_cache={}
    for meta in registry:
        rid=meta['id']
        path=meta['source']['package_file']
        source_cache.setdefault(path,source_rows(ROOT/path))
        original=source_cache[path][meta['source']['package_line']-1]
        folder=ROOT/'records'/rid
        assert (folder/'output.saved.txt').read_text()==original['gen'],rid
        assert (folder/'prompt.actual.txt').read_text()==original['prompt'],rid
        tokens=read(folder/'token_ids.json')
        assert tokens['generated_token_ids']==original['generated_token_ids']
        assert tokens['prompt_token_ids']==original['prompt_token_ids']
        # No interior special tokens were omitted in this dataset.
        suffix=''.join(x['text'] for x in meta['removed_special_tokens'])
        assert (folder/'output.reconstructed_with_specials.txt').read_text()==original['gen']+suffix
        lines=original['gen'].split('\n')
        first=next(x for x in lines if x.strip())
        assert meta['first_line']==first
        for fragment in meta['fragments']:
            for first_line in fragment['start_lines_1based']:
                assert '\n'.join(lines[first_line-1:first_line-1+fragment['lines_per_copy']])==fragment['text']
        for copied in meta['copies']['matched_source_lines']:
            assert all(copied['source_text'] in lines[n-1] for n in copied['output_lines_1based'])
        strict=meta['loop']['longest']
        if strict:
            s,p,n=strict['start_token_0based'],strict['period_tokens'],strict['complete_repeats']
            ids=tokens['generated_token_ids']
            assert ids[s:s+p]*n==ids[s:strict['end_token_exclusive']]

    report=(ROOT/'提示词调整与重复生成_补测材料.md').read_text()
    matches=list(RECORD_RE.finditer(report))
    expected=['A01','A03','A13','A14','A15','A07','A08','A09','A22','A23','A24']
    assert [m.group(1) for m in matches]==expected
    md=MarkdownIt('commonmark')
    for i,match in enumerate(matches):
        rid=match.group(1)
        segment=report[match.end():matches[i+1].start() if i+1<len(matches) else len(report)]
        blocks=[t.content for t in md.parse(segment) if t.type=='fence']
        folder=ROOT/'records'/rid
        for name in ['task.txt','output.saved.txt']:
            text=(folder/name).read_text()
            assert text+('' if text.endswith('\n') else '\n') in blocks,(rid,name)
        if (folder/'messages.reconstructed.json').exists():
            prompt=(folder/'prompt.actual.txt').read_text()
            assert prompt in blocks
            messages=read(folder/'messages.reconstructed.json')['messages']
            assert any(t.info=='json' and json.loads(t.content)==messages for t in md.parse(segment) if t.type=='fence')
    links=re.findall(r'\]\((records/[ABC]\d{2}/完整证据\.md)\)',report)
    assert len(links)==52 and all((ROOT/p).is_file() for p in links)
    source_files_before={x['package_path']:digest((ROOT/x['package_path']).read_bytes()) for x in indices}

    patterns={
        'private_key': re.compile(r'-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----'),
        'openai_key': re.compile(r'\bsk-(?:proj-)?[A-Za-z0-9_-]{24,}'),
        'huggingface_key': re.compile(r'\bhf_[A-Za-z0-9]{24,}'),
        'github_key': re.compile(r'\b(?:ghp_|github_pat_)[A-Za-z0-9_]{24,}'),
        'aws_access_key': re.compile(r'\bAKIA[A-Z0-9]{16}\b'),
        'bearer_value': re.compile(r'(?i)Bearer\s+[A-Za-z0-9_-]{24,}'),
        'credential_url': re.compile(r'https?://[^\s/:]+:[^\s/@]+@'),
        'literal_secret': re.compile(r'''(?i)["'](?:api_key|apikey|access_token|client_secret|password)["']\s*[:=]\s*["'][A-Za-z0-9_./+=-]{12,}["']'''),
    }
    excluded={'资料包验收.json','FILES.sha256.json',ZIP_NAME}
    files=[p for p in ROOT.rglob('*') if p.is_file() and p.name not in excluded and '__pycache__' not in p.parts]
    findings=[]
    for p in files:
        assert not p.is_symlink(),p
        assert p.suffix in {'.json','.jsonl','.py','.txt','.md','.log'},p
        text=p.read_text()
        for name,pattern in patterns.items():
            if pattern.search(text):findings.append({'file':str(p.relative_to(ROOT)),'pattern':name})
        if p.suffix=='.json':json.loads(text)
        if p.suffix=='.jsonl':
            for line in text.splitlines():
                if line.strip():json.loads(line)
    assert not findings,findings  # Never echo candidate secret values.
    observations=[]
    for path in (ROOT/'sources').rglob('*.jsonl'):
        for r in source_rows(path):
            assert not r.get('layer_readouts'),str(path)
            assert not any(k in r for k in ['hidden_states','activations','activation_vectors'])
    source_files_after={x['package_path']:digest((ROOT/x['package_path']).read_bytes()) for x in indices}
    assert source_files_after==source_files_before
    validation=dict(status='PASS',checked_utc=datetime.now(timezone.utc).isoformat(),
        original_source_files_checked_unchanged=len(indices) if args.check_originals else '未执行本地源文件复核',
        records_exact_output_and_input_checks=52,source_package_hashes_checked=len(indices),
        recommended_case_groups=4,recommended_case_full_io_records=11,record_links_verified=52,
        repeated_fragment_locations_verified=True,strict_token_repetition_ranges_verified=True,
        input_copies_retained=True,credential_scan=dict(files=len(files),patterns=list(patterns),findings=0,
        note='对明确白名单文本文件作模式扫描；未发现凭据，无需改写原记录。扫描不构成无限范围的秘密不存在证明。'),
        weights_or_internal_activation_data_packaged=False,new_inference_calls=0,
        archive=ZIP_NAME,archive_checks='ZIP写入后逐文件SHA-256、成员集合、CRC检验；脚本仅在通过后返回成功')
    (ROOT/'资料包验收.json').write_text(json.dumps(validation,ensure_ascii=False,indent=2)+'\n')
    files.append(ROOT/'资料包验收.json')
    manifest={str(p.relative_to(ROOT)):dict(sha256=digest(p.read_bytes()),bytes=p.stat().st_size) for p in sorted(files)}
    (ROOT/'FILES.sha256.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
    files.append(ROOT/'FILES.sha256.json')
    archive=ROOT/ZIP_NAME
    with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for p in sorted(files):z.write(p,p.relative_to(ROOT))
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        assert set(z.namelist())=={str(p.relative_to(ROOT)) for p in files}
        for name,info in manifest.items():
            assert digest(z.read(name))==info['sha256'],name
    print(json.dumps(dict(status='PASS',records=52,main_records=24,full_cases=11,
                         archive_files=len(files),archive_bytes=archive.stat().st_size,
                         archive_sha256=digest(archive.read_bytes()),report=str(ROOT/'提示词调整与重复生成_补测材料.md'),
                         archive=str(archive)),ensure_ascii=False,indent=2))


if __name__=='__main__':main()
