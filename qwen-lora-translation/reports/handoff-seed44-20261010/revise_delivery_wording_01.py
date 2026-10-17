import hashlib
import json
import os
import re
import shutil
import subprocess
import time
import zipfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path('/workspace/Qwen35-4B-EK2-Research-20261010')
REPORT = Path(__file__).parent
PROJECT = REPORT.parents[1]
REV = REPORT / 'wording-revision-01'
ARCHIVE = ROOT.parent / '千问游戏翻译研究成果_Seed44_Windows-Linux_20261010.zip'
FORBIDDEN = '\u4e0a\u7ea7'
OLD_GUIDE = f'docs/给{FORBIDDEN}的使用说明.md'
NEW_GUIDE = 'docs/使用说明.md'
CHANGED = {'README_ZH.md', 'AGENTS.md', 'docs/Agent接入.md', 'docs/研究汇报.md', OLD_GUIDE}


def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda: f.read(8 * 1024 ** 2), b''):
            h.update(b)
    return h.hexdigest()


def save(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main():
    started = time.monotonic()
    REV.mkdir()
    previous_receipt = json.loads((REPORT / 'delivery-receipt.json').read_text())
    manifest = json.loads((ROOT / 'MANIFEST.json').read_text())
    original_names = {x['path'] for x in manifest['files']} | {x['path'] for x in manifest['editable_files']} | {'MANIFEST.json'}
    before = {n: {'bytes': (ROOT / n).stat().st_size, 'sha256': sha(ROOT / n)} for n in sorted(original_names)}
    for entry in manifest['files']:
        assert before[entry['path']]['sha256'] == entry['sha256'], ('PREEXISTING_FIXED_FILE_DRIFT', entry['path'])
    save(REV / 'before-inventory.json', before)
    save(REV / 'previous-delivery-receipt.json', previous_receipt)
    save(REV / 'previous-manifest.json', manifest)
    for i, name in enumerate(sorted(CHANGED)):
        shutil.copy2(ROOT / name, REV / f'original-document-{i:02d}.md')

    for name in sorted(CHANGED):
        p = ROOT / name
        old = p.read_text(encoding='utf-8')
        new = old.replace(f'给{FORBIDDEN}的使用说明.md', '使用说明.md')
        new = new.replace(f'给{FORBIDDEN}的使用说明', '使用说明')
        new = new.replace(f'建议{FORBIDDEN}先看', '建议使用者先看')
        assert new != old, name
        assert FORBIDDEN not in new, name
        p.write_text(new, encoding='utf-8')
    (ROOT / OLD_GUIDE).rename(ROOT / NEW_GUIDE)

    for entry in manifest['files']:
        if entry['path'] == OLD_GUIDE:
            entry['path'] = NEW_GUIDE
        p = ROOT / entry['path']
        entry['bytes'] = p.stat().st_size
        entry['sha256'] = sha(p)
    manifest['files'].sort(key=lambda x: x['path'])
    save(ROOT / 'MANIFEST.json', manifest)
    assert manifest['editable_files'] == json.loads((REV / 'previous-manifest.json').read_text())['editable_files']

    expected = {x['path']: {'bytes': x['bytes'], 'sha256': x['sha256']} for x in manifest['files']}
    for entry in manifest['editable_files']:
        expected[entry['path']] = before[entry['path']]
    expected['MANIFEST.json'] = {'bytes': (ROOT / 'MANIFEST.json').stat().st_size, 'sha256': sha(ROOT / 'MANIFEST.json')}
    unchanged = original_names - CHANGED - {'MANIFEST.json'}
    for name in sorted(unchanged):
        assert expected[name] == before[name], ('UNEXPECTED_CHANGE', name)
    checked_text = []
    checked_links = []
    for p in ROOT.rglob('*'):
        assert FORBIDDEN not in p.relative_to(ROOT).as_posix()
        if p.is_file() and p.suffix in {'.md', '.json', '.jsonl', '.csv', '.py', '.ps1', '.sh', '.txt'}:
            body = p.read_text(encoding='utf-8-sig')
            assert FORBIDDEN not in body, ('WORDING_REMAINS', str(p))
            checked_text.append(p.relative_to(ROOT).as_posix())
            if p.suffix == '.md':
                for link in re.findall(r'\]\(([^)]+)\)', body):
                    if '://' in link or link.startswith('#'):
                        continue
                    target = link.split('#')[0]
                    assert (p.parent / target).exists(), ('BROKEN_LINK', str(p), target)
                    checked_links.append([p.relative_to(ROOT).as_posix(), target])
    check = subprocess.run(['python3', str(ROOT / 'scripts/verify_package.py')], capture_output=True, text=True)
    (REV / 'package-verification.log').write_text(check.stdout + check.stderr, encoding='utf-8')
    assert check.returncode == 0
    save(REV / 'editorial-audit.json', {
        'status': 'PASS', 'renamed_guide': NEW_GUIDE,
        'changed_documents': sorted(CHANGED - {OLD_GUIDE} | {NEW_GUIDE}),
        'all_other_payload_files_preserved': len(unchanged),
        'editable_CSV_bytes_preserved': True, 'editable_manifest_entries_preserved': True,
        'text_files_checked': checked_text, 'local_links_checked': checked_links,
        'model_weights_historical_results_runtime_proofs_preserved': True,
    })
    print(json.dumps({'stage': 'editorial_audit', 'status': 'PASS', 'unchanged_files': len(unchanged)}, ensure_ascii=False), flush=True)

    temporary = ARCHIVE.with_suffix('.zip.wording-r01.part')
    with zipfile.ZipFile(temporary, 'x', compression=zipfile.ZIP_DEFLATED, compresslevel=1, allowZip64=True) as z:
        z.writestr(ROOT.name + '/', b'')
        z.writestr(ROOT.name + '/outputs/', b'')
        for i, name in enumerate(sorted(expected), 1):
            z.write(ROOT / name, ROOT.name + '/' + name)
            if (ROOT / name).stat().st_size > 100 * 1024 ** 2:
                print(json.dumps({'stage': 'compress', 'file': i, 'of': len(expected), 'name': name, 'seconds': time.monotonic() - started}), flush=True)
    with zipfile.ZipFile(temporary) as z:
        entries = [i for i in z.infolist() if not i.is_dir()]
        assert len(entries) == len(expected)
        assert {i.filename for i in entries} == {ROOT.name + '/' + n for n in expected}
        assert not any(FORBIDDEN in i.filename for i in z.infolist())
        for item in entries:
            name = item.filename.removeprefix(ROOT.name + '/')
            h = hashlib.sha256()
            n = 0
            with z.open(item) as stream:
                for block in iter(lambda: stream.read(8 * 1024 ** 2), b''):
                    n += len(block)
                    h.update(block)
            assert n == expected[name]['bytes'] and h.hexdigest() == expected[name]['sha256'], ('ZIP_READBACK', name)
            assert sha(ROOT / name) == expected[name]['sha256'], ('SOURCE_DRIFT', name)
            if item.file_size > 100 * 1024 ** 2:
                print(json.dumps({'stage': 'ZIP_CRC_SHA_readback', 'name': name, 'bytes': n}), flush=True)
    archive_sha = sha(temporary)
    assert sha(ARCHIVE) == previous_receipt['archive_sha256'], 'PREVIOUS_ARCHIVE_DRIFT'
    os.link(ARCHIVE, REV / 'previous-delivery.zip')
    shutil.copy2(ARCHIVE.with_suffix('.zip.sha256.txt'), REV / 'previous-delivery.sha256.txt')
    os.replace(temporary, ARCHIVE)
    sidecar = ARCHIVE.with_suffix('.zip.sha256.txt')
    sidecar_temp = sidecar.with_suffix('.txt.part')
    sidecar_temp.write_text(archive_sha + '  ' + ARCHIVE.name + '\n', encoding='utf-8')
    os.replace(sidecar_temp, sidecar)
    receipt = dict(previous_receipt)
    receipt.update({
        'archive_bytes': ARCHIVE.stat().st_size, 'archive_sha256': archive_sha,
        'uncompressed_bytes': sum(x['bytes'] for x in expected.values()),
        'seconds': time.monotonic() - started,
        'editorial_revision': 1,
        'previous_archive_sha256': previous_receipt['archive_sha256'],
        'all_non_document_payload_preserved': True,
        'editable_review_CSV_bytes_preserved': True,
        'neutral_filenames_and_wording_checked': True,
    })
    save(REPORT / 'delivery-receipt.json', receipt)
    save(REV / 'delivery-receipt.json', receipt)
    status_path = PROJECT / 'status.json'
    status = json.loads(status_path.read_text())
    assert status['handoff_20261010']['archive_sha256'] == previous_receipt['archive_sha256']
    status['handoff_20261010'].update({
        'archive_bytes': receipt['archive_bytes'], 'archive_sha256': archive_sha,
        'editorial_revision': 1,
        'editorial_audit': 'reports/handoff-seed44-20261010/wording-revision-01/editorial-audit.json',
    })
    save(status_path, status)
    now = datetime.now(timezone.utc).isoformat()
    with (PROJECT / 'docs/13-持续训练与筛选记录.md').open('a', encoding='utf-8') as f:
        f.write(f'\n\n## {now} 桌面交付文档中性称呼修订\n\n')
        f.write('按用户要求统一五份交付文档的称呼，使用说明改为docs/使用说明.md，README与Agent引用同步修复。')
        f.write('模型、adapter、prompt、历史结果、运行证据及两个可填写评价CSV逐字保留，全部固定文件及压缩包CRC/SHA读回PASS。')
        f.write(f'修订ZIP {receipt["archive_bytes"]}字节，SHA256 {archive_sha}。旧包留于内部修订记录，桌面仅保留当前包。')
        f.write('没有重训、下载、API或恢复定时。收据reports/handoff-seed44-20261010/wording-revision-01/delivery-receipt.json。\n')
    print(json.dumps(receipt, ensure_ascii=False), flush=True)


if __name__ == '__main__':
    main()
