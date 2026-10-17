"""Local experiment records and exact assistant-suffix serialization."""

from datetime import datetime, timezone
import hashlib
from importlib import metadata
import json
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import zipfile


def utc():
    return datetime.now(timezone.utc).isoformat(timespec='seconds')


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)+'\n')


def read_jsonl(path):
    with Path(path).open() as stream:
        return [json.loads(line) for line in stream]


def system_memory():
    r = subprocess.run(['sysctl', 'vm.swapusage'], capture_output=True, text=True)
    return r.stdout.strip()


class Recorder:
    def __init__(self, run_dir):
        self.root = Path(run_dir).resolve()
        self.manifest_path = self.root/'run-manifest.json'
        self.manifest = json.loads(self.manifest_path.read_text())
        if self.manifest['status'] != 'planned' or (self.root/'logs/events.jsonl').exists():
            raise ValueError('Run already started. Create a new run ID.')
        self.started = utc()
        self.manifest.update(status='running', started_utc=self.started)
        self.save()

    def save(self):
        write_json(self.manifest_path, self.manifest)

    def event(self, phase, **details):
        value = {'utc': utc(), 'phase': phase, **details}
        with (self.root/'logs/events.jsonl').open('a') as stream:
            stream.write(json.dumps(value, ensure_ascii=False, allow_nan=False)+'\n')
        print(json.dumps(value, ensure_ascii=False, allow_nan=False), flush=True)

    def freeze_code_and_environment(self, config):
        write_json(self.root/'inputs/config.json', config)
        for name in ('run_ek2_sft.py', 'sft_support.py'):
            shutil.copyfile(Path(__file__).parent/name, self.root/'inputs'/name)
        packages = sorted((d.metadata['Name'], d.version) for d in metadata.distributions() if d.metadata['Name'])
        (self.root/'inputs/environment.lock.txt').write_text(''.join(f'{n}=={v}\n' for n,v in packages))
        import mlx_vlm
        package = Path(mlx_vlm.__file__).parent
        files = []
        with zipfile.ZipFile(self.root/'inputs/mlx_vlm_source.zip', 'w', zipfile.ZIP_DEFLATED) as bundle:
            for p in sorted(package.rglob('*.py')):
                rel = p.relative_to(package).as_posix()
                files.append({'path':rel,'sha256':sha(p)})
                bundle.writestr(rel,p.read_bytes())
        write_json(self.root/'inputs/runtime_source_manifest.json', files)
        write_json(self.root/'inputs/machine.local.json', {'python_executable':sys.executable,'platform':platform.platform(),'swap_at_start':system_memory()})
        self.manifest['environment'].update(python=platform.python_version(),platform=platform.platform(),dependencies_file=str(self.root/'inputs/environment.lock.txt'))
        self.manifest['notes'].append('Repository has no HEAD at run start. Exact runner/config bytes and installed MLX-VLM source are snapshotted; no shared package or model file is modified.')
        self.save()

    def finish(self, status, validation_status, **details):
        self.manifest.update(status=status,validation_status=validation_status,finished_utc=utc(),**details)
        root = Path(__file__).resolve().parents[2]
        for section in ('inputs','outputs'):
            folders = [self.root/section] + ([self.root/'logs'] if section=='outputs' else [])
            self.manifest[section] = [
                {'path':p.relative_to(root).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)}
                for folder in folders for p in sorted(folder.rglob('*'))
                if p.is_file() and p.name != 'console.log']
        self.save()


def serialize_data(package, tokenizer, split):
    name = 'train' if split == 'train_sft' else 'valid'
    canonical = read_jsonl(package/f'canonical/{split}.jsonl')
    messages = read_jsonl(package/f'training/sft/{name}.jsonl')
    prompt = json.loads((package/'prompt.json').read_text())
    if len(canonical) != len(messages):
        raise ValueError('Canonical and messages counts differ')
    data = []
    for row, exported in zip(canonical,messages):
        conversation = exported['messages']
        if [m['role'] for m in conversation] != ['system','user','assistant'] or conversation[-1]['content'] != row['target']:
            raise ValueError('Invalid training conversation')
        prefix = tokenizer.apply_chat_template(conversation[:-1], tokenize=True, return_dict=False,add_generation_prompt=True,**prompt['chat_template_kwargs'])
        full = tokenizer.apply_chat_template(conversation, tokenize=True, return_dict=False,add_generation_prompt=False,**prompt['chat_template_kwargs'])
        n = len(prefix)
        if full[:n] != prefix or len(full) <= n or len(full) > 1024:
            raise ValueError('Template mismatch, missing target or truncation required')
        if row['tokens'] != {'prefix':n,'complete':len(full),'supervised':len(full)-n,'prefix_matches':True}:
            raise ValueError('Tokenizer differs from frozen preparation')
        data.append({'segment_id':row['segment_id'],'group_id':row['leakage_group_id'],'tokens':full,'prefix':n,'target_tokens':len(full)-n})
    return data
