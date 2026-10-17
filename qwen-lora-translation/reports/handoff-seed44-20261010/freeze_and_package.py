import hashlib
import json
import subprocess
import time
import zipfile
from pathlib import Path

ROOT=Path('/workspace/Qwen35-4B-EK2-Research-20261010')
REPORT=Path(__file__).parent
ARCHIVE=ROOT.parent/'千问游戏翻译研究成果_Seed44_Windows-Linux_20261010.zip'
EDITABLE={'examples/代表样例12条_可填写.csv','historical/历史对照200条_可填写.csv'}


def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(8*1024**2),b''):h.update(b)
    return h.hexdigest()


def save(p,x):
    p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')


def main():
    start=time.monotonic()
    assert not ARCHIVE.exists()
    assert json.loads((ROOT/'verification/runtime-audit.json').read_text())['status']=='PASS'
    assert json.loads((ROOT/'verification/tensor-audit.json').read_text())['exact_fraction']==1.0
    assert not any(p.is_file() for p in (ROOT/'outputs').rglob('*'))
    files=[];editable=[]
    for p in sorted(ROOT.rglob('*')):
        assert not p.is_symlink()
        if not p.is_file() or p.name=='MANIFEST.json':continue
        name=p.relative_to(ROOT).as_posix()
        entry={'path':name,'bytes':p.stat().st_size,'sha256':sha(p)}
        if name in EDITABLE:
            editable.append({'path':name,'bytes_initial':entry['bytes'],'initial_sha256':entry['sha256'],'purpose':'User-editable review CSV; not enforced as immutable after delivery.'})
        else:files.append(entry)
    assert {x['path'] for x in editable}==EDITABLE
    manifest={'format':1,'package':'Qwen35-4B-EK2-Research-20261010','model':'seed44 step500, HF text FP16 conversion of existing MLX4bit plus merged LoRA',
        'scope':'Fixed-file integrity, not independent quality or CUDA certification',
        'files':files,'editable_files':editable,'outputs':'Mutable new run directories; excluded from fixed-file checks',
        'verified_runtime':'PyTorch macOS CPU FP16 smoke3, MPS FP16 demo12 and single-text smoke; CUDA Windows/Linux NOT RUN',
        'new_model_downloads':0,'API_calls':0,'training_updates':0}
    save(ROOT/'MANIFEST.json',manifest)
    check=subprocess.run(['python3',str(ROOT/'scripts/verify_package.py')],capture_output=True,text=True)
    (REPORT/'package-verification.log').write_text(check.stdout+check.stderr)
    assert check.returncode==0
    print(check.stdout.strip(),flush=True)
    expected={x['path']:{'bytes':x['bytes'],'sha256':x['sha256']} for x in files}
    expected.update({x['path']:{'bytes':x['bytes_initial'],'sha256':x['initial_sha256']} for x in editable})
    expected['MANIFEST.json']={'bytes':(ROOT/'MANIFEST.json').stat().st_size,'sha256':sha(ROOT/'MANIFEST.json')}
    temporary=ARCHIVE.with_suffix('.zip.part')
    with zipfile.ZipFile(temporary,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=1,allowZip64=True) as z:
        z.writestr(ROOT.name+'/',b'')
        z.writestr(ROOT.name+'/outputs/',b'')
        for i,name in enumerate(sorted(expected),1):
            z.write(ROOT/name,ROOT.name+'/'+name)
            print(json.dumps({'stage':'compress','file':i,'of':len(expected),'name':name,'seconds':time.monotonic()-start}),flush=True)
    # Stream every compressed entry through CRC and SHA, rather than trusting
    # file presence or only checking the ZIP central directory.
    with zipfile.ZipFile(temporary) as z:
        archive_files=[x for x in z.infolist() if not x.is_dir()]
        assert len(archive_files)==len(expected)
        assert {x.filename for x in archive_files}=={ROOT.name+'/'+n for n in expected}
        for i,item in enumerate(archive_files,1):
            name=item.filename.removeprefix(ROOT.name+'/')
            h=hashlib.sha256();n=0
            with z.open(item) as stream:
                for block in iter(lambda:stream.read(8*1024**2),b''):
                    n+=len(block);h.update(block)
            assert n==expected[name]['bytes'] and h.hexdigest()==expected[name]['sha256'],name
            assert sha(ROOT/name)==expected[name]['sha256'],('SOURCE_DRIFT',name)
            if item.file_size>100*1024**2:
                print(json.dumps({'stage':'ZIP_CRC_SHA_readback','file':i,'name':name,'bytes':n}),flush=True)
    archive_hash=sha(temporary)
    temporary.rename(ARCHIVE)
    ARCHIVE.with_suffix('.zip.sha256.txt').write_text(archive_hash+'  '+ARCHIVE.name+'\n',encoding='utf-8')
    receipt={'status':'PASS','archive':str(ARCHIVE),'archive_bytes':ARCHIVE.stat().st_size,'archive_sha256':archive_hash,
        'folder':str(ROOT),'files':len(expected),'fixed_files':len(files),'editable_review_CSVs':len(editable),
        'uncompressed_bytes':sum(x['bytes'] for x in expected.values()),'all_ZIP_entries_CRC_and_SHA_streamed':True,
        'source_files_unchanged_during_packaging':True,'seconds':time.monotonic()-start,
        'CUDA_Windows_Linux':'NOT_RUN','scientific_training_resumed':False,'automation_resumed':False}
    save(REPORT/'delivery-receipt.json',receipt)
    print(json.dumps(receipt,ensure_ascii=False),flush=True)


if __name__=='__main__':main()
