"""Typeset the additional full-prompt sensitivity from its independent audit."""
from pathlib import Path
import json,sys
P=Path(__file__).resolve().parent
res=json.loads((P.parent/'full_forward/summary.json').read_text())
def pair(f):
    return ' and '.join(f(res[m]) for m in ['qwen','yi'])
def agree(z,part):
    a=z['agreement'][part]
    return f"{a['exact']:,}/{a['n']:,}"
def capture(x):
    return f"{x['margin']['captured']:g}/{x['affected']}"
def dest(x):
    return f"{x['b2second']} vs.\\ {x['b2third']} of {x['b2den']}"
def fixed(z):
    return z['fixed']['gaming']
def matched(z):
    x=z['matched_early']['gaming']
    return f"{capture(x)} ($N={x['n']}$)"
text=(
"In a supplementary analysis we recomputed the first step for every prompt without prefix reuse, preserving the batches. "
"Top IDs agreed on "+pair(lambda z:agree(z,'all'))+" prompts for Qwen and Yi, respectively. "
"Within eligible gaming queries the corresponding counts were "+pair(lambda z:agree(z,'eligible_gaming'))+". "
"Keeping the original scores and substituting the new test IDs gave recall of "+
pair(lambda z:capture(fixed(z)))+". The runner-up and third-ranked counts were "+
pair(lambda z:dest(fixed(z)))+". Restricting further to items with the original first token uniquely on top in all four new initial passes gave recall of "+
pair(matched)+". We did not regenerate the rest of the strings.\n")
if '--check' in sys.argv:assert (P/'numerics.tex').read_text()==text
else:(P/'numerics.tex').write_text(text)
print(text)
