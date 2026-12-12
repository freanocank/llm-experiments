"""One new local dsh agent for each distinct observation. Native responses determine the next observation."""
import json,time,os,sys,subprocess
from pathlib import Path
from contextlib import contextmanager
from wild_design import *
from policy import Harness,Local,write
@contextmanager
def server():
    py=os.environ.get('NLE_PY',str(Path.home()/'.codex/skills/nethack_agent_player/.venv/bin/python'))
    p=subprocess.Popen([py,'-B',str(I/'wild_engine.py'),'serve'],text=True,stdin=subprocess.PIPE,stdout=subprocess.PIPE)
    def get(t,a):
        write(p.stdin,dict(id=t['id'],actions=a))
        result=json.loads(p.stdout.readline())
        assert result['id']==t['id'] and result['seed']==t['seed'] and len(result['steps'])==len(a)
        return result
    try:yield get
    finally:
        p.stdin.close()
        assert p.wait(timeout=10)==0
