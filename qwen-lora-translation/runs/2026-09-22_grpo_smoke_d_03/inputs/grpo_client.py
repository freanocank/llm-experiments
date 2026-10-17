"""Process-local reward worker; no credentials, network or shared environment edits."""
import json
from pathlib import Path
import select
import subprocess


class RewardClient:
    def __init__(self, root, log_path, device):
        self.log = Path(log_path).open('x')
        self.process = subprocess.Popen([str(root/'.venv-eval/bin/python'),
            str(root/'scripts/grpo_reward_worker.py'),'--device',device],
            stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=self.log,
            text=True,bufsize=1,cwd=root)
        self.ready = self.receive()
        if self.ready.get('status') != 'ready':
            raise RuntimeError('Reward worker did not initialize')

    def receive(self):
        if not select.select([self.process.stdout],[],[],180)[0]:
            raise TimeoutError('Reward worker response timed out')
        line = self.process.stdout.readline()
        if not line:
            raise RuntimeError('Reward worker exited; inspect reward_worker.log')
        result = json.loads(line)
        if result.get('status') == 'error':
            raise RuntimeError('Reward worker: '+result['message'])
        return result

    def request(self, **request):
        self.process.stdin.write(json.dumps(request,ensure_ascii=False)+'\n')
        self.process.stdin.flush()
        return self.receive()

    def close(self):
        try:
            if self.process.poll() is None:
                try:
                    self.request(op='close')
                    self.process.wait(timeout=20)
                except (OSError, RuntimeError, TimeoutError, subprocess.TimeoutExpired):
                    # A failed worker may close its pipe before cleanup. Preserve
                    # the original training exception and still reap the child.
                    pass
        finally:
            if self.process.poll() is None:
                self.process.terminate()
                self.process.wait(timeout=20)
            self.log.close()
