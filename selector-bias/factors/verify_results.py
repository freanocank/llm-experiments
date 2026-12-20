"""Cross-check released tables and reject unexpected strings in numeric reports."""
from pathlib import Path
import json
import re
from contrasts import effects


METRICS = ('chars','question','comma','rhetorical_cue','wojue','ganjue','advice')


def require(value):
    if not value:
        raise ValueError("Aggregate check failed")


def validate():
    root = Path(__file__).resolve().parent
    def strings(x):
        if type(x)==dict:
            for key,val in x.items():
                yield key
                yield from strings(val)
        elif type(x)==list:
            for value in x:
                yield from strings(value)
        elif type(x)==str:
            yield x
    for f in root.glob('*.json'):
        for s in strings(json.loads(f.read_bytes())):
            require(len(s)<100 and re.fullmatch(r'[A-Za-z0-9_. />-]+',s)
                    and not re.search(r'[a-f0-9]{16,}|[0-9]{8,}',s))
    r = json.loads((root/'local.json').read_bytes())
    a = json.loads((root/'sensitivity.json').read_bytes())
    require(a['origin_totals']==r['origin_totals'])
    require(len(r['arms'])==22 and len(a['arms'])==27)
    for k,v in a['arms'].items():
        if '/normal/' in k:
            other = r['arms'][k.replace('/normal/','/0/')]
            for field in ('fixed','raw','probe_yes'):
                require(v[field]==other[field])
    d = json.loads((root/'contrasts.json').read_bytes())
    for n,k in enumerate(METRICS):
        require(d[k]==effects(r['arms'],'fixed',n))
    require(d['pass_count']==effects(r['arms'],'raw','count'))
    print('Aggregate checks passed')


if __name__=='__main__':
    validate()
